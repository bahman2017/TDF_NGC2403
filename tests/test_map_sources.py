"""Tests for 2D map source registry."""

from pathlib import Path

import yaml

from src.data_ingestion.map_sources import build_source_inventory, load_registry, required_sources_ready

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_source_registry_parsing():
    reg_path = REPO_ROOT / "data/raw/ngc2403_2d/manifest/ngc2403_2d_source_registry.yaml"
    reg = load_registry(reg_path)
    assert len(reg["sources"]) >= 2
    comps = {s["component"] for s in reg["sources"]}
    assert "hi_moment0" in comps
    assert "stellar_ir_36um" in comps


def test_missing_fits_inventory(tmp_path: Path):
    reg = {
        "sources": [
            {
                "component": "hi_moment0",
                "expected_local_path": str(tmp_path / "missing.fits"),
                "required": True,
                "source_url_or_landing_page": "http://example.com",
                "notes": "",
            }
        ]
    }
    reg_path = tmp_path / "reg.yaml"
    reg_path.write_text(yaml.dump(reg), encoding="utf-8")
    inv = build_source_inventory(reg_path, tmp_path)
    assert inv[0]["exists"] is False
    assert inv[0]["status"] in ("missing", "manual_required")
    ready, missing = required_sources_ready(inv, reg)
    assert not ready
    assert missing
