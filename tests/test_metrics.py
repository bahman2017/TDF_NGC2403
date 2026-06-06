"""Tests for goodness-of-fit metrics."""

import math

import pytest

from src.validation.metrics import (
    METRICS_COLUMNS,
    compute_model_metrics,
    effective_velocity_uncertainty,
)


def test_effective_velocity_uncertainty_floor():
    assert effective_velocity_uncertainty(0.0, min_floor_kms=1.0) == 1.0
    assert effective_velocity_uncertainty(-2.0, min_floor_kms=1.0) == 1.0
    assert effective_velocity_uncertainty(0.5, min_floor_kms=1.0) == 1.0
    assert effective_velocity_uncertainty(2.0, min_floor_kms=1.0) == 2.0


def test_rmse_mae_on_deterministic_sample():
    v_obs = [10.0, 20.0, 30.0]
    v_model = [9.0, 18.0, 33.0]
    v_err = [1.0, 1.0, 1.0]
    m = compute_model_metrics(
        galaxy_id="TEST",
        model_name="baryonic_only",
        v_obs_kms=v_obs,
        v_model_kms=v_model,
        v_obs_err_kms=v_err,
        frac_missing_acceleration=[0.1, 0.2, 0.3],
        radius_kpc=[1.0, 2.0, 3.0],
        ml_disk=0.5,
        ml_bulge=0.5,
        parameter_count=0,
        min_velocity_uncertainty_kms=1.0,
    )
    assert m.rmse_kms == pytest.approx(math.sqrt((1 + 4 + 9) / 3))
    assert m.mae_kms == pytest.approx((1 + 2 + 3) / 3)
    assert m.mean_residual_kms == pytest.approx(0.0)
    assert m.chi_square == pytest.approx(1 + 4 + 9)
    assert m.aic == pytest.approx(m.chi_square)
    assert m.bic == pytest.approx(m.chi_square)
    assert m.reduced_chi_square == pytest.approx(m.chi_square / 3)


def test_metrics_with_zero_uncertainty_uses_floor():
    m = compute_model_metrics(
        galaxy_id="TEST",
        model_name="baryonic_only",
        v_obs_kms=[10.0],
        v_model_kms=[8.0],
        v_obs_err_kms=[0.0],
        frac_missing_acceleration=[0.5],
        radius_kpc=[1.0],
        ml_disk=0.5,
        ml_bulge=0.5,
        parameter_count=0,
        min_velocity_uncertainty_kms=2.0,
    )
    assert m.chi_square == pytest.approx((2.0 / 2.0) ** 2)


def test_aic_bic_with_parameters():
    m = compute_model_metrics(
        galaxy_id="TEST",
        model_name="test",
        v_obs_kms=[10.0, 12.0],
        v_model_kms=[10.0, 12.0],
        v_obs_err_kms=[1.0, 1.0],
        frac_missing_acceleration=[0.0, 0.0],
        radius_kpc=[1.0, 2.0],
        ml_disk=0.5,
        ml_bulge=0.5,
        parameter_count=2,
        min_velocity_uncertainty_kms=1.0,
    )
    assert m.chi_square == pytest.approx(0.0)
    assert m.aic == pytest.approx(4.0)
    assert m.bic == pytest.approx(2 * math.log(2))


def test_metrics_columns_complete():
    m = compute_model_metrics(
        galaxy_id="G1",
        model_name="baryonic_only",
        v_obs_kms=[100.0],
        v_model_kms=[90.0],
        v_obs_err_kms=[5.0],
        frac_missing_acceleration=[0.19],
        radius_kpc=[5.0],
        ml_disk=0.5,
        ml_bulge=0.5,
        parameter_count=0,
    )
    d = m.as_dict()
    for col in METRICS_COLUMNS:
        assert col in d
