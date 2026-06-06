# Limitations

## Current limitations (bootstrap stage)

- **No data ingested** — all paths and configs are placeholders
- **No fitted models** — no rotation curves, halos, or τ profiles computed
- **No figures with scientific content** — output directories empty except `.gitkeep`
- **K_g and κ_τ unset** — normalization and stiffness are config placeholders only
- **Single galaxy** — NGC 2403 only; no population statistics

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

- Do **not** interpret a successful NGC 2403 fit as disproof of dark matter
- Report TDF as one parameterized description of missing acceleration, subject to the checks above
- Pre-register or document holdout splits before claiming superiority over baselines

## Reproducibility gaps to close (Stages 1–10)

- Pinned dependency lockfile
- Config hash in every output artifact
- Automated reproduction script from raw data to final figures
