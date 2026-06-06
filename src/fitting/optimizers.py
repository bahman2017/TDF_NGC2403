"""Deterministic multi-start least-squares optimizers for halo fitting."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Sequence

import numpy as np
from scipy.optimize import least_squares


@dataclass(frozen=True)
class FitResult:
    log10_v_scale_kms: float
    log10_r_scale_kpc: float
    chi_square: float
    optimizer_status: int
    optimizer_message: str

    @property
    def v_scale_kms(self) -> float:
        return 10.0 ** self.log10_v_scale_kms

    @property
    def r_scale_kpc(self) -> float:
        return 10.0 ** self.log10_r_scale_kpc


def fit_least_squares_multi_start(
    residual_fn: Callable[[np.ndarray], np.ndarray],
    *,
    initial_log_guesses: Sequence[tuple[float, float]],
    log_bounds: tuple[tuple[float, float], tuple[float, float]],
) -> FitResult:
    """Run least_squares from multiple log-space starts; return lowest chi-square."""
    if not initial_log_guesses:
        raise ValueError("At least one initial guess is required")

    best: FitResult | None = None
    lb = [log_bounds[0][0], log_bounds[1][0]]
    ub = [log_bounds[0][1], log_bounds[1][1]]

    for log_v, log_r in initial_log_guesses:
        x0 = np.array([log_v, log_r], dtype=float)
        x0[0] = min(max(x0[0], lb[0]), ub[0])
        x0[1] = min(max(x0[1], lb[1]), ub[1])
        result = least_squares(
            residual_fn,
            x0,
            bounds=(lb, ub),
            method="trf",
        )
        chi2 = float(np.sum(result.fun**2))
        if math.isnan(chi2) or math.isinf(chi2):
            continue
        candidate = FitResult(
            log10_v_scale_kms=float(result.x[0]),
            log10_r_scale_kpc=float(result.x[1]),
            chi_square=chi2,
            optimizer_status=int(result.status),
            optimizer_message=str(result.message),
        )
        if best is None or candidate.chi_square < best.chi_square:
            best = candidate

    if best is None:
        raise RuntimeError("All optimizer attempts failed or returned non-finite chi-square")
    return best
