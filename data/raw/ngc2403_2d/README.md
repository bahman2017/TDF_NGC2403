# NGC 2403 2D baryonic map inputs (Stage 6)

Production τ-map construction requires **real public FITS maps** placed locally. This directory is **gitignored for large FITS files**; only README, manifest, and `.gitkeep` placeholders are tracked.

## Required files

| Component | Expected path | Preferred source |
|-----------|---------------|------------------|
| HI moment-0 | `hi/ngc2403_hi_moment0.fits` | THINGS or documented public HI product |
| Stellar IR 3.6 µm | `stellar_ir/ngc2403_irac_36um.fits` | Spitzer IRAC via LVL / S4G / SINGS |

## Setup

1. Download FITS files from the URLs in `manifest/ngc2403_2d_source_registry.yaml`.
2. Place them at the expected local paths above.
3. Run data check:

```bash
python -m src.tau_map_2d --config configs/ngc2403_tau_map_2d.yaml --check-data
```

4. When inventory reports `verified`, build the map:

```bash
python -m src.tau_map_2d --config configs/ngc2403_tau_map_2d.yaml --build-map
```

## Policy

- **Do not** commit large raw FITS unless license-safe and small.
- Record SHA-256 checksums in the source registry after download.
- Production code **must not** substitute synthetic maps when real files are missing.
