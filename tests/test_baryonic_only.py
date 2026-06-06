"""Tests for baryonic-only baseline (Stage 2, no network)."""

import csv
from pathlib import Path

import pytest
import yaml

from src.data_ingestion.schemas import compute_accelerations, compute_v_bar_ml05
from src.models.baryonic_only import (
    PROFILE_COLUMNS,
    build_baryonic_profile,
    build_baryonic_profile_row,
    run_baryonic_only,
)
from src.validation.metrics import METRICS_COLUMNS

SAMPLE_INPUT_ROWS = [
    {
        "galaxy_id": "NGC2403",
        "distance_mpc": "3.16",
        "radius_kpc": "1.0",
        "v_obs_kms": "100.0",
        "v_obs_err_kms": "5.0",
        "v_gas_kms": "30.0",
        "v_disk_ml1_kms": "80.0",
        "v_bulge_ml1_kms": "0.0",
        "sb_disk_lsun_pc2": "100.0",
        "sb_bulge_lsun_pc2": "0.0",
        "v_bar_ml05_kms": "60.0",
        "a_obs_kms2_per_kpc": "10000.0",
        "a_bar_ml05_kms2_per_kpc": "3600.0",
        "a_miss_ml05_kms2_per_kpc": "6400.0",
        "source": "test",
    },
    {
        "galaxy_id": "NGC2403",
        "distance_mpc": "3.16",
        "radius_kpc": "2.0",
        "v_obs_kms": "110.0",
        "v_obs_err_kms": "0.0",
        "v_gas_kms": "40.0",
        "v_disk_ml1_kms": "90.0",
        "v_bulge_ml1_kms": "0.0",
        "sb_disk_lsun_pc2": "50.0",
        "sb_bulge_lsun_pc2": "0.0",
        "v_bar_ml05_kms": "70.0",
        "a_obs_kms2_per_kpc": "6050.0",
        "a_bar_ml05_kms2_per_kpc": "2450.0",
        "a_miss_ml05_kms2_per_kpc": "3600.0",
        "source": "test",
    },
]


def test_v_bar_formula():
    v = compute_v_bar_ml05(30.0, 80.0, 0.0, ml_disk=0.5, ml_bulge=0.5)
    expected = (30**2 + 0.5 * 80**2) ** 0.5
    assert v == pytest.approx(expected)


def test_acceleration_formula():
    v_bar = compute_v_bar_ml05(30.0, 80.0, 0.0, ml_disk=0.5, ml_bulge=0.5)
    a_obs, a_bar, a_miss = compute_accelerations(1.0, 100.0, v_bar)
    assert a_obs == pytest.approx(10000.0)
    assert a_bar == pytest.approx(v_bar**2)
    assert a_miss == pytest.approx(a_obs - a_bar)


def test_residual_formula():
    row = build_baryonic_profile_row(
        SAMPLE_INPUT_ROWS[0],
        ml_disk=0.5,
        ml_bulge=0.5,
        min_velocity_uncertainty_kms=1.0,
    )
    assert row["v_residual_kms"] == pytest.approx(
        float(SAMPLE_INPUT_ROWS[0]["v_obs_kms"]) - float(row["v_bar_kms"])
    )
    assert row["v_residual_norm"] == pytest.approx(row["v_residual_kms"] / 5.0)


def test_zero_uncertainty_uses_floor():
    row = build_baryonic_profile_row(
        SAMPLE_INPUT_ROWS[1],
        ml_disk=0.5,
        ml_bulge=0.5,
        min_velocity_uncertainty_kms=2.0,
    )
    assert row["v_residual_norm"] == pytest.approx(float(row["v_residual_kms"]) / 2.0)


def test_invalid_radius_raises():
    bad = dict(SAMPLE_INPUT_ROWS[0])
    bad["radius_kpc"] = "0.0"
    with pytest.raises(ValueError, match="radius"):
        build_baryonic_profile_row(
            bad, ml_disk=0.5, ml_bulge=0.5, min_velocity_uncertainty_kms=1.0
        )


def test_profile_schema():
    profile = build_baryonic_profile(
        SAMPLE_INPUT_ROWS, ml_disk=0.5, ml_bulge=0.5, min_velocity_uncertainty_kms=1.0
    )
    assert len(profile) == 2
    for row in profile:
        assert list(row.keys()) == list(PROFILE_COLUMNS)


def test_cli_on_temp_csv(tmp_path: Path):
    repo = tmp_path
    input_csv = repo / "data/processed/ngc2403_radial.csv"
    input_csv.parent.mkdir(parents=True)
    with input_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(SAMPLE_INPUT_ROWS[0].keys()))
        writer.writeheader()
        writer.writerows(SAMPLE_INPUT_ROWS)

    cfg = {
        "galaxy": {"name": "NGC2403"},
        "baryonic_only": {
            "enabled": True,
            "ml_disk": 0.5,
            "ml_bulge": 0.5,
            "parameter_count": 0,
            "min_velocity_uncertainty_kms": 1.0,
            "input_csv": "data/processed/ngc2403_radial.csv",
            "profile_output_csv": "outputs/tables/ngc2403_baryonic_only_profile.csv",
            "metrics_output_csv": "outputs/tables/ngc2403_baryonic_only_metrics.csv",
            "report_output_md": "outputs/reports/ngc2403_baryonic_only_report.md",
            "figures": {
                "rotation_curve": "outputs/figures/ngc2403_baryonic_rotation_curve.png",
                "residuals": "outputs/figures/ngc2403_baryonic_residuals.png",
                "missing_acceleration": "outputs/figures/ngc2403_missing_acceleration.png",
            },
        },
    }
    config_path = repo / "configs/ngc2403_radial.yaml"
    config_path.parent.mkdir(parents=True)
    config_path.write_text(yaml.dump(cfg), encoding="utf-8")

    outputs = run_baryonic_only(config_path, repo_root=repo)

    assert outputs["profile_csv"].is_file()
    assert outputs["metrics_csv"].is_file()
    assert outputs["report_md"].is_file()
    for key in ("rotation_curve", "residuals", "missing_acceleration"):
        assert outputs[key].is_file()
        assert outputs[key].stat().st_size > 0

    report = outputs["report_md"].read_text(encoding="utf-8")
    assert "no halo" in report.lower() or "no halo, mond/rar" in report.lower()
    assert "not fitted" in report.lower() or "fixed" in report.lower()

    with outputs["metrics_csv"].open(newline="", encoding="utf-8") as fh:
        metrics_rows = list(csv.DictReader(fh))
    assert len(metrics_rows) == 1
    for col in METRICS_COLUMNS:
        assert col in metrics_rows[0]
