"""Source registry and availability checks for NGC 2403 2D map inputs.

Legacy wrapper — Stage 6A logic lives in ngc2403_2d_manifest / ngc2403_2d_acquire.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from src.data_ingestion.ngc2403_2d_manifest import (
    INVENTORY_COLUMNS,
    build_inventory as build_source_inventory,
    load_registry,
    resolve_path,
    sha256_file,
    sources_ready_for_build as required_sources_ready,
)

__all__ = [
    "INVENTORY_COLUMNS",
    "load_registry",
    "sha256_file",
    "resolve_path",
    "build_source_inventory",
    "required_sources_ready",
    "update_source_status",
]


def update_source_status(source: dict[str, Any], repo_root: Path) -> dict[str, Any]:
    """Backward-compatible single-source inventory row."""
    from src.data_ingestion.ngc2403_2d_manifest import inventory_row_from_source

    return inventory_row_from_source(source, repo_root)
