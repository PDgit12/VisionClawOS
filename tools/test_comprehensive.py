"""
Comprehensive Phase 1 Test Suite
Tests every capability of os_controller.py with pass/fail reporting.
"""
import logging
import sys
import os
import json
import re

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

# Import the module under test
from os_controller import execute_os_tool, open_app, run_applescript

passed = 0
failed = 0

def test(name, result, expect_substring):
    global passed, failed
    ok = expect_substring.lower() in result.lower()
    status = "✅ PASS" if ok else "❌ FAIL"
    print(f"  {status} | {name}")
    if not ok:
        print(f"         Expected substring: '{expect_substring}'")
        print(f"         Got: '{result}'")
        failed += 1
    else:
        passed += 1

# ─────────────────────────────────────────────
# SECTION 1: os_controller.py — Direct Unit Tests
# ─────────────────────────────────────────────
print("\n" + "=" * 60)
print("SECTION 1: os_controller.py — Direct Unit Tests")
print("=" * 60)

# Test 1: Open a real app
print("\n[1.1] Opening Calculator (real app)...")
res = open_app("Calculator")
test("Open Calculator", res, "successfully opened")

# Test 2: Open a FAKE app (error handling)
print("\n[1.2] Opening FakeAppThatDoesNotExist (error handling)...")
res = open_app("FakeAppThatDoesNotExist12345")
test("Open fake app returns error", res, "failed to open")

# Test 3: Run a simple AppleScript (beep)
print("\n[1.3] Running AppleScript: beep...")
res = run_applescript("beep")
test("AppleScript beep", res, "successfully")

# Test 4: Run AppleScript that returns output (get volume)
print("\n[1.4] Running AppleScript: get volume settings...")
res = run_applescript("get volume settings")
test("AppleScript get volume", res, "output volume")

# Test 5: Run INVALID AppleScript (error handling)
print("\n[1.5] Running invalid AppleScript...")
res = run_applescript("this is not valid applescript at all $$$$")
test("Invalid AppleScript returns error", res, "failed")

# Test 6: Dispatcher with open_app action
print("\n[1.6] Dispatcher: execute_os_tool(open_app)...")
res = execute_os_tool(action="open_app", app_name="TextEdit")
test("Dispatcher open_app", res, "successfully opened")

# Test 7: Dispatcher with missing app_name
print("\n[1.7] Dispatcher: execute_os_tool(open_app) missing app_name...")
res = execute_os_tool(action="open_app")
test("Dispatcher missing app_name", res, "missing")

# Test 8: Dispatcher with run_applescript action
print("\n[1.8] Dispatcher: execute_os_tool(run_applescript)...")
res = execute_os_tool(action="run_applescript", script="beep")
test("Dispatcher run_applescript", res, "successfully")

# Test 9: Dispatcher with missing script
print("\n[1.9] Dispatcher: execute_os_tool(run_applescript) missing script...")
res = execute_os_tool(action="run_applescript")
test("Dispatcher missing script", res, "missing")

# Test 10: Dispatcher with unknown action
print("\n[1.10] Dispatcher: execute_os_tool(unknown_action)...")
res = execute_os_tool(action="fly_to_moon")
test("Dispatcher unknown action", res, "unknown action")


# ─────────────────────────────────────────────
# SECTION 2: Router Tool Interception (Regex parsing)
# ─────────────────────────────────────────────
print("\n" + "=" * 60)
print("SECTION 2: Router — Tool Tag Interception Logic")
print("=" * 60)

def simulate_router_interception(llm_output: str):
    """
    Simulates the exact same logic from router.py _get_response
    to test the <tool> tag interception without needing Ollama running.
    """
    text = llm_output
    
    tool_match = re.search(r"<tool>(.*?)</tool>", text, re.DOTALL | re.IGNORECASE)
    if tool_match:
        try:
            tool_payload = json.loads(tool_match.group(1).strip())
            action = tool_payload.get('action')
            if action in ['open_app', 'run_applescript']:
                execution_result = execute_os_tool(**tool_payload)
                return f"[Action Executed]: {execution_result}"
            else:
                return f"Attempted to execute local tool {action}, but it is not supported yet."
        except json.JSONDecodeError:
            return f"I tried to execute a tool, but the JSON format was invalid."
    
    # No tool tag found
    text = re.sub(r"<tool>.*?</tool>", "", text, flags=re.DOTALL).strip()
    return text if text else "No output."

# Test 11: Valid open_app tool tag
print("\n[2.1] Simulating LLM output with valid <tool> open_app...")
llm_out = 'Sure, I will open Safari for you. <tool>{"action": "open_app", "app_name": "Safari"}</tool>'
res = simulate_router_interception(llm_out)
test("Router intercepts open_app", res, "action executed")

# Test 12: Valid run_applescript tool tag
print("\n[2.2] Simulating LLM output with valid <tool> run_applescript...")
llm_out = '<tool>{"action": "run_applescript", "script": "beep"}</tool>'
res = simulate_router_interception(llm_out)
test("Router intercepts run_applescript", res, "action executed")

# Test 13: Unknown action in tool tag
print("\n[2.3] Simulating LLM output with unsupported action...")
llm_out = '<tool>{"action": "delete_hard_drive"}</tool>'
res = simulate_router_interception(llm_out)
test("Router blocks unknown action", res, "not supported yet")

# Test 14: Malformed JSON in tool tag
print("\n[2.4] Simulating LLM output with broken JSON in <tool>...")
llm_out = '<tool>{bad json here}</tool>'
res = simulate_router_interception(llm_out)
test("Router handles bad JSON", res, "invalid")

# Test 15: No tool tag at all (pure conversation)
print("\n[2.5] Simulating LLM output with no tool tag...")
llm_out = "Hello! I am Jarvis, your assistant."
res = simulate_router_interception(llm_out)
test("Router passes through conversation", res, "hello")

# Test 16: Tool tag with extra whitespace
print("\n[2.6] Simulating LLM output with whitespace in <tool> tag...")
llm_out = '<tool>  { "action" : "open_app" , "app_name" : "Notes" }  </tool>'
res = simulate_router_interception(llm_out)
test("Router handles whitespace in tool JSON", res, "action executed")


# ─────────────────────────────────────────────
# FINAL SUMMARY
# ─────────────────────────────────────────────
print("\n" + "=" * 60)
total = passed + failed
print(f"RESULTS: {passed}/{total} passed, {failed}/{total} failed")
if failed == 0:
    print("🎉 ALL TESTS PASSED — Phase 1 is verified!")
else:
    print(f"⚠️  {failed} test(s) need attention.")
print("=" * 60)

sys.exit(0 if failed == 0 else 1)
