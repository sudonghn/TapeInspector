"""
Visualize the effect of edge cleaning on training data.
Generates before/after comparison images.
"""

import cv2
import numpy as np
from pathlib import Path
from PIL import Image
import sys


def detect_tape_region(image_array, threshold=30, margin=10):
    """Detect tape region and return crop coordinates."""
    if len(image_array.shape) == 3:
        gray = cv2.cvtColor(image_array, cv2.COLOR_BGR2GRAY)
    else:
        gray = image_array
    
    row_sum = gray.max(axis=1)
    col_sum = gray.max(axis=0)
    
    content_rows = np.where(row_sum > threshold)[0]
    content_cols = np.where(col_sum > threshold)[0]
    
    if len(content_rows) == 0 or len(content_cols) == 0:
        return 0, image_array.shape[0], 0, image_array.shape[1]
    
    top = max(0, content_rows[0] - margin)
    bottom = min(image_array.shape[0], content_rows[-1] + margin + 1)
    left = max(0, content_cols[0] - margin)
    right = min(image_array.shape[1], content_cols[-1] + margin + 1)
    
    return top, bottom, left, right


def create_edge_visualization(image_path, output_path):
    """Create before/after visualization."""
    img = Image.open(image_path)
    img_bgr = cv2.imread(str(image_path))
    img_array = np.array(img)
    
    # Detect region
    top, bottom, left, right = detect_tape_region(img_array, threshold=30, margin=5)
    
    # Create comparison image
    original = cv2.imread(str(image_path))
    
    # Draw rectangle showing detected region
    img_with_rect = original.copy()
    cv2.rectangle(img_with_rect, (left, top), (right, bottom), (0, 255, 0), 3)
    
    # Add text
    cv2.putText(img_with_rect, 'Detected Tape Region', (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    cv2.putText(img_with_rect, f'Remove: top={top}px, bottom={original.shape[0]-bottom}px',
                (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 1)
    
    # Save
    cv2.imwrite(str(output_path), img_with_rect)
    print(f'Saved: {output_path}')


if __name__ == '__main__':
    # Create visualization directory
    viz_dir = Path('results/edge_cleaning_viz')
    viz_dir.mkdir(parents=True, exist_ok=True)
    
    print('Creating edge cleaning visualizations...')
    print('=' * 70)
    
    # Visualize training data
    for img_file in Path('data/train').glob('*.jpg'):
        output = viz_dir / f'train_{img_file.stem}_viz.jpg'
        create_edge_visualization(img_file, output)
    
    # Visualize test data (sample)
    for img_file in sorted(Path('data/test').glob('*.jpg'))[:3]:
        output = viz_dir / f'test_{img_file.stem}_viz.jpg'
        create_edge_visualization(img_file, output)
    
    print('=' * 70)
    print(f'Visualizations saved to: {viz_dir}')
