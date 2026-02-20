#!/usr/bin/env python3
"""
detect_next_gen.py - 下一代模型检测脚本

提供高精度、高鲁棒性的异常检测
"""

import argparse
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import torch

import config
from next_gen_model import NextGenDetector


def detect_single(detector, image_path, save_result=False, output_dir=None):
    """检测单张图像"""
    print(f"\nDetecting: {image_path}")
    print("-" * 60)
    
    # 使用预处理器加载图像（包括黑边移除）
    from preprocessor import ImagePreprocessor
    preprocessor = ImagePreprocessor()
    img = preprocessor.load_image(image_path)
    
    if img is None:
        print(f"[ERROR] Failed to load image: {image_path}")
        return None
    
    # 转换为灰度图
    if len(img.shape) == 3:
        import cv2
        img_gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    else:
        img_gray = img
    
    # 检测
    start = time.time()
    anomaly_score, anomaly_map = detector.detect(img_gray)
    elapsed = (time.time() - start) * 1000
    
    # 判断是否异常
    is_anomalous = anomaly_score > detector.threshold
    
    # 显示结果
    status = "FAIL (Anomaly)" if is_anomalous else "PASS (Normal)"
    
    print(f"Status:         {status}")
    print(f"Anomaly Score:  {anomaly_score:.6f}")
    print(f"Threshold:      {detector.threshold:.6f}")
    print(f"Margin:         {abs(anomaly_score - detector.threshold):.6f}")
    print(f"Time:           {elapsed:.1f}ms")
    
    # 统计异常图
    print(f"\nAnomaly Map Statistics:")
    print(f"  Mean:   {np.mean(anomaly_map):.6f}")
    print(f"  Max:    {np.max(anomaly_map):.6f}")
    print(f"  Std:    {np.std(anomaly_map):.6f}")
    
    # 保存结果
    if save_result:
        save_detection_result(image_path, img, anomaly_map, anomaly_score, is_anomalous, detector.threshold, output_dir)
    
    return {
        'image': image_path,
        'anomaly_score': anomaly_score,
        'is_anomalous': is_anomalous,
        'time_ms': elapsed,
        'anomaly_map': anomaly_map
    }


def save_detection_result(image_path, original, anomaly_map, score, is_anomalous, threshold, output_dir):
    """保存检测结果"""
    from preprocessor import ImagePreprocessor
    
    if output_dir is None:
        output_dir = config.RESULTS_DIR
    
    output_path = Path(output_dir)
    image_name = Path(image_path).stem
    result_dir = output_path / image_name
    result_dir.mkdir(parents=True, exist_ok=True)
    
    # 保存异常图
    anomaly_uint8 = (anomaly_map * 255).astype(np.uint8)
    anomaly_color = cv2.applyColorMap(anomaly_uint8, cv2.COLORMAP_JET)
    cv2.imwrite(str(result_dir / "anomaly_map.png"), anomaly_color)
    
    # 保存叠加图
    if len(original.shape) == 2:
        original_color = cv2.cvtColor(original, cv2.COLOR_GRAY2BGR)
    else:
        original_color = original
    
    # 调整异常图尺寸匹配原图
    if anomaly_color.shape[:2] != original_color.shape[:2]:
        anomaly_color = cv2.resize(anomaly_color, (original_color.shape[1], original_color.shape[0]))
    
    overlay = cv2.addWeighted(original_color, 0.6, anomaly_color, 0.4, 0)
    
    # 添加文字
    status = "FAIL" if is_anomalous else "PASS"
    color = (0, 0, 255) if is_anomalous else (0, 255, 0)
    cv2.putText(overlay, f"{status} Score: {score:.4f}", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
    
    cv2.imwrite(str(result_dir / "overlay.png"), overlay)
    
    # 保存文本结果
    with open(result_dir / "result.txt", 'w') as f:
        f.write(f"Image: {image_path}\n")
        f.write(f"Anomaly Score: {score:.6f}\n")
        f.write(f"Threshold: {threshold:.6f}\n")
        f.write(f"Status: {status}\n")
    
    print(f"  Saved results to: {result_dir}")


def detect_batch(detector, batch_dir, save_results=False):
    """批量检测"""
    batch_path = Path(batch_dir)
    if not batch_path.exists():
        print(f"[ERROR] Directory not found: {batch_dir}")
        return []
    
    # 查找图像
    image_files = []
    for fmt in config.SUPPORTED_FORMATS:
        image_files.extend(batch_path.glob(f"*{fmt}"))
        image_files.extend(batch_path.glob(f"*{fmt.upper()}"))
    
    if not image_files:
        print(f"[ERROR] No images found in {batch_dir}")
        return []
    
    print(f"\nFound {len(image_files)} images")
    print("=" * 60)
    
    results = []
    for i, img_path in enumerate(image_files, 1):
        result = detect_single(detector, str(img_path), save_results)
        if result:
            result['image_name'] = img_path.name
            results.append(result)
        
        # 显示进度
        if i % 10 == 0 or i == len(image_files):
            print(f"\nProgress: {i}/{len(image_files)}")
    
    # 汇总
    print("\n" + "=" * 60)
    print("BATCH SUMMARY")
    print("=" * 60)
    
    total = len(results)
    anomalous = sum(1 for r in results if r['is_anomalous'])
    normal = total - anomalous
    avg_time = np.mean([r['time_ms'] for r in results])
    
    print(f"Total:      {total}")
    print(f"PASS:       {normal} ({normal/max(1,total)*100:.1f}%)")
    print(f"FAIL:       {anomalous} ({anomalous/max(1,total)*100:.1f}%)")
    print(f"Avg Time:   {avg_time:.1f}ms")
    print(f"Throughput: {1000/avg_time:.1f} images/sec")
    
    # 保存简单的检测报告
    from datetime import datetime
    
    report_path = Path(config.RESULTS_DIR) / 'DETECTION_REPORT.md'
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("# 检测结果报告\n\n")
        f.write(f"**时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write("## 摘要\n\n")
        f.write(f"- 总测试数: {total}\n")
        f.write(f"- 合格(PASS): {normal} ({normal/max(1,total)*100:.1f}%)\n")
        f.write(f"- 异常(FAIL): {anomalous} ({anomalous/max(1,total)*100:.1f}%)\n")
        f.write(f"- 平均检测时间: {avg_time:.1f}ms\n")
        f.write(f"- 阈值: {detector.threshold:.6f}\n\n")
        
        f.write("## 详细结果\n\n")
        f.write("| # | 图片 | 状态 | 异常分数 | 时间(ms) |\n")
        f.write("|---|------|------|---------|----------|\n")
        
        for i, r in enumerate(results, 1):
            status = "FAIL" if r['is_anomalous'] else "PASS"
            f.write(f"| {i} | {r.get('image_name', '')} | {status} | {r['anomaly_score']:.4f} | {r['time_ms']:.1f} |\n")
    
    print(f"\nReport saved to: {report_path}")
    
    return results


def compare_with_old(image_path):
    """对比新旧模型"""
    print("\n" + "=" * 70)
    print("Model Comparison")
    print("=" * 70)
    
    # 旧版CNN检测
    print("\n[1] Old CNN Model:")
    try:
        from cnn_model import CNNAnomalyDetector
        old_detector = CNNAnomalyDetector(model_save_dir=str(config.MODELS_DIR))
        if old_detector.load(prefix="cnn_autoencoder"):
            import cv2
            img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
            if img is not None:
                if old_detector.input_shape:
                    img = cv2.resize(img, (old_detector.input_shape[1], old_detector.input_shape[0]))
                img_norm = img.astype(np.float32) / 255.0
                
                start = time.time()
                error, is_anomalous = old_detector.detect(img_norm)
                elapsed = (time.time() - start) * 1000
                
                print(f"  Anomaly Score: {error:.6f}")
                print(f"  Threshold: {old_detector.threshold:.6f}")
                print(f"  Status: {'FAIL' if is_anomalous else 'PASS'}")
                print(f"  Time: {elapsed:.1f}ms")
        else:
            print("  Model not found")
    except Exception as e:
        print(f"  Error: {e}")
    
    # 新版检测
    print("\n[2] Next-Gen Model:")
    detector = NextGenDetector(model_save_dir=str(config.MODELS_DIR))
    if detector.load(prefix="next_gen"):
        detect_single(detector, image_path)
    else:
        print("  Model not found, please train first")


def main():
    parser = argparse.ArgumentParser(description="Next-Gen Anomaly Detection")
    parser.add_argument("--image", help="Single image to detect")
    parser.add_argument("--batch", help="Batch detection directory")
    parser.add_argument("--model-dir", default=str(config.MODELS_DIR), help="Model directory")
    parser.add_argument("--save", action="store_true", help="Save results")
    parser.add_argument("--compare", action="store_true", help="Compare with old model")
    
    args = parser.parse_args()
    
    print("=" * 70)
    print("Next-Gen Anomaly Detection")
    print("=" * 70)
    
    # 加载模型
    detector = NextGenDetector(model_save_dir=args.model_dir)

    # 尝试加载正式模型；若不存在则回退到best checkpoint
    loaded = detector.load(prefix="next_gen")
    if not loaded:
        loaded = detector.load(prefix="next_gen_best")
        if loaded:
            print(f"Loaded checkpoint: {args.model_dir}/next_gen_best_model.pt")

    if not loaded:
        print("\n[ERROR] Model not found! Please train first:")
        print("  python train_next_gen.py --data data/train/ --augment")
        sys.exit(1)
    
    print(f"Model loaded: {args.model_dir}/next_gen_model.pt")
    print(f"Threshold: {detector.threshold:.6f}")
    print(f"Input size: {detector.input_size}")
    print(f"Device: {detector.device}")
    
    # 执行检测
    if args.compare and args.image:
        compare_with_old(args.image)
    elif args.image:
        detect_single(detector, args.image, args.save)
    elif args.batch:
        detect_batch(detector, args.batch, args.save)
    else:
        print("\n[ERROR] Please specify --image, --batch, or --compare")
        print("\nExamples:")
        print("  python detect_next_gen.py --image test.jpg --save")
        print("  python detect_next_gen.py --batch data/test/ --save")
        print("  python detect_next_gen.py --image test.jpg --compare")


if __name__ == "__main__":
    main()
