"""Stage 3 NFW and Burkert halo baseline fitting for NGC 2403."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import Any

import yaml

from src.models.halo_fitting import (
    HALO_METRICS_COLUMNS,
    HALO_PROFILE_COLUMNS,
    build_halo_profile_rows,
    compute_halo_metrics,
    fit_halo_model,
    prepare_fit_data,
)
from src.plotting.radial_diagnostics import (
    plot_halo_model_comparison,
    plot_halo_residuals,
    plot_halo_rotation_curve,
)

REPO_ROOT = Path(__file__).resolve().parents[2]

COMPARISON_COLUMNS: tuple[str, ...] = (
    "galaxy_id",
    "stage",
    "model_name",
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

SOURCE_TAG = "Stage 3 halo baselines (effective NFW/Burkert velocity forms)"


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


def load_baryonic_metrics(path: Path) -> dict[str, str]:
    with path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    if len(rows) != 1:
        raise ValueError(f"Expected one baryonic metrics row in {path}")
    return rows[0]


def build_comparison_table(
    baryonic_metrics: dict[str, str],
    halo_metrics_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    rows.append(
        {
            "galaxy_id": baryonic_metrics["galaxy_id"],
            "stage": "2",
            "model_name": baryonic_metrics["model_name"],
            "parameter_count": int(float(baryonic_metrics["parameter_count"])),
            "ml_disk": float(baryonic_metrics["ml_disk"]),
            "ml_bulge": float(baryonic_metrics["ml_bulge"]),
            "rmse_kms": float(baryonic_metrics["rmse_kms"]),
            "mae_kms": float(baryonic_metrics["mae_kms"]),
            "chi_square": float(baryonic_metrics["chi_square"]),
            "reduced_chi_square": float(baryonic_metrics["reduced_chi_square"]),
            "aic": float(baryonic_metrics["aic"]),
            "bic": float(baryonic_metrics["bic"]),
            "notes": "fixed M/L from Stage 2; not refitted",
        }
    )
    for hm in halo_metrics_rows:
        rows.append(
            {
                "galaxy_id": hm["galaxy_id"],
                "stage": "3",
                "model_name": hm["model_name"],
                "parameter_count": int(hm["parameter_count"]),
                "ml_disk": float(hm["ml_disk"]),
                "ml_bulge": float(hm["ml_bulge"]),
                "rmse_kms": float(hm["rmse_kms"]),
                "mae_kms": float(hm["mae_kms"]),
                "chi_square": float(hm["chi_square"]),
                "reduced_chi_square": float(hm["reduced_chi_square"]),
                "aic": float(hm["aic"]),
                "bic": float(hm["bic"]),
                "notes": f"v_scale={hm['param_v_scale_kms']:.3g}, r_scale={hm['param_r_scale_kpc']:.3g} kpc",
            }
        )

    best_aic = min(float(r["aic"]) for r in rows)
    best_bic = min(float(r["bic"]) for r in rows)
    for r in rows:
        r["delta_aic_vs_best"] = float(r["aic"]) - best_aic
        r["delta_bic_vs_best"] = float(r["bic"]) - best_bic
    return rows


def write_report(
    path: Path,
    *,
    cfg: dict[str, Any],
    halo_cfg: dict[str, Any],
    input_profile: Path,
    baryonic_metrics_path: Path,
    fit_summaries: list[dict[str, Any]],
    comparison_rows: list[dict[str, Any]],
    figure_paths: dict[str, Path],
    table_paths: dict[str, Path],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    min_sigma = float(halo_cfg.get("min_velocity_uncertainty_kms", 1.0))
    ml_disk = float(fit_summaries[0]["ml_disk"]) if fit_summaries else 0.5
    ml_bulge = float(fit_summaries[0]["ml_bulge"]) if fit_summaries else 0.5

    best_rmse = min(comparison_rows, key=lambda r: float(r["rmse_kms"]))
    best_aic = min(comparison_rows, key=lambda r: float(r["aic"]))
    best_bic = min(comparison_rows, key=lambda r: float(r["bic"]))

    lines = [
        "# NGC 2403 halo baselines report (Stage 3)",
        "",
        "The NFW and Burkert baselines provide standard halo-model comparisons against "
        "which later τ-geometry reconstructions can be evaluated.",
        "",
        "**Standard halo-baseline stage only.** No τ reconstruction, no MOND/RAR, and "
        "no final TDF claim is supported here.",
        "",
        "## Input",
        "",
        f"- Baryonic profile: `{input_profile}`",
        f"- Baryonic metrics (reused): `{baryonic_metrics_path}`",
        f"- Fixed disk M/L: **{ml_disk}** (not refitted)",
        f"- Fixed bulge M/L: **{ml_bulge}** (not refitted)",
        f"- Velocity uncertainty floor: **{min_sigma}** km/s",
        "",
        "## Effective halo velocity forms",
        "",
        "Two-parameter effective velocity profiles (not cosmological c–M constrained halos):",
        "",
        "**NFW:**",
        "",
        "```",
        "x = r / r_s",
        "f_NFW(x) = [ln(1 + x) - x / (1 + x)] / x",
        "v_NFW(r) = v_scale * sqrt(max(0, f_NFW(x)))",
        "```",
        "",
        "`param_r_scale_kpc` in outputs denotes **r_s_kpc** for NFW.",
        "",
        "**Burkert:**",
        "",
        "```",
        "x = r / r_core",
        "f_Burkert(x) = [ln((1+x)^2(1+x^2)) - 2 arctan(x)] / x",
        "v_Burkert(r) = v_scale * sqrt(max(0, f_Burkert(x)))",
        "```",
        "",
        "`param_r_scale_kpc` denotes **r_core_kpc** for Burkert.",
        "",
        "Total model velocity: `v_model = sqrt(v_bar^2 + v_halo^2)`.",
        "",
        "## Fitted parameters",
        "",
    ]
    for s in fit_summaries:
        r_label = "r_s_kpc" if s["model_name"] == "nfw" else "r_core_kpc"
        lines.extend(
            [
                f"### {s['model_name']}",
                "",
                f"- v_scale_kms: {s['param_v_scale_kms']:.6g}",
                f"- {r_label}: {s['param_r_scale_kpc']:.6g}",
                f"- chi_square: {s['chi_square']:.6g}",
                f"- optimizer: status {s['optimizer_status']} — {s['optimizer_message']}",
                "",
            ]
        )

    lines.extend(["## Model comparison", "", "| model | k | RMSE | χ² | AIC | BIC |", "|-------|---|------|----|-----|-----|"])
    for r in comparison_rows:
        lines.append(
            f"| {r['model_name']} | {r['parameter_count']} | {float(r['rmse_kms']):.4g} | "
            f"{float(r['chi_square']):.4g} | {float(r['aic']):.4g} | {float(r['bic']):.4g} |"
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
            f"- Halo profiles: `{table_paths['profiles']}`",
            f"- Halo metrics: `{table_paths['metrics']}`",
            f"- Stage 3 comparison: `{table_paths['comparison']}`",
            f"- Rotation curve figure: `{figure_paths['rotation_curve']}`",
            f"- Residuals figure: `{figure_paths['residuals']}`",
            f"- Comparison figure: `{figure_paths['comparison']}`",
            "",
            "## Status",
            "",
            "- No MOND/RAR baseline (Stage 4 pending)",
            "- No τ-gradient reconstruction (Stage 5 pending)",
            "- This report is reproducible via:",
            "  `python -m src.models.halo_baselines --config configs/ngc2403_radial.yaml`",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_halo_baselines(
    config_path: Path,
    *,
    repo_root: Path | None = None,
) -> dict[str, Path]:
    root = repo_root or REPO_ROOT
    cfg = load_config(config_path)
    halo_cfg = cfg.get("halo_baselines", {})
    if not halo_cfg.get("enabled", True):
        raise ValueError("halo_baselines.enabled is false in config")

    min_sigma = float(halo_cfg.get("min_velocity_uncertainty_kms", 1.0))
    input_profile = _resolve(
        halo_cfg.get("input_profile_csv", "outputs/tables/ngc2403_baryonic_only_profile.csv"),
        root,
    )
    baryonic_metrics_path = _resolve(
        cfg.get("baryonic_only", {}).get(
            "metrics_output_csv", "outputs/tables/ngc2403_baryonic_only_metrics.csv"
        ),
        root,
    )

    if not input_profile.is_file():
        raise FileNotFoundError(
            f"Baryonic profile not found: {input_profile}. "
            "Run: python -m src.models --config configs/ngc2403_radial.yaml"
        )
    if not baryonic_metrics_path.is_file():
        raise FileNotFoundError(
            f"Baryonic metrics not found: {baryonic_metrics_path}. "
            "Run: python -m src.models --config configs/ngc2403_radial.yaml"
        )

    profile_csv = _resolve(
        halo_cfg.get("profiles_output_csv", "outputs/tables/ngc2403_halo_model_profiles.csv"),
        root,
    )
    metrics_csv = _resolve(
        halo_cfg.get("metrics_output_csv", "outputs/tables/ngc2403_halo_model_metrics.csv"),
        root,
    )
    comparison_csv = _resolve(
        halo_cfg.get("comparison_output_csv", "outputs/tables/ngc2403_model_comparison_stage3.csv"),
        root,
    )
    report_md = _resolve(
        halo_cfg.get("report_output_md", "outputs/reports/ngc2403_halo_baselines_report.md"),
        root,
    )
    fig_cfg = halo_cfg.get("figures", {})
    fig_rotation = _resolve(
        fig_cfg.get("rotation_curve", "outputs/figures/ngc2403_halo_rotation_curve.png"),
        root,
    )
    fig_residuals = _resolve(
        fig_cfg.get("residuals", "outputs/figures/ngc2403_halo_residuals.png"),
        root,
    )
    fig_comparison = _resolve(
        fig_cfg.get("comparison", "outputs/figures/ngc2403_halo_model_comparison.png"),
        root,
    )

    input_rows = load_csv_rows(input_profile)
    fit_data = prepare_fit_data(input_rows, min_velocity_uncertainty_kms=min_sigma)

    all_profile_rows: list[dict[str, Any]] = []
    halo_metrics_dicts: list[dict[str, Any]] = []
    fit_summaries: list[dict[str, Any]] = []
    fitted_models: dict[str, list[float]] = {}

    models_cfg = halo_cfg.get("models", {})
    for model_key in ("nfw", "burkert"):
        model_cfg = models_cfg.get(model_key, {})
        if not model_cfg.get("enabled", True):
            continue
        r_key = "r_s_kpc" if model_key == "nfw" else "r_core_kpc"
        bounds = {
            "v_scale_kms": model_cfg["bounds"]["v_scale_kms"],
            r_key: model_cfg["bounds"][r_key],
        }
        initial_guesses = [
            {"v_scale_kms": g["v_scale_kms"], r_key: g[r_key]}
            for g in model_cfg.get("initial_guesses", [])
        ]

        fit, v_halo, v_model = fit_halo_model(
            fit_data,
            model_key,  # type: ignore[arg-type]
            initial_guesses=initial_guesses,
            bounds=bounds,
            parameter_count=int(model_cfg.get("parameter_count", 2)),
        )
        metrics = compute_halo_metrics(
            fit_data,
            model_key,
            v_model_kms=v_model,
            fit=fit,
            parameter_count=int(model_cfg.get("parameter_count", 2)),
        )
        md = metrics.as_dict()
        halo_metrics_dicts.append(md)
        fit_summaries.append(md)
        fitted_models[model_key] = v_model

        profile_rows = build_halo_profile_rows(
            fit_data,
            model_key,
            v_halo_kms_list=v_halo,
            v_model_kms_list=v_model,
            fit=fit,
            source=SOURCE_TAG,
        )
        all_profile_rows.extend(profile_rows)

    write_csv(profile_csv, all_profile_rows, HALO_PROFILE_COLUMNS)
    write_csv(metrics_csv, halo_metrics_dicts, HALO_METRICS_COLUMNS)

    baryonic_metrics = load_baryonic_metrics(baryonic_metrics_path)
    comparison_rows = build_comparison_table(baryonic_metrics, halo_metrics_dicts)
    write_csv(comparison_csv, comparison_rows, COMPARISON_COLUMNS)

    sigmas = fit_data.sigmas
    v_baryonic = fit_data.v_bar_kms
    v_residual_baryonic = [o - b for o, b in zip(fit_data.v_obs_kms, v_baryonic, strict=True)]

    if "nfw" in fitted_models and "burkert" in fitted_models:
        plot_halo_rotation_curve(
            fig_rotation,
            radius_kpc=fit_data.radius_kpc,
            v_obs_kms=fit_data.v_obs_kms,
            v_obs_err_kms=sigmas,
            v_bar_kms=v_baryonic,
            v_nfw_kms=fitted_models["nfw"],
            v_burkert_kms=fitted_models["burkert"],
            galaxy_id=fit_data.galaxy_id,
        )
        v_res_nfw = [o - m for o, m in zip(fit_data.v_obs_kms, fitted_models["nfw"], strict=True)]
        v_res_burkert = [
            o - m for o, m in zip(fit_data.v_obs_kms, fitted_models["burkert"], strict=True)
        ]
        plot_halo_residuals(
            fig_residuals,
            radius_kpc=fit_data.radius_kpc,
            v_residual_baryonic=v_residual_baryonic,
            v_residual_nfw=v_res_nfw,
            v_residual_burkert=v_res_burkert,
            galaxy_id=fit_data.galaxy_id,
        )

    model_names = [r["model_name"] for r in comparison_rows]
    rmse_vals = [float(r["rmse_kms"]) for r in comparison_rows]
    aic_vals = [float(r["aic"]) for r in comparison_rows]
    plot_halo_model_comparison(
        fig_comparison,
        model_names=model_names,
        rmse_values=rmse_vals,
        aic_values=aic_vals,
        galaxy_id=fit_data.galaxy_id,
    )

    rel = lambda p: p.relative_to(root) if p.is_relative_to(root) else p
    write_report(
        report_md,
        cfg=cfg,
        halo_cfg=halo_cfg,
        input_profile=rel(input_profile),
        baryonic_metrics_path=rel(baryonic_metrics_path),
        fit_summaries=fit_summaries,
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
        description="NGC 2403 NFW/Burkert halo baselines (Stage 3)."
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
        outputs = run_halo_baselines(config_path)
    except (ValueError, FileNotFoundError, RuntimeError) as exc:
        print(f"Halo baseline analysis failed: {exc}", file=sys.stderr)
        return 1

    print("NGC 2403 halo baselines (Stage 3) complete.")
    for name, path in outputs.items():
        print(f"  {name}: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
