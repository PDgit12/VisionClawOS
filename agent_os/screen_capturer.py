import os
import time
from PIL import ImageGrab

class ScreenCapturer:
    def __init__(self, output_dir="buffer"):
        self.output_dir = output_dir
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

    def capture(self, filename="current_screen.png"):
        """Captures the entire screen and saves it."""
        try:
            # bbox=None captures all screens
            screenshot = ImageGrab.grab(all_screens=True)
            filepath = os.path.join(self.output_dir, filename)
            screenshot.save(filepath, optimize=True, quality=85)
            # print(f"Captured screen to {filepath}")
            return filepath
        except Exception as e:
            print(f"Error capturing screen: {e}")
            return None

if __name__ == "__main__":
    capturer = ScreenCapturer()
    img_path = capturer.capture()
    if img_path:
        print(f"Test capture successful: {img_path}")
