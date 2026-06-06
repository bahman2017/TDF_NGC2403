"""Common 2D grid geometry for τ-map construction."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np
from astropy.wcs import WCS

from src.data_ingestion.fits_maps import common_finite_mask, read_fits_map


@dataclass(frozen=True)
class GridGeometry:
    nx: int
    ny: int
    pixel_scale_kpc: float
    center_x: float
    center_y: float
    inclination_deg: float
    position_angle_deg: float
    distance_mpc: float
    geometry_source: str

    @property
    def shape(self) -> tuple[int, int]:
        return (self.ny, self.nx)


def load_geometry(cfg: dict[str, Any], radial_cfg: dict[str, Any] | None = None) -> GridGeometry:
    """Resolve geometry from tau_map config with optional radial-config fallback."""
    gal = cfg.get("galaxy", {})
    radial_gal = (radial_cfg or {}).get("galaxy", {})

    def pick(key: str, default: Any = None) -> Any:
        val = gal.get(key)
        if val is None:
            val = radial_gal.get(key, default)
        return val

    inc = pick("inclination_deg")
    pa = pick("position_angle_deg")
    if pa is None:
        pa = cfg.get("geometry", {}).get("position_angle_deg")
    dist = pick("distance_mpc", 3.16)
    cx = gal.get("center_x_pix")
    cy = gal.get("center_y_pix")
    pix = cfg.get("geometry", {}).get("pixel_scale_kpc") or gal.get("pixel_scale_kpc")
    geom_src = str(gal.get("geometry_source", cfg.get("geometry", {}).get("geometry_source", "config/radial fallback")))

    missing = []
    if inc is None:
        missing.append("inclination_deg")
    if pa is None:
        missing.append("position_angle_deg")
    if pix is None:
        missing.append("pixel_scale_kpc")

    if missing:
        raise ValueError(
            "Required geometry missing for radial projection: "
            + ", ".join(missing)
            + ". Set in configs/ngc2403_tau_map_2d.yaml or ngc2403_radial.yaml"
        )

    return GridGeometry(
        nx=0,
        ny=0,
        pixel_scale_kpc=float(pix),
        center_x=float(cx) if cx is not None else 0.0,
        center_y=float(cy) if cy is not None else 0.0,
        inclination_deg=float(inc),
        position_angle_deg=float(pa),
        distance_mpc=float(dist),
        geometry_source=geom_src,
    )


def align_maps_to_common_grid(
    hi_path: str | Any,
    ir_path: str | Any,
    *,
    repo_root: Any,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, WCS | None, GridGeometry]:
    """Read HI and IR maps; reproject IR to HI grid if needed."""
    from pathlib import Path

    hi_data, hi_wcs, _ = read_fits_map(Path(hi_path) if not isinstance(hi_path, Path) else hi_path)
    ir_data, ir_wcs, _ = read_fits_map(Path(ir_path) if not isinstance(ir_path, Path) else ir_path)

    if hi_data.shape != ir_data.shape:
        if hi_wcs is None or ir_wcs is None:
            raise ValueError(
                "HI and IR maps differ in shape and WCS is unavailable for reprojection. "
                "Provide aligned FITS or install reproject."
            )
        try:
            from reproject import reproject_interp

            ir_data, _ = reproject_interp(ir_data, ir_wcs, hi_wcs, shape=hi_data.shape)
        except ImportError as exc:
            raise ImportError(
                "reproject package required when HI/IR shapes differ. pip install reproject"
            ) from exc

    mask = common_finite_mask(hi_data, ir_data)
    ny, nx = hi_data.shape
    geom = GridGeometry(
        nx=nx,
        ny=ny,
        pixel_scale_kpc=0.0,  # filled by caller
        center_x=nx / 2.0,
        center_y=ny / 2.0,
        inclination_deg=0.0,
        position_angle_deg=0.0,
        distance_mpc=3.16,
        geometry_source="map center default",
    )
    return hi_data, ir_data, mask, hi_wcs, geom


def infer_pixel_scale_kpc(wcs: WCS | None, distance_mpc: float, fallback_kpc: float) -> float:
    if wcs is None:
        return fallback_kpc
    try:
        scales_deg = wcs.proj_plane_pixel_scales()
        scale_deg = float(np.mean(scales_deg[:2]))
        kpc_per_deg = distance_mpc * 1000.0 * (math.pi / 180.0)
        return scale_deg * kpc_per_deg
    except Exception:
        return fallback_kpc


def radius_kpc_grid(geom: GridGeometry) -> np.ndarray:
    y, x = np.indices((geom.ny, geom.nx))
    dx = (x - geom.center_x) * geom.pixel_scale_kpc
    dy = (y - geom.center_y) * geom.pixel_scale_kpc
    cos_i = math.cos(math.radians(geom.inclination_deg))
    r_cyl = np.sqrt(dx**2 + dy**2)
    return r_cyl / max(cos_i, 1e-6)
