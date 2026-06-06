"""Effective radial NFW and Burkert halo velocity profiles (Stage 3)."""

from __future__ import annotations

import math
from typing import Literal

ModelName = Literal["nfw", "burkert"]

X_MIN = 1e-8


def _require_positive(value: float, name: str) -> None:
    if value <= 0 or math.isnan(value) or math.isinf(value):
        raise ValueError(f"{name} must be finite and positive, got {value}")


def _safe_x(radius_kpc: float, r_scale_kpc: float) -> float:
    _require_positive(radius_kpc, "radius_kpc")
    _require_positive(r_scale_kpc, "r_scale_kpc")
    return max(radius_kpc / r_scale_kpc, X_MIN)


def nfw_f(x: float) -> float:
    """Dimensionless NFW circular-velocity factor f_NFW(x)."""
    if x <= 0 or math.isnan(x) or math.isinf(x):
        raise ValueError(f"Invalid NFW x: {x}")
    if x < 1e-6:
        # Small-x limit: [ln(1+x) - x/(1+x)] / x -> x/2
        return 0.5 * x
    inner = math.log(1.0 + x) - x / (1.0 + x)
    return inner / x


def burkert_f(x: float) -> float:
    """Dimensionless Burkert circular-velocity factor f_Burkert(x)."""
    if x <= 0 or math.isnan(x) or math.isinf(x):
        raise ValueError(f"Invalid Burkert x: {x}")
    if x < 1e-6:
        # Small-x series limit -> x/2 (leading term)
        return 0.5 * x
    numer = math.log((1.0 + x) ** 2 * (1.0 + x * x)) - 2.0 * math.atan(x)
    return numer / x


def halo_f(model: ModelName, x: float) -> float:
    if model == "nfw":
        return nfw_f(x)
    if model == "burkert":
        return burkert_f(x)
    raise ValueError(f"Unknown halo model: {model}")


def v_halo_kms(
    radius_kpc: float,
    model: ModelName,
    *,
    v_scale_kms: float,
    r_scale_kpc: float,
) -> float:
    """Halo circular-speed contribution at radius r."""
    _require_positive(v_scale_kms, "v_scale_kms")
    x = _safe_x(radius_kpc, r_scale_kpc)
    f_val = halo_f(model, x)
    if f_val < 0:
        f_val = 0.0
    v2 = v_scale_kms * v_scale_kms * f_val
    if v2 < 0 or math.isnan(v2) or math.isinf(v2):
        raise ValueError(
            f"Non-finite halo velocity at r={radius_kpc}, model={model}, "
            f"v_scale={v_scale_kms}, r_scale={r_scale_kpc}"
        )
    return math.sqrt(v2)


def v_total_kms(v_bar_kms: float, v_halo_kms_val: float) -> float:
    """Combine baryonic and halo contributions in quadrature."""
    v2 = v_bar_kms * v_bar_kms + v_halo_kms_val * v_halo_kms_val
    return math.sqrt(max(0.0, v2))


def v_halo_profile(
    radii_kpc: list[float],
    model: ModelName,
    *,
    v_scale_kms: float,
    r_scale_kpc: float,
) -> list[float]:
    return [
        v_halo_kms(r, model, v_scale_kms=v_scale_kms, r_scale_kpc=r_scale_kpc)
        for r in radii_kpc
    ]


def log10_to_linear(log10_value: float) -> float:
    return 10.0 ** log10_value


def linear_to_log10(value: float) -> float:
    _require_positive(value, "value for log10")
    return math.log10(value)


def r_scale_param_name(model: ModelName) -> str:
    return "r_s_kpc" if model == "nfw" else "r_core_kpc"
