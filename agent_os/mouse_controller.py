import pyautogui
import time

# PyAutoGUI safety settings
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.5

class SystemController:
    def move_to(self, x, y, duration=0.3):
        """Moves the mouse to specific coordinates."""
        try:
            pyautogui.moveTo(x, y, duration=duration)
            return True
        except Exception as e:
            print(f"Error moving mouse: {e}")
            return False

    def click(self, x=None, y=None, button='left'):
        """Clicks at current or specified coordinates."""
        try:
            if x is not None and y is not None:
                self.move_to(x, y)
            pyautogui.click(button=button)
            return True
        except Exception as e:
            print(f"Error clicking: {e}")
            return False
            
    def type_text(self, text, press_enter=True):
        """Types text at the current cursor position."""
        try:
            pyautogui.write(text, interval=0.01)
            if press_enter:
                pyautogui.press('enter')
            return True
        except Exception as e:
            print(f"Error typing text: {e}")
            return False
            
    def press_key(self, key):
        """Presses a specific keyboard key."""
        try:
            pyautogui.press(key)
            return True
        except Exception as e:
            print(f"Error pressing key: {e}")
            return False

if __name__ == "__main__":
    # Small test loop
    print("Testing mouse movement (moving to center)...")
    ctrl = SystemController()
    width, height = pyautogui.size()
    ctrl.move_to(width // 2, height // 2, duration=1.0)
    print("Test complete.")
