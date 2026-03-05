import logging
logging.basicConfig(level=logging.INFO)

from os_controller import execute_os_tool

print("--- Test 1: Opening an App (Calculator) ---")
res1 = execute_os_tool("open_app", app_name="Calculator")
print(res1)

print("\n--- Test 2: Running AppleScript (Beep) ---")
# Simple AppleScript to beep
res2 = execute_os_tool("run_applescript", script="beep")
print(res2)
