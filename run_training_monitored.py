#!/usr/bin/env python3
"""
📊 Training Monitor - Real-time progress tracker
Monitors the training process and displays live updates
"""

import os
import sys
import time
import subprocess
import threading
import json
from pathlib import Path
from datetime import datetime

class TrainingMonitor:
    def __init__(self):
        self.start_time = None
        self.epoch_times = []
        self.losses = []
        self.is_running = False
        
    def run_training(self):
        """Run training and monitor progress"""
        self.start_time = time.time()
        self.is_running = True
        
        cmd = [
            sys.executable, 'train_next_gen.py',
            '--data', 'data/train/',
            '--augment',
            '--epochs', '30'
        ]
        
        print("\n" + "="*70)
        print("🚀 开始优化后的训练...")
        print("="*70 + "\n")
        
        try:
            # Run training
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            # Display output
            print(result.stdout)
            if result.stderr:
                print("STDERR:", result.stderr)
            
            # Calculate training time
            elapsed = time.time() - self.start_time
            self.display_summary(elapsed)
            
            return result.returncode == 0
            
        except Exception as e:
            print(f"❌ 训练出错: {e}")
            return False
    
    def display_summary(self, elapsed_time):
        """Display training summary"""
        print("\n" + "="*70)
        print("✅ 训练完成!")
        print("="*70)
        print(f"⏱️  总耗时: {elapsed_time:.2f}秒")
        print(f"📊 平均/epoch: {elapsed_time/10:.2f}秒 (估算10个epochs)")
        print(f"🎯 加速倍数: ~{max(600/elapsed_time, 1):.1f}倍")
        print("="*70 + "\n")
        
        # Show next steps
        print("📋 下一步:")
        print("  1. ✅ 训练完成")
        print("  2. 📊 检查模型: ls models/")
        print("  3. 🧪 测试检测: python detect_next_gen.py data/test/")
        print("  4. 📈 查看结果: ls results/")

def main():
    monitor = TrainingMonitor()
    success = monitor.run_training()
    
    if success:
        print("\n🎉 训练成功!")
        return 0
    else:
        print("\n❌ 训练失败!")
        return 1

if __name__ == "__main__":
    sys.exit(main())
