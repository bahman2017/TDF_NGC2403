# Data sources

## Primary source: SPARC Newtonian mass models (Lelli+2016c)

NGC 2403 radial data are ingested from the official **SPARC** public release of Newtonian mass models.

| Resource | URL |
|----------|-----|
| SPARC homepage | https://astroweb.case.edu/SPARC/ |
| Combined mass-model table | https://astroweb.case.edu/SPARC/MassModels_Lelli2016c.mrt |
| Per-galaxy rotmod archive (fallback) | https://astroweb.case.edu/SPARC/Rotmod_LTG.zip |
| Galaxy sample metadata | https://astroweb.case.edu/SPARC/Table1.mrt |

**Citation (required for publications):**

> Lelli, F., McGaugh, S. S., & Schombert, J. M. 2016, AJ, 152, 157

Also cite original rotation-curve sources listed in SPARC `Table1.mrt` when relevant.

## SPARC column conventions

Fixed-width table `MassModels_Lelli2016c.mrt` columns:

| SPARC | Units | Processed name |
|-------|-------|----------------|
| ID | — | `galaxy_id` (normalized, e.g. NGC2403) |
| D | Mpc | `distance_mpc` |
| R | kpc | `radius_kpc` |
| Vobs | km/s | `v_obs_kms` |
| e_Vobs | km/s | `v_obs_err_kms` |
| Vgas | km/s | `v_gas_kms` |
| Vdisk | km/s | `v_disk_ml1_kms` |
| Vbul | km/s | `v_bulge_ml1_kms` |
| SBdisk | L☉/pc² | `sb_disk_lsun_pc2` |
| SBbul | L☉/pc² | `sb_bulge_lsun_pc2` |

### Vgas helium factor

SPARC **`Vgas` includes a factor 1.33** for cosmological helium. This is already applied in the source table; ingestion does not modify it.

### Vdisk / Vbul M/L convention

**`Vdisk` and `Vbul` are given for stellar M/L = 1** at 3.6 μm (SPARC standard).

This repository's default processed baryonic speed uses **M/L = 0.5** for disk and bulge:

```
v_bar_ml05 = sqrt(Vgas² + 0.5·Vdisk² + 0.5·Vbul²)
```

Raw velocity columns preserve SPARC sign; only squared terms enter the baryonic sum.

### Derived accelerations (Stage 1)

Internal units, not SI:

```
a_obs = v_obs² / r
a_bar = v_bar_ml05² / r
a_miss = a_obs - a_bar    (km²/s²/kpc)
```

## NGC 2403 extraction

- SPARC identifier: **`NGC2403`** (ingestion normalizes `NGC 2403` → `NGC2403`)
- All rows matching that ID in the mass-model table are extracted and sorted by radius
- Distance taken from SPARC column D (≈ 3.16 Mpc)

## Local paths

| Role | Path |
|------|------|
| Raw SPARC cache | `data/raw/sparc/MassModels_Lelli2016c.mrt` |
| Processed radial table | `data/processed/ngc2403_radial.csv` |
| Metadata | `data/processed/ngc2403_metadata.json` |
| Ingestion manifest | `data/processed/ngc2403_ingestion_manifest.json` |
| Config | `configs/ngc2403_radial.yaml` → `ingestion.*` |

## Ingestion command

```bash
python -m src.data_ingestion --config configs/ngc2403_radial.yaml
```

Downloads the mass-model table if not cached locally. Large raw files are gitignored.

## 2D baryonic maps (Stage 6)

Production τ-map construction requires **real public FITS** files staged locally:

| Component | Path | Preferred source |
|-----------|------|------------------|
| HI moment-0 | `data/raw/ngc2403_2d/hi/ngc2403_hi_moment0.fits` | THINGS DR1 |
| IRAC 3.6 µm | `data/raw/ngc2403_2d/stellar_ir/ngc2403_irac_36um.fits` | S4G / LVL / SINGS |

Registry: `data/raw/ngc2403_2d/manifest/ngc2403_2d_source_registry.yaml`

Policy:
- Record SHA-256 checksums after download
- Do not commit large FITS unless license-safe and small
- Production pipeline **must not** substitute synthetic maps when FITS are missing

Check data:

```bash
python -m src.data_ingestion.ngc2403_2d_acquire --config configs/ngc2403_tau_map_2d.yaml --check
python -m src.data_ingestion.ngc2403_2d_acquire --config configs/ngc2403_tau_map_2d.yaml --verify
python -m src.tau_map_2d --config configs/ngc2403_tau_map_2d.yaml --build-map
```

After verification, checksums are recorded in `outputs/tables/ngc2403_tau_map_2d_source_inventory.csv` and the Stage 6B audit CSV when `--build-map` succeeds. Citation text for preferred archives is in the source registry YAML.

Full guide: `docs/ngc2403_2d_data_acquisition.md`

## Lensing / deflection (Stage 8, future)

NGC 2403 is not a strong lens. Weak-lensing constraints are limited; any Stage 9 comparison must state data limitations explicitly.

## What Stage 1 does not do

- No NFW, Burkert, MOND/RAR, or τ reconstruction
- No scientific conclusions about dark matter or TDF
- No synthetic replacement for missing public data
