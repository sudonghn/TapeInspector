# TapeInspector 性能优化指南

## 当前系统分析

### 现有组件
| 组件 | 当前实现 | 性能瓶颈 |
|------|----------|----------|
| 传统检测 | SSIM模板匹配 | CPU密集型，对光照敏感 |
| CNN检测 | 3层卷积自编码器 | 模型较浅，特征提取能力有限 |
| 对齐 | 模板匹配 | 低置信度时影响检测精度 |
| 预处理 | 多策略阴影去除 | 计算量大，6种策略遍历 |

### 关键指标基线（当前）
- 检测速度: ~100-300ms/图像 (CPU)
- SSIM阈值: 0.75
- 误报率: 较高（阴影导致）
- 漏报率: 未知（缺乏真实缺陷样本）

---

## 优化方向一：算法精度提升

### 1.1 升级CNN架构（高优先级）

当前使用3层简单CNN，建议升级到更强大的架构：

```python
# 方案A: ResNet-based 自编码器
class ResNetAutoencoder(nn.Module):
    """使用残差连接，训练更稳定，特征提取更强"""
    pass

# 方案B: U-Net 架构
class UNetAutoencoder(nn.Module):
    """编码器-解码器跳跃连接，保留空间细节"""
    pass

# 方案C: 注意力机制
class AttentionAutoencoder(nn.Module):
    """通道注意力 + 空间注意力，聚焦关键区域"""
    pass
```

**预期收益**: 误报率降低 20-40%
**实现成本**: 中等
**参考**: `advanced_models.py` (需要新建)

### 1.2 多尺度特征融合

当前只在单一尺度检测，建议增加多尺度：

```python
# 在 engine.py 中添加
def detect_multi_scale(self, image_path):
    scales = [0.5, 1.0, 2.0]  # 多尺度检测
    results = []
    for scale in scales:
        scaled_img = self.preprocessor.scale_image(image, scale)
        result = self.detect_single(scaled_img)
        results.append(result)
    # 融合多尺度结果
    return self.fuse_results(results)
```

**预期收益**: 对小缺陷和大缺陷都更敏感
**实现成本**: 低

### 1.3 集成学习（Ensemble）

结合多个检测器的结果：

```python
# 投票机制
def ensemble_detect(image):
    ssim_result = ssim_detector.detect(image)
    cnn_result = cnn_detector.detect(image)
    patch_result = patch_cnn_detector.detect(image)  # 局部检测
    
    # 加权投票
    final_score = 0.4 * ssim_result + 0.4 * cnn_result + 0.2 * patch_result
    return final_score
```

**预期收益**: 精度提升 10-15%
**实现成本**: 中等

---

## 优化方向二：检测速度提升

### 2.1 模型量化与加速

当前PyTorch模型使用float32，可以量化为int8：

```python
# 在 cnn_model.py 中添加量化支持
class QuantizedCNNDetector:
    def quantize_model(self):
        """将模型转换为int8，速度提升2-4倍"""
        self.model = torch.quantization.quantize_dynamic(
            self.model, {nn.Conv2d, nn.ConvTranspose2d}, dtype=torch.qint8
        )
```

**预期收益**: 速度提升 2-4x，精度损失 <2%
**实现成本**: 低
**参考**: `quantize_model.py` (需要新建)

### 2.2 ONNX Runtime 推理

将PyTorch模型转换为ONNX格式，使用ONNX Runtime推理：

```bash
# 导出ONNX
python export_onnx.py

# 使用ONNX Runtime
python detect_onnx.py --image test.jpg
```

**预期收益**: 速度提升 3-5x
**实现成本**: 低
**参考**: `export_onnx.py` (需要新建)

### 2.3 批处理优化

当前单张处理，改为批量处理：

```python
# 在 quick_detect.py 中优化
def detect_batch_optimized(images, batch_size=8):
    """批量推理，GPU利用率高"""
    for batch in chunks(images, batch_size):
        batch_tensor = torch.stack([preprocess(img) for img in batch])
        with torch.no_grad():
            outputs = model(batch_tensor)  # 一次性推理
```

**预期收益**: 吞吐量提升 5-8x
**实现成本**: 低

### 2.4 并行预处理

使用多线程加速预处理：

```python
from concurrent.futures import ThreadPoolExecutor

def parallel_preprocess(image_paths, num_workers=4):
    with ThreadPoolExecutor(max_workers=num_workers) as executor:
        results = list(executor.map(preprocess, image_paths))
    return results
```

**预期收益**: 预处理速度提升 2-4x
**实现成本**: 低

---

## 优化方向三：鲁棒性提升

### 3.1 更好的对齐算法

当前模板匹配在光照变化时失效，建议使用深度特征对齐：

```python
# 使用预训练的VGG特征进行对齐
def deep_alignment(test_img, template_img):
    vgg = models.vgg16(pretrained=True).features
    test_features = vgg(test_img)
    template_features = vgg(template_img)
    
    # 在特征空间进行对齐
    offset = compute_feature_offset(test_features, template_features)
    return aligned_img
```

**预期收益**: 对齐成功率从 60% -> 90%
**实现成本**: 中等

### 3.2 域自适应（Domain Adaptation）

训练时和测试时的光照/相机可能不同：

```python
class DomainAdaptationLayer(nn.Module):
    """自动适应不同光照条件"""
    def __init__(self):
        self.adaptation = nn.InstanceNorm2d(1)
    
    def forward(self, x):
        return self.adaptation(x)
```

**预期收益**: 跨场景泛化能力提升
**实现成本**: 高

### 3.3 数据增强策略

训练时增加更多扰动：

```python
train_transform = transforms.Compose([
    transforms.RandomRotation(5),
    transforms.ColorJitter(brightness=0.3, contrast=0.3),
    transforms.RandomErasing(p=0.3),  # 模拟缺陷
    transforms.GaussianBlur(kernel_size=5),
])
```

**预期收益**: 对光照/旋转更鲁棒
**实现成本**: 低

---

## 优化方向四：工程化改进

### 4.1 缓存机制

缓存预处理和特征提取结果：

```python
from functools import lru_cache

@lru_cache(maxsize=1000)
def get_image_features(image_path):
    """缓存特征，避免重复计算"""
    return extract_features(image_path)
```

**预期收益**: 重复检测速度提升 10x
**实现成本**: 低

### 4.2 流式处理管道

生产者-消费者模式：

```python
import queue
import threading

class DetectionPipeline:
    """多阶段流水线：加载 -> 预处理 -> 检测 -> 保存"""
    def __init__(self):
        self.q_load = queue.Queue(maxsize=10)
        self.q_preprocess = queue.Queue(maxsize=10)
        self.q_detect = queue.Queue(maxsize=10)
    
    def start(self):
        threading.Thread(target=self.loader).start()
        threading.Thread(target=self.preprocessor).start()
        threading.Thread(target=self.detector).start()
```

**预期收益**: 吞吐量提升 3-5x
**实现成本**: 中等

### 4.3 模型蒸馏

用大模型教小模型：

```python
# 训练阶段使用大模型（Teacher）
teacher = LargeUNet()
student = SmallUNet()

# 蒸馏损失
loss = mse_loss(student(x), teacher(x)) + alpha * mse_loss(student_output, teacher_output)
```

**预期收益**: 速度提升 5-10x，精度保持 95%
**实现成本**: 高

---

## 优化方向五：专用硬件加速

### 5.1 GPU加速

当前使用CPU，可以启用CUDA：

```python
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model = model.to(device)
```

**预期收益**: 速度提升 10-50x
**实现成本**: 低（需硬件支持）

### 5.2 Intel OpenVINO

针对Intel CPU优化：

```bash
# 转换模型
mo --input_model model.onnx --output_dir openvino_model/

# 推理
python detect_openvino.py
```

**预期收益**: 速度提升 2-4x（Intel CPU）
**实现成本**: 中等

### 5.3 TensorRT (NVIDIA GPU)

```python
import tensorrt as trt

# 构建TensorRT引擎
builder = trt.Builder(logger)
network = builder.create_network()
# ... 构建网络
engine = builder.build_engine(network, config)
```

**预期收益**: 速度提升 10-20x（NVIDIA GPU）
**实现成本**: 中等

---

## 推荐实施路线图

### 第一阶段（1-2周）：快速提升
1. ✅ 启用CNN（已完成）
2. 模型量化（ONNX/动态量化）
3. 并行预处理
4. 批处理推理

**预期效果**: 速度提升 3-5x，精度持平

### 第二阶段（2-4周）：精度提升
1. 数据增强
2. 多尺度检测
3. 更好的对齐算法
4. 集成学习

**预期效果**: 误报率降低 30-50%

### 第三阶段（1-2月）：架构升级
1. ResNet/U-Net架构
2. 注意力机制
3. 域自适应
4. 模型蒸馏

**预期效果**: 全面超越当前系统

### 第四阶段（按需）：硬件加速
1. GPU支持
2. OpenVINO/TensorRT
3. 边缘设备部署

---

## 快速实施：立即可做的5件事

1. **启用GPU**（如果有）
   ```python
   # config.py
   USE_GPU = True
   ```

2. **模型量化**
   ```bash
   python -c "from cnn_model import CNNAnomalyDetector; d=CNNAnomalyDetector(); d.load(); d.quantize_model(); d.save()"
   ```

3. **调整批大小**
   ```python
   # quick_detect.py
   batch_size = 8  # 根据内存调整
   ```

4. **启用多线程**
   ```python
   # config.py
   NUM_THREADS = 8
   ```

5. **缓存特征**
   ```python
   # 在 main.py 中添加 lru_cache
   ```

---

需要我优先帮你实现哪个方向的优化？建议从 **模型量化** 和 **批处理** 开始，收益最大且实现简单。
