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


def detect_and_remove_black_edges(image: np.ndarray, threshold: int = 50, margin: int = 5) -> np.ndarray:
    """
    Detect and remove black edges/borders from images.
    
    This preprocessing step removes artifacts from image capture (e.g., camera framing)
    that can negatively impact model training and anomaly detection.
    
    Uses row/column MEAN values (not max) to detect content boundaries.
    This correctly identifies black edge rows even when they contain some bright pixels.
    
    Args:
        image: Input image (BGR or grayscale)
        threshold: Average pixel value threshold below which row/col is "black" (default 50)
        margin: Safety margin to keep around actual content
        
    Returns:
        Cropped image with black edges removed
    """
    try:
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image
        
        # Use MEAN instead of MAX to detect content boundaries
        # This correctly identifies black edge rows even if they have some bright pixels
        row_mean = gray.mean(axis=1)
        col_mean = gray.mean(axis=0)
        
        # Find rows and columns where average brightness > threshold
        content_rows = np.where(row_mean > threshold)[0]
        content_cols = np.where(col_mean > threshold)[0]
        
        if len(content_rows) == 0 or len(content_cols) == 0:
            logger.warning("No content found in image, returning original")
            return image
        
        top = max(0, content_rows[0] - margin)
        bottom = min(image.shape[0], content_rows[-1] + margin + 1)
        left = max(0, content_cols[0] - margin)
        right = min(image.shape[1], content_cols[-1] + margin + 1)
        
        cropped = image[top:bottom, left:right]
        rows_removed_top = top
        rows_removed_bottom = image.shape[0] - bottom
        cols_removed = image.shape[1] - (right - left)
        
        logger.debug(f"Removed black edges: top={rows_removed_top}px, bottom={rows_removed_bottom}px, "
                    f"left={left}px, right={cols_removed}px. "
                    f"Original {image.shape} -> {cropped.shape}")
        
        return cropped
    except Exception as e:
        logger.error(f"Error removing black edges: {str(e)}")
        return image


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
            
            # Remove black edges before processing
            image = detect_and_remove_black_edges(image, threshold=30, margin=5)
            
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

    def shadow_removal(self, image: np.ndarray) -> np.ndarray:
        """
        Remove shadow and lighting artifacts using morphological operations and inpainting.
        
        This method helps reduce false positives caused by shadows or uneven lighting.
        
        Args:
            image: Input grayscale image, uint8 or float32
            
        Returns:
            np.ndarray: Image with reduced shadow effects (uint8)
        """
        try:
            # Ensure image is uint8 for color conversion
            if image.dtype != np.uint8:
                if image.max() <= 1.0:
                    image_u8 = (image * 255).astype(np.uint8)
                else:
                    image_u8 = image.astype(np.uint8)
            else:
                image_u8 = image.copy()
            
            if len(image_u8.shape) == 3:
                gray = cv2.cvtColor(image_u8, cv2.COLOR_BGR2GRAY)
            else:
                gray = image_u8.copy()
            
            # Apply morphological opening to remove small shadows
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
            opened = cv2.morphologyEx(gray, cv2.MORPH_OPEN, kernel)
            
            # Apply morphological closing to fill gaps
            kernel2 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
            closed = cv2.morphologyEx(opened, cv2.MORPH_CLOSE, kernel2)
            
            logger.debug("Applied shadow removal via morphological operations")
            return closed
        except Exception as e:
            logger.error(f"Error in shadow removal: {str(e)}")
            return image
    
    def shadow_removal_advanced(self, image: np.ndarray) -> np.ndarray:
        """
        Advanced shadow removal using LAB color space and adaptive thresholding.
        
        This method is more robust for industrial images with strong shadows.
        
        Args:
            image: Input image (BGR or grayscale), uint8 or float32
            
        Returns:
            np.ndarray: Shadow-corrected image (uint8)
        """
        try:
            # Ensure image is uint8 (required by CLAHE and color conversion)
            if image.dtype != np.uint8:
                if image.max() <= 1.0:
                    image = (image * 255).astype(np.uint8)
                else:
                    image = image.astype(np.uint8)
            
            # Convert to LAB color space for better shadow handling
            if len(image.shape) == 2:
                # If grayscale, convert to BGR first
                image_bgr = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
            else:
                image_bgr = image.copy()
            
            lab = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            
            # Apply CLAHE to L channel (lightness) with aggressive parameters
            clahe = cv2.createCLAHE(clipLimit=4.0, tileGridSize=(8, 8))
            l_enhanced = clahe.apply(l)
            
            # Detect shadow regions using adaptive thresholding
            shadow_mask = cv2.adaptiveThreshold(
                l, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                cv2.THRESH_BINARY_INV, 51, 10
            )
            
            # Dilate mask to cover shadow boundaries
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
            shadow_mask = cv2.morphologyEx(shadow_mask, cv2.MORPH_CLOSE, kernel)
            shadow_mask = cv2.morphologyEx(shadow_mask, cv2.MORPH_OPEN, kernel)
            
            # Inpaint shadow regions
            shadow_mask_u8 = shadow_mask.astype(np.uint8)
            l_inpainted = cv2.inpaint(l_enhanced, shadow_mask_u8, 3, cv2.INPAINT_TELEA)
            
            # Merge back
            lab_enhanced = cv2.merge([l_inpainted, a, b])
            result = cv2.cvtColor(lab_enhanced, cv2.COLOR_LAB2BGR)
            
            # Convert back to grayscale if input was grayscale
            if len(image.shape) == 2:
                result = cv2.cvtColor(result, cv2.COLOR_BGR2GRAY)
            
            logger.debug("Applied advanced LAB-based shadow removal")
            return result
        except Exception as e:
            logger.error(f"Error in advanced shadow removal: {str(e)}")
            return self.shadow_removal(image)  # Fallback to simple method
    
    def shadow_removal_gradient(self, image: np.ndarray) -> np.ndarray:
        """
        Shadow removal using gradient domain processing.
        
        Removes gradual illumination changes while preserving edges.
        
        Args:
            image: Input grayscale image, uint8 or float32
            
        Returns:
            np.ndarray: Illumination-corrected image (uint8)
        """
        try:
            # Ensure image is uint8 for color conversion and medianBlur
            if image.dtype != np.uint8:
                if image.max() <= 1.0:
                    image_u8 = (image * 255).astype(np.uint8)
                else:
                    image_u8 = image.astype(np.uint8)
            else:
                image_u8 = image.copy()
            
            if len(image_u8.shape) == 3:
                gray = cv2.cvtColor(image_u8, cv2.COLOR_BGR2GRAY)
            else:
                gray = image_u8.copy()
            
            # Estimate background using large median blur (robust to outliers)
            background = cv2.medianBlur(gray, 51)
            
            # Convert to float for computation
            gray_float = gray.astype(np.float32)
            
            # Smooth the background
            background = cv2.GaussianBlur(background, (51, 51), 0)
            
            # Subtract background (remove low-frequency illumination)
            normalized = gray_float - background.astype(np.float32) + 128
            
            # Clip to valid range
            normalized = np.clip(normalized, 0, 255).astype(np.uint8)
            
            # Apply mild histogram equalization
            normalized = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(normalized)
            
            logger.debug("Applied gradient domain shadow removal")
            return normalized
        except Exception as e:
            logger.error(f"Error in gradient shadow removal: {str(e)}")
            return self.shadow_removal(image)

    def illumination_normalization(self, image: np.ndarray) -> np.ndarray:
        """
        Normalize illumination using local binary patterns or adaptive methods.
        
        Compensates for uneven lighting while preserving edge information.
        
        Args:
            image: Input grayscale image, uint8 or float32
            
        Returns:
            np.ndarray: Illumination-normalized image (uint8)
        """
        try:
            # Ensure image is uint8 for GaussianBlur
            if image.dtype != np.uint8:
                if image.max() <= 1.0:
                    image_u8 = (image * 255).astype(np.uint8)
                else:
                    image_u8 = image.astype(np.uint8)
            else:
                image_u8 = image.copy()
            
            if len(image_u8.shape) == 3:
                gray = cv2.cvtColor(image_u8, cv2.COLOR_BGR2GRAY)
            else:
                gray = image_u8.copy()
            
            # Create an illumination map using Gaussian blur (low-frequency component)
            # Use smaller kernel to preserve more details
            blurred = cv2.GaussianBlur(gray, (31, 31), 0)
            
            # Normalize by dividing the image by the illumination map (with offset to avoid division by zero)
            illumination_map = cv2.add(blurred, 1).astype(np.float32)
            normalized = (gray.astype(np.float32) / illumination_map) * 128.0
            
            # Clip values to valid range
            normalized = np.clip(normalized, 0, 255).astype(np.uint8)
            
            logger.debug("Applied illumination normalization")
            return normalized
        except Exception as e:
            logger.error(f"Error in illumination normalization: {str(e)}")
            return image
    
    def illumination_normalization_dod(self, image: np.ndarray) -> np.ndarray:
        """
        Difference of Gaussians (DoG) based illumination normalization.
        
        Better preserves texture details while removing uneven lighting.
        
        Args:
            image: Input grayscale image, uint8 or float32
            
        Returns:
            np.ndarray: Normalized image (uint8)
        """
        try:
            # Ensure image is uint8 for GaussianBlur
            if image.dtype != np.uint8:
                if image.max() <= 1.0:
                    image_u8 = (image * 255).astype(np.uint8)
                else:
                    image_u8 = image.astype(np.uint8)
            else:
                image_u8 = image.copy()
            
            if len(image_u8.shape) == 3:
                gray = cv2.cvtColor(image_u8, cv2.COLOR_BGR2GRAY)
            else:
                gray = image_u8.copy()
            
            # Two-scale Gaussian blur
            blur_small = cv2.GaussianBlur(gray, (15, 15), 0)
            blur_large = cv2.GaussianBlur(gray, (51, 51), 0)
            
            # Difference of Gaussians (edge enhancement)
            dog = cv2.subtract(blur_small.astype(np.float32), blur_large.astype(np.float32))
            
            # Normalize to [0, 255]
            dog_normalized = cv2.normalize(dog, None, 0, 255, cv2.NORM_MINMAX)
            
            # Combine with original using adaptive weighting
            gray_float = gray.astype(np.float32)
            result = 0.6 * gray_float + 0.4 * dog_normalized
            
            result = np.clip(result, 0, 255).astype(np.uint8)
            
            logger.debug("Applied DoG illumination normalization")
            return result
        except Exception as e:
            logger.error(f"Error in DoG normalization: {str(e)}")
            return self.illumination_normalization(image)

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
