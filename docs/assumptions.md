# Assumptions

Initial working assumptions for TDF_NGC2403. Revise as stages add empirical constraints.

## Baryonic-only baseline (Stage 2)

- Disk and bulge stellar **M/L are fixed** in `configs/ngc2403_radial.yaml` (`ml_disk = ml_bulge = 0.5` by default)
- M/L values are **not fitted** in Stage 2; `parameter_count = 0` for information criteria
- Baryonic speed from SPARC components:

  \[
  v_{\mathrm{bar}} = \sqrt{v_{\mathrm{gas}}^2 + \mathrm{M/L}_{\mathrm{disk}}\, v_{\mathrm{disk,ML=1}}^2 + \mathrm{M/L}_{\mathrm{bulge}}\, v_{\mathrm{bulge,ML=1}}^2}
  \]

- SPARC `Vgas` includes helium factor 1.33; `Vdisk`/`Vbul` are at M/L = 1
- Raw velocity signs preserved in columns; baryonic sum uses squared terms only

## Velocity uncertainty floor (Stage 2)

- When SPARC `e_Vobs` is zero or invalid, a configurable floor (`min_velocity_uncertainty_kms`, default 1.0 km/s) is used for χ² weighting and normalized residuals
- Documented in metrics and baryonic-only report

## Real 2D τ-map (Stage 6 / 6B)

- **FITS must be verified** before production `--build-map` (Stage 6A `--verify`)
- **Normalized source map** — HI + IRAC 3.6 µm combined as dimensionless proxy until physical unit calibration is added
- **Fixed field parameters:** κ_τ, μ_τ, K_g from config (distinct roles: stiffness vs projection)
- **Optional single scalar** source_amplitude calibration to Stage 5 radial a_miss (parameter_count = 1); not a halo fit
- **Radial projection** — annulus means on the common HI/IR grid; inclination and position angle from config / radial YAML
- **Frozen map** — same τ(x,y) must be used for later lensing; no separate lensing-only τ-field

## Raw τ-gradient reconstruction (Stage 5)

- \(K_g^{\mathrm{internal}} = 1.0\) by default — **normalization convention only**
- Changing \(K_g\) rescales \(d\tau/dr\) and \(\tau\) but not the reconstructed acceleration \(K_g\, d\tau/dr\)
- Gauge: \(\tau(r_{\min}) = 0\)
- Integration: cumulative trapezoidal rule over sorted radii
- **No smoothing**, **no regularization**, **no free τ parameters** fitted
- Negative \(a_{\mathrm{miss}}\) preserved where data imply it

## MOND/RAR canonical baselines (Stage 4)

- Fixed acceleration scale a₀ = g† = 1.2×10⁻¹⁰ m/s² (configurable, not fitted)
- Models: `rar_canonical`, `mond_simple_canonical`, `mond_standard_canonical`
- parameter_count = 0 for all canonical models
- Baryonic M/L fixed from Stage 2; no external field effect modeling

## Halo baseline fitting (Stage 3)

- NFW and Burkert use **effective two-parameter velocity forms** for radial comparison
- Not cosmological concentration–mass constrained halos in this stage
- Fitted in log₁₀ space: `log10_v_scale_kms`, `log10_r_scale_kpc`
- Optimizer: `scipy.optimize.least_squares` with deterministic multi-start guesses from config
- Bounds and uncertainty floor from `configs/ngc2403_radial.yaml` → `halo_baselines`
- Total velocity: `v_model = sqrt(v_bar² + v_halo²)`; M/L not refitted

## Radial reconstruction first

- Stage 5–6 operate in spherical/cylindrical symmetry: \(\tau = \tau(r)\)
- 2D map (Stage 8) must be consistent with the regularized radial profile, not independent

## No separate dark matter halo in TDF path

- TDF reconstruction interprets \(a_{\mathrm{miss}}\) via \(K_g \, d\tau/dr\)
- NFW/Burkert fits (Stage 3) are **comparison baselines**, not part of the TDF forward model

## Single τ-field for dynamics and lensing

- No separate lensing-only τ-field
- Lensing deflections derive from the **same** frozen \(\tau(x,y)\) used for rotation-curve reconstruction
- Do not retune TDF parameters differently for dynamics vs. lensing

## Fair baseline comparison

- TDF models must be compared against baryonic-only, NFW, Burkert, and (optionally) MOND/RAR on equal footing
- Same data, same radial range, same uncertainty treatment where possible

## Parameter counting

- Every fitted model records number of free parameters
- Prefer information criteria (AIC/BIC) or holdout metrics in addition to χ²

## K_g normalization

- Bootstrap config uses a placeholder \(K_g\)
- Final value must be documented with units and physical interpretation before publication

## Smoothing / regularization

- Radial \(\tau(r)\) requires explicit regularization (method in config)
- Assumption: missing acceleration is representable by a **smooth** τ-gradient; sharp features may indicate model failure or bad data

## Axisymmetry (Stage 8)

- Default 2D extension is axisymmetric unless config enables otherwise
- Document departure from axisymmetry if warps or bars become relevant

## Units

- Radii in kpc, velocities in km/s, accelerations in SI or natural units as documented in processed tables
- Consistent unit conversion in all stages
