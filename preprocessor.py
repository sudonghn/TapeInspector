"""
preprocessor.py - Image Preprocessing Module

Handles image normalization, grayscale conversion, denoising, and histogram equalization.
"""

import cv2
import numpy as np
import logging
from pathlib import Path
from typing import Tuple, Optional

import config

logger = logging.getLogger(__name__)


class ImagePreprocessor:
    """
    Image preprocessing class for industrial inspection systems.
    
    Provides methods for:
    - Grayscale conversion
    - Gaussian denoising
    - Histogram equalization (for lighting compensation)
    - Image scaling and normalization
    """

    def __init__(self):
        """Initialize the preprocessor with configuration from config.py"""
        self.scale_factor = config.IMAGE_SCALE_FACTOR
        self.gaussian_kernel = config.GAUSSIAN_KERNEL_SIZE
        self.gaussian_sigma = config.GAUSSIAN_SIGMA
        self.apply_histogram_eq = config.APPLY_HISTOGRAM_EQUALIZATION
        self.apply_gaussian = config.APPLY_GAUSSIAN_BLUR
        self.convert_grayscale = config.CONVERT_TO_GRAYSCALE

    def load_image(self, image_path: str) -> Optional[np.ndarray]:
        """
        Load an image from file with error handling.
        
        Args:
            image_path: Path to the image file
            
        Returns:
            np.ndarray: Loaded image or None if loading failed
            
        Raises:
            FileNotFoundError: If image file doesn't exist
        """
        try:
            if not Path(image_path).exists():
                raise FileNotFoundError(f"Image file not found: {image_path}")
            
            image = cv2.imread(str(image_path))
            if image is None:
                logger.error(f"Failed to load image: {image_path} (corrupted or unsupported format)")
                return None
            
            logger.debug(f"Loaded image: {image_path}, shape: {image.shape}")
            return image
        except Exception as e:
            logger.error(f"Error loading image {image_path}: {str(e)}")
            return None

    def convert_to_grayscale(self, image: np.ndarray) -> np.ndarray:
        """
        Convert image to grayscale (single channel).
        
        Args:
            image: Input image (BGR or RGB format)
            
        Returns:
            np.ndarray: Grayscale image
        """
        if len(image.shape) == 2:
            logger.debug("Image is already grayscale")
            return image
        
        try:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            logger.debug(f"Converted to grayscale, shape: {gray.shape}")
            return gray
        except Exception as e:
            logger.error(f"Error converting to grayscale: {str(e)}")
            return image

    def apply_gaussian_blur(self, image: np.ndarray) -> np.ndarray:
        """
        Apply Gaussian blur for noise reduction.
        
        Args:
            image: Input image
            
        Returns:
            np.ndarray: Blurred image
        """
        try:
            blurred = cv2.GaussianBlur(
                image,
                self.gaussian_kernel,
                self.gaussian_sigma
            )
            logger.debug(f"Applied Gaussian blur (kernel={self.gaussian_kernel}, sigma={self.gaussian_sigma})")
            return blurred
        except Exception as e:
            logger.error(f"Error applying Gaussian blur: {str(e)}")
            return image

    def apply_histogram_equalization(self, image: np.ndarray) -> np.ndarray:
        """
        Apply histogram equalization for lighting compensation.
        
        This improves contrast and compensates for uneven lighting conditions,
        which is critical for industrial inspection.
        
        Args:
            image: Input grayscale image
            
        Returns:
            np.ndarray: Histogram-equalized image
        """
        try:
            if len(image.shape) == 3:
                # For color images, convert to HSV and equalize V channel
                hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
                hsv[:, :, 2] = cv2.equalizeHist(hsv[:, :, 2])
                equalized = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
                logger.debug("Applied histogram equalization on HSV V-channel")
                return equalized
            else:
                # For grayscale images, equalize directly
                equalized = cv2.equalizeHist(image)
                logger.debug("Applied histogram equalization on grayscale image")
                return equalized
        except Exception as e:
            logger.error(f"Error applying histogram equalization: {str(e)}")
            return image

    def apply_clahe(self, image: np.ndarray, clip_limit: float = 2.0, tile_size: int = 8) -> np.ndarray:
        """
        Apply Contrast Limited Adaptive Histogram Equalization (CLAHE).
        
        More advanced than standard histogram equalization, especially for
        images with varying lighting conditions.
        
        Args:
            image: Input grayscale image
            clip_limit: Contrast limit (typically 2.0-4.0)
            tile_size: Size of grid tiles for local histogram equalization
            
        Returns:
            np.ndarray: CLAHE-processed image
        """
        try:
            if len(image.shape) == 3:
                # Convert to grayscale first
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image
            
            clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(tile_size, tile_size))
            enhanced = clahe.apply(gray)
            logger.debug(f"Applied CLAHE (clip_limit={clip_limit}, tile_size={tile_size})")
            return enhanced
        except Exception as e:
            logger.error(f"Error applying CLAHE: {str(e)}")
            return image

    def scale_image(self, image: np.ndarray, scale_factor: Optional[float] = None) -> np.ndarray:
        """
        Scale image for memory efficiency and faster processing.
        
        Args:
            image: Input image
            scale_factor: Scaling factor (default from config)
            
        Returns:
            np.ndarray: Scaled image
        """
        if scale_factor is None:
            scale_factor = self.scale_factor
        
        if scale_factor >= 1.0:
            logger.debug("Scale factor >= 1.0, no scaling applied")
            return image
        
        try:
            h, w = image.shape[:2]
            new_h, new_w = int(h * scale_factor), int(w * scale_factor)
            scaled = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)
            logger.debug(f"Scaled image from {(w, h)} to {(new_w, new_h)}")
            return scaled
        except Exception as e:
            logger.error(f"Error scaling image: {str(e)}")
            return image

    def normalize_image(self, image: np.ndarray) -> np.ndarray:
        """
        Normalize image to [0, 1] range (for floating-point processing).
        
        Args:
            image: Input image
            
        Returns:
            np.ndarray: Normalized image (float32, range [0, 1])
        """
        try:
            normalized = image.astype(np.float32) / 255.0
            logger.debug(f"Normalized image to [0, 1] range, dtype: {normalized.dtype}")
            return normalized
        except Exception as e:
            logger.error(f"Error normalizing image: {str(e)}")
            return image.astype(np.float32)

    def preprocess(self, image_path: str, custom_steps: Optional[list] = None) -> Optional[np.ndarray]:
        """
        Complete preprocessing pipeline.
        
        Applies a series of preprocessing steps:
        1. Load image
        2. Scale (if enabled)
        3. Convert to grayscale (if enabled)
        4. Apply Gaussian blur (if enabled)
        5. Apply histogram equalization (if enabled)
        6. Normalize
        
        Args:
            image_path: Path to the image file
            custom_steps: Optional list of tuples (step_name, step_func) to override defaults
            
        Returns:
            np.ndarray: Preprocessed image or None if processing failed
        """
        # Load image
        image = self.load_image(image_path)
        if image is None:
            return None
        
        # Define default preprocessing steps
        steps = [
            ("scale", self.scale_image),
            ("grayscale", self.convert_to_grayscale),
            ("gaussian_blur", self.apply_gaussian_blur),
            ("histogram_eq", self.apply_histogram_equalization),
            ("normalize", self.normalize_image),
        ]
        
        # Override with custom steps if provided
        if custom_steps is not None:
            steps = custom_steps
        
        # Apply preprocessing steps
        for step_name, step_func in steps:
            try:
                if step_name == "grayscale" and not self.convert_grayscale:
                    continue
                elif step_name == "gaussian_blur" and not self.apply_gaussian:
                    continue
                elif step_name == "histogram_eq" and not self.apply_histogram_eq:
                    continue
                
                image = step_func(image)
                logger.debug(f"Applied step: {step_name}")
            except Exception as e:
                logger.warning(f"Error in preprocessing step '{step_name}': {str(e)}")
                continue
        
        logger.info(f"Preprocessing complete for {image_path}, final shape: {image.shape}")
        return image

    def batch_preprocess(self, image_paths: list, max_batch_size: Optional[int] = None) -> list:
        """
        Preprocess multiple images with batch processing support.
        
        Args:
            image_paths: List of image file paths
            max_batch_size: Maximum batch size (default from config)
            
        Returns:
            list: List of preprocessed images (None entries for failed images)
        """
        if max_batch_size is None:
            max_batch_size = config.MAX_BATCH_SIZE
        
        preprocessed_images = []
        failed_count = 0
        
        for i, image_path in enumerate(image_paths):
            if i % max_batch_size == 0 and i > 0:
                logger.info(f"Processed {i}/{len(image_paths)} images")
            
            img = self.preprocess(image_path)
            if img is None:
                failed_count += 1
            preprocessed_images.append(img)
        
        logger.info(f"Batch preprocessing complete: {len(image_paths)} total, {failed_count} failed")
        return preprocessed_images
