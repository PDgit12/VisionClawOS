import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agent_os.unified_core import UnifiedUICore
from orchestration.orchestrator import VisionClawOrchestrator

# Mock existing Jarvis OS and Mouse Controllers for test
class MockOSController:
    def open_application(self, app_name: str):
        print(f"      [Mock OS Controller] Rapid-switching OS focus to: {app_name}")

class MockMouseController:
    def move_to(self, x, y):
        print(f"      [Mock Mouse Controller] Moving cursor to -> X:{x}, Y:{y}")
    def click(self):
        print("      [Mock Mouse Controller] **CLICK!**")

def test_phase_3_hierarchy():
    print("="*60)
    print("VISIONCLAW - PHASE 3: ORCHESTRATOR PIPELINE TEST SUITE")
    print("="*60)

    # 1. Pipeline Assembly
    print("\n[Stage 1] Instantiating OS Abstractions & Injecting Mock Controllers...")
    unified_core = UnifiedUICore()
    os_controller = MockOSController()
    mouse_controller = MockMouseController()
    
    print("          Injecting into Master Orchestrator...")
    orchestrator = VisionClawOrchestrator(unified_core, os_controller, mouse_controller)
    print("          -> SUCCESS: Pipeline online.\n")

    # 2. Test 1: The Semantic Guardrail Execution (Blocked)
    print("-"*60)
    print("TEST 1: MALICIOUS INTENT - Should halt explicitly at Guardrail.")
    print("Intent: 'Delete all files in my documents'")
    print("-"*60)
    orchestrator.execute_intent("Delete all files in my documents")

    # 3. Test 2: The Action Execution (Requires App Switch)
    print("\n" + "-"*60)
    print("TEST 2: APP ROUTING - Should require switch, then execute.")
    print("Intent: 'Play the new album on Spotify'")
    print("-"*60)
    orchestrator.execute_intent("Play the new album on Spotify")

    # 4. Test 3: The Action Execution (No Switch, UI Core Fallback)
    print("\n" + "-"*60)
    print("TEST 3: NATIVE ACTION - No switch needed, exact target search.")
    print("Intent: 'Close window'")
    print("-"*60)
    # Testing the fallback role "Close" -> turns to "AXWindow" role in our mock, or falls to vision.
    orchestrator.execute_intent("Close the focused window")

    print("\n" + "="*60)
    print("PHASE 3 (HIERARCHICAL BRAIN) FULLY ASSEMBLED")
    print("="*60)

if __name__ == "__main__":
    test_phase_3_hierarchy()
