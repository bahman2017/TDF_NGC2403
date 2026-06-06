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
- Raw data live in `data/raw/`; processed products in `data/processed/`
- Figures, tables, and reports are written to `outputs/` (not committed except `.gitkeep` placeholders)
- Staged roadmap in [`docs/project_plan.md`](docs/project_plan.md)

## Setup

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

## Validation and tests

Structural checks (required folders, config files):

```bash
python -m src.validation.smoke_validate
```

Run the test suite:

```bash
python -m pytest
```

## Expected future workflow

Once later stages are implemented, the intended command pattern is:

```bash
# Structural validation
python -m src.validation.smoke_validate
python -m pytest

# Stage 1: data ingestion (not yet implemented)
# python -m src.data_ingestion.ingest --config configs/ngc2403_radial.yaml

# Stage 2–7: radial models and τ reconstruction (not yet implemented)
# python -m src.fitting.run_radial --config configs/ngc2403_radial.yaml

# Stage 8: 2D τ-map (not yet implemented)
# python -m src.tau_map_2d.build --config configs/ngc2403_tau_map_2d.yaml

# Stage 9: lensing prediction from frozen τ-map (not yet implemented)
# python -m src.lensing_prediction.predict --config configs/ngc2403_lensing_prediction.yaml
```

## Current status

**Bootstrap only (Stage 0).** Repository skeleton, documentation, configuration placeholders, and smoke validation are in place. No data ingestion, model fitting, τ reconstruction, or lensing prediction code has been implemented yet.

## Documentation

| Document | Description |
|----------|-------------|
| [`docs/project_plan.md`](docs/project_plan.md) | Staged roadmap |
| [`docs/theory_summary.md`](docs/theory_summary.md) | TDF equations (K_g, κ_τ notation) |
| [`docs/data_sources.md`](docs/data_sources.md) | Intended public data sources |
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
