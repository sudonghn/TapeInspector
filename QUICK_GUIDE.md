# TapeInspector 快速使用指南

## CNN环境检测结果

```
[SUCCESS] Real CNN environment is FULLY AVAILABLE!
          PyTorch 2.10.0+cpu installed
          Device: CPU
```

**结论**：当前环境可以使用真实CNN神经网络！

---

## 快速操作方式

### 方式一：交互式菜单（推荐）

```bash
python quick_start.py
```

显示菜单：
```
============================================================
  TapeInspector - Quick Start Menu
============================================================

  [1] Train Model (Traditional)      - 快速训练传统模型
  [2] Train Model (with Real CNN)    - 训练真实CNN模型
  [3] Detect Single Image            - 检测单张图片
  [4] Batch Detection                - 批量检测
  [5] Test Shadow Robustness         - 测试阴影鲁棒性
  [6] Check CNN Environment          - 检查CNN环境
  [7] Open Results Folder            - 打开结果文件夹

  [0] Exit
```

### 方式二：一键命令行

#### 1. 训练模型

```bash
# 传统模型（SSIM模板匹配）
python quick_train.py

# 真实CNN模型（推荐，效果更好）
python quick_train.py --cnn

# 使用自定义数据目录
python quick_train.py --cnn --data path/to/train/
```

#### 2. 检测图片

```bash
# 单张图片检测
python quick_detect.py --image path/to/image.jpg

# 使用CNN辅助检测
python quick_detect.py --image path/to/image.jpg --cnn

# 保存检测结果
python quick_detect.py --image path/to/image.jpg --save

# 批量检测
python quick_detect.py --batch path/to/images/ --save

# 监控目录（实时检测新文件）
python quick_detect.py --monitor path/to/watch/ --interval 1.0
```

#### 3. 测试阴影鲁棒性

```bash
# 测试单张图片的所有策略
python test_shadow_robustness.py --image path/to/shadow_image.jpg

# 批量测试
python test_shadow_robustness.py --batch_dir path/to/images/
```

#### 4. 检查CNN环境

```bash
python check_cnn_env.py
```

---

## 快速上手示例

### 完整工作流程

```bash
# 第1步：训练模型（使用真实CNN）
python quick_train.py --cnn

# 第2步：检测单张图片
python quick_detect.py --image data/test/test_001.jpg --save

# 第3步：查看结果
# 结果保存在 results/test_001/ 目录
```

### 针对阴影图片的优化流程

```bash
# 第1步：训练（CNN对阴影更鲁棒）
python quick_train.py --cnn

# 第2步：测试阴影鲁棒性
python test_shadow_robustness.py --image data/test/shadow_image.jpg

# 第3步：如果仍有误判，调整阈值
# 编辑 config.py，降低 SSIM_THRESHOLD（如从0.75改为0.70）
```

---

## 检测结果解读

### 正常输出

```
============================================================
  TapeInspector Quick Detection
============================================================

Loading model...
[OK] Model loaded

Detecting: data/test/image.jpg
----------------------------------------
Status:        PASS (Normal)      <- 合格
SSIM Score:    0.8543             <- 相似度（>0.75为合格）
Anomaly Score: 0.1457             <- 异常分数（越低越好）
CNN Error:     0.023456           <- CNN重构误差（可选）
Time:          125.4ms            <- 处理时间
```

### 异常输出

```
Status:        FAIL (Anomaly)     <- 不合格
SSIM Score:    0.6234             <- 相似度低
Anomaly Score: 0.3766             <- 异常分数高
```

---

## 常见问题

### Q: 检测通过率低怎么办？

1. **检查是否启用了CNN**：使用 `--cnn` 参数
2. **调整阈值**：编辑 `config.py`，调整 `SSIM_THRESHOLD`
   - 降低到 0.70 更宽容（减少误判）
   - 提高到 0.80 更严格（减少漏判）
3. **增加训练数据**：收集更多良品样本（建议50张以上）

### Q: 真实CNN和模拟CNN有什么区别？

| 特性 | 真实CNN (PyTorch) | 模拟CNN (OpenCV) |
|------|-------------------|------------------|
| 原理 | 3层卷积神经网络 | 手工特征提取 |
| 训练 | 需要反向传播优化 | 统计计算 |
| 效果 | 更好，更鲁棒 | 快但效果一般 |
| 速度 | 较慢（CPU） | 较快 |
| 要求 | 需要PyTorch | 仅需OpenCV |

**推荐**：当前环境支持真实CNN，建议始终使用 `--cnn` 参数。

### Q: 阴影图片仍被误判？

运行测试脚本查看各策略效果：

```bash
python test_shadow_robustness.py --image your_image.jpg
```

如果某个策略（如 `shadow_grad`）得分很高但引擎仍判FAIL：
1. 检查 `config.py` 中的 `SSIM_THRESHOLD` 是否过高
2. 尝试降低到 0.70 或 0.65

---

## 文件速查

| 文件 | 用途 |
|------|------|
| `quick_start.py` | 交互式菜单 |
| `quick_train.py` | 一键训练 |
| `quick_detect.py` | 一键检测 |
| `check_cnn_env.py` | 环境检测 |
| `test_shadow_robustness.py` | 阴影测试 |
| `config.py` | 参数配置 |

---

**版本**: v2.1  
**更新**: 2026-02-19
