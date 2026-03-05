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

def test_live_memory_pipeline():
    print("="*60)
    print("VISIONCLAW - LIVE PHYSICAL MEMORY TEST (PHASE 4)")
    print("WARNING: This will move your physical mouse cursor TWICE.")
    print("="*60)

    print("\n[Stage 1] Booting Real Hardware Controllers...")
    unified_core = UnifiedUICore()
    try:
        mouse_controller = SystemController()
    except Exception as e:
        print(f"Failed to load SystemController: {e}")
        return
        
    os_controller = MacOSController()
    
    # Clear the memory bank to start fresh
    memory_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "visionclaw_memory.json"))
    if os.path.exists(memory_path):
        os.remove(memory_path)

    orchestrator = VisionClawOrchestrator(unified_core, os_controller, mouse_controller)
    print("-> Pipeline Armed with Live Systems and Empty Memory Bank.")

    print("\n--- INITIATING FIRST SEQUENCE IN 3 SECONDS (DO NOT MOVE MOUSE) ---")
    time.sleep(3)
    
    # RUN 1: This should take the slow path and map the layout
    print("\n" + "="*40)
    print("RUN 1: INITIAL PERCEPTION (Empty Cache)")
    print("="*40)
    start_time_1 = time.time()
    success_1, msg_1 = orchestrator.execute_intent("Switch to Calculator and click 8")
    time_taken_1 = time.time() - start_time_1
    
    # Move the mouse away so we can see it jump back
    print("\n[Test Harness] Moving mouse away to prep for Run 2...")
    mouse_controller.move_to(100, 100)
    time.sleep(2)
    
    # RUN 2: This should hit the memory bank and execute almost instantly
    print("\n" + "="*40)
    print("RUN 2: ZERO-SHOT RECALL (Memory Hit)")
    print("="*40)
    start_time_2 = time.time()
    success_2, msg_2 = orchestrator.execute_intent("Switch to Calculator and click 8")
    time_taken_2 = time.time() - start_time_2

    print("\n" + "="*60)
    print("PHASE 4: LIVE BENCHMARK RESULTS")
    print(f"Run 1 (Perception): {time_taken_1:.2f} seconds")
    print(f"Run 2 (Memory):     {time_taken_2:.2f} seconds")
    
    if time_taken_2 < time_taken_1:
        print("\n-> SUCCESS: Auto-Healer Memory Bank proved a massive speedup on physical hardware!")
    else:
        print("\n-> WARNING: Memory Bank did not speed up the execution.")

if __name__ == "__main__":
    test_live_memory_pipeline()
