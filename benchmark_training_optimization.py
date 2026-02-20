#!/usr/bin/env python3
"""
🚀 Training Performance Benchmark Script
Measures and compares training time with optimizations
"""

import os
import time
import argparse
import json
from pathlib import Path

def run_training_benchmark():
    """Run training and measure performance"""
    
    print("\n" + "="*70)
    print("🚀 TRAINING OPTIMIZATION BENCHMARK")
    print("="*70)
    
    # Test scenarios
    scenarios = [
        {
            "name": "OPTIMIZED (推荐)",
            "args": "--epochs 10 --batch-size 16 --lr 1e-3 --aug-factor 1 --augment",
            "expected_time": "5-15秒"
        },
        {
            "name": "BASELINE (对比)",
            "args": "--epochs 10 --batch-size 8 --lr 1e-4 --aug-factor 3 --augment",
            "expected_time": "30-60秒"
        }
    ]
    
    results = {}
    
    for scenario in scenarios:
        print(f"\n\n{'*'*70}")
        print(f"测试: {scenario['name']}")
        print(f"参数: {scenario['args']}")
        print(f"预期时间: {scenario['expected_time']}")
        print(f"{'*'*70}\n")
        
        cmd = f"python train_next_gen.py --data data/train/ {scenario['args']}"
        
        # Record start time
        start_time = time.time()
        os.system(cmd)
        elapsed = time.time() - start_time
        
        results[scenario['name']] = {
            'args': scenario['args'],
            'elapsed_time': elapsed,
            'expected': scenario['expected_time']
        }
        
        print(f"\n✅ 完成: {elapsed:.1f}秒")
    
    # Print summary
    print("\n" + "="*70)
    print("📊 性能对比摘要")
    print("="*70)
    
    for name, result in results.items():
        print(f"\n{name}:")
        print(f"  实际时间: {result['elapsed_time']:.1f}秒")
        print(f"  预期范围: {result['expected']}")
    
    if "OPTIMIZED (推荐)" in results and "BASELINE (对比)" in results:
        speedup = results["BASELINE (对比)"]['elapsed_time'] / results["OPTIMIZED (推荐)"]['elapsed_time']
        print(f"\n⚡ 优化加速: {speedup:.1f}倍")
    
    print("\n" + "="*70)
    
    # Save results
    results_file = "training_benchmark_results.json"
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"📁 结果已保存到: {results_file}")

if __name__ == "__main__":
    run_training_benchmark()
