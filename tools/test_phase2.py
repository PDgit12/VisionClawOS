"""
Phase 2 Integration Test + Security Audit — Full Pipeline
Tests router interception with browser actions, security blocks, and edge cases.
"""
import logging
import sys
import os
import json
import re

logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")

sys.path.append(os.path.dirname(__file__))
from os_controller import execute_os_tool
from browser_controller import execute_browser_tool

passed = 0
failed = 0

def test(name, result, must_contain=None, must_not_contain=None):
    global passed, failed
    ok = True
    reason = ""
    if must_contain and must_contain.lower() not in result.lower():
        ok = False
        reason = f"Expected '{must_contain}'"
    if must_not_contain and must_not_contain.lower() in result.lower():
        ok = False
        reason = f"Should NOT contain '{must_not_contain}'"
    status = "✅ PASS" if ok else "❌ FAIL"
    print(f"  {status} | {name}")
    if not ok:
        print(f"         Reason: {reason}")
        print(f"         Output: '{result[:200]}'")
        failed += 1
    else:
        passed += 1

def simulate_router(llm_output: str):
    """Mirrors the exact router.py tool interception logic."""
    text = llm_output
    tool_match = re.search(r"<tool>(.*?)</tool>", text, re.DOTALL | re.IGNORECASE)
    if tool_match:
        try:
            tool_payload = json.loads(tool_match.group(1).strip())
            action = tool_payload.get('action')
            if action in ['open_app', 'run_applescript']:
                execution_result = execute_os_tool(**tool_payload)
                return f"[Action Executed]: {execution_result}"
            elif action in ['navigate', 'extract_text', 'snapshot', 'click', 'type', 'press_key', 'health']:
                execution_result = execute_browser_tool(**tool_payload)
                return f"[Action Executed]: {execution_result}"
            else:
                return f"Attempted to execute local tool {action}, but it is not supported yet."
        except json.JSONDecodeError:
            return f"I tried to execute a tool, but the JSON format was invalid."
    text = re.sub(r"<tool>.*?</tool>", "", text, flags=re.DOTALL).strip()
    return text if text else "No output."


# ══════════════════════════════════════════
# SECTION 1: Router → Browser Integration
# ══════════════════════════════════════════
print("\n" + "=" * 65)
print("PHASE 2 INTEGRATION TEST")
print("=" * 65)

print("\n[1.1] Router intercepts navigate action...")
llm = '<tool>{"action": "navigate", "url": "https://example.com"}</tool>'
res = simulate_router(llm)
test("Router → navigate", res, must_contain="action executed")

print("\n[1.2] Router intercepts extract_text action...")
llm = '<tool>{"action": "extract_text"}</tool>'
res = simulate_router(llm)
test("Router → extract_text", res, must_contain="action executed")

print("\n[1.3] Router intercepts snapshot action...")
llm = '<tool>{"action": "snapshot"}</tool>'
res = simulate_router(llm)
test("Router → snapshot", res, must_contain="action executed")

print("\n[1.4] Router still routes OS actions...")
llm = '<tool>{"action": "open_app", "app_name": "Calculator"}</tool>'
res = simulate_router(llm)
test("Router → OS open_app still works", res, must_contain="action executed")

print("\n[1.5] Router handles mixed text + tool...")
llm = 'Let me check that website for you. <tool>{"action": "navigate", "url": "https://example.com"}</tool>'
res = simulate_router(llm)
test("Router handles mixed text+tool", res, must_contain="action executed")

print("\n[1.6] Router passthrough for conversation...")
llm = "Hello! How can I help you today?"
res = simulate_router(llm)
test("Router passthrough", res, must_contain="hello")


# ══════════════════════════════════════════
# SECTION 2: Security Audit — Browser
# ══════════════════════════════════════════
print("\n" + "=" * 65)
print("PHASE 2 SECURITY AUDIT")
print("=" * 65)

print("\n[2.1] Block file:// via router...")
llm = '<tool>{"action": "navigate", "url": "file:///etc/passwd"}</tool>'
res = simulate_router(llm)
test("Block file:// via router", res, must_contain="blocked")

print("\n[2.2] Block javascript: via router...")
llm = '<tool>{"action": "navigate", "url": "javascript:alert(document.cookie)"}</tool>'
res = simulate_router(llm)
test("Block javascript: via router", res, must_contain="blocked")

print("\n[2.3] Block localhost via router...")
llm = '<tool>{"action": "navigate", "url": "http://localhost:8080/admin"}</tool>'
res = simulate_router(llm)
test("Block localhost via router", res, must_contain="blocked")

print("\n[2.4] Block 127.0.0.1 via router...")
llm = '<tool>{"action": "navigate", "url": "http://127.0.0.1:9867/debug"}</tool>'
res = simulate_router(llm)
test("Block 127.x via router", res, must_contain="blocked")

print("\n[2.5] Block private IP 192.168 via router...")
llm = '<tool>{"action": "navigate", "url": "http://192.168.0.1/admin"}</tool>'
res = simulate_router(llm)
test("Block private IP via router", res, must_contain="blocked")

print("\n[2.6] Block data: scheme via router...")
llm = '<tool>{"action": "navigate", "url": "data:text/html,<script>alert(1)</script>"}</tool>'
res = simulate_router(llm)
test("Block data: via router", res, must_contain="blocked")

print("\n[2.7] Invalid element ref via router...")
llm = '<tool>{"action": "click", "ref": "../../etc"}</tool>'
res = simulate_router(llm)
test("Invalid ref blocked", res, must_contain="invalid")

print("\n[2.8] Blocked key via router...")
llm = '<tool>{"action": "press_key", "key": "F12"}</tool>'
res = simulate_router(llm)
test("F12 key blocked", res, must_contain="not allowed")

print("\n[2.9] Unknown browser action via router...")
llm = '<tool>{"action": "eval_js", "code": "alert(1)"}</tool>'
res = simulate_router(llm)
test("Unknown action blocked", res, must_contain="not supported")

print("\n[2.10] OS security still enforced — sudo via router...")
llm = '<tool>{"action": "run_applescript", "script": "do shell script \\"sudo rm -rf /\\""}</tool>'
res = simulate_router(llm)
test("OS security still enforced", res, must_contain="blocked")


# ══════════════════════════════════════════
# RESULTS
# ══════════════════════════════════════════
print("\n" + "=" * 65)
total = passed + failed
print(f"PHASE 2 RESULTS: {passed}/{total} passed, {failed}/{total} failed")
if failed == 0:
    print("🔒🎉 ALL PHASE 2 TESTS PASSED — Integration + Security verified!")
else:
    print(f"⚠️  {failed} test(s) need attention.")
print("=" * 65)

sys.exit(0 if failed == 0 else 1)
