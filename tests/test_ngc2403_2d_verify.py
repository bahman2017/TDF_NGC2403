"""Tests for NGC 2403 2D FITS verification."""

from pathlib import Path

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

from src.data_ingestion.ngc2403_2d_verify import verify_fits_for_component


def _write_fits(path: Path, data: np.ndarray, extra_header: dict | None = None) -> None:
    wcs = WCS(naxis=2)
    wcs.wcs.crpix = [data.shape[1] / 2, data.shape[0] / 2]
    wcs.wcs.crval = [114.0, 65.0]
    wcs.wcs.cdelt = [0.0001, 0.0001]
    wcs.wcs.ctype = ["RA---TAN", "DEC--TAN"]
    hdu = fits.PrimaryHDU(data.astype(np.float32), header=wcs.to_header())
    if extra_header:
        for k, v in extra_header.items():
            hdu.header[k] = v
    hdu.writeto(path, overwrite=True)


def test_verify_hi_like_file(tmp_path: Path):
    path = tmp_path / "ngc2403_hi_moment0.fits"
    _write_fits(path, np.ones((8, 8)), {"BUNIT": "Jy km/s", "COMMENT": "THINGS HI moment-0"})
    src = {
        "component": "hi_moment0",
        "expected_band_or_product": "HI moment-0",
        "expected_local_path": str(path),
    }
    vr = verify_fits_for_component(path, "hi_moment0", src)
    assert vr.fits_readable
    assert vr.status == "verified"


def test_reject_irac_as_hi(tmp_path: Path):
    path = tmp_path / "ngc2403_irac_36um.fits"
    _write_fits(path, np.ones((8, 8)), {"BUNIT": "MJy/sr", "COMMENT": "IRAC 3.6 micron"})
    src = {"component": "hi_moment0", "expected_band_or_product": "HI", "expected_local_path": str(path)}
    vr = verify_fits_for_component(path, "hi_moment0", src, strict_identity=True)
    assert vr.status == "rejected"


def test_verify_irac_like_file(tmp_path: Path):
    path = tmp_path / "ngc2403_irac_36um.fits"
    _write_fits(path, np.ones((8, 8)), {"BUNIT": "MJy/sr", "FILTER": "IRAC 3.6"})
    src = {"component": "stellar_ir_36um", "expected_band_or_product": "IRAC 3.6", "expected_local_path": str(path)}
    vr = verify_fits_for_component(path, "stellar_ir_36um", src)
    assert vr.status == "verified"
