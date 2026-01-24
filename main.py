"""
main.py - TapeInspector CLI Interface

Provides command-line interaction for training and testing the anomaly detection system.
"""

import sys
import logging
import argparse
import cv2
import csv
import time
import numpy as np
from pathlib import Path
from typing import Optional
from datetime import datetime

import config
from engine import AnomalyDetectionEngine
from preprocessor import ImagePreprocessor

# Configure logging
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format=config.LOG_FORMAT,
    handlers=[
        logging.FileHandler(config.LOG_FILE),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class TapeInspectorCLI:
    """Command-line interface for TapeInspector system."""

    def __init__(self):
        """Initialize the CLI."""
        self.engine = AnomalyDetectionEngine()
        self.preprocessor = ImagePreprocessor()
        self.csv_logger = None
        self.csv_file = None
        logger.info("TapeInspector initialized")

    def _init_csv_logger(self, csv_path: Optional[str] = None) -> Path:
        """
        Initialize CSV logger for detection results.
        
        Args:
            csv_path: Path to CSV file (default: results/log.csv)
            
        Returns:
            Path: Path to CSV file
        """
        if csv_path is None:
            csv_path = config.RESULTS_DIR / "log.csv"
        else:
            csv_path = Path(csv_path)
        
        # Create parent directory if needed
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Check if file exists (to decide on header)
        file_exists = csv_path.exists()
        
        try:
            self.csv_file = open(csv_path, 'a', newline='', encoding='utf-8')
            self.csv_logger = csv.DictWriter(
                self.csv_file,
                fieldnames=[
                    'timestamp',
                    'image_path',
                    'anomaly_score',
                    'ssim_score',
                    'is_anomalous',
                    'result',
                    'alignment_method',
                    'alignment_confidence',
                    'processing_time_ms',
                    'error_message'
                ]
            )
            
            # Write header if file is new
            if not file_exists:
                self.csv_logger.writeheader()
                logger.info(f"Created new CSV log: {csv_path}")
            else:
                logger.info(f"Appending to CSV log: {csv_path}")
            
            return csv_path
        except Exception as e:
            logger.error(f"Error initializing CSV logger: {str(e)}")
            return None

    def _log_detection_result(self, image_path: str, result: dict, 
                             processing_time_ms: float = 0.0) -> None:
        """
        Log detection result to CSV.
        
        Args:
            image_path: Path to detected image
            result: Detection result dictionary
            processing_time_ms: Processing time in milliseconds
        """
        if self.csv_logger is None:
            return
        
        try:
            alignment_info = result.get('alignment_info', {})
            
            row = {
                'timestamp': datetime.now().isoformat(),
                'image_path': Path(image_path).name,
                'anomaly_score': f"{result.get('anomaly_score', 0):.6f}",
                'ssim_score': f"{result.get('ssim_score', 0):.6f}",
                'is_anomalous': 'YES' if result.get('is_anomalous', False) else 'NO',
                'result': 'FAIL' if result.get('is_anomalous', False) else 'PASS',
                'alignment_method': alignment_info.get('method', 'N/A'),
                'alignment_confidence': f"{alignment_info.get('match_confidence', 0):.6f}",
                'processing_time_ms': f"{processing_time_ms:.2f}",
                'error_message': result.get('message', '') if not result.get('success', False) else ''
            }
            
            self.csv_logger.writerow(row)
            self.csv_file.flush()
            logger.debug(f"Logged result for {Path(image_path).name}")
        except Exception as e:
            logger.error(f"Error logging detection result: {str(e)}")

    def monitor_loop(self, watch_dir: str, model_dir: Optional[str] = None,
                     interval: float = 1.0, output_dir: Optional[str] = None) -> None:
        """
        Monitoring loop: read images from directory every interval seconds and detect.
        
        Simulates real-time inspection by monitoring a directory for new images
        and running detection on them. Results are saved with visualization.
        
        Args:
            watch_dir: Directory to monitor for images
            model_dir: Directory containing trained model
            interval: Interval between checks in seconds (default: 1.0 = 1 second)
            output_dir: Directory to save visualization results (default: results/)
        """
        # Setup
        watch_path = Path(watch_dir)
        if not watch_path.exists():
            logger.error(f"Watch directory not found: {watch_dir}")
            print(f"❌ Directory not found: {watch_dir}")
            return
        
        if model_dir is None:
            model_dir = str(config.MODELS_DIR)
        
        if output_dir is None:
            output_dir = str(config.RESULTS_DIR / "monitoring")
        
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Load model
        logger.info(f"Loading model from: {model_dir}")
        if not self.engine.load_model(model_dir):
            print(f"❌ Failed to load model from {model_dir}")
            return
        
        print("✓ Model loaded")
        
        # Initialize CSV logging
        csv_file = self._init_csv_logger(output_path / "log.csv")
        
        # Track processed files
        processed_files = set()
        
        print("\n" + "="*60)
        print("MONITORING MODE - Real-time Detection Loop")
        print("="*60)
        print(f"Watching: {watch_path}")
        print(f"Interval: {interval} second(s)")
        print(f"Model: {model_dir}")
        print(f"Output: {output_dir}")
        print(f"CSV Log: {csv_file}")
        print("Press Ctrl+C to stop")
        print("="*60 + "\n")
        
        detection_count = 0
        anomaly_count = 0
        start_time = time.time()
        
        try:
            while True:
                # Find new images
                image_files = []
                for fmt in config.SUPPORTED_FORMATS:
                    image_files.extend(watch_path.glob(f"*{fmt}"))
                    image_files.extend(watch_path.glob(f"*{fmt.upper()}"))
                
                image_files = list(set(image_files))  # Remove duplicates
                
                # Process new files
                for image_path in sorted(image_files):
                    if image_path in processed_files:
                        continue
                    
                    processed_files.add(image_path)
                    detection_count += 1
                    
                    # Detect with timing
                    start_detect = time.time()
                    result = self.engine.detect(str(image_path))
                    elapsed_ms = (time.time() - start_detect) * 1000
                    
                    # Log to CSV
                    self._log_detection_result(str(image_path), result, elapsed_ms)
                    
                    if result['success']:
                        is_anomalous = result.get('is_anomalous', False)
                        if is_anomalous:
                            anomaly_count += 1
                        
                        # Load original image for visualization
                        try:
                            original = cv2.imread(str(image_path))
                            if original is None:
                                # Try with preprocessor
                                original = self.preprocessor.load_image(str(image_path))
                            
                            if original is not None:
                                # Create visualization
                                vis = self.engine.visualize_detection(
                                    original, result,
                                    anomaly_score=result['anomaly_score'],
                                    is_anomalous=is_anomalous
                                )
                                
                                # Save visualization
                                output_file = output_path / f"{image_path.stem}_result.jpg"
                                cv2.imwrite(str(output_file), vis)
                                
                                # Save heatmap if available
                                if 'heatmap' in result and result['heatmap'] is not None:
                                    heatmap_file = output_path / f"{image_path.stem}_heatmap.jpg"
                                    cv2.imwrite(str(heatmap_file), result['heatmap'])
                        except Exception as e:
                            logger.warning(f"Error saving visualization: {str(e)}")
                        
                        # Print result
                        status = "🔴 FAIL" if is_anomalous else "🟢 PASS"
                        print(f"[{detection_count}] {image_path.name:40s} | {status} | Score: {result['anomaly_score']:.4f}")
                    else:
                        print(f"[{detection_count}] {image_path.name:40s} | ❌ ERROR | {result.get('message', '')}")
                
                # Sleep before next check
                time.sleep(interval)
        
        except KeyboardInterrupt:
            print("\n" + "="*60)
            print("Monitoring stopped by user")
            print("="*60)
        except Exception as e:
            logger.error(f"Error in monitoring loop: {str(e)}")
            print(f"❌ Error: {str(e)}")
        finally:
            # Close CSV file
            if self.csv_file:
                self.csv_file.close()
                logger.info(f"CSV log saved: {csv_file}")
            
            # Print summary
            elapsed_total = time.time() - start_time
            print("\n" + "="*60)
            print("MONITORING SUMMARY")
            print("="*60)
            print(f"Total time: {elapsed_total:.1f} seconds")
            print(f"Total detections: {detection_count}")
            print(f"Anomalies found: {anomaly_count}")
            print(f"PASS rate: {((detection_count - anomaly_count) / max(1, detection_count)) * 100:.1f}%")
            print(f"Results saved to: {output_dir}")
            print(f"CSV log: {csv_file}")
            print("="*60 + "\n")


    def train_command(self, args) -> None:
        """
        Train anomaly detection model.
        
        Args:
            args: Parsed command-line arguments
        """
        train_dir = args.train_dir or str(config.TRAIN_DIR)
        model_dir = args.model_dir or str(config.MODELS_DIR)
        
        logger.info(f"Starting training from: {train_dir}")
        logger.info(f"Model will be saved to: {model_dir}")
        
        # Train model
        success = self.engine.train(train_dir)
        if not success:
            logger.error("Training failed")
            print("❌ Training failed. Check logs for details.")
            return
        
        # Save model
        save_success = self.engine.save_model(model_dir)
        if not save_success:
            logger.error("Failed to save model")
            print("⚠️  Training completed but model save failed")
            return
        
        # Display model information
        model_info = self.engine.get_model_info()
        print("\n✅ Training completed successfully!")
        print(f"   Images used: {model_info.get('image_count', 'N/A')}")
        print(f"   Model saved to: {model_dir}")
        print(f"   Training date: {model_info.get('training_date', 'N/A')}")
        logger.info("Training completed and model saved")

    def detect_command(self, args) -> None:
        """
        Detect anomalies in test image(s).
        
        Args:
            args: Parsed command-line arguments
        """
        # Load model
        model_dir = args.model_dir or str(config.MODELS_DIR)
        if not Path(model_dir).exists():
            logger.error(f"Model directory not found: {model_dir}")
            print(f"❌ Model not found at {model_dir}. Train first using 'train' command.")
            return
        
        success = self.engine.load_model(model_dir)
        if not success:
            logger.error("Failed to load model")
            print("❌ Failed to load model. Make sure it's trained first.")
            return
        
        logger.info("Model loaded successfully")
        
        # Detect anomalies
        if args.image:
            # Single image detection
            self._detect_single_image(args.image, args.save_result)
        elif args.batch_dir:
            # Batch detection
            self._detect_batch(args.batch_dir, args.save_result)
        else:
            print("❌ Please provide either --image or --batch_dir")

    def _detect_single_image(self, image_path: str, save_result: bool) -> None:
        """
        Detect anomaly in single image.
        
        Args:
            image_path: Path to test image
            save_result: Whether to save detection results
        """
        logger.info(f"Detecting anomaly in: {image_path}")
        
        result = self.engine.detect(image_path)
        if not result['success']:
            logger.error(f"Detection failed: {result['message']}")
            print(f"❌ Detection failed: {result['message']}")
            return
        
        # Display results
        print("\n" + "="*60)
        print("ANOMALY DETECTION RESULT")
        print("="*60)
        print(f"Image: {image_path}")
        print(f"Anomaly Score: {result['anomaly_score']:.4f}")
        print(f"SSIM Score: {result['ssim_score']:.4f}")
        print(f"Status: {'🔴 ANOMALY DETECTED' if result['is_anomalous'] else '🟢 NO ANOMALY'}")
        
        # Display alignment information
        if 'alignment_info' in result and result['alignment_info']:
            align_info = result['alignment_info']
            print("-"*60)
            print("Alignment Information:")
            print(f"  Method: {align_info.get('method', 'N/A')}")
            if 'offset_x' in align_info and 'offset_y' in align_info:
                print(f"  Offset: ({align_info['offset_x']}, {align_info['offset_y']})")
            if 'match_confidence' in align_info:
                print(f"  Confidence: {align_info['match_confidence']:.4f}")
            if 'num_matches' in align_info:
                print(f"  Matches: {align_info['num_matches']}")
        
        print("="*60 + "\n")
        
        if save_result:
            self._save_detection_result(image_path, result)

    def _detect_batch(self, batch_dir: str, save_results: bool) -> None:
        """
        Detect anomalies in batch of images.
        
        Args:
            batch_dir: Directory containing test images
            save_results: Whether to save detection results
        """
        batch_path = Path(batch_dir)
        if not batch_path.exists():
            logger.error(f"Batch directory not found: {batch_dir}")
            print(f"❌ Directory not found: {batch_dir}")
            return
        
        # Find all image files
        image_files = []
        for fmt in config.SUPPORTED_FORMATS:
            image_files.extend(batch_path.glob(f"*{fmt}"))
            image_files.extend(batch_path.glob(f"*{fmt.upper()}"))
        
        image_files = list(set(image_files))
        if len(image_files) == 0:
            logger.warning(f"No images found in {batch_dir}")
            print(f"⚠️  No images found in {batch_dir}")
            return
        
        logger.info(f"Found {len(image_files)} images for batch detection")
        
        # Process each image
        results_summary = {
            'total': len(image_files),
            'anomalous': 0,
            'normal': 0,
            'failed': 0,
            'details': []
        }
        
        print(f"\nProcessing {len(image_files)} images...")
        print("-" * 60)
        
        for i, image_path in enumerate(image_files, 1):
            result = self.engine.detect(str(image_path))
            
            if not result['success']:
                results_summary['failed'] += 1
                status = "❌ FAILED"
            elif result['is_anomalous']:
                results_summary['anomalous'] += 1
                status = "🔴 ANOMALY"
            else:
                results_summary['normal'] += 1
                status = "🟢 NORMAL"
            
            print(f"[{i:3d}/{len(image_files)}] {image_path.name:30s} | Score: {result.get('anomaly_score', 0):.4f} | {status}")
            
            results_summary['details'].append({
                'image': str(image_path),
                'anomaly_score': result.get('anomaly_score', 0),
                'is_anomalous': result.get('is_anomalous', False),
                'message': result.get('message', 'Unknown')
            })
            
            if save_results:
                self._save_detection_result(str(image_path), result)
        
        # Print summary
        print("-" * 60)
        print(f"\nBatch Summary:")
        print(f"  Total images: {results_summary['total']}")
        print(f"  Normal: {results_summary['normal']}")
        print(f"  Anomalous: {results_summary['anomalous']}")
        print(f"  Failed: {results_summary['failed']}")
        print(f"  Detection rate: {(results_summary['anomalous'] / max(1, results_summary['total'] - results_summary['failed'])) * 100:.1f}%")

    def _save_detection_result(self, image_path: str, result: dict) -> None:
        """
        Save detection result (heatmap and metadata).
        
        Args:
            image_path: Original image path
            result: Detection result dictionary
        """
        try:
            image_name = Path(image_path).stem
            result_subdir = config.RESULTS_DIR / image_name
            result_subdir.mkdir(parents=True, exist_ok=True)
            
            # Save heatmap if available
            if 'heatmap' in result and result['heatmap'] is not None:
                heatmap_path = result_subdir / "heatmap.png"
                cv2.imwrite(str(heatmap_path), result['heatmap'])
                logger.debug(f"Saved heatmap: {heatmap_path}")
            
            # Save difference map
            if 'difference_map' in result and result['difference_map'] is not None:
                diff_normalized = (result['difference_map'] * 255).astype(np.uint8)
                diff_path = result_subdir / "difference_map.png"
                cv2.imwrite(str(diff_path), diff_normalized)
                logger.debug(f"Saved difference map: {diff_path}")
            
            # Save metadata
            metadata_path = result_subdir / "result.txt"
            with open(metadata_path, 'w') as f:
                f.write(f"Image: {image_path}\n")
                f.write(f"Anomaly Score: {result.get('anomaly_score', 0):.4f}\n")
                f.write(f"SSIM Score: {result.get('ssim_score', 0):.4f}\n")
                f.write(f"Anomalous: {result.get('is_anomalous', False)}\n")
                f.write(f"Message: {result.get('message', '')}\n")
            
            logger.info(f"Detection results saved to {result_subdir}")
            print(f"   Results saved to: {result_subdir}")
        except Exception as e:
            logger.error(f"Error saving detection result: {str(e)}")

    def interactive_mode(self) -> None:
        """Interactive command loop."""
        print("\n" + "="*60)
        print("TapeInspector - Industrial Anomaly Detection System")
        print("="*60)
        print("Commands:")
        print("  train          - Train model from images in data/train")
        print("  detect         - Detect anomaly in single image")
        print("  batch          - Batch detect images in directory")
        print("  camera         - Capture and detect from camera")
        print("  info           - Show model information")
        print("  help           - Show help")
        print("  exit           - Exit program")
        print("="*60 + "\n")
        
        while True:
            try:
                user_input = input("TapeInspector> ").strip().lower()
                
                if not user_input:
                    continue
                
                if user_input == "exit" or user_input == "quit":
                    print("Goodbye!")
                    break
                
                elif user_input == "train":
                    print(f"Training from: {config.TRAIN_DIR}")
                    args = argparse.Namespace(train_dir=None, model_dir=None)
                    self.train_command(args)
                
                elif user_input == "detect":
                    image_path = input("Image path: ").strip()
                    if image_path:
                        save = input("Save results? (y/n): ").lower() == 'y'
                        args = argparse.Namespace(model_dir=None, image=image_path, batch_dir=None, save_result=save)
                        self.detect_command(args)
                
                elif user_input == "batch":
                    batch_dir = input("Batch directory: ").strip()
                    if batch_dir:
                        save = input("Save results? (y/n): ").lower() == 'y'
                        args = argparse.Namespace(model_dir=None, image=None, batch_dir=batch_dir, save_result=save)
                        self.detect_command(args)
                
                elif user_input == "camera":
                    self.camera_command()
                
                elif user_input == "info":
                    self.info_command()
                
                elif user_input == "help":
                    print("\nAvailable commands:")
                    print("  train              - Train model from data/train directory")
                    print("  detect <image>     - Detect anomaly in single image")
                    print("  batch <directory>  - Batch detect images in directory")
                    print("  camera             - Capture from camera and detect")
                    print("  info               - Show current model information")
                    print("  help               - Show this help message")
                    print("  exit               - Exit program\n")
                
                else:
                    print("Unknown command. Type 'help' for available commands.")
            
            except KeyboardInterrupt:
                print("\nInterrupted. Type 'exit' to quit.")
            except Exception as e:
                logger.error(f"Error in interactive mode: {str(e)}")
                print(f"Error: {str(e)}")

    def camera_command(self) -> None:
        """Capture image from camera and detect anomaly."""
        print("Opening camera...")
        frame = self.engine.capture_live_image(config.CAMERA_INDEX, frame_count=10)
        
        if frame is None:
            print("❌ Failed to capture from camera")
            return
        
        # Save captured image
        capture_path = config.RESULTS_DIR / "camera_capture.jpg"
        cv2.imwrite(str(capture_path), frame)
        print(f"Captured image saved to: {capture_path}")
        
        # Detect
        result = self.engine.detect(str(capture_path))
        if result['success']:
            print(f"Anomaly Score: {result['anomaly_score']:.4f}")
            print(f"Status: {'🔴 ANOMALY DETECTED' if result['is_anomalous'] else '🟢 NO ANOMALY'}")
        else:
            print(f"Detection failed: {result['message']}")

    def info_command(self) -> None:
        """Show model information."""
        info = self.engine.get_model_info()
        print("\nModel Information:")
        print("-" * 40)
        for key, value in info.items():
            if not isinstance(value, dict):
                print(f"  {key}: {value}")
        print("-" * 40 + "\n")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="TapeInspector - Industrial Anomaly Detection System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py train
  python main.py detect --image path/to/image.jpg
  python main.py detect --batch_dir path/to/images/ --save_result
  python main.py interactive
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Command to execute')
    
    # Train command
    train_parser = subparsers.add_parser('train', help='Train anomaly detection model')
    train_parser.add_argument('--train_dir', help='Directory with training images')
    train_parser.add_argument('--model_dir', help='Directory to save model')
    
    # Detect command
    detect_parser = subparsers.add_parser('detect', help='Detect anomalies in images')
    detect_parser.add_argument('--image', help='Single image path')
    detect_parser.add_argument('--batch_dir', help='Directory with multiple images')
    detect_parser.add_argument('--model_dir', help='Directory containing trained model')
    detect_parser.add_argument('--save_result', action='store_true', help='Save detection results')
    
    # Monitor command
    monitor_parser = subparsers.add_parser('monitor', help='Monitor directory for real-time detection')
    monitor_parser.add_argument('--watch_dir', required=True, help='Directory to monitor for new images')
    monitor_parser.add_argument('--model_dir', help='Directory containing trained model')
    monitor_parser.add_argument('--interval', type=float, default=1.0, help='Check interval in seconds (default: 1.0)')
    monitor_parser.add_argument('--output_dir', help='Directory to save results')
    
    # Interactive mode
    subparsers.add_parser('interactive', help='Interactive mode')
    
    args = parser.parse_args()
    
    # Create CLI instance
    cli = TapeInspectorCLI()
    
    # Execute command
    if args.command == 'train':
        cli.train_command(args)
    elif args.command == 'detect':
        cli.detect_command(args)
    elif args.command == 'monitor':
        cli.monitor_loop(
            watch_dir=args.watch_dir,
            model_dir=args.model_dir,
            interval=args.interval,
            output_dir=args.output_dir
        )
    elif args.command == 'interactive':
        cli.interactive_mode()
    else:
        # Default to interactive mode if no command
        cli.interactive_mode()


if __name__ == '__main__':
    main()

