#!/usr/bin/env python
"""
quick_start.py - Quick Start Example

This script demonstrates basic usage of TapeInspector:
1. Train the model with sample images
2. Detect anomalies in test images
3. Save and load models
"""

import sys
from pathlib import Path
from engine import AnomalyDetectionEngine
import config

def main():
    """Quick start example."""
    
    print("="*60)
    print("TapeInspector - Quick Start Example")
    print("="*60)
    
    # Initialize engine
    engine = AnomalyDetectionEngine()
    print("\n✓ Engine initialized")
    
    # Check if training data exists
    train_dir = config.TRAIN_DIR
    if not list(train_dir.glob("*")):
        print(f"\n⚠️  No training images found in {train_dir}")
        print("   Place qualified product images in data/train/ directory")
        print("   Supported formats: {config.SUPPORTED_FORMATS}")
        return
    
    # Train model
    print(f"\n📚 Training model from: {train_dir}")
    print("   This may take a moment...")
    
    success = engine.train(str(train_dir))
    if not success:
        print("❌ Training failed. Check logs for details.")
        return
    
    print("✓ Training completed successfully")
    
    # Save model
    model_dir = config.MODELS_DIR
    print(f"\n💾 Saving model to: {model_dir}")
    
    success = engine.save_model(str(model_dir))
    if not success:
        print("❌ Model save failed")
        return
    
    print("✓ Model saved")
    
    # Display model info
    print("\n📊 Model Information:")
    print("-"*40)
    info = engine.get_model_info()
    print(f"   Images used: {info.get('image_count', 'N/A')}")
    print(f"   Image shape: {info.get('image_shape', 'N/A')}")
    print(f"   Training date: {info.get('training_date', 'N/A')}")
    
    # Check test data
    test_dir = config.TEST_DIR
    test_images = list(test_dir.glob("*"))
    if not test_images:
        print(f"\n⚠️  No test images found in {test_dir}")
        print("   Place test product images in data/test/ directory")
        return
    
    # Test detection on first image
    print(f"\n🔍 Testing detection on first test image...")
    print("-"*40)
    
    test_image = str(test_images[0])
    result = engine.detect(test_image)
    
    if not result['success']:
        print(f"❌ Detection failed: {result['message']}")
        return
    
    print(f"   Image: {Path(test_image).name}")
    print(f"   Anomaly Score: {result['anomaly_score']:.4f}")
    print(f"   SSIM Score: {result['ssim_score']:.4f}")
    print(f"   Status: {'🔴 ANOMALY' if result['is_anomalous'] else '🟢 NORMAL'}")
    
    print("\n" + "="*60)
    print("✓ Quick start complete!")
    print("="*60)
    print("\nNext steps:")
    print("  1. Place more training images in data/train/")
    print("  2. Place test images in data/test/")
    print("  3. Run: python main.py train")
    print("  4. Run: python main.py detect --batch_dir data/test/ --save_result")
    print("  5. Run: python main.py interactive")
    print()

if __name__ == "__main__":
    main()
