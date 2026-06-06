"""Tests for radial annulus projection."""

import numpy as np

from src.tau_map_2d.grid_geometry import GridGeometry, radius_kpc_grid
from src.tau_map_2d.radial_projection import annulus_radial_profile


def test_annulus_projection_toy():
    geom = GridGeometry(
        nx=21, ny=21, pixel_scale_kpc=0.5, center_x=10, center_y=10,
        inclination_deg=62.0, position_angle_deg=0.0, distance_mpc=3.16,
        geometry_source="test",
    )
    r_grid = radius_kpc_grid(geom)
    a_map = r_grid * 10.0
    mask = np.ones((21, 21), dtype=bool)
    ref = [
        {"radius_kpc": "1.0", "v_obs_kms": "100", "v_obs_err_kms": "5", "v_bar_kms": "60", "a_miss_kms2_per_kpc": "6400"},
        {"radius_kpc": "2.0", "v_obs_kms": "110", "v_obs_err_kms": "5", "v_bar_kms": "70", "a_miss_kms2_per_kpc": "3600"},
    ]
    prof = annulus_radial_profile(
        a_map, mask, geom, ref,
        galaxy_id="T", source_amplitude=1.0, K_g=1.0, kappa_tau=1.0, mu_tau=0.05,
        source_map_type="test",
    )
    assert prof
    assert all(p["n_pixels"] > 0 for p in prof)
