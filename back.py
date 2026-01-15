#!/usr/bin/env python3
"""
EPS to Image Converter
Converts EPS files to PNG, JPG, or other image formats
Supports both raster EPS and vector EPS files
"""

from PIL import Image
import numpy as np
import re
import sys
import os

def eps_to_image(input_path, output_path=None, output_format='PNG', dpi=300):
    """
    Convert EPS file to image format
    
    Args:
        input_path: Path to input EPS file
        output_path: Path for output image (optional)
        output_format: Output format ('PNG', 'JPG', 'JPEG', 'BMP', 'TIFF')
        dpi: Resolution for rendering (default 300)
    
    Returns:
        bool: True if successful, False otherwise
    """
    
    # Set output path if not provided
    if output_path is None:
        base = os.path.splitext(input_path)[0]
        output_path = f"{base}.{output_format.lower()}"
    
    print(f"Converting: {input_path}")
    print(f"Output: {output_path}")
    
    # Try method 1: Parse EPS directly (for simple raster EPS)
    try:
        image_data = parse_eps_file(input_path)
        if image_data:
            width, height, pixel_data = image_data
            img = Image.fromarray(pixel_data.astype('uint8'), 'RGB')
            
            # Save image
            if output_format.upper() in ['JPG', 'JPEG']:
                img.save(output_path, format='JPEG', quality=95)
            else:
                img.save(output_path, format=output_format)
            
            print(f"✓ Successfully converted to: {output_path}")
            print(f"  Dimensions: {width}x{height} pixels")
            return True
    except Exception as e:
        print(f"Direct parsing failed: {e}")
    
    # Method 2: Use PIL's built-in EPS support (requires Ghostscript)
    try:
        img = Image.open(input_path)
        img.load(scale=dpi/72)  # Scale based on DPI
        
        # Convert to RGB if necessary
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        # Save image
        if output_format.upper() in ['JPG', 'JPEG']:
            img.save(output_path, format='JPEG', quality=95)
        else:
            img.save(output_path, format=output_format)
        
        print(f"✓ Successfully converted to: {output_path}")
        print(f"  Dimensions: {img.width}x{img.height} pixels")
        return True
        
    except Exception as e:
        print(f"PIL conversion failed: {e}")
        print("\nNote: For complex EPS files, Ghostscript must be installed.")
        print("Install Ghostscript: https://www.ghostscript.com/download.html")
    
    # Method 3: Use Ghostscript directly via command line
    try:
        return convert_with_ghostscript(input_path, output_path, output_format, dpi)
    except Exception as e:
        print(f"Ghostscript conversion failed: {e}")
    
    print("\n✗ All conversion methods failed.")
    return False

def parse_eps_file(input_path):
    """
    Parse EPS file and extract embedded raster image data
    
    Args:
        input_path: Path to EPS file
    
    Returns:
        tuple: (width, height, pixel_array) or None if parsing fails
    """
    
    try:
        with open(input_path, 'r', encoding='latin-1') as f:
            eps_content = f.read()
    except Exception as e:
        print(f"Error reading file: {e}")
        return None
    
    try:
        # Extract BoundingBox to get dimensions
        bbox_match = re.search(r'%%BoundingBox:\s*(\d+)\s+(\d+)\s+(\d+)\s+(\d+)', eps_content)
        if not bbox_match:
            print("Could not find BoundingBox")
            return None
        
        x1, y1, x2, y2 = map(int, bbox_match.groups())
        width = x2 - x1
        height = y2 - y1
        
        print(f"Found BoundingBox: {width}x{height}")
        
        # Extract hex image data from colorimage operator
        colorimage_match = re.search(r'colorimage\s+([\s\S]*?)\s*grestore', eps_content)
        if not colorimage_match:
            print("Could not find colorimage data")
            return None
        
        hex_data = colorimage_match.group(1)
        hex_data = re.sub(r'\s', '', hex_data)  # Remove all whitespace
        
        print(f"Extracting {len(hex_data)} hex characters...")
        
        # Convert hex string to RGB pixel array
        pixels = np.zeros((height, width, 3), dtype=np.uint8)
        
        hex_index = 0
        for y in range(height):
            for x in range(width):
                if hex_index + 6 <= len(hex_data):
                    r = int(hex_data[hex_index:hex_index+2], 16)
                    g = int(hex_data[hex_index+2:hex_index+4], 16)
                    b = int(hex_data[hex_index+4:hex_index+6], 16)
                    pixels[y, x] = [r, g, b]
                    hex_index += 6
                else:
                    break
        
        print(f"✓ Successfully parsed EPS image data")
        return (width, height, pixels)
        
    except Exception as e:
        print(f"Parse error: {e}")
        return None

def convert_with_ghostscript(input_path, output_path, output_format, dpi):
    """
    Convert EPS using Ghostscript command line tool
    
    Args:
        input_path: Path to input EPS file
        output_path: Path for output image
        output_format: Output format
        dpi: Resolution
    
    Returns:
        bool: True if successful
    """
    import subprocess
    
    # Map format to Ghostscript device
    device_map = {
        'PNG': 'png16m',
        'JPG': 'jpeg',
        'JPEG': 'jpeg',
        'TIFF': 'tiff24nc',
        'BMP': 'bmp16m'
    }
    
    device = device_map.get(output_format.upper(), 'png16m')
    
    # Ghostscript command
    gs_cmd = [
        'gs',
        '-dSAFER',
        '-dBATCH',
        '-dNOPAUSE',
        '-dEPSCrop',
        f'-sDEVICE={device}',
        f'-r{dpi}',
        f'-sOutputFile={output_path}',
        input_path
    ]
    
    print(f"Running Ghostscript with DPI={dpi}...")
    
    try:
        result = subprocess.run(gs_cmd, 
                              capture_output=True, 
                              text=True, 
                              timeout=30)
        
        if result.returncode == 0:
            print(f"✓ Successfully converted with Ghostscript")
            
            # Get image info
            img = Image.open(output_path)
            print(f"  Dimensions: {img.width}x{img.height} pixels")
            return True
        else:
            print(f"Ghostscript error: {result.stderr}")
            return False
            
    except FileNotFoundError:
        print("Ghostscript not found. Please install it:")
        print("  Windows: https://www.ghostscript.com/download.html")
        print("  Mac: brew install ghostscript")
        print("  Linux: sudo apt-get install ghostscript")
        return False
    except subprocess.TimeoutExpired:
        print("Ghostscript conversion timed out")
        return False
    except Exception as e:
        print(f"Ghostscript execution error: {e}")
        return False

def batch_convert(input_dir, output_dir=None, output_format='PNG', dpi=300):
    """
    Batch convert all EPS files in a directory
    
    Args:
        input_dir: Directory containing EPS files
        output_dir: Directory for output images (optional, defaults to input_dir)
        output_format: Output format
        dpi: Resolution
    """
    
    if output_dir is None:
        output_dir = input_dir
    
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)
    
    # Find all EPS files
    eps_files = [f for f in os.listdir(input_dir) if f.lower().endswith('.eps')]
    
    if not eps_files:
        print(f"No EPS files found in {input_dir}")
        return
    
    print(f"Found {len(eps_files)} EPS file(s)")
    print("-" * 60)
    
    success_count = 0
    for i, filename in enumerate(eps_files, 1):
        input_path = os.path.join(input_dir, filename)
        output_filename = os.path.splitext(filename)[0] + f'.{output_format.lower()}'
        output_path = os.path.join(output_dir, output_filename)
        
        print(f"\n[{i}/{len(eps_files)}] {filename}")
        
        if eps_to_image(input_path, output_path, output_format, dpi):
            success_count += 1
    
    print("\n" + "=" * 60)
    print(f"Conversion complete: {success_count}/{len(eps_files)} successful")

def main():
    """Main function for command line usage"""
    
    if len(sys.argv) < 2:
        print("EPS to Image Converter")
        print("=" * 60)
        print("\nUsage:")
        print("  Single file:  python eps_to_image.py input.eps [output.png] [format] [dpi]")
        print("  Batch mode:   python eps_to_image.py --batch input_dir [output_dir] [format] [dpi]")
        print("\nFormats: PNG (default), JPG, JPEG, BMP, TIFF")
        print("DPI: Default is 300")
        print("\nExamples:")
        print("  python eps_to_image.py logo.eps")
        print("  python eps_to_image.py logo.eps logo.png PNG 600")
        print("  python eps_to_image.py --batch ./eps_files ./images PNG 300")
        print("\nNote: For best results, install Ghostscript:")
        print("  https://www.ghostscript.com/download.html")
        sys.exit(1)
    
    # Batch mode
    if sys.argv[1] == '--batch':
        input_dir = sys.argv[2] if len(sys.argv) > 2 else '.'
        output_dir = sys.argv[3] if len(sys.argv) > 3 else input_dir
        output_format = sys.argv[4] if len(sys.argv) > 4 else 'PNG'
        dpi = int(sys.argv[5]) if len(sys.argv) > 5 else 300
        
        batch_convert(input_dir, output_dir, output_format, dpi)
    
    # Single file mode
    else:
        input_file = sys.argv[1]
        output_file = sys.argv[2] if len(sys.argv) > 2 else None
        output_format = sys.argv[3] if len(sys.argv) > 3 else 'PNG'
        dpi = int(sys.argv[4]) if len(sys.argv) > 4 else 300
        
        if not os.path.exists(input_file):
            print(f"Error: File not found: {input_file}")
            sys.exit(1)
        
        eps_to_image(input_file, output_file, output_format, dpi)

if __name__ == "__main__":
    main()