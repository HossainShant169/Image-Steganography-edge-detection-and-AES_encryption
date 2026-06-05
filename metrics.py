"""
Quality Metrics for Stego Image Evaluation
==========================================
Computes PSNR, MSE, and RMSE between a cover image and its stego version.
These metrics are used in the paper's Results & Analysis section (Table 1).

Typical good values (paper results):
  - PSNR > 68 dB  (higher = better, imperceptible ≥ 60 dB)
  - MSE  < 0.003  (lower = better)
  - RMSE < 0.06   (lower = better)
"""

import numpy as np
from PIL import Image


def compute_metrics(cover_path: str, stego_path: str) -> dict:
    """
    Compute image quality metrics between cover and stego images.

    Args:
        cover_path : original cover image path
        stego_path : stego image path after embedding

    Returns:
        dict with keys: psnr, mse, rmse, payload_ratio (if available)
    """
    cover = np.array(Image.open(cover_path).convert('RGB'), dtype=np.float64)
    stego = np.array(Image.open(stego_path).convert('RGB'), dtype=np.float64)

    if cover.shape != stego.shape:
        raise ValueError("Cover and stego images must have identical dimensions.")

    diff = cover - stego
    mse  = np.mean(diff ** 2)
    rmse = np.sqrt(mse)

    if mse == 0:
        psnr = float('inf')
    else:
        max_val = 255.0
        psnr = 10 * np.log10((max_val ** 2) / mse)

    return {
        'psnr': round(psnr, 2),
        'mse' : round(mse,  6),
        'rmse': round(rmse, 6),
    }


def print_metrics(cover_path: str, stego_path: str, label: str = ""):
    """Pretty-print quality metrics table."""
    m = compute_metrics(cover_path, stego_path)
    header = f"  {label}" if label else ""
    print(f"\n{'─'*45}")
    print(f"  Quality Metrics{header}")
    print(f"{'─'*45}")
    print(f"  PSNR  : {m['psnr']:>10.2f} dB")
    print(f"  MSE   : {m['mse']:>10.6f}")
    print(f"  RMSE  : {m['rmse']:>10.6f}")
    print(f"{'─'*45}\n")
    return m
