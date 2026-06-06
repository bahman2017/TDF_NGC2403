"""Provenance tracking: checksums, metadata, and ingestion manifests."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, sort_keys=True)
        fh.write("\n")


def build_metadata(
    *,
    galaxy_id: str,
    source_catalog: str,
    source_urls: list[str],
    citation_text: str,
    rows: list[dict[str, Any]],
    distance_mpc: float,
    ml_disk: float,
    ml_bulge: float,
) -> dict[str, Any]:
    radii = [float(r["radius_kpc"]) for r in rows]
    return {
        "galaxy_id": galaxy_id,
        "source_catalog": source_catalog,
        "source_urls": source_urls,
        "citation_text": citation_text,
        "ingestion_date_utc": utc_now_iso(),
        "number_of_rows": len(rows),
        "min_radius_kpc": min(radii) if radii else None,
        "max_radius_kpc": max(radii) if radii else None,
        "distance_mpc": distance_mpc,
        "default_stellar_ml_disk": ml_disk,
        "default_stellar_ml_bulge": ml_bulge,
        "notes": {
            "vgas_helium_factor": (
                "SPARC Vgas includes a factor 1.33 for cosmological helium."
            ),
            "vdisk_vbul_convention": (
                "Vdisk and Vbul are tabulated for stellar M/L = 1 at 3.6 microns. "
                "Processed v_bar uses M/L = 0.5 for disk and bulge via squared scaling."
            ),
            "velocity_sign_convention": (
                "Raw SPARC velocity columns preserve sign; baryonic speed uses "
                "squared contributions only."
            ),
            "acceleration_units": (
                "Accelerations are in km^2/s^2/kpc (a = v^2/r); not converted to SI."
            ),
        },
    }


def build_manifest(
    *,
    raw_files: list[Path],
    processed_csv: Path,
    code_entrypoint: str,
    config_file: str,
    generated_outputs: list[str],
    warnings: list[str],
    validation_status: str,
) -> dict[str, Any]:
    raw_entries = []
    for p in raw_files:
        entry: dict[str, Any] = {"path": str(p)}
        if p.is_file():
            entry["sha256"] = sha256_file(p)
        raw_entries.append(entry)

    processed_sha = sha256_file(processed_csv) if processed_csv.is_file() else None

    return {
        "ingestion_date_utc": utc_now_iso(),
        "raw_files": raw_entries,
        "processed_csv_sha256": processed_sha,
        "code_entrypoint": code_entrypoint,
        "config_file": config_file,
        "generated_outputs": generated_outputs,
        "warnings": warnings,
        "validation_status": validation_status,
    }
