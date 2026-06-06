"""FITS map I/O and metadata inspection for 2D τ-map construction."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS


def inspect_fits_map(path: Path) -> dict[str, Any]:
    """Return inventory metadata for a 2D FITS map."""
    with fits.open(path, memmap=True) as hdul:
        hdu = hdul[0]
        data = np.asarray(hdu.data, dtype=float)
        if data.ndim > 2:
            data = data[0]
        header = hdu.header
        wcs = None
        wcs_ok = False
        try:
            wcs = WCS(header)
            wcs_ok = wcs.is_celestial or wcs.has_pc
        except Exception:
            wcs_ok = False

        finite = np.isfinite(data)
        finite_frac = float(finite.sum() / data.size) if data.size else 0.0
        vals = data[finite]
        min_v = float(np.min(vals)) if vals.size else float("nan")
        max_v = float(np.max(vals)) if vals.size else float("nan")

        pixel_scale = ""
        if wcs_ok and wcs is not None:
            try:
                cd = wcs.proj_plane_pixel_scales()
                pixel_scale = f"{cd[0]:.6g} deg/pix; {cd[1]:.6g} deg/pix"
            except Exception:
                pixel_scale = ""

        beam = ""
        if "BMAJ" in header and "BMIN" in header:
            beam = f"BMAJ={header['BMAJ']}, BMIN={header['BMIN']}, BPA={header.get('BPA', '')}"

        return {
            "shape": f"{data.shape[0]}x{data.shape[1]}",
            "pixel_scale": pixel_scale,
            "wcs_available": wcs_ok,
            "units": str(header.get("BUNIT", header.get("UNIT", ""))),
            "beam_info_if_available": beam,
            "min_value": min_v,
            "max_value": max_v,
            "finite_fraction": finite_frac,
        }


def read_fits_map(path: Path) -> tuple[np.ndarray, WCS | None, fits.Header]:
    with fits.open(path, memmap=True) as hdul:
        hdu = hdul[0]
        data = np.asarray(hdu.data, dtype=float)
        if data.ndim > 2:
            data = data[0]
        header = hdu.header.copy()
        wcs = None
        try:
            wcs = WCS(header)
        except Exception:
            wcs = None
        return data, wcs, header


def write_fits_map(
    path: Path,
    data: np.ndarray,
    *,
    header: fits.Header | None = None,
    wcs: WCS | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    hdu = fits.PrimaryHDU(data.astype(np.float32))
    if header is not None:
        hdu.header.update(header)
    if wcs is not None:
        hdu.header.update(wcs.to_header())
    hdu.writeto(path, overwrite=True)


def common_finite_mask(*arrays: np.ndarray) -> np.ndarray:
    mask = np.ones(arrays[0].shape, dtype=bool)
    for arr in arrays:
        mask &= np.isfinite(arr)
    return mask


def robust_normalize(
    data: np.ndarray,
    mask: np.ndarray,
    *,
    p_lo: float = 1.0,
    p_hi: float = 99.0,
) -> np.ndarray:
    vals = data[mask]
    if vals.size == 0:
        raise ValueError("No finite pixels for normalization")
    lo = float(np.percentile(vals, p_lo))
    hi = float(np.percentile(vals, p_hi))
    if math.isclose(hi, lo):
        hi = lo + 1.0
    out = (data - lo) / (hi - lo)
    out = np.clip(out, 0.0, None)
    out[~mask] = np.nan
    return out
