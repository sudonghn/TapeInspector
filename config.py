"""
config.py - Global Configuration for TapeInspector

Stores all global variables, thresholds, and parameters for the anomaly detection system.
"""

import os
from pathlib import Path

# ============================================================================
# Project Directories
# ============================================================================
PROJECT_ROOT = Path(__file__).parent.absolute()
DATA_DIR = PROJECT_ROOT / "data"
TRAIN_DIR = DATA_DIR / "train"
TEST_DIR = DATA_DIR / "test"
MODELS_DIR = PROJECT_ROOT / "models"
RESULTS_DIR = PROJECT_ROOT / "results"
LOGS_DIR = PROJECT_ROOT / "logs"

# Ensure directories exist
for directory in [TRAIN_DIR, TEST_DIR, MODELS_DIR, RESULTS_DIR, LOGS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# ============================================================================
# Image Processing Parameters
# ============================================================================
# Image scaling factor (for memory efficiency and faster processing)
IMAGE_SCALE_FACTOR = 0.5  # Reduce image size to 50%

# Gaussian blur kernel size (must be odd)
GAUSSIAN_KERNEL_SIZE = (5, 5)

# Gaussian blur standard deviation
GAUSSIAN_SIGMA = 1.0

# ============================================================================
# Anomaly Detection Thresholds
# ============================================================================
# SSIM (Structural Similarity Index) threshold
# Range: [-1, 1], higher means more similar
# Default: 0.95 means detecting anomalies when SSIM < 0.95
SSIM_THRESHOLD = 0.95

# Absolute difference threshold (pixel-level)
# Range: [0, 255], higher means stricter anomaly detection
# Default: 30 means a pixel difference > 30 is considered anomalous
ABSOLUTE_DIFF_THRESHOLD = 30

# Standard deviation multiplier for anomaly detection
# Pixel values exceeding mean ± (std_dev * this multiplier) are anomalous
STD_DEV_MULTIPLIER = 2.0

# ============================================================================
# Pixel-Level Alignment and Feature Matching
# ============================================================================
# Enable template matching and alignment before comparison
ENABLE_ALIGNMENT = True

# Alignment method: "template_match" (cv2.matchTemplate) or "feature_match" (ORB/SIFT)
ALIGNMENT_METHOD = "template_match"  # "template_match" or "feature_match"

# Template matching method (cv2.matchTemplate)
# Options: "cv2.TM_CCOEFF_NORMED", "cv2.TM_SQDIFF_NORMED", etc.
TEMPLATE_MATCH_METHOD = "cv2.TM_CCOEFF_NORMED"

# Minimum confidence for template matching (0.0-1.0)
TEMPLATE_MATCH_THRESHOLD = 0.8

# Feature matching parameters (for ORB/SIFT)
MAX_FEATURES = 500
FEATURE_MATCH_MIN_MATCHES = 10

# Motion detection: detect and correct translation/rotation/scale
ENABLE_MOTION_CORRECTION = True

# Maximum allowed translation in pixels (for sanity check)
MAX_TRANSLATION = 50

# ============================================================================
# Heatmap Visualization
# ============================================================================
# Heatmap colormap (OpenCV: 'COLORMAP_JET', 'COLORMAP_VIRIDIS', etc.)
HEATMAP_COLORMAP = "COLORMAP_JET"

# Minimum anomaly score to show in heatmap (for visualization clarity)
HEATMAP_MIN_SCORE = 0.0

# Maximum anomaly score for heatmap normalization
HEATMAP_MAX_SCORE = 1.0

# ============================================================================
# Model Save/Load
# ============================================================================
# Model filename format
MEAN_IMAGE_FILENAME = "mean_image.npy"
STD_DEV_IMAGE_FILENAME = "std_dev_image.npy"
MODEL_METADATA_FILENAME = "metadata.json"

# ============================================================================
# Logging Configuration
# ============================================================================
LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_FILE = LOGS_DIR / "tape_inspector.log"

# ============================================================================
# Camera/Live Capture Settings (for future integration)
# ============================================================================
CAMERA_INDEX = 0  # Default camera index (0 = default camera)
CAMERA_RESOLUTION = (1280, 960)  # Resolution (width, height)
CAMERA_FPS = 30  # Frames per second

# ============================================================================
# File Processing Settings
# ============================================================================
# Supported image formats
SUPPORTED_FORMATS = [".jpg", ".jpeg", ".png", ".bmp", ".tiff"]

# Maximum number of images to load in one batch (for memory management)
MAX_BATCH_SIZE = 100

# ============================================================================
# Algorithm Selection
# ============================================================================
# Detection method: "ssim" (Structural Similarity) or "absolute_diff" (Absolute Difference)
DETECTION_METHOD = "ssim"

# Preprocessing steps to apply
APPLY_HISTOGRAM_EQUALIZATION = True
APPLY_GAUSSIAN_BLUR = True
CONVERT_TO_GRAYSCALE = True

# ============================================================================
# Performance Tuning
# ============================================================================
# Whether to use GPU acceleration (if available)
USE_GPU = False

# Number of threads for parallel processing
NUM_THREADS = 4

# ============================================================================
# Output Format
# ============================================================================
# Output image quality (for JPEG: 1-100, higher = better quality)
OUTPUT_IMAGE_QUALITY = 95

# Whether to save anomaly heatmap alongside detection results
SAVE_HEATMAP = True

# Whether to save preprocessed images for debugging
SAVE_PREPROCESSED = False

# ============================================================================
# Default Metadata
# ============================================================================
DEFAULT_METADATA = {
    "version": "1.0.0",
    "description": "TapeInspector Anomaly Detection Model",
    "algorithm": DETECTION_METHOD,
    "image_count": 0,
    "training_date": None,
    "threshold": SSIM_THRESHOLD,
}
