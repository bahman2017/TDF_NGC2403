# NGC 2403 2D FITS data acquisition (Stage 6A)

This stage makes it **reproducible to stage and verify** the real public FITS inputs required by the Stage 6 2D τ-map scaffold. It does **not** generate production τ-maps and does **not** substitute synthetic FITS files.

## Purpose

The TDF map route needs real 2D baryonic maps:

```
Σ_b(x,y) → J_τ(x,y) → τ(x,y) → ∇τ(x,y) → g_tot(x,y)
```

Stage 6A closes the data gap between the solver scaffold and locally staged FITS files.

## Required local paths

| Component | Path |
|-----------|------|
| HI moment-0 | `data/raw/ngc2403_2d/hi/ngc2403_hi_moment0.fits` |
| IRAC 3.6 µm | `data/raw/ngc2403_2d/stellar_ir/ngc2403_irac_36um.fits` |

Raw FITS are **gitignored**. Do not commit large files unless explicitly license-safe and approved.

## Data sources

### HI — THINGS

- **Archive:** THINGS DR1 — https://www.astro.uni-bonn.de/~walterm/THINGS/DR1/
- **Product:** NGC 2403 HI moment-0 (or equivalent integrated HI map)
- **Citation:** Walter, F. et al. 2008, AJ, 136, 2563

THINGS does not expose a single stable direct URL in this repository. **Manual download is required.**

### Stellar proxy — Spitzer IRAC 3.6 µm

- **Archive:** IRSA S4G (alternatives: LVL, SINGS) — https://irsa.ipac.caltech.edu/data/SPITZER/S4G/
- **Product:** IRAC channel 1 (3.6 µm) 2D map for NGC 2403
- **Citation:** Sheth, K. et al. 2010, PASP, 122, 1397 (S4G)

IRSA queries are interactive. **Manual staging is required** unless a verified `candidate_download_url` is added to the registry.

## Manual download checklist

1. Confirm target galaxy: **NGC 2403** (not a wrong ID or pointing).
2. Download HI moment-0 FITS → save to `data/raw/ngc2403_2d/hi/ngc2403_hi_moment0.fits`
3. Download IRAC 3.6 µm FITS → save to `data/raw/ngc2403_2d/stellar_ir/ngc2403_irac_36um.fits`
4. Record SHA-256 checksums in `data/raw/ngc2403_2d/manifest/ngc2403_2d_source_registry.yaml` (optional but recommended)
5. Verify FITS readability and component identity
6. Build τ-map only after verification passes

## Commands

### Check local staging (no network)

```bash
python -m src.data_ingestion.ngc2403_2d_acquire --config configs/ngc2403_tau_map_2d.yaml --check
python scripts/stage_ngc2403_2d_data.py --config configs/ngc2403_tau_map_2d.yaml --check
```

### Verify staged FITS

```bash
python -m src.data_ingestion.ngc2403_2d_acquire --config configs/ngc2403_tau_map_2d.yaml --verify
python scripts/stage_ngc2403_2d_data.py --config configs/ngc2403_tau_map_2d.yaml --verify
```

### Optional automated download (only if registry URL is confirmed)

```bash
python -m src.data_ingestion.ngc2403_2d_acquire --config configs/ngc2403_tau_map_2d.yaml --download
```

If no reliable URL is configured, this prints manual instructions and exits successfully (use `--strict` for nonzero exit).

### Build τ-map (after verified FITS)

```bash
python -m src.tau_map_2d --config configs/ngc2403_tau_map_2d.yaml --build-map
```

## Registry

Source metadata: `data/raw/ngc2403_2d/manifest/ngc2403_2d_source_registry.yaml`

Generated reports:

- `outputs/tables/ngc2403_tau_map_2d_source_inventory.csv`
- `outputs/reports/ngc2403_tau_map_2d_data_status.md`

## Policy

- **No production synthetic substitute** for missing FITS
- **No fake τ-map** when data are missing
- Verify band/product identity before `--build-map`
