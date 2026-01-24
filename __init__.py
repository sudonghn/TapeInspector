"""
TapeInspector - Industrial Image Anomaly Detection System

A comprehensive framework for detecting anomalies in manufactured products
using template-based image analysis with SSIM and statistical methods.
"""

__version__ = "1.0.0"
__author__ = "TapeInspector Team"
__description__ = "Industrial-grade image anomaly detection system"

from engine import AnomalyDetectionEngine
from preprocessor import ImagePreprocessor

__all__ = [
    'AnomalyDetectionEngine',
    'ImagePreprocessor',
]
