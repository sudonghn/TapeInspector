"""
ALIGNMENT_GUIDE.md - Pixel-Level Image Alignment and Feature Matching

This document explains the alignment and feature matching capabilities added to TapeInspector
to ensure accurate pixel-level comparison and reduce edge misalignment errors.
"""

# Pixel-Level Image Alignment Guide

## Overview

TapeInspector v1.1 introduces advanced pixel-level alignment algorithms to ensure test images
are properly aligned with template images before anomaly detection. This significantly reduces
false positives caused by minor shifts, rotations, or perspective changes.

## Why Alignment Matters

In industrial inspection scenarios:
- Camera mounting may have slight vibrations
- Product positioning may vary slightly
- Perspective and angle changes between images
- Lighting may cause apparent shifts

Without alignment, these minor misalignments cause false anomalies even when products are identical.
Proper alignment ensures comparison is done at the correct pixel positions.

## Available Alignment Methods

### 1. Template Matching (Default)

**Method**: `cv2.matchTemplate()`

**How It Works**:
- Slides template image over test image to find best match location
- Computes correlation/difference at each position
- Returns offset and confidence score

**Configuration**:
```python
# config.py
ENABLE_ALIGNMENT = True
ALIGNMENT_METHOD = "template_match"
TEMPLATE_MATCH_METHOD = "cv2.TM_CCOEFF_NORMED"  # Normalized cross-correlation
TEMPLATE_MATCH_THRESHOLD = 0.8  # Minimum confidence (0.0-1.0)
```

**Available Matching Methods**:
- `cv2.TM_CCOEFF_NORMED` - **Recommended** (normalized cross-correlation)
- `cv2.TM_SQDIFF_NORMED` - Normalized sum of squared differences
- `cv2.TM_CCORR_NORMED` - Normalized cross-correlation

**Pros**:
- Fast and reliable for most industrial applications
- Works well with small translations
- Low computational cost
- Deterministic results

**Cons**:
- Cannot handle rotation or scale changes
- Best for images with strong patterns/features
- May fail with very uniform images

**Use Case**: Ideal for rigid products (tape, textiles, electronic components) where position varies but orientation is fixed.

---

### 2. Feature Point Matching

**Method**: ORB (Oriented FAST and Rotated BRIEF) + Homography

**How It Works**:
- Detects distinctive feature points in both images
- Matches corresponding features
- Estimates transformation matrix (homography)
- Applies perspective warp to align images
- Handles translation, rotation, and scale changes

**Configuration**:
```python
# config.py
ENABLE_ALIGNMENT = True
ALIGNMENT_METHOD = "feature_match"
MAX_FEATURES = 500  # Maximum features to detect
FEATURE_MATCH_MIN_MATCHES = 10  # Minimum matches required
```

**Pros**:
- Handles rotation and scale changes
- Robust to perspective variations
- Works with deformable objects
- Higher accuracy for complex scenarios

**Cons**:
- Slower (more computational cost)
- Requires sufficient features in image
- May fail if images lack distinctive features
- Non-deterministic (randomness in feature detection)

**Use Case**: Ideal for flexible products (fabric, curved surfaces), products with perspective changes, or when rotation compensation is needed.

---

## Configuration Examples

### Example 1: Rigid Product (Tape, PCB)
```python
# config.py
ENABLE_ALIGNMENT = True
ALIGNMENT_METHOD = "template_match"
TEMPLATE_MATCH_METHOD = "cv2.TM_CCOEFF_NORMED"
TEMPLATE_MATCH_THRESHOLD = 0.85
```

### Example 2: Flexible Product (Textile, Film)
```python
# config.py
ENABLE_ALIGNMENT = True
ALIGNMENT_METHOD = "feature_match"
MAX_FEATURES = 500
FEATURE_MATCH_MIN_MATCHES = 10
```

### Example 3: No Alignment (Baseline)
```python
# config.py
ENABLE_ALIGNMENT = False
# System will use original images without alignment
```

---

## Output Information

After detection, alignment information is included:

### Template Match Output:
```
Alignment Information:
  Method: template_match
  Offset: (-2, 3)  # x and y pixel shifts detected
  Confidence: 0.9432  # Match confidence (0.0-1.0)
```

### Feature Match Output:
```
Alignment Information:
  Method: feature_match
  Offset: (x, y translation)  # Estimated from homography
  Confidence: 0.8750  # Ratio of good matches
  Matches: 15  # Number of feature point matches found
```

---

## Algorithm Details

### Template Matching Process

1. **Preprocessing**: Both images normalized to [0, 1] range
2. **Matching**: Slide template over test image
   - At each position (x, y), compute correlation/difference
   - Formula: `result[x,y] = correlation(template, test[x:x+h, y:y+w])`
3. **Best Match**: Find position with highest correlation (or lowest difference)
4. **Alignment**: Extract aligned region from test image
5. **Confidence Score**: Indicates quality of match

### Feature Matching Process

1. **Feature Detection**: Find keypoints and descriptors in both images
   - Uses ORB (Oriented FAST and Rotated BRIEF)
   - Fast and rotation-invariant
2. **Feature Matching**: Match descriptors between images
   - Brute-force matching with Hamming distance
3. **Homography Estimation**: 
   - Use RANSAC to find robust transformation matrix
   - Handles outliers in feature matches
4. **Perspective Warp**: Apply transformation to align image
   - Handles translation, rotation, scale, and perspective
5. **Confidence Score**: Ratio of good matches to total matches

---

## Troubleshooting

### Issue: Low alignment confidence
**Possible Causes**:
- Image is very different from template (may indicate defect)
- Images lack distinctive features
- Lighting/noise too high

**Solutions**:
- Check if product is actually defective
- Improve image preprocessing (denoise, equalize histogram)
- Adjust `TEMPLATE_MATCH_THRESHOLD` or `FEATURE_MATCH_MIN_MATCHES`
- Use feature matching instead of template matching

### Issue: Alignment fails completely
**Possible Causes**:
- Template much larger than test image
- Images rotated significantly (template match can't handle)
- No matching features in images

**Solutions**:
- Switch from template_match to feature_match
- Increase `MAX_FEATURES` for feature detection
- Review input image quality
- Set `ENABLE_ALIGNMENT = False` to disable (baseline)

### Issue: Alignment is too slow
**Possible Causes**:
- Using feature_match (slower than template_match)
- `MAX_FEATURES` too high
- Image resolution too large

**Solutions**:
- Switch to template_match method
- Reduce `MAX_FEATURES` (try 200-300)
- Enable image scaling in preprocessor
- Reduce `IMAGE_SCALE_FACTOR` (default 0.5)

### Issue: False positives after alignment
**Possible Causes**:
- Alignment confidence too low
- Threshold for anomaly detection too sensitive
- Alignment not working correctly

**Solutions**:
- Increase `TEMPLATE_MATCH_THRESHOLD`
- Increase `SSIM_THRESHOLD` or `ABSOLUTE_DIFF_THRESHOLD`
- Check alignment information in output
- Verify alignment method is appropriate for product

---

## Performance Benchmarks

(Typical times on Intel i7, image size 256x256)

| Method | Time | Notes |
|--------|------|-------|
| No Alignment | <5ms | Baseline |
| Template Match | 10-30ms | Fast, good for rigid products |
| Feature Match | 50-200ms | Slower, more robust |

---

## Advanced Configuration

### Motion Correction Settings
```python
# config.py
ENABLE_MOTION_CORRECTION = True  # Detect and correct motion
MAX_TRANSLATION = 50  # Maximum expected translation in pixels
```

These settings help detect if test image has moved more than expected,
which could indicate a problem with image capture setup.

---

## API Reference

### Core Alignment Methods

```python
# In engine.py
engine._align_images(test_image, template)
# Returns: (aligned_image, alignment_info_dict)

engine._align_images_template_match(test_image, template, method)
# Returns: (aligned_image, alignment_info_dict)

engine._align_images_feature_match(test_image, template)
# Returns: (aligned_image, alignment_info_dict)
```

### Detection with Alignment
```python
result = engine.detect(image_path)
# Result includes:
# - alignment_info: Details about alignment performed
# - anomaly_score: Based on aligned image comparison
# - is_anomalous: Detection result
# - heatmap: Anomaly visualization (aligned)
```

---

## Best Practices

1. **Choose method based on product type**:
   - Rigid products → template_match
   - Flexible/deformable → feature_match

2. **Validate alignment quality**:
   - Check alignment confidence in output
   - Review alignment offset (should be small)
   - Ensure anomaly heatmap is localized

3. **Train with consistent positioning**:
   - All training images should have similar positioning
   - If training images have varied angles, use feature_match

4. **Test alignment without anomaly detection**:
   - Set very high anomaly thresholds temporarily
   - Verify alignment is working correctly
   - Then adjust thresholds for sensitivity

5. **Monitor alignment failures**:
   - Log cases where alignment confidence < threshold
   - May indicate image quality or setup issues

---

## Example: Complete Workflow

```python
from engine import AnomalyDetectionEngine
from config import ALIGNMENT_METHOD, TEMPLATE_MATCH_THRESHOLD

# Initialize and train
engine = AnomalyDetectionEngine()
engine.train("data/train/")
engine.save_model("models/")

# Load and detect with alignment
engine.load_model("models/")
result = engine.detect("data/test/product_001.jpg")

print(f"Alignment method: {result['alignment_info']['method']}")
print(f"Alignment confidence: {result['alignment_info']['match_confidence']:.4f}")
print(f"Anomaly score: {result['anomaly_score']:.4f}")
print(f"Status: {'ANOMALY' if result['is_anomalous'] else 'NORMAL'}")
```

---

## References

- OpenCV matchTemplate: https://docs.opencv.org/master/df/dfb/group__imgproc__shape.html#gadf0f8f70971d2a63c1a8cf3a0f5cb0ba
- ORB Features: https://docs.opencv.org/master/d7/d19/classcv_1_1ORB.html
- Homography: https://docs.opencv.org/master/d9/d0c/group__calib3d.html#ga4abc2ece9fab9398f2e560d53c8c5e28
