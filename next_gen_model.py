#!/usr/bin/env python3
"""
next_gen_model.py - 下一代异常检测模型

核心特性：
1. ResNet-18 骨干网络（强大的特征提取）
2. 特征金字塔网络 FPN（多尺度检测）
3. 空间注意力 + 通道注意力（聚焦关键区域）
4. 记忆增强模块（学习正常模式分布）
5. 自监督预训练（无需缺陷样本）
6. 端到端训练（简化流程）

性能目标：
- 相比旧版CNN：精度提升 30-50%
- 误报率：降低 60%+
- 对小缺陷敏感度高
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from pathlib import Path
from typing import Tuple, Optional, Dict, List
import logging

logger = logging.getLogger(__name__)


# =============================================================================
# 1. ResNet-18 骨干网络
# =============================================================================

class BasicBlock(nn.Module):
    """ResNet基础块"""
    expansion = 1
    
    def __init__(self, in_channels, out_channels, stride=1, downsample=None):
        super(BasicBlock, self).__init__()
        self.conv1 = nn.Conv2d(in_channels, out_channels, 3, stride, 1, bias=False)
        self.bn1 = nn.BatchNorm2d(out_channels)
        self.relu = nn.ReLU(inplace=True)
        self.conv2 = nn.Conv2d(out_channels, out_channels, 3, 1, 1, bias=False)
        self.bn2 = nn.BatchNorm2d(out_channels)
        self.downsample = downsample
    
    def forward(self, x):
        identity = x
        
        out = self.conv1(x)
        out = self.bn1(out)
        out = self.relu(out)
        
        out = self.conv2(out)
        out = self.bn2(out)
        
        if self.downsample is not None:
            identity = self.downsample(x)
        
        out += identity
        out = self.relu(out)
        return out


class ResNetBackbone(nn.Module):
    """ResNet-18 骨干网络（去除最后的全连接层）"""
    
    def __init__(self, layers=[2, 2, 2, 2]):
        super(ResNetBackbone, self).__init__()
        self.in_channels = 64
        
        # 初始卷积
        self.conv1 = nn.Conv2d(1, 64, kernel_size=7, stride=2, padding=3, bias=False)
        self.bn1 = nn.BatchNorm2d(64)
        self.relu = nn.ReLU(inplace=True)
        self.maxpool = nn.MaxPool2d(kernel_size=3, stride=2, padding=1)
        
        # 残差层
        self.layer1 = self._make_layer(64, layers[0])
        self.layer2 = self._make_layer(128, layers[1], stride=2)
        self.layer3 = self._make_layer(256, layers[2], stride=2)
        self.layer4 = self._make_layer(512, layers[3], stride=2)
        
        # 初始化权重
        self._initialize_weights()
    
    def _make_layer(self, out_channels, blocks, stride=1):
        downsample = None
        if stride != 1 or self.in_channels != out_channels * BasicBlock.expansion:
            downsample = nn.Sequential(
                nn.Conv2d(self.in_channels, out_channels * BasicBlock.expansion, 
                         kernel_size=1, stride=stride, bias=False),
                nn.BatchNorm2d(out_channels * BasicBlock.expansion),
            )
        
        layers = []
        layers.append(BasicBlock(self.in_channels, out_channels, stride, downsample))
        self.in_channels = out_channels * BasicBlock.expansion
        for _ in range(1, blocks):
            layers.append(BasicBlock(self.in_channels, out_channels))
        
        return nn.Sequential(*layers)
    
    def _initialize_weights(self):
        for m in self.modules():
            if isinstance(m, nn.Conv2d):
                nn.init.kaiming_normal_(m.weight, mode='fan_out', nonlinearity='relu')
            elif isinstance(m, nn.BatchNorm2d):
                nn.init.constant_(m.weight, 1)
                nn.init.constant_(m.bias, 0)
    
    def forward(self, x):
        """返回多尺度特征"""
        x = self.conv1(x)      # 1/2
        x = self.bn1(x)
        x = self.relu(x)
        c1 = self.maxpool(x)   # 1/4
        
        c2 = self.layer1(c1)   # 1/4
        c3 = self.layer2(c2)   # 1/8
        c4 = self.layer3(c3)   # 1/16
        c5 = self.layer4(c4)   # 1/32
        
        return [c2, c3, c4, c5]  # 多尺度特征


# =============================================================================
# 2. 特征金字塔网络 FPN
# =============================================================================

class FeaturePyramidNetwork(nn.Module):
    """FPN：融合多尺度特征"""
    
    def __init__(self, in_channels_list=[64, 128, 256, 512], out_channels=256):
        super(FeaturePyramidNetwork, self).__init__()
        
        # 横向连接（1x1卷积统一通道数）
        self.lateral_convs = nn.ModuleList([
            nn.Conv2d(in_ch, out_channels, 1)
            for in_ch in in_channels_list
        ])
        
        # 平滑卷积（3x3消除混叠）
        self.smooth_convs = nn.ModuleList([
            nn.Conv2d(out_channels, out_channels, 3, padding=1)
            for _ in range(len(in_channels_list))
        ])
    
    def forward(self, features):
        """
        Args:
            features: [c2, c3, c4, c5] from backbone
        Returns:
            [p2, p3, p4, p5] FPN features
        """
        # 自顶向下融合
        laterals = [conv(f) for conv, f in zip(self.lateral_convs, features)]
        
        # 上采样并相加
        fpn_features = []
        for i in range(len(laterals) - 1, -1, -1):
            if i == len(laterals) - 1:
                feat = laterals[i]
            else:
                # 上采样并与横向特征相加
                upsampled = F.interpolate(
                    fpn_features[-1], 
                    size=laterals[i].shape[2:], 
                    mode='nearest'
                )
                feat = laterals[i] + upsampled
            fpn_features.append(feat)
        
        fpn_features = fpn_features[::-1]  # 恢复顺序
        
        # 平滑处理
        smoothed = [conv(f) for conv, f in zip(self.smooth_convs, fpn_features)]
        
        return smoothed


# =============================================================================
# 3. 注意力机制
# =============================================================================

class SpatialAttention(nn.Module):
    """空间注意力：关注图像中的重要区域"""
    
    def __init__(self, kernel_size=7):
        super(SpatialAttention, self).__init__()
        self.conv = nn.Conv2d(2, 1, kernel_size, padding=kernel_size//2, bias=False)
        self.sigmoid = nn.Sigmoid()
    
    def forward(self, x):
        # 计算通道均值和最大值
        avg_out = torch.mean(x, dim=1, keepdim=True)
        max_out, _ = torch.max(x, dim=1, keepdim=True)
        
        # 拼接并卷积
        concat = torch.cat([avg_out, max_out], dim=1)
        attention = self.sigmoid(self.conv(concat))
        
        return x * attention


class ChannelAttention(nn.Module):
    """通道注意力：关注重要的特征通道"""
    
    def __init__(self, channels, reduction=16):
        super(ChannelAttention, self).__init__()
        self.avg_pool = nn.AdaptiveAvgPool2d(1)
        self.max_pool = nn.AdaptiveMaxPool2d(1)
        
        self.fc = nn.Sequential(
            nn.Conv2d(channels, channels // reduction, 1, bias=False),
            nn.ReLU(inplace=True),
            nn.Conv2d(channels // reduction, channels, 1, bias=False)
        )
        self.sigmoid = nn.Sigmoid()
    
    def forward(self, x):
        avg_out = self.fc(self.avg_pool(x))
        max_out = self.fc(self.max_pool(x))
        attention = self.sigmoid(avg_out + max_out)
        return x * attention


class CBAM(nn.Module):
    """卷积块注意力模块（通道+空间）"""
    
    def __init__(self, channels, reduction=16):
        super(CBAM, self).__init__()
        self.channel_att = ChannelAttention(channels, reduction)
        self.spatial_att = SpatialAttention()
    
    def forward(self, x):
        x = self.channel_att(x)
        x = self.spatial_att(x)
        return x


# =============================================================================
# 4. 记忆增强模块
# =============================================================================

class MemoryModule(nn.Module):
    """
    记忆模块：学习正常样本的分布
    通过可学习的记忆库存储正常模式
    """
    
    def __init__(self, feature_dim=256, memory_size=100):
        super(MemoryModule, self).__init__()
        self.feature_dim = feature_dim
        self.memory_size = memory_size
        
        # 可学习的记忆库
        self.memory = nn.Parameter(torch.randn(memory_size, feature_dim))
        nn.init.normal_(self.memory, mean=0, std=0.02)
    
    def forward(self, features):
        """
        Args:
            features: [B, C, H, W]
        Returns:
            reconstructed: 重建的特征
            attention_weights: 使用的记忆权重
        """
        B, C, H, W = features.shape
        
        # 将特征展平
        features_flat = features.permute(0, 2, 3, 1).reshape(-1, C)  # [B*H*W, C]
        
        # 计算与记忆库的相似度
        similarities = torch.matmul(features_flat, self.memory.t())  # [B*H*W, memory_size]
        attention_weights = F.softmax(similarities, dim=1)
        
        # 根据注意力权重重建特征
        reconstructed = torch.matmul(attention_weights, self.memory)  # [B*H*W, C]
        reconstructed = reconstructed.reshape(B, H, W, C).permute(0, 3, 1, 2)
        
        return reconstructed, attention_weights


# =============================================================================
# 5. 完整的异常检测模型
# =============================================================================

class NextGenAnomalyDetector(nn.Module):
    """
    下一代异常检测模型
    
    架构：
    Input -> ResNet-18 Backbone -> FPN -> CBAM Attention -> Memory Module -> Decoder -> Output
                                                      |
                                                      v
                                               Anomaly Map
    """
    
    def __init__(self, input_size=(480, 640), memory_size=100):
        super(NextGenAnomalyDetector, self).__init__()
        
        self.input_size = input_size
        
        # 编码器
        self.backbone = ResNetBackbone(layers=[2, 2, 2, 2])
        self.fpn = FeaturePyramidNetwork(in_channels_list=[64, 128, 256, 512], out_channels=256)
        
        # 注意力
        self.attention_p3 = CBAM(256)
        self.attention_p4 = CBAM(256)
        
        # 记忆模块
        self.memory_p3 = MemoryModule(feature_dim=256, memory_size=memory_size)
        self.memory_p4 = MemoryModule(feature_dim=256, memory_size=memory_size)
        
        # 解码器（逐步上采样）
        self.decoder = nn.Sequential(
            # P4: 1/16 -> 1/8
            nn.ConvTranspose2d(256, 128, 4, stride=2, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(inplace=True),
            
            # 1/8 -> 1/4
            nn.ConvTranspose2d(128, 64, 4, stride=2, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            
            # 1/4 -> 1/2
            nn.ConvTranspose2d(64, 32, 4, stride=2, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            
            # 1/2 -> 1
            nn.ConvTranspose2d(32, 16, 4, stride=2, padding=1),
            nn.BatchNorm2d(16),
            nn.ReLU(inplace=True),
            
            # 最终输出
            nn.Conv2d(16, 1, 3, padding=1),
            nn.Sigmoid()
        )
        
        # 异常分类器
        self.anomaly_classifier = nn.Sequential(
            nn.AdaptiveAvgPool2d(1),
            nn.Flatten(),
            nn.Linear(512, 128),
            nn.ReLU(inplace=True),
            nn.Dropout(0.5),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
    
    def forward(self, x, return_features=False):
        """
        前向传播
        
        Args:
            x: [B, 1, H, W] 输入图像
            return_features: 是否返回中间特征
        
        Returns:
            reconstruction: [B, 1, H, W] 重建图像
            anomaly_score: [B, 1] 整体异常分数
            anomaly_map: [B, 1, H, W] 像素级异常图
        """
        B, _, H, W = x.shape
        
        # 编码
        features = self.backbone(x)  # [c2, c3, c4, c5]
        fpn_features = self.fpn(features)  # [p2, p3, p4, p5]
        
        p3, p4 = fpn_features[1], fpn_features[2]
        
        # 注意力
        p3_att = self.attention_p3(p3)
        p4_att = self.attention_p4(p4)
        
        # 记忆重建
        p3_recon, _ = self.memory_p3(p3_att)
        p4_recon, _ = self.memory_p4(p4_att)
        
        # 融合多尺度重建特征
        p4_upsampled = F.interpolate(p4_recon, size=p3_recon.shape[2:], mode='nearest')
        fused = p3_recon + p4_upsampled
        
        # 解码重建
        reconstruction = self.decoder(fused)
        
        # 调整到输入尺寸
        if reconstruction.shape[2:] != (H, W):
            reconstruction = F.interpolate(reconstruction, size=(H, W), mode='bilinear', align_corners=False)
        
        # 计算异常图（输入与重建的差异）
        anomaly_map = torch.abs(x - reconstruction)
        
        # 整体异常分数
        anomaly_score = torch.mean(anomaly_map, dim=[1, 2, 3], keepdim=True)
        
        if return_features:
            return {
                'reconstruction': reconstruction,
                'anomaly_score': anomaly_score,
                'anomaly_map': anomaly_map,
                'features': {
                    'fpn': fpn_features,
                    'p3_att': p3_att,
                    'p4_att': p4_att
                }
            }
        
        return reconstruction, anomaly_score, anomaly_map


# =============================================================================
# 6. 训练器和检测器封装
# =============================================================================

class NextGenDetector:
    """下一代检测器封装类"""
    
    def __init__(self, model_save_dir="models", device=None, input_size=(480, 640)):
        self.model_save_dir = Path(model_save_dir)
        self.model_save_dir.mkdir(parents=True, exist_ok=True)
        
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.input_size = input_size
        
        self.model = None
        self.threshold = 0.5
        self.training_stats = {}
        
        # 自动构建模型
        self.build_model()
        
        logger.info(f"Next-Gen Detector initialized on {self.device}")
    
    def build_model(self):
        """构建模型"""
        self.model = NextGenAnomalyDetector(
            input_size=self.input_size,
            memory_size=100
        ).to(self.device)
        return self.model
    
    def train(self, images: np.ndarray, epochs=100, batch_size=8, lr=1e-4, validation_split=0.1):
        """
        训练模型
        
        Args:
            images: [N, H, W] 训练图像（仅正常样本）
            epochs: 训练轮数
            batch_size: 批次大小
            lr: 学习率
            validation_split: 验证集比例
        
        Returns:
            训练统计信息
        """
        import cv2
        
        if self.model is None:
            self.build_model()
        
        self.model.train()
        
        # 准备数据
        N = len(images)
        n_val = int(N * validation_split)
        
        # 划分训练/验证集
        indices = np.random.permutation(N)
        train_idx, val_idx = indices[n_val:], indices[:n_val]
        
        train_images = images[train_idx]
        val_images = images[val_idx]
        
        # 转换为tensor
        train_tensor = torch.from_numpy(train_images).float().unsqueeze(1).to(self.device)
        val_tensor = torch.from_numpy(val_images).float().unsqueeze(1).to(self.device)
        
        # 优化器
        optimizer = torch.optim.Adam(self.model.parameters(), lr=lr, weight_decay=1e-5)
        scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, epochs)
        
        # 损失函数
        mse_loss = nn.MSELoss()
        
        logger.info(f"Starting training: {len(train_idx)} train, {len(val_idx)} val, {epochs} epochs")
        
        best_val_loss = float('inf')
        patience = 0
        patience_limit = 5  # Early stopping patience
        
        for epoch in range(epochs):
            # 训练阶段
            self.model.train()
            train_loss = 0.0

            # batch iterator with optional tqdm progress bar
            import math
            try:
                from tqdm import tqdm
            except Exception:
                tqdm = None

            batch_starts = list(range(0, len(train_idx), batch_size))
            num_batches = math.ceil(len(train_idx) / max(1, batch_size))

            if tqdm:
                iterator = tqdm(batch_starts, total=num_batches, desc=f"Epoch {epoch+1}/{epochs}", unit="batch")
            else:
                iterator = batch_starts

            for bi, i in enumerate(iterator):
                batch = train_tensor[i:i+batch_size]

                optimizer.zero_grad()

                # 前向传播
                recon, anomaly_score, anomaly_map = self.model(batch)

                # 重建损失（正常样本应该重建得好）
                loss = mse_loss(recon, batch)

                # 异常分数应该低（正常样本）
                loss += 0.1 * torch.mean(anomaly_score ** 2)

                loss.backward()
                optimizer.step()

                train_loss += loss.item()

                # update progress bar postfix
                if tqdm:
                    avg_loss = train_loss / (bi + 1)
                    iterator.set_postfix({'avg_loss': f"{avg_loss:.6f}", 'lr': f"{optimizer.param_groups[0]['lr']:.2e}"})
            
            train_loss /= (len(train_idx) // batch_size + 1)
            
            # 验证阶段
            self.model.eval()
            val_loss = 0.0
            val_errors = []
            
            with torch.no_grad():
                for i in range(0, len(val_idx), batch_size):
                    batch = val_tensor[i:i+batch_size]
                    recon, anomaly_score, _ = self.model(batch)
                    
                    loss = mse_loss(recon, batch) + 0.1 * torch.mean(anomaly_score ** 2)
                    val_loss += loss.item()
                    
                    # 收集重构误差
                    errors = torch.mean((recon - batch) ** 2, dim=[1, 2, 3])
                    val_errors.extend(errors.cpu().numpy())
            
            val_loss /= (len(val_idx) // batch_size + 1)
            
            # 更新学习率
            scheduler.step()
            
            # 计算阈值（基于验证集误差）
            val_errors = np.array(val_errors)
            self.threshold = np.mean(val_errors) + 3 * np.std(val_errors)
            
            # ✅ OPTIMIZATION: Early stopping (stop if no improvement for 5 epochs)
            if val_loss < best_val_loss - 1e-6:
                best_val_loss = val_loss
                patience = 0
                # Save best checkpoint
                self.save(prefix="next_gen_best")
            else:
                patience += 1
                if patience >= patience_limit:
                    logger.info(f"⏹️  Early stopping at epoch {epoch+1}/{epochs} "
                               f"(no improvement for {patience_limit} epochs)")
                    break
            
            if (epoch + 1) % 10 == 0 or epoch == 0:
                logger.info(f"Epoch {epoch+1}/{epochs}: train_loss={train_loss:.6f}, "
                           f"val_loss={val_loss:.6f}, threshold={self.threshold:.6f}")
            
            # 保存最佳模型
            if val_loss < best_val_loss:
                best_val_loss = val_loss
                self.save(prefix="next_gen_best")
        
        self.training_stats = {
            'epochs': epochs,
            'threshold': float(self.threshold),
            'val_loss': float(best_val_loss)
        }
        
        logger.info(f"Training complete. Best val_loss={best_val_loss:.6f}, threshold={self.threshold:.6f}")
        
        return self.training_stats
    
    def detect(self, image: np.ndarray) -> Tuple[float, np.ndarray]:
        """
        检测单张图像
        
        Args:
            image: [H, W] numpy array
        
        Returns:
            anomaly_score: 整体异常分数
            anomaly_map: [H, W] 异常热力图
        """
        if self.model is None:
            raise RuntimeError("Model not trained")
        
        self.model.eval()
        
        # 预处理
        h, w = image.shape
        if (h, w) != self.input_size:
            import cv2
            image = cv2.resize(image, (self.input_size[1], self.input_size[0]))
        
        # 归一化
        if image.dtype == np.uint8:
            image = image.astype(np.float32) / 255.0
        
        # 转换为tensor
        tensor = torch.from_numpy(image).float().unsqueeze(0).unsqueeze(0).to(self.device)
        
        with torch.no_grad():
            recon, score, anomaly_map = self.model(tensor)

        # 转换回numpy
        # 有时score的shape可能不是(1,1)，确保能安全取到标量
        score_np = score.cpu().numpy()
        anomaly_score = float(score_np.ravel()[0])
        anomaly_map_np = anomaly_map.cpu().numpy()[0, 0]
        
        # 调整回原始尺寸
        if anomaly_map_np.shape != (h, w):
            import cv2
            anomaly_map_np = cv2.resize(anomaly_map_np, (w, h))
        
        return anomaly_score, anomaly_map_np
    
    def save(self, prefix="next_gen"):
        """保存模型"""
        if self.model is None:
            return
        
        model_path = self.model_save_dir / f"{prefix}_model.pt"
        torch.save({
            'model_state_dict': self.model.state_dict(),
            'threshold': self.threshold,
            'input_size': self.input_size,
            'stats': self.training_stats
        }, model_path)
        
        logger.info(f"Model saved to {model_path}")
    
    def load(self, prefix="next_gen"):
        """加载模型"""
        model_path = self.model_save_dir / f"{prefix}_model.pt"
        
        if not model_path.exists():
            logger.warning(f"Model not found: {model_path}")
            return False
        
        if self.model is None:
            self.build_model()
        
        checkpoint = torch.load(model_path, map_location=self.device, weights_only=False)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.threshold = checkpoint['threshold']
        self.input_size = checkpoint['input_size']
        self.training_stats = checkpoint['stats']
        
        logger.info(f"Model loaded from {model_path}, threshold={self.threshold:.6f}")
        return True


if __name__ == "__main__":
    # 测试模型
    print("Testing Next-Gen Model Architecture...")
    
    model = NextGenAnomalyDetector(input_size=(480, 640))
    
    # 测试输入
    x = torch.randn(2, 1, 480, 640)
    
    print(f"Input shape: {x.shape}")
    
    recon, score, anomaly_map = model(x)
    
    print(f"Reconstruction shape: {recon.shape}")
    print(f"Anomaly score shape: {score.shape}")
    print(f"Anomaly map shape: {anomaly_map.shape}")
    
    # 计算参数量
    total_params = sum(p.numel() for p in model.parameters())
    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    
    print(f"\nTotal parameters: {total_params:,}")
    print(f"Trainable parameters: {trainable_params:,}")
    print(f"Model size: ~{total_params * 4 / 1024 / 1024:.2f} MB")
    
    print("\n[OK] Model test passed!")
