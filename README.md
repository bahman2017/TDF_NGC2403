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

Requires Python 3.10+.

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

## Validation and tests

After ingestion, structural and Stage 1 checks:

```bash
python -m src.validation.smoke_validate
```

Structure only (no ingestion outputs required):

```bash
python -m src.validation.smoke_validate --structure-only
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

# Stage 2–7: radial models and τ reconstruction (not yet implemented)
# python -m src.fitting.run_radial --config configs/ngc2403_radial.yaml

# Stage 8: 2D τ-map (not yet implemented)
# python -m src.tau_map_2d.build --config configs/ngc2403_tau_map_2d.yaml

# Stage 9: lensing prediction from frozen τ-map (not yet implemented)
# python -m src.lensing_prediction.predict --config configs/ngc2403_lensing_prediction.yaml
```

## Current status

- **Stage 0 (bootstrap):** complete
- **Stage 1 (SPARC ingestion):** implemented — ingest and validate radial data only; no modeling
- **Stages 2–10:** pending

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
