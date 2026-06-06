"""Tests for NGC 2403 2D manifest utilities."""

from pathlib import Path

import yaml

from src.data_ingestion.ngc2403_2d_manifest import (
    INVENTORY_COLUMNS,
    load_registry,
    sources_ready_for_build,
    write_data_status_report,
)


def test_registry_has_extended_fields():
    reg_path = Path(__file__).resolve().parents[1] / "data/raw/ngc2403_2d/manifest/ngc2403_2d_source_registry.yaml"
    reg = load_registry(reg_path)
    for src in reg["sources"]:
        assert "manual_download_instructions" in src
        assert "archive_name" in src
        assert "expected_band_or_product" in src


def test_ready_requires_verified(tmp_path: Path):
    reg = {
        "sources": [
            {"component": "hi_moment0", "required": True, "expected_local_path": "a.fits"},
        ]
    }
    inventory = [
        {"component": "hi_moment0", "exists": True, "status": "downloaded", "notes": ""},
    ]
    ready, missing = sources_ready_for_build(inventory, reg)
    assert not ready

    inventory[0]["status"] = "verified"
    ready, missing = sources_ready_for_build(inventory, reg)
    assert ready


def test_status_report_written(tmp_path: Path):
    out = tmp_path / "status.md"
    write_data_status_report(
        out,
        inventory=[
            {
                "component": "hi_moment0",
                "exists": False,
                "status": "manual_required",
                "local_path": "/tmp/hi.fits",
            },
            {
                "component": "stellar_ir_36um",
                "exists": False,
                "status": "manual_required",
                "local_path": "/tmp/ir.fits",
            },
        ],
        ready=False,
        missing=["hi missing"],
    )
    text = out.read_text(encoding="utf-8")
    assert "Stage 6A" in text
    assert "hi_moment0" in text
