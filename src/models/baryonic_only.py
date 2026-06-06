"""Stage 2 baryonic-only baseline diagnostics for NGC 2403."""

from __future__ import annotations

import argparse
import csv
import math
import sys
from pathlib import Path
from typing import Any

import yaml

from src.data_ingestion.schemas import compute_accelerations, compute_v_bar_ml05
from src.plotting.radial_diagnostics import (
    plot_missing_acceleration,
    plot_rotation_curve,
    plot_velocity_residuals,
)
from src.validation.metrics import (
    METRICS_COLUMNS,
    effective_velocity_uncertainty,
    compute_model_metrics,
)

REPO_ROOT = Path(__file__).resolve().parents[2]

PROFILE_COLUMNS: tuple[str, ...] = (
    "galaxy_id",
    "radius_kpc",
    "v_obs_kms",
    "v_obs_err_kms",
    "v_gas_kms",
    "v_disk_ml1_kms",
    "v_bulge_ml1_kms",
    "ml_disk",
    "ml_bulge",
    "v_bar_kms",
    "v_residual_kms",
    "v_residual_norm",
    "a_obs_kms2_per_kpc",
    "a_bar_kms2_per_kpc",
    "a_miss_kms2_per_kpc",
    "frac_missing_acceleration",
    "source",
)

MODEL_NAME = "baryonic_only"


def _resolve(path_str: str, repo_root: Path) -> Path:
    p = Path(path_str)
    return p if p.is_absolute() else repo_root / p


def load_config(config_path: Path) -> dict[str, Any]:
    with config_path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_radial_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        raise ValueError(f"No rows in input CSV: {path}")
    return rows


def build_baryonic_profile_row(
    row: dict[str, str],
    *,
    ml_disk: float,
    ml_bulge: float,
    min_velocity_uncertainty_kms: float,
) -> dict[str, float | str]:
    radius = float(row["radius_kpc"])
    if radius <= 0 or math.isnan(radius):
        raise ValueError(f"Invalid radius_kpc: {radius}")

    v_obs = float(row["v_obs_kms"])
    v_obs_err_raw = float(row["v_obs_err_kms"])
    v_gas = float(row["v_gas_kms"])
    v_disk = float(row["v_disk_ml1_kms"])
    v_bulge = float(row["v_bulge_ml1_kms"])

    v_bar = compute_v_bar_ml05(v_gas, v_disk, v_bulge, ml_disk=ml_disk, ml_bulge=ml_bulge)
    v_residual = v_obs - v_bar
    sigma = effective_velocity_uncertainty(
        v_obs_err_raw, min_floor_kms=min_velocity_uncertainty_kms
    )
    v_residual_norm = v_residual / sigma

    a_obs, a_bar, a_miss = compute_accelerations(radius, v_obs, v_bar)
    if a_obs == 0:
        raise ValueError(f"a_obs is zero at radius_kpc={radius}")
    frac_missing = a_miss / a_obs

    return {
        "galaxy_id": row["galaxy_id"],
        "radius_kpc": radius,
        "v_obs_kms": v_obs,
        "v_obs_err_kms": v_obs_err_raw,
        "v_gas_kms": v_gas,
        "v_disk_ml1_kms": v_disk,
        "v_bulge_ml1_kms": v_bulge,
        "ml_disk": ml_disk,
        "ml_bulge": ml_bulge,
        "v_bar_kms": v_bar,
        "v_residual_kms": v_residual,
        "v_residual_norm": v_residual_norm,
        "a_obs_kms2_per_kpc": a_obs,
        "a_bar_kms2_per_kpc": a_bar,
        "a_miss_kms2_per_kpc": a_miss,
        "frac_missing_acceleration": frac_missing,
        "source": row.get("source", ""),
    }


def build_baryonic_profile(
    input_rows: list[dict[str, str]],
    *,
    ml_disk: float,
    ml_bulge: float,
    min_velocity_uncertainty_kms: float,
) -> list[dict[str, float | str]]:
    return [
        build_baryonic_profile_row(
            row,
            ml_disk=ml_disk,
            ml_bulge=ml_bulge,
            min_velocity_uncertainty_kms=min_velocity_uncertainty_kms,
        )
        for row in input_rows
    ]


def write_csv(path: Path, rows: list[dict[str, Any]], columns: tuple[str, ...]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(columns))
        writer.writeheader()
        writer.writerows(rows)


def write_report(
    path: Path,
    *,
    cfg: dict[str, Any],
    bo_cfg: dict[str, Any],
    profile: list[dict[str, float | str]],
    metrics: dict[str, Any],
    input_csv: Path,
    profile_csv: Path,
    metrics_csv: Path,
    figures: dict[str, Path],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    radii = [float(r["radius_kpc"]) for r in profile]
    ml_disk = float(bo_cfg["ml_disk"])
    ml_bulge = float(bo_cfg["ml_bulge"])
    min_sigma = float(bo_cfg.get("min_velocity_uncertainty_kms", 1.0))

    lines = [
        "# NGC 2403 baryonic-only baseline report",
        "",
        "The baryonic-only baseline quantifies the rotation-curve residual that later "
        "stages will compare against NFW, Burkert, optional MOND/RAR, and τ-geometry "
        "reconstructions.",
        "",
        "**This is a baseline diagnostic only.** No halo, MOND/RAR, or τ model was fit. "
        "This report does not support a final scientific conclusion about dark matter or TDF.",
        "",
        "## Input",
        "",
        f"- Input CSV: `{input_csv}`",
        f"- Radial points: {len(profile)}",
        f"- Radius range (kpc): {min(radii):.3f} – {max(radii):.3f}",
        "",
        "## Adopted mass-to-light ratios (fixed, not fitted)",
        "",
        f"- Disk M/L at 3.6 μm: **{ml_disk}**",
        f"- Bulge M/L at 3.6 μm: **{ml_bulge}**",
        f"- Free parameters k = {metrics['parameter_count']} (M/L fixed by config)",
        "",
        "## SPARC conventions",
        "",
        "- V_gas includes helium factor 1.33 (already in SPARC table).",
        "- V_disk and V_bulge are tabulated for stellar M/L = 1; scaled in quadrature for adopted M/L.",
        f"- Velocity uncertainty floor for weighting: {min_sigma} km/s when SPARC e_Vobs is zero or missing.",
        "",
        "## Metrics",
        "",
        "| Quantity | Value |",
        "|----------|-------|",
    ]
    for key in METRICS_COLUMNS:
        if key in metrics:
            val = metrics[key]
            if isinstance(val, float):
                lines.append(f"| {key} | {val:.6g} |")
            else:
                lines.append(f"| {key} | {val} |")

    lines.extend(
        [
            "",
            "## Missing acceleration summary",
            "",
            f"- Mean fractional missing acceleration: {metrics['mean_frac_missing_acceleration']:.6g}",
            f"- Median fractional missing acceleration: {metrics['median_frac_missing_acceleration']:.6g}",
            "",
            "## Generated outputs",
            "",
            f"- Profile table: `{profile_csv}`",
            f"- Metrics table: `{metrics_csv}`",
            f"- Rotation curve: `{figures['rotation_curve']}`",
            f"- Velocity residuals: `{figures['residuals']}`",
            f"- Missing acceleration: `{figures['missing_acceleration']}`",
            "",
            "## Status",
            "",
            "Stage 2 baryonic-only baseline complete. NFW, Burkert, MOND/RAR, and τ reconstruction pending.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_baryonic_only(
    config_path: Path,
    *,
    repo_root: Path | None = None,
) -> dict[str, Path]:
    root = repo_root or REPO_ROOT
    cfg = load_config(config_path)
    bo_cfg = cfg.get("baryonic_only", {})
    if not bo_cfg.get("enabled", True):
        raise ValueError("baryonic_only.enabled is false in config")

    ml_disk = float(bo_cfg.get("ml_disk", 0.5))
    ml_bulge = float(bo_cfg.get("ml_bulge", 0.5))
    parameter_count = int(bo_cfg.get("parameter_count", 0))
    min_sigma = float(bo_cfg.get("min_velocity_uncertainty_kms", 1.0))

    input_csv = _resolve(bo_cfg.get("input_csv", "data/processed/ngc2403_radial.csv"), root)
    profile_csv = _resolve(
        bo_cfg.get("profile_output_csv", "outputs/tables/ngc2403_baryonic_only_profile.csv"),
        root,
    )
    metrics_csv = _resolve(
        bo_cfg.get("metrics_output_csv", "outputs/tables/ngc2403_baryonic_only_metrics.csv"),
        root,
    )
    report_md = _resolve(
        bo_cfg.get("report_output_md", "outputs/reports/ngc2403_baryonic_only_report.md"),
        root,
    )
    fig_cfg = bo_cfg.get("figures", {})
    fig_rotation = _resolve(
        fig_cfg.get("rotation_curve", "outputs/figures/ngc2403_baryonic_rotation_curve.png"),
        root,
    )
    fig_residuals = _resolve(
        fig_cfg.get("residuals", "outputs/figures/ngc2403_baryonic_residuals.png"),
        root,
    )
    fig_accel = _resolve(
        fig_cfg.get("missing_acceleration", "outputs/figures/ngc2403_missing_acceleration.png"),
        root,
    )

    if not input_csv.is_file():
        raise FileNotFoundError(
            f"Input CSV not found: {input_csv}. "
            "Run: python -m src.data_ingestion --config configs/ngc2403_radial.yaml"
        )

    input_rows = load_radial_csv(input_csv)
    profile = build_baryonic_profile(
        input_rows,
        ml_disk=ml_disk,
        ml_bulge=ml_bulge,
        min_velocity_uncertainty_kms=min_sigma,
    )
    write_csv(profile_csv, profile, PROFILE_COLUMNS)

    galaxy_id = str(profile[0]["galaxy_id"])
    metrics_obj = compute_model_metrics(
        galaxy_id=galaxy_id,
        model_name=MODEL_NAME,
        v_obs_kms=[float(r["v_obs_kms"]) for r in profile],
        v_model_kms=[float(r["v_bar_kms"]) for r in profile],
        v_obs_err_kms=[float(r["v_obs_err_kms"]) for r in profile],
        frac_missing_acceleration=[float(r["frac_missing_acceleration"]) for r in profile],
        radius_kpc=[float(r["radius_kpc"]) for r in profile],
        ml_disk=ml_disk,
        ml_bulge=ml_bulge,
        parameter_count=parameter_count,
        min_velocity_uncertainty_kms=min_sigma,
    )
    metrics_dict = metrics_obj.as_dict()
    write_csv(metrics_csv, [metrics_dict], METRICS_COLUMNS)

    sigmas_for_plot = [
        effective_velocity_uncertainty(float(r["v_obs_err_kms"]), min_floor_kms=min_sigma)
        for r in profile
    ]
    plot_rotation_curve(
        fig_rotation,
        radius_kpc=[float(r["radius_kpc"]) for r in profile],
        v_obs_kms=[float(r["v_obs_kms"]) for r in profile],
        v_obs_err_kms=sigmas_for_plot,
        v_bar_kms=[float(r["v_bar_kms"]) for r in profile],
        v_gas_kms=[float(r["v_gas_kms"]) for r in profile],
        v_disk_ml1_kms=[float(r["v_disk_ml1_kms"]) for r in profile],
        v_bulge_ml1_kms=[float(r["v_bulge_ml1_kms"]) for r in profile],
        ml_disk=ml_disk,
        ml_bulge=ml_bulge,
        galaxy_id=galaxy_id,
    )
    plot_velocity_residuals(
        fig_residuals,
        radius_kpc=[float(r["radius_kpc"]) for r in profile],
        v_residual_kms=[float(r["v_residual_kms"]) for r in profile],
        v_obs_err_kms=sigmas_for_plot,
        galaxy_id=galaxy_id,
    )
    plot_missing_acceleration(
        fig_accel,
        radius_kpc=[float(r["radius_kpc"]) for r in profile],
        a_obs_kms2_per_kpc=[float(r["a_obs_kms2_per_kpc"]) for r in profile],
        a_bar_kms2_per_kpc=[float(r["a_bar_kms2_per_kpc"]) for r in profile],
        a_miss_kms2_per_kpc=[float(r["a_miss_kms2_per_kpc"]) for r in profile],
        galaxy_id=galaxy_id,
    )

    figures = {
        "rotation_curve": fig_rotation,
        "residuals": fig_residuals,
        "missing_acceleration": fig_accel,
    }
    write_report(
        report_md,
        cfg=cfg,
        bo_cfg=bo_cfg,
        profile=profile,
        metrics=metrics_dict,
        input_csv=input_csv.relative_to(root) if input_csv.is_relative_to(root) else input_csv,
        profile_csv=profile_csv.relative_to(root) if profile_csv.is_relative_to(root) else profile_csv,
        metrics_csv=metrics_csv.relative_to(root) if metrics_csv.is_relative_to(root) else metrics_csv,
        figures={
            k: (v.relative_to(root) if v.is_relative_to(root) else v)
            for k, v in figures.items()
        },
    )

    return {
        "profile_csv": profile_csv,
        "metrics_csv": metrics_csv,
        "report_md": report_md,
        **figures,
    }


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="NGC 2403 baryonic-only baseline diagnostics (Stage 2)."
    )
    parser.add_argument(
        "--config",
        default="configs/ngc2403_radial.yaml",
        help="Path to radial pipeline config YAML",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    config_path = Path(args.config)
    if not config_path.is_file():
        print(f"Config not found: {config_path}", file=sys.stderr)
        return 1

    try:
        outputs = run_baryonic_only(config_path)
    except (ValueError, FileNotFoundError) as exc:
        print(f"Baryonic-only analysis failed: {exc}", file=sys.stderr)
        return 1

    print("NGC 2403 baryonic-only baseline complete.")
    print(f"  n_points: see {outputs['metrics_csv']}")
    for name, path in outputs.items():
        print(f"  {name}: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
