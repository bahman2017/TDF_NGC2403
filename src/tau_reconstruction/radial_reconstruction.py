"""Stage 5 raw radial τ-gradient reconstruction pipeline for NGC 2403."""

from __future__ import annotations

import argparse
import csv
import math
import sys
from pathlib import Path
from typing import Any

import yaml

from src.data_ingestion.schemas import compute_accelerations
from src.plotting.radial_diagnostics import (
    plot_tau_gradient,
    plot_tau_missing_acceleration_check,
    plot_tau_profile_raw,
    plot_tau_reconstructed_rotation_check,
)
from src.tau_reconstruction.tau_gradient import (
    GAUGE_TAU_RMIN_ZERO,
    METRICS_COLUMNS,
    MODEL_NAME,
    PROFILE_COLUMNS,
    a_tau_from_gradient,
    integrate_tau_raw_cumulative_trapezoid,
    missing_acceleration_kms2_per_kpc,
    smoothness_second_difference,
    smoothness_total_variation,
    tau_gradient_from_a_miss,
    v_model_from_tau_kms,
    v_tau_squared_kms2,
    validate_k_g,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SOURCE_TAG = "Stage 5 raw τ-gradient reconstruction (no smoothing; no regularization)"
STAGE = 5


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


def build_tau_gradient_profile(
    input_rows: list[dict[str, str]],
    *,
    K_g_internal: float,
    gauge_choice: str,
) -> list[dict[str, float | str | None]]:
    validate_k_g(K_g_internal)

    sorted_rows = sorted(input_rows, key=lambda r: float(r["radius_kpc"]))
    radii: list[float] = []
    a_miss_list: list[float] = []
    base_rows: list[dict[str, float | str]] = []

    for row in sorted_rows:
        radius = float(row["radius_kpc"])
        if radius <= 0 or math.isnan(radius):
            raise ValueError(f"Invalid radius_kpc: {radius}")

        v_obs = float(row["v_obs_kms"])
        v_bar = float(row["v_bar_kms"])
        a_obs = float(row.get("a_obs_kms2_per_kpc", 0))
        a_bar = float(row.get("a_bar_kms2_per_kpc", 0))
        a_miss_csv = row.get("a_miss_kms2_per_kpc")

        if a_obs == 0 or a_bar == 0:
            a_obs, a_bar, a_miss = compute_accelerations(radius, v_obs, v_bar)
        elif a_miss_csv is not None and a_miss_csv != "":
            a_miss = float(a_miss_csv)
        else:
            _, _, a_miss = compute_accelerations(radius, v_obs, v_bar)

        a_miss_check = missing_acceleration_kms2_per_kpc(radius, v_obs, v_bar)
        if not math.isclose(a_miss, a_miss_check, rel_tol=0, abs_tol=1e-6):
            a_miss = a_miss_check

        radii.append(radius)
        a_miss_list.append(a_miss)
        base_rows.append(
            {
                "galaxy_id": row["galaxy_id"],
                "radius_kpc": radius,
                "v_obs_kms": v_obs,
                "v_obs_err_kms": float(row["v_obs_err_kms"]),
                "v_bar_kms": v_bar,
                "a_obs_kms2_per_kpc": a_obs,
                "a_bar_kms2_per_kpc": a_bar,
                "a_miss_kms2_per_kpc": a_miss,
                "ml_disk": float(row["ml_disk"]),
                "ml_bulge": float(row["ml_bulge"]),
                "source": row.get("source", SOURCE_TAG),
            }
        )

    tau_gradients = [tau_gradient_from_a_miss(a, K_g_internal) for a in a_miss_list]
    tau_raw = integrate_tau_raw_cumulative_trapezoid(radii, tau_gradients)

    profile: list[dict[str, float | str | None]] = []
    for i, base in enumerate(base_rows):
        tau_grad = tau_gradients[i]
        a_tau = a_tau_from_gradient(tau_grad, K_g_internal)
        v_tau2 = v_tau_squared_kms2(float(base["radius_kpc"]), a_tau)
        v_model = v_model_from_tau_kms(float(base["v_bar_kms"]), v_tau2)
        v_obs = float(base["v_obs_kms"])

        if v_model is None:
            v_model_out: float | str = ""
            v_res: float | str = ""
        else:
            v_model_out = v_model
            v_res = v_obs - v_model

        profile.append(
            {
                **base,
                "K_g_internal": K_g_internal,
                "tau_gradient_internal_per_kpc": tau_grad,
                "tau_raw_internal": float(tau_raw[i]),
                "a_tau_reconstructed_kms2_per_kpc": a_tau,
                "v_tau_squared_kms2": v_tau2,
                "v_model_from_tau_kms": v_model_out,
                "v_reconstruction_residual_kms": v_res,
                "a_reconstruction_residual_kms2_per_kpc": float(base["a_miss_kms2_per_kpc"]) - a_tau,
                "gauge_choice": gauge_choice,
            }
        )

    return profile


def compute_reconstruction_metrics(
    profile: list[dict[str, float | str | None]],
    *,
    K_g_internal: float,
) -> dict[str, Any]:
    if not profile:
        raise ValueError("Empty profile for metrics")

    galaxy_id = str(profile[0]["galaxy_id"])
    ml_disk = float(profile[0]["ml_disk"])
    ml_bulge = float(profile[0]["ml_bulge"])

    tau_vals = [float(r["tau_raw_internal"]) for r in profile]
    grad_vals = [float(r["tau_gradient_internal_per_kpc"]) for r in profile]
    a_miss_vals = [float(r["a_miss_kms2_per_kpc"]) for r in profile]

    valid_v_residuals: list[float] = []
    for row in profile:
        v_model = row["v_model_from_tau_kms"]
        if v_model == "" or v_model is None:
            continue
        valid_v_residuals.append(float(row["v_reconstruction_residual_kms"]))

    accel_res = [
        abs(float(r["a_reconstruction_residual_kms2_per_kpc"])) for r in profile
    ]

    n_neg_a_miss = sum(1 for a in a_miss_vals if a < 0)
    n_neg_v_tau2 = sum(
        1 for r in profile if float(r["v_tau_squared_kms2"]) < 0
    )
    n_invalid_v = sum(
        1 for r in profile if r["v_model_from_tau_kms"] == "" or r["v_model_from_tau_kms"] is None
    )

    if valid_v_residuals:
        rmse = math.sqrt(sum(r**2 for r in valid_v_residuals) / len(valid_v_residuals))
        max_abs_v = max(abs(r) for r in valid_v_residuals)
    else:
        rmse = float("nan")
        max_abs_v = float("nan")

    return {
        "galaxy_id": galaxy_id,
        "stage": STAGE,
        "model_name": MODEL_NAME,
        "n_points": len(profile),
        "n_valid_velocity_reconstruction_points": len(valid_v_residuals),
        "K_g_internal": K_g_internal,
        "ml_disk": ml_disk,
        "ml_bulge": ml_bulge,
        "tau_min_internal": min(tau_vals),
        "tau_max_internal": max(tau_vals),
        "tau_range_internal": max(tau_vals) - min(tau_vals),
        "tau_gradient_min_internal_per_kpc": min(grad_vals),
        "tau_gradient_max_internal_per_kpc": max(grad_vals),
        "tau_gradient_mean_internal_per_kpc": sum(grad_vals) / len(grad_vals),
        "tau_gradient_median_internal_per_kpc": _median(grad_vals),
        "a_miss_min_kms2_per_kpc": min(a_miss_vals),
        "a_miss_max_kms2_per_kpc": max(a_miss_vals),
        "a_miss_mean_kms2_per_kpc": sum(a_miss_vals) / len(a_miss_vals),
        "a_miss_median_kms2_per_kpc": _median(a_miss_vals),
        "reconstruction_rmse_kms": rmse,
        "reconstruction_max_abs_residual_kms": max_abs_v,
        "reconstruction_accel_max_abs_residual": max(accel_res) if accel_res else 0.0,
        "n_negative_a_miss_points": n_neg_a_miss,
        "n_negative_v_tau_squared_points": n_neg_v_tau2,
        "n_invalid_v_model_points": n_invalid_v,
        "smoothness_total_variation_raw": smoothness_total_variation(tau_vals),
        "smoothness_second_difference_raw": smoothness_second_difference(tau_vals),
        "notes": (
            "raw direct τ-gradient reconstruction; no smoothing; no regularization; "
            "no 2D τ-map; no lensing; not a final TDF claim"
        ),
    }


def _median(values: list[float]) -> float:
    if not values:
        return float("nan")
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return 0.5 * (ordered[mid - 1] + ordered[mid])


def _rel_path(path: Path, repo_root: Path) -> str:
    try:
        return str(path.relative_to(repo_root))
    except ValueError:
        return str(path)


def write_report(
    path: Path,
    *,
    tau_cfg: dict[str, Any],
    profile: list[dict[str, float | str | None]],
    metrics: dict[str, Any],
    input_csv: Path,
    profile_csv: Path,
    metrics_csv: Path,
    figures: dict[str, Path],
    repo_root: Path,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    K_g = float(tau_cfg["K_g_internal"])
    gauge = tau_cfg.get("gauge_choice", GAUGE_TAU_RMIN_ZERO)
    radii = [float(r["radius_kpc"]) for r in profile]

    lines = [
        "# NGC 2403 raw τ-gradient reconstruction report (Stage 5)",
        "",
        "## Scope",
        "",
        "This stage performs a **direct raw reconstruction** of the radial τ-gradient from the",
        "baryonic missing acceleration profile. No smoothing, regularization, or free τ",
        "parameters were applied.",
        "",
        "The MOND/RAR baseline provides an additional non-halo comparison against which",
        "later τ-geometry reconstructions can be evaluated. **This report does not support",
        "a final TDF claim.** Raw τ reconstruction is not compared as a victory over NFW or",
        "as evidence against dark matter.",
        "",
        "## Input",
        "",
        f"- Profile CSV: `{_rel_path(input_csv, repo_root)}`",
        f"- Fixed M/L: disk = {metrics['ml_disk']}, bulge = {metrics['ml_bulge']}",
        f"- K_g_internal = {K_g} (normalization convention; rescales dτ/dr and τ only)",
        f"- Gauge: τ(r_min) = 0 (`{gauge}`)",
        f"- Integration: {tau_cfg.get('integration_method', 'cumulative_trapezoid')}",
        "",
        "## Reconstruction equations",
        "",
        r"$$a_{\mathrm{miss}}(r) = \frac{v_{\mathrm{obs}}^2(r) - v_{\mathrm{bar}}^2(r)}{r}$$",
        "",
        r"$$a_{\mathrm{miss}}(r) = K_g \frac{d\tau}{dr} \quad\Rightarrow\quad \frac{d\tau}{dr} = \frac{a_{\mathrm{miss}}}{K_g}$$",
        "",
        r"$$\tau(r) = \int_{r_{\min}}^r \frac{d\tau}{dr}\, dr \quad \text{(cumulative trapezoid, } \tau(r_{\min})=0\text{)}$$",
        "",
        r"$$a_\tau = K_g \frac{d\tau}{dr}, \quad v_\tau^2 = r\, a_\tau, \quad v_{\mathrm{model}} = \sqrt{v_{\mathrm{bar}}^2 + v_\tau^2}$$",
        "",
        "Changing K_g rescales dτ/dr and τ but does not change the reconstructed acceleration",
        "K_g dτ/dr.",
        "",
        "## Data summary",
        "",
        f"- Row count: {metrics['n_points']}",
        f"- Radius range: {min(radii):.2f} – {max(radii):.2f} kpc",
        "",
        "## τ-gradient statistics",
        "",
        f"- Min: {metrics['tau_gradient_min_internal_per_kpc']:.6g} (internal/kpc)",
        f"- Max: {metrics['tau_gradient_max_internal_per_kpc']:.6g} (internal/kpc)",
        f"- Mean: {metrics['tau_gradient_mean_internal_per_kpc']:.6g} (internal/kpc)",
        f"- Median: {metrics['tau_gradient_median_internal_per_kpc']:.6g} (internal/kpc)",
        "",
        "## Raw τ profile",
        "",
        f"- τ_min: {metrics['tau_min_internal']:.6g}",
        f"- τ_max: {metrics['tau_max_internal']:.6g}",
        f"- τ range: {metrics['tau_range_internal']:.6g}",
        "",
        "## Missing acceleration",
        "",
        f"- Negative a_miss points: {metrics['n_negative_a_miss_points']}",
        f"- a_miss min: {metrics['a_miss_min_kms2_per_kpc']:.6g}",
        f"- a_miss max: {metrics['a_miss_max_kms2_per_kpc']:.6g}",
        "",
        "## Reconstruction check",
        "",
        f"- Valid velocity reconstruction points: {metrics['n_valid_velocity_reconstruction_points']}",
        f"- Reconstruction RMSE (km/s): {metrics['reconstruction_rmse_kms']:.6g}",
        f"- Max |velocity residual| (km/s): {metrics['reconstruction_max_abs_residual_kms']:.6g}",
        f"- Max |acceleration residual|: {metrics['reconstruction_accel_max_abs_residual']:.6g}",
        f"- Negative v_tau² points: {metrics['n_negative_v_tau_squared_points']}",
        f"- Invalid v_model points: {metrics['n_invalid_v_model_points']}",
        "",
        "## Raw smoothness diagnostics (not used for fitting)",
        "",
        f"- Total variation of τ: {metrics['smoothness_total_variation_raw']:.6g}",
        f"- Second-difference measure: {metrics['smoothness_second_difference_raw']:.6g}",
        "",
        "## Explicit exclusions",
        "",
        "- **No smoothing** was applied to τ.",
        "- **No regularization** was applied.",
        "- **No 2D τ-map** was generated.",
        "- **No lensing prediction** was generated.",
        "- **No MOND/RAR or halo parameters** were refitted.",
        "- Later stages may apply smoothing and 2D mapping; this is **not a final TDF claim**.",
        "",
        "## Generated outputs",
        "",
        f"- Profile: `{_rel_path(profile_csv, repo_root)}`",
        f"- Metrics: `{_rel_path(metrics_csv, repo_root)}`",
        f"- τ-gradient figure: `{_rel_path(figures['tau_gradient'], repo_root)}`",
        f"- τ profile figure: `{_rel_path(figures['tau_profile_raw'], repo_root)}`",
        f"- Rotation check: `{_rel_path(figures['rotation_check'], repo_root)}`",
        f"- Missing acceleration check: `{_rel_path(figures['missing_acceleration_check'], repo_root)}`",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def run_tau_reconstruction(
    config_path: Path,
    *,
    repo_root: Path | None = None,
) -> dict[str, Path]:
    root = repo_root or REPO_ROOT
    cfg = load_config(config_path)
    tau_cfg = cfg.get("tau_reconstruction", {})
    if not tau_cfg.get("enabled", True):
        raise RuntimeError("tau_reconstruction.enabled is false in config")

    input_csv = _resolve(tau_cfg["input_profile_csv"], root)
    if not input_csv.is_file():
        raise FileNotFoundError(
            f"Stage 2 baryonic profile not found: {input_csv}\n"
            "Run: python -m src.models --config configs/ngc2403_radial.yaml"
        )

    K_g = float(tau_cfg.get("K_g_internal", 1.0))
    gauge = str(tau_cfg.get("gauge_choice", GAUGE_TAU_RMIN_ZERO))
    if tau_cfg.get("smoothing_enabled", False):
        raise RuntimeError("Stage 5 does not support smoothing; set smoothing_enabled: false")
    if tau_cfg.get("regularization_enabled", False):
        raise RuntimeError(
            "Stage 5 does not support regularization; set regularization_enabled: false"
        )

    input_rows = load_csv_rows(input_csv)
    profile = build_tau_gradient_profile(input_rows, K_g_internal=K_g, gauge_choice=gauge)
    metrics = compute_reconstruction_metrics(profile, K_g_internal=K_g)

    profile_csv = _resolve(tau_cfg["gradient_profile_output_csv"], root)
    metrics_csv = _resolve(tau_cfg["metrics_output_csv"], root)
    report_md = _resolve(tau_cfg["report_output_md"], root)
    fig_cfg = tau_cfg.get("figures", {})

    write_csv(profile_csv, profile, PROFILE_COLUMNS)
    write_csv(metrics_csv, [metrics], METRICS_COLUMNS)

    figures = {
        "tau_gradient": _resolve(fig_cfg["tau_gradient"], root),
        "tau_profile_raw": _resolve(fig_cfg["tau_profile_raw"], root),
        "rotation_check": _resolve(fig_cfg["rotation_check"], root),
        "missing_acceleration_check": _resolve(fig_cfg["missing_acceleration_check"], root),
    }

    galaxy_id = str(profile[0]["galaxy_id"])
    radii = [float(r["radius_kpc"]) for r in profile]
    plot_tau_gradient(
        figures["tau_gradient"],
        radius_kpc=radii,
        tau_gradient=[float(r["tau_gradient_internal_per_kpc"]) for r in profile],
        galaxy_id=galaxy_id,
    )
    plot_tau_profile_raw(
        figures["tau_profile_raw"],
        radius_kpc=radii,
        tau_raw=[float(r["tau_raw_internal"]) for r in profile],
        galaxy_id=galaxy_id,
    )
    plot_tau_reconstructed_rotation_check(
        figures["rotation_check"],
        radius_kpc=radii,
        v_obs_kms=[float(r["v_obs_kms"]) for r in profile],
        v_obs_err_kms=[float(r["v_obs_err_kms"]) for r in profile],
        v_bar_kms=[float(r["v_bar_kms"]) for r in profile],
        v_model_from_tau_kms=[
            float(r["v_model_from_tau_kms"]) if r["v_model_from_tau_kms"] != "" else float("nan")
            for r in profile
        ],
        galaxy_id=galaxy_id,
    )
    plot_tau_missing_acceleration_check(
        figures["missing_acceleration_check"],
        radius_kpc=radii,
        a_miss_kms2_per_kpc=[float(r["a_miss_kms2_per_kpc"]) for r in profile],
        a_tau_kms2_per_kpc=[float(r["a_tau_reconstructed_kms2_per_kpc"]) for r in profile],
        galaxy_id=galaxy_id,
    )

    write_report(
        report_md,
        tau_cfg=tau_cfg,
        profile=profile,
        metrics=metrics,
        input_csv=input_csv,
        profile_csv=profile_csv,
        metrics_csv=metrics_csv,
        figures=figures,
        repo_root=root,
    )

    return {
        "profile_csv": profile_csv,
        "metrics_csv": metrics_csv,
        "report_md": report_md,
        **figures,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="NGC 2403 Stage 5 raw τ-gradient reconstruction"
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=REPO_ROOT / "configs/ngc2403_radial.yaml",
        help="Path to radial pipeline YAML config",
    )
    args = parser.parse_args(argv)

    try:
        outputs = run_tau_reconstruction(args.config)
    except FileNotFoundError as exc:
        print(exc, file=sys.stderr)
        return 1
    except (ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print("NGC 2403 raw τ-gradient reconstruction (Stage 5) complete.")
    for key, path in outputs.items():
        print(f"  {key}: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
