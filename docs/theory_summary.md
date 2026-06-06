# Theory summary — TDF τ-geometry notation

This document records the equations used in TDF_NGC2403. Notation follows the revised TDF convention: **K_g** (gravitational projection coefficient) and **κ_τ** (dynamical stiffness). The former ambiguous single-coefficient notation is **not** used here.

## Fields and coefficients

| Symbol | Meaning |
|--------|---------|
| τ(x, t) | Physical delay-time field |
| K_g | Gravitational projection coefficient (links τ-gradient to acceleration) |
| κ_τ | Dynamical stiffness of the τ-field (2D Poisson-like operator) |

## Radial rotation-curve relation

Observed circular velocity decomposes as:

\[
v_{\mathrm{obs}}^2(r) = v_{\mathrm{bar}}^2(r) + v_\tau^2(r)
\]

The τ-contribution to the rotation curve:

\[
v_\tau^2(r) = r \, K_g \, \frac{d\tau}{dr}
\]

## Missing acceleration

Define the residual acceleration (what is normally attributed to dark matter in ΛCDM fits):

\[
a_{\mathrm{miss}}(r) = \frac{v_{\mathrm{obs}}^2(r) - v_{\mathrm{bar}}^2(r)}{r}
\]

In TDF, this is modeled via the τ-gradient:

\[
a_{\mathrm{miss}}(r) = K_g \, \frac{d\tau}{dr}
\]

Hence the reconstruction identity:

\[
\frac{d\tau}{dr} = \frac{v_{\mathrm{obs}}^2(r) - v_{\mathrm{bar}}^2(r)}{r \, K_g}
\]

Integration (with boundary condition specified in config/assumptions) yields \(\tau(r)\).

**Stage 5 (implemented):** raw direct reconstruction with cumulative trapezoidal integration, \(\tau(r_{\min}) = 0\), \(K_g^{\mathrm{internal}} = 1\). No smoothing or regularization.

**Stage 6 (implemented):** real 2D map route from public FITS baryonic maps:

\[
\kappa_\tau \nabla^2\tau(x,y) - V'(\tau) = J_\tau(x,y), \quad V'(\tau)=\mu_\tau^2\tau
\]

Numerical form: \((-\kappa_\tau \nabla^2 + \mu_\tau^2)\,\tau = S_\tau\) with \(g_\tau = -K_g \nabla\tau\).

## Two-dimensional field equation (Stage 6+)

For the constrained 2D τ-map:

\[
\kappa_\tau \nabla^2 \tau(x,y) - V'(\tau) = J_\tau(x,y)
\]

Associated τ-gravity field:

\[
g_\tau(x,y) = -K_g \nabla \tau(x,y)
\]

## Design constraints

- One τ-field for both dynamics and lensing — no separate lensing-only τ
- Same **K_g** in radial reconstruction and 2D/lensing stages unless explicitly documented as a sensitivity study
- **κ_τ** governs spatial smoothness/stiffness in the 2D problem, distinct from **K_g**

## References

Full TDF theoretical references to be cited in `paper_notes.md` as the manuscript matures.
