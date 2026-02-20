#!/usr/bin/env python3
"""
augmentation.py - 数据增强模块

增强训练数据的多样性，提高模型鲁棒性。
"""

import cv2
import numpy as np
import random
from typing import List, Tuple


class ImageAugmenter:
    """图像数据增强器"""
    
    def __init__(self, seed=None):
        if seed:
            random.seed(seed)
            np.random.seed(seed)
    
    def random_rotation(self, image: np.ndarray, max_angle: int = 5) -> np.ndarray:
        """随机旋转（小角度，模拟轻微偏移）"""
        angle = random.uniform(-max_angle, max_angle)
        h, w = image.shape[:2]
        center = (w // 2, h // 2)
        M = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(image, M, (w, h), borderMode=cv2.BORDER_REFLECT)
        return rotated
    
    def random_brightness(self, image: np.ndarray, max_delta: float = 0.3) -> np.ndarray:
        """随机亮度调整"""
        if image.dtype == np.float32:
            delta = random.uniform(-max_delta, max_delta)
            image = np.clip(image + delta, 0, 1)
        else:
            delta = int(random.uniform(-max_delta * 255, max_delta * 255))
            image = np.clip(image.astype(np.int16) + delta, 0, 255).astype(np.uint8)
        return image
    
    def random_contrast(self, image: np.ndarray, range_factor: Tuple[float, float] = (0.8, 1.2)) -> np.ndarray:
        """随机对比度调整"""
        factor = random.uniform(*range_factor)
        mean = np.mean(image)
        image = np.clip((image - mean) * factor + mean, 0, 255 if image.dtype == np.uint8 else 1)
        if image.dtype == np.uint8:
            image = image.astype(np.uint8)
        return image
    
    def random_gamma(self, image: np.ndarray, gamma_range: Tuple[float, float] = (0.8, 1.2)) -> np.ndarray:
        """随机Gamma校正（模拟不同光照）"""
        gamma = random.uniform(*gamma_range)
        if image.dtype == np.uint8:
            lookup_table = np.array([((i / 255.0) ** gamma) * 255 for i in range(256)])
            image = cv2.LUT(image.astype(np.uint8), lookup_table.astype(np.uint8))
        else:
            image = np.clip(image ** gamma, 0, 1)
        return image
    
    def random_gaussian_noise(self, image: np.ndarray, max_sigma: float = 0.01) -> np.ndarray:
        """添加高斯噪声"""
        sigma = random.uniform(0, max_sigma)
        noise = np.random.normal(0, sigma, image.shape)
        if image.dtype == np.uint8:
            image = np.clip(image.astype(np.float32) / 255.0 + noise, 0, 1)
            image = (image * 255).astype(np.uint8)
        else:
            image = np.clip(image + noise, 0, 1)
        return image
    
    def random_blur(self, image: np.ndarray, max_kernel: int = 3) -> np.ndarray:
        """随机模糊（模拟轻微失焦）"""
        if random.random() < 0.5:
            kernel_size = random.choice([3, max_kernel])
            image = cv2.GaussianBlur(image, (kernel_size, kernel_size), 0)
        return image
    
    def random_crop_and_resize(self, image: np.ndarray, crop_ratio: float = 0.95) -> np.ndarray:
        """随机裁剪并resize回原尺寸（模拟小范围平移）"""
        h, w = image.shape[:2]
        new_h = int(h * crop_ratio)
        new_w = int(w * crop_ratio)
        
        top = random.randint(0, h - new_h)
        left = random.randint(0, w - new_w)
        
        cropped = image[top:top+new_h, left:left+new_w]
        resized = cv2.resize(cropped, (w, h), interpolation=cv2.INTER_LINEAR)
        return resized
    
    def cutout(self, image: np.ndarray, max_holes: int = 2, max_size: int = 20) -> np.ndarray:
        """Cutout/随机擦除（模拟缺陷区域）"""
        h, w = image.shape[:2]
        result = image.copy()
        
        num_holes = random.randint(1, max_holes)
        for _ in range(num_holes):
            y = random.randint(0, h - max_size)
            x = random.randint(0, w - max_size)
            size_y = random.randint(5, max_size)
            size_x = random.randint(5, max_size)
            
            if image.dtype == np.uint8:
                result[y:y+size_y, x:x+size_x] = random.randint(0, 255)
            else:
                result[y:y+size_y, x:x+size_x] = random.random()
        
        return result
    
    def random_shadow(self, image: np.ndarray, max_shadows: int = 2) -> np.ndarray:
        """添加随机阴影（提高阴影鲁棒性）"""
        h, w = image.shape[:2]
        result = image.copy().astype(np.float32)
        
        if image.dtype == np.uint8:
            result = result / 255.0
        
        num_shadows = random.randint(1, max_shadows)
        for _ in range(num_shadows):
            # 随机多边形阴影
            vertices = np.array([
                [random.randint(0, w), random.randint(0, h)],
                [random.randint(0, w), random.randint(0, h)],
                [random.randint(0, w), random.randint(0, h)],
                [random.randint(0, w), random.randint(0, h)],
            ], np.int32)
            
            mask = np.zeros((h, w), dtype=np.float32)
            cv2.fillPoly(mask, [vertices], 1.0)
            
            # 应用阴影（降低亮度）
            shadow_intensity = random.uniform(0.3, 0.7)
            result = result * (1 - mask * shadow_intensity)
        
        if image.dtype == np.uint8:
            result = (result * 255).astype(np.uint8)
        
        return result
    
    def augment(self, image: np.ndarray, augmentations: List[str] = None) -> np.ndarray:
        """
        应用一系列增强。
        
        Args:
            image: 输入图像
            augmentations: 要应用的增强列表，None则使用默认组合
        
        Returns:
            增强后的图像
        """
        if augmentations is None:
            # 默认增强组合（轻量级，适合工业图像）
            augmentations = [
                'brightness',
                'contrast',
                'gamma',
                'blur',
            ]
        
        result = image.copy()
        
        for aug in augmentations:
            if random.random() < 0.5:  # 50%概率应用每个增强
                if aug == 'rotation':
                    result = self.random_rotation(result)
                elif aug == 'brightness':
                    result = self.random_brightness(result)
                elif aug == 'contrast':
                    result = self.random_contrast(result)
                elif aug == 'gamma':
                    result = self.random_gamma(result)
                elif aug == 'noise':
                    result = self.random_gaussian_noise(result)
                elif aug == 'blur':
                    result = self.random_blur(result)
                elif aug == 'crop':
                    result = self.random_crop_and_resize(result)
                elif aug == 'shadow':
                    result = self.random_shadow(result)
                elif aug == 'cutout':
                    result = self.cutout(result)
        
        return result
    
    def generate_variations(self, image: np.ndarray, num_variations: int = 5) -> List[np.ndarray]:
        """生成多张增强变体"""
        variations = [image]  # 包含原图
        for _ in range(num_variations):
            variations.append(self.augment(image))
        return variations


def augment_dataset(image_dir: str, output_dir: str, num_augmentations: int = 3):
    """
    对整个数据集进行增强。
    
    Args:
        image_dir: 原始图像目录
        output_dir: 输出目录
        num_augmentations: 每张图像生成多少增强版本
    """
    from pathlib import Path
    
    input_path = Path(image_dir)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    augmenter = ImageAugmenter(seed=42)
    
    image_files = list(input_path.glob("*.jpg")) + list(input_path.glob("*.png"))
    
    print(f"Augmenting {len(image_files)} images...")
    
    for img_file in image_files:
        image = cv2.imread(str(img_file))
        if image is None:
            continue
        
        # 保存原图
        cv2.imwrite(str(output_path / img_file.name), image)
        
        # 生成增强版本
        for i in range(num_augmentations):
            aug_image = augmenter.augment(image)
            aug_name = f"{img_file.stem}_aug{i+1}{img_file.suffix}"
            cv2.imwrite(str(output_path / aug_name), aug_image)
    
    total = len(image_files) * (num_augmentations + 1)
    print(f"Done! Generated {total} images in {output_dir}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="数据增强工具")
    parser.add_argument("--input", required=True, help="输入图像目录")
    parser.add_argument("--output", required=True, help="输出目录")
    parser.add_argument("--num", type=int, default=3, help="每张图像增强数量")
    
    args = parser.parse_args()
    
    augment_dataset(args.input, args.output, args.num)
