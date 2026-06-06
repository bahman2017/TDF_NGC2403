"""Tests for MOND/RAR acceleration models."""

import math

import pytest

from src.models.mond_rar import (
    DEFAULT_A0_M_S2,
    DEFAULT_G_DAGGER_M_S2,
    KMS2_PER_KPC_TO_MS2,
    MS2_TO_KMS2_PER_KPC,
    accel_internal_to_ms2,
    accel_ms2_to_internal,
    g_mond_simple_ms2,
    g_mond_standard_ms2,
    g_rar_ms2,
    model_velocity_kms,
    nu_mond_simple,
    nu_mond_standard,
    velocity_from_accel_internal,
)


def test_accel_unit_conversion_roundtrip():
    a_internal = 1000.0
    a_ms2 = accel_internal_to_ms2(a_internal)
    assert a_ms2 == pytest.approx(a_internal * KMS2_PER_KPC_TO_MS2)
    assert accel_ms2_to_internal(a_ms2) == pytest.approx(a_internal)


def test_inverse_conversion_constant():
    assert KMS2_PER_KPC_TO_MS2 * MS2_TO_KMS2_PER_KPC == pytest.approx(1.0)


def test_rar_formula_high_acceleration():
    g_bar = 1e-8
    g_rar = g_rar_ms2(g_bar, DEFAULT_G_DAGGER_M_S2)
    assert g_rar >= g_bar
    assert math.isfinite(g_rar)


def test_rar_zero_baryonic():
    assert g_rar_ms2(0.0) == 0.0
    assert g_rar_ms2(-1.0) == 0.0


def test_nu_mond_simple_high_y():
    y = 1.0e6
    nu = nu_mond_simple(y)
    assert nu == pytest.approx(1.0, rel=1e-4)


def test_nu_mond_simple_low_y():
    y = 0.01
    nu = nu_mond_simple(y)
    assert nu > 1.0
    assert math.isfinite(nu)


def test_nu_mond_standard_finite():
    for y in [0.01, 1.0, 100.0]:
        nu = nu_mond_standard(y)
        assert nu >= 1.0
        assert math.isfinite(nu)


def test_mond_models_nonnegative_finite():
    g_bar = 1e-9
    assert g_mond_simple_ms2(g_bar) >= 0
    assert g_mond_standard_ms2(g_bar) >= 0
    assert math.isfinite(g_mond_simple_ms2(g_bar))
    assert math.isfinite(g_mond_standard_ms2(g_bar))


def test_mond_zero_baryonic():
    assert g_mond_simple_ms2(0.0) == 0.0
    assert g_mond_standard_ms2(-1.0) == 0.0


def test_velocity_from_accel():
    v = velocity_from_accel_internal(100.0, 2.0)
    assert v == pytest.approx(math.sqrt(200.0))


def test_model_velocity_kms_rar():
    a_bar = 1000.0
    r = 5.0
    v = model_velocity_kms("rar_canonical", a_bar, r)
    assert v >= 0
    assert math.isfinite(v)
