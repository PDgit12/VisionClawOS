import threading
import time
import collections
from mss import mss
import logging
from PIL import Image
import io

logger = logging.getLogger(__name__)

class AmbientPerceptionBuffer:
    """
    A lightweight, background loop that captures the screen state (pixels only, ZERO CAMERA)
    at a low framerate to build a sliding window of recent screen history.
    This gives the VLM deep temporal context without slamming the disk.
    """
    def __init__(self, buffer_size_seconds: int = 5, frame_rate_hz: int = 2):
        self.buffer_size_seconds = buffer_size_seconds
        self.frame_rate_hz = frame_rate_hz
        self.interval = 1.0 / frame_rate_hz
        
        # Max frames to keep in memory based on rate and seconds
        self.max_frames = buffer_size_seconds * frame_rate_hz
        
        # Double-ended queue to naturally age out old frames
        self.frame_buffer = collections.deque(maxlen=self.max_frames)
        self.buffer_lock = threading.Lock()
        
        self.is_running = False
        self._thread = None
        self._sct = mss()

    def start(self):
        """Starts the ambient screenshot thread."""
        if self.is_running:
            return
            
        self.is_running = True
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()
        logger.info(f"Ambient Buffer Thread Online. Maintaining last {self.buffer_size_seconds}s of screen context.")

    def stop(self):
        """Stops the ambient buffer gracefully."""
        self.is_running = False
        if self._thread:
            self._thread.join()

        with self.buffer_lock:
            for item in self.frame_buffer:
                if "image" in item:
                    try:
                        item["image"].close()
                    except Exception:
                        pass
            self.frame_buffer.clear()

        if self._sct:
            self._sct.close()

        logger.info("Ambient Buffer Thread Shutdown.")

    def _capture_loop(self):
        """Continuously pulls screenshots to RAM. Minimal processing."""
        while self.is_running:
            try:
                # Capture the primary monitor
                monitor = self._sct.monitors[1]
                sct_img = self._sct.grab(monitor)
                
                # We store just the raw raw bytes or a highly compressed low-res thumbnail in RAM
                # To save memory, we compress it heavily as a thumbnail context
                img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
                # Resize down for memory efficiency in the buffer (1080p is too heavy for 10 frames)
                img.thumbnail((800, 600)) 
                
                # Store it with explicit cleanup of popped items
                with self.buffer_lock:
                    if len(self.frame_buffer) == self.frame_buffer.maxlen:
                        old_item = self.frame_buffer[0]
                        if "image" in old_item:
                            try:
                                old_item["image"].close()
                            except Exception:
                                pass

                    self.frame_buffer.append({
                        "timestamp": time.time(),
                        "image": img
                    })
                
            except Exception as e:
                logger.error(f"Ambient capture failed: {e}")
                
            time.sleep(self.interval)

    def get_latest_context(self) -> list:
        """Returns the current N-second rolling buffer of images."""
        with self.buffer_lock:
            return list(self.frame_buffer)
