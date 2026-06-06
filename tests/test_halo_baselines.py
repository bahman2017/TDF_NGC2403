"""Tests for Stage 3 halo baselines CLI (no network)."""

import csv
from pathlib import Path

import pytest
import yaml

from src.models.halo_baselines import COMPARISON_COLUMNS, run_halo_baselines
from src.models.halo_fitting import HALO_METRICS_COLUMNS, HALO_PROFILE_COLUMNS


def _write_baryonic_artifacts(repo: Path) -> None:
    profile = repo / "outputs/tables/ngc2403_baryonic_only_profile.csv"
    profile.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for r, v_obs, v_bar in [
        (1.0, 100.0, 60.0),
        (2.0, 110.0, 70.0),
        (5.0, 120.0, 80.0),
        (10.0, 125.0, 85.0),
    ]:
        rows.append(
            {
                "galaxy_id": "NGC2403",
                "radius_kpc": r,
                "v_obs_kms": v_obs,
                "v_obs_err_kms": 5.0,
                "v_gas_kms": 30.0,
                "v_disk_ml1_kms": 50.0,
                "v_bulge_ml1_kms": 0.0,
                "ml_disk": 0.5,
                "ml_bulge": 0.5,
                "v_bar_kms": v_bar,
                "v_residual_kms": v_obs - v_bar,
                "v_residual_norm": (v_obs - v_bar) / 5.0,
                "a_obs_kms2_per_kpc": v_obs * v_obs / r,
                "a_bar_kms2_per_kpc": v_bar * v_bar / r,
                "a_miss_kms2_per_kpc": (v_obs * v_obs - v_bar * v_bar) / r,
                "frac_missing_acceleration": 0.3,
                "source": "test",
            }
        )
    with profile.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    metrics = repo / "outputs/tables/ngc2403_baryonic_only_metrics.csv"
    with metrics.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=[
                "galaxy_id",
                "model_name",
                "ml_disk",
                "ml_bulge",
                "n_points",
                "rmse_kms",
                "mae_kms",
                "weighted_rmse_kms",
                "chi_square",
                "reduced_chi_square",
                "aic",
                "bic",
                "mean_residual_kms",
                "median_residual_kms",
                "max_abs_residual_kms",
                "mean_frac_missing_acceleration",
                "median_frac_missing_acceleration",
                "min_radius_kpc",
                "max_radius_kpc",
                "parameter_count",
            ],
        )
        writer.writeheader()
        writer.writerow(
            {
                "galaxy_id": "NGC2403",
                "model_name": "baryonic_only",
                "ml_disk": 0.5,
                "ml_bulge": 0.5,
                "n_points": 4,
                "rmse_kms": 40.0,
                "mae_kms": 40.0,
                "weighted_rmse_kms": 8.0,
                "chi_square": 256.0,
                "reduced_chi_square": 256.0,
                "aic": 256.0,
                "bic": 256.0,
                "mean_residual_kms": 40.0,
                "median_residual_kms": 40.0,
                "max_abs_residual_kms": 45.0,
                "mean_frac_missing_acceleration": 0.3,
                "median_frac_missing_acceleration": 0.3,
                "min_radius_kpc": 1.0,
                "max_radius_kpc": 10.0,
                "parameter_count": 0,
            }
        )


def test_halo_baselines_cli(tmp_path: Path):
    repo = tmp_path
    _write_baryonic_artifacts(repo)
    cfg = {
        "baryonic_only": {
            "metrics_output_csv": "outputs/tables/ngc2403_baryonic_only_metrics.csv",
        },
        "halo_baselines": {
            "enabled": True,
            "input_profile_csv": "outputs/tables/ngc2403_baryonic_only_profile.csv",
            "profiles_output_csv": "outputs/tables/ngc2403_halo_model_profiles.csv",
            "metrics_output_csv": "outputs/tables/ngc2403_halo_model_metrics.csv",
            "comparison_output_csv": "outputs/tables/ngc2403_model_comparison_stage3.csv",
            "report_output_md": "outputs/reports/ngc2403_halo_baselines_report.md",
            "min_velocity_uncertainty_kms": 1.0,
            "models": {
                "nfw": {
                    "enabled": True,
                    "parameter_count": 2,
                    "bounds": {"v_scale_kms": [1.0, 500.0], "r_s_kpc": [0.1, 300.0]},
                    "initial_guesses": [{"v_scale_kms": 100.0, "r_s_kpc": 5.0}],
                },
                "burkert": {
                    "enabled": True,
                    "parameter_count": 2,
                    "bounds": {"v_scale_kms": [1.0, 500.0], "r_core_kpc": [0.1, 300.0]},
                    "initial_guesses": [{"v_scale_kms": 100.0, "r_core_kpc": 5.0}],
                },
            },
            "figures": {
                "rotation_curve": "outputs/figures/ngc2403_halo_rotation_curve.png",
                "residuals": "outputs/figures/ngc2403_halo_residuals.png",
                "comparison": "outputs/figures/ngc2403_halo_model_comparison.png",
            },
        },
    }
    config_path = repo / "configs/ngc2403_radial.yaml"
    config_path.parent.mkdir(parents=True)
    config_path.write_text(yaml.dump(cfg), encoding="utf-8")

    outputs = run_halo_baselines(config_path, repo_root=repo)

    assert outputs["profiles_csv"].is_file()
    assert outputs["metrics_csv"].is_file()
    assert outputs["comparison_csv"].is_file()
    assert outputs["report_md"].is_file()
    for key in ("rotation_curve", "residuals", "comparison"):
        assert outputs[key].is_file()
        assert outputs[key].stat().st_size > 100

    with outputs["profiles_csv"].open(newline="", encoding="utf-8") as fh:
        profile_rows = list(csv.DictReader(fh))
    assert profile_rows
    for col in HALO_PROFILE_COLUMNS:
        assert col in profile_rows[0]

    with outputs["metrics_csv"].open(newline="", encoding="utf-8") as fh:
        metrics_rows = list(csv.DictReader(fh))
    assert len(metrics_rows) == 2
    for col in HALO_METRICS_COLUMNS:
        assert col in metrics_rows[0]
    for row in metrics_rows:
        assert int(row["parameter_count"]) == 2

    report = outputs["report_md"].read_text(encoding="utf-8").lower()
    assert "no τ" in report or "no tau" in report or "τ reconstruction" in report
    assert "mond" in report
