"""Registry, inventory, and status reporting for NGC 2403 2D FITS inputs (Stage 6A)."""

from __future__ import annotations

import csv
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

VALID_STATUSES = frozenset(
    {
        "missing",
        "manual_required",
        "download_candidate",
        "downloaded",
        "staged",
        "verified",
        "rejected",
        "checksum_mismatch",
        "read_error",
        "unusable",
    }
)

INVENTORY_COLUMNS: tuple[str, ...] = (
    "component",
    "required",
    "preferred_source_name",
    "archive_name",
    "local_path",
    "exists",
    "status",
    "checksum_sha256",
    "file_size_bytes",
    "fits_readable",
    "shape",
    "wcs_available",
    "units",
    "finite_fraction",
    "min_value",
    "max_value",
    "verified_at_utc",
    "notes",
)


def resolve_path(path_str: str, repo_root: Path) -> Path:
    p = Path(path_str)
    return p if p.is_absolute() else repo_root / p


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_registry(registry_path: Path) -> dict[str, Any]:
    with registry_path.open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not data or "sources" not in data:
        raise ValueError(f"Invalid source registry: {registry_path}")
    return data


def save_registry(registry_path: Path, registry: dict[str, Any]) -> None:
    registry_path.parent.mkdir(parents=True, exist_ok=True)
    with registry_path.open("w", encoding="utf-8") as fh:
        yaml.safe_dump(registry, fh, sort_keys=False, allow_unicode=True)


def get_source(registry: dict[str, Any], component: str) -> dict[str, Any] | None:
    for src in registry["sources"]:
        if src.get("component") == component:
            return src
    return None


def update_registry_source(
    registry: dict[str, Any],
    component: str,
    **fields: Any,
) -> None:
    src = get_source(registry, component)
    if src is None:
        raise KeyError(f"Unknown component: {component}")
    src.update(fields)


def write_csv(path: Path, rows: list[dict[str, Any]], columns: tuple[str, ...]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(columns))
        writer.writeheader()
        for row in rows:
            writer.writerow({col: row.get(col, "") for col in columns})


def inventory_row_from_source(
    source: dict[str, Any],
    repo_root: Path,
    *,
    verify_result: dict[str, Any] | None = None,
) -> dict[str, Any]:
    local = resolve_path(source["expected_local_path"], repo_root)
    exists = local.is_file()
    row: dict[str, Any] = {
        "component": source.get("component", ""),
        "required": source.get("required", True),
        "preferred_source_name": source.get("preferred_source_name", ""),
        "archive_name": source.get("archive_name", ""),
        "local_path": str(local),
        "exists": exists,
        "status": source.get("status", "missing"),
        "checksum_sha256": source.get("checksum_sha256") or "",
        "file_size_bytes": source.get("file_size_bytes") or "",
        "fits_readable": False,
        "shape": "",
        "wcs_available": False,
        "units": "",
        "finite_fraction": "",
        "min_value": "",
        "max_value": "",
        "verified_at_utc": source.get("verified_at_utc") or "",
        "notes": source.get("notes", ""),
    }

    if verify_result:
        row.update(verify_result)
        return row

    if not exists:
        if row["status"] not in ("manual_required", "missing"):
            row["status"] = "missing"
        row["notes"] = (
            row["notes"]
            or f"Missing file. See manual_download_instructions in registry. "
            f"Landing page: {source.get('landing_page_url', 'see registry')}"
        )
        return row

    row["file_size_bytes"] = local.stat().st_size
    if not row["checksum_sha256"]:
        row["checksum_sha256"] = sha256_file(local)

    expected = source.get("checksum_sha256")
    if expected and expected != row["checksum_sha256"]:
        row["status"] = "checksum_mismatch"
        row["notes"] = f"Expected checksum {expected}, got {row['checksum_sha256']}"
        return row

    return row


def build_inventory(
    registry_path: Path,
    repo_root: Path,
    *,
    verify_results: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    registry = load_registry(registry_path)
    verify_results = verify_results or {}
    return [
        inventory_row_from_source(
            src,
            repo_root,
            verify_result=verify_results.get(src.get("component", "")),
        )
        for src in registry["sources"]
    ]


def sources_ready_for_build(inventory: list[dict[str, Any]], registry: dict[str, Any]) -> tuple[bool, list[str]]:
    """Production τ-map build requires verified required sources."""
    by_component = {row["component"]: row for row in inventory}
    missing: list[str] = []
    for src in registry["sources"]:
        if not src.get("required", True):
            continue
        comp = src["component"]
        row = by_component.get(comp)
        if row is None or not row.get("exists"):
            missing.append(
                f"{comp}: stage FITS at {src['expected_local_path']} "
                f"(see docs/ngc2403_2d_data_acquisition.md)"
            )
            continue
        if row.get("status") == "rejected":
            missing.append(f"{comp}: rejected — {row.get('notes', '')}")
            continue
        if row.get("status") != "verified":
            missing.append(
                f"{comp}: status={row.get('status')} (run --verify after staging). "
                f"{row.get('notes', '')}"
            )
    return (len(missing) == 0, missing)


def write_data_status_report(
    path: Path,
    *,
    inventory: list[dict[str, Any]],
    ready: bool,
    missing: list[str],
    map_built: bool = False,
    next_commands: list[str] | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    hi = next((r for r in inventory if r["component"] == "hi_moment0"), {})
    ir = next((r for r in inventory if r["component"] == "stellar_ir_36um"), {})

    def _line(comp: str, row: dict[str, Any]) -> list[str]:
        return [
            f"### {comp}",
            "",
            f"- **Exists:** {row.get('exists', False)}",
            f"- **Status:** {row.get('status', 'unknown')}",
            f"- **Path:** `{row.get('local_path', '')}`",
            f"- **Checksum (SHA-256):** {row.get('checksum_sha256') or 'n/a'}",
            f"- **File size (bytes):** {row.get('file_size_bytes') or 'n/a'}",
            f"- **FITS readable:** {row.get('fits_readable', False)}",
            f"- **Shape:** {row.get('shape') or 'n/a'}",
            f"- **WCS available:** {row.get('wcs_available', False)}",
            f"- **Units:** {row.get('units') or 'n/a'}",
            f"- **Finite fraction:** {row.get('finite_fraction') or 'n/a'}",
            f"- **Verified at (UTC):** {row.get('verified_at_utc') or 'n/a'}",
            "",
        ]

    lines = [
        "# NGC 2403 2D map data status (Stage 6A)",
        "",
        "## Summary",
        "",
        f"- HI moment-0 ready: **{hi.get('status') == 'verified'}** (status: {hi.get('status', 'unknown')})",
        f"- IRAC 3.6 µm ready: **{ir.get('status') == 'verified'}** (status: {ir.get('status', 'unknown')})",
        f"- All required sources verified: **{ready}**",
        f"- τ-map production build run: **{map_built}**",
        "",
        "## Component details",
        "",
        *_line("hi_moment0", hi),
        *_line("stellar_ir_36um", ir),
    ]

    if not ready:
        lines.extend(
            [
                "## Missing or unverified inputs",
                "",
                "Production τ-map outputs must **not** be generated until all required FITS files are **verified**.",
                "",
                "Expected paths:",
                "",
                "- `data/raw/ngc2403_2d/hi/ngc2403_hi_moment0.fits`",
                "- `data/raw/ngc2403_2d/stellar_ir/ngc2403_irac_36um.fits`",
                "",
                "See `docs/ngc2403_2d_data_acquisition.md` for manual download steps.",
                "",
            ]
        )
        for msg in missing:
            lines.append(f"- {msg}")
        lines.append("")
    else:
        lines.append("All required FITS inputs are verified. Proceed with `--build-map`.")
        lines.append("")

    cmds = next_commands or [
        "python -m src.data_ingestion.ngc2403_2d_acquire --config configs/ngc2403_tau_map_2d.yaml --check",
        "python -m src.data_ingestion.ngc2403_2d_acquire --config configs/ngc2403_tau_map_2d.yaml --verify",
        "python -m src.tau_map_2d --config configs/ngc2403_tau_map_2d.yaml --build-map",
    ]
    lines.extend(["## Next commands", ""])
    for cmd in cmds:
        lines.append(f"```bash\n{cmd}\n```")
        lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
