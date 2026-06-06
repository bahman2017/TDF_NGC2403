"""Normalized baryonic source map S_tau for 2D τ-field equation."""

from __future__ import annotations

from typing import Any

import numpy as np

from src.data_ingestion.fits_maps import robust_normalize

SOURCE_MAP_TYPE = "normalized_hi_plus_ir36"


def build_normalized_baryonic_source(
    hi_data: np.ndarray,
    ir_data: np.ndarray,
    mask: np.ndarray,
    *,
    hi_weight: float = 1.0,
    stellar_weight: float = 1.0,
    p_lo: float = 1.0,
    p_hi: float = 99.0,
) -> np.ndarray:
    """Dimensionless Sigma_b_norm = w_HI * HI_norm + w_star * IR_norm."""
    hi_norm = robust_normalize(hi_data, mask, p_lo=p_lo, p_hi=p_hi)
    ir_norm = robust_normalize(ir_data, mask, p_lo=p_lo, p_hi=p_hi)
    sigma = hi_weight * hi_norm + stellar_weight * ir_norm
    sigma[~mask] = np.nan
    return sigma


def build_source_tau(
    sigma_b_norm: np.ndarray,
    amplitude: float,
) -> np.ndarray:
    """S_tau = source_amplitude * Sigma_b_norm (sign convention documented in report)."""
    return amplitude * sigma_b_norm


def calibrate_single_scalar_amplitude(
    a_tau_map_radial: np.ndarray,
    a_miss_reference: np.ndarray,
) -> float:
    """Least-squares scalar: min ||a_miss - A * a_tau|| over valid bins."""
    valid = np.isfinite(a_tau_map_radial) & np.isfinite(a_miss_reference) & (a_tau_map_radial != 0)
    if not np.any(valid):
        return 1.0
    num = float(np.sum(a_miss_reference[valid] * a_tau_map_radial[valid]))
    den = float(np.sum(a_tau_map_radial[valid] ** 2))
    if den <= 0:
        return 1.0
    return num / den
