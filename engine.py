"""
engine.py - Core Anomaly Detection Engine

Implements the main anomaly detection algorithm using:
- Mean Image (template from training images)
- Standard Deviation Image
- SSIM (Structural Similarity Index) for detection
- Absolute difference-based anomaly scoring
- Pixel-level alignment using template matching and feature points
- Motion correction for translation/rotation/scale
"""

import cv2
import numpy as np
import logging
import json
from pathlib import Path
from typing import Tuple, Optional, Dict, List
from datetime import datetime
from skimage.metrics import structural_similarity as ssim

import config
from preprocessor import ImagePreprocessor

logger = logging.getLogger(__name__)


class AnomalyDetectionEngine:
    """
    Core anomaly detection engine for industrial inspection.
    
    Training phase:
    - Reads qualified (defect-free) images
    - Computes Mean Image and Std Dev Image as templates
    
    Detection phase:
    - Compares test image with template using SSIM or absolute difference
    - Generates anomaly heatmap
    - Returns anomaly score and visualization
    """

    def __init__(self):
        """Initialize the detection engine."""
        self.preprocessor = ImagePreprocessor()
        
        # Model templates
        self.mean_image = None
        self.std_dev_image = None
        self.metadata = config.DEFAULT_METADATA.copy()
        
        # Detection parameters
        self.ssim_threshold = config.SSIM_THRESHOLD
        self.abs_diff_threshold = config.ABSOLUTE_DIFF_THRESHOLD
        self.std_dev_multiplier = config.STD_DEV_MULTIPLIER
        self.detection_method = config.DETECTION_METHOD

    def train(self, train_image_dir: str) -> bool:
        """
        Train the anomaly detection model using qualified images.
        
        Reads all images from the specified directory, preprocesses them,
        and computes Mean Image and Std Dev Image as templates.
        
        Args:
            train_image_dir: Path to directory containing qualified images
            
        Returns:
            bool: True if training successful, False otherwise
        """
        train_path = Path(train_image_dir)
        
        # Validate directory
        if not train_path.exists() or not train_path.is_dir():
            logger.error(f"Training directory not found: {train_image_dir}")
            return False
        
        # Find all image files
        image_files = []
        for fmt in config.SUPPORTED_FORMATS:
            image_files.extend(train_path.glob(f"*{fmt}"))
            image_files.extend(train_path.glob(f"*{fmt.upper()}"))
        
        image_files = list(set(image_files))  # Remove duplicates
        
        if len(image_files) == 0:
            logger.error(f"No images found in {train_image_dir}")
            return False
        
        logger.info(f"Found {len(image_files)} training images")
        
        # Preprocess all images
        preprocessed_images = []
        for image_path in image_files:
            img = self.preprocessor.preprocess(str(image_path))
            if img is not None:
                preprocessed_images.append(img)
        
        if len(preprocessed_images) == 0:
            logger.error("No images could be preprocessed")
            return False
        
        logger.info(f"Successfully preprocessed {len(preprocessed_images)} images")
        
        # Stack images into 3D array (height, width, num_images)
        image_stack = np.stack(preprocessed_images, axis=-1)
        
        # Compute Mean Image and Std Dev Image
        try:
            self.mean_image = np.mean(image_stack, axis=2)
            self.std_dev_image = np.std(image_stack, axis=2)
            
            logger.info(f"Mean image shape: {self.mean_image.shape}")
            logger.info(f"Std dev image shape: {self.std_dev_image.shape}")
            logger.info(f"Mean value range: [{self.mean_image.min():.4f}, {self.mean_image.max():.4f}]")
            logger.info(f"Std dev value range: [{self.std_dev_image.min():.4f}, {self.std_dev_image.max():.4f}]")
            
            # Update metadata
            self.metadata["image_count"] = len(image_files)
            self.metadata["training_date"] = datetime.now().isoformat()
            self.metadata["image_shape"] = list(self.mean_image.shape)
            
            return True
        except Exception as e:
            logger.error(f"Error computing mean/std images: {str(e)}")
            return False

    def _align_images_template_match(self, test_image: np.ndarray, 
                                     template: np.ndarray, 
                                     method: int = cv2.TM_CCOEFF_NORMED) -> Tuple[np.ndarray, Dict]:
        """
        Align test image with template using template matching (cv2.matchTemplate).
        
        This method finds the best match location of the template in the test image
        and returns the aligned region and alignment info.
        
        Args:
            test_image: Test image (should be larger or equal to template)
            template: Template/mean image
            method: Template matching method (cv2.TM_CCOEFF_NORMED, cv2.TM_SQDIFF_NORMED, etc.)
            
        Returns:
            tuple: (aligned_image, alignment_info_dict)
        """
        try:
            # If test image is smaller than template, pad it
            if test_image.shape[0] < template.shape[0] or test_image.shape[1] < template.shape[1]:
                logger.warning(f"Test image {test_image.shape} is smaller than template {template.shape}, padding test image")
                padded = np.ones_like(template) * np.mean(test_image)
                padded[:test_image.shape[0], :test_image.shape[1]] = test_image
                test_image = padded
            
            # Perform template matching
            result = cv2.matchTemplate(test_image.astype(np.float32), 
                                      template.astype(np.float32), 
                                      method)
            
            # Find best match location
            min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
            
            # Choose location based on method
            if method == cv2.TM_SQDIFF_NORMED or method == cv2.TM_SQDIFF:
                match_value = min_val
                match_loc = min_loc
            else:
                match_value = max_val
                match_loc = max_loc
            
            dx, dy = match_loc
            
            # Check if match is good enough
            if config.TEMPLATE_MATCH_THRESHOLD > 0:
                if method in [cv2.TM_CCOEFF_NORMED, cv2.TM_CCORR_NORMED]:
                    if match_value < config.TEMPLATE_MATCH_THRESHOLD:
                        logger.warning(f"Template match confidence {match_value:.4f} below threshold {config.TEMPLATE_MATCH_THRESHOLD}")
                else:
                    if match_value > (1 - config.TEMPLATE_MATCH_THRESHOLD):
                        logger.warning(f"Template match error {match_value:.4f} above threshold")
            
            # Extract aligned region
            h, w = template.shape
            aligned_image = test_image[dy:dy+h, dx:dx+w]
            
            # Handle edge cases where aligned region is smaller
            if aligned_image.shape != template.shape:
                padded = np.ones_like(template) * np.mean(test_image)
                padded[:aligned_image.shape[0], :aligned_image.shape[1]] = aligned_image
                aligned_image = padded
            
            alignment_info = {
                'method': 'template_match',
                'offset_x': int(dx),
                'offset_y': int(dy),
                'match_value': float(match_value),
                'match_confidence': float(max_val) if method != cv2.TM_SQDIFF_NORMED else float(1 - min_val)
            }
            
            logger.debug(f"Template matching: offset=({dx}, {dy}), confidence={alignment_info['match_confidence']:.4f}")
            return aligned_image, alignment_info
        except Exception as e:
            logger.error(f"Error in template matching: {str(e)}")
            return test_image, {'method': 'template_match', 'error': str(e), 'confidence': 0.0}

    def _align_images_feature_match(self, test_image: np.ndarray, 
                                   template: np.ndarray) -> Tuple[np.ndarray, Dict]:
        """
        Align test image with template using feature point matching (ORB).
        
        Detects ORB features in both images, matches them, estimates transformation,
        and applies perspective correction.
        
        Args:
            test_image: Test image
            template: Template/mean image
            
        Returns:
            tuple: (aligned_image, alignment_info_dict)
        """
        try:
            # Convert to uint8 for ORB
            template_u8 = (template * 255).astype(np.uint8) if template.max() <= 1.0 else template.astype(np.uint8)
            test_u8 = (test_image * 255).astype(np.uint8) if test_image.max() <= 1.0 else test_image.astype(np.uint8)
            
            # Initialize ORB detector
            orb = cv2.ORB_create(nfeatures=config.MAX_FEATURES)
            
            # Detect keypoints and descriptors
            kp_template, des_template = orb.detectAndCompute(template_u8, None)
            kp_test, des_test = orb.detectAndCompute(test_u8, None)
            
            if des_template is None or des_test is None:
                logger.warning("Unable to detect features in one or both images")
                return test_image, {'method': 'feature_match', 'error': 'No features detected', 'confidence': 0.0}
            
            # Match descriptors
            bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
            matches = bf.match(des_template, des_test)
            matches = sorted(matches, key=lambda x: x.distance)
            
            if len(matches) < config.FEATURE_MATCH_MIN_MATCHES:
                logger.warning(f"Too few matches: {len(matches)} < {config.FEATURE_MATCH_MIN_MATCHES}")
                return test_image, {'method': 'feature_match', 'error': 'Too few matches', 'confidence': 0.0}
            
            # Extract match points
            src_pts = np.float32([kp_template[m.queryIdx].pt for m in matches]).reshape(-1, 1, 2)
            dst_pts = np.float32([kp_test[m.trainIdx].pt for m in matches]).reshape(-1, 1, 2)
            
            # Find homography (perspective transformation)
            H, mask = cv2.findHomography(dst_pts, src_pts, cv2.RANSAC, 5.0)
            
            if H is None:
                logger.warning("Homography estimation failed")
                return test_image, {'method': 'feature_match', 'error': 'Homography failed', 'confidence': 0.0}
            
            # Apply perspective warp
            aligned_image = cv2.warpPerspective(test_image, H, 
                                              (template.shape[1], template.shape[0]))
            
            # Compute alignment confidence (ratio of good matches)
            good_matches = sum(mask.ravel())
            confidence = good_matches / len(matches)
            
            # Extract translation component from homography
            tx, ty = H[0, 2], H[1, 2]
            
            alignment_info = {
                'method': 'feature_match',
                'offset_x': float(tx),
                'offset_y': float(ty),
                'num_matches': int(len(matches)),
                'good_matches': int(good_matches),
                'match_confidence': float(confidence),
                'homography': H.tolist()
            }
            
            logger.debug(f"Feature matching: {good_matches}/{len(matches)} matches, confidence={confidence:.4f}")
            return aligned_image, alignment_info
        except Exception as e:
            logger.error(f"Error in feature matching: {str(e)}")
            return test_image, {'method': 'feature_match', 'error': str(e), 'confidence': 0.0}

    def _align_images(self, test_image: np.ndarray, 
                     template: np.ndarray) -> Tuple[np.ndarray, Dict]:
        """
        Align test image with template using configured alignment method.
        
        Args:
            test_image: Test image
            template: Template/mean image
            
        Returns:
            tuple: (aligned_image, alignment_info_dict)
        """
        if not config.ENABLE_ALIGNMENT:
            return test_image, {'method': 'none', 'confidence': 1.0}
        
        try:
            if config.ALIGNMENT_METHOD == "template_match":
                # Parse template match method string
                method_str = config.TEMPLATE_MATCH_METHOD.replace("cv2.", "")
                method = getattr(cv2, method_str, cv2.TM_CCOEFF_NORMED)
                return self._align_images_template_match(test_image, template, method)
            elif config.ALIGNMENT_METHOD == "feature_match":
                return self._align_images_feature_match(test_image, template)
            else:
                logger.warning(f"Unknown alignment method: {config.ALIGNMENT_METHOD}")
                return test_image, {'method': 'unknown', 'confidence': 0.0}
        except Exception as e:
            logger.error(f"Error in alignment: {str(e)}")
            return test_image, {'method': 'error', 'error': str(e), 'confidence': 0.0}


    def detect(self, test_image_path: str) -> Optional[Dict]:
        """
        Detect anomalies in a test image by comparing with templates.
        
        Computes:
        - SSIM score (structural similarity)
        - Absolute difference heatmap
        - Anomaly score and visualization
        
        Args:
            test_image_path: Path to test image
            
        Returns:
            dict with keys:
                - 'success': bool (True if detection successful)
                - 'anomaly_score': float (0-1, higher = more anomalous)
                - 'is_anomalous': bool (True if anomaly detected)
                - 'ssim_score': float (-1 to 1, higher = more similar)
                - 'heatmap': np.ndarray (anomaly visualization)
                - 'difference_map': np.ndarray (absolute difference)
                - 'message': str (status message)
        """
        # Validate model is trained
        if self.mean_image is None or self.std_dev_image is None:
            logger.error("Model not trained. Call train() first.")
            return {
                'success': False,
                'message': 'Model not trained',
                'anomaly_score': 0.0,
                'is_anomalous': False
            }
        
        # Preprocess test image
        test_image = self.preprocessor.preprocess(test_image_path)
        if test_image is None:
            logger.error(f"Failed to preprocess test image: {test_image_path}")
            return {
                'success': False,
                'message': f'Failed to preprocess image: {test_image_path}',
                'anomaly_score': 0.0,
                'is_anomalous': False
            }
        
        # Ensure shapes match
        if test_image.shape != self.mean_image.shape:
            logger.warning(f"Shape mismatch: test {test_image.shape} vs mean {self.mean_image.shape}")
            # Try to resize test image
            test_image = cv2.resize(test_image, (self.mean_image.shape[1], self.mean_image.shape[0]))
        
        # Perform pixel-level alignment
        aligned_image, alignment_info = self._align_images(test_image, self.mean_image)
        logger.info(f"Image alignment: method={alignment_info.get('method')}, confidence={alignment_info.get('match_confidence', 'N/A')}")
        
        try:
            # Use aligned image for comparison (critical for accuracy)
            comparison_image = aligned_image
            
            # Compute SSIM score using aligned image
            ssim_score, ssim_map = ssim(
                self.mean_image,
                comparison_image,
                data_range=1.0,
                full=True
            )
            
            # Compute absolute difference using aligned image
            abs_diff = np.abs(comparison_image - self.mean_image)
            
            # Compute statistical anomaly score (deviation from mean)
            z_score = (comparison_image - self.mean_image) / (self.std_dev_image + 1e-8)
            statistical_anomaly = np.abs(z_score) > self.std_dev_multiplier
            
            # Combine anomaly scores based on method
            if self.detection_method == "ssim":
                # SSIM-based: lower SSIM = more anomalous
                anomaly_score = max(0.0, 1.0 - ssim_score)
                is_anomalous = ssim_score < self.ssim_threshold
            else:  # "absolute_diff"
                # Absolute difference-based
                normalized_diff = np.min([abs_diff / (np.max(abs_diff) + 1e-8), np.ones_like(abs_diff)])
                anomaly_score = float(np.mean(normalized_diff))
                is_anomalous = np.mean(abs_diff > self.abs_diff_threshold) > 0.01
            
            # Generate heatmap
            heatmap = self._generate_heatmap(abs_diff)
            
            # Normalize SSIM map for visualization
            ssim_map_normalized = (ssim_map - ssim_map.min()) / (ssim_map.max() - ssim_map.min() + 1e-8)
            
            logger.info(f"Detection complete: SSIM={ssim_score:.4f}, anomaly_score={anomaly_score:.4f}, "
                       f"is_anomalous={is_anomalous}")
            
            return {
                'success': True,
                'anomaly_score': float(anomaly_score),
                'is_anomalous': bool(is_anomalous),
                'ssim_score': float(ssim_score),
                'heatmap': heatmap,
                'difference_map': abs_diff,
                'ssim_map': ssim_map_normalized,
                'statistical_anomaly_map': statistical_anomaly.astype(np.float32),
                'alignment_info': alignment_info,
                'message': f'Anomaly detected' if is_anomalous else 'No anomaly'
            }
        except Exception as e:
            logger.error(f"Error in detection: {str(e)}")
            return {
                'success': False,
                'message': f'Detection error: {str(e)}',
                'anomaly_score': 0.0,
                'is_anomalous': False
            }

    def _generate_heatmap(self, difference_map: np.ndarray) -> np.ndarray:
        """
        Generate color heatmap from difference map.
        
        Args:
            difference_map: Absolute difference image
            
        Returns:
            np.ndarray: Color heatmap (BGR format)
        """
        try:
            # Normalize to 0-255
            diff_normalized = (difference_map - difference_map.min()) / (difference_map.max() - difference_map.min() + 1e-8)
            diff_uint8 = (diff_normalized * 255).astype(np.uint8)
            
            # Apply colormap
            if hasattr(cv2, config.HEATMAP_COLORMAP):
                colormap = getattr(cv2, config.HEATMAP_COLORMAP)
            else:
                colormap = cv2.COLORMAP_JET
            
            heatmap = cv2.applyColorMap(diff_uint8, colormap)
            return heatmap
        except Exception as e:
            logger.error(f"Error generating heatmap: {str(e)}")
            return np.zeros_like(difference_map)

    def save_model(self, model_dir: str) -> bool:
        """
        Save trained model (mean image, std dev image, and metadata).
        
        Args:
            model_dir: Directory to save model files
            
        Returns:
            bool: True if save successful
        """
        if self.mean_image is None or self.std_dev_image is None:
            logger.error("No trained model to save")
            return False
        
        try:
            model_path = Path(model_dir)
            model_path.mkdir(parents=True, exist_ok=True)
            
            # Save numpy arrays
            mean_path = model_path / config.MEAN_IMAGE_FILENAME
            std_path = model_path / config.STD_DEV_IMAGE_FILENAME
            metadata_path = model_path / config.MODEL_METADATA_FILENAME
            
            np.save(mean_path, self.mean_image)
            np.save(std_path, self.std_dev_image)
            
            # Save metadata as JSON
            with open(metadata_path, 'w') as f:
                json.dump(self.metadata, f, indent=2)
            
            logger.info(f"Model saved to {model_dir}")
            logger.info(f"  - Mean image: {mean_path}")
            logger.info(f"  - Std dev image: {std_path}")
            logger.info(f"  - Metadata: {metadata_path}")
            return True
        except Exception as e:
            logger.error(f"Error saving model: {str(e)}")
            return False

    def load_model(self, model_dir: str) -> bool:
        """
        Load previously trained model.
        
        Args:
            model_dir: Directory containing model files
            
        Returns:
            bool: True if load successful
        """
        try:
            model_path = Path(model_dir)
            mean_path = model_path / config.MEAN_IMAGE_FILENAME
            std_path = model_path / config.STD_DEV_IMAGE_FILENAME
            metadata_path = model_path / config.MODEL_METADATA_FILENAME
            
            if not mean_path.exists() or not std_path.exists():
                logger.error(f"Model files not found in {model_dir}")
                return False
            
            # Load numpy arrays
            self.mean_image = np.load(mean_path)
            self.std_dev_image = np.load(std_path)
            
            # Load metadata if exists
            if metadata_path.exists():
                with open(metadata_path, 'r') as f:
                    self.metadata = json.load(f)
            
            logger.info(f"Model loaded from {model_dir}")
            logger.info(f"  - Mean image shape: {self.mean_image.shape}")
            logger.info(f"  - Std dev image shape: {self.std_dev_image.shape}")
            logger.info(f"  - Training date: {self.metadata.get('training_date', 'Unknown')}")
            return True
        except Exception as e:
            logger.error(f"Error loading model: {str(e)}")
            return False

    def capture_live_image(self, camera_index: int = 0, frame_count: int = 1) -> Optional[np.ndarray]:
        """
        Capture image from camera (interface for future SDK integration).
        
        This is a placeholder function for integrating with industrial camera SDKs.
        Can be extended to support:
        - GigE cameras (Basler, etc.)
        - USB cameras
        - Custom FPGA boards
        - Network-based cameras
        
        Args:
            camera_index: Camera index (default 0)
            frame_count: Number of frames to skip before capturing (for stability)
            
        Returns:
            np.ndarray: Captured image or None if capture failed
            
        Note:
            Future implementation can replace cv2.VideoCapture with SDK-specific calls
        """
        try:
            cap = cv2.VideoCapture(camera_index)
            if not cap.isOpened():
                logger.error(f"Failed to open camera {camera_index}")
                return None
            
            # Skip frames for camera stabilization
            for _ in range(frame_count):
                ret, frame = cap.read()
                if not ret:
                    logger.error("Failed to read frame from camera")
                    cap.release()
                    return None
            
            # Capture final frame
            ret, frame = cap.read()
            cap.release()
            
            if not ret:
                logger.error("Failed to capture frame")
                return None
            
            logger.info(f"Captured frame from camera {camera_index}, shape: {frame.shape}")
            return frame
        except Exception as e:
            logger.error(f"Error capturing live image: {str(e)}")
            return None

    def visualize_detection(self, original_image: np.ndarray, 
                           detection_result: Dict, 
                           anomaly_score: float = None,
                           is_anomalous: bool = None) -> np.ndarray:
        """
        Visualize detection results on the original image.
        
        Draws:
        - Red contours around defects
        - Result status (PASS/FAIL) in top-left corner
        - Anomaly score in top-left corner
        - Color-coded border (green for PASS, red for FAIL)
        
        Args:
            original_image: Original input image (BGR or grayscale)
            detection_result: Detection result dictionary from detect()
            anomaly_score: Anomaly score (default from result)
            is_anomalous: Whether anomaly detected (default from result)
            
        Returns:
            np.ndarray: Visualization image with annotations
        """
        try:
            # Convert to BGR for color visualization if grayscale
            if len(original_image.shape) == 2:
                vis_image = cv2.cvtColor((original_image * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
            else:
                vis_image = original_image.copy()
                if vis_image.max() <= 1.0:
                    vis_image = (vis_image * 255).astype(np.uint8)
                else:
                    vis_image = vis_image.astype(np.uint8)
            
            # Extract results
            if anomaly_score is None:
                anomaly_score = detection_result.get('anomaly_score', 0.0)
            if is_anomalous is None:
                is_anomalous = detection_result.get('is_anomalous', False)
            
            # Get difference map for defect contours
            diff_map = detection_result.get('difference_map')
            
            # Draw defect contours if difference map available
            if diff_map is not None:
                try:
                    # Normalize and threshold difference map
                    diff_normalized = (diff_map - diff_map.min()) / (diff_map.max() - diff_map.min() + 1e-8)
                    diff_uint8 = (diff_normalized * 255).astype(np.uint8)
                    
                    # Apply Gaussian blur to smooth
                    diff_blurred = cv2.GaussianBlur(diff_uint8, (5, 5), 0)
                    
                    # Find contours
                    _, binary = cv2.threshold(diff_blurred, 50, 255, cv2.THRESH_BINARY)
                    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                    
                    # Filter contours by area (remove noise)
                    min_area = 10
                    significant_contours = [c for c in contours if cv2.contourArea(c) > min_area]
                    
                    # Draw contours in red
                    cv2.drawContours(vis_image, significant_contours, -1, (0, 0, 255), 2)
                    
                    logger.debug(f"Drew {len(significant_contours)} defect contours")
                except Exception as e:
                    logger.warning(f"Error drawing contours: {str(e)}")
            
            # Determine colors and text
            if is_anomalous:
                status_text = "Result: FAIL"
                border_color = (0, 0, 255)  # Red
                text_color = (0, 0, 255)    # Red
            else:
                status_text = "Result: PASS"
                border_color = (0, 255, 0)  # Green
                text_color = (0, 255, 0)    # Green
            
            score_text = f"Score: {anomaly_score:.3f}"
            
            # Draw colored border
            thickness = 4
            cv2.rectangle(vis_image, (0, 0), 
                         (vis_image.shape[1]-1, vis_image.shape[0]-1), 
                         border_color, thickness)
            
            # Draw background for text for better readability
            font = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = 0.7
            font_thickness = 2
            
            # Status text
            (text_width, text_height), baseline = cv2.getTextSize(
                status_text, font, font_scale, font_thickness)
            
            padding = 5
            cv2.rectangle(vis_image, 
                         (0, 0),
                         (text_width + 2*padding, text_height + baseline + 2*padding),
                         (0, 0, 0), -1)  # Black background
            
            cv2.putText(vis_image, status_text, (padding, padding + text_height),
                       font, font_scale, text_color, font_thickness)
            
            # Score text (below status)
            (score_width, score_height), _ = cv2.getTextSize(
                score_text, font, font_scale, font_thickness)
            
            cv2.rectangle(vis_image,
                         (0, text_height + baseline + 2*padding),
                         (score_width + 2*padding, text_height + baseline + score_height + baseline + 3*padding),
                         (0, 0, 0), -1)  # Black background
            
            cv2.putText(vis_image, score_text, 
                       (padding, text_height + baseline + padding + score_height),
                       font, font_scale, text_color, font_thickness)
            
            logger.debug(f"Visualization complete: {status_text}, {score_text}")
            return vis_image
        except Exception as e:
            logger.error(f"Error in visualization: {str(e)}")
            return original_image

    def visualize_detection_with_heatmap(self, original_image: np.ndarray,
                                         detection_result: Dict) -> Tuple[np.ndarray, np.ndarray]:
        """
        Create side-by-side visualization with original and heatmap.
        
        Args:
            original_image: Original input image
            detection_result: Detection result dictionary
            
        Returns:
            tuple: (annotated_image, heatmap_image)
        """
        try:
            annotated = self.visualize_detection(original_image, detection_result)
            heatmap = detection_result.get('heatmap')
            
            if heatmap is None:
                return annotated, None
            
            # Ensure heatmap is proper size
            if len(annotated.shape) == 3:
                heatmap_resized = cv2.resize(heatmap, 
                                            (annotated.shape[1], annotated.shape[0]))
            else:
                heatmap_resized = heatmap
            
            return annotated, heatmap_resized
        except Exception as e:
            logger.error(f"Error creating combined visualization: {str(e)}")
            return original_image, None

    def get_model_info(self) -> Dict:
        """
        Get information about the current model.
        
        Returns:
            dict: Model metadata and statistics
        """
        info = self.metadata.copy()
        if self.mean_image is not None:
            info['mean_image_shape'] = list(self.mean_image.shape)
            info['mean_image_stats'] = {
                'min': float(self.mean_image.min()),
                'max': float(self.mean_image.max()),
                'mean': float(self.mean_image.mean()),
                'std': float(self.mean_image.std())
            }
        if self.std_dev_image is not None:
            info['std_dev_image_shape'] = list(self.std_dev_image.shape)
            info['std_dev_image_stats'] = {
                'min': float(self.std_dev_image.min()),
                'max': float(self.std_dev_image.max()),
                'mean': float(self.std_dev_image.mean()),
                'std': float(self.std_dev_image.std())
            }
        return info
