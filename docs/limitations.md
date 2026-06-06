# Limitations

## Current limitations (through Stage 6B)

- **FITS staging required** — production `--build-map` refuses missing or unverified HI + IRAC files
- **Physical unit calibration** — normalized HI + IRAC source map is a dimensionless proxy; WCS/reprojection may differ between surveys
- **First real 2D τ-map** — radial comparison is diagnostic only; not a final TDF claim
- **Raw τ-gradient only (Stage 5)** — no radial k-knot smoothing
- **No lensing prediction yet** — frozen map must not be retuned for lensing later; no separate lensing-only τ-field
- **Fixed M/L, fixed κ_τ/μ_τ/K_g** in Stage 6 config
- **Single galaxy** — NGC 2403 only
- **This stage cannot support a TDF claim**

## Stages 2–6 cannot support a TDF claim

The baryonic-only baseline quantifies rotation-curve residuals only. It does **not**:

- Demonstrate that baryons fail in a final or theoretical sense
- Show that TDF explains the data
- Replace or disprove a dark matter halo interpretation

Later stages must compare fair baselines before any τ-geometry interpretation.

## Methodological limitations (to address in later stages)

- Radial symmetry may oversimplify bar/warp geometry in NGC 2403
- SPARC baryonic masses carry systematic uncertainties in M/L and gas extrapolation
- Weak lensing constraints for NGC 2403 are sparse; lensing tests may be limited to order-of-magnitude consistency checks
- Alternative explanations (baryonic physics, MOND, dark matter halos) remain viable if TDF fits are not competitive on held-out data

## Falsifiability requirements (future)

The project should define explicit failure modes:

1. **Radial:** Regularized \(\tau(r)\) cannot match \(a_{\mathrm{miss}}(r)\) within uncertainties without unphysical oscillations or negative densities
2. **2D:** Constrained τ-map violates boundary conditions or diverges
3. **Lensing:** Frozen τ-map predicts deflections inconsistent with available constraints at stated confidence
4. **Baselines:** TDF requires more parameters or worse holdout performance than NFW/Burkert/MOND without compensating predictive advantage elsewhere

## Claim discipline

- Do **not** interpret baryonic-only residuals or a successful NGC 2403 τ-fit as disproof of dark matter
- Report TDF as one parameterized description of missing acceleration, subject to the checks above
- Pre-register or document holdout splits before claiming superiority over baselines

## Reproducibility gaps to close (Stages 1–10)

- Pinned dependency lockfile
- Config hash in every output artifact
- Automated reproduction script from raw data to final figures
