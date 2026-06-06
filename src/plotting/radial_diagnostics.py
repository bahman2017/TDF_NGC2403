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


def plot_halo_rotation_curve(
    path: Path,
    *,
    radius_kpc: Sequence[float],
    v_obs_kms: Sequence[float],
    v_obs_err_kms: Sequence[float],
    v_bar_kms: Sequence[float],
    v_nfw_kms: Sequence[float],
    v_burkert_kms: Sequence[float],
    galaxy_id: str = "NGC2403",
) -> None:
    _ensure_parent(path)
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
    ax.plot(radius_kpc, v_bar_kms, "--", color="C1", label=r"$v_{\mathrm{bar}}$")
    ax.plot(radius_kpc, v_nfw_kms, "-", color="C0", label="NFW total")
    ax.plot(radius_kpc, v_burkert_kms, "-", color="C2", label="Burkert total")
    ax.set_xlabel("Radius (kpc)")
    ax.set_ylabel("Circular velocity (km/s)")
    ax.set_title(f"{galaxy_id}: halo baseline rotation curves")
    ax.legend(loc="best", fontsize=9)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_halo_residuals(
    path: Path,
    *,
    radius_kpc: Sequence[float],
    v_residual_baryonic: Sequence[float],
    v_residual_nfw: Sequence[float],
    v_residual_burkert: Sequence[float],
    galaxy_id: str = "NGC2403",
) -> None:
    _ensure_parent(path)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(radius_kpc, v_residual_baryonic, "o-", markersize=3, label="baryonic-only")
    ax.plot(radius_kpc, v_residual_nfw, "s--", markersize=3, label="NFW")
    ax.plot(radius_kpc, v_residual_burkert, "^:", markersize=3, label="Burkert")
    ax.axhline(0.0, color="black", linestyle="--", linewidth=1)
    ax.set_xlabel("Radius (kpc)")
    ax.set_ylabel(r"$v_{\mathrm{obs}} - v_{\mathrm{model}}$ (km/s)")
    ax.set_title(f"{galaxy_id}: velocity residuals by model")
    ax.legend(loc="best", fontsize=9)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_halo_model_comparison(
    path: Path,
    *,
    model_names: Sequence[str],
    rmse_values: Sequence[float],
    aic_values: Sequence[float],
    galaxy_id: str = "NGC2403",
) -> None:
    _ensure_parent(path)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    x = range(len(model_names))
    axes[0].bar(x, rmse_values, color=["C1", "C0", "C2"][: len(model_names)])
    axes[0].set_xticks(list(x), model_names, rotation=15, ha="right")
    axes[0].set_ylabel("RMSE (km/s)")
    axes[0].set_title("RMSE")
    axes[0].grid(True, axis="y", alpha=0.3)

    axes[1].bar(x, aic_values, color=["C1", "C0", "C2"][: len(model_names)])
    axes[1].set_xticks(list(x), model_names, rotation=15, ha="right")
    axes[1].set_ylabel("AIC")
    axes[1].set_title("AIC")
    axes[1].grid(True, axis="y", alpha=0.3)

    fig.suptitle(f"{galaxy_id}: Stage 3 model comparison")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_mond_rar_rotation_curve(
    path: Path,
    *,
    radius_kpc: Sequence[float],
    v_obs_kms: Sequence[float],
    v_obs_err_kms: Sequence[float],
    v_bar_kms: Sequence[float],
    v_rar_kms: Sequence[float],
    v_mond_simple_kms: Sequence[float],
    v_mond_standard_kms: Sequence[float],
    galaxy_id: str = "NGC2403",
) -> None:
    _ensure_parent(path)
    fig, ax = plt.subplots(figsize=(9, 5))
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
    ax.plot(radius_kpc, v_bar_kms, "--", color="C1", label=r"$v_{\mathrm{bar}}$")
    ax.plot(radius_kpc, v_rar_kms, "-", color="C0", label="RAR canonical")
    ax.plot(radius_kpc, v_mond_simple_kms, "-.", color="C2", label="MOND simple")
    ax.plot(radius_kpc, v_mond_standard_kms, ":", color="C3", label="MOND standard")
    ax.set_xlabel("Radius (kpc)")
    ax.set_ylabel("Circular velocity (km/s)")
    ax.set_title(f"{galaxy_id}: MOND/RAR baseline rotation curves")
    ax.legend(loc="best", fontsize=8)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_mond_rar_residuals(
    path: Path,
    *,
    radius_kpc: Sequence[float],
    v_residual_baryonic: Sequence[float],
    v_residual_rar: Sequence[float],
    v_residual_mond_simple: Sequence[float],
    v_residual_mond_standard: Sequence[float],
    galaxy_id: str = "NGC2403",
) -> None:
    _ensure_parent(path)
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(radius_kpc, v_residual_baryonic, "o-", markersize=3, label="baryonic-only")
    ax.plot(radius_kpc, v_residual_rar, "s--", markersize=3, label="RAR canonical")
    ax.plot(radius_kpc, v_residual_mond_simple, "^:", markersize=3, label="MOND simple")
    ax.plot(radius_kpc, v_residual_mond_standard, "v-.", markersize=3, label="MOND standard")
    ax.axhline(0.0, color="black", linestyle="--", linewidth=1)
    ax.set_xlabel("Radius (kpc)")
    ax.set_ylabel(r"$v_{\mathrm{obs}} - v_{\mathrm{model}}$ (km/s)")
    ax.set_title(f"{galaxy_id}: MOND/RAR velocity residuals")
    ax.legend(loc="best", fontsize=8)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_mond_rar_model_comparison(
    path: Path,
    *,
    model_names: Sequence[str],
    rmse_values: Sequence[float],
    aic_values: Sequence[float],
    galaxy_id: str = "NGC2403",
) -> None:
    _ensure_parent(path)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    x = range(len(model_names))
    colors = ["C1", "C0", "C2", "C4", "C5", "C6"][: len(model_names)]
    axes[0].bar(x, rmse_values, color=colors)
    axes[0].set_xticks(list(x), model_names, rotation=25, ha="right", fontsize=8)
    axes[0].set_ylabel("RMSE (km/s)")
    axes[0].set_title("RMSE")
    axes[0].grid(True, axis="y", alpha=0.3)

    axes[1].bar(x, aic_values, color=colors)
    axes[1].set_xticks(list(x), model_names, rotation=25, ha="right", fontsize=8)
    axes[1].set_ylabel("AIC")
    axes[1].set_title("AIC")
    axes[1].grid(True, axis="y", alpha=0.3)

    fig.suptitle(f"{galaxy_id}: Stage 4 model comparison")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_tau_gradient(
    path: Path,
    *,
    radius_kpc: Sequence[float],
    tau_gradient: Sequence[float],
    galaxy_id: str = "NGC2403",
) -> None:
    _ensure_parent(path)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(radius_kpc, tau_gradient, "o-", color="C0", markersize=4, label=r"$d\tau/dr$ (raw)")
    ax.set_xlabel("Radius (kpc)")
    ax.set_ylabel(r"$d\tau/dr$ (internal kpc$^{-1}$)")
    ax.set_title(f"{galaxy_id}: raw τ-gradient")
    ax.legend(loc="best", fontsize=9)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_tau_profile_raw(
    path: Path,
    *,
    radius_kpc: Sequence[float],
    tau_raw: Sequence[float],
    galaxy_id: str = "NGC2403",
) -> None:
    _ensure_parent(path)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(radius_kpc, tau_raw, "s-", color="C2", markersize=4, label=r"$\tau(r)$ raw ($\tau(r_{\min})=0$)")
    ax.set_xlabel("Radius (kpc)")
    ax.set_ylabel(r"$\tau$ (internal)")
    ax.set_title(f"{galaxy_id}: cumulative raw τ profile")
    ax.legend(loc="best", fontsize=9)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_tau_reconstructed_rotation_check(
    path: Path,
    *,
    radius_kpc: Sequence[float],
    v_obs_kms: Sequence[float],
    v_obs_err_kms: Sequence[float],
    v_bar_kms: Sequence[float],
    v_model_from_tau_kms: Sequence[float],
    galaxy_id: str = "NGC2403",
) -> None:
    _ensure_parent(path)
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
    ax.plot(radius_kpc, v_bar_kms, "--", color="C1", label=r"$v_{\mathrm{bar}}$")
    ax.plot(
        radius_kpc,
        v_model_from_tau_kms,
        "-",
        color="C0",
        label=r"$v_{\mathrm{model}}$ from raw $\tau$",
    )
    ax.set_xlabel("Radius (kpc)")
    ax.set_ylabel("Circular velocity (km/s)")
    ax.set_title(f"{galaxy_id}: τ reconstruction rotation check")
    ax.legend(loc="best", fontsize=9)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_tau_missing_acceleration_check(
    path: Path,
    *,
    radius_kpc: Sequence[float],
    a_miss_kms2_per_kpc: Sequence[float],
    a_tau_kms2_per_kpc: Sequence[float],
    galaxy_id: str = "NGC2403",
) -> None:
    _ensure_parent(path)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(
        radius_kpc,
        a_miss_kms2_per_kpc,
        "o-",
        color="black",
        markersize=4,
        label=r"$a_{\mathrm{miss}}$",
    )
    ax.plot(
        radius_kpc,
        a_tau_kms2_per_kpc,
        "s--",
        color="C0",
        markersize=4,
        label=r"$K_g\, d\tau/dr$ (reconstructed)",
    )
    ax.set_xlabel("Radius (kpc)")
    ax.set_ylabel(r"Acceleration (km$^2$ s$^{-2}$ kpc$^{-1}$)")
    ax.set_title(f"{galaxy_id}: missing vs τ-reconstructed acceleration")
    ax.legend(loc="best", fontsize=9)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
