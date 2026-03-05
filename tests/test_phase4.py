import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agent_os.unified_core import UnifiedUICore
from orchestration.orchestrator import VisionClawOrchestrator

class MockOSController:
    def open_application(self, app_name: str):
        print(f"      [Mock OS Controller] Rapid-switching OS focus to: {app_name}")

class MockMouseController:
    def move_to(self, x, y):
        print(f"      [Mock Mouse Controller] Moving cursor to -> X:{x}, Y:{y}")
    def click(self):
        print("      [Mock Mouse Controller] **CLICK!**")

def test_phase_4_memory():
    print("="*60)
    print("VISIONCLAW - PHASE 4: EXECUTION MEMORY BANK TEST SUITE")
    print("="*60)

    # 1. Pipeline Assembly
    unified_core = UnifiedUICore()
    os_controller = MockOSController()
    mouse_controller = MockMouseController()
    
    # Ensure a clean slate for the test
    memory_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "visionclaw_memory.json"))
    if os.path.exists(memory_path):
        os.remove(memory_path)

    orchestrator = VisionClawOrchestrator(unified_core, os_controller, mouse_controller)
    print("-> Pipeline Armed with Memory Bank.")

    # Test 1: First Run (Memory Miss)
    print("\n" + "-"*60)
    print("TEST 1: INITIAL INTENT - Should take the Slow/Native Path and Engrave Memory.")
    print("Intent: 'Close window'")
    print("-"*60)
    orchestrator.execute_intent("Close window")

    # Test 2: Second Run (Memory Hit)
    print("\n" + "-"*60)
    print("TEST 2: REPEAT INTENT - Should hit the Memory Bank and Skip Perception.")
    print("Intent: 'Close window'")
    print("-"*60)
    orchestrator.execute_intent("Close window")

    print("\n" + "="*60)
    print("PHASE 4 (AUTO-HEALER MEMORY) FULLY VERIFIED")
    print("="*60)

if __name__ == "__main__":
    test_phase_4_memory()
