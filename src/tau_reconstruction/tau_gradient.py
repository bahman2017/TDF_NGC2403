"""Core τ-gradient reconstruction math for Stage 5 (raw, unsmoothed)."""

from __future__ import annotations

import math
from typing import Sequence

import numpy as np
from scipy.integrate import cumulative_trapezoid

DEFAULT_K_G_INTERNAL = 1.0
GAUGE_TAU_RMIN_ZERO = "tau_rmin_equals_zero"
MODEL_NAME = "tau_gradient_raw"

PROFILE_COLUMNS: tuple[str, ...] = (
    "galaxy_id",
    "radius_kpc",
    "v_obs_kms",
    "v_obs_err_kms",
    "v_bar_kms",
    "a_obs_kms2_per_kpc",
    "a_bar_kms2_per_kpc",
    "a_miss_kms2_per_kpc",
    "K_g_internal",
    "tau_gradient_internal_per_kpc",
    "tau_raw_internal",
    "a_tau_reconstructed_kms2_per_kpc",
    "v_tau_squared_kms2",
    "v_model_from_tau_kms",
    "v_reconstruction_residual_kms",
    "a_reconstruction_residual_kms2_per_kpc",
    "ml_disk",
    "ml_bulge",
    "gauge_choice",
    "source",
)

METRICS_COLUMNS: tuple[str, ...] = (
    "galaxy_id",
    "stage",
    "model_name",
    "n_points",
    "n_valid_velocity_reconstruction_points",
    "K_g_internal",
    "ml_disk",
    "ml_bulge",
    "tau_min_internal",
    "tau_max_internal",
    "tau_range_internal",
    "tau_gradient_min_internal_per_kpc",
    "tau_gradient_max_internal_per_kpc",
    "tau_gradient_mean_internal_per_kpc",
    "tau_gradient_median_internal_per_kpc",
    "a_miss_min_kms2_per_kpc",
    "a_miss_max_kms2_per_kpc",
    "a_miss_mean_kms2_per_kpc",
    "a_miss_median_kms2_per_kpc",
    "reconstruction_rmse_kms",
    "reconstruction_max_abs_residual_kms",
    "reconstruction_accel_max_abs_residual",
    "n_negative_a_miss_points",
    "n_negative_v_tau_squared_points",
    "n_invalid_v_model_points",
    "smoothness_total_variation_raw",
    "smoothness_second_difference_raw",
    "notes",
)


def validate_k_g(K_g_internal: float) -> None:
    if not math.isfinite(K_g_internal) or K_g_internal <= 0:
        raise ValueError(f"K_g_internal must be positive and finite, got {K_g_internal}")


def missing_acceleration_kms2_per_kpc(
    radius_kpc: float,
    v_obs_kms: float,
    v_bar_kms: float,
) -> float:
    """a_miss = (v_obs² - v_bar²) / r in internal units."""
    if radius_kpc <= 0 or math.isnan(radius_kpc):
        raise ValueError(f"radius_kpc must be positive, got {radius_kpc}")
    return (v_obs_kms**2 - v_bar_kms**2) / radius_kpc


def tau_gradient_from_a_miss(
    a_miss_kms2_per_kpc: float,
    K_g_internal: float,
) -> float:
    """dτ/dr = a_miss / K_g (normalization convention only)."""
    validate_k_g(K_g_internal)
    return a_miss_kms2_per_kpc / K_g_internal


def integrate_tau_raw_cumulative_trapezoid(
    radius_kpc: Sequence[float],
    tau_gradient_per_kpc: Sequence[float],
) -> np.ndarray:
    """Integrate dτ/dr with τ(r_min) = 0 using cumulative trapezoidal rule."""
    r = np.asarray(radius_kpc, dtype=float)
    g = np.asarray(tau_gradient_per_kpc, dtype=float)
    if r.size == 0:
        return np.array([], dtype=float)
    if r.size == 1:
        return np.array([0.0], dtype=float)
    return cumulative_trapezoid(g, r, initial=0.0)


def a_tau_from_gradient(
    tau_gradient_internal_per_kpc: float,
    K_g_internal: float,
) -> float:
    """Reconstructed acceleration K_g dτ/dr."""
    validate_k_g(K_g_internal)
    return K_g_internal * tau_gradient_internal_per_kpc


def v_tau_squared_kms2(
    radius_kpc: float,
    a_tau_reconstructed_kms2_per_kpc: float,
) -> float:
    return radius_kpc * a_tau_reconstructed_kms2_per_kpc


def v_model_from_tau_kms(
    v_bar_kms: float,
    v_tau_squared_kms2: float,
) -> float | None:
    """sqrt(v_bar² + v_tau²) when the sum is non-negative; else None."""
    inner = v_bar_kms**2 + v_tau_squared_kms2
    if inner < 0:
        return None
    return math.sqrt(inner)


def smoothness_total_variation(values: Sequence[float]) -> float:
    if len(values) < 2:
        return 0.0
    arr = np.asarray(values, dtype=float)
    return float(np.sum(np.abs(np.diff(arr))))


def smoothness_second_difference(values: Sequence[float]) -> float:
    if len(values) < 3:
        return 0.0
    arr = np.asarray(values, dtype=float)
    second_diff = arr[2:] - 2.0 * arr[1:-1] + arr[:-2]
    return float(np.sum(np.abs(second_diff)))


def _median(values: Sequence[float]) -> float:
    if not values:
        return float("nan")
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return 0.5 * (ordered[mid - 1] + ordered[mid])
