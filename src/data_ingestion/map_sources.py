"""Source registry and availability checks for NGC 2403 2D map inputs."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import yaml

INVENTORY_COLUMNS: tuple[str, ...] = (
    "component",
    "local_path",
    "exists",
    "checksum_sha256",
    "shape",
    "pixel_scale",
    "wcs_available",
    "units",
    "beam_info_if_available",
    "min_value",
    "max_value",
    "finite_fraction",
    "status",
    "notes",
)


def load_registry(registry_path: Path) -> dict[str, Any]:
    with registry_path.open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not data or "sources" not in data:
        raise ValueError(f"Invalid source registry: {registry_path}")
    return data


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_path(path_str: str, repo_root: Path) -> Path:
    p = Path(path_str)
    return p if p.is_absolute() else repo_root / p


def update_source_status(source: dict[str, Any], repo_root: Path) -> dict[str, Any]:
    """Return inventory row fields for one registry source."""
    local = resolve_path(source["expected_local_path"], repo_root)
    exists = local.is_file()
    row: dict[str, Any] = {
        "component": source.get("component", ""),
        "local_path": str(local),
        "exists": exists,
        "checksum_sha256": "",
        "shape": "",
        "pixel_scale": "",
        "wcs_available": False,
        "units": "",
        "beam_info_if_available": "",
        "min_value": "",
        "max_value": "",
        "finite_fraction": "",
        "status": "missing",
        "notes": source.get("notes", ""),
    }
    if not exists:
        row["notes"] = (
            f"Missing required file. Download from: {source.get('source_url_or_landing_page', 'see registry')}. "
            f"Place at: {source.get('expected_local_path', local)}"
        )
        return row

    row["checksum_sha256"] = sha256_file(local)
    expected = source.get("checksum_sha256")
    if expected and expected != row["checksum_sha256"]:
        row["status"] = "checksum_mismatch"
        row["notes"] = f"Expected checksum {expected}, got {row['checksum_sha256']}"
        return row

    try:
        from src.data_ingestion.fits_maps import inspect_fits_map

        meta = inspect_fits_map(local)
        row.update(meta)
        row["status"] = "verified" if meta.get("finite_fraction", 0) > 0 else "unusable"
    except Exception as exc:  # noqa: BLE001 — surface FITS read errors in inventory
        row["status"] = "read_error"
        row["notes"] = str(exc)
    return row


def build_source_inventory(registry_path: Path, repo_root: Path) -> list[dict[str, Any]]:
    registry = load_registry(registry_path)
    return [update_source_status(src, repo_root) for src in registry["sources"]]


def required_sources_ready(inventory: list[dict[str, Any]], registry: dict[str, Any]) -> tuple[bool, list[str]]:
    """Return (ready, missing_messages)."""
    by_component = {row["component"]: row for row in inventory}
    missing: list[str] = []
    for src in registry["sources"]:
        if not src.get("required", True):
            continue
        comp = src["component"]
        row = by_component.get(comp)
        if row is None or not row.get("exists"):
            missing.append(
                f"{comp}: place FITS at {src['expected_local_path']} "
                f"(source: {src.get('source_url_or_landing_page', 'see registry')})"
            )
            continue
        if row.get("status") not in ("verified", "staged", "downloaded"):
            missing.append(f"{comp}: status={row.get('status')} — {row.get('notes', '')}")
    return (len(missing) == 0, missing)
