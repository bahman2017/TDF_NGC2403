# Project plan — staged roadmap

This document defines the implementation stages for the TDF_NGC2403 companion repository. **Current status: Stage 6B real 2D τ-map build/audit implemented; verified FITS staging pending locally; lensing/deflection prediction pending.**

**Direction change:** Stage 6 follows the TDF paper **map route** (Σ_b → J_τ → τ → ∇τ → g). The previously proposed k-knot radial smoothing stage is **cancelled**.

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

## Stage 6: Real 2D τ-map construction

- [x] Public FITS source registry and inventory
- [x] Normalized HI + IRAC baryonic source map (dimensionless proxy)
- [x] Static weak-field solve: (−κ_τ ∇² + μ_τ²) τ = S_τ
- [x] ∇τ and g_τ = −K_g ∇τ maps
- [x] Radial annulus projection vs Stage 5 missing acceleration
- [x] Frozen τ-map manifest (for later lensing)
- [x] CLI: `--check-data`, `--build-map`
- [ ] Requires locally staged real FITS (not committed)
- [ ] No k-knot smoothing; no separate halo; no lensing yet

## Stage 6A: 2D FITS acquisition and verification

- [x] Source registry with manual download instructions
- [x] `--check`, `--download`, `--verify` CLI
- [x] Checksum and FITS identity verification
- [x] `scripts/stage_ngc2403_2d_data.py` wrapper
- [x] `docs/ngc2403_2d_data_acquisition.md`
- [ ] Real THINGS HI + IRAC FITS staged locally (operator task)

## Stage 6B: Real τ-map build and audit

- [x] `--build-map` requires verified FITS (refuses missing/rejected)
- [x] Audit report and build audit CSV
- [x] Frozen manifest with checksums and lensing warning
- [x] Radial diagnostic comparison vs Stage 5 (parameter_count ≤ 1)
- [ ] Production build on real NGC 2403 FITS (pending local staging)
- [ ] No lensing prediction yet

## Stage 7: Frozen-map validation / radial projection audit

- Verify radial consistency of frozen 2D map
- Document geometry sensitivity
- Compare against Stage 3–5 baselines on equal footing

## Stage 8: Lensing/deflection prediction from frozen τ-map

- **Freeze** the 2D τ-map from Stage 6 — no retuning for lensing
- Predict deflection from g_τ = −K_g ∇τ
- Config: `configs/ngc2403_lensing_prediction.yaml`

## Stage 9: Reproducibility report and paper figures

- Single-command or scripted reproduction of all stages
- Version-pinned dependencies and config hashes
- Publication-quality figures with conservative captions

---

Each stage should be mergeable independently where possible. Do not skip validation or baseline comparisons when adding TDF stages.
