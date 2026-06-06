"""Tests for normalized 2D source map."""

import numpy as np

from src.tau_map_2d.source_map import build_normalized_baryonic_source, calibrate_single_scalar_amplitude


def test_normalized_source_map():
    hi = np.random.default_rng(0).random((16, 16)) * 10
    ir = np.random.default_rng(1).random((16, 16)) * 5
    mask = np.ones((16, 16), dtype=bool)
    sigma = build_normalized_baryonic_source(hi, ir, mask)
    assert sigma.shape == (16, 16)
    assert np.all(np.isfinite(sigma[mask]))


def test_scalar_calibration():
    a_tau = np.array([1.0, 2.0, 3.0])
    a_miss = np.array([2.0, 4.0, 6.0])
    amp = calibrate_single_scalar_amplitude(a_tau, a_miss)
    assert amp == 2.0
