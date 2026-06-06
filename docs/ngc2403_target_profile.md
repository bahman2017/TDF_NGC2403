# NGC 2403 — target profile

## Why this galaxy?

NGC 2403 is a standard benchmark for disk galaxy dynamics and a practical choice for a **public-data, reproducible** TDF test case.

## Basic properties

| Property | Approximate value | Notes |
|----------|-------------------|-------|
| Type | Sc spiral | Pure disk, no bulge dominance |
| Distance | ~3.2 Mpc | Cepheid / TRGB distance scale |
| Inclination | ~62° | Well determined for deprojection |
| Mass model literature | Extensive | HI + stellar components |

## Scientific suitability

1. **Data quality** — Long radial extent in HI and optical rotation curves; included in SPARC with homogeneous processing
2. **Baryonic dominance at inner radii** — Clear transition region where \(v_{\mathrm{obs}} > v_{\mathrm{bar}}\), i.e. measurable missing acceleration
3. **Not overly complex** — No strong active nucleus; bar modest compared to SB galaxies (still check axisymmetry assumption)
4. **Community familiarity** — Results comparable to published NFW/Burkert/MOND fits in the literature
5. **Reproducibility** — Public catalogs reduce proprietary-data friction

## Role in this repository

NGC 2403 is the **single** end-to-end target for Stages 1–10:

- Ingest one consistent SPARC-style dataset
- Run all baselines and TDF reconstruction on the same radii and uncertainties
- Extend to 2D τ-map and lensing checks without changing galaxy

## Cautions

- Single-galaxy success does not generalize to the SPARC population
- Outer HI regions have lower surface brightness and higher fractional errors
- Distance and inclination systematics affect \(v_{\mathrm{obs}}\) and \(v_{\mathrm{bar}}\) alike — document in Stage 1 metadata

## Bootstrap status

No NGC 2403 data are present in the repository yet. This profile describes the **intended** target only.
