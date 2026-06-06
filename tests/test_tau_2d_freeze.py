"""Tests for frozen τ-map manifest."""

import json
from pathlib import Path

from src.tau_map_2d.freeze import write_frozen_manifest


def test_frozen_manifest_checksums(tmp_path: Path):
    cfg = tmp_path / "cfg.yaml"
    cfg.write_text("test: true\n", encoding="utf-8")
    src = tmp_path / "src.fits"
    tau = tmp_path / "tau.fits"
    src.write_bytes(b"source")
    tau.write_bytes(b"tau")
    manifest_path = tmp_path / "manifest.json"
    manifest = write_frozen_manifest(
        manifest_path,
        input_fits={"hi": str(src)},
        input_checksums={"hi": "abc"},
        config_path=cfg,
        config_text=cfg.read_text(),
        source_map_path=src,
        tau_map_path=tau,
        K_g=1.0,
        kappa_tau=1.0,
        mu_tau=0.05,
        source_amplitude=2.0,
        geometry={"pixel_scale_kpc": 0.05},
        radial_profile_path=tmp_path / "rad.csv",
    )
    assert "lensing" in manifest["warning"].lower()
    loaded = json.loads(manifest_path.read_text())
    assert loaded["K_g_internal"] == 1.0
    assert loaded["source_amplitude"] == 2.0
