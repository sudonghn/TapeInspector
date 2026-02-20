# 阴影鲁棒性改进 v2.1

## 问题描述
原始系统对有阴影的图片容易产生误判（FAIL），即使这些图片实际上是合格的。

## 改进内容

### 1. 新增阴影去除算法

#### 1.1 LAB颜色空间阴影去除 (`shadow_removal_advanced`)
- 转换到LAB颜色空间，分离亮度(L)和颜色(AB)通道
- 对L通道应用CLAHE增强
- 使用自适应阈值检测阴影区域
- 使用inpainting修复阴影区域
- **适用场景**：强阴影、颜色差异大的图像

#### 1.2 梯度域阴影去除 (`shadow_removal_gradient`)
- 使用大核中值滤波估计背景
- 减去背景保留高频细节
- **适用场景**：渐变光照、柔和阴影

### 2. 新增光照归一化算法

#### 2.1 DoG光照归一化 (`illumination_normalization_dod`)
- 使用差分高斯(Difference of Gaussians)分离不同频率
- 增强边缘同时去除低频光照变化
- **适用场景**：需要保留纹理细节的图像

### 3. 多策略SSIM计算
引擎现在尝试**6种预处理策略**，自动选择最佳SSIM分数：

1. `orig` - 原始预处理
2. `shadow` - 形态学阴影去除
3. `shadow_adv` - LAB颜色空间阴影去除
4. `shadow_grad` - 梯度域阴影去除
5. `illum` - 标准光照归一化
6. `illum_dog` - DoG光照归一化

**选择逻辑**：自动选择SSIM最高的策略，有效减少阴影导致的误判。

### 4. 参数调整

| 参数 | 旧值 | 新值 | 说明 |
|------|------|------|------|
| SSIM_THRESHOLD | 0.90 | 0.75 | 更宽容的阈值 |
| CLAHE_CLIP_LIMIT | 3.0 | 4.0 | 更强的对比度增强 |
| SHADOW_DETECTION_THRESHOLD | - | 20 | 新增：阴影检测灵敏度 |

## 使用方法

### 测试单张图片
```bash
python test_shadow_robustness.py --image path/to/image.jpg
```

### 测试批量图片
```bash
python test_shadow_robustness.py --batch_dir path/to/images/
```

### 正常检测（自动使用多策略）
```bash
python main.py detect --image path/to/image.jpg --save_result
```

## 验证改进效果

运行测试脚本后，您将看到类似输出：

```
Preprocessing Strategies Comparison:
----------------------------------------------------------------------
Original                       | SSIM: 0.6543 | Score: 0.3457 | FAIL
Standard Preprocess            | SSIM: 0.7234 | Score: 0.2766 | FAIL
Shadow Removal (Morph)         | SSIM: 0.7821 | Score: 0.2179 | PASS
Shadow Removal (LAB)           | SSIM: 0.8543 | Score: 0.1457 | PASS
Shadow Removal (Gradient)      | SSIM: 0.8912 | Score: 0.1088 | PASS
Illumination Norm              | SSIM: 0.7432 | Score: 0.2568 | FAIL
Illumination DoG               | SSIM: 0.8123 | Score: 0.1877 | PASS

Best Strategy: Shadow Removal (Gradient)
Final Engine Result:
  SSIM Score: 0.8912
  Anomaly Score: 0.1088
  Status: PASS
```

## 关于CNN

**当前状态**：系统有真正的PyTorch CNN代码（`cnn_model.py`），但由于PyTorch DLL初始化问题，实际使用的是基于OpenCV的**模拟CNN**（`cnn_model_enhanced.py`）。

**模拟CNN特点**：
- 5层特征提取（统计、边缘、纹理、多尺度、频域）
- 无需PyTorch，纯OpenCV/NumPy实现
- 基于重构误差检测异常

**如需启用真正的CNN**：
1. 确保PyTorch正确安装：`pip install torch torchvision`
2. 检查CUDA兼容性（如使用GPU）
3. 使用 `--use_cnn` 参数训练：`python main.py train --use_cnn`

## 后续优化建议

1. **如果阴影问题仍然存在**：
   - 进一步降低SSIM_THRESHOLD到0.70或0.65
   - 收集更多带阴影的良品样本进行训练

2. **如果误报增加**（将不良品判为PASS）：
   - 提高SSIM_THRESHOLD到0.80
   - 调整阴影检测参数

3. **启用真正的CNN**（推荐）：
   - 安装PyTorch后，CNN能学习更复杂的特征
   - 对光照变化更鲁棒

---

**更新日期**: 2026-02-19  
**版本**: v2.1 Shadow Robustness
