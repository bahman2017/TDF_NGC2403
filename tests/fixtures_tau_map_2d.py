"""Shared FITS fixtures for 2D τ-map tests."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS


def write_synthetic_map_fits(
    path: Path,
    data: np.ndarray,
    *,
    crval: float = 180.0,
    extra_header: dict | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ny, nx = data.shape
    wcs = WCS(naxis=2)
    wcs.wcs.crpix = [nx / 2, ny / 2]
    wcs.wcs.crval = [crval, 45.0]
    wcs.wcs.cdelt = [0.0001, 0.0001]
    wcs.wcs.ctype = ["RA---TAN", "DEC--TAN"]
    hdu = fits.PrimaryHDU(data.astype(np.float32), header=wcs.to_header())
    if extra_header:
        for key, val in extra_header.items():
            hdu.header[key] = val
    hdu.writeto(path, overwrite=True)


def write_verified_input_registry(
    registry_path: Path,
    *,
    hi_path: Path,
    ir_path: Path,
) -> None:
    """Write a minimal registry pointing at HI + IRAC paths for Stage 6A verify."""
    import yaml

    registry_path.parent.mkdir(parents=True, exist_ok=True)
    reg = {
        "sources": [
            {
                "component": "hi_moment0",
                "required": True,
                "expected_local_path": str(hi_path),
                "expected_band_or_product": "HI moment-0",
                "preferred_source_name": "THINGS DR1",
                "archive_name": "test",
                "status": "staged",
            },
            {
                "component": "stellar_ir_36um",
                "required": True,
                "expected_local_path": str(ir_path),
                "expected_band_or_product": "IRAC 3.6",
                "preferred_source_name": "S4G/LVL",
                "archive_name": "test",
                "status": "staged",
            },
        ]
    }
    registry_path.write_text(yaml.dump(reg), encoding="utf-8")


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
