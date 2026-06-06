# Paper notes — conservative wording

Draft language for manuscripts and figure captions. Adjust when results exist; do not overclaim in bootstrap stage.

## One-sentence summary (recommended)

> NGC 2403 is used as a reproducible SPARC-style test case for evaluating whether the missing acceleration normally modeled with a dark matter halo can be reconstructed as a smooth, regularized τ-geometry, and whether the same frozen τ-map produces lensing/deflection predictions consistent with observational constraints.

## Abstract framing (template)

We present a reproducible computational pipeline applying the Time-Delay Field (TDF) framework to the nearby spiral NGC 2403. Using public rotation-curve and baryonic mass data, we compare baryonic-only, standard halo (NFW, Burkert), and optional MOND/RAR baselines against a τ-geometry reconstruction in which missing acceleration is parameterized as \(a_{\mathrm{miss}} = K_g \, d\tau/dr\). After regularizing the radial τ-profile and extending it to a constrained two-dimensional map, we **freeze** the τ-field and examine lensing/deflection predictions from \(g_\tau = -K_g \nabla\tau\). We do **not** claim that TDF eliminates the need for dark matter; we report whether a single smooth τ-field can simultaneously describe dynamical and lensing constraints for this galaxy.

## Methods — notation paragraph

The delay-time field τ(x, t) is related to observable accelerations through the gravitational projection coefficient \(K_g\). Dynamical stiffness in the two-dimensional field equation is denoted \(\kappa_\tau\). We use distinct symbols for projection (\(K_g\)) and stiffness (\(\kappa_\tau\)) to prevent confusion.

## Results section — discipline

- Report parameter counts for every model
- Show holdout or independent radial bins where possible
- State when lensing data are insufficient for a strong test
- Use "consistent with" rather than "proves" or "confirms absence of dark matter"

## Discussion — what we are not claiming

- TDF on one galaxy does not falsify ΛCDM globally
- Agreement with rotation curves does not automatically validate lensing without a frozen-map test
- Competing baryonic and modified-gravity explanations must be discussed fairly

## Figure caption template (real 2D τ-map, Stage 6B)

> A first real-data 2D τ-map for NGC 2403 is constructed from verified public HI and IRAC baryonic FITS inputs by solving a static weak-field τ equation. The radial projection of the map is compared diagnostically to the SPARC-derived missing acceleration from Stage 5. The resulting map is frozen for later independent lensing/deflection tests. **This is not a final validation of TDF.** No lensing prediction has been generated.

## Figure caption template (real 2D τ-map scaffold, Stage 6)

> A first 2D τ-map is constructed from public baryonic map data by solving a static weak-field τ equation. The resulting map is frozen for later independent lensing/deflection tests. **This is not yet a final validation of TDF.** No lensing prediction has been generated.

## Figure caption template (raw τ-gradient, Stage 5)

> NGC 2403 raw radial τ-gradient reconstructed from missing acceleration at fixed \(K_g = 1\) (normalization convention) and \(\tau(r_{\min}) = 0\). **No smoothing, regularization, 2D τ-map, or lensing prediction was performed.** This is a direct reconstruction check only, not a final TDF claim and not a comparison victory over NFW.

## Figure caption template (MOND/RAR baselines, Stage 4)

> NGC 2403 rotation curve compared to canonical RAR and MOND baselines at fixed a₀ = g† = 1.2×10⁻¹⁰ m/s² and fixed M/L = 0.5. The MOND/RAR baseline provides an additional non-halo comparison for future τ-geometry evaluation. **No τ-field was fit; no a₀ was fitted.**

## Figure caption template (halo baselines, Stage 3)

> NGC 2403 rotation curve (points) compared to baryonic-only, NFW, and Burkert total models at fixed M/L = 0.5. NFW and Burkert are effective two-parameter velocity baselines for fair comparison with future τ-geometry reconstructions. **No τ-field was fit.**

## Figure caption template (baryonic-only baseline, Stage 2)

> NGC 2403 rotation curve from SPARC (points with errors) compared to the baryonic-only prediction at fixed disk/bulge M/L = 0.5 (line). Gas, disk, and bulge contributions shown separately. The baryonic-only baseline quantifies the residual that later stages compare against halo, MOND/RAR, and τ-geometry models. **No dark matter halo or τ-field was fit.**

## Figure caption template (radial, future TDF)

> Radial reconstruction for NGC 2403. Observed rotation curve (points), baryonic contribution (dashed), and TDF τ-model (solid). Missing acceleration inferred as \(a_{\mathrm{miss}} = [v_{\mathrm{obs}}^2 - v_{\mathrm{bar}}^2]/r\) and compared to \(K_g \, d\tau/dr\) from the regularized profile. NFW/Burkert baselines shown for comparison; parameter counts in Table X.

## Figure caption template (lensing, future)

> Deflection predictions from the **frozen** two-dimensional τ-map (Stage 8), with no additional lensing-specific tuning. Compare to available constraints (Table Y). Limitations of weak-lensing data for NGC 2403 are noted in the caption.

## Keywords (suggested)

NGC 2403, rotation curves, Time-Delay Field, τ-geometry, reproducibility, SPARC, missing acceleration
