"""Tests for Stage 5 τ radial reconstruction pipeline and CLI."""

from __future__ import annotations

import csv
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from src.tau_reconstruction.radial_reconstruction import (
    build_tau_gradient_profile,
    compute_reconstruction_metrics,
    run_tau_reconstruction,
)
from src.tau_reconstruction.tau_gradient import METRICS_COLUMNS, MODEL_NAME, PROFILE_COLUMNS

REPO_ROOT = Path(__file__).resolve().parents[1]


def _mini_baryonic_rows() -> list[dict[str, str]]:
    return [
        {
            "galaxy_id": "TESTGAL",
            "radius_kpc": "1.0",
            "v_obs_kms": "100.0",
            "v_obs_err_kms": "5.0",
            "v_bar_kms": "60.0",
            "a_obs_kms2_per_kpc": "10000.0",
            "a_bar_kms2_per_kpc": "3600.0",
            "a_miss_kms2_per_kpc": "6400.0",
            "ml_disk": "0.5",
            "ml_bulge": "0.5",
            "source": "test fixture",
        },
        {
            "galaxy_id": "TESTGAL",
            "radius_kpc": "2.0",
            "v_obs_kms": "110.0",
            "v_obs_err_kms": "5.0",
            "v_bar_kms": "70.0",
            "a_obs_kms2_per_kpc": "6050.0",
            "a_bar_kms2_per_kpc": "2450.0",
            "a_miss_kms2_per_kpc": "3600.0",
            "ml_disk": "0.5",
            "ml_bulge": "0.5",
            "source": "test fixture",
        },
        {
            "galaxy_id": "TESTGAL",
            "radius_kpc": "3.0",
            "v_obs_kms": "120.0",
            "v_obs_err_kms": "5.0",
            "v_bar_kms": "80.0",
            "a_obs_kms2_per_kpc": "4800.0",
            "a_bar_kms2_per_kpc": "2133.3333333333335",
            "a_miss_kms2_per_kpc": "2666.6666666666665",
            "ml_disk": "0.5",
            "ml_bulge": "0.5",
            "source": "test fixture",
        },
    ]


def test_profile_csv_schema():
    profile = build_tau_gradient_profile(
        _mini_baryonic_rows(), K_g_internal=1.0, gauge_choice="tau_rmin_equals_zero"
    )
    assert len(profile) == 3
    for col in PROFILE_COLUMNS:
        assert col in profile[0]


def test_metrics_csv_schema():
    profile = build_tau_gradient_profile(
        _mini_baryonic_rows(), K_g_internal=1.0, gauge_choice="tau_rmin_equals_zero"
    )
    metrics = compute_reconstruction_metrics(profile, K_g_internal=1.0)
    for col in METRICS_COLUMNS:
        assert col in metrics
    assert metrics["model_name"] == MODEL_NAME
    assert metrics["stage"] == 5


def test_reconstruction_rmse_near_zero_on_deterministic_data():
    profile = build_tau_gradient_profile(
        _mini_baryonic_rows(), K_g_internal=1.0, gauge_choice="tau_rmin_equals_zero"
    )
    metrics = compute_reconstruction_metrics(profile, K_g_internal=1.0)
    assert metrics["reconstruction_rmse_kms"] == pytest.approx(0.0, abs=1e-9)
    assert metrics["n_valid_velocity_reconstruction_points"] == 3


def test_cli_with_temp_csv(tmp_path: Path):
    input_csv = tmp_path / "baryonic.csv"
    with input_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(_mini_baryonic_rows()[0].keys()))
        writer.writeheader()
        writer.writerows(_mini_baryonic_rows())

    cfg = {
        "tau_reconstruction": {
            "enabled": True,
            "input_profile_csv": str(input_csv),
            "gradient_profile_output_csv": str(tmp_path / "tau_profile.csv"),
            "metrics_output_csv": str(tmp_path / "tau_metrics.csv"),
            "report_output_md": str(tmp_path / "tau_report.md"),
            "K_g_internal": 1.0,
            "gauge_choice": "tau_rmin_equals_zero",
            "integration_method": "cumulative_trapezoid",
            "smoothing_enabled": False,
            "regularization_enabled": False,
            "figures": {
                "tau_gradient": str(tmp_path / "tau_grad.png"),
                "tau_profile_raw": str(tmp_path / "tau_prof.png"),
                "rotation_check": str(tmp_path / "rot.png"),
                "missing_acceleration_check": str(tmp_path / "acc.png"),
            },
        }
    }
    cfg_path = tmp_path / "test.yaml"
    cfg_path.write_text(yaml.dump(cfg), encoding="utf-8")

    outputs = run_tau_reconstruction(cfg_path, repo_root=tmp_path)
    assert outputs["profile_csv"].is_file()
    assert outputs["metrics_csv"].is_file()
    assert outputs["report_md"].is_file()
    for key in ("tau_gradient", "tau_profile_raw", "rotation_check", "missing_acceleration_check"):
        assert outputs[key].stat().st_size > 100

    report = outputs["report_md"].read_text(encoding="utf-8").lower()
    assert "no smoothing" in report
    assert "no 2d" in report or "2d τ-map" in report
    assert "no lensing" in report
    assert "not a final tdf claim" in report or "not support a final tdf claim" in report


def test_cli_module_entry(tmp_path: Path):
    input_csv = tmp_path / "baryonic.csv"
    with input_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(_mini_baryonic_rows()[0].keys()))
        writer.writeheader()
        writer.writerows(_mini_baryonic_rows())

    cfg = {
        "tau_reconstruction": {
            "enabled": True,
            "input_profile_csv": str(input_csv),
            "gradient_profile_output_csv": str(tmp_path / "tau_profile.csv"),
            "metrics_output_csv": str(tmp_path / "tau_metrics.csv"),
            "report_output_md": str(tmp_path / "tau_report.md"),
            "K_g_internal": 1.0,
            "gauge_choice": "tau_rmin_equals_zero",
            "integration_method": "cumulative_trapezoid",
            "smoothing_enabled": False,
            "regularization_enabled": False,
            "figures": {
                "tau_gradient": str(tmp_path / "tau_grad.png"),
                "tau_profile_raw": str(tmp_path / "tau_prof.png"),
                "rotation_check": str(tmp_path / "rot.png"),
                "missing_acceleration_check": str(tmp_path / "acc.png"),
            },
        }
    }
    cfg_path = tmp_path / "test.yaml"
    cfg_path.write_text(yaml.dump(cfg), encoding="utf-8")

    result = subprocess.run(
        [sys.executable, "-m", "src.tau_reconstruction", "--config", str(cfg_path)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def test_missing_input_shows_baryonic_command(tmp_path: Path):
    cfg = {
        "tau_reconstruction": {
            "enabled": True,
            "input_profile_csv": str(tmp_path / "missing.csv"),
            "gradient_profile_output_csv": str(tmp_path / "out.csv"),
            "metrics_output_csv": str(tmp_path / "m.csv"),
            "report_output_md": str(tmp_path / "r.md"),
            "K_g_internal": 1.0,
            "figures": {
                "tau_gradient": str(tmp_path / "g.png"),
                "tau_profile_raw": str(tmp_path / "p.png"),
                "rotation_check": str(tmp_path / "c.png"),
                "missing_acceleration_check": str(tmp_path / "a.png"),
            },
        }
    }
    cfg_path = tmp_path / "test.yaml"
    cfg_path.write_text(yaml.dump(cfg), encoding="utf-8")

    with pytest.raises(FileNotFoundError, match="src.models"):
        run_tau_reconstruction(cfg_path, repo_root=tmp_path)
