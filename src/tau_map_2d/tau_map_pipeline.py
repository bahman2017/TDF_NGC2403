"""Orchestration for NGC 2403 real 2D τ-map construction (Stage 6)."""

from __future__ import annotations

import csv
import subprocess
import sys
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np
import yaml

from src.data_ingestion.fits_maps import write_fits_map
from src.data_ingestion.map_sources import load_registry, resolve_path, sha256_file
from src.data_ingestion.ngc2403_2d_acquire import run_check as run_acquire_check
from src.data_ingestion.ngc2403_2d_acquire import run_verify as run_acquire_verify
from src.tau_map_2d.build_audit import (
    AUDIT_COLUMNS,
    build_audit_rows,
    validate_frozen_manifest,
    write_audit_report,
)
from src.tau_map_2d.freeze import write_frozen_manifest
from src.tau_map_2d.grid_geometry import (
    GridGeometry,
    align_maps_to_common_grid,
    infer_pixel_scale_kpc,
    load_geometry,
    radius_kpc_grid,
)
from src.tau_map_2d.pde_solver import (
    g_tau_from_gradients,
    radial_acceleration_from_g,
    solve_tau_field,
    tau_gradients,
)
from src.tau_map_2d.radial_projection import (
    METRICS_COLUMNS,
    RADIAL_PROFILE_COLUMNS,
    annulus_radial_profile,
    compute_map_metrics,
    load_radial_reference,
)
from src.tau_map_2d.source_map import (
    SOURCE_MAP_TYPE,
    build_normalized_baryonic_source,
    build_source_tau,
    calibrate_single_scalar_amplitude,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
STAGE = 6


def load_config(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_radial_config(repo_root: Path) -> dict[str, Any]:
    radial_path = repo_root / "configs/ngc2403_radial.yaml"
    if radial_path.is_file():
        return load_config(radial_path)
    return {}


def write_csv(path: Path, rows: list[dict[str, Any]], columns: tuple[str, ...]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(columns))
        writer.writeheader()
        writer.writerows(rows)


def git_commit_hash(repo_root: Path) -> str | None:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=repo_root,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        return out.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def write_data_status_report(
    path: Path,
    *,
    inventory: list[dict[str, Any]],
    ready: bool,
    missing: list[str],
    map_built: bool,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    hi_row = next((r for r in inventory if r["component"] == "hi_moment0"), {})
    ir_row = next((r for r in inventory if r["component"] == "stellar_ir_36um"), {})
    lines = [
        "# NGC 2403 2D map data status (Stage 6)",
        "",
        "## Summary",
        "",
        f"- HI moment-0 present: **{hi_row.get('exists', False)}** (status: {hi_row.get('status', 'unknown')})",
        f"- IRAC 3.6 µm present: **{ir_row.get('exists', False)}** (status: {ir_row.get('status', 'unknown')})",
        f"- Maps usable for τ construction: **{ready}**",
        f"- τ-map generation run: **{map_built}**",
        "",
    ]
    if not ready:
        lines.extend(
            [
                "## Missing or unusable inputs",
                "",
                "Production τ-map outputs were **not** generated.",
                "",
                "Place required FITS files at:",
                "",
                "- `data/raw/ngc2403_2d/hi/ngc2403_hi_moment0.fits`",
                "- `data/raw/ngc2403_2d/stellar_ir/ngc2403_irac_36um.fits`",
                "",
                "See `data/raw/ngc2403_2d/manifest/ngc2403_2d_source_registry.yaml` for source URLs.",
                "",
                "Then run:",
                "",
                "```bash",
                "python -m src.tau_map_2d --config configs/ngc2403_tau_map_2d.yaml --check-data",
                "python -m src.tau_map_2d --config configs/ngc2403_tau_map_2d.yaml --build-map",
                "```",
                "",
            ]
        )
        for msg in missing:
            lines.append(f"- {msg}")
    else:
        lines.append("Required real FITS inputs are present. Use `--build-map` to construct the τ-map.")
    path.write_text("\n".join(lines), encoding="utf-8")


def run_check_data(config_path: Path, *, repo_root: Path | None = None) -> dict[str, Any]:
    """Delegate to Stage 6A acquisition check (inventory + status report)."""
    return run_acquire_check(config_path, repo_root=repo_root)


def _plot_maps(
    fig_paths: dict[str, Path],
    *,
    sigma: np.ndarray,
    tau: np.ndarray,
    grad_mag: np.ndarray,
    profile: list[dict[str, Any]],
    galaxy_id: str,
) -> None:
    for p in fig_paths.values():
        p.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(6, 5))
    im = ax.imshow(sigma, origin="lower", cmap="viridis")
    ax.set_title(f"{galaxy_id}: normalized baryonic source map")
    fig.colorbar(im, ax=ax, fraction=0.046)
    fig.tight_layout()
    fig.savefig(fig_paths["source_map_png"], dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 5))
    im = ax.imshow(tau, origin="lower", cmap="magma")
    ax.set_title(f"{galaxy_id}: 2D τ-map")
    fig.colorbar(im, ax=ax, fraction=0.046)
    fig.tight_layout()
    fig.savefig(fig_paths["tau_map_png"], dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 5))
    im = ax.imshow(grad_mag, origin="lower", cmap="inferno")
    ax.set_title(r"$|\nabla\tau|$")
    fig.colorbar(im, ax=ax, fraction=0.046)
    fig.tight_layout()
    fig.savefig(fig_paths["gradient_map_png"], dpi=150)
    plt.close(fig)

    if profile:
        r = [float(row["radius_kpc"]) for row in profile]
        v_obs = [float(row["v_obs_kms"]) for row in profile]
        v_mod = [float(row["v_model_tau_map_kms"]) for row in profile]
        v_bar = [float(row["v_bar_kms"]) for row in profile]

        fig, ax = plt.subplots(figsize=(7, 5))
        ax.plot(r, v_obs, "o", label=r"$v_{\mathrm{obs}}$", color="black")
        ax.plot(r, v_bar, "--", label=r"$v_{\mathrm{bar}}$", color="C1")
        ax.plot(r, v_mod, "-", label="2D τ-map model", color="C0")
        ax.set_xlabel("Radius (kpc)")
        ax.set_ylabel("Velocity (km/s)")
        ax.set_title(f"{galaxy_id}: 2D τ-map radial rotation check")
        ax.legend()
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        fig.savefig(fig_paths["radial_rotation_check_png"], dpi=150)
        plt.close(fig)

        fig, ax = plt.subplots(figsize=(7, 5))
        res = [float(row["v_residual_kms"]) for row in profile]
        ax.plot(r, res, "o-", color="C0")
        ax.axhline(0, color="black", linestyle="--")
        ax.set_xlabel("Radius (kpc)")
        ax.set_ylabel("Residual (km/s)")
        ax.set_title(f"{galaxy_id}: 2D τ-map velocity residuals")
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        fig.savefig(fig_paths["radial_residuals_png"], dpi=150)
        plt.close(fig)


def run_build_map(config_path: Path, *, repo_root: Path | None = None) -> dict[str, Path]:
    root = repo_root or REPO_ROOT
    verify = run_acquire_verify(config_path, repo_root=root)
    if not verify["ready"]:
        raise FileNotFoundError(
            "Required verified FITS inputs missing or rejected. Run:\n"
            "  python -m src.data_ingestion.ngc2403_2d_acquire --config configs/ngc2403_tau_map_2d.yaml --verify\n"
            f"See {verify['data_status_md']} and {verify['inventory_csv']}"
        )
    inventory = verify.get("inventory", [])

    cfg_text = config_path.read_text(encoding="utf-8")
    cfg = yaml.safe_load(cfg_text)
    radial_cfg = load_radial_config(root)
    inputs = cfg["inputs"]
    sm_cfg = cfg["source_map"]
    tf_cfg = cfg["tau_field"]
    out = cfg["outputs"]
    gal = cfg.get("galaxy", {})
    galaxy_id = gal.get("id", "NGC2403")

    hi_path = resolve_path(inputs["hi_moment0_fits"], root)
    ir_path = resolve_path(inputs["stellar_ir_36um_fits"], root)
    ref_csv = resolve_path(inputs["radial_reference_csv"], root)

    hi_data, ir_data, mask, wcs, grid_stub = align_maps_to_common_grid(hi_path, ir_path, repo_root=root)
    geom_base = load_geometry(cfg, radial_cfg)
    pix_kpc = infer_pixel_scale_kpc(
        wcs,
        geom_base.distance_mpc,
        float(cfg.get("geometry", {}).get("pixel_scale_kpc", 0.05)),
    )
    geom = GridGeometry(
        nx=grid_stub.nx,
        ny=grid_stub.ny,
        pixel_scale_kpc=pix_kpc,
        center_x=grid_stub.nx / 2.0,
        center_y=grid_stub.ny / 2.0,
        inclination_deg=geom_base.inclination_deg,
        position_angle_deg=geom_base.position_angle_deg,
        distance_mpc=geom_base.distance_mpc,
        geometry_source=geom_base.geometry_source,
    )

    sigma = build_normalized_baryonic_source(
        hi_data,
        ir_data,
        mask,
        hi_weight=float(sm_cfg.get("hi_weight", 1.0)),
        stellar_weight=float(sm_cfg.get("stellar_weight", 1.0)),
        p_lo=float(sm_cfg.get("robust_percentile_floor", 1.0)),
        p_hi=float(sm_cfg.get("robust_percentile_ceiling", 99.0)),
    )

    K_g = float(tf_cfg["K_g_internal"])
    kappa = float(tf_cfg["kappa_tau_internal"])
    mu = float(tf_cfg["mu_tau_internal"])
    dx = 1.0

    amp_mode = sm_cfg.get("source_amplitude_mode", "calibrate_single_scalar_to_radial_a_miss")
    param_count = 0
    if amp_mode == "fixed":
        amplitude = float(sm_cfg.get("source_amplitude_fixed", 1.0))
    else:
        amplitude = 1.0
        param_count = 1

    source = build_source_tau(sigma, amplitude)
    source_fill = np.nan_to_num(source, nan=0.0)
    tau = solve_tau_field(source_fill, kappa_tau=kappa, mu_tau=mu, dx=dx)
    dtau_dx, dtau_dy = tau_gradients(tau, dx)
    g_x, g_y = g_tau_from_gradients(dtau_dx, dtau_dy, K_g)

    y, x = np.indices((geom.ny, geom.nx))
    dx_pix = (x - geom.center_x) * geom.pixel_scale_kpc
    dy_pix = (y - geom.center_y) * geom.pixel_scale_kpc
    a_rad = radial_acceleration_from_g(g_x, g_y, dx_pix, dy_pix)

    ref_rows = load_radial_reference(ref_csv)
    if amp_mode == "calibrate_single_scalar_to_radial_a_miss":
        pre_profile = annulus_radial_profile(
            a_rad, mask, geom, ref_rows,
            galaxy_id=galaxy_id, source_amplitude=1.0, K_g=K_g, kappa_tau=kappa, mu_tau=mu,
            source_map_type=SOURCE_MAP_TYPE,
        )
        a_tau_bins = np.array([float(r["a_tau_map_radial_kms2_per_kpc"]) for r in pre_profile])
        a_miss_bins = np.array([float(r["a_miss_radial_reference_kms2_per_kpc"]) for r in pre_profile])
        amplitude = calibrate_single_scalar_amplitude(a_tau_bins, a_miss_bins)
        source = build_source_tau(sigma, amplitude)
        source_fill = np.nan_to_num(source, nan=0.0)
        tau = solve_tau_field(source_fill, kappa_tau=kappa, mu_tau=mu, dx=dx)
        dtau_dx, dtau_dy = tau_gradients(tau, dx)
        g_x, g_y = g_tau_from_gradients(dtau_dx, dtau_dy, K_g)
        a_rad = radial_acceleration_from_g(g_x, g_y, dx_pix, dy_pix)

    profile = annulus_radial_profile(
        a_rad, mask, geom, ref_rows,
        galaxy_id=galaxy_id, source_amplitude=amplitude, K_g=K_g, kappa_tau=kappa, mu_tau=mu,
        source_map_type=SOURCE_MAP_TYPE,
    )

    maps_out = out["maps"]
    map_paths = {k: resolve_path(v, root) for k, v in maps_out.items()}
    fig_paths = {k: resolve_path(v, root) for k, v in out["figures"].items()}

    write_fits_map(map_paths["source_map_fits"], sigma, wcs=wcs)
    write_fits_map(map_paths["tau_map_fits"], tau, wcs=wcs)
    write_fits_map(map_paths["tau_gx_fits"], g_x, wcs=wcs)
    write_fits_map(map_paths["tau_gy_fits"], g_y, wcs=wcs)
    write_fits_map(map_paths["tau_radial_accel_fits"], a_rad, wcs=wcs)

    radial_csv = resolve_path(out["radial_profile_csv"], root)
    metrics_csv = resolve_path(out["metrics_csv"], root)
    report_md = resolve_path(out["report_md"], root)
    audit_md = resolve_path(out.get("audit_report_md", "outputs/reports/ngc2403_tau_map_2d_audit_report.md"), root)
    audit_csv = resolve_path(out.get("build_audit_csv", "outputs/tables/ngc2403_tau_map_2d_build_audit.csv"), root)

    write_csv(radial_csv, profile, RADIAL_PROFILE_COLUMNS)
    frozen_sha = sha256_file(map_paths["tau_map_fits"])
    metrics = compute_map_metrics(
        profile,
        galaxy_id=galaxy_id,
        source_amplitude=amplitude,
        K_g=K_g,
        kappa_tau=kappa,
        mu_tau=mu,
        parameter_count=param_count,
        tau_map=tau,
        source_map=sigma,
        frozen_sha256=frozen_sha,
    )
    write_csv(metrics_csv, [metrics], METRICS_COLUMNS)

    grad_mag = np.sqrt(dtau_dx**2 + dtau_dy**2)
    _plot_maps(
        {
            "source_map_png": fig_paths["source_map_png"],
            "tau_map_png": fig_paths["tau_map_png"],
            "gradient_map_png": fig_paths["gradient_map_png"],
            "radial_rotation_check_png": fig_paths["radial_rotation_check_png"],
            "radial_residuals_png": fig_paths["radial_residuals_png"],
        },
        sigma=sigma,
        tau=tau,
        grad_mag=grad_mag,
        profile=profile,
        galaxy_id=galaxy_id,
    )

    manifest = write_frozen_manifest(
        map_paths["frozen_manifest_json"],
        input_fits={"hi_moment0": str(hi_path), "stellar_ir_36um": str(ir_path)},
        input_checksums={
            "hi_moment0": sha256_file(hi_path),
            "stellar_ir_36um": sha256_file(ir_path),
        },
        config_path=config_path,
        config_text=cfg_text,
        source_map_path=map_paths["source_map_fits"],
        tau_map_path=map_paths["tau_map_fits"],
        K_g=K_g,
        kappa_tau=kappa,
        mu_tau=mu,
        source_amplitude=amplitude,
        geometry={
            "pixel_scale_kpc": geom.pixel_scale_kpc,
            "inclination_deg": geom.inclination_deg,
            "position_angle_deg": geom.position_angle_deg,
            "distance_mpc": geom.distance_mpc,
            "center_x": geom.center_x,
            "center_y": geom.center_y,
            "geometry_source": geom.geometry_source,
        },
        radial_profile_path=radial_csv,
        code_commit=git_commit_hash(root),
        report_path=report_md,
        audit_report_path=audit_md,
        build_audit_csv=audit_csv,
    )

    manifest_errors = validate_frozen_manifest(map_paths["frozen_manifest_json"])
    if manifest_errors:
        raise RuntimeError("Frozen manifest validation failed: " + "; ".join(manifest_errors))

    _write_build_report(
        report_md,
        cfg=cfg,
        hi_path=hi_path,
        ir_path=ir_path,
        geom=geom,
        tf_cfg=tf_cfg,
        amplitude=amplitude,
        amp_mode=amp_mode,
        metrics=metrics,
        map_paths={**map_paths, "report_md": report_md, "radial_profile_csv": radial_csv, "metrics_csv": metrics_csv},
        manifest=manifest,
        repo_root=root,
    )

    write_audit_report(
        audit_md,
        galaxy_id=galaxy_id,
        hi_path=hi_path,
        ir_path=ir_path,
        inventory=inventory,
        geom=geom,
        tf_cfg=tf_cfg,
        sm_cfg=sm_cfg,
        amplitude=amplitude,
        amp_mode=amp_mode,
        metrics=metrics,
        profile=profile,
        manifest=manifest,
        map_paths={
            **map_paths,
            "report_md": report_md,
            "radial_profile_csv": radial_csv,
            "metrics_csv": metrics_csv,
        },
        audit_csv=audit_csv,
        repo_root=root,
    )

    audit_rows = build_audit_rows(
        galaxy_id=galaxy_id,
        inventory=inventory,
        map_paths=map_paths,
        manifest_path=map_paths["frozen_manifest_json"],
        report_path=report_md,
    )
    write_csv(audit_csv, audit_rows, AUDIT_COLUMNS)

    run_acquire_check(config_path, repo_root=root, map_built=True)

    return {
        "radial_profile_csv": radial_csv,
        "metrics_csv": metrics_csv,
        "report_md": report_md,
        "audit_report_md": audit_md,
        "build_audit_csv": audit_csv,
        **map_paths,
        **fig_paths,
    }


def _write_build_report(
    path: Path,
    *,
    cfg: dict[str, Any],
    hi_path: Path,
    ir_path: Path,
    geom: GridGeometry,
    tf_cfg: dict[str, Any],
    amplitude: float,
    amp_mode: str,
    metrics: dict[str, Any],
    map_paths: dict[str, Path],
    manifest: dict[str, Any],
    repo_root: Path,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    sm = cfg["source_map"]
    lines = [
        "# NGC 2403 real 2D τ-map report (Stage 6)",
        "",
        "## Scope",
        "",
        "First **real 2D τ-map** from public HI + IRAC baryonic maps via static weak-field equation.",
        "**Not a final TDF claim.** No lensing prediction yet.",
        "",
        "## Input FITS",
        "",
        f"- HI: `{hi_path}`",
        f"- IRAC 3.6 µm: `{ir_path}`",
        "- Citations: see `data/raw/ngc2403_2d/manifest/ngc2403_2d_source_registry.yaml`",
        "",
        "## Source map",
        "",
        f"- Type: {SOURCE_MAP_TYPE}",
        f"- Σ_b_norm = {sm.get('hi_weight',1)}·HI_norm + {sm.get('stellar_weight',1)}·IR36_norm",
        "- **Limitation:** normalized dimensionless proxy, not fully calibrated physical Σ_b",
        f"- Source amplitude mode: {amp_mode}",
        f"- Source amplitude: {amplitude}",
        "",
        "## PDE and sign convention",
        "",
        r"Field: $\kappa_\tau \nabla^2\tau - V'(\tau) = J_\tau$ with $V'(\tau)=\mu_\tau^2\tau$",
        "",
        r"Numerical solve: $(-\kappa_\tau \nabla^2 + \mu_\tau^2)\,\tau = S_\tau$",
        "",
        r"Acceleration: $g_\tau = -K_g \nabla\tau$",
        "",
        f"- κ_τ = {tf_cfg['kappa_tau_internal']} (stiffness; distinct from K_g)",
        f"- μ_τ = {tf_cfg['mu_tau_internal']}",
        f"- K_g = {tf_cfg['K_g_internal']} (projection only)",
        "",
        "## Geometry",
        "",
        f"- pixel_scale_kpc: {geom.pixel_scale_kpc}",
        f"- inclination_deg: {geom.inclination_deg}",
        f"- position_angle_deg: {geom.position_angle_deg}",
        f"- distance_mpc: {geom.distance_mpc}",
        f"- source: {geom.geometry_source}",
        "",
        "## Radial comparison",
        "",
        f"- RMSE (km/s): {metrics['rmse_kms']}",
        f"- Radial accel RMSE: {metrics['radial_accel_rmse']}",
        f"- parameter_count: {metrics['parameter_count']}",
        "",
        "## Outputs",
        "",
    ]
    for key, p in map_paths.items():
        try:
            rel = p.relative_to(repo_root)
        except ValueError:
            rel = p
        lines.append(f"- {key}: `{rel}`")
    lines.extend(
        [
            "",
            f"- Frozen manifest: `{map_paths['frozen_manifest_json']}`",
            "",
            "## Exclusions",
            "",
            "- No k-knot radial smoothing",
            "- No separate halo fit",
            "- No separate lensing-only τ-field",
            "- **No lensing prediction generated yet**",
            "- Same frozen map must be used for later lensing/deflection tests",
            "- **This is not a final TDF claim**",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")
