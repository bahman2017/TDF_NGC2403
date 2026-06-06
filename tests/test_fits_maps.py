"""Tests for FITS map inspection."""

from pathlib import Path

import numpy as np

from src.data_ingestion.fits_maps import inspect_fits_map, read_fits_map, robust_normalize
from tests.fixtures_tau_map_2d import write_synthetic_map_fits


def test_tiny_fits_read(tmp_path: Path):
    data = np.ones((8, 8)) * 5.0
    path = tmp_path / "t.fits"
    write_synthetic_map_fits(path, data)
    arr, wcs, _ = read_fits_map(path)
    assert arr.shape == (8, 8)
    meta = inspect_fits_map(path)
    assert meta["finite_fraction"] == 1.0
    assert meta["wcs_available"]


def test_robust_normalize():
    data = np.linspace(0, 10, 100).reshape(10, 10)
    mask = np.ones_like(data, dtype=bool)
    norm = robust_normalize(data, mask, p_lo=1, p_hi=99)
    assert np.nanmax(norm[mask]) <= 1.05
