# Project plan — staged roadmap

This document defines the implementation stages for the TDF_NGC2403 companion repository. **Current status: Stage 5 complete (raw τ-gradient reconstruction); Stages 6–10 pending.**

## Stage 0: Repository bootstrap

- [x] Directory structure, documentation, config placeholders
- [x] Minimal Python package (`pyproject.toml`)
- [x] Smoke validation and pytest structural checks

## Stage 1: Public data ingestion

- [x] SPARC mass-model loader (`MassModels_Lelli2016c.mrt`)
- [x] NGC 2403 row extraction and identifier normalization
- [x] Processed CSV with baryonic (M/L=0.5) and acceleration columns
- [x] Metadata, manifest, and ingestion report
- [x] CLI: `python -m src.data_ingestion --config configs/ngc2403_radial.yaml`
- [ ] No model fitting in this stage

## Stage 2: Baryonic-only model

- [x] Compute \(v_{\mathrm{bar}}(r)\) at fixed M/L from SPARC components
- [x] Velocity and acceleration residuals vs \(v_{\mathrm{obs}}(r)\)
- [x] Diagnostic figures and metrics table
- [x] CLI: `python -m src.models --config configs/ngc2403_radial.yaml`
- [ ] No halo, MOND/RAR, or τ fit in this stage

## Stage 3: NFW and Burkert baselines

- [x] Effective two-parameter NFW velocity profile
- [x] Effective two-parameter Burkert velocity profile
- [x] Multi-start scipy least-squares fitting (log-space parameters)
- [x] Comparison table vs baryonic-only (Stage 2 metrics reused)
- [x] CLI: `python -m src.models.halo_baselines --config configs/ngc2403_radial.yaml`
- [ ] No MOND/RAR or τ fit in this stage

## Stage 4: Optional MOND/RAR baseline

- [x] RAR canonical (fixed g† = 1.2×10⁻¹⁰ m/s²)
- [x] MOND simple and standard canonical (fixed a₀)
- [x] Stage 4 comparison vs baryonic, NFW, Burkert
- [x] CLI: `python -m src.models.mond_baseline --config configs/ngc2403_radial.yaml`
- [ ] No a₀ fitting; no τ reconstruction

## Stage 5: τ-gradient reconstruction

- [x] \(a_{\mathrm{miss}} = (v_{\mathrm{obs}}^2 - v_{\mathrm{bar}}^2)/r\)
- [x] \(d\tau/dr = a_{\mathrm{miss}}/K_g\) with \(K_g = 1\) normalization convention
- [x] Cumulative trapezoid integration; \(\tau(r_{\min}) = 0\)
- [x] Raw profile, metrics, figures, report (no smoothing)
- [x] CLI: `python -m src.tau_reconstruction --config configs/ngc2403_radial.yaml`
- [ ] No smoothing, regularization, 2D map, or lensing in this stage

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
