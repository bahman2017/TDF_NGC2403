"""Finite-difference solver for static weak-field 2D τ-map equation.

Sign convention (documented):
  Field equation:  κ_τ ∇²τ - V'(τ) = J_τ
  Linearized:      V'(τ) = μ_τ² τ
  Numerical solve: (-κ_τ ∇² + μ_τ²) τ = S_τ

  where S_τ is the source term aligned with J_τ on the grid.

  Acceleration from τ-field:
      g_τ(x,y) = -K_g ∇τ(x,y)

  K_g (projection) and κ_τ (stiffness) are distinct parameters.
"""

from __future__ import annotations

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve


def build_laplacian_2d(nx: int, ny: int, dx: float, dy: float) -> sparse.csr_matrix:
    """5-point Laplacian for interior; Dirichlet zero on boundary via stencil."""
    n = nx * ny

    def idx(i: int, j: int) -> int:
        return j * nx + i

    rows: list[int] = []
    cols: list[int] = []
    data: list[float] = []

    for j in range(ny):
        for i in range(nx):
            k = idx(i, j)
            if i == 0 or i == nx - 1 or j == 0 or j == ny - 1:
                rows.append(k)
                cols.append(k)
                data.append(1.0)
                continue
            rows.extend([k, k, k, k, k])
            cols.extend([k, idx(i + 1, j), idx(i - 1, j), idx(i, j + 1), idx(i, j - 1)])
            cx = -(2.0 / (dx * dx) + 2.0 / (dy * dy))
            data.extend([cx, 1.0 / (dx * dx), 1.0 / (dx * dx), 1.0 / (dy * dy), 1.0 / (dy * dy)])

    return sparse.csr_matrix((data, (rows, cols)), shape=(n, n))


def solve_tau_field(
    source: np.ndarray,
    *,
    kappa_tau: float,
    mu_tau: float,
    dx: float = 1.0,
    dy: float | None = None,
) -> np.ndarray:
    """Solve (-κ_τ ∇² + μ_τ²) τ = S on 2D grid with Dirichlet τ=0 boundaries."""
    if dy is None:
        dy = dx
    ny, nx = source.shape
    lap = build_laplacian_2d(nx, ny, dx, dy)
    n = nx * ny
    A = -kappa_tau * lap + mu_tau**2 * sparse.eye(n, format="csr")

    rhs = source.ravel().astype(float)
    for j in range(ny):
        for i in range(nx):
            if i == 0 or i == nx - 1 or j == 0 or j == ny - 1:
                k = j * nx + i
                rhs[k] = 0.0

    sol = spsolve(A, rhs)
    tau = np.asarray(sol, dtype=float).reshape(ny, nx)
    return tau


def tau_gradients(tau: np.ndarray, dx: float, dy: float | None = None) -> tuple[np.ndarray, np.ndarray]:
    if dy is None:
        dy = dx
    dtau_dx = np.gradient(tau, dx, axis=1)
    dtau_dy = np.gradient(tau, dy, axis=0)
    return dtau_dx, dtau_dy


def g_tau_from_gradients(
    dtau_dx: np.ndarray,
    dtau_dy: np.ndarray,
    K_g: float,
) -> tuple[np.ndarray, np.ndarray]:
    return -K_g * dtau_dx, -K_g * dtau_dy


def radial_acceleration_from_g(
    g_x: np.ndarray,
    g_y: np.ndarray,
    dx_pix: np.ndarray,
    dy_pix: np.ndarray,
) -> np.ndarray:
    """Project g onto cylindrical radial direction in disk plane."""
    r = np.sqrt(dx_pix**2 + dy_pix**2)
    r_safe = np.where(r > 0, r, np.nan)
    ux = dx_pix / r_safe
    uy = dy_pix / r_safe
    return g_x * ux + g_y * uy
