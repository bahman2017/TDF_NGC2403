"""Matplotlib radial diagnostic figures for NGC 2403 baselines."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def _ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def plot_rotation_curve(
    path: Path,
    *,
    radius_kpc: Sequence[float],
    v_obs_kms: Sequence[float],
    v_obs_err_kms: Sequence[float],
    v_bar_kms: Sequence[float],
    v_gas_kms: Sequence[float],
    v_disk_ml1_kms: Sequence[float],
    v_bulge_ml1_kms: Sequence[float],
    ml_disk: float,
    ml_bulge: float,
    galaxy_id: str = "NGC2403",
) -> None:
    _ensure_parent(path)
    v_disk_scaled = [math.copysign(math.sqrt(ml_disk) * abs(v), v) for v in v_disk_ml1_kms]
    v_bulge_scaled = [math.copysign(math.sqrt(ml_bulge) * abs(v), v) for v in v_bulge_ml1_kms]
    has_bulge = any(abs(v) > 0 for v in v_bulge_scaled)

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.errorbar(
        radius_kpc,
        v_obs_kms,
        yerr=v_obs_err_kms,
        fmt="o",
        color="black",
        ecolor="gray",
        capsize=2,
        label=r"$v_{\mathrm{obs}}$",
        zorder=5,
    )
    ax.plot(radius_kpc, v_bar_kms, "-", color="C0", label=r"$v_{\mathrm{bar}}$ (baryonic-only)")
    ax.plot(radius_kpc, v_gas_kms, "--", color="C2", label=r"$v_{\mathrm{gas}}$")
    ax.plot(
        radius_kpc,
        v_disk_scaled,
        ":",
        color="C1",
        label=rf"$v_{{\mathrm{{disk}}}}$ ($M/L={ml_disk}$)",
    )
    if has_bulge:
        ax.plot(
            radius_kpc,
            v_bulge_scaled,
            ":",
            color="C3",
            label=rf"$v_{{\mathrm{{bulge}}}}$ ($M/L={ml_bulge}$)",
        )

    ax.set_xlabel("Radius (kpc)")
    ax.set_ylabel("Circular velocity (km/s)")
    ax.set_title(f"{galaxy_id}: observed vs baryonic-only rotation curve")
    ax.legend(loc="best", fontsize=9)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_velocity_residuals(
    path: Path,
    *,
    radius_kpc: Sequence[float],
    v_residual_kms: Sequence[float],
    v_obs_err_kms: Sequence[float],
    galaxy_id: str = "NGC2403",
) -> None:
    _ensure_parent(path)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.errorbar(
        radius_kpc,
        v_residual_kms,
        yerr=v_obs_err_kms,
        fmt="o",
        color="C0",
        ecolor="gray",
        capsize=2,
        label=r"$v_{\mathrm{obs}} - v_{\mathrm{bar}}$",
    )
    ax.axhline(0.0, color="black", linestyle="--", linewidth=1, label="zero residual")
    ax.set_xlabel("Radius (kpc)")
    ax.set_ylabel("Velocity residual (km/s)")
    ax.set_title(f"{galaxy_id}: baryonic-only velocity residuals")
    ax.legend(loc="best", fontsize=9)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_missing_acceleration(
    path: Path,
    *,
    radius_kpc: Sequence[float],
    a_obs_kms2_per_kpc: Sequence[float],
    a_bar_kms2_per_kpc: Sequence[float],
    a_miss_kms2_per_kpc: Sequence[float],
    galaxy_id: str = "NGC2403",
) -> None:
    _ensure_parent(path)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(radius_kpc, a_obs_kms2_per_kpc, "o-", color="black", markersize=4, label=r"$a_{\mathrm{obs}}$")
    ax.plot(radius_kpc, a_bar_kms2_per_kpc, "s--", color="C1", markersize=4, label=r"$a_{\mathrm{bar}}$")
    ax.plot(radius_kpc, a_miss_kms2_per_kpc, "^-", color="C0", markersize=4, label=r"$a_{\mathrm{miss}}$")
    ax.set_xlabel("Radius (kpc)")
    ax.set_ylabel(r"Acceleration (km$^2$ s$^{-2}$ kpc$^{-1}$)")
    ax.set_title(f"{galaxy_id}: observed, baryonic, and missing acceleration")
    ax.legend(loc="best", fontsize=9)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
