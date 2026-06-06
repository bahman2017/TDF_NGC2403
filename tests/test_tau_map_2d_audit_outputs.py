"""Stage 6B audit report, CSV schema, and frozen manifest validation."""

import csv
import json
from pathlib import Path

import numpy as np

from src.data_ingestion.ngc2403_2d_acquire import run_verify
from src.tau_map_2d.build_audit import AUDIT_COLUMNS, validate_frozen_manifest
from src.tau_map_2d.tau_map_pipeline import run_build_map
from tests.fixtures_tau_map_2d import (
    write_mini_baryonic_profile,
    write_synthetic_map_fits,
    write_verified_input_registry,
)
from tests.test_tau_map_2d_real_build_guards import _test_config


def _run_test_build(tmp_path: Path) -> dict[str, Path]:
    ny, nx = 20, 20
    y, x = np.indices((ny, nx))
    hi = 1.0 + np.exp(-((x - 10) ** 2 + (y - 10) ** 2) / 15.0)
    ir = 0.5 + np.exp(-((x - 10) ** 2 + (y - 10) ** 2) / 25.0)
    hi_path = tmp_path / "ngc2403_hi_moment0.fits"
    ir_path = tmp_path / "ngc2403_irac_36um.fits"
    write_synthetic_map_fits(hi_path, hi, extra_header={"COMMENT": "THINGS HI moment-0"})
    write_synthetic_map_fits(ir_path, ir, extra_header={"FILTER": "IRAC 3.6"})
    ref_path = tmp_path / "ref.csv"
    write_mini_baryonic_profile(ref_path)
    reg_path = tmp_path / "reg.yaml"
    write_verified_input_registry(reg_path, hi_path=hi_path, ir_path=ir_path)
    cfg_path = _test_config(tmp_path, hi_path, ir_path, ref_path, reg_path)
    run_verify(cfg_path, repo_root=tmp_path)
    return run_build_map(cfg_path, repo_root=tmp_path)


def test_audit_csv_schema(tmp_path: Path):
    outputs = _run_test_build(tmp_path)
    audit_csv = outputs["build_audit_csv"]
    with audit_csv.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        assert reader.fieldnames == list(AUDIT_COLUMNS)
        rows = list(reader)

    components = {r["component"] for r in rows}
    for comp in (
        "hi_moment0",
        "stellar_ir_36um",
        "baryonic_source_map",
        "tau_map",
        "tau_gx_map",
        "tau_gy_map",
        "tau_radial_acceleration_map",
        "frozen_manifest",
    ):
        assert comp in components

    hi_row = next(r for r in rows if r["component"] == "hi_moment0")
    assert hi_row["galaxy_id"] == "TESTGAL"
    assert hi_row["status"] == "verified"
    assert hi_row["checksum_sha256"]


def test_frozen_manifest_required_fields(tmp_path: Path):
    outputs = _run_test_build(tmp_path)
    manifest_path = outputs["frozen_manifest_json"]
    errors = validate_frozen_manifest(manifest_path)
    assert errors == []

    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    for key in (
        "generated_at_utc",
        "input_fits_files",
        "input_checksums",
        "config_file",
        "config_checksum",
        "source_map_checksum",
        "tau_map_fits_checksum",
        "K_g_internal",
        "kappa_tau_internal",
        "mu_tau_internal",
        "source_amplitude",
        "geometry",
        "radial_comparison_file",
        "report_path",
        "audit_report_path",
        "build_audit_csv",
        "warning",
    ):
        assert key in data
    assert "lensing" in data["warning"].lower()


def test_audit_report_conservative_language(tmp_path: Path):
    outputs = _run_test_build(tmp_path)
    text = outputs["audit_report_md"].read_text(encoding="utf-8").lower()
    assert "no lensing prediction" in text
    assert "not a final tdf" in text
    assert "normalized" in text
    assert "k_tau" not in text
    assert "k_τ" not in text


def test_no_lensing_or_halo_outputs(tmp_path: Path):
    outputs = _run_test_build(tmp_path)
    for path in tmp_path.rglob("*"):
        if not path.is_file():
            continue
        name = path.name.lower()
        assert "lensing" not in name
        assert "nfw" not in name
        assert "halo" not in name
        assert "kknot" not in name
