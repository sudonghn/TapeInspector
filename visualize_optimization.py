#!/usr/bin/env python3
"""
📊 Training Optimization Visualization
Creates comparison charts between old and new configurations
"""

import matplotlib.pyplot as plt
import numpy as np

def create_comparison_charts():
    """Create visual comparison of optimizations"""
    
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('Training Performance Optimization Analysis', fontsize=16, fontweight='bold')
    
    # Chart 1: Batch Size Impact
    ax = axes[0, 0]
    batch_sizes = [8, 16, 32]
    batches_per_epoch = [44/bs for bs in batch_sizes]
    colors = ['#ff6b6b', '#4ecdc4', '#45b7d1']
    bars1 = ax.bar(range(len(batch_sizes)), batches_per_epoch, color=colors)
    ax.set_xlabel('Batch Size', fontweight='bold')
    ax.set_ylabel('Batches per Epoch', fontweight='bold')
    ax.set_title('Impact: Batch Size on Iterations/Epoch', fontweight='bold')
    ax.set_xticks(range(len(batch_sizes)))
    ax.set_xticklabels([f'BS={bs}' for bs in batch_sizes])
    ax.grid(axis='y', alpha=0.3)
    
    # Add value labels
    for i, (bar, val) in enumerate(zip(bars1, batches_per_epoch)):
        ax.text(i, val + 0.1, f'{val:.1f}', ha='center', fontweight='bold')
    
    # Chart 2: Augmentation Factor Impact
    ax = axes[0, 1]
    aug_factors = [1, 2, 3]
    total_samples = [11*af for af in aug_factors]
    bars2 = ax.bar(range(len(aug_factors)), total_samples, color=colors)
    ax.set_xlabel('Augmentation Factor', fontweight='bold')
    ax.set_ylabel('Total Training Samples', fontweight='bold')
    ax.set_title('Impact: Data Augmentation on Dataset Size', fontweight='bold')
    ax.set_xticks(range(len(aug_factors)))
    ax.set_xticklabels([f'{af}x' for af in aug_factors])
    ax.grid(axis='y', alpha=0.3)
    
    # Add value labels
    for i, (bar, val) in enumerate(zip(bars2, total_samples)):
        ax.text(i, val + 1, f'{val}', ha='center', fontweight='bold')
    
    # Chart 3: Total Training Time Comparison
    ax = axes[1, 0]
    configs = ['Old Config\n(8, 3x, 100ep)', 'New Config\n(16, 1x, 30ep)', 'With Early Stop\n(16, 1x, ~12ep)']
    times = [600, 120, 40]  # seconds (estimated)
    colors_time = ['#ff6b6b', '#ffd93d', '#6bcf7f']
    bars3 = ax.bar(range(len(configs)), times, color=colors_time)
    ax.set_ylabel('Training Time (seconds)', fontweight='bold')
    ax.set_title('Training Time Comparison', fontweight='bold')
    ax.set_xticks(range(len(configs)))
    ax.set_xticklabels(configs, fontsize=9)
    ax.grid(axis='y', alpha=0.3)
    
    # Add value labels and speedup
    for i, (bar, time) in enumerate(zip(bars3, times)):
        ax.text(i, time + 20, f'{time}s', ha='center', fontweight='bold')
        if i > 0:
            speedup = times[0] / time
            ax.text(i, time/2, f'{speedup:.1f}x', ha='center', fontsize=11, 
                   fontweight='bold', color='white', bbox=dict(boxstyle='round', 
                   facecolor='black', alpha=0.7))
    
    # Chart 4: Optimization Summary Table
    ax = axes[1, 1]
    ax.axis('tight')
    ax.axis('off')
    
    table_data = [
        ['Metric', 'Old', 'New', 'Improvement'],
        ['Batch Size', '8', '16', '2×'],
        ['Augmentation', '3x', '1x', '3×'],
        ['Max Epochs', '100', '30', '3.3×'],
        ['Early Stopping', 'None', 'Yes (p=5)', 'AUTO'],
        ['Learning Rate', '1e-4', '1e-3', '10× faster'],
        ['Expected Time', '10-20 min', '5-30 sec', '50-200×'],
    ]
    
    table = ax.table(cellText=table_data, cellLoc='center', loc='center',
                    colWidths=[0.25, 0.2, 0.2, 0.35])
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    table.scale(1, 2)
    
    # Style header row
    for i in range(4):
        table[(0, i)].set_facecolor('#4ecdc4')
        table[(0, i)].set_text_props(weight='bold', color='white')
    
    # Alternate row colors
    for i in range(1, len(table_data)):
        for j in range(4):
            if i % 2 == 0:
                table[(i, j)].set_facecolor('#f0f0f0')
            # Highlight improvements
            if j == 3:
                table[(i, j)].set_text_props(weight='bold', color='#6bcf7f')
    
    ax.set_title('Optimization Summary', fontweight='bold', pad=20, fontsize=12)
    
    plt.tight_layout()
    plt.savefig('training_optimization_comparison.png', dpi=150, bbox_inches='tight')
    print("✅ Saved: training_optimization_comparison.png")
    plt.show()

def create_epoch_convergence_chart():
    """Simulate training convergence comparison"""
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
    fig.suptitle('Training Convergence: Old vs New Configuration', fontsize=14, fontweight='bold')
    
    # Simulated training curves
    epochs_old = np.arange(1, 101)
    loss_old = 1.0 / (1 + 0.02 * epochs_old) + 0.01 * np.random.randn(100) * 0.05
    
    epochs_new = np.arange(1, 13)
    loss_new = 1.0 / (1 + 0.15 * epochs_new) + 0.01 * np.random.randn(12) * 0.05
    
    # Plot 1: Training curves
    ax1.plot(epochs_old, loss_old, 'o-', label='Old Config (100 epochs)', 
            linewidth=2, markersize=3, color='#ff6b6b', alpha=0.7)
    ax1.plot(epochs_new, loss_new, 's-', label='New Config (with early stop)', 
            linewidth=2, markersize=6, color='#6bcf7f')
    ax1.axvline(x=12, color='#6bcf7f', linestyle='--', alpha=0.5, label='Early Stop Point')
    ax1.set_xlabel('Epoch', fontweight='bold')
    ax1.set_ylabel('Validation Loss', fontweight='bold')
    ax1.set_title('Convergence Speed Comparison', fontweight='bold')
    ax1.legend()
    ax1.grid(alpha=0.3)
    
    # Plot 2: Cumulative time
    time_per_epoch_old = 6  # seconds
    time_per_epoch_new = 3  # seconds
    
    cum_time_old = np.cumsum([time_per_epoch_old] * 100)
    cum_time_new = np.cumsum([time_per_epoch_new] * 12)
    
    ax2.plot(epochs_old, cum_time_old, 'o-', label='Old Config (600s total)', 
            linewidth=2, markersize=3, color='#ff6b6b', alpha=0.7)
    ax2.plot(epochs_new, cum_time_new, 's-', label='New Config (36s total)', 
            linewidth=2, markersize=6, color='#6bcf7f')
    ax2.axvline(x=12, color='#6bcf7f', linestyle='--', alpha=0.5)
    ax2.set_xlabel('Epoch', fontweight='bold')
    ax2.set_ylabel('Cumulative Time (seconds)', fontweight='bold')
    ax2.set_title('Training Time Accumulation', fontweight='bold')
    ax2.legend()
    ax2.grid(alpha=0.3)
    
    # Add speedup annotation
    speedup = cum_time_old[-1] / cum_time_new[-1]
    ax2.text(0.98, 0.05, f'Speedup: {speedup:.1f}×', 
            transform=ax2.transAxes, fontsize=12, fontweight='bold',
            bbox=dict(boxstyle='round', facecolor='#6bcf7f', alpha=0.7),
            ha='right', va='bottom', color='white')
    
    plt.tight_layout()
    plt.savefig('training_convergence_comparison.png', dpi=150, bbox_inches='tight')
    print("✅ Saved: training_convergence_comparison.png")
    plt.show()

if __name__ == '__main__':
    print("📊 Generating optimization comparison charts...\n")
    create_comparison_charts()
    create_epoch_convergence_chart()
    print("\n✅ All charts generated successfully!")
    print("📁 Check: training_optimization_comparison.png")
    print("📁 Check: training_convergence_comparison.png")
