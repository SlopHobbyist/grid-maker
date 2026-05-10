#!/usr/bin/env python3
"""
Combined Image Grid Generator and PNG Reducer
Creates a grid layout from a folder of images and automatically reduces file size if over 2MB.
"""

import os
import math
import sys
import re
from PIL import Image
import argparse
from pathlib import Path
from tqdm import tqdm
import tempfile


def natural_sort_key(text):
    """
    Generate a key for natural sorting that handles numbers correctly.
    Converts '10.png' to come after '9.png' instead of before '2.png'
    """
    def atoi(text):
        return int(text) if text.isdigit() else text
    
    return [atoi(c) for c in re.split(r'(\d+)', str(text))]


def get_image_files(folder_path):
    """Get all PNG and JPG/JPEG files from the folder with natural sorting."""
    folder = Path(folder_path)
    if not folder.exists():
        raise FileNotFoundError(f"Folder '{folder_path}' does not exist.")
    
    valid_extensions = {'.png', '.jpg', '.jpeg'}
    image_files = []
    
    for file in folder.iterdir():
        if file.is_file() and file.suffix.lower() in valid_extensions:
            image_files.append(file)
    
    # Use natural sorting instead of alphabetical
    return sorted(image_files, key=natural_sort_key)


def calculate_grid_size(num_images):
    """Calculate grid dimensions (rows, cols) based on the new layout rules."""
    if num_images == 0:
        return 0, 0
    elif num_images == 1:
        return 1, 1  # 1x1
    elif num_images == 2:
        return 1, 2  # 2x1
    elif num_images == 3:
        return 1, 3  # 3x1
    elif num_images == 4:
        return 2, 2  # 2x2
    elif num_images == 5:
        return 1, 5  # 5x1
    elif num_images == 6:
        return 2, 3  # 3x2
    elif num_images == 7:
        return 2, 4  # 4x2 (last square empty)
    elif num_images == 8:
        return 2, 4  # 4x2
    elif num_images == 9:
        return 3, 3  # 3x3
    elif num_images == 10:
        return 2, 5  # 5x2
    elif num_images == 11:
        return 4, 4  # 4x4 (last square empty)
    elif num_images == 12:
        return 4, 4  # 4x4
    else:
        # For larger numbers, fall back to the original square-ish approach
        cols = math.ceil(math.sqrt(num_images))
        rows = math.ceil(num_images / cols)
        return rows, cols


def resize_image_preserve_aspect(img, target_size, bg_color=(255, 255, 255)):
    """
    Resize image to fit within target size while preserving aspect ratio.
    Uses letterboxing/pillarboxing with specified background color.
    """
    target_width, target_height = target_size
    
    # Calculate scaling to fit within target while preserving aspect
    scale = min(target_width/img.width, target_height/img.height)
    new_size = (int(img.width * scale), int(img.height * scale))
    
    # Resize image
    resized_img = img.resize(new_size, Image.Resampling.LANCZOS)
    
    # Create background of target size
    final_img = Image.new('RGB', target_size, bg_color)
    
    # Center the resized image
    x = (target_width - new_size[0]) // 2
    y = (target_height - new_size[1]) // 2
    final_img.paste(resized_img, (x, y))
    
    return final_img


def resize_images_uniform_preserve_aspect(images, target_size, bg_color=(255, 255, 255)):
    """Resize all images to the same size while preserving aspect ratios."""
    resized_images = []
    
    print("Resizing images while preserving aspect ratios...")
    for img in tqdm(images, desc="Resizing", unit="image"):
        resized_img = resize_image_preserve_aspect(img, target_size, bg_color)
        resized_images.append(resized_img)
    
    return resized_images


def get_file_size_mb(filepath):
    """Get file size in MB"""
    return os.path.getsize(filepath) / (1024 * 1024)


def resolve_output_path(output_path, output_dir='./outputs'):
    """
    Place output in output_dir, and if the target name is taken, append
    _1, _2, ... to the stem until a free path is found.
    """
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    requested = Path(output_path)
    # If the user passed a bare filename, drop it into out_dir.
    # If they passed a path with directories, respect that and just
    # ensure the parent exists.
    if requested.parent == Path('') or requested.parent == Path('.'):
        candidate = out_dir / requested.name
    else:
        requested.parent.mkdir(parents=True, exist_ok=True)
        candidate = requested

    if not candidate.exists():
        return str(candidate)

    stem, suffix = candidate.stem, candidate.suffix
    parent = candidate.parent
    i = 1
    while True:
        next_candidate = parent / f"{stem}_{i}{suffix}"
        if not next_candidate.exists():
            return str(next_candidate)
        i += 1


def reduce_png_resolution(image_obj, target_size_mb=2.0, step_percent=0.9):
    """
    Reduce PNG resolution until file size is under target_size_mb
    
    Args:
        image_obj: PIL Image object
        target_size_mb: Target file size in MB (default 2.0)
        step_percent: Reduction factor per iteration (default 0.9 = 10% reduction)
    
    Returns:
        PIL Image object that meets size requirements
    """
    current_img = image_obj.copy()
    iteration = 0
    
    print("Starting resolution reduction...")
    
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
        temp_path = tmp.name
    
    try:
        while True:
            # Save current image to check size
            current_img.save(temp_path, "PNG", optimize=True, compress_level=9)
            current_size = get_file_size_mb(temp_path)
            
            if current_size <= target_size_mb:
                return current_img
            
            iteration += 1
            
            # Calculate new dimensions
            new_width = int(current_img.size[0] * step_percent)
            new_height = int(current_img.size[1] * step_percent)
            
            # Ensure minimum size
            if new_width < 100 or new_height < 100:
                print(f"Warning: Reached minimum dimensions (100x100). Current size: {current_size:.2f} MB")
                return current_img
            
            # Resize image
            current_img = current_img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            print(f"Reduction iteration {iteration}: {new_width}x{new_height} pixels, {current_size:.2f} MB")
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


def add_logo_smart(grid_image, logo_path, cell_width, cell_height):
    """
    Add logo to bottom-right corner, ensuring it's never wider than 2/3 of the cell it overlaps.
    
    Args:
        grid_image: The grid image to add logo to
        logo_path: Path to logo file
        cell_width: Width of each cell in the grid
        cell_height: Height of each cell in the grid
    
    Returns:
        Modified grid image with logo
    """
    if not os.path.exists(logo_path):
        print(f"Warning: Logo file '{logo_path}' not found")
        return grid_image
    
    try:
        logo = Image.open(logo_path)
        grid_width, grid_height = grid_image.size
        
        # Calculate maximum logo width (2/3 of cell width or 18.75% of grid, whichever is smaller)
        max_logo_width_from_cell = int(cell_width * 2/3)
        max_logo_width_from_grid = int(grid_width * 0.1875)
        logo_width = min(max_logo_width_from_cell, max_logo_width_from_grid)
        
        # Maintain logo aspect ratio (3:1 based on your 607x203 logo)
        logo_aspect = logo.width / logo.height
        logo_height = int(logo_width / logo_aspect)
        
        print(f"Logo sizing: {logo_width}x{logo_height} (max from cell: {max_logo_width_from_cell}, "
              f"max from grid: {max_logo_width_from_grid})")
        
        # Resize logo
        logo_resized = logo.resize((logo_width, logo_height), Image.Resampling.LANCZOS)
        
        # Position logo in bottom-right corner with 20px padding
        x = grid_width - logo_width - 20
        y = grid_height - logo_height - 20
        
        # If logo has transparency, use proper pasting
        if logo_resized.mode in ('RGBA', 'LA') or 'transparency' in logo.info:
            grid_image.paste(logo_resized, (x, y), logo_resized if logo_resized.mode == 'RGBA' else None)
        else:
            grid_image.paste(logo_resized, (x, y))
        
        print(f"Logo added at position ({x}, {y})")
        return grid_image
    except Exception as e:
        print(f"Error adding logo: {e}")
        return grid_image


def create_image_grid_with_reduction(folder_path, output_path='image_grid.png',
                                   max_size=None, grid_size=None, target_mb=2.0,
                                   auto_reduce=True, add_logo=True, 
                                   preserve_aspect=True, padding=0):
    """
    Create an image grid with automatic file size reduction if needed.
    """
    # Resolve output path (auto-increment if taken, send to ./outputs)
    output_path = resolve_output_path(output_path)

    # Get all image files
    image_files = get_image_files(folder_path)
    
    if not image_files:
        print("No PNG or JPG/JPEG images found in the folder.")
        return
    
    print(f"Found {len(image_files)} images")
    print(f"Processing order: {[f.name for f in image_files[:10]]}" + 
          ("..." if len(image_files) > 10 else ""))
    
    # Load images with progress bar
    images = []
    print("Loading images...")
    for file_path in tqdm(image_files, desc="Loading", unit="image"):
        try:
            img = Image.open(file_path)
            # Convert to RGB if necessary (for PNG with transparency)
            if img.mode in ('RGBA', 'LA', 'P'):
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P':
                    img = img.convert('RGBA')
                background.paste(img, mask=img.split()[-1] if img.mode in ('RGBA', 'LA') else None)
                img = background
            images.append(img)
        except Exception as e:
            print(f"Error loading {file_path}: {e}")
    
    if not images:
        print("No valid images could be loaded.")
        return
    
    # Calculate grid dimensions
    if grid_size:
        rows, cols = grid_size
    else:
        rows, cols = calculate_grid_size(len(images))
    
    print(f"Creating {rows}x{cols} grid")
    
    # Determine target size for each image
    if max_size:
        target_width, target_height = max_size
    else:
        # Check if all images are the same size
        widths = [img.width for img in images]
        heights = [img.height for img in images]
        
        all_same_size = (len(set(widths)) == 1 and len(set(heights)) == 1)
        
        if all_same_size:
            # Use the actual image dimensions if all are the same
            target_width = widths[0]
            target_height = heights[0]
            print(f"All images are {target_width}x{target_height}, using native dimensions")
        else:
            # Calculate based on median dimensions to avoid outliers
            widths_sorted = sorted(widths)
            heights_sorted = sorted(heights)
            target_width = widths_sorted[len(widths_sorted) // 2]
            target_height = heights_sorted[len(heights_sorted) // 2]
            
            # Apply reasonable limits only when images vary in size
            target_width = min(max(target_width, 200), 800)
            target_height = min(max(target_height, 200), 800)
    
    print(f"Target cell size: {target_width}x{target_height}")
    
    # Check if resizing is needed
    needs_resize = any(img.width != target_width or img.height != target_height 
                      for img in images)
    
    # Resize all images
    if not needs_resize:
        print("All images match target size, skipping resize")
        resized_images = images
    elif preserve_aspect:
        resized_images = resize_images_uniform_preserve_aspect(
            images, (target_width, target_height))
    else:
        # Original behavior - stretch to fit
        resized_images = []
        for img in tqdm(images, desc="Resizing", unit="image"):
            resized_images.append(img.resize((target_width, target_height), 
                                            Image.Resampling.LANCZOS))
    
    # Create the grid with padding
    grid_width = cols * target_width + (cols - 1) * padding
    grid_height = rows * target_height + (rows - 1) * padding
    
    # Create white background
    grid_image = Image.new('RGB', (grid_width, grid_height), (255, 255, 255))
    
    # Place images in the grid with padding
    print("Assembling grid...")
    for i, img in enumerate(tqdm(resized_images, desc="Placing", unit="image")):
        row = i // cols
        col = i % cols
        
        x = col * (target_width + padding)
        y = row * (target_height + padding)
        
        grid_image.paste(img, (x, y))
    
    print(f"Grid created: {grid_width}x{grid_height} pixels")
    
    # Add logo if requested (Modified to include single image grids)
    if add_logo and len(images) >= 1:
        grid_image = add_logo_smart(grid_image, "./logo.png", target_width, target_height)
    
    # Save and optimize
    if auto_reduce:
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
            temp_path = tmp.name
        
        try:
            grid_image.save(temp_path, 'PNG', optimize=True)
            initial_size = get_file_size_mb(temp_path)
            print(f"Initial file size: {initial_size:.2f} MB")
            
            if initial_size > target_mb:
                print(f"File exceeds {target_mb} MB target.")
                print("Reducing resolution...")
                grid_image = reduce_png_resolution(grid_image, target_mb)
            else:
                print(f"File size already under {target_mb} MB.")
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)
    
    # Save the final result with maximum compression
    grid_image.save(output_path, 'PNG', optimize=True, compress_level=9)
    final_size = get_file_size_mb(output_path)
    
    print(f"\n✅ Grid saved as {output_path}")
    print(f"   Final size: {final_size:.2f} MB")
    print(f"   Dimensions: {grid_image.size[0]}x{grid_image.size[1]} pixels")
    print(f"   Images: {len(images)} in {rows}x{cols} grid")


def main():
    parser = argparse.ArgumentParser(
        description='Create a grid of images with automatic size optimization',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s ./images                    # Create grid from images folder
  %(prog)s ./photos -o collage.png     # Specify output name
  %(prog)s ./pics -s 300 300           # Set cell size to 300x300
  %(prog)s ./imgs -g 4 5               # Force 4x5 grid
  %(prog)s ./pics --no-aspect          # Stretch images to fill cells
  %(prog)s ./imgs -t 5.0               # Allow up to 5MB file size

Notes:
  - Logo is only added for grids with more than 1 image
  - Grid layouts follow optimized patterns for 1-12 images
  - For mixed sizes, aspect ratios are preserved by default (use --no-aspect to stretch)
  - Logo will never exceed 2/3 of the cell it overlaps
        """)
    
    parser.add_argument('folder', help='Path to folder containing images')
    parser.add_argument('-o', '--output', default='image_grid.png', 
                       help='Output filename (default: image_grid.png)')
    parser.add_argument('-s', '--size', type=int, nargs=2, metavar=('WIDTH', 'HEIGHT'),
                       help='Target size for each cell (width height)')
    parser.add_argument('-g', '--grid', type=int, nargs=2, metavar=('ROWS', 'COLS'),
                       help='Force specific grid dimensions (rows cols)')
    parser.add_argument('-t', '--target', type=float, default=2.0,
                       help='Target file size in MB (default: 2.0)')
    parser.add_argument('--no-reduce', action='store_true',
                       help='Disable automatic file size reduction')
    parser.add_argument('--no-logo', action='store_true',
                       help='Disable adding logo to bottom right')
    parser.add_argument('--no-aspect', action='store_true',
                       help='Stretch images to fill cells (ignore aspect ratio)')
    parser.add_argument('-p', '--padding', type=int, default=0,
                       help='Padding between images in pixels (default: 0)')
    
    args = parser.parse_args()
    
    # Validate arguments
    if args.target <= 0:
        print("Error: Target size must be positive")
        sys.exit(1)
    
    try:
        create_image_grid_with_reduction(
            folder_path=args.folder,
            output_path=args.output,
            max_size=tuple(args.size) if args.size else None,
            grid_size=tuple(args.grid) if args.grid else None,
            target_mb=args.target,
            auto_reduce=not args.no_reduce,
            add_logo=not args.no_logo,
            preserve_aspect=not args.no_aspect,
            padding=args.padding
        )
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()