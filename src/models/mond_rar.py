"""MOND/RAR acceleration models and unit conversions (Stage 4)."""

from __future__ import annotations

import math
from typing import Literal

ModelName = Literal["rar_canonical", "mond_simple_canonical", "mond_standard_canonical"]

KPC_TO_M = 3.0856775814913673e19
KMS2_PER_KPC_TO_MS2 = 1.0e6 / KPC_TO_M
MS2_TO_KMS2_PER_KPC = KPC_TO_M / 1.0e6

DEFAULT_A0_M_S2 = 1.2e-10
DEFAULT_G_DAGGER_M_S2 = 1.2e-10

Y_EPS = 1e-30


def accel_internal_to_ms2(a_kms2_per_kpc: float) -> float:
    """Convert km² s⁻² kpc⁻¹ to m s⁻²."""
    return a_kms2_per_kpc * KMS2_PER_KPC_TO_MS2


def accel_ms2_to_internal(a_m_s2: float) -> float:
    """Convert m s⁻² to km² s⁻² kpc⁻¹."""
    return a_m_s2 * MS2_TO_KMS2_PER_KPC


def velocity_from_accel_internal(a_kms2_per_kpc: float, radius_kpc: float) -> float:
    """Circular speed v = sqrt(a * r) in km/s."""
    if radius_kpc <= 0:
        raise ValueError(f"radius_kpc must be positive, got {radius_kpc}")
    if a_kms2_per_kpc <= 0:
        return 0.0
    return math.sqrt(a_kms2_per_kpc * radius_kpc)


def _safe_g_bar_ms2(g_bar_m_s2: float) -> float:
    if g_bar_m_s2 <= 0 or math.isnan(g_bar_m_s2) or math.isinf(g_bar_m_s2):
        return 0.0
    return g_bar_m_s2


def g_rar_ms2(g_bar_m_s2: float, g_dagger_m_s2: float = DEFAULT_G_DAGGER_M_S2) -> float:
    """RAR empirical baseline: g_rar = g_bar / (1 - exp(-sqrt(g_bar / g_dagger)))."""
    g_bar = _safe_g_bar_ms2(g_bar_m_s2)
    if g_bar == 0.0:
        return 0.0
    if g_dagger_m_s2 <= 0:
        raise ValueError(f"g_dagger must be positive, got {g_dagger_m_s2}")
    ratio = math.sqrt(g_bar / g_dagger_m_s2)
    denom = 1.0 - math.exp(-ratio)
    if abs(denom) < Y_EPS:
        return g_bar
    return g_bar / denom


def nu_mond_simple(y: float) -> float:
    """Simple MOND interpolation function."""
    if y <= 0 or math.isnan(y) or math.isinf(y):
        return 0.0
    return 0.5 * (1.0 + math.sqrt(1.0 + 4.0 / y))


def nu_mond_standard(y: float) -> float:
    """Standard MOND interpolation function."""
    if y <= 0 or math.isnan(y) or math.isinf(y):
        return 0.0
    return math.sqrt(0.5 * (1.0 + math.sqrt(1.0 + 4.0 / (y * y))))


def g_mond_simple_ms2(g_bar_m_s2: float, a0_m_s2: float = DEFAULT_A0_M_S2) -> float:
    g_bar = _safe_g_bar_ms2(g_bar_m_s2)
    if g_bar == 0.0:
        return 0.0
    if a0_m_s2 <= 0:
        raise ValueError(f"a0 must be positive, got {a0_m_s2}")
    y = g_bar / a0_m_s2
    return nu_mond_simple(y) * g_bar


def g_mond_standard_ms2(g_bar_m_s2: float, a0_m_s2: float = DEFAULT_A0_M_S2) -> float:
    g_bar = _safe_g_bar_ms2(g_bar_m_s2)
    if g_bar == 0.0:
        return 0.0
    if a0_m_s2 <= 0:
        raise ValueError(f"a0 must be positive, got {a0_m_s2}")
    y = g_bar / a0_m_s2
    return nu_mond_standard(y) * g_bar


def model_acceleration_ms2(
    model: ModelName,
    g_bar_m_s2: float,
    *,
    a0_m_s2: float = DEFAULT_A0_M_S2,
    g_dagger_m_s2: float = DEFAULT_G_DAGGER_M_S2,
) -> float:
    if model == "rar_canonical":
        return g_rar_ms2(g_bar_m_s2, g_dagger_m_s2)
    if model == "mond_simple_canonical":
        return g_mond_simple_ms2(g_bar_m_s2, a0_m_s2)
    if model == "mond_standard_canonical":
        return g_mond_standard_ms2(g_bar_m_s2, a0_m_s2)
    raise ValueError(f"Unknown model: {model}")


def model_velocity_kms(
    model: ModelName,
    a_bar_kms2_per_kpc: float,
    radius_kpc: float,
    *,
    a0_m_s2: float = DEFAULT_A0_M_S2,
    g_dagger_m_s2: float = DEFAULT_G_DAGGER_M_S2,
) -> float:
    g_bar = accel_internal_to_ms2(a_bar_kms2_per_kpc)
    g_model = model_acceleration_ms2(
        model, g_bar, a0_m_s2=a0_m_s2, g_dagger_m_s2=g_dagger_m_s2
    )
    a_model_internal = accel_ms2_to_internal(g_model)
    return velocity_from_accel_internal(a_model_internal, radius_kpc)
