"""
TapeInspector - Industrial Image Anomaly Detection System

A comprehensive framework for detecting anomalies in manufactured products
using deep learning-based anomaly detection with Next-Gen CNN (ResNet-18 + FPN + Attention).
Legacy algorithms (SSIM, v1.1/v2.0) have been deprecated and removed.
"""

__version__ = "3.0.0"
__author__ = "TapeInspector Team"
__description__ = "Deep learning-based industrial image anomaly detection system"

from engine import AnomalyDetectionEngine
from preprocessor import ImagePreprocessor

__all__ = [
    'AnomalyDetectionEngine',
    'ImagePreprocessor',
]
