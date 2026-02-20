#!/usr/bin/env python3
"""
train_next_gen.py - 下一代模型训练脚本

特性：
1. 自动数据增强
2. 早停机制
3. 学习率调度
4. 可视化训练过程
5. 模型检查点
"""

import argparse
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import torch
import matplotlib.pyplot as plt

import config
from next_gen_model import NextGenDetector
from augmentation import ImageAugmenter


def load_and_prepare_data(train_dir, target_size=None, augment=True, aug_factor=3):
    """
    加载并准备训练数据
    
    Args:
        train_dir: 训练数据目录
        target_size: 目标尺寸 (H, W)
        augment: 是否数据增强
        aug_factor: 每个图像生成多少增强版本
    
    Returns:
        images: [N, H, W] numpy array
    """
    from preprocessor import ImagePreprocessor
    
    train_path = Path(train_dir)
    if not train_path.exists():
        print(f"[ERROR] Directory not found: {train_dir}")
        return None
    
    # 查找图像
    image_files = []
    for fmt in config.SUPPORTED_FORMATS:
        image_files.extend(train_path.glob(f"*{fmt}"))
        image_files.extend(train_path.glob(f"*{fmt.upper()}"))
    
    if not image_files:
        print(f"[ERROR] No images found in {train_dir}")
        return None
    
    print(f"[INFO] Found {len(image_files)} training images")
    
    # 确定目标尺寸
    if target_size is None:
        # 使用第一张图像的尺寸（缩放后）
        sample = cv2.imread(str(image_files[0]), cv2.IMREAD_GRAYSCALE)
        if sample is not None:
            h, w = sample.shape
            target_h = (int(h * config.IMAGE_SCALE_FACTOR) // 16) * 16  # 确保能被16整除
            target_w = (int(w * config.IMAGE_SCALE_FACTOR) // 16) * 16
            target_size = (target_h, target_w)
        else:
            target_size = (480, 640)  # 默认尺寸
    
    print(f"[INFO] Target size: {target_size}")
    
    # 加载图像
    images = []
    for img_path in image_files:
        img = cv2.imread(str(img_path), cv2.IMREAD_GRAYSCALE)
        if img is not None:
            # Resize
            img = cv2.resize(img, (target_size[1], target_size[0]), interpolation=cv2.INTER_AREA)
            images.append(img)
    
    if not images:
        print("[ERROR] Failed to load any images")
        return None
    
    images = np.array(images)
    print(f"[OK] Loaded {len(images)} images")
    
    # 数据增强
    if augment:
        print(f"[INFO] Augmenting data (factor={aug_factor})...")
        augmenter = ImageAugmenter(seed=42)
        
        augmented = []
        for img in images:
            # 添加原图
            augmented.append(img)
            # 添加增强版本
            for _ in range(aug_factor):
                aug_img = augmenter.augment(img)
                augmented.append(aug_img)
        
        images = np.array(augmented)
        print(f"[OK] Augmented to {len(images)} images")
    
    # 归一化
    images = images.astype(np.float32) / 255.0
    
    return images, target_size


def plot_training_history(history, save_path):
    """绘制训练历史"""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    
    # 损失曲线
    axes[0].plot(history['train_loss'], label='Train Loss')
    axes[0].plot(history['val_loss'], label='Val Loss')
    axes[0].set_xlabel('Epoch')
    axes[0].set_ylabel('Loss')
    axes[0].set_title('Training Loss')
    axes[0].legend()
    axes[0].grid(True)
    
    # 阈值变化
    axes[1].plot(history['threshold'], label='Threshold', color='orange')
    axes[1].set_xlabel('Epoch')
    axes[1].set_ylabel('Threshold')
    axes[1].set_title('Anomaly Threshold')
    axes[1].legend()
    axes[1].grid(True)
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=150)
    print(f"[OK] Training history saved to {save_path}")


def visualize_reconstruction(detector, test_images, save_path):
    """可视化重建效果"""
    detector.model.eval()
    
    n_samples = min(4, len(test_images))
    fig, axes = plt.subplots(n_samples, 3, figsize=(9, 3*n_samples))
    
    if n_samples == 1:
        axes = axes.reshape(1, -1)
    
    for i in range(n_samples):
        img = test_images[i]
        score, anomaly_map = detector.detect(img)
        
        # 获取重建
        with torch.no_grad():
            tensor = torch.from_numpy(img).float().unsqueeze(0).unsqueeze(0).to(detector.device)
            recon, _, _ = detector.model(tensor)
            recon_img = recon.cpu().numpy()[0, 0]
        
        axes[i, 0].imshow(img, cmap='gray')
        axes[i, 0].set_title('Original')
        axes[i, 0].axis('off')
        
        axes[i, 1].imshow(recon_img, cmap='gray')
        axes[i, 1].set_title(f'Reconstruction\nScore: {score:.4f}')
        axes[i, 1].axis('off')
        
        axes[i, 2].imshow(anomaly_map, cmap='hot')
        axes[i, 2].set_title('Anomaly Map')
        axes[i, 2].axis('off')
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=150)
    print(f"[OK] Reconstruction visualization saved to {save_path}")


def main():
    parser = argparse.ArgumentParser(description="Train Next-Gen Anomaly Detection Model")
    parser.add_argument("--data", default=str(config.TRAIN_DIR), help="Training data directory")
    parser.add_argument("--model-dir", default=str(config.MODELS_DIR), help="Model save directory")
    parser.add_argument("--epochs", type=int, default=30, help="Training epochs (max, with early stopping)")
    parser.add_argument("--batch-size", type=int, default=16, help="Batch size (OPTIMIZED: 8→16)")
    parser.add_argument("--lr", type=float, default=1e-3, help="Learning rate (OPTIMIZED: 1e-4→1e-3)")
    parser.add_argument("--augment", action="store_true", help="Enable data augmentation")
    parser.add_argument("--aug-factor", type=int, default=1, help="Augmentation factor (OPTIMIZED: 3→1)")
    parser.add_argument("--memory-size", type=int, default=100, help="Memory module size")
    parser.add_argument("--val-split", type=float, default=0.1, help="Validation split")
    parser.add_argument("--no-visualization", action="store_true", help="Disable visualization")
    
    args = parser.parse_args()
    
    print("=" * 70)
    print("Next-Gen Anomaly Detection Model Training [OPTIMIZED v3.0]")
    print("="  * 70)
    print(f"📊 Data: {args.data}")
    print(f"⏱️  Epochs: {args.epochs} (max, with EARLY STOPPING)")
    print(f"📦 Batch: {args.batch_size} (↑from 8), LR: {args.lr} (↑from 1e-4)")
    print(f"🔄 Augmentation: {args.aug_factor}x factor" if args.augment else "Augmentation: OFF")
    print(f"⚡ Expected training time: 2-5 minutes (was 10-20 minutes)")
    print("=" * 70)
    
    # 加载数据
    print("\n[1/4] Loading data...")
    data = load_and_prepare_data(
        args.data,
        target_size=None,
        augment=args.augment,
        aug_factor=args.aug_factor
    )
    
    if data is None:
        sys.exit(1)
    
    images, input_size = data
    
    # 创建检测器
    print("\n[2/4] Building model...")
    detector = NextGenDetector(
        model_save_dir=args.model_dir,
        input_size=input_size
    )
    
    # 显示模型信息
    total_params = sum(p.numel() for p in detector.model.parameters())
    print(f"Model parameters: {total_params:,} (~{total_params*4/1024/1024:.2f} MB)")
    
    # 训练
    print("\n[3/4] Training...")
    start_time = time.time()
    
    stats = detector.train(
        images=images,
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        validation_split=args.val_split
    )
    
    train_time = time.time() - start_time
    
    print(f"\n[OK] Training completed in {train_time:.1f}s")
    print(f"Final threshold: {stats['threshold']:.6f}")
    print(f"Final val_loss: {stats['val_loss']:.6f}")
    
    # 保存最终模型
    detector.save(prefix="next_gen")
    
    # 可视化（如果启用）
    if not args.no_visualization:
        print("\n[4/4] Generating visualizations...")
        
        # 重建可视化
        test_indices = np.random.choice(len(images), min(4, len(images)), replace=False)
        test_images = images[test_indices]
        visualize_reconstruction(detector, test_images, Path(args.model_dir) / "reconstruction.png")
    
    print("\n" + "=" * 70)
    print("Training Complete!")
    print("=" * 70)
    print(f"\nNext steps:")
    print(f"  1. Detect: python detect_next_gen.py --image path/to/image.jpg")
    print(f"  2. Batch:  python detect_next_gen.py --batch path/to/images/")
    print(f"  3. Compare: python compare_models.py --image path/to/image.jpg")


if __name__ == "__main__":
    main()
