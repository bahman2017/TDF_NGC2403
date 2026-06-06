"""Radial annulus projection from 2D τ acceleration maps."""

from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from src.tau_map_2d.grid_geometry import GridGeometry, radius_kpc_grid
from src.validation.metrics import effective_velocity_uncertainty

RADIAL_PROFILE_COLUMNS: tuple[str, ...] = (
    "galaxy_id",
    "radius_kpc",
    "n_pixels",
    "a_miss_radial_reference_kms2_per_kpc",
    "a_tau_map_radial_kms2_per_kpc",
    "a_tau_map_std_kms2_per_kpc",
    "v_obs_kms",
    "v_bar_kms",
    "v_model_tau_map_kms",
    "v_residual_kms",
    "v_residual_norm",
    "source_amplitude",
    "K_g_internal",
    "kappa_tau_internal",
    "mu_tau_internal",
    "source_map_type",
    "geometry_source",
    "notes",
)

METRICS_COLUMNS: tuple[str, ...] = (
    "galaxy_id",
    "stage",
    "model_name",
    "n_radial_bins",
    "source_amplitude",
    "K_g_internal",
    "kappa_tau_internal",
    "mu_tau_internal",
    "parameter_count",
    "rmse_kms",
    "mae_kms",
    "chi_square",
    "reduced_chi_square",
    "aic",
    "bic",
    "mean_residual_kms",
    "median_residual_kms",
    "max_abs_residual_kms",
    "radial_accel_rmse",
    "tau_map_min",
    "tau_map_max",
    "tau_map_range",
    "source_map_min",
    "source_map_max",
    "source_map_finite_fraction",
    "frozen_map_sha256",
    "notes",
)

MODEL_NAME = "tau_map_2d"
STAGE = 6


def load_radial_reference(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _interp_reference(radii: Sequence[float], ref_rows: list[dict[str, str]], col: str) -> np.ndarray:
    ref_r = np.array([float(r["radius_kpc"]) for r in ref_rows])
    ref_v = np.array([float(r[col]) for r in ref_rows])
    order = np.argsort(ref_r)
    return np.interp(radii, ref_r[order], ref_v[order])


def annulus_radial_profile(
    a_radial_map: np.ndarray,
    mask: np.ndarray,
    geom: GridGeometry,
    ref_rows: list[dict[str, str]],
    *,
    galaxy_id: str,
    source_amplitude: float,
    K_g: float,
    kappa_tau: float,
    mu_tau: float,
    source_map_type: str,
    min_velocity_uncertainty_kms: float = 1.0,
) -> list[dict[str, Any]]:
    r_grid = radius_kpc_grid(geom)
    ref_radii = sorted({float(r["radius_kpc"]) for r in ref_rows})
    profile: list[dict[str, Any]] = []

    for r_bin in ref_radii:
        dr = geom.pixel_scale_kpc * 0.75
        ann = mask & (np.abs(r_grid - r_bin) <= dr)
        n_pix = int(ann.sum())
        if n_pix == 0:
            continue

        a_tau_vals = a_radial_map[ann]
        a_tau_mean = float(np.nanmean(a_tau_vals))
        a_tau_std = float(np.nanstd(a_tau_vals)) if n_pix > 1 else 0.0

        a_miss = _interp_reference([r_bin], ref_rows, "a_miss_kms2_per_kpc")[0]
        v_obs = _interp_reference([r_bin], ref_rows, "v_obs_kms")[0]
        v_bar = _interp_reference([r_bin], ref_rows, "v_bar_kms")[0]
        v_err = _interp_reference([r_bin], ref_rows, "v_obs_err_kms")[0]

        v_tau2 = max(0.0, r_bin * a_tau_mean)
        v_model = math.sqrt(v_bar**2 + v_tau2)
        v_res = v_obs - v_model
        sigma = effective_velocity_uncertainty(v_err, min_floor_kms=min_velocity_uncertainty_kms)

        profile.append(
            {
                "galaxy_id": galaxy_id,
                "radius_kpc": r_bin,
                "n_pixels": n_pix,
                "a_miss_radial_reference_kms2_per_kpc": a_miss,
                "a_tau_map_radial_kms2_per_kpc": a_tau_mean,
                "a_tau_map_std_kms2_per_kpc": a_tau_std,
                "v_obs_kms": v_obs,
                "v_bar_kms": v_bar,
                "v_model_tau_map_kms": v_model,
                "v_residual_kms": v_res,
                "v_residual_norm": v_res / sigma,
                "source_amplitude": source_amplitude,
                "K_g_internal": K_g,
                "kappa_tau_internal": kappa_tau,
                "mu_tau_internal": mu_tau,
                "source_map_type": source_map_type,
                "geometry_source": geom.geometry_source,
                "notes": "2D τ-map radial annulus mean; not a final TDF claim",
            }
        )
    return profile


def compute_map_metrics(
    profile: list[dict[str, Any]],
    *,
    galaxy_id: str,
    source_amplitude: float,
    K_g: float,
    kappa_tau: float,
    mu_tau: float,
    parameter_count: int,
    tau_map: np.ndarray,
    source_map: np.ndarray,
    frozen_sha256: str,
) -> dict[str, Any]:
    if not profile:
        raise ValueError("Empty radial profile for metrics")

    v_res = [float(r["v_residual_kms"]) for r in profile]
    v_obs = [float(r["v_obs_kms"]) for r in profile]
    v_mod = [float(r["v_model_tau_map_kms"]) for r in profile]
    v_err = [
        effective_velocity_uncertainty(
            float(ref) if False else 1.0,
            min_floor_kms=1.0,
        )
        for ref in v_obs
    ]
    # use v_residual_norm denominator from profile
    sigmas = [abs(float(r["v_residual_kms"]) / float(r["v_residual_norm"])) if float(r["v_residual_norm"]) != 0 else 1.0 for r in profile]

    n = len(v_res)
    rmse = math.sqrt(sum(r**2 for r in v_res) / n)
    mae = sum(abs(r) for r in v_res) / n
    chi2 = sum((r / s) ** 2 for r, s in zip(v_res, sigmas))
    k = parameter_count
    aic = chi2 + 2 * k
    bic = chi2 + k * math.log(max(n, 1))

    a_miss = np.array([float(r["a_miss_radial_reference_kms2_per_kpc"]) for r in profile])
    a_tau = np.array([float(r["a_tau_map_radial_kms2_per_kpc"]) for r in profile])
    accel_rmse = float(np.sqrt(np.mean((a_miss - a_tau) ** 2)))

    finite_src = source_map[np.isfinite(source_map)]
    tau_fin = tau_map[np.isfinite(tau_map)]

    return {
        "galaxy_id": galaxy_id,
        "stage": STAGE,
        "model_name": MODEL_NAME,
        "n_radial_bins": n,
        "source_amplitude": source_amplitude,
        "K_g_internal": K_g,
        "kappa_tau_internal": kappa_tau,
        "mu_tau_internal": mu_tau,
        "parameter_count": parameter_count,
        "rmse_kms": rmse,
        "mae_kms": mae,
        "chi_square": chi2,
        "reduced_chi_square": chi2 / max(1, n - k),
        "aic": aic,
        "bic": bic,
        "mean_residual_kms": sum(v_res) / n,
        "median_residual_kms": sorted(v_res)[n // 2],
        "max_abs_residual_kms": max(abs(r) for r in v_res),
        "radial_accel_rmse": accel_rmse,
        "tau_map_min": float(np.min(tau_fin)),
        "tau_map_max": float(np.max(tau_fin)),
        "tau_map_range": float(np.max(tau_fin) - np.min(tau_fin)),
        "source_map_min": float(np.min(finite_src)),
        "source_map_max": float(np.max(finite_src)),
        "source_map_finite_fraction": float(finite_src.size / source_map.size),
        "frozen_map_sha256": frozen_sha256,
        "notes": "first real 2D τ-map; normalized source; no lensing yet; not final TDF claim",
    }
