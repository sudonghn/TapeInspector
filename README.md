# TapeInspector - Industrial Image Anomaly Detection System

A comprehensive, industrial-grade image anomaly detection system designed for detecting defects, anomalies, and quality issues in manufactured products (such as tape, textiles, electronics, etc.).

## Features

- **Template-based Anomaly Detection**: Uses Mean Image and Standard Deviation Image from qualified products
- **Multiple Detection Methods**: SSIM (Structural Similarity Index) and Absolute Difference based detection
- **Advanced Image Preprocessing**: Grayscale conversion, Gaussian denoising, histogram equalization (CLAHE)
- **Heatmap Visualization**: Generate color heatmaps for easy anomaly localization
- **Batch Processing**: Process multiple images efficiently
- **Live Camera Integration**: Capture and detect from industrial cameras (extensible SDK interface)
- **Comprehensive Logging**: Full logging with file and console output
- **Robust Error Handling**: Handles corrupted images, missing files, and shape mismatches
- **Model Persistence**: Save and load trained models

## Project Structure

```
TapeInspector/
├── config.py              # Global configuration and parameters
├── preprocessor.py        # Image preprocessing module
├── engine.py              # Core anomaly detection algorithm
├── main.py                # CLI interface
├── requirements.txt       # Python dependencies
├── data/
│   ├── train/            # Training images (qualified products)
│   └── test/             # Test images for evaluation
├── models/               # Trained model storage
├── results/              # Detection results and heatmaps
└── logs/                 # Application logs
```

## Installation

### Prerequisites
- Python 3.8+
- pip

### Setup

1. Clone or extract the project:
```bash
cd TapeInspector
```

2. Create and activate virtual environment:
```bash
python -m venv .venv
# On Windows:
.venv\Scripts\activate
# On Linux/Mac:
source .venv/bin/activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### 1. Prepare Training Data

Place qualified (defect-free) product images in `data/train/`:
```
data/train/
├── image_001.jpg
├── image_002.jpg
├── image_003.jpg
└── ...
```

### 2. Train the Model

```bash
python main.py train
```

This will:
- Read all images from `data/train/`
- Compute Mean Image and Standard Deviation Image
- Save model to `models/` directory

### 3. Detect Anomalies

#### Single Image Detection
```bash
python main.py detect --image path/to/test_image.jpg --save_result
```

#### Batch Detection
```bash
python main.py detect --batch_dir path/to/test_images/ --save_result
```

#### Interactive Mode
```bash
python main.py interactive
```

Then use commands:
- `train` - Train model
- `detect` - Detect single image
- `batch` - Batch detect images
- `camera` - Capture and detect from camera
- `info` - Show model information
- `help` - Show help
- `exit` - Exit

### 4. Camera Integration (Live Detection)

In interactive mode:
```
TapeInspector> camera
```

Or programmatically:
```python
from engine import AnomalyDetectionEngine

engine = AnomalyDetectionEngine()
engine.load_model("models/")
frame = engine.capture_live_image(camera_index=0)
result = engine.detect("path/to/image.jpg")
```

## Configuration

Edit `config.py` to customize parameters:

```python
# Image processing
IMAGE_SCALE_FACTOR = 0.5
GAUSSIAN_KERNEL_SIZE = (5, 5)
GAUSSIAN_SIGMA = 1.0

# Detection thresholds
SSIM_THRESHOLD = 0.95           # SSIM similarity threshold
ABSOLUTE_DIFF_THRESHOLD = 30    # Pixel difference threshold
STD_DEV_MULTIPLIER = 2.0        # Standard deviation multiplier

# Detection method
DETECTION_METHOD = "ssim"       # "ssim" or "absolute_diff"

# Preprocessing
APPLY_HISTOGRAM_EQUALIZATION = True
APPLY_GAUSSIAN_BLUR = True
CONVERT_TO_GRAYSCALE = True

# Camera settings
CAMERA_INDEX = 0
CAMERA_RESOLUTION = (1280, 960)
CAMERA_FPS = 30
```

## Output

### Detection Results
- **Anomaly Score**: 0-1 (higher = more anomalous)
- **SSIM Score**: -1 to 1 (higher = more similar to template)
- **Status**: "ANOMALY DETECTED" or "NO ANOMALY"

### Saved Files
- `results/<image_name>/heatmap.png` - Color heatmap of anomalies
- `results/<image_name>/difference_map.png` - Absolute difference visualization
- `results/<image_name>/result.txt` - Detection metadata

## Algorithm Details

### Training Phase
1. Load all qualified images from `data/train/`
2. Preprocess each image (grayscale, denoise, histogram equalization)
3. Compute **Mean Image**: Average of all preprocessed images
4. Compute **Std Dev Image**: Standard deviation of all preprocessed images
5. Save templates as numpy arrays

### Detection Phase
1. Preprocess test image using same pipeline
2. Compute **SSIM Score**: Structural similarity between test and mean image
3. Compute **Absolute Difference**: Pixel-wise difference
4. Generate **Anomaly Score**: Based on SSIM or absolute difference
5. Generate **Heatmap**: Visualize anomalous regions
6. Return results with confidence score

### Detection Methods

#### SSIM-based (Recommended)
- Compares structural similarity between test image and template
- More robust to lighting variations
- Threshold: SSIM_THRESHOLD (default: 0.95)

#### Absolute Difference-based
- Pixel-wise difference comparison
- More sensitive to localized defects
- Threshold: ABSOLUTE_DIFF_THRESHOLD (default: 30)

## Camera SDK Integration

To integrate with specific camera SDKs (e.g., Basler, Allied Vision):

1. Modify `engine.py` `capture_live_image()` method:

```python
def capture_live_image(self, camera_index: int = 0, frame_count: int = 1) -> Optional[np.ndarray]:
    # Replace cv2.VideoCapture with your SDK
    # Example: camera = pylon.InstantCamera(pylon.TlFactory.GetInstance().CreateFirstDevice())
    # ...
```

2. Install corresponding SDK:
```bash
pip install pypylon  # For Basler cameras
```

## Troubleshooting

### No images found in training directory
- Ensure `data/train/` contains valid image files (.jpg, .png, .bmp, .tiff)
- Check file permissions

### Model not found
- Train the model first: `python main.py train`
- Check that `models/` directory contains `mean_image.npy` and `std_dev_image.npy`

### Poor detection results
- Increase training image count (recommend 50+ images)
- Adjust thresholds in `config.py`
- Ensure consistent lighting during training and testing
- Try different preprocessing options (CLAHE, blur kernel size)

### Camera capture fails
- Ensure camera is connected and recognized by OS
- Try different camera_index (0, 1, 2, ...)
- Check camera permissions

## Performance Tips

- **Batch Processing**: Use `--batch_dir` for faster processing of multiple images
- **GPU Acceleration**: Set `USE_GPU = True` in config.py (if CUDA available)
- **Image Scaling**: Reduce `IMAGE_SCALE_FACTOR` for faster processing (trade-off with accuracy)
- **Multi-threading**: Adjust `NUM_THREADS` for parallel preprocessing

## Logging

Logs are saved to `logs/tape_inspector.log`. Adjust logging level in `config.py`:

```python
LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
```

## API Reference

### AnomalyDetectionEngine

```python
# Training
engine.train(train_image_dir: str) -> bool

# Detection
engine.detect(test_image_path: str) -> dict

# Model management
engine.save_model(model_dir: str) -> bool
engine.load_model(model_dir: str) -> bool
engine.get_model_info() -> dict

# Camera
engine.capture_live_image(camera_index: int = 0, frame_count: int = 1) -> Optional[np.ndarray]
```

### ImagePreprocessor

```python
# Single image
preprocessor.preprocess(image_path: str) -> Optional[np.ndarray]

# Batch processing
preprocessor.batch_preprocess(image_paths: list) -> list

# Individual steps
preprocessor.load_image(image_path: str) -> Optional[np.ndarray]
preprocessor.convert_to_grayscale(image: np.ndarray) -> np.ndarray
preprocessor.apply_gaussian_blur(image: np.ndarray) -> np.ndarray
preprocessor.apply_histogram_equalization(image: np.ndarray) -> np.ndarray
preprocessor.apply_clahe(image: np.ndarray) -> np.ndarray
preprocessor.scale_image(image: np.ndarray) -> np.ndarray
preprocessor.normalize_image(image: np.ndarray) -> np.ndarray
```

## License

[Specify your license here]

## Contributing

[Add contribution guidelines if applicable]

## Support

For issues, questions, or feature requests, please contact the development team.

## Version History

- v1.0.0 (2025-01-24) - Initial release
