import sys
import os
import time
import pprint

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agent_os.ax_extractor import MacAccessibilityExtractor

def test_native_injection():
    print("--- Phase 7: Deep Kernel Native Element Injection Test ---")

    import sys
    if sys.platform != "darwin":
        print("SKIP: Phase 7 is a macOS-only feature (pyobjc). Skipping test on Linux/Windows.")
        return

    extractor = MacAccessibilityExtractor()
    
    if not extractor.check_permissions(prompt=False):
        print("FAIL: Missing Accessibility Permissions.")
        sys.exit(1)
        
    print("[0] Spawning isolated Calculator instance for safe testing grounds...")
    import subprocess
    subprocess.run(["open", "-a", "Calculator"])
    time.sleep(2)  # Wait for it to launch
    
    print("\n[1] Extracting Live AX Tree...")
    tree = extractor.get_focused_window_tree()
    if not tree:
        print("FAIL: Could not grab tree. Make sure Calculator focused properly.")
        sys.exit(1)
        
    print(f"    -> Active App: {tree['app_name']}")
    
    print("\n[2] Hashing Topology...")
    topology_hash = extractor.hash_tree(tree)
    print(f"    -> Structural Hash: {topology_hash}")
    
    # Try to find a clickable button or menu
    print("\n[3] Searching for an interactive element (e.g. '7' button)...")
    
    target_node = extractor.find_element(tree, "7")
    if not target_node:
        # Fallback to search for anything with role "AXButton"
        target_node = extractor.find_element(tree, "AXButton")
        
    if not target_node:
        print("FAIL: Could not find any button in the active window to click.")
        sys.exit(1)
        
    print("    -> Found Target Element:")
    pprint.pprint(target_node)
    
    ax_path = target_node.get("path")
    if not ax_path:
        print("FAIL: Node has no AX Pathway index map.")
        sys.exit(1)
        
    print(f"\n[4] Firing Native Injection via Path Array {ax_path}...")
    success = extractor.inject_native_click(ax_path)
    
    if success:
        print("\nSUCCESS: Native `AXPress` executed via OS hooks, bypassing pyautogui completely!")
    else:
        print("\nFAIL: Native `AXPress` rejected.")

if __name__ == "__main__":
    test_native_injection()
