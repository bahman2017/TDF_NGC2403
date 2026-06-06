# Limitations

## Current limitations (through Stage 5)

- **Raw τ-gradient only** — direct algebraic reconstruction; no smoothing or regularization
- **K_g = 1 normalization** — not a calibrated physical constant in this stage
- **MOND/RAR radial algebraic only** — canonical fixed a₀/g†; no a₀ fitting, no EFE
- **Halo baselines** — effective NFW/Burkert forms; no c–M priors
- **Fixed M/L** — no stellar population or inclination fitting
- **Single galaxy** — NGC 2403 only
- **No 2D τ-map or lensing** in Stage 5
- **This stage cannot support a TDF claim**

## Stages 2–5 cannot support a TDF claim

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
