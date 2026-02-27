# Research: Velocity Field and Whiplash Metric Computation

**Feature Branch**: `004-velocity-whiplash-metric`
**Date**: 2026-02-27

## R1: pyEDM SMap() API for Jacobian Extraction

**Decision**: Use `pyEDM.SMap()` with `embedded=True` and pre-built delay-coordinate DataFrames. Use the `validLib` parameter (boolean vector) for seasonal windowing instead of the `lib` parameter, since `lib` only accepts contiguous start:stop range pairs.

**Rationale**: pyEDM's `lib` and `pred` parameters accept pairs of start:stop ranges (e.g., `"1 50 101 150"`), NOT individual row indices. For non-contiguous seasonal window selection (e.g., "only dekads 17, 18, 19 across all years except 2011"), the `validLib` parameter is required. `validLib` accepts a boolean vector the same length as the DataFrame, where `True` marks rows to include in the library. The `lib` parameter still covers the full range; `validLib` masks within that range.

With `embedded=True`, pyEDM skips internal delay embedding and uses the provided columns directly as state-space dimensions. E is automatically set to the number of columns. This allows custom delay-coordinate construction (needed for aligning with seasonal window logic).

**Alternatives considered**:
- Using `lib` with many disjoint range pairs: Technically possible but fragile — each pair is two numbers, so 70 individual rows would need careful range construction. `validLib` is cleaner.
- Letting pyEDM do its own embedding internally: Rejected — we need precise control over which rows constitute the library for each target timestep, which requires `embedded=True` with externally constructed embedding columns.

## R2: SMap Coefficient Structure and Jacobian Interpretation

**Decision**: Parse the SMap `coefficients` DataFrame as: column 0 = `Time`, column 1 = `C0` (intercept c₀), columns 2 through E+1 = partial derivatives `∂target/∂dim_i` (the Jacobian row). One row per prediction point; NaN rows indicate failed fits.

**Rationale**: pyEDM SMap coefficient columns are named `[Time, C0, ∂target/∂col(t-0), ∂target/∂col(t-1), ...]`. The coefficients C[1..E] directly approximate the partial derivatives — no transformation needed. For a univariate system with E-dimensional delay embedding, the SMap returns a single row of the E×E Jacobian (the first row). The remaining rows have companion-matrix structure: `[0,1,0,...,0]`, `[0,0,1,...,0]`, etc., because each lagged coordinate simply shifts forward by one step. The full Jacobian can be reconstructed from the single SMap row plus the companion structure.

**Alternatives considered**:
- Running SMap E times with different targets: Required for multivariate systems but unnecessary for univariate delay embedding. The companion matrix structure is exact for delay embeddings.
- Extracting Jacobians from the prediction residuals: Less direct and loses the explicit coefficient information.

## R3: Seasonal Windowing with Leave-One-Year-Out

**Decision**: For each target timestep at calendar dekad `d` in year `Y`, build the library using modular arithmetic `(d - 1 + offset) % 36 + 1` to handle wrap-around (dekad 1 ↔ dekad 36). Exclude all timesteps from year `Y`. Construct a `validLib` boolean vector for each target timestep and call SMap once per timestep.

**Rationale**: Modular arithmetic correctly handles the calendar wrap-around: `seasonal_window(1)` = {36, 1, 2}, `seasonal_window(36)` = {35, 36, 1}. The leave-one-year-out exclusion operates independently on the year dimension. This yields ~66–72 library points per fit (3 dekads × 22–24 other years), well above the minimum 2×(E+1) threshold.

**Alternatives considered**:
- Linear indexing without wrap-around (clamp dekad to [1,36]): Would exclude valid neighbors at year boundaries, reducing library size for dekads 1 and 36.
- Wider seasonal window (±2 dekads): Increases library size but reduces seasonal specificity. The ±1 window (3 dekads ≈ 30 days) is appropriate for the ~10-day temporal resolution of dekadal data.

## R4: Direction Anomaly — Numerically Stable Angle Computation

**Decision**: Use the Kahan formula `θ = 2 · atan2(|a·|b| − |a|·b|, |a·|b| + |a|·b|)` for computing the angle between velocity vectors, where operations on bold terms are vector operations and on non-bold terms are scalar operations.

**Rationale**: The standard `arccos(dot(a,b) / (|a|·|b|))` formula loses precision near θ=0 and θ=π due to the steep slope of arccos at ±1. It can also produce NaN when floating-point rounding pushes the argument outside [-1, 1]. The Kahan formula provides full-range numerical stability with error bounded by 2^(1-n) significant bits. When either vector has norm below the minimum velocity threshold, the direction anomaly is set to NaN (direction is undefined for zero vectors).

**Alternatives considered**:
- Clamped arccos: `np.arccos(np.clip(cos_theta, -1, 1))` prevents NaN but does not fix precision loss near 0 and π.
- `atan2` on cross/dot products: Works in 2D but does not generalize cleanly to E dimensions.

## R5: Signed Whiplash Decomposition — Tangent Direction

**Decision**: Use `v_expected / |v_expected|` as the local attractor tangent direction for decomposing the velocity anomaly into parallel and perpendicular components.

**Rationale**: The S-map predicted velocity `v_expected` represents the locally linearized expected flow at each point on the attractor. Decomposing `Δv` relative to this direction directly measures: (parallel) how much faster/slower the system moves than predicted, and (perpendicular) how much the system deviates from the predicted direction. This is the most natural choice in the EDM framework since the Jacobian defines the local tangent to the expected dynamics.

The decomposition formulas:
- `s_parallel = Δv · t_hat` (signed scalar: positive = acceleration, negative = deceleration)
- `dv_perp = Δv − s_parallel · t_hat`
- `s_perp = |dv_perp|` (unsigned magnitude of directional deviation)

**Alternatives considered**:
- Centered finite-difference chord `(x_{t+1} − x_{t-1})`: Mixes observed anomaly into the reference direction, creating circularity. Useful as an independent check but not as the primary decomposition axis.
- First principal component of nearby attractor points: Related to the dominant eigenvector of the local Jacobian but computationally expensive and less directly tied to the prediction residual.

## R6: Near-Zero Velocity Handling Strategy

**Decision**: Hybrid approach — clamp the denominator for speed ratio and whiplash index, flag with a boolean column `is_near_stagnant`, and set direction anomaly to NaN when |v_expected| < threshold.

**Rationale**: Speed ratio and whiplash index are still physically meaningful when clamped (they indicate the system moved "at least X times faster than the slowest expected velocity"). Setting them to NaN would create data gaps that propagate through downstream analyses (running means, summary statistics). Direction anomaly is genuinely undefined for zero vectors and must be NaN. The 1st percentile threshold is data-driven and adapts to each region's velocity scale.

**Alternatives considered**:
- Full NaN for all metrics below threshold: Clean but creates unnecessary data gaps for the speed ratio.
- Fixed absolute threshold (e.g., 1e-6): Does not adapt to the scale of each region's dynamics; requires manual tuning.

## R7: Jacobian Ill-Conditioning Detection

**Decision**: Use the `singularValues` DataFrame returned by SMap to compute the condition number at each timestep. Flag timesteps where the condition number exceeds 1e10 (configurable) as ill-conditioned. Use `numpy.linalg.lstsq` (pyEDM default) which handles rank deficiency gracefully via SVD.

**Rationale**: pyEDM initializes coefficient arrays to NaN, and `numpy.lstsq` with `rcond=None` computes the minimum-norm solution even for rank-deficient matrices. However, very large condition numbers indicate the coefficients may be unreliable. The singular values DataFrame provides the diagnostic information needed to detect this. For severely ill-conditioned fits, a regularized solver (e.g., `sklearn.linear_model.Ridge`) could be substituted, but for MVP this is deferred — flagging is sufficient.

**Alternatives considered**:
- Regularized solver by default: Ridge regression with pyEDM's custom solver interface is possible (`solver=Ridge(alpha=0.01)`) but adds complexity. Deferred to a later iteration if ill-conditioning proves widespread.
- Ignoring ill-conditioning: Risky — could silently produce unreliable Jacobians that corrupt downstream metrics.

## R8: Companion Matrix Jacobian for Univariate Delay Embedding

**Decision**: For univariate delay-coordinate embedding of dimension E, reconstruct the full E×E Jacobian from the single SMap coefficient row plus the companion matrix structure. Only the first row needs estimation; rows 2 through E are deterministic.

**Rationale**: In a delay-coordinate embedding x(t) = [z(t), z(t-τ), z(t-2τ), ..., z(t-(E-1)τ)], the dynamics from one timestep to the next shift each coordinate forward: the second row of the Jacobian maps z(t) → z(t-τ) at the next step, which is simply the identity shift [1,0,0,...,0] shifted down. Only the first row (predicting the new z(t+1) from the current state) requires the SMap fit. The full Jacobian is:

```
J = [ c_1  c_2  c_3  ... c_E ]   ← from SMap
    [  1    0    0   ...  0  ]
    [  0    1    0   ...  0  ]
    [  ...                   ]
    [  0    0    0   ...  0  ]
```

This companion structure is exact for delay embeddings and enables computing full E-dimensional velocity vectors and proper direction anomalies even though SMap only fits one target variable.

**Alternatives considered**:
- Using only the first SMap coefficient row for a 1D velocity analysis: Simpler but loses the multi-dimensional attractor geometry needed for direction anomaly and attractor departure figures.
- Running SMap E times with shifted targets: Equivalent result but E times more computation for no gain.

## R9: Velocity Field Persistence Format

**Decision**: Persist velocity fields as NetCDF with dimensions (time, metric) for scalar metrics and (time, E, E) for Jacobian matrices. Use the same time coordinate as the input soil moisture data. Store per-region files at `data/processed/{region_id}_velocity_field.nc`.

**Rationale**: NetCDF aligns with the constitution's data architecture (Principle II — xarray-native, CF-metadata capable). Per-region files keep individual datasets manageable. The Jacobian matrix is stored flattened as (time, E*E) with attributes recording E for reshaping, since xarray does not natively support ragged tensor dimensions.

**Alternatives considered**:
- Single combined NetCDF with region as a dimension: Would require all regions to have the same E, which may not hold.
- Pickle: Not reproducible across Python versions; violates Principle I.
- YAML for scalar metrics only: Loses time alignment and is slow for large arrays.
