"""Tests for NFW and Burkert halo velocity profiles."""

import math

import pytest

from src.models.halo_profiles import (
    burkert_f,
    linear_to_log10,
    log10_to_linear,
    nfw_f,
    v_halo_kms,
    v_total_kms,
)


def test_nfw_f_positive_for_positive_x():
    for x in [0.01, 0.1, 1.0, 5.0, 20.0]:
        f = nfw_f(x)
        assert f >= 0
        assert math.isfinite(f)


def test_burkert_f_positive_for_positive_x():
    for x in [0.01, 0.1, 1.0, 5.0, 20.0]:
        f = burkert_f(x)
        assert f >= 0
        assert math.isfinite(f)


def test_v_halo_finite_and_nonnegative():
    v = v_halo_kms(5.0, "nfw", v_scale_kms=100.0, r_scale_kpc=10.0)
    assert v >= 0
    assert math.isfinite(v)
    v_b = v_halo_kms(5.0, "burkert", v_scale_kms=100.0, r_scale_kpc=10.0)
    assert v_b >= 0
    assert math.isfinite(v_b)


def test_invalid_radius_raises():
    with pytest.raises(ValueError, match="radius"):
        v_halo_kms(0.0, "nfw", v_scale_kms=100.0, r_scale_kpc=10.0)
    with pytest.raises(ValueError, match="radius"):
        v_halo_kms(-1.0, "burkert", v_scale_kms=100.0, r_scale_kpc=10.0)


def test_v_total_quadrature():
    assert v_total_kms(60.0, 80.0) == pytest.approx(100.0)


def test_log10_conversion_roundtrip():
    val = 42.5
    assert log10_to_linear(linear_to_log10(val)) == pytest.approx(val)


def test_nfw_small_x_limit():
    f_small = nfw_f(1e-9)
    assert f_small >= 0
    assert math.isfinite(f_small)
