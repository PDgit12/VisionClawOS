import sys
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class UnifiedUICore:
    """
    The abstraction layer over native OS accessibility APIs.
    Determines the current operating system and routes commands to the 
    appropriate extractor (AXAPI for Mac, UIA for Windows, AT-SPI for Linux).
    If the native extractor fails, it triggers the Vision Fallback (Phase 2).
    """
    def __init__(self):
        self.os_type = sys.platform
        self.extractor = None
        self.vision_fallback = None
        
        # 1. Initialize Native Extractor (Fast-Path)
        if self.os_type == "darwin":
            try:
                from .ax_extractor import MacAccessibilityExtractor
                self.extractor = MacAccessibilityExtractor()
                logger.info("Successfully loaded macOS AXAPI Extractor.")
            except ImportError as e:
                logger.error(f"Failed to load macOS extractor dependencies: {e}")
        elif self.os_type == "win32":
            logger.warning("Windows UIA Extractor not yet implemented.")
        elif self.os_type == "linux":
            logger.warning("Linux AT-SPI Extractor not yet implemented.")
        else:
            logger.error(f"Unsupported OS environment: {self.os_type}")

        # 2. Initialize Vision Fallback (Slow-Path)
        try:
            from .vision_fallback import SetOfMarkVisionFallback
            self.vision_fallback = SetOfMarkVisionFallback()
            logger.info("Successfully loaded Vision Fallback Engine.")
        except ImportError as e:
            logger.error(f"Failed to load Vision Fallback dependencies: {e}")

    def check_permissions(self, prompt: bool = True) -> bool:
        if not self.extractor:
            return False
        if hasattr(self.extractor, 'check_permissions'):
            return self.extractor.check_permissions(prompt)
        return True

    def get_focused_window_tree(self) -> Optional[Dict[str, Any]]:
        """
        Extracts the programmatic JSON tree of the focused window.
        """
        if not self.extractor:
            logger.error("No OS extractor available.")
            return None
        return self.extractor.get_focused_window_tree()

    def find_element(self, query: str) -> Optional[Dict[str, Any]]:
        """
        [Tier 1 Fast-Path] Locates a specific element mathematically via native OS tree.
        """
        if not self.extractor:
            return None
            
        tree_val = self.get_focused_window_tree()
        if not tree_val:
            return None
            
        return self.extractor.find_element(tree_val, query)

    def hash_tree(self, tree_dict: Dict[str, Any]) -> str:
        """
        Creates a high-speed structural hash of the UI topology, bypassing volatile data.
        """
        if self.extractor and hasattr(self.extractor, 'hash_tree'):
            return self.extractor.hash_tree(tree_dict)
        return ""

    def inject_native_click(self, path: list) -> bool:
        """
        Bypasses mouse simulation, triggering deep OS click mechanisms on the specific element.
        """
        if self.extractor and hasattr(self.extractor, 'inject_native_click'):
            return self.extractor.inject_native_click(path)
        return False

    def generate_vision_grid(self) -> Optional[Dict[str, Any]]:
        """
        [Phase 8 Refactored]
        Generates the Set-Of-Mark grid overlay and returns the raw base64 image 
        plus spatial tag data to the higher-level Cognitive Brain (Action Agent/ZeroClaw).
        *GUARANTEE: Uses Screen Recording ONLY. Zero camera/webcam access.*
        """
        if not self.vision_fallback:
            logger.error("Vision Fallback Engine not initialized.")
            return None
            
        logger.info("Triggering Tier 2 Vision Capture for ZeroClaw.")
        
        # 1. Capture Raw Screen
        raw_img_path = self.vision_fallback.capture_screen()
        
        if not raw_img_path:
            logger.error("Screen capture failed.")
            return None
            
        # 2. Apply Mathematical Grid (Set-of-Mark)
        grid_data = self.vision_fallback.generate_grid_overlay(raw_img_path, grid_size=100)
        
        if not grid_data:
            logger.error("Grid Generation failed.")
            return None
            
        # 3. Read image to base64 for the VLM payload
        import base64
        import os
        try:
            with open(grid_data['annotated_image_path'], "rb") as image_file:
                encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
        finally:
            # Clean up the annotated grid image from disk immediately after reading
            if os.path.exists(grid_data['annotated_image_path']):
                try:
                    os.remove(grid_data['annotated_image_path'])
                except OSError:
                    pass

            # Clean up the raw captured image immediately after the grid is applied and processed
            if raw_img_path and os.path.exists(raw_img_path):
                try:
                    os.remove(raw_img_path)
                except OSError:
                    pass
            
        grid_data['base64_image'] = encoded_string
        return grid_data

    def find_element_vision_fallback(self, query: str) -> Optional[Dict[str, Any]]:
        """
        [Phase 2 Tests] Simulates a fallback by generating the grid and mocking a VLM response.
        """
        grid_data = self.generate_vision_grid()
        if not grid_data:
            return None

        tags = grid_data.get('tags', {})
        if not tags:
            return None

        # Mock VLM response for testing: pick the first tag
        target_tag = list(tags.keys())[0]
        coords = tags[target_tag]

        return {
            "tag_matched": target_tag,
            "click_target": coords,
            "base64_image_length": len(grid_data.get('base64_image', ''))
        }
