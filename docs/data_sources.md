# Data sources

**Status:** Documented only. No external data have been downloaded in the bootstrap stage.

## Primary target: NGC 2403

NGC 2403 is a nearby Sc spiral (distance ≈ 3.2 Mpc) with extensive rotation-curve and baryonic mass literature suitable for SPARC-style analysis.

## Intended public sources

### SPARC database

- **What:** Spitzer Photometry & Accurate Rotation Curves — 175 disk galaxies with homogeneous rotation curves and baryonic mass models
- **Use:** Template for data format, units, and baryonic decomposition (stars + gas)
- **NGC 2403:** Included in SPARC; rotation curve and \(v_{\mathrm{bar}}\) decomposition available
- **Reference:** Lelli, McGaugh & Schombert (2016), AJ 152, 157
- **Access:** Public catalog; URL to be pinned in Stage 1 ingestion script

### Literature rotation curves

- Fraternali et al., de Blok & Bosma, and related HI/optical rotation-curve papers for NGC 2403
- Use for cross-checks and uncertainty estimates

### Baryonic mass models

- Stellar mass from 3.6 μm photometry (SPARC convention)
- Gas mass from HI surface density profiles
- No separate dark matter component in TDF reconstruction path

### Lensing / deflection (Stage 9)

- NGC 2403 is not a strong lens; weak-lensing and satellite kinematics constraints are limited
- Document which constraints are actually available before Stage 9 claims
- Any lensing comparison must state data limitations explicitly

## Local paths (after ingestion)

| Role | Path |
|------|------|
| Raw downloads | `data/raw/` |
| Processed curves | `data/processed/` |
| Config input paths | `configs/ngc2403_radial.yaml` → `input.*` keys |

## Provenance requirements (Stage 1+)

- Source URL, retrieval date, and file checksum in metadata sidecar
- Version of SPARC or other catalog noted in `outputs/reports/`
- No committed large binary data in git; `.gitignore` excludes `data/raw/*` except `.gitkeep`

## Not downloaded yet

Bootstrap stage does not fetch any of the above. Run ingestion only after explicit Stage 1 implementation and user approval of network access.
