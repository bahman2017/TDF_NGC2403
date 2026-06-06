"""Tests for radial diagnostic plotting."""

from pathlib import Path

from src.plotting.radial_diagnostics import (
    plot_missing_acceleration,
    plot_rotation_curve,
    plot_velocity_residuals,
)


def test_plotting_creates_png_files(tmp_path: Path):
    radius = [0.5, 1.0, 2.0]
    v_obs = [50.0, 80.0, 100.0]
    v_err = [5.0, 5.0, 5.0]
    v_bar = [45.0, 70.0, 85.0]
    v_gas = [20.0, 30.0, 40.0]
    v_disk = [40.0, 60.0, 70.0]
    v_bulge = [0.0, 0.0, 0.0]
    v_res = [o - b for o, b in zip(v_obs, v_bar)]
    a_obs = [v * v / r for v, r in zip(v_obs, radius)]
    a_bar = [v * v / r for v, r in zip(v_bar, radius)]
    a_miss = [o - b for o, b in zip(a_obs, a_bar)]

    paths = {
        "rotation_curve": tmp_path / "rc.png",
        "residuals": tmp_path / "res.png",
        "missing_acceleration": tmp_path / "acc.png",
    }

    plot_rotation_curve(
        paths["rotation_curve"],
        radius_kpc=radius,
        v_obs_kms=v_obs,
        v_obs_err_kms=v_err,
        v_bar_kms=v_bar,
        v_gas_kms=v_gas,
        v_disk_ml1_kms=v_disk,
        v_bulge_ml1_kms=v_bulge,
        ml_disk=0.5,
        ml_bulge=0.5,
    )
    plot_velocity_residuals(
        paths["residuals"],
        radius_kpc=radius,
        v_residual_kms=v_res,
        v_obs_err_kms=v_err,
    )
    plot_missing_acceleration(
        paths["missing_acceleration"],
        radius_kpc=radius,
        a_obs_kms2_per_kpc=a_obs,
        a_bar_kms2_per_kpc=a_bar,
        a_miss_kms2_per_kpc=a_miss,
    )

    for p in paths.values():
        assert p.is_file()
        assert p.stat().st_size > 100
