#!/usr/bin/env python3
"""
VECTOR-STYLE CONVERTER FOR ENGRAVING
White background + Navy blue drawing
"""

import os
import sys
import numpy as np
from PIL import Image, ImageEnhance

try:
    import cv2
except:
    print("❌ Install OpenCV: pip install opencv-python")
    sys.exit(1)


def convert(input_path, output_dir="output", color=(28, 53, 94), invert=True):
    """
    Convert image to vector-style for engraving
    
    Args:
        input_path: Input image
        output_dir: Output folder
        color: Drawing color (default navy blue)
        invert: True = white bg + colored drawing, False = colored bg + white drawing
    """
    
    os.makedirs(output_dir, exist_ok=True)
    
    print(f"""
╔═══════════════════════════════════════════════════════════╗
║   VECTOR-STYLE ENGRAVING CONVERTER                        ║
╚═══════════════════════════════════════════════════════════╝

Input: {input_path}
Mode: {'White BG + Blue Drawing' if invert else 'Blue BG + White Drawing'}
""")
    
    # Load
    print("1. Loading image...")
    img = cv2.imread(input_path)
    if img is None:
        print(f"❌ Cannot read: {input_path}")
        return
    
    h, w = img.shape[:2]
    print(f"   Size: {w}x{h}")
    
    # Convert to grayscale
    print("2. Converting to grayscale...")
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # Reduce noise while keeping edges
    print("3. Reducing noise...")
    denoised = cv2.bilateralFilter(gray, 9, 75, 75)
    
    # Enhance contrast with CLAHE
    print("4. Enhancing contrast...")
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(denoised)
    
    # Apply Otsu's threshold (auto-determines best threshold)
    print("5. Creating two-tone image...")
    _, binary = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    # Clean up with morphological operations
    print("6. Cleaning up edges...")
    kernel = np.ones((2, 2), np.uint8)
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel, iterations=1)
    binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel, iterations=1)
    
    # Apply colors
    print("7. Applying colors...")
    output = np.zeros((h, w, 3), dtype=np.uint8)
    
    if invert:
        # WHITE background, COLORED drawing (for engraving)
        output[:] = (255, 255, 255)  # White background
        output[binary == 0] = color  # Dark areas become colored
    else:
        # COLORED background, WHITE drawing 
        output[:] = color  # Colored background
        output[binary == 255] = (255, 255, 255)  # Light areas become white
    
    # Save
    print("\n8. Saving outputs...")
    
    # Convert RGB to BGR for OpenCV
    output_bgr = cv2.cvtColor(output, cv2.COLOR_RGB2BGR)
    
    png_path = os.path.join(output_dir, "output.png")
    cv2.imwrite(png_path, output_bgr)
    print(f"   ✓ PNG: {png_path}")
    
    jpg_path = os.path.join(output_dir, "output.jpg")
    cv2.imwrite(jpg_path, output_bgr, [cv2.IMWRITE_JPEG_QUALITY, 95])
    print(f"   ✓ JPG: {jpg_path}")
    
    # EPS
    pil_img = Image.fromarray(output)
    eps_path = os.path.join(output_dir, "output.eps")
    pil_img.save(eps_path, 'EPS')
    print(f"   ✓ EPS: {eps_path}")
    
    print(f"""
╔═══════════════════════════════════════════════════════════╗
║   ✓ DONE! Check: {output_dir}/output.png
╚═══════════════════════════════════════════════════════════╝
""")


def main():
    if len(sys.argv) < 2:
        print("""
Usage: python app.py <image> [options]

Options:
  --output DIR     Output folder (default: output)
  --color R,G,B    Drawing color (default: 28,53,94 navy blue)
  --no-invert      Blue background with white drawing (like your uploaded image)

Examples:
  python app.py photo.jpg                    # White BG + Blue drawing
  python app.py photo.jpg --no-invert        # Blue BG + White drawing
  python app.py photo.jpg --color 0,0,0      # White BG + Black drawing
""")
        sys.exit(1)
    
    input_path = sys.argv[1]
    output_dir = "output"
    color = (28, 53, 94)
    invert = True  # Default: white bg + blue drawing
    
    i = 2
    while i < len(sys.argv):
        if sys.argv[i] == '--output' and i+1 < len(sys.argv):
            output_dir = sys.argv[i+1]
            i += 2
        elif sys.argv[i] == '--color' and i+1 < len(sys.argv):
            r,g,b = map(int, sys.argv[i+1].split(','))
            color = (r,g,b)
            i += 2
        elif sys.argv[i] == '--no-invert':
            invert = False
            i += 1
        else:
            i += 1
    
    if not os.path.exists(input_path):
        print(f"❌ File not found: {input_path}")
        sys.exit(1)
    
    convert(input_path, output_dir, color, invert)


if __name__ == "__main__":
    main()
