import subprocess
import os
import json
from PIL import Image, ImageDraw, ImageFont
import uuid

class SetOfMarkVisionFallback:
    """
    Tier 2 Slow-Path: When the native OS accessibility tree fails (e.g. video games, 
    custom electron apps, heavily obfuscated WebGL), we fallback to Vision.
    
    This module takes screenshots, applies a 'Set of Mark' (SoM) or Grid overlay, 
    so that a Vision Language Model (VLM) can accurately declare a numeric coordinate 
    rather than hallucinating screen percentages.
    """
    
    def __init__(self, output_dir="/tmp/visionclaw_buffers"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)
        
    def capture_screen(self, filename="raw_screenshot.png") -> str:
        """
        Uses the high-performance cross-platform 'mss' library to grab pixel-perfect screenshots.
        Returns the absolute filepath to the captured image.
        """
        import mss
        import mss.tools
        
        path = os.path.join(self.output_dir, filename)
        with mss.mss() as sct:
            # Grab the primary monitor (index 1 is primary, index 0 is all monitors stitched)
            monitor = sct.monitors[1]
            sct_img = sct.grab(monitor)
            mss.tools.to_png(sct_img.rgb, sct_img.size, output=path)
            
        return path
        
    def generate_grid_overlay(self, image_path: str, grid_size: int = 50, output_name="grid_screenshot.png") -> dict:
        """
        Takes the raw screenshot and draws a coordinate grid over it.
        Assigns an alphanumeric tag to each grid intersection or region.
        
        Returns a dict containing the path to the annotated image and the grid mapping.
        """
        try:
            img = Image.open(image_path).convert("RGBA")
        except FileNotFoundError:
            return None
            
        width, height = img.size
        
        # Create an overlay layer
        overlay = Image.new("RGBA", img.size, (255, 255, 255, 0))
        draw = ImageDraw.Draw(overlay)
        
        mappings = {}
        tag_index = 0
        
        # Draw grid lines and tags
        for x in range(0, width, grid_size):
            draw.line([(x, 0), (x, height)], fill=(255, 0, 0, 80), width=1)
            for y in range(0, height, grid_size):
                if x == 0: # Only draw horizontal lines once per row iteration
                    draw.line([(0, y), (width, y)], fill=(255, 0, 0, 80), width=1)
                
                # Tag center of each grid square
                center_x = x + (grid_size // 2)
                center_y = y + (grid_size // 2)
                tag = f"{tag_index}"
                
                # Try to use a default font, fallback to standard if not found
                try:
                    font = ImageFont.truetype("Arial", 12)
                except:
                    font = ImageFont.load_default()
                
                # Draw a tiny black box behind text for visibility
                text_bbox = draw.textbbox((center_x, center_y), tag, font=font)
                draw.rectangle(text_bbox, fill=(0, 0, 0, 180))
                draw.text((center_x, center_y), tag, fill=(255, 255, 255, 255), font=font)
                
                mappings[tag] = {"x": center_x, "y": center_y}
                tag_index += 1
                
        # Composite the raw image with the grid overlay
        combined = Image.alpha_composite(img, overlay)
        final_path = os.path.join(self.output_dir, output_name)
        
        # Convert back to RGB for standard png saving
        combined = combined.convert("RGB")
        combined.save(final_path)
        
        return {
            "annotated_image_path": final_path,
            "grid_size": grid_size,
            "tags": mappings
        }

if __name__ == "__main__":
    som = SetOfMarkVisionFallback()
    print("Capturing primary screen...")
    raw_img = som.capture_screen()
    print(f"Captured to {raw_img}")
    
    print("Applying Set-of-Mark Grid overlay...")
    result = som.generate_grid_overlay(raw_img, grid_size=150) # Large grid for faster testing visibility
    
    print(f"Overlay created at: {result['annotated_image_path']}")
    print(f"Total interactive regions identified: {len(result['tags'])}")
