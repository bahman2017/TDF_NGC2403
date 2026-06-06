# Project plan — staged roadmap

This document defines the implementation stages for the TDF_NGC2403 companion repository. **Current status: Stage 0 complete (bootstrap only).**

## Stage 0: Repository bootstrap

- [x] Directory structure, documentation, config placeholders
- [x] Minimal Python package (`pyproject.toml`)
- [x] Smoke validation and pytest structural checks
- [ ] No scientific computation yet

## Stage 1: Public data ingestion

- Fetch or import SPARC-style rotation-curve and baryonic decomposition data for NGC 2403
- Normalize units, radii, and uncertainties
- Write processed tables to `data/processed/`
- Provenance metadata in output headers

## Stage 2: Baryonic-only model

- Compute \(v_{\mathrm{bar}}(r)\) from stellar, gas, and bulge components
- Compare to \(v_{\mathrm{obs}}(r)\); quantify residual missing acceleration
- Baseline for all subsequent comparisons

## Stage 3: NFW and Burkert baselines

- Fit standard dark-matter halo profiles (NFW, Burkert) to rotation-curve residuals
- Track free parameters and goodness-of-fit metrics
- Store best-fit parameters and model curves in `outputs/tables/`

## Stage 4: Optional MOND/RAR baseline

- Implement or import MOND / Radial Acceleration Relation baseline
- Same comparison metrics as Stages 2–3
- Optional; enabled via config

## Stage 5: τ-gradient reconstruction

- From missing acceleration: \(a_{\mathrm{miss}}(r) = K_g \, d\tau/dr\)
- Reconstruct \(d\tau/dr\) and integrate to radial \(\tau(r)\) profile
- Use \(K_g\) normalization from config (placeholder until calibrated)

## Stage 6: Radial τ-profile smoothing / regularization

- Apply chosen smoothing (spline, Tikhonov, etc.) per config
- Enforce monotonicity or boundary conditions as documented in `assumptions.md`
- Output regularized \(\tau(r)\) to `data/processed/`

## Stage 7: Model comparison and holdout validation

- Compare baryonic-only, NFW, Burkert, optional MOND/RAR, and TDF τ-reconstruction
- Track parameter counts; use train/holdout or cross-validation where applicable
- Summary tables and comparison figures in `outputs/`

## Stage 8: Constrained 2D τ-map

- Extend regularized radial profile to axisymmetric 2D \(\tau(x,y)\)
- Solve constrained field equation: \(\kappa_\tau \nabla^2\tau - V'(\tau) = J_\tau(x,y)\)
- Config: `configs/ngc2403_tau_map_2d.yaml`

## Stage 9: Frozen τ-map lensing / deflection prediction

- **Freeze** the 2D τ-map from Stage 8 — no retuning for lensing
- Predict deflection/lensing from \(g_\tau = -K_g \nabla\tau\)
- Compare to available constraints (where public data exist)
- Config: `configs/ngc2403_lensing_prediction.yaml`

## Stage 10: Reproducibility report and paper figures

- Single-command or scripted reproduction of all stages
- Version-pinned dependencies and config hashes
- Publication-quality figures with conservative captions

---

Each stage should be mergeable independently where possible. Do not skip validation or baseline comparisons when adding TDF stages.
