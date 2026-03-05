import sys
import json
import logging
from typing import Dict, Any, Optional

try:
    import objc
    from AppKit import NSWorkspace
    from ApplicationServices import (
        AXIsProcessTrustedWithOptions,
        kAXTrustedCheckOptionPrompt,
        AXUIElementCreateApplication,
        AXUIElementCopyAttributeValue,
        kAXFocusedWindowAttribute,
        kAXWindowsAttribute,
        kAXChildrenAttribute,
        kAXRoleAttribute,
        kAXTitleAttribute,
        kAXPositionAttribute,
        kAXSizeAttribute,
        AXValueGetValue,
        kAXValueCGPointType,
        kAXValueCGSizeType,
        AXUIElementPerformAction,
    )
    MACOS_SUPPORTED = True
except ImportError:
    MACOS_SUPPORTED = False

logger = logging.getLogger(__name__)

class MacAccessibilityExtractor:
    """
    Tier 1 Fast-Path: Extracts the native macOS Accessibility Tree (AXAPI)
    to provide mathematically deterministic UI coordinates without Vision LLMs.
    """
    
    def __init__(self):
        if not MACOS_SUPPORTED:
            raise RuntimeError("macOS Accessibility libraries (pyobjc) not found. Cannot instantiate MacAccessibilityExtractor.")
            
    def check_permissions(self, prompt: bool = True) -> bool:
        """
        Check if the current terminal/app has macOS Accessibility permissions.
        If prompt=True, macOS will display the security dialog if permission is missing.
        """
        options = {kAXTrustedCheckOptionPrompt: prompt}
        return AXIsProcessTrustedWithOptions(options)
        
    def _get_ax_attribute(self, element: Any, attribute: str) -> Any:
        error, value = AXUIElementCopyAttributeValue(element, attribute, None)
        if error == 0:
            return value
        return None

    def _extract_bounds(self, element: Any) -> Dict[str, float]:
        position_val = self._get_ax_attribute(element, kAXPositionAttribute)
        size_val = self._get_ax_attribute(element, kAXSizeAttribute)
        
        bounds = {}
        if position_val:
            success, point = AXValueGetValue(position_val, kAXValueCGPointType, None)
            if success:
                bounds['x'] = point.x
                bounds['y'] = point.y
                
        if size_val:
            success, size = AXValueGetValue(size_val, kAXValueCGSizeType, None)
            if success:
                bounds['width'] = size.width
                bounds['height'] = size.height
                
        if 'x' in bounds and 'width' in bounds:
            bounds['center_x'] = bounds['x'] + bounds['width'] / 2
            bounds['center_y'] = bounds['y'] + bounds['height'] / 2
            
        return bounds

    def _build_tree(self, element: Any, path: list = None, depth: int = 0, max_depth: int = 15) -> Optional[Dict[str, Any]]:
        """
        Recursively extract the UI tree starting from the given AXUIElement.
        Tracks the child index path to enable later O(1) native injection.
        """
        path = path or []
        if depth > max_depth:
            return None
            
        role = self._get_ax_attribute(element, kAXRoleAttribute)
        title = self._get_ax_attribute(element, kAXTitleAttribute)
        bounds = self._extract_bounds(element)
        
        # We only care about nodes that have a distinct role
        if not role:
            return None
            
        node = {
            'role': str(role) if role else None,
            'title': str(title) if title else None,
            'bounds': bounds,
            'path': path
        }
        
        children_val = self._get_ax_attribute(element, kAXChildrenAttribute)
        if children_val:
            node['children'] = []
            for i, child in enumerate(children_val):
                child_node = self._build_tree(child, path + [i], depth + 1, max_depth)
                if child_node:
                    node['children'].append(child_node)
                    
        return node

    def get_focused_window_tree(self) -> Optional[Dict[str, Any]]:
        """
        Gets the programmatic UI tree of the currently focused window of the frontmost application.
        """
        workspace = NSWorkspace.sharedWorkspace()
        active_app = workspace.frontmostApplication()
        
        if not active_app:
            logger.error("Could not determine frontmost application.")
            return None
            
        pid = active_app.processIdentifier()
        app_name = active_app.localizedName()
        
        app_element = AXUIElementCreateApplication(pid)
        window = self._get_ax_attribute(app_element, kAXFocusedWindowAttribute)
        
        if not window:
            logger.warning(f"No explicitly focused window for {app_name}. Attempting to grab first window.")
            windows = self._get_ax_attribute(app_element, kAXWindowsAttribute)
            if windows and len(windows) > 0:
                window = windows[0]
            else:
                logger.error(f"No windows found for {app_name}.")
                return None
                
        tree = self._build_tree(window)
        return {
            "app_name": str(app_name),
            "pid": pid,
            "tree": tree
        }

    def _search_generator(self, node: Dict[str, Any], query: str) -> Any:
        # Check current node
        title = node.get('title')
        role = node.get('role')
        
        # Simple case-insensitive substring match
        if title and query.lower() in title.lower():
            yield node
            
        # Also match by role if they explicitly ask for an "AXButton" or similar
        if role and query.lower() in role.lower():
            yield node
            
        # Recurse children
        for child in node.get('children', []):
            yield from self._search_generator(child, query)
            
    def find_element(self, tree: Dict[str, Any], query: str) -> Optional[Dict[str, Any]]:
        """
        Searches the extracted UI tree for an element matching the query (title or role).
        Returns the first matching element's node data, or None if not found.
        """
        if not tree or 'tree' not in tree or not tree['tree']:
            return None
            
        for match in self._search_generator(tree['tree'], query):
            return match
            
        return None

    def hash_tree(self, tree_dict: Dict[str, Any]) -> str:
        """
        Creates a deterministic high-speed hash of the UI topology.
        Strips out volatile coordinates and dynamic text (like clocks or web areas) 
        so the structural state of the app can be reliably identified.
        """
        import hashlib
        def simplify(node):
            if not node: return None
            role = node.get("role", "")
            title = node.get("title", "")
            
            # Exclude highly dynamic titles from hash (e.g. browser active page or chat history)
            if role in ["AXWebArea", "AXScrollArea", "AXStaticText"]:
                title = ""
                
            return {
                "r": role,
                "t": title,
                "c": [simplify(c) for c in node.get("children", []) if c]
            }
            
        if "tree" in tree_dict:
            simplified = simplify(tree_dict["tree"])
            tree_str = json.dumps(simplified, sort_keys=True)
            return hashlib.md5(tree_str.encode('utf-8')).hexdigest()
        return ""

    def inject_native_click(self, path: list) -> bool:
        """
        Bypasses `pyautogui` brute-force mouse simulation completely.
        Traverses the live macOS Accessibility tree kernel using the saved path indices,
        and triggers a native OS-level 'AXPress' on the specific UI Element bounds.
        """
        workspace = NSWorkspace.sharedWorkspace()
        active_app = workspace.frontmostApplication()
        if not active_app: return False
            
        pid = active_app.processIdentifier()
        app_element = AXUIElementCreateApplication(pid)
        
        # Determine the root window 
        window = self._get_ax_attribute(app_element, kAXFocusedWindowAttribute)
        if not window:
            windows = self._get_ax_attribute(app_element, kAXWindowsAttribute)
            if windows and len(windows) > 0:
                window = windows[0]
            else:
                return False
                
        # Traverse the tree dynamically in O(H) time using the array offsets path
        current_element = window
        for index in path:
            children = self._get_ax_attribute(current_element, kAXChildrenAttribute)
            if not children or index >= len(children):
                logger.error(f"Native Injection Failed: Topology mismatch at depth. Cannot traverse to index {index}.")
                return False
            current_element = children[index]
            
        # Fire the native OS execution command on the target object
        error = AXUIElementPerformAction(current_element, "AXPress")
        if error == 0:
            logger.info("Successfully executed native AXPress injection.")
            return True
        else:
            logger.error(f"Native AXPress injection failed with OS code: {error}")
            return False

if __name__ == "__main__":
    extractor = MacAccessibilityExtractor()
    if not extractor.check_permissions(prompt=False):
        print("Accessibility permissions missing. Cannot extract.")
        sys.exit(1)
        
    tree_data = extractor.get_focused_window_tree()
    if tree_data:
        print(json.dumps(tree_data, indent=2))
    else:
        print("Failed to extract tree.")
