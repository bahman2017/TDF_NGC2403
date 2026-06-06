"""Tests for core τ-gradient reconstruction math."""

from __future__ import annotations

import pytest

from src.tau_reconstruction.tau_gradient import (
    DEFAULT_K_G_INTERNAL,
    a_tau_from_gradient,
    integrate_tau_raw_cumulative_trapezoid,
    missing_acceleration_kms2_per_kpc,
    smoothness_second_difference,
    smoothness_total_variation,
    tau_gradient_from_a_miss,
    validate_k_g,
    v_model_from_tau_kms,
    v_tau_squared_kms2,
)


def test_tau_gradient_equals_a_miss_over_k_g():
    a_miss = 100.0
    K_g = 2.0
    assert tau_gradient_from_a_miss(a_miss, K_g) == pytest.approx(50.0)


def test_k_g_must_be_positive_finite():
    with pytest.raises(ValueError, match="positive"):
        validate_k_g(0.0)
    with pytest.raises(ValueError, match="positive"):
        validate_k_g(-1.0)
    with pytest.raises(ValueError, match="positive"):
        validate_k_g(float("nan"))


def test_cumulative_trapezoid_tau_rmin_zero():
    r = [1.0, 2.0, 3.0]
    grad = [2.0, 2.0, 2.0]
    tau = integrate_tau_raw_cumulative_trapezoid(r, grad)
    assert tau[0] == pytest.approx(0.0)
    assert tau[1] == pytest.approx(2.0)
    assert tau[2] == pytest.approx(4.0)


def test_negative_a_miss_preserved():
    a_miss = missing_acceleration_kms2_per_kpc(2.0, v_obs_kms=10.0, v_bar_kms=20.0)
    assert a_miss < 0
    grad = tau_gradient_from_a_miss(a_miss, DEFAULT_K_G_INTERNAL)
    assert grad < 0


def test_a_tau_reconstructed_equals_a_miss():
    a_miss = 123.456
    K_g = 1.5
    grad = tau_gradient_from_a_miss(a_miss, K_g)
    a_tau = a_tau_from_gradient(grad, K_g)
    assert a_tau == pytest.approx(a_miss)


def test_v_model_from_tau_reproduces_v_obs_when_valid():
    r = 5.0
    v_obs = 100.0
    v_bar = 60.0
    a_miss = missing_acceleration_kms2_per_kpc(r, v_obs, v_bar)
    grad = tau_gradient_from_a_miss(a_miss, 1.0)
    a_tau = a_tau_from_gradient(grad, 1.0)
    v_tau2 = v_tau_squared_kms2(r, a_tau)
    v_model = v_model_from_tau_kms(v_bar, v_tau2)
    assert v_model == pytest.approx(v_obs)


def test_invalid_radius_raises():
    with pytest.raises(ValueError, match="radius"):
        missing_acceleration_kms2_per_kpc(0.0, 100.0, 50.0)


def test_v_model_invalid_when_sum_negative():
    assert v_model_from_tau_kms(10.0, -200.0) is None


def test_smoothness_metrics():
    tau = [0.0, 1.0, 3.0, 6.0]
    assert smoothness_total_variation(tau) == pytest.approx(6.0)
    assert smoothness_second_difference(tau) == pytest.approx(2.0)


def test_single_point_tau_integration():
    tau = integrate_tau_raw_cumulative_trapezoid([2.0], [5.0])
    assert len(tau) == 1
    assert tau[0] == pytest.approx(0.0)
