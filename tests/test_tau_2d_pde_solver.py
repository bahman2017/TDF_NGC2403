"""Tests for 2D τ PDE solver."""

import numpy as np

from src.tau_map_2d.pde_solver import build_laplacian_2d, g_tau_from_gradients, solve_tau_field, tau_gradients


def test_laplacian_shape():
    lap = build_laplacian_2d(5, 5, 1.0, 1.0)
    assert lap.shape == (25, 25)


def test_pde_solver_finite_tau():
    src = np.zeros((12, 12))
    src[5:7, 5:7] = 1.0
    tau = solve_tau_field(src, kappa_tau=1.0, mu_tau=0.05, dx=1.0)
    assert np.all(np.isfinite(tau))
    assert tau.max() > 0
    gx, gy = tau_gradients(tau, 1.0)
    gtx, gty = g_tau_from_gradients(gx, gy, K_g=1.0)
    assert np.all(np.isfinite(gtx))
