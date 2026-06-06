"""Integration tests for 2D τ-map pipeline."""

from pathlib import Path

import numpy as np
import pytest
import yaml

from src.tau_map_2d.tau_map_pipeline import run_build_map, run_check_data
from tests.fixtures_tau_map_2d import write_mini_baryonic_profile, write_synthetic_map_fits

REPO_ROOT = Path(__file__).resolve().parents[1]


def _write_test_config(tmp_path: Path, hi: Path, ir: Path, ref: Path) -> Path:
    cfg = {
        "galaxy": {"id": "TESTGAL", "distance_mpc": 3.16, "inclination_deg": 62.0},
        "geometry": {"pixel_scale_kpc": 0.2, "position_angle_deg": 0.0, "geometry_source": "test"},
        "inputs": {
            "hi_moment0_fits": str(hi),
            "stellar_ir_36um_fits": str(ir),
            "radial_reference_csv": str(ref),
        },
        "source_map": {
            "hi_weight": 1.0,
            "stellar_weight": 1.0,
            "source_amplitude_mode": "calibrate_single_scalar_to_radial_a_miss",
        },
        "tau_field": {"K_g_internal": 1.0, "kappa_tau_internal": 1.0, "mu_tau_internal": 0.05},
        "outputs": {
            "source_inventory_csv": str(tmp_path / "inv.csv"),
            "data_status_report_md": str(tmp_path / "status.md"),
            "radial_profile_csv": str(tmp_path / "rad.csv"),
            "metrics_csv": str(tmp_path / "metrics.csv"),
            "report_md": str(tmp_path / "report.md"),
            "maps": {
                "source_map_fits": str(tmp_path / "src.fits"),
                "tau_map_fits": str(tmp_path / "tau.fits"),
                "tau_gx_fits": str(tmp_path / "gx.fits"),
                "tau_gy_fits": str(tmp_path / "gy.fits"),
                "tau_radial_accel_fits": str(tmp_path / "ar.fits"),
                "frozen_manifest_json": str(tmp_path / "manifest.json"),
            },
            "figures": {
                "source_map_png": str(tmp_path / "src.png"),
                "tau_map_png": str(tmp_path / "tau.png"),
                "gradient_map_png": str(tmp_path / "grad.png"),
                "radial_rotation_check_png": str(tmp_path / "rot.png"),
                "radial_residuals_png": str(tmp_path / "res.png"),
            },
        },
    }
    cfg_path = tmp_path / "cfg.yaml"
    cfg_path.write_text(yaml.dump(cfg), encoding="utf-8")
    return cfg_path


def test_production_refuses_without_real_inputs(tmp_path: Path):
    cfg_path = REPO_ROOT / "configs/ngc2403_tau_map_2d.yaml"
    result = run_check_data(cfg_path, repo_root=REPO_ROOT)
    assert result["ready"] is False
    assert result["data_status_md"].is_file()
    with pytest.raises(FileNotFoundError):
        run_build_map(cfg_path, repo_root=REPO_ROOT)


def test_build_map_with_synthetic_fits(tmp_path: Path):
    ny, nx = 24, 24
    y, x = np.indices((ny, nx))
    hi = 1.0 + np.exp(-((x - 12) ** 2 + (y - 12) ** 2) / 20.0)
    ir = 0.5 + np.exp(-((x - 12) ** 2 + (y - 12) ** 2) / 30.0)
    hi_path = tmp_path / "hi.fits"
    ir_path = tmp_path / "ir.fits"
    write_synthetic_map_fits(hi_path, hi)
    write_synthetic_map_fits(ir_path, ir)
    ref_path = tmp_path / "ref.csv"
    write_mini_baryonic_profile(ref_path)

    reg_dir = tmp_path / "manifest"
    reg_dir.mkdir()
    reg = {
        "sources": [
            {"component": "hi_moment0", "expected_local_path": str(hi_path), "required": True, "notes": ""},
            {"component": "stellar_ir_36um", "expected_local_path": str(ir_path), "required": True, "notes": ""},
        ]
    }
    (reg_dir / "reg.yaml").write_text(yaml.dump(reg), encoding="utf-8")

    cfg_path = _write_test_config(tmp_path, hi_path, ir_path, ref_path)
    dest_reg = tmp_path / "data/raw/ngc2403_2d/manifest/ngc2403_2d_source_registry.yaml"
    dest_reg.parent.mkdir(parents=True)
    dest_reg.write_text(yaml.dump(reg), encoding="utf-8")

    outputs = run_build_map(cfg_path, repo_root=tmp_path)
    assert outputs["tau_map_fits"].is_file()
    assert outputs["frozen_manifest_json"].is_file()
    report = outputs["report_md"].read_text(encoding="utf-8").lower()
    assert "no lensing" in report
    assert "not a final tdf claim" in report
