"""Shared FITS fixtures for 2D τ-map tests."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS


def write_synthetic_map_fits(path: Path, data: np.ndarray, *, crval: float = 180.0) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ny, nx = data.shape
    wcs = WCS(naxis=2)
    wcs.wcs.crpix = [nx / 2, ny / 2]
    wcs.wcs.crval = [crval, 45.0]
    wcs.wcs.cdelt = [0.0001, 0.0001]
    wcs.wcs.ctype = ["RA---TAN", "DEC--TAN"]
    hdu = fits.PrimaryHDU(data.astype(np.float32), header=wcs.to_header())
    hdu.writeto(path, overwrite=True)


def write_mini_baryonic_profile(path: Path) -> None:
    import csv

    rows = [
        {
            "galaxy_id": "TESTGAL",
            "radius_kpc": "1.0",
            "v_obs_kms": "100.0",
            "v_obs_err_kms": "5.0",
            "v_bar_kms": "60.0",
            "a_miss_kms2_per_kpc": "6400.0",
        },
        {
            "galaxy_id": "TESTGAL",
            "radius_kpc": "2.0",
            "v_obs_kms": "110.0",
            "v_obs_err_kms": "5.0",
            "v_bar_kms": "70.0",
            "a_miss_kms2_per_kpc": "3600.0",
        },
    ]
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
