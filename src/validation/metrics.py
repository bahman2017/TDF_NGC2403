"""Goodness-of-fit and residual metrics for radial models."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class ModelMetrics:
    galaxy_id: str
    model_name: str
    ml_disk: float
    ml_bulge: float
    n_points: int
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
    mean_frac_missing_acceleration: float
    median_frac_missing_acceleration: float
    min_radius_kpc: float
    max_radius_kpc: float
    parameter_count: int

    def as_dict(self) -> dict[str, float | str | int]:
        return {
            "galaxy_id": self.galaxy_id,
            "model_name": self.model_name,
            "ml_disk": self.ml_disk,
            "ml_bulge": self.ml_bulge,
            "n_points": self.n_points,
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
            "mean_frac_missing_acceleration": self.mean_frac_missing_acceleration,
            "median_frac_missing_acceleration": self.median_frac_missing_acceleration,
            "min_radius_kpc": self.min_radius_kpc,
            "max_radius_kpc": self.max_radius_kpc,
            "parameter_count": self.parameter_count,
        }


METRICS_COLUMNS: tuple[str, ...] = (
    "galaxy_id",
    "model_name",
    "ml_disk",
    "ml_bulge",
    "n_points",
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
    "mean_frac_missing_acceleration",
    "median_frac_missing_acceleration",
    "min_radius_kpc",
    "max_radius_kpc",
    "parameter_count",
)


def effective_velocity_uncertainty(
    v_obs_err_kms: float,
    *,
    min_floor_kms: float = 1.0,
) -> float:
    """Return a safe positive uncertainty for weighting and normalized residuals."""
    if math.isnan(v_obs_err_kms) or v_obs_err_kms <= 0:
        return min_floor_kms
    return max(v_obs_err_kms, min_floor_kms)


def _median(values: Sequence[float]) -> float:
    if not values:
        return float("nan")
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return 0.5 * (ordered[mid - 1] + ordered[mid])


def compute_model_metrics(
    *,
    galaxy_id: str,
    model_name: str,
    v_obs_kms: Sequence[float],
    v_model_kms: Sequence[float],
    v_obs_err_kms: Sequence[float],
    frac_missing_acceleration: Sequence[float],
    radius_kpc: Sequence[float],
    ml_disk: float,
    ml_bulge: float,
    parameter_count: int,
    min_velocity_uncertainty_kms: float = 1.0,
) -> ModelMetrics:
    n = len(v_obs_kms)
    if not (n == len(v_model_kms) == len(v_obs_err_kms) == len(frac_missing_acceleration) == len(radius_kpc)):
        raise ValueError("All input sequences must have the same length")
    if n == 0:
        raise ValueError("Cannot compute metrics with zero data points")

    residuals = [obs - mod for obs, mod in zip(v_obs_kms, v_model_kms, strict=True)]
    sigmas = [
        effective_velocity_uncertainty(err, min_floor_kms=min_velocity_uncertainty_kms)
        for err in v_obs_err_kms
    ]

    sq_residuals = [r * r for r in residuals]
    rmse = math.sqrt(sum(sq_residuals) / n)
    mae = sum(abs(r) for r in residuals) / n

    inv_var_sum = sum(1.0 / (s * s) for s in sigmas)
    weighted_sq = sum((r / s) ** 2 for r, s in zip(residuals, sigmas, strict=True))
    weighted_rmse = math.sqrt(weighted_sq / inv_var_sum) if inv_var_sum > 0 else float("nan")

    chi_square = weighted_sq
    k = parameter_count
    aic = chi_square + 2 * k
    bic = chi_square + k * math.log(n)
    reduced_chi_square = chi_square / max(1, n - k)

    return ModelMetrics(
        galaxy_id=galaxy_id,
        model_name=model_name,
        ml_disk=ml_disk,
        ml_bulge=ml_bulge,
        n_points=n,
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
        mean_frac_missing_acceleration=sum(frac_missing_acceleration) / n,
        median_frac_missing_acceleration=_median(list(frac_missing_acceleration)),
        min_radius_kpc=min(radius_kpc),
        max_radius_kpc=max(radius_kpc),
        parameter_count=k,
    )
