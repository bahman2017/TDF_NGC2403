"""Halo model fitting in velocity space (Stage 3)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

from src.fitting.optimizers import FitResult, fit_least_squares_multi_start
from src.models.halo_profiles import (
    ModelName,
    linear_to_log10,
    r_scale_param_name,
    v_halo_kms,
    v_total_kms,
)
from src.validation.metrics import effective_velocity_uncertainty, _median


@dataclass(frozen=True)
class HaloFitData:
    galaxy_id: str
    radius_kpc: list[float]
    v_obs_kms: list[float]
    v_bar_kms: list[float]
    v_obs_err_kms: list[float]
    ml_disk: float
    ml_bulge: float
    sigmas: list[float]


@dataclass(frozen=True)
class HaloModelMetrics:
    galaxy_id: str
    model_name: str
    ml_disk: float
    ml_bulge: float
    n_points: int
    parameter_count: int
    param_v_scale_kms: float
    param_r_scale_kpc: float
    rmse_kms: float
    mae_kms: float
    weighted_rmse_kms: float
    chi_square: float
    reduced_chi_square: float
    aic: float
    bic: float
    mean_residual_kms: float
    median_residual_kms: float
    max_abs_residual_kms: float
    mean_frac_model_residual: float
    median_frac_model_residual: float
    min_radius_kpc: float
    max_radius_kpc: float
    optimizer_status: int
    optimizer_message: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "galaxy_id": self.galaxy_id,
            "model_name": self.model_name,
            "ml_disk": self.ml_disk,
            "ml_bulge": self.ml_bulge,
            "n_points": self.n_points,
            "parameter_count": self.parameter_count,
            "param_v_scale_kms": self.param_v_scale_kms,
            "param_r_scale_kpc": self.param_r_scale_kpc,
            "rmse_kms": self.rmse_kms,
            "mae_kms": self.mae_kms,
            "weighted_rmse_kms": self.weighted_rmse_kms,
            "chi_square": self.chi_square,
            "reduced_chi_square": self.reduced_chi_square,
            "aic": self.aic,
            "bic": self.bic,
            "mean_residual_kms": self.mean_residual_kms,
            "median_residual_kms": self.median_residual_kms,
            "max_abs_residual_kms": self.max_abs_residual_kms,
            "mean_frac_model_residual": self.mean_frac_model_residual,
            "median_frac_model_residual": self.median_frac_model_residual,
            "min_radius_kpc": self.min_radius_kpc,
            "max_radius_kpc": self.max_radius_kpc,
            "optimizer_status": self.optimizer_status,
            "optimizer_message": self.optimizer_message,
        }


HALO_METRICS_COLUMNS: tuple[str, ...] = (
    "galaxy_id",
    "model_name",
    "ml_disk",
    "ml_bulge",
    "n_points",
    "parameter_count",
    "param_v_scale_kms",
    "param_r_scale_kpc",
    "rmse_kms",
    "mae_kms",
    "weighted_rmse_kms",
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
    "optimizer_status",
    "optimizer_message",
)


HALO_PROFILE_COLUMNS: tuple[str, ...] = (
    "galaxy_id",
    "model_name",
    "radius_kpc",
    "v_obs_kms",
    "v_obs_err_kms",
    "v_bar_kms",
    "v_halo_kms",
    "v_model_kms",
    "v_residual_kms",
    "v_residual_norm",
    "a_obs_kms2_per_kpc",
    "a_bar_kms2_per_kpc",
    "a_halo_kms2_per_kpc",
    "a_model_kms2_per_kpc",
    "a_residual_kms2_per_kpc",
    "ml_disk",
    "ml_bulge",
    "param_v_scale_kms",
    "param_r_scale_kpc",
    "source",
)


def prepare_fit_data(
    rows: list[dict[str, str | float]],
    *,
    min_velocity_uncertainty_kms: float,
) -> HaloFitData:
    if not rows:
        raise ValueError("No input rows for halo fitting")
    radius = [float(r["radius_kpc"]) for r in rows]
    v_obs = [float(r["v_obs_kms"]) for r in rows]
    v_bar = [float(r["v_bar_kms"]) for r in rows]
    v_err = [float(r["v_obs_err_kms"]) for r in rows]
    sigmas = [
        effective_velocity_uncertainty(e, min_floor_kms=min_velocity_uncertainty_kms)
        for e in v_err
    ]
    return HaloFitData(
        galaxy_id=str(rows[0]["galaxy_id"]),
        radius_kpc=radius,
        v_obs_kms=v_obs,
        v_bar_kms=v_bar,
        v_obs_err_kms=v_err,
        ml_disk=float(rows[0]["ml_disk"]),
        ml_bulge=float(rows[0]["ml_bulge"]),
        sigmas=sigmas,
    )


def _model_velocities(
    data: HaloFitData,
    model: ModelName,
    v_scale_kms: float,
    r_scale_kpc: float,
) -> tuple[list[float], list[float]]:
    v_halo: list[float] = []
    v_model: list[float] = []
    for r, v_bar in zip(data.radius_kpc, data.v_bar_kms, strict=True):
        v_h = v_halo_kms(r, model, v_scale_kms=v_scale_kms, r_scale_kpc=r_scale_kpc)
        v_halo.append(v_h)
        v_model.append(v_total_kms(v_bar, v_h))
    return v_halo, v_model


def fit_halo_model(
    data: HaloFitData,
    model: ModelName,
    *,
    initial_guesses: list[dict[str, float]],
    bounds: dict[str, list[float]],
    parameter_count: int = 2,
) -> tuple[FitResult, list[float], list[float]]:
    v_lo, v_hi = bounds["v_scale_kms"]
    r_key = r_scale_param_name(model)
    r_lo, r_hi = bounds[r_key]

    log_guesses = [
        (linear_to_log10(g["v_scale_kms"]), linear_to_log10(g[r_key]))
        for g in initial_guesses
    ]
    log_bounds = (
        (math.log10(v_lo), math.log10(v_hi)),
        (math.log10(r_lo), math.log10(r_hi)),
    )

    radius = np.array(data.radius_kpc, dtype=float)
    v_obs = np.array(data.v_obs_kms, dtype=float)
    v_bar = np.array(data.v_bar_kms, dtype=float)
    sigmas = np.array(data.sigmas, dtype=float)

    def residual_fn(log_params: np.ndarray) -> np.ndarray:
        v_scale = 10.0 ** float(log_params[0])
        r_scale = 10.0 ** float(log_params[1])
        v_halo_arr = np.array(
            [v_halo_kms(r, model, v_scale_kms=v_scale, r_scale_kpc=r_scale) for r in radius]
        )
        v_model = np.sqrt(v_bar * v_bar + v_halo_arr * v_halo_arr)
        return (v_obs - v_model) / sigmas

    fit = fit_least_squares_multi_start(
        residual_fn,
        initial_log_guesses=log_guesses,
        log_bounds=log_bounds,
    )
    v_halo, v_model = _model_velocities(
        data, model, fit.v_scale_kms, fit.r_scale_kpc
    )
    return fit, v_halo, v_model


def compute_halo_metrics(
    data: HaloFitData,
    model_name: str,
    *,
    v_model_kms: list[float],
    fit: FitResult,
    parameter_count: int,
) -> HaloModelMetrics:
    n = len(data.v_obs_kms)
    residuals = [o - m for o, m in zip(data.v_obs_kms, v_model_kms, strict=True)]
    frac_res = [
        (o - m) / o if o != 0 else float("nan")
        for o, m in zip(data.v_obs_kms, v_model_kms, strict=True)
    ]

    sq = [r * r for r in residuals]
    rmse = math.sqrt(sum(sq) / n)
    mae = sum(abs(r) for r in residuals) / n
    weighted_sq = sum((r / s) ** 2 for r, s in zip(residuals, data.sigmas, strict=True))
    chi_square = weighted_sq
    weighted_rmse = math.sqrt(chi_square / n)

    k = parameter_count
    aic = chi_square + 2 * k
    bic = chi_square + k * math.log(n)
    reduced_chi_square = chi_square / max(1, n - k)

    return HaloModelMetrics(
        galaxy_id=data.galaxy_id,
        model_name=model_name,
        ml_disk=data.ml_disk,
        ml_bulge=data.ml_bulge,
        n_points=n,
        parameter_count=k,
        param_v_scale_kms=fit.v_scale_kms,
        param_r_scale_kpc=fit.r_scale_kpc,
        rmse_kms=rmse,
        mae_kms=mae,
        weighted_rmse_kms=weighted_rmse,
        chi_square=chi_square,
        reduced_chi_square=reduced_chi_square,
        aic=aic,
        bic=bic,
        mean_residual_kms=sum(residuals) / n,
        median_residual_kms=_median(residuals),
        max_abs_residual_kms=max(abs(r) for r in residuals),
        mean_frac_model_residual=sum(frac_res) / n,
        median_frac_model_residual=_median(frac_res),
        min_radius_kpc=min(data.radius_kpc),
        max_radius_kpc=max(data.radius_kpc),
        optimizer_status=fit.optimizer_status,
        optimizer_message=fit.optimizer_message,
    )


def build_halo_profile_rows(
    data: HaloFitData,
    model_name: str,
    *,
    v_halo_kms_list: list[float],
    v_model_kms_list: list[float],
    fit: FitResult,
    source: str,
) -> list[dict[str, float | str]]:
    rows: list[dict[str, float | str]] = []
    for i, r in enumerate(data.radius_kpc):
        if r <= 0:
            raise ValueError(f"Invalid radius_kpc: {r}")
        v_obs = data.v_obs_kms[i]
        v_bar = data.v_bar_kms[i]
        v_h = v_halo_kms_list[i]
        v_mod = v_model_kms_list[i]
        sigma = data.sigmas[i]
        v_res = v_obs - v_mod
        a_obs = v_obs * v_obs / r
        a_bar = v_bar * v_bar / r
        a_halo = v_h * v_h / r
        a_mod = v_mod * v_mod / r
        rows.append(
            {
                "galaxy_id": data.galaxy_id,
                "model_name": model_name,
                "radius_kpc": r,
                "v_obs_kms": v_obs,
                "v_obs_err_kms": data.v_obs_err_kms[i],
                "v_bar_kms": v_bar,
                "v_halo_kms": v_h,
                "v_model_kms": v_mod,
                "v_residual_kms": v_res,
                "v_residual_norm": v_res / sigma,
                "a_obs_kms2_per_kpc": a_obs,
                "a_bar_kms2_per_kpc": a_bar,
                "a_halo_kms2_per_kpc": a_halo,
                "a_model_kms2_per_kpc": a_mod,
                "a_residual_kms2_per_kpc": a_obs - a_mod,
                "ml_disk": data.ml_disk,
                "ml_bulge": data.ml_bulge,
                "param_v_scale_kms": fit.v_scale_kms,
                "param_r_scale_kpc": fit.r_scale_kpc,
                "source": source,
            }
        )
    return rows
