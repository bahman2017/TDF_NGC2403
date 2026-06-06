"""Tests for Stage 3 model comparison table."""

import csv
from pathlib import Path

import yaml

from src.models.halo_baselines import COMPARISON_COLUMNS, build_comparison_table, run_halo_baselines


def test_comparison_includes_all_models_and_deltas(tmp_path: Path):
    baryonic = {
        "galaxy_id": "NGC2403",
        "model_name": "baryonic_only",
        "ml_disk": "0.5",
        "ml_bulge": "0.5",
        "rmse_kms": "50.0",
        "mae_kms": "50.0",
        "chi_square": "100.0",
        "reduced_chi_square": "100.0",
        "aic": "100.0",
        "bic": "100.0",
        "parameter_count": "0",
    }
    halo_rows = [
        {
            "galaxy_id": "NGC2403",
            "model_name": "nfw",
            "ml_disk": 0.5,
            "ml_bulge": 0.5,
            "rmse_kms": 10.0,
            "mae_kms": 8.0,
            "chi_square": 20.0,
            "reduced_chi_square": 0.3,
            "aic": 24.0,
            "bic": 28.0,
            "parameter_count": 2,
            "param_v_scale_kms": 100.0,
            "param_r_scale_kpc": 5.0,
        },
        {
            "galaxy_id": "NGC2403",
            "model_name": "burkert",
            "ml_disk": 0.5,
            "ml_bulge": 0.5,
            "rmse_kms": 12.0,
            "mae_kms": 9.0,
            "chi_square": 25.0,
            "reduced_chi_square": 0.4,
            "aic": 29.0,
            "bic": 33.0,
            "parameter_count": 2,
            "param_v_scale_kms": 90.0,
            "param_r_scale_kpc": 6.0,
        },
    ]
    rows = build_comparison_table(baryonic, halo_rows)
    assert len(rows) == 3
    names = {r["model_name"] for r in rows}
    assert names == {"baryonic_only", "nfw", "burkert"}
    assert rows[0]["parameter_count"] == 0
    assert all(r["parameter_count"] == 2 for r in rows[1:])
    best_aic = min(float(r["aic"]) for r in rows)
    assert all(float(r["delta_aic_vs_best"]) >= 0 for r in rows)
    assert any(float(r["delta_aic_vs_best"]) == 0 for r in rows)
    assert float(rows[1]["delta_aic_vs_best"]) == 24.0 - best_aic
