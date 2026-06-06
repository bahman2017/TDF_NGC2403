"""Tests for MOND/RAR baseline CLI (no network)."""

import csv
from pathlib import Path

import yaml

from src.models.mond_baseline import (
    MOND_METRICS_COLUMNS,
    MOND_PROFILE_COLUMNS,
    STAGE4_COMPARISON_COLUMNS,
    run_mond_baseline,
)


def _write_baryonic_artifacts(repo: Path) -> None:
    profile = repo / "outputs/tables/ngc2403_baryonic_only_profile.csv"
    profile.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for r, v_obs, v_bar in [(1.0, 100.0, 60.0), (2.0, 110.0, 70.0), (5.0, 120.0, 80.0)]:
        a_obs = v_obs * v_obs / r
        a_bar = v_bar * v_bar / r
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
                "a_obs_kms2_per_kpc": a_obs,
                "a_bar_kms2_per_kpc": a_bar,
                "a_miss_kms2_per_kpc": a_obs - a_bar,
                "frac_missing_acceleration": (a_obs - a_bar) / a_obs,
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
                "galaxy_id", "model_name", "ml_disk", "ml_bulge", "n_points",
                "rmse_kms", "mae_kms", "weighted_rmse_kms", "chi_square",
                "reduced_chi_square", "aic", "bic", "mean_residual_kms",
                "median_residual_kms", "max_abs_residual_kms",
                "mean_frac_missing_acceleration", "median_frac_missing_acceleration",
                "min_radius_kpc", "max_radius_kpc", "parameter_count",
            ],
        )
        writer.writeheader()
        writer.writerow(
            {
                "galaxy_id": "NGC2403", "model_name": "baryonic_only",
                "ml_disk": 0.5, "ml_bulge": 0.5, "n_points": 3,
                "rmse_kms": 40.0, "mae_kms": 40.0, "weighted_rmse_kms": 8.0,
                "chi_square": 64.0, "reduced_chi_square": 64.0,
                "aic": 64.0, "bic": 64.0, "mean_residual_kms": 40.0,
                "median_residual_kms": 40.0, "max_abs_residual_kms": 45.0,
                "mean_frac_missing_acceleration": 0.3,
                "median_frac_missing_acceleration": 0.3,
                "min_radius_kpc": 1.0, "max_radius_kpc": 5.0, "parameter_count": 0,
            }
        )

    halo_metrics = repo / "outputs/tables/ngc2403_halo_model_metrics.csv"
    with halo_metrics.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=[
                "galaxy_id", "model_name", "ml_disk", "ml_bulge", "n_points",
                "parameter_count", "param_v_scale_kms", "param_r_scale_kpc",
                "rmse_kms", "mae_kms", "weighted_rmse_kms", "chi_square",
                "reduced_chi_square", "aic", "bic", "mean_residual_kms",
                "median_residual_kms", "max_abs_residual_kms",
                "mean_frac_model_residual", "median_frac_model_residual",
                "min_radius_kpc", "max_radius_kpc", "optimizer_status", "optimizer_message",
            ],
        )
        writer.writeheader()
        for name, rmse, chi2, k in [("nfw", 5.0, 10.0, 2), ("burkert", 7.0, 15.0, 2)]:
            writer.writerow(
                {
                    "galaxy_id": "NGC2403", "model_name": name,
                    "ml_disk": 0.5, "ml_bulge": 0.5, "n_points": 3,
                    "parameter_count": k, "param_v_scale_kms": 100.0,
                    "param_r_scale_kpc": 5.0, "rmse_kms": rmse, "mae_kms": rmse,
                    "weighted_rmse_kms": 2.0, "chi_square": chi2,
                    "reduced_chi_square": chi2 / max(1, 3 - k),
                    "aic": chi2 + 2 * k, "bic": chi2 + k * 1.1,
                    "mean_residual_kms": 1.0, "median_residual_kms": 1.0,
                    "max_abs_residual_kms": 2.0, "mean_frac_model_residual": 0.01,
                    "median_frac_model_residual": 0.01,
                    "min_radius_kpc": 1.0, "max_radius_kpc": 5.0,
                    "optimizer_status": 1, "optimizer_message": "ok",
                }
            )


def test_mond_baseline_cli(tmp_path: Path):
    repo = tmp_path
    _write_baryonic_artifacts(repo)
    cfg = {
        "baryonic_only": {
            "metrics_output_csv": "outputs/tables/ngc2403_baryonic_only_metrics.csv",
        },
        "halo_baselines": {
            "metrics_output_csv": "outputs/tables/ngc2403_halo_model_metrics.csv",
        },
        "mond_rar_baselines": {
            "enabled": True,
            "input_profile_csv": "outputs/tables/ngc2403_baryonic_only_profile.csv",
            "profiles_output_csv": "outputs/tables/ngc2403_mond_rar_profiles.csv",
            "metrics_output_csv": "outputs/tables/ngc2403_mond_rar_metrics.csv",
            "comparison_output_csv": "outputs/tables/ngc2403_model_comparison_stage4.csv",
            "report_output_md": "outputs/reports/ngc2403_mond_rar_report.md",
            "min_velocity_uncertainty_kms": 1.0,
            "acceleration_scale_m_s2": 1.2e-10,
            "g_dagger_m_s2": 1.2e-10,
            "models": {
                "rar_canonical": {"enabled": True, "parameter_count": 0},
                "mond_simple_canonical": {"enabled": True, "parameter_count": 0},
                "mond_standard_canonical": {"enabled": True, "parameter_count": 0},
            },
            "figures": {
                "rotation_curve": "outputs/figures/ngc2403_mond_rar_rotation_curve.png",
                "residuals": "outputs/figures/ngc2403_mond_rar_residuals.png",
                "comparison": "outputs/figures/ngc2403_model_comparison_stage4.png",
            },
        },
    }
    config_path = repo / "configs/ngc2403_radial.yaml"
    config_path.parent.mkdir(parents=True)
    config_path.write_text(yaml.dump(cfg), encoding="utf-8")

    outputs = run_mond_baseline(config_path, repo_root=repo)

    assert outputs["profiles_csv"].is_file()
    assert outputs["comparison_csv"].is_file()
    for key in ("rotation_curve", "residuals", "comparison"):
        assert outputs[key].stat().st_size > 100

    with outputs["profiles_csv"].open(newline="", encoding="utf-8") as fh:
        profiles = list(csv.DictReader(fh))
    assert profiles
    for col in MOND_PROFILE_COLUMNS:
        assert col in profiles[0]

    with outputs["metrics_csv"].open(newline="", encoding="utf-8") as fh:
        metrics = list(csv.DictReader(fh))
    assert len(metrics) == 3
    for row in metrics:
        assert int(row["parameter_count"]) == 0
        for col in MOND_METRICS_COLUMNS:
            assert col in row

    with outputs["comparison_csv"].open(newline="", encoding="utf-8") as fh:
        comp = list(csv.DictReader(fh))
    names = {r["model_name"] for r in comp}
    assert names == {
        "baryonic_only", "nfw", "burkert",
        "rar_canonical", "mond_simple_canonical", "mond_standard_canonical",
    }
    for col in STAGE4_COMPARISON_COLUMNS:
        assert col in comp[0]

    report = outputs["report_md"].read_text(encoding="utf-8").lower()
    assert "no τ" in report or "tau" in report or "τ-gradient" in report
    assert "no mond/rar parameter fitting" in report or "no fitting" in report
