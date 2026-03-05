import logging
import sys
import os
import subprocess
import json

logger = logging.getLogger(__name__)

class VisualConfirmationOverlay:
    """
    Acts as the final human-in-the-loop failsafe (Phase 5).
    Pops up a visually transparent UI highlighting the (X, Y) target coordinates and 
    forces the user to explicitly click "Authorize" or "Abort" before execution.
    
    [PHASE 7 REFACTOR] 
    Completely decoupled from the Python Orchestrator thread.
    Spawns an isolated `pywebview` macOS WKWebView process to ensure the Python interpreter
    never triggers Cocoa/Tkinter desktop compositor crashes.
    """
    def __init__(self):
        # We find the absolute path to the webview script to ensure the subprocess can always find it
        self.webview_script_path = os.path.abspath(
            os.path.join(os.path.dirname(__file__), 'ui_overlay_webview.py')
        )

    def ask_permission(self, intent: str, x: int, y: int) -> bool:
        logger.info(f"Visual Overlay: Spawning Decoupled WebKit Process for (X:{x}, Y:{y}) for intent '{intent}'.")
        
        try:
            # Spawn the isolated UI process. We capture stdout to get the JSON result.
            # Implemented timeout to prevent the orchestrator thread from hanging indefinitely.
            result = subprocess.run(
                [sys.executable, self.webview_script_path, intent, str(x), str(y)],
                capture_output=True,
                text=True,
                check=False,
                timeout=30  # 30-second failsafe timeout
            )
            
            # The webview script prints debug info to stderr, and exactly one JSON line to stdout.
            # E.g., {"approved": true}
            stdout = result.stdout.strip()
            
            # Find the last line that looks like our JSON output
            for line in reversed(stdout.split('\n')):
                try:
                    data = json.loads(line)
                    if "approved" in data:
                        return data["approved"]
                except json.JSONDecodeError:
                    continue
                    
            logger.error(f"Decoupled UI returned unparseable output. Stdout: {stdout} | Stderr: {result.stderr}")
            return False
            
        except subprocess.TimeoutExpired:
            logger.error(f"Decoupled UI overlay timed out after 30 seconds.")
            return False
        except Exception as e:
            logger.error(f"Failed to spawn decoupled UI overlay: {e}")
            return False

if __name__ == "__main__":
    overlay = VisualConfirmationOverlay()
    result = overlay.ask_permission("Test Decoupled WebKit UI", 500, 500)
    print("User Approved." if result else "User Denied.")
