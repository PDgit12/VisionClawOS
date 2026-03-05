from PIL import Image, ImageDraw, ImageFont
import math

class GridOverlay:
    def __init__(self, grid_size=100):
        self.grid_size = grid_size  # Size of each grid square in pixels

    def apply_grid(self, image_path, output_path=None):
        """Draws a coordinate grid over the image to assist the Vision Model."""
        import tempfile
        import os

        if not output_path:
            fd, output_path = tempfile.mkstemp(suffix=".png", prefix="grid_screen_")
            os.close(fd)

        try:
            img = Image.open(image_path)
            draw = ImageDraw.Draw(img)
            
            width, height = img.size
            
            # Draw vertical lines
            for x in range(0, width, self.grid_size):
                draw.line([(x, 0), (x, height)], fill="red", width=2)
                # Draw x-coordinate text at the top
                draw.text((x + 5, 5), str(x), fill="red")
                
            # Draw horizontal lines
            for y in range(0, height, self.grid_size):
                draw.line([(0, y), (width, y)], fill="red", width=2)
                # Draw y-coordinate text on the left
                draw.text((5, y + 5), str(y), fill="red")

            img.save(output_path, optimize=True, quality=85)
            # print(f"Grid applied. Saved to {output_path}")
            return output_path
        except Exception as e:
            print(f"Error applying grid: {e}")
            return None

if __name__ == "__main__":
    print("Testing grid overlay...")
    # Requires a base image to exist. Handled in the daemon.
