"""Tests for NGC 2403 2D data acquisition CLI."""

import subprocess
import sys
from pathlib import Path

import yaml

from src.data_ingestion.ngc2403_2d_acquire import run_check, run_download, run_verify
from tests.test_ngc2403_2d_verify import _write_fits

REPO_ROOT = Path(__file__).resolve().parents[1]


def _mini_config(tmp_path: Path, reg_path: Path) -> Path:
    cfg = {
        "inputs": {"source_registry": str(reg_path)},
        "outputs": {
            "source_inventory_csv": str(tmp_path / "inv.csv"),
            "data_status_report_md": str(tmp_path / "status.md"),
        },
    }
    p = tmp_path / "cfg.yaml"
    p.write_text(yaml.dump(cfg), encoding="utf-8")
    return p


def test_check_no_network(tmp_path: Path):
    reg = {
        "sources": [
            {
                "component": "hi_moment0",
                "required": True,
                "expected_local_path": str(tmp_path / "missing_hi.fits"),
                "status": "missing",
                "preferred_source_name": "test",
                "archive_name": "test",
                "notes": "",
            }
        ]
    }
    reg_path = tmp_path / "reg.yaml"
    reg_path.write_text(yaml.dump(reg), encoding="utf-8")
    cfg = _mini_config(tmp_path, reg_path)
    result = run_check(cfg, repo_root=tmp_path)
    assert result["inventory_csv"].is_file()
    assert result["data_status_md"].is_file()
    assert not result["ready"]


def test_download_manual_without_url(tmp_path: Path):
    reg = {
        "sources": [
            {
                "component": "hi_moment0",
                "required": True,
                "expected_local_path": str(tmp_path / "hi.fits"),
                "candidate_download_url": None,
                "manual_download_instructions": "Download manually",
                "status": "manual_required",
            }
        ]
    }
    reg_path = tmp_path / "reg.yaml"
    reg_path.write_text(yaml.dump(reg), encoding="utf-8")
    cfg = _mini_config(tmp_path, reg_path)
    result = run_download(cfg, repo_root=tmp_path, strict=False)
    assert result["download_attempted"] == 0
    assert "hi_moment0" in result["manual_required"]


def test_verify_staged_hi(tmp_path: Path):
    hi = tmp_path / "ngc2403_hi_moment0.fits"
    _write_fits(hi, __import__("numpy").ones((10, 10)), {"COMMENT": "THINGS HI moment-0"})
    ir = tmp_path / "ngc2403_irac_36um.fits"
    _write_fits(ir, __import__("numpy").ones((10, 10)), {"FILTER": "IRAC 3.6"})
    reg = {
        "sources": [
            {
                "component": "hi_moment0",
                "required": True,
                "expected_local_path": str(hi),
                "expected_band_or_product": "HI moment-0",
                "status": "staged",
            },
            {
                "component": "stellar_ir_36um",
                "required": True,
                "expected_local_path": str(ir),
                "expected_band_or_product": "IRAC 3.6",
                "status": "staged",
            },
        ]
    }
    reg_path = tmp_path / "reg.yaml"
    reg_path.write_text(yaml.dump(reg), encoding="utf-8")
    cfg = _mini_config(tmp_path, reg_path)
    result = run_verify(cfg, repo_root=tmp_path)
    assert result["ready"]


def test_stage_script_check(tmp_path: Path):
    reg_path = REPO_ROOT / "data/raw/ngc2403_2d/manifest/ngc2403_2d_source_registry.yaml"
    cfg = REPO_ROOT / "configs/ngc2403_tau_map_2d.yaml"
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts/stage_ngc2403_2d_data.py"), "--config", str(cfg), "--check"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
