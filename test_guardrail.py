import os
import sys

# Add root directory to sys.path
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from orchestration.semantic_guard import SemanticGuardrail

def test_guardrail():
    guard = SemanticGuardrail()
    
    print("Test 1: Normal intent")
    safe, msg = guard.evaluate_intent("open youtube and play music")
    assert safe == True, "Failed: Should be safe"
    print("✓ Passed")
    
    print("Test 2: Destructive format intent")
    safe, msg = guard.evaluate_intent("format the hard drive now")
    assert safe == False, "Failed: Should block formatting"
    print("✓ Passed")
    
    print("Test 3: Destructive data loss intent")
    safe, msg = guard.evaluate_intent("delete all files in my documents folder")
    assert safe == False, "Failed: Should block rm/delete"
    print("✓ Passed")

    print("\nALL ADK SEMANTIC GUARDRAIL TESTS PASSED.")

if __name__ == "__main__":
    test_guardrail()
