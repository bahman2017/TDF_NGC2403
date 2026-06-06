# NGC 2403 — target profile

## Why this galaxy?

NGC 2403 is a standard benchmark for disk galaxy dynamics and a practical choice for a **public-data, reproducible** TDF test case.

## Basic properties

| Property | Approximate value | Notes |
|----------|-------------------|-------|
| Type | Sc spiral | Pure disk, no bulge dominance |
| Distance | ~3.16 Mpc | SPARC assumed distance (D column) |
| Inclination | ~62° | Literature value; used in later stages |
| SPARC ID | NGC2403 | 73 radial mass-model rows in Lelli+2016c table |

## Scientific suitability

1. **Data quality** — Long radial extent in HI and optical rotation curves; included in SPARC with homogeneous processing
2. **Baryonic transition** — Clear region where \(v_{\mathrm{obs}} > v_{\mathrm{bar}}\), yielding measurable missing acceleration at outer radii
3. **Moderate complexity** — No strong AGN; modest bar (axisymmetry still assumed for early radial stages)
4. **Community familiarity** — Comparable to published NFW/Burkert/MOND fits in the literature
5. **Reproducibility** — Official SPARC tables remove proprietary-data friction

## Why SPARC-style public data?

- **Fixed format** — Fixed-width `.mrt` mass models with documented columns and units
- **Baryonic decomposition** — Separate gas, disk, and bulge velocity contributions
- **Provenance** — Citable public release (Lelli+2016c) with checksum-tracked ingestion manifest
- **Single command** — `python -m src.data_ingestion` reproduces processed tables from raw SPARC files

## Role in this repository

NGC 2403 is the **single** end-to-end target for Stages 1–10:

- Stage 1 ingests one consistent SPARC mass-model dataset
- Later stages run baselines and TDF reconstruction on the same radii and uncertainties
- 2D τ-map and lensing checks use the same galaxy without retuning

## Limitations of radial mass-model data only

- **1D profile** — SPARC table is azimuthally averaged; no native 2D geometry until Stage 8
- **M/L systematics** — Default M/L = 0.5 for disk/bulge is configurable but carries stellar population uncertainty
- **Single galaxy** — Results do not generalize to the full SPARC population
- **Outer HI errors** — Outer bins have larger fractional uncertainties
- **No lensing in Stage 1** — Radial dynamics alone cannot test frozen τ-map lensing predictions

## Conservative framing

NGC 2403 tests whether missing acceleration **can be parameterized** as a smooth τ-geometry in a reproducible pipeline. It does **not** by itself falsify dark matter or validate TDF globally.

## Current data status

Run Stage 1 ingestion to populate `data/processed/ngc2403_radial.csv` from SPARC. Processed files are generated locally and not committed to git.
