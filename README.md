# TDF_NGC2403

Reproducible computational companion repository for testing the **Time-Delay Field (TDF) / τ-geometry** hypothesis on **NGC 2403**.

## Purpose

NGC 2403 is used as a reproducible SPARC-style test case for evaluating whether the missing acceleration normally modeled with a dark matter halo can be reconstructed as a smooth, regularized τ-geometry, and whether the same frozen τ-map produces lensing/deflection predictions consistent with observational constraints.

This repository provides a staged, config-driven workflow to:

1. Ingest public rotation-curve and baryonic decomposition data
2. Fit baryonic-only and standard baseline models (NFW, Burkert, optional MOND/RAR)
3. Reconstruct a radial τ-gradient from missing acceleration
4. Regularize and extend the τ-profile into a constrained 2D τ-map
5. Freeze the τ-map and generate lensing/deflection predictions from the same field

## Scientific claim discipline

This project **does not** claim that TDF disproves dark matter. All documentation and outputs use conservative language. TDF is evaluated as an alternative geometric parameterization of missing acceleration, compared against fair baselines with tracked parameter counts and holdout validation.

## Target galaxy

**NGC 2403** — a nearby, well-studied spiral with high-quality public rotation-curve and baryonic mass models. See [`docs/ngc2403_target_profile.md`](docs/ngc2403_target_profile.md) for rationale.

## Reproducibility-first design

- Configuration files in `configs/` drive each pipeline stage
- Raw SPARC data live in `data/raw/sparc/`; processed products in `data/processed/`
- Figures, tables, and reports are written to `outputs/` (generated locally; not committed except `.gitkeep`)
- Staged roadmap in [`docs/project_plan.md`](docs/project_plan.md)

## Setup

Requires Python 3.10+. Runtime dependencies: `pyyaml`, `matplotlib`, `numpy`, `scipy` (scipy used for deterministic halo fitting in Stage 3).

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

## Stage 1: SPARC data ingestion

Ingest, validate, and normalize public NGC 2403 radial data from SPARC mass models. **No model fitting is performed in this stage.**

```bash
python -m src.data_ingestion --config configs/ngc2403_radial.yaml
# equivalent:
python -m src.data_ingestion.ngc2403_ingest --config configs/ngc2403_radial.yaml
```

### Generated files (after ingestion)

| File | Description |
|------|-------------|
| `data/processed/ngc2403_radial.csv` | Normalized radial table with baryonic and acceleration columns |
| `data/processed/ngc2403_metadata.json` | Provenance and summary metadata |
| `data/processed/ngc2403_ingestion_manifest.json` | Checksums, config, validation status |
| `outputs/reports/ngc2403_data_ingestion_report.md` | Human-readable ingestion report |
| `outputs/tables/ngc2403_data_preview.csv` | First rows preview |

Raw SPARC files are cached under `data/raw/sparc/` (not committed). See [`data/raw/sparc/README.md`](data/raw/sparc/README.md).

## Stage 2: Baryonic-only baseline diagnostics

Compute baryonic-only rotation speeds at fixed M/L, quantify velocity and acceleration residuals, and produce diagnostic figures. **This is a baseline diagnostic only** — not a final model comparison and not a TDF result.

```bash
python -m src.models --config configs/ngc2403_radial.yaml
# equivalent:
python -m src.models.baryonic_only --config configs/ngc2403_radial.yaml
```

Requires Stage 1 processed CSV. M/L values are **fixed by config**, not fitted.

### Generated files (after Stage 2)

| File | Description |
|------|-------------|
| `outputs/tables/ngc2403_baryonic_only_profile.csv` | Per-radius diagnostics |
| `outputs/tables/ngc2403_baryonic_only_metrics.csv` | RMSE, χ², AIC, BIC, etc. |
| `outputs/reports/ngc2403_baryonic_only_report.md` | Reproducible baseline report |
| `outputs/figures/ngc2403_baryonic_rotation_curve.png` | Observed vs baryonic curve |
| `outputs/figures/ngc2403_baryonic_residuals.png` | Velocity residuals |
| `outputs/figures/ngc2403_missing_acceleration.png` | Acceleration comparison |

## Stage 3: NFW and Burkert halo baselines

Fit standard two-parameter effective NFW and Burkert halo models on top of fixed baryonic components. **Standard halo-baseline comparison only** — not a TDF result.

```bash
python -m src.models.halo_baselines --config configs/ngc2403_radial.yaml
# equivalent:
python -m src.fitting --config configs/ngc2403_radial.yaml
```

Requires Stage 2 baryonic profile. Uses **scipy** (`least_squares`) for deterministic multi-start optimization.

### Generated files (after Stage 3)

| File | Description |
|------|-------------|
| `outputs/tables/ngc2403_halo_model_profiles.csv` | Per-radius NFW and Burkert profiles |
| `outputs/tables/ngc2403_halo_model_metrics.csv` | Fit metrics per halo model |
| `outputs/tables/ngc2403_model_comparison_stage3.csv` | baryonic-only vs NFW vs Burkert |
| `outputs/reports/ngc2403_halo_baselines_report.md` | Halo baseline report |
| `outputs/figures/ngc2403_halo_rotation_curve.png` | Observed vs halo models |
| `outputs/figures/ngc2403_halo_residuals.png` | Residuals by model |
| `outputs/figures/ngc2403_halo_model_comparison.png` | RMSE/AIC bar comparison |

## Stage 4: MOND/RAR canonical baselines

Add RAR and MOND (simple/standard) baselines at fixed a₀ = g† = 1.2×10⁻¹⁰ m/s². **Optional comparison baseline only** — no τ reconstruction, no a₀ fitting.

```bash
python -m src.models.mond_baseline --config configs/ngc2403_radial.yaml
```

Requires Stage 2 baryonic profile. Reuses Stage 2 and Stage 3 metrics in the Stage 4 comparison table.

### Generated files (after Stage 4)

| File | Description |
|------|-------------|
| `outputs/tables/ngc2403_mond_rar_profiles.csv` | Per-radius RAR and MOND profiles |
| `outputs/tables/ngc2403_mond_rar_metrics.csv` | Metrics per MOND/RAR model |
| `outputs/tables/ngc2403_model_comparison_stage4.csv` | Full 6-model comparison |
| `outputs/reports/ngc2403_mond_rar_report.md` | MOND/RAR baseline report |
| `outputs/figures/ngc2403_mond_rar_rotation_curve.png` | Observed vs MOND/RAR curves |
| `outputs/figures/ngc2403_mond_rar_residuals.png` | Residuals by model |
| `outputs/figures/ngc2403_model_comparison_stage4.png` | RMSE/AIC for all baselines |

## Stage 5: Raw radial τ-gradient reconstruction

Direct reconstruction of dτ/dr from missing acceleration at fixed K_g = 1.0 (normalization convention). **Raw reconstruction only** — no smoothing, no regularization, no 2D τ-map, no lensing. This is not a final TDF claim.

```bash
python -m src.tau_reconstruction --config configs/ngc2403_radial.yaml
# equivalent:
python -m src.tau_reconstruction.radial_reconstruction --config configs/ngc2403_radial.yaml
```

Requires Stage 2 baryonic profile.

### Generated files (after Stage 5)

| File | Description |
|------|-------------|
| `outputs/tables/ngc2403_tau_gradient_profile.csv` | Per-radius τ-gradient and raw τ |
| `outputs/tables/ngc2403_tau_reconstruction_metrics.csv` | Reconstruction diagnostics |
| `outputs/reports/ngc2403_tau_gradient_report.md` | τ-gradient report |
| `outputs/figures/ngc2403_tau_gradient.png` | dτ/dr vs radius |
| `outputs/figures/ngc2403_tau_profile_raw.png` | Raw cumulative τ(r) |
| `outputs/figures/ngc2403_tau_reconstructed_rotation_check.png` | v_obs vs τ-model check |
| `outputs/figures/ngc2403_tau_missing_acceleration_check.png` | a_miss vs K_g dτ/dr |

## Stage 6: Real 2D τ-map (map-based route)

Build a **real 2D τ-map** from public HI + IRAC baryonic FITS maps via:

Σ_b(x,y) → J_τ → τ(x,y) → ∇τ → g_τ

**Not** k-knot radial smoothing. Requires locally staged FITS files (see `data/raw/ngc2403_2d/README.md`).

```bash
# Check data availability (always safe; writes inventory + status report)
python -m src.tau_map_2d --config configs/ngc2403_tau_map_2d.yaml --check-data

# Build map when required FITS are present
python -m src.tau_map_2d --config configs/ngc2403_tau_map_2d.yaml --build-map
```

Missing FITS files are **expected** until downloaded. Production code does **not** substitute synthetic maps.

### Data acquisition (Stage 6A)

Stage and verify real public FITS before building the τ-map:

```bash
python -m src.data_ingestion.ngc2403_2d_acquire --config configs/ngc2403_tau_map_2d.yaml --check
python -m src.data_ingestion.ngc2403_2d_acquire --config configs/ngc2403_tau_map_2d.yaml --verify
python scripts/stage_ngc2403_2d_data.py --config configs/ngc2403_tau_map_2d.yaml --check
```

See `docs/ngc2403_2d_data_acquisition.md`. **Stage 6B `--build-map` requires verified FITS** (run `--verify` first).

### Stage 6B: Real build and audit

After FITS are staged and verified:

```bash
python -m src.data_ingestion.ngc2403_2d_acquire --config configs/ngc2403_tau_map_2d.yaml --verify
python -m src.tau_map_2d --config configs/ngc2403_tau_map_2d.yaml --build-map
```

Raw FITS remain **gitignored** — stage them locally only. **No lensing prediction has been made yet.**

### Generated files (after successful `--build-map`)

| File | Description |
|------|-------------|
| `outputs/tables/ngc2403_tau_map_2d_source_inventory.csv` | FITS inventory |
| `outputs/reports/ngc2403_tau_map_2d_data_status.md` | Data availability status |
| `outputs/maps/ngc2403_tau_map_2d.fits` | Frozen τ-map |
| `outputs/maps/ngc2403_frozen_tau_map_manifest.json` | Frozen manifest (use unchanged for lensing) |
| `outputs/reports/ngc2403_tau_map_2d_report.md` | Build report |
| `outputs/reports/ngc2403_tau_map_2d_audit_report.md` | Stage 6B audit report |
| `outputs/tables/ngc2403_tau_map_2d_build_audit.csv` | Build audit inventory |

No lensing prediction in this stage. The frozen manifest must be used unchanged for later lensing/deflection tests.

## Validation and tests

After Stages 1–5:

```bash
python -m src.validation.smoke_validate
```

Structure only (no generated outputs required):

```bash
python -m src.validation.smoke_validate --structure-only
```

Skip Stage 2 output check (Stage 1 still required unless `--structure-only`):

```bash
python -m src.validation.smoke_validate --skip-stage2
python -m src.validation.smoke_validate --skip-stage3
python -m src.validation.smoke_validate --skip-stage4
python -m src.validation.smoke_validate --skip-stage5
```

Run the test suite (no network required):

```bash
python -m pytest -v
```

## Workflow (current and planned)

```bash
# Validation
python -m src.validation.smoke_validate
python -m pytest -v

# Stage 1: SPARC ingestion (implemented)
python -m src.data_ingestion --config configs/ngc2403_radial.yaml

# Stage 2: baryonic-only baseline (implemented)
python -m src.models --config configs/ngc2403_radial.yaml

# Stage 3: NFW/Burkert halo baselines (implemented)
python -m src.models.halo_baselines --config configs/ngc2403_radial.yaml

# Stage 4: MOND/RAR baselines (implemented)
python -m src.models.mond_baseline --config configs/ngc2403_radial.yaml

# Stage 5: raw τ-gradient reconstruction (implemented)
python -m src.tau_reconstruction --config configs/ngc2403_radial.yaml

# Stage 6: real 2D τ-map (implemented; FITS data pending until staged)
python -m src.tau_map_2d --config configs/ngc2403_tau_map_2d.yaml --check-data

# Stage 7: lensing from frozen τ-map (not yet implemented)

# Stage 8: 2D τ-map (not yet implemented)
# python -m src.tau_map_2d.build --config configs/ngc2403_tau_map_2d.yaml

# Stage 9: lensing prediction from frozen τ-map (not yet implemented)
# python -m src.lensing_prediction.predict --config configs/ngc2403_lensing_prediction.yaml
```

## Current status

- **Stage 0 (bootstrap):** complete
- **Stage 1 (SPARC ingestion):** complete
- **Stage 2 (baryonic-only baseline):** complete
- **Stage 3 (NFW/Burkert halo baselines):** complete
- **Stage 4 (MOND/RAR baselines):** complete
- **Stage 5 (raw τ-gradient reconstruction):** complete
- **Stage 6 (real 2D τ-map scaffold):** complete
- **Stage 6A (2D FITS acquisition):** complete
- **Stage 6B (real τ-map build/audit):** implemented; requires verified local FITS
- **Stages 7–10:** pending (lensing/deflection prediction not yet implemented)

## Documentation

| Document | Description |
|----------|-------------|
| [`docs/project_plan.md`](docs/project_plan.md) | Staged roadmap |
| [`docs/theory_summary.md`](docs/theory_summary.md) | TDF equations (K_g, κ_τ notation) |
| [`docs/data_sources.md`](docs/data_sources.md) | SPARC sources and column conventions |
| [`docs/assumptions.md`](docs/assumptions.md) | Working assumptions |
| [`docs/limitations.md`](docs/limitations.md) | Limitations and falsifiability |
| [`docs/paper_notes.md`](docs/paper_notes.md) | Paper-ready conservative wording |
| [`docs/ngc2403_target_profile.md`](docs/ngc2403_target_profile.md) | Why NGC 2403 |

## Notation

- **τ(x, t)** — physical delay-time field
- **K_g** — gravitational projection coefficient
- **κ_τ** — dynamical stiffness of the τ-field

The former ambiguous single-coefficient notation is not used in this repository.

## License

MIT (see repository license file when added).
