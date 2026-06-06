"""Stage 4 MOND/RAR canonical baseline comparison for NGC 2403."""

from __future__ import annotations

import argparse
import csv
import math
import sys
from pathlib import Path
from typing import Any

import yaml

from src.models.mond_rar import (
    DEFAULT_A0_M_S2,
    ModelName,
    model_velocity_kms,
)
from src.plotting.radial_diagnostics import (
    plot_mond_rar_model_comparison,
    plot_mond_rar_residuals,
    plot_mond_rar_rotation_curve,
)
from src.validation.metrics import effective_velocity_uncertainty, _median

REPO_ROOT = Path(__file__).resolve().parents[2]

MOND_PROFILE_COLUMNS: tuple[str, ...] = (
    "galaxy_id",
    "model_name",
    "radius_kpc",
    "v_obs_kms",
    "v_obs_err_kms",
    "v_bar_kms",
    "v_model_kms",
    "v_residual_kms",
    "v_residual_norm",
    "a_obs_kms2_per_kpc",
    "a_bar_kms2_per_kpc",
    "a_model_kms2_per_kpc",
    "a_residual_kms2_per_kpc",
    "ml_disk",
    "ml_bulge",
    "acceleration_scale_m_s2",
    "parameter_count",
    "source",
)

MOND_METRICS_COLUMNS: tuple[str, ...] = (
    "galaxy_id",
    "model_name",
    "ml_disk",
    "ml_bulge",
    "n_points",
    "parameter_count",
    "acceleration_scale_m_s2",
    "rmse_kms",
    "mae_kms",
    "weighted_rmse",
    "chi_square",
    "reduced_chi_square",
    "aic",
    "bic",
    "mean_residual_kms",
    "median_residual_kms",
    "max_abs_residual_kms",
    "mean_frac_model_residual",
    "median_frac_model_residual",
    "min_radius_kpc",
    "max_radius_kpc",
    "notes",
)

STAGE4_COMPARISON_COLUMNS: tuple[str, ...] = (
    "galaxy_id",
    "stage",
    "model_name",
    "model_family",
    "parameter_count",
    "ml_disk",
    "ml_bulge",
    "rmse_kms",
    "mae_kms",
    "chi_square",
    "reduced_chi_square",
    "aic",
    "bic",
    "delta_aic_vs_best",
    "delta_bic_vs_best",
    "notes",
)

SOURCE_TAG = "Stage 4 canonical MOND/RAR baselines (fixed a0/g_dagger; no fitting)"

MODEL_FAMILY = {
    "baryonic_only": "baryonic",
    "nfw": "halo",
    "burkert": "halo",
    "rar_canonical": "rar",
    "mond_simple_canonical": "mond",
    "mond_standard_canonical": "mond",
}


def _resolve(path_str: str, repo_root: Path) -> Path:
    p = Path(path_str)
    return p if p.is_absolute() else repo_root / p


def load_config(config_path: Path) -> dict[str, Any]:
    with config_path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        raise ValueError(f"No rows in CSV: {path}")
    return rows


def write_csv(path: Path, rows: list[dict[str, Any]], columns: tuple[str, ...]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(columns))
        writer.writeheader()
        writer.writerows(rows)


def compute_mond_metrics(
    *,
    galaxy_id: str,
    model_name: str,
    ml_disk: float,
    ml_bulge: float,
    v_obs: list[float],
    v_model: list[float],
    v_err: list[float],
    radius: list[float],
    parameter_count: int,
    acceleration_scale_m_s2: float,
    min_sigma: float,
    notes: str,
) -> dict[str, Any]:
    n = len(v_obs)
    sigmas = [effective_velocity_uncertainty(e, min_floor_kms=min_sigma) for e in v_err]
    residuals = [o - m for o, m in zip(v_obs, v_model, strict=True)]
    frac = [(o - m) / o if o != 0 else float("nan") for o, m in zip(v_obs, v_model, strict=True)]

    sq = [r * r for r in residuals]
    rmse = math.sqrt(sum(sq) / n)
    mae = sum(abs(r) for r in residuals) / n
    chi_square = sum((r / s) ** 2 for r, s in zip(residuals, sigmas, strict=True))
    weighted_rmse = math.sqrt(chi_square / n)
    k = parameter_count
    aic = chi_square + 2 * k
    bic = chi_square + k * math.log(n)
    reduced_chi_square = chi_square / max(1, n - k)

    return {
        "galaxy_id": galaxy_id,
        "model_name": model_name,
        "ml_disk": ml_disk,
        "ml_bulge": ml_bulge,
        "n_points": n,
        "parameter_count": k,
        "acceleration_scale_m_s2": acceleration_scale_m_s2,
        "rmse_kms": rmse,
        "mae_kms": mae,
        "weighted_rmse": weighted_rmse,
        "chi_square": chi_square,
        "reduced_chi_square": reduced_chi_square,
        "aic": aic,
        "bic": bic,
        "mean_residual_kms": sum(residuals) / n,
        "median_residual_kms": _median(residuals),
        "max_abs_residual_kms": max(abs(r) for r in residuals),
        "mean_frac_model_residual": sum(frac) / n,
        "median_frac_model_residual": _median(frac),
        "min_radius_kpc": min(radius),
        "max_radius_kpc": max(radius),
        "notes": notes,
    }


def build_profile_rows(
    input_rows: list[dict[str, str]],
    model: ModelName,
    *,
    a0_m_s2: float,
    g_dagger_m_s2: float,
    parameter_count: int,
    min_sigma: float,
) -> list[dict[str, float | str | int]]:
    out: list[dict[str, float | str | int]] = []
    for row in input_rows:
        r = float(row["radius_kpc"])
        if r <= 0:
            raise ValueError(f"Invalid radius_kpc: {r}")
        v_obs = float(row["v_obs_kms"])
        v_err = float(row["v_obs_err_kms"])
        v_bar = float(row["v_bar_kms"])
        a_bar = float(row["a_bar_kms2_per_kpc"])
        a_obs = v_obs * v_obs / r
        v_mod = model_velocity_kms(
            model, a_bar, r, a0_m_s2=a0_m_s2, g_dagger_m_s2=g_dagger_m_s2
        )
        a_mod = v_mod * v_mod / r if r > 0 else 0.0
        sigma = effective_velocity_uncertainty(v_err, min_floor_kms=min_sigma)
        v_res = v_obs - v_mod
        out.append(
            {
                "galaxy_id": row["galaxy_id"],
                "model_name": model,
                "radius_kpc": r,
                "v_obs_kms": v_obs,
                "v_obs_err_kms": v_err,
                "v_bar_kms": v_bar,
                "v_model_kms": v_mod,
                "v_residual_kms": v_res,
                "v_residual_norm": v_res / sigma,
                "a_obs_kms2_per_kpc": a_obs,
                "a_bar_kms2_per_kpc": a_bar,
                "a_model_kms2_per_kpc": a_mod,
                "a_residual_kms2_per_kpc": a_obs - a_mod,
                "ml_disk": float(row["ml_disk"]),
                "ml_bulge": float(row["ml_bulge"]),
                "acceleration_scale_m_s2": a0_m_s2,
                "parameter_count": parameter_count,
                "source": SOURCE_TAG,
            }
        )
    return out


def _metrics_row_from_csv(row: dict[str, str], stage: str, notes: str) -> dict[str, Any]:
    name = row["model_name"]
    weighted = row.get("weighted_rmse_kms", row.get("weighted_rmse", ""))
    return {
        "galaxy_id": row["galaxy_id"],
        "stage": stage,
        "model_name": name,
        "model_family": MODEL_FAMILY.get(name, "other"),
        "parameter_count": int(float(row["parameter_count"])),
        "ml_disk": float(row["ml_disk"]),
        "ml_bulge": float(row["ml_bulge"]),
        "rmse_kms": float(row["rmse_kms"]),
        "mae_kms": float(row["mae_kms"]),
        "chi_square": float(row["chi_square"]),
        "reduced_chi_square": float(row["reduced_chi_square"]),
        "aic": float(row["aic"]),
        "bic": float(row["bic"]),
        "notes": notes,
        "_weighted_rmse": float(weighted) if weighted else float(row["rmse_kms"]),
    }


def build_stage4_comparison(
    baryonic_metrics_path: Path,
    halo_metrics_path: Path,
    mond_metrics_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    bary = load_csv_rows(baryonic_metrics_path)[0]
    rows.append(
        _metrics_row_from_csv(bary, "2", "fixed M/L from Stage 2; not refitted")
    )

    if halo_metrics_path.is_file():
        for hm in load_csv_rows(halo_metrics_path):
            rows.append(
                _metrics_row_from_csv(
                    hm,
                    "3",
                    f"v_scale={hm.get('param_v_scale_kms', 'n/a')}, r_scale={hm.get('param_r_scale_kpc', 'n/a')} kpc",
                )
            )

    for mm in mond_metrics_rows:
        rows.append(
            {
                "galaxy_id": mm["galaxy_id"],
                "stage": "4",
                "model_name": mm["model_name"],
                "model_family": MODEL_FAMILY.get(str(mm["model_name"]), "mond"),
                "parameter_count": int(mm["parameter_count"]),
                "ml_disk": float(mm["ml_disk"]),
                "ml_bulge": float(mm["ml_bulge"]),
                "rmse_kms": float(mm["rmse_kms"]),
                "mae_kms": float(mm["mae_kms"]),
                "chi_square": float(mm["chi_square"]),
                "reduced_chi_square": float(mm["reduced_chi_square"]),
                "aic": float(mm["aic"]),
                "bic": float(mm["bic"]),
                "notes": str(mm.get("notes", "canonical fixed a0/g_dagger")),
            }
        )

    best_aic = min(float(r["aic"]) for r in rows)
    best_bic = min(float(r["bic"]) for r in rows)
    for r in rows:
        r["delta_aic_vs_best"] = float(r["aic"]) - best_aic
        r["delta_bic_vs_best"] = float(r["bic"]) - best_bic
        r.pop("_weighted_rmse", None)
    return rows


def write_report(
    path: Path,
    *,
    input_profile: Path,
    baryonic_metrics_path: Path,
    halo_metrics_path: Path,
    a0_m_s2: float,
    g_dagger_m_s2: float,
    ml_disk: float,
    ml_bulge: float,
    min_sigma: float,
    comparison_rows: list[dict[str, Any]],
    figure_paths: dict[str, Path],
    table_paths: dict[str, Path],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    best_rmse = min(comparison_rows, key=lambda r: float(r["rmse_kms"]))
    best_aic = min(comparison_rows, key=lambda r: float(r["aic"]))
    best_bic = min(comparison_rows, key=lambda r: float(r["bic"]))

    lines = [
        "# NGC 2403 MOND/RAR baseline report (Stage 4)",
        "",
        "The MOND/RAR baseline provides an additional non-halo comparison against which "
        "later τ-geometry reconstructions can be evaluated.",
        "",
        "**Canonical baseline only.** Fixed a₀ and g†; no MOND/RAR parameter fitting. "
        "No τ reconstruction. This does not support a final TDF claim.",
        "",
        "Stage 5 will reconstruct the radial τ-gradient from missing acceleration, "
        "not from a fitted halo.",
        "",
        "## Input",
        "",
        f"- Baryonic profile: `{input_profile}`",
        f"- Baryonic metrics: `{baryonic_metrics_path}`",
        f"- Halo metrics (Stage 3): `{halo_metrics_path}`",
        f"- Fixed disk M/L: **{ml_disk}**",
        f"- Fixed bulge M/L: **{ml_bulge}**",
        f"- Velocity uncertainty floor: **{min_sigma}** km/s",
        f"- Acceleration scale a₀: **{a0_m_s2:.3g}** m/s² (canonical, not fitted)",
        f"- RAR g†: **{g_dagger_m_s2:.3g}** m/s² (canonical, not fitted)",
        "",
        "## Formulas",
        "",
        "**RAR canonical:**",
        "",
        "```",
        "g_rar = g_bar / (1 - exp(-sqrt(g_bar / g_dagger)))",
        "v_rar = sqrt(g_rar_internal * r)",
        "```",
        "",
        "**MOND simple canonical:**",
        "",
        "```",
        "y = g_bar / a0",
        "nu_simple(y) = 0.5 * (1 + sqrt(1 + 4/y))",
        "g_mond = nu_simple(y) * g_bar",
        "v_mond = sqrt(g_mond_internal * r)",
        "```",
        "",
        "**MOND standard canonical:**",
        "",
        "```",
        "nu_standard(y) = sqrt(0.5 * (1 + sqrt(1 + 4/y^2)))",
        "g_mond = nu_standard(y) * g_bar",
        "```",
        "",
        "Internal acceleration unit: km² s⁻² kpc⁻¹. Conversion to m/s² documented in `src/models/mond_rar.py`.",
        "",
        "## Model comparison",
        "",
        "| model | family | k | RMSE | AIC | BIC |",
        "|-------|--------|---|------|-----|-----|",
    ]
    for r in comparison_rows:
        lines.append(
            f"| {r['model_name']} | {r['model_family']} | {r['parameter_count']} | "
            f"{float(r['rmse_kms']):.4g} | {float(r['aic']):.4g} | {float(r['bic']):.4g} |"
        )
    lines.extend(
        [
            "",
            f"- Best by RMSE: **{best_rmse['model_name']}**",
            f"- Best by AIC: **{best_aic['model_name']}**",
            f"- Best by BIC: **{best_bic['model_name']}**",
            "",
            "## Generated outputs",
            "",
            f"- MOND/RAR profiles: `{table_paths['profiles']}`",
            f"- MOND/RAR metrics: `{table_paths['metrics']}`",
            f"- Stage 4 comparison: `{table_paths['comparison']}`",
            f"- Rotation curve: `{figure_paths['rotation_curve']}`",
            f"- Residuals: `{figure_paths['residuals']}`",
            f"- Comparison figure: `{figure_paths['comparison']}`",
            "",
            "## Status",
            "",
            "- No MOND/RAR parameter fitting performed",
            "- No τ-gradient reconstruction (Stage 5 pending)",
            "- Reproducible via: `python -m src.models.mond_baseline --config configs/ngc2403_radial.yaml`",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_mond_baseline(
    config_path: Path,
    *,
    repo_root: Path | None = None,
) -> dict[str, Path]:
    root = repo_root or REPO_ROOT
    cfg = load_config(config_path)
    mond_cfg = cfg.get("mond_rar_baselines", {})
    if not mond_cfg.get("enabled", True):
        raise ValueError("mond_rar_baselines.enabled is false in config")

    min_sigma = float(mond_cfg.get("min_velocity_uncertainty_kms", 1.0))
    a0 = float(mond_cfg.get("acceleration_scale_m_s2", DEFAULT_A0_M_S2))
    g_dagger = float(mond_cfg.get("g_dagger_m_s2", DEFAULT_A0_M_S2))

    input_profile = _resolve(
        mond_cfg.get("input_profile_csv", "outputs/tables/ngc2403_baryonic_only_profile.csv"),
        root,
    )
    if not input_profile.is_file():
        raise FileNotFoundError(
            f"Baryonic profile not found: {input_profile}. "
            "Run: python -m src.models --config configs/ngc2403_radial.yaml"
        )

    baryonic_metrics_path = _resolve(
        cfg.get("baryonic_only", {}).get(
            "metrics_output_csv", "outputs/tables/ngc2403_baryonic_only_metrics.csv"
        ),
        root,
    )
    halo_metrics_path = _resolve(
        cfg.get("halo_baselines", {}).get(
            "metrics_output_csv", "outputs/tables/ngc2403_halo_model_metrics.csv"
        ),
        root,
    )

    profile_csv = _resolve(
        mond_cfg.get("profiles_output_csv", "outputs/tables/ngc2403_mond_rar_profiles.csv"),
        root,
    )
    metrics_csv = _resolve(
        mond_cfg.get("metrics_output_csv", "outputs/tables/ngc2403_mond_rar_metrics.csv"),
        root,
    )
    comparison_csv = _resolve(
        mond_cfg.get("comparison_output_csv", "outputs/tables/ngc2403_model_comparison_stage4.csv"),
        root,
    )
    report_md = _resolve(
        mond_cfg.get("report_output_md", "outputs/reports/ngc2403_mond_rar_report.md"),
        root,
    )
    fig_cfg = mond_cfg.get("figures", {})
    fig_rotation = _resolve(
        fig_cfg.get("rotation_curve", "outputs/figures/ngc2403_mond_rar_rotation_curve.png"),
        root,
    )
    fig_residuals = _resolve(
        fig_cfg.get("residuals", "outputs/figures/ngc2403_mond_rar_residuals.png"),
        root,
    )
    fig_comparison = _resolve(
        fig_cfg.get("comparison", "outputs/figures/ngc2403_model_comparison_stage4.png"),
        root,
    )

    input_rows = load_csv_rows(input_profile)
    galaxy_id = input_rows[0]["galaxy_id"]
    ml_disk = float(input_rows[0]["ml_disk"])
    ml_bulge = float(input_rows[0]["ml_bulge"])

    models_cfg = mond_cfg.get("models", {})
    enabled_models: list[ModelName] = []
    for key in ("rar_canonical", "mond_simple_canonical", "mond_standard_canonical"):
        if models_cfg.get(key, {}).get("enabled", True):
            enabled_models.append(key)  # type: ignore[arg-type]

    all_profiles: list[dict[str, Any]] = []
    metrics_rows: list[dict[str, Any]] = []
    model_velocities: dict[str, list[float]] = {}

    radius = [float(r["radius_kpc"]) for r in input_rows]
    v_obs = [float(r["v_obs_kms"]) for r in input_rows]
    v_err = [float(r["v_obs_err_kms"]) for r in input_rows]
    v_bar = [float(r["v_bar_kms"]) for r in input_rows]
    sigmas = [effective_velocity_uncertainty(e, min_floor_kms=min_sigma) for e in v_err]

    for model in enabled_models:
        k = int(models_cfg.get(model, {}).get("parameter_count", 0))
        profiles = build_profile_rows(
            input_rows,
            model,
            a0_m_s2=a0,
            g_dagger_m_s2=g_dagger,
            parameter_count=k,
            min_sigma=min_sigma,
        )
        all_profiles.extend(profiles)
        v_model = [float(p["v_model_kms"]) for p in profiles]
        model_velocities[model] = v_model
        notes = f"canonical fixed a0={a0:.3g}, g_dagger={g_dagger:.3g} m/s2; no fitting"
        metrics_rows.append(
            compute_mond_metrics(
                galaxy_id=galaxy_id,
                model_name=model,
                ml_disk=ml_disk,
                ml_bulge=ml_bulge,
                v_obs=v_obs,
                v_model=v_model,
                v_err=v_err,
                radius=radius,
                parameter_count=k,
                acceleration_scale_m_s2=a0,
                min_sigma=min_sigma,
                notes=notes,
            )
        )

    write_csv(profile_csv, all_profiles, MOND_PROFILE_COLUMNS)
    write_csv(metrics_csv, metrics_rows, MOND_METRICS_COLUMNS)

    comparison_rows = build_stage4_comparison(
        baryonic_metrics_path, halo_metrics_path, metrics_rows
    )
    write_csv(comparison_csv, comparison_rows, STAGE4_COMPARISON_COLUMNS)

    v_res_baryonic = [o - b for o, b in zip(v_obs, v_bar, strict=True)]
    plot_mond_rar_rotation_curve(
        fig_rotation,
        radius_kpc=radius,
        v_obs_kms=v_obs,
        v_obs_err_kms=sigmas,
        v_bar_kms=v_bar,
        v_rar_kms=model_velocities.get("rar_canonical", v_bar),
        v_mond_simple_kms=model_velocities.get("mond_simple_canonical", v_bar),
        v_mond_standard_kms=model_velocities.get("mond_standard_canonical", v_bar),
        galaxy_id=galaxy_id,
    )
    plot_mond_rar_residuals(
        fig_residuals,
        radius_kpc=radius,
        v_residual_baryonic=v_res_baryonic,
        v_residual_rar=[
            o - m
            for o, m in zip(v_obs, model_velocities.get("rar_canonical", v_bar), strict=True)
        ],
        v_residual_mond_simple=[
            o - m
            for o, m in zip(
                v_obs, model_velocities.get("mond_simple_canonical", v_bar), strict=True
            )
        ],
        v_residual_mond_standard=[
            o - m
            for o, m in zip(
                v_obs, model_velocities.get("mond_standard_canonical", v_bar), strict=True
            )
        ],
        galaxy_id=galaxy_id,
    )
    plot_mond_rar_model_comparison(
        fig_comparison,
        model_names=[r["model_name"] for r in comparison_rows],
        rmse_values=[float(r["rmse_kms"]) for r in comparison_rows],
        aic_values=[float(r["aic"]) for r in comparison_rows],
        galaxy_id=galaxy_id,
    )

    rel = lambda p: p.relative_to(root) if p.is_relative_to(root) else p
    write_report(
        report_md,
        input_profile=rel(input_profile),
        baryonic_metrics_path=rel(baryonic_metrics_path),
        halo_metrics_path=rel(halo_metrics_path),
        a0_m_s2=a0,
        g_dagger_m_s2=g_dagger,
        ml_disk=ml_disk,
        ml_bulge=ml_bulge,
        min_sigma=min_sigma,
        comparison_rows=comparison_rows,
        figure_paths={
            "rotation_curve": rel(fig_rotation),
            "residuals": rel(fig_residuals),
            "comparison": rel(fig_comparison),
        },
        table_paths={
            "profiles": rel(profile_csv),
            "metrics": rel(metrics_csv),
            "comparison": rel(comparison_csv),
        },
    )

    return {
        "profiles_csv": profile_csv,
        "metrics_csv": metrics_csv,
        "comparison_csv": comparison_csv,
        "report_md": report_md,
        "rotation_curve": fig_rotation,
        "residuals": fig_residuals,
        "comparison": fig_comparison,
    }


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="NGC 2403 MOND/RAR canonical baselines (Stage 4)."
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
        outputs = run_mond_baseline(config_path)
    except (ValueError, FileNotFoundError) as exc:
        print(f"MOND/RAR baseline failed: {exc}", file=sys.stderr)
        return 1

    print("NGC 2403 MOND/RAR baselines (Stage 4) complete.")
    for name, path in outputs.items():
        print(f"  {name}: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
