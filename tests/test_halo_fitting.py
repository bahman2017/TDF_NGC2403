"""Tests for halo model fitting."""

import pytest

from src.models.halo_fitting import fit_halo_model, prepare_fit_data
from src.models.halo_profiles import v_halo_kms, v_total_kms


def _synthetic_rows(
    radii: list[float],
    v_bar: list[float],
    true_v_scale: float,
    true_r_scale: float,
    model: str,
    galaxy_id: str = "TEST",
) -> list[dict[str, str | float]]:
    rows = []
    for r, vb in zip(radii, v_bar, strict=True):
        v_h = v_halo_kms(r, model, v_scale_kms=true_v_scale, r_scale_kpc=true_r_scale)  # type: ignore[arg-type]
        v_obs = v_total_kms(vb, v_h) + 0.5  # tiny offset; fit should recover params
        rows.append(
            {
                "galaxy_id": galaxy_id,
                "radius_kpc": r,
                "v_obs_kms": v_obs,
                "v_obs_err_kms": 2.0,
                "v_bar_kms": vb,
                "ml_disk": 0.5,
                "ml_bulge": 0.5,
            }
        )
    return rows


def test_fit_nfw_recovers_synthetic_parameters():
    radii = [1.0, 2.0, 5.0, 10.0, 15.0, 20.0]
    v_bar = [20.0, 30.0, 40.0, 45.0, 48.0, 50.0]
    true_v, true_r = 120.0, 8.0
    rows = _synthetic_rows(radii, v_bar, true_v, true_r, "nfw")
    data = prepare_fit_data(rows, min_velocity_uncertainty_kms=1.0)
    fit, _, v_model = fit_halo_model(
        data,
        "nfw",
        initial_guesses=[{"v_scale_kms": 50.0, "r_s_kpc": 2.0}, {"v_scale_kms": true_v, "r_s_kpc": true_r}],
        bounds={"v_scale_kms": [1.0, 500.0], "r_s_kpc": [0.1, 300.0]},
    )
    assert fit.v_scale_kms == pytest.approx(true_v, rel=0.15)
    assert fit.r_scale_kpc == pytest.approx(true_r, rel=0.25)
    assert len(v_model) == len(radii)


def test_fit_burkert_recovers_synthetic_parameters():
    radii = [1.0, 2.0, 5.0, 10.0, 15.0, 20.0]
    v_bar = [20.0, 30.0, 40.0, 45.0, 48.0, 50.0]
    true_v, true_r = 110.0, 6.0
    rows = _synthetic_rows(radii, v_bar, true_v, true_r, "burkert")
    data = prepare_fit_data(rows, min_velocity_uncertainty_kms=1.0)
    fit, _, _ = fit_halo_model(
        data,
        "burkert",
        initial_guesses=[
            {"v_scale_kms": 50.0, "r_core_kpc": 2.0},
            {"v_scale_kms": true_v, "r_core_kpc": true_r},
        ],
        bounds={"v_scale_kms": [1.0, 500.0], "r_core_kpc": [0.1, 300.0]},
    )
    assert fit.v_scale_kms == pytest.approx(true_v, rel=0.15)
    assert fit.r_scale_kpc == pytest.approx(true_r, rel=0.25)
