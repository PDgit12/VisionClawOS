import sys
import os
import time

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agent_os.unified_core import UnifiedUICore
from orchestration.orchestrator import VisionClawOrchestrator
from agent_os.mouse_controller import SystemController

# We'll use a simple OS Controller for macOS to switch apps
class MacOSController:
    def open_application(self, app_name: str):
        print(f"\n[Live OS Controller] Telling macOS to open/focus: {app_name}")
        os.system(f"open -a '{app_name}'")
        # Give the OS a second to bring the window to the front
        time.sleep(1.5)

def test_live_physical_pipeline():
    print("="*60)
    print("VISIONCLAW - LIVE PHYSICAL INTEGRATION TEST")
    print("WARNING: This will move your physical mouse cursor.")
    print("="*60)

    print("\n[Stage 1] Booting Real Hardware Controllers...")
    unified_core = UnifiedUICore()
    
    # Instantiate the REAL mouse controller built in previous sessions
    try:
        mouse_controller = SystemController()
    except Exception as e:
        print(f"Failed to load SystemController: {e}")
        print("Please ensure pyobjc-framework-Quartz is installed if you hit errors here.")
        return
        
    os_controller = MacOSController()
    
    orchestrator = VisionClawOrchestrator(unified_core, os_controller, mouse_controller)
    print("-> Pipeline Armed with Live Systems.")

    # A simple, relatively safe physical test. 
    # We will ask the system to open the 'Calculator' app (a standard Mac app)
    # and try to find a number button, or anything visible in its UI tree.
    print("\n[Stage 2] Executing Live Intent...")
    print("Intent: 'Switch to Calculator and click button 8'")
    
    # We will simulate the LLM's router decision for this test
    # The app_router currently uses simplistic keyword matching, so "Calculator" will trigger a switch
    # The action_agent will search for "8" in the tree.
    
    # Make sure permissions are OK
    if not unified_core.check_permissions(prompt=False):
        print("\n[!] CRITICAL: macOS Accessibility Permissions are not currently granted to your terminal.")
        print("    Please grant permissions in System Settings > Privacy & Security > Accessibility.")
        return

    print("\n--- INITIATING SEQUENCE IN 3 SECONDS (DO NOT MOVE MOUSE) ---")
    time.sleep(3)
    
    # Execute!
    success, message = orchestrator.execute_intent("Switch to Calculator and click 8")
    
    if success:
        print(f"\n[LIVE TEST SUCCESS] -> {message}")
    else:
        print(f"\n[LIVE TEST FAILED] -> {message}")

if __name__ == "__main__":
    test_live_physical_pipeline()
