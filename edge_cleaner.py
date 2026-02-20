"""
Edge cleaner for removing black borders from training/test images.
This preprocessing step improves model training by removing artifacts.
"""

import cv2
import numpy as np
from pathlib import Path
from PIL import Image
import sys


def detect_tape_region(image_array, threshold=30, margin=10):
    """
    Detect the actual tape region by finding where content starts (not black).
    
    Args:
        image_array: numpy array of image
        threshold: pixel value threshold for "black" (< threshold is black)
        margin: safety margin in pixels to keep
    
    Returns:
        (top, bottom, left, right) crop coordinates
    """
    if len(image_array.shape) == 3:
        # For color images, check if all channels are dark
        gray = cv2.cvtColor(image_array, cv2.COLOR_RGB2GRAY)
    else:
        gray = image_array
    
    # Find rows and columns with significant content
    row_sum = gray.max(axis=1)  # max value in each row
    col_sum = gray.max(axis=0)  # max value in each column
    
    # Find first and last non-black rows/cols
    content_rows = np.where(row_sum > threshold)[0]
    content_cols = np.where(col_sum > threshold)[0]
    
    if len(content_rows) == 0 or len(content_cols) == 0:
        # No content found, return full image
        return 0, image_array.shape[0], 0, image_array.shape[1]
    
    top = max(0, content_rows[0] - margin)
    bottom = min(image_array.shape[0], content_rows[-1] + margin + 1)
    left = max(0, content_cols[0] - margin)
    right = min(image_array.shape[1], content_cols[-1] + margin + 1)
    
    return top, bottom, left, right


def clean_image_edges(image_path, output_path=None, threshold=30, margin=5, display=False):
    """
    Clean black edges from an image.
    
    Args:
        image_path: path to input image
        output_path: path to save cleaned image (if None, overwrites input)
        threshold: pixel threshold for detecting black areas
        margin: safety margin to keep around content
        display: whether to show before/after statistics
    
    Returns:
        cropped image array
    """
    # Read image
    img = Image.open(image_path)
    img_array = np.array(img)
    
    if display:
        print(f'\nBefore cleaning [{image_path.name}]:')
        print(f'  Shape: {img_array.shape}')
    
    # Detect tape region
    top, bottom, left, right = detect_tape_region(img_array, threshold=threshold, margin=margin)
    
    # Crop to content region
    cleaned = img_array[top:bottom, left:right]
    
    if display:
        print(f'After cleaning:')
        print(f'  Shape: {cleaned.shape}')
        print(f'  Removed top: {top}px, bottom: {img_array.shape[0]-bottom}px')
        print(f'  Removed left: {left}px, right: {img_array.shape[1]-right}px')
    
    # Save if output path specified
    if output_path:
        cleaned_img = Image.fromarray(cleaned)
        cleaned_img.save(output_path)
        if display:
            print(f'  Saved to: {output_path}')
    
    return cleaned


def batch_clean_images(input_dir, output_dir=None, threshold=30, margin=5):
    """
    Clean all images in a directory.
    
    Args:
        input_dir: input directory path
        output_dir: output directory path (if None, overwrites in place)
        threshold: pixel threshold for black detection
        margin: safety margin
    
    Returns:
        list of processed file paths
    """
    input_path = Path(input_dir)
    output_path = Path(output_dir) if output_dir else input_path
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Find all jpg/png images
    image_files = list(input_path.glob('*.jpg')) + list(input_path.glob('*.png'))
    image_files.sort()
    
    print(f'Cleaning {len(image_files)} images from {input_dir}')
    print('=' * 70)
    
    processed = []
    total_removed_top = 0
    total_removed_bottom = 0
    
    for i, img_file in enumerate(image_files, 1):
        img = Image.open(img_file)
        img_array = np.array(img)
        
        top, bottom, left, right = detect_tape_region(img_array, threshold=threshold, margin=margin)
        
        # Calculate statistics
        removed_top = top
        removed_bottom = img_array.shape[0] - bottom
        total_removed_top += removed_top
        total_removed_bottom += removed_bottom
        
        # Crop
        cleaned = img_array[top:bottom, left:right]
        
        # Save
        out_file = output_path / img_file.name
        cleaned_img = Image.fromarray(cleaned)
        cleaned_img.save(out_file)
        
        print(f'[{i:2d}/{len(image_files)}] {img_file.name}')
        print(f'      Shape: {img_array.shape} -> {cleaned.shape}')
        print(f'      Removed: top={removed_top}px, bottom={removed_bottom}px')
        
        processed.append(str(out_file))
    
    print('=' * 70)
    print(f'Processing complete!')
    print(f'Average removal: top={total_removed_top//len(image_files)}px, ' + 
          f'bottom={total_removed_bottom//len(image_files)}px')
    
    return processed


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('Usage: python edge_cleaner.py <input_dir> [output_dir] [threshold] [margin]')
        print('  input_dir: directory with images to clean')
        print('  output_dir: directory to save cleaned images (default: overwrite input)')
        print('  threshold: pixel threshold for black (default: 30)')
        print('  margin: safety margin to keep (default: 5)')
        print('\nExample:')
        print('  python edge_cleaner.py data/train')
        print('  python edge_cleaner.py data/train data/train_cleaned 30 5')
        sys.exit(0)
    
    input_dir = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else None
    threshold = int(sys.argv[3]) if len(sys.argv) > 3 else 30
    margin = int(sys.argv[4]) if len(sys.argv) > 4 else 5
    
    batch_clean_images(input_dir, output_dir, threshold, margin)
