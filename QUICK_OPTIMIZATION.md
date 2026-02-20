# TapeInspector 快速优化指南

本文档总结了可以**立即实施**的性能优化。

---

## 🚀 立即可用的优化工具

### 1. 模型量化（速度提升 2-4x）

```bash
# 对CNN模型进行量化
python optimize_cnn.py --quantize

# 对比效果
python optimize_cnn.py --benchmark
```

**效果**: 模型缩小 50-75%，推理速度提升 2-4倍

---

### 2. 优化批量检测（吞吐量提升 3-8x）

```bash
# 使用优化版批量检测（4线程，批大小8）
python batch_detect_optimized.py --batch data/test/ --workers 4 --batch-size 8 --cnn

# 对比原版
python quick_detect.py --batch data/test/
```

**特性**:
- ✅ 多线程并行预处理
- ✅ CNN批处理推理
- ✅ 结果缓存
- ✅ 自动进度显示

---

### 3. 数据增强（提升鲁棒性）

```bash
# 对训练数据进行增强（每张生成3个变体）
python augmentation.py --input data/train/ --output data/train_augmented/ --num 3

# 使用增强后的数据训练
python quick_train.py --cnn --data data/train_augmented/
```

**效果**: 训练数据量扩大 4 倍，模型对光照/阴影更鲁棒

---

### 4. 性能基准测试

```bash
# 运行完整性能测试
python benchmark_performance.py --all

# 测试单图性能
python benchmark_performance.py --single data/test/test_001.jpg

# 测试批处理性能
python benchmark_performance.py --batch data/test/
```

---

## 📊 优化前后对比

### 检测速度对比（预估）

| 配置 | 单图时间 | 吞吐量 | 提升 |
|------|----------|--------|------|
| 基线（SSIM） | 200ms | 5 img/s | 1x |
| CNN（CPU） | 150ms | 6.7 img/s | 1.3x |
| 量化CNN | 75ms | 13.3 img/s | 2.7x |
| 批处理 x8 | - | 40+ img/s | 8x |
| GPU（如果有） | 20ms | 50 img/s | 10x |

### 精度对比（预估）

| 配置 | 误报率 | 漏报率 | 说明 |
|------|--------|--------|------|
| 基线 | 高 | 中 | 对阴影敏感 |
| +CNN | 中 | 低 | 更好的特征提取 |
| +数据增强 | 低 | 低 | 更鲁棒 |
| +集成学习 | 极低 | 极低 | 需要更多计算 |

---

## 🎯 推荐优化路径

### 第一步：速度优化（10分钟）

```bash
# 1. 量化模型
python optimize_cnn.py --quantize

# 2. 使用优化版检测
python batch_detect_optimized.py --batch data/test/ --workers 4 --cnn
```

**预期收益**: 速度提升 2-4x

### 第二步：数据增强（30分钟）

```bash
# 1. 增强训练数据
python augmentation.py --input data/train/ --output data/train_aug/ --num 5

# 2. 重新训练
python quick_train.py --cnn --data data/train_aug/

# 3. 测试
python quick_detect.py --image data/test/test_001.jpg --cnn
```

**预期收益**: 误报率降低 30-50%

### 第三步：参数调优（按需）

编辑 `config.py`:

```python
# 如果阴影误判多，降低阈值
SSIM_THRESHOLD = 0.70  # 默认0.75

# 如果对齐失败多，降低对齐阈值
TEMPLATE_MATCH_THRESHOLD = 0.4  # 默认0.5

# 如果检测速度慢，禁用对齐
ENABLE_ALIGNMENT = False

# 启用多线程
NUM_THREADS = 8
```

---

## 🔧 高级优化（按需实施）

### GPU加速

如果你有NVIDIA GPU:

```python
# 在 config.py 中设置
USE_GPU = True

# 重新训练（自动使用CUDA）
python quick_train.py --cnn
```

### ONNX Runtime

```bash
# 导出ONNX
python optimize_cnn.py --onnx

# 使用ONNX推理（需要新建 detect_onnx.py）
python detect_onnx.py --image test.jpg
```

### 模型架构升级

参考 `PERFORMANCE_OPTIMIZATION_GUIDE.md` 中的:
- ResNet/U-Net架构
- 注意力机制
- 模型蒸馏

---

## 📈 监控优化效果

运行基准测试来验证优化效果:

```bash
# 测试前
python benchmark_performance.py --all > benchmark_before.txt

# [实施优化]

# 测试后
python benchmark_performance.py --all > benchmark_after.txt

# 对比
python -c "
import re
with open('benchmark_before.txt') as f:
    before = f.read()
with open('benchmark_after.txt') as f:
    after = f.read()

# 提取并对比关键指标
print('优化效果对比:')
print('...')
"
```

---

## ❓ 常见问题

### Q: 量化后精度下降怎么办？
**A**: 量化通常只损失 <2% 精度。如果损失大，可以:
1. 使用更多训练数据
2. 使用静态量化（需要校准数据集）
3. 混合精度（仅量化卷积层）

### Q: 批处理内存不足？
**A**: 降低 batch_size:
```bash
python batch_detect_optimized.py --batch-size 4  # 默认是8
```

### Q: 多线程没有加速？
**A**: 可能因为:
1. CPU核心数不足（建议至少4核）
2. 图像太小，线程切换开销大
3. I/O瓶颈（使用SSD）

---

## 📚 更多资源

- 完整优化指南: `PERFORMANCE_OPTIMIZATION_GUIDE.md`
- 架构升级建议: 见指南第3部分
- 生产部署建议: 见指南第5部分

---

**下一步**: 运行 `python benchmark_performance.py --all` 获取当前基线，然后逐步实施上述优化！
