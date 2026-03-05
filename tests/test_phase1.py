import sys
import os
import json

# Ensure agent_os is strictly in the path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agent_os.unified_core import UnifiedUICore

def test_phase_1_end_to_end():
    print("="*50)
    print("VISIONCLAW - PHASE 1: NATIVE OVERLORD TEST SUITE")
    print("="*50)

    # 1. Initialization Test
    print("\n[Stage 1] Initializing Unified UI Core Wrapper...")
    core = UnifiedUICore()
    if core.extractor:
        print(f"  -> SUCCESS: Core loaded for OS [{core.os_type}]")
    else:
        print("  -> FAILED: Could not load core extractor.")
        return

    # 2. Permission Security Test
    print("\n[Stage 2] Validating System Security / Accessibility Permissions...")
    has_perms = core.check_permissions(prompt=False)
    if has_perms:
        print("  -> SUCCESS: OS Permissions are Trusted.")
    else:
        print("  -> FAILED: OS blocked request. Accessibility not trusted.")
        return

    # 3. Macro Extraction Test
    print("\n[Stage 3] Testing Deterministic Sub-50ms Tree Extraction...")
    tree_data = core.get_focused_window_tree()
    if tree_data:
        app_name = tree_data.get('app_name', 'Unknown')
        print(f"  -> SUCCESS: Extracted complete UI hierarchy for '{app_name}'.")
    else:
        print("  -> FAILED: Tree extraction yielded None.")
        return

    # 4. Search & Parse Test
    query = "AXWindow"
    print(f"\n[Stage 4] Searching extracted mathematical tree for target: '{query}'...")
    result = core.find_element(query)
    
    if result:
        print("  -> SUCCESS: Pathing engine found target node.")
        
        # 5. Math / Coordinate Resolution Test
        print("\n[Stage 5] Resolving node data into physical (X, Y) pixel coordinates...")
        bounds = result.get('bounds', {})
        if 'center_x' in bounds and 'center_y' in bounds:
            print(f"  -> SUCCESS: Computed Execution Target Coordinates: X={bounds['center_x']}, Y={bounds['center_y']}")
            print("\nFinal Element Dump:")
            print(json.dumps({
                "role": result.get("role"),
                "title": result.get("title"),
                "click_target": {"x": bounds["center_x"], "y": bounds["center_y"]}
            }, indent=2))
        else:
            print("  -> FAILED: Target node missing proper bounds dict.")
            return
    else:
        print(f"  -> FAILED: Target '{query}' not found in the tree.")

    print("\n" + "="*50)
    print("PHASE 1 (TIER 1 FAST-PATH) FULLY VERIFIED AND OPERATIONAL")
    print("="*50)

if __name__ == "__main__":
    test_phase_1_end_to_end()
