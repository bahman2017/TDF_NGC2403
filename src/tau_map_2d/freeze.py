"""Freeze 2D τ-map manifest for downstream lensing (Stage 9)."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def write_frozen_manifest(
    path: Path,
    *,
    input_fits: dict[str, str],
    input_checksums: dict[str, str],
    config_path: Path,
    config_text: str,
    source_map_path: Path,
    tau_map_path: Path,
    K_g: float,
    kappa_tau: float,
    mu_tau: float,
    source_amplitude: float,
    geometry: dict[str, Any],
    radial_profile_path: Path,
    code_commit: str | None = None,
    report_path: Path | None = None,
    audit_report_path: Path | None = None,
    build_audit_csv: Path | None = None,
) -> dict[str, Any]:
    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "code_version_commit_if_available": code_commit or "unknown",
        "input_fits_files": input_fits,
        "input_checksums": input_checksums,
        "config_file": str(config_path),
        "config_checksum": sha256_text(config_text),
        "source_map_checksum": sha256_file(source_map_path),
        "tau_map_fits_checksum": sha256_file(tau_map_path),
        "K_g_internal": K_g,
        "kappa_tau_internal": kappa_tau,
        "mu_tau_internal": mu_tau,
        "source_amplitude": source_amplitude,
        "geometry": geometry,
        "radial_comparison_file": str(radial_profile_path),
        "report_path": str(report_path) if report_path else "",
        "audit_report_path": str(audit_report_path) if audit_report_path else "",
        "build_audit_csv": str(build_audit_csv) if build_audit_csv else "",
        "warning": (
            "No lensing prediction has been generated yet. "
            "Later lensing/deflection stages must use this frozen τ-map only; "
            "do not refit a separate lensing-only τ-field."
        ),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest
