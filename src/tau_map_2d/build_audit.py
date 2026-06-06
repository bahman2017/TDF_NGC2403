"""Stage 6B build audit report and CSV for real NGC 2403 2D τ-map."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.data_ingestion.fits_maps import inspect_fits_map, read_fits_map
from src.data_ingestion.map_sources import sha256_file

AUDIT_COLUMNS: tuple[str, ...] = (
    "galaxy_id",
    "component",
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
    "notes",
)


def _fits_product_row(
    galaxy_id: str,
    component: str,
    path: Path,
    *,
    status: str = "generated",
    notes: str = "",
) -> dict[str, Any]:
    row: dict[str, Any] = {
        "galaxy_id": galaxy_id,
        "component": component,
        "local_path": str(path),
        "exists": path.is_file(),
        "status": status,
        "checksum_sha256": "",
        "file_size_bytes": "",
        "fits_readable": False,
        "shape": "",
        "wcs_available": False,
        "units": "",
        "finite_fraction": "",
        "min_value": "",
        "max_value": "",
        "notes": notes,
    }
    if not path.is_file():
        row["status"] = "missing"
        row["notes"] = notes or "Expected output not found"
        return row

    row["file_size_bytes"] = path.stat().st_size
    row["checksum_sha256"] = sha256_file(path)

    if path.suffix.lower() == ".json":
        row["fits_readable"] = False
        row["shape"] = "json"
        row["notes"] = notes or "Frozen manifest JSON"
        return row

    try:
        meta = inspect_fits_map(path)
        row["fits_readable"] = True
        row["shape"] = meta.get("shape", "")
        row["wcs_available"] = meta.get("wcs_available", False)
        row["units"] = meta.get("units", "")
        row["finite_fraction"] = meta.get("finite_fraction", "")
        row["min_value"] = meta.get("min_value", "")
        row["max_value"] = meta.get("max_value", "")
    except Exception as exc:
        row["notes"] = f"inspect failed: {exc}"

    return row


def build_audit_rows(
    *,
    galaxy_id: str,
    inventory: list[dict[str, Any]],
    map_paths: dict[str, Path],
    manifest_path: Path,
    report_path: Path,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for inv in inventory:
        rows.append(
            {
                "galaxy_id": galaxy_id,
                "component": inv.get("component", ""),
                "local_path": inv.get("local_path", ""),
                "exists": inv.get("exists", False),
                "status": inv.get("status", ""),
                "checksum_sha256": inv.get("checksum_sha256", ""),
                "file_size_bytes": inv.get("file_size_bytes", ""),
                "fits_readable": inv.get("fits_readable", False),
                "shape": inv.get("shape", ""),
                "wcs_available": inv.get("wcs_available", False),
                "units": inv.get("units", ""),
                "finite_fraction": inv.get("finite_fraction", ""),
                "min_value": inv.get("min_value", ""),
                "max_value": inv.get("max_value", ""),
                "notes": inv.get("notes", ""),
            }
        )

    product_map = {
        "baryonic_source_map": map_paths.get("source_map_fits"),
        "tau_map": map_paths.get("tau_map_fits"),
        "tau_gx_map": map_paths.get("tau_gx_fits"),
        "tau_gy_map": map_paths.get("tau_gy_fits"),
        "tau_radial_acceleration_map": map_paths.get("tau_radial_accel_fits"),
        "frozen_manifest": manifest_path,
        "build_report": report_path,
    }
    for comp, p in product_map.items():
        if p is None:
            continue
        rows.append(
            _fits_product_row(
                galaxy_id,
                comp,
                p,
                status="verified" if comp == "frozen_manifest" else "generated",
                notes="Stage 6B build output",
            )
        )
    return rows


def _header_summary(path: Path) -> str:
    try:
        _, _, header = read_fits_map(path)
        keys = ["OBJECT", "BUNIT", "CTYPE1", "CTYPE2", "CRVAL1", "CRVAL2", "CDELT1", "CDELT2", "BMAJ", "BMIN"]
        lines = []
        for k in keys:
            if k in header:
                lines.append(f"  - {k}: {header[k]}")
        return "\n".join(lines) if lines else "  (no standard WCS keys captured)"
    except Exception as exc:
        return f"  (header read failed: {exc})"


def write_audit_report(
    path: Path,
    *,
    galaxy_id: str,
    hi_path: Path,
    ir_path: Path,
    inventory: list[dict[str, Any]],
    geom: Any,
    tf_cfg: dict[str, Any],
    sm_cfg: dict[str, Any],
    amplitude: float,
    amp_mode: str,
    metrics: dict[str, Any],
    profile: list[dict[str, Any]],
    manifest: dict[str, Any],
    map_paths: dict[str, Path],
    audit_csv: Path,
    repo_root: Path,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    hi_inv = next((r for r in inventory if r["component"] == "hi_moment0"), {})
    ir_inv = next((r for r in inventory if r["component"] == "stellar_ir_36um"), {})

    v_res = [float(r["v_residual_kms"]) for r in profile] if profile else []
    mean_res = sum(v_res) / len(v_res) if v_res else float("nan")
    max_res = max((abs(x) for x in v_res), default=float("nan"))

    def rel(p: Path) -> str:
        try:
            return str(p.relative_to(repo_root))
        except ValueError:
            return str(p)

    lines = [
        "# NGC 2403 real 2D τ-map audit report (Stage 6B)",
        "",
        "## Scope",
        "",
        "This stage builds the first real-data 2D τ-map for NGC 2403 from verified public",
        "baryonic FITS inputs and compares its radial projection against the SPARC-derived",
        "missing acceleration from Stage 5.",
        "",
        "**This is a real-data map construction and audit stage, not a final TDF validation.**",
        "",
        "## Staged input FITS",
        "",
        f"### HI moment-0",
        f"- Path: `{hi_path}`",
        f"- Checksum: {hi_inv.get('checksum_sha256', 'n/a')}",
        f"- Shape: {hi_inv.get('shape', 'n/a')}",
        f"- WCS: {hi_inv.get('wcs_available', False)}",
        f"- Units: {hi_inv.get('units', 'n/a')}",
        f"- Finite fraction: {hi_inv.get('finite_fraction', 'n/a')}",
        "",
        "Header summary:",
        _header_summary(hi_path),
        "",
        f"### IRAC 3.6 µm",
        f"- Path: `{ir_path}`",
        f"- Checksum: {ir_inv.get('checksum_sha256', 'n/a')}",
        f"- Shape: {ir_inv.get('shape', 'n/a')}",
        f"- WCS: {ir_inv.get('wcs_available', False)}",
        f"- Units: {ir_inv.get('units', 'n/a')}",
        f"- Finite fraction: {ir_inv.get('finite_fraction', 'n/a')}",
        "",
        "Header summary:",
        _header_summary(ir_path),
        "",
        "## Source map and PDE",
        "",
        f"- Normalization: Σ_b_norm = {sm_cfg.get('hi_weight',1)}·HI_norm + {sm_cfg.get('stellar_weight',1)}·IR36_norm",
        "- **Limitation:** normalized dimensionless proxy; physical surface-density calibration may be incomplete.",
        f"- Source amplitude mode: {amp_mode}",
        f"- Source amplitude: {amplitude}",
        "",
        r"Equation: $(-\kappa_\tau \nabla^2 + \mu_\tau^2)\,\tau = S_\tau$",
        "",
        r"Acceleration: $g_\tau = -K_g \nabla\tau$",
        "",
        f"- K_g = {tf_cfg['K_g_internal']}",
        f"- κ_τ = {tf_cfg['kappa_tau_internal']}",
        f"- μ_τ = {tf_cfg['mu_tau_internal']}",
        "",
        "## Radial projection geometry",
        "",
        f"- pixel_scale_kpc: {geom.pixel_scale_kpc}",
        f"- inclination_deg: {geom.inclination_deg}",
        f"- position_angle_deg: {geom.position_angle_deg}",
        f"- distance_mpc: {geom.distance_mpc}",
        f"- geometry_source: {geom.geometry_source}",
        "",
        "## Radial diagnostic comparison (not a final claim)",
        "",
        f"- RMSE (km/s): {metrics.get('rmse_kms', 'n/a')}",
        f"- MAE (km/s): {metrics.get('mae_kms', 'n/a')}",
        f"- chi-square: {metrics.get('chi_square', 'n/a')}",
        f"- reduced chi-square: {metrics.get('reduced_chi_square', 'n/a')}",
        f"- AIC: {metrics.get('aic', 'n/a')}",
        f"- BIC: {metrics.get('bic', 'n/a')}",
        f"- Radial accel RMSE: {metrics.get('radial_accel_rmse', 'n/a')}",
        f"- Mean velocity residual (km/s): {mean_res}",
        f"- Max |velocity residual| (km/s): {max_res}",
        f"- parameter_count: {metrics.get('parameter_count', 0)}",
        "",
        "## Map diagnostics",
        "",
        f"- τ-map min: {metrics.get('tau_map_min', 'n/a')}",
        f"- τ-map max: {metrics.get('tau_map_max', 'n/a')}",
        f"- τ-map range: {metrics.get('tau_map_range', 'n/a')}",
        f"- Source map min: {metrics.get('source_map_min', 'n/a')}",
        f"- Source map max: {metrics.get('source_map_max', 'n/a')}",
        f"- Source finite fraction: {metrics.get('source_map_finite_fraction', 'n/a')}",
        "",
        "## Frozen manifest",
        "",
        f"- Path: `{map_paths.get('frozen_manifest_json', manifest.get('config_file', ''))}`",
        f"- τ-map checksum: {manifest.get('tau_map_fits_checksum', 'n/a')}",
        f"- Generated at (UTC): {manifest.get('generated_at_utc', 'n/a')}",
        "",
        "## Outputs",
        "",
        f"- Build report: `{rel(map_paths.get('report_md', Path('outputs/reports/ngc2403_tau_map_2d_report.md')))}`",
        f"- Audit CSV: `{rel(audit_csv)}`",
        f"- Radial profile: `{rel(map_paths.get('radial_profile_csv', Path('')))}`",
        f"- Metrics: `{rel(map_paths.get('metrics_csv', Path('')))}`",
        "",
        "## Explicit exclusions",
        "",
        "- **No lensing prediction has been generated.**",
        "- This frozen τ-map must be used unchanged for later lensing/deflection tests.",
        "- No separate lensing-only τ-field.",
        "- No halo fit; no k-knot profile.",
        "- Normalized source-map construction remains a limitation.",
        "- **This is not a final TDF claim.**",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def validate_frozen_manifest(manifest_path: Path) -> list[str]:
    """Return list of validation errors (empty if OK)."""
    errors: list[str] = []
    if not manifest_path.is_file():
        return ["manifest missing"]
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    required = [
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
        "warning",
    ]
    for key in required:
        if key not in data:
            errors.append(f"manifest missing key: {key}")
    if "lensing" not in data.get("warning", "").lower():
        errors.append("manifest missing lensing warning")
    return errors
