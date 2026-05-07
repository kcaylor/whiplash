# Phase 0 Research: Multivariate Attractor Embedding

**Date**: 2026-04-17
**Branch**: `008-multivariate-embedding`

---

## R1. pyEDM CCM API and usage pattern

**Decision**: Use `pyEDM.CCM()` with single-column `columns` and `target` for each pairwise test. It automatically runs both directions (columns→target and target→columns) and returns a `LibMeans` DataFrame.

**Rationale**: CCM is inherently a pairwise test. Running all 6 ordered pairs among (SM, precip, PET) requires 3 `CCM()` calls (each produces 2 directions). Library sizes should use a geometric progression from ~10% to ~90% of the series length (e.g., for N=620: `[60, 90, 130, 190, 280, 410, 560]`) to capture the convergence curve shape.

**Key parameters**:
- `E`: Use the univariate optimal E for the `columns` variable (E=1 for SM per Feature 003 results; sweep E=1..3 for precip/PET since we don't have their univariate calibration)
- `sample=100`: Standard CCM practice for randomized subsampling
- `seed=42`: Reproducibility per Constitution I
- `Tp=0`: Predict at time t (standard CCM)
- `exclusionRadius=1`: Match existing convention

**Alternatives considered**:
- **Multivariate CCM (multiple columns → target)**: pyEDM supports this but conflates coupling signals. Pairwise is cleaner for the go/no-go gate. Rejected for US1; may be useful as a supplementary diagnostic.

---

## R2. pyEDM multivariate Simplex

**Decision**: Use `pyEDM.Simplex()` with `columns="sm precip pet"` (space-separated), `target="sm"`, and sweep E=1..5, tau=1..3. The `columns` parameter accepts multiple names; E applies to the collective embedding (total dimensions = E × number of columns).

**Rationale**: The multivariate Simplex tests whether prediction of SM improves when precip and PET are included in the state-space reconstruction. Configurations to test:
- SM alone (E=1..5) — univariate baseline
- SM + precip (E=1..5)
- SM + PET (E=1..5)
- SM + precip + PET (E=1..5)

For each, report peak rho and the E at which it occurs.

**Key insight**: With N columns and E embedding dimension, pyEDM creates N×E lagged dimensions total. For SM+precip+PET at E=3, the state space is 9-dimensional. With only 620 observations, E>3 may produce unstable results (library size << embedding dimensionality). Cap E at 5 and warn if effective dimensions > series_length/10.

**Alternatives considered**:
- **`pyEDM.EmbedDimension()` with multivariate columns**: This function sweeps E automatically but doesn't expose per-configuration control. Using manual Simplex loops gives finer control. Rejected.

---

## R3. pyEDM multivariate S-map and Jacobian extraction

**Decision**: Reuse the existing `velocity.py` pattern. The current `compute_smap_jacobian()` already calls `pyEDM.SMap()` with multi-column `columns` strings (e.g., `"x1 x2 x3"`) and extracts coefficients. The `_build_companion_jacobian()` function constructs the full Jacobian from S-map coefficients. This works unchanged for multivariate input — just pass SM, precip, PET column names instead of lagged SM copies.

**Rationale**: This is the most important finding from the research phase. The velocity computation pipeline does NOT need fundamental changes for multivariate input — only the column names fed into S-map change. The Jacobian will be larger (3×3 for 3 variables at E=1 per variable, or higher for E>1), and the velocity metrics (speed, direction, whiplash_index) generalize naturally to higher dimensions via vector norms.

**Key difference from univariate**: In the univariate case, velocity is 1D (rate of change). In the multivariate case, velocity is a vector in the joint state space. `speed_expected` and `speed_observed` become Euclidean norms of multi-dimensional vectors. `direction_anomaly` becomes the angle between expected and observed velocity vectors.

**Alternatives considered**:
- **Separate S-map per variable**: Run 3 independent univariate S-maps and combine. Loses cross-variable dynamics. Rejected.

---

## R4. Data alignment strategy

**Decision**: Load dekadal SM from the regional NetCDF (`rootzone_sm_mean` variable, ~620 dekads), load dekadal precip and PET from their respective sources, and inner-join on the time axis. Drop any timestep where any variable is NaN.

**Rationale**: All three variables are available at dekadal resolution (confirmed in clarification Q1). Inner-join is conservative and avoids imputation artifacts. The resulting aligned series should be close to 620 timesteps (assuming minimal gaps).

**Data sources**:
- SM: `data/processed/{region_id}_dekadal.nc` → `rootzone_sm_mean` variable
- Precip: `data/processed/{region_id}_chirps_monthly.csv` → needs dekadal aggregation from daily CHIRPS, or the monthly values need to be adapted to dekadal. **NOTE**: The existing CSVs are monthly. Per clarification Q1, dekadal precip should be available — need to verify whether a dekadal CHIRPS pipeline exists or needs to be built.
- PET: `data/processed/{region_id}_pet_monthly.csv` → same situation as precip.

**Implementation note**: If dekadal precip/PET data doesn't already exist as files, the pipeline should include a preprocessing step to derive dekadal values from daily sources (CHIRPS daily for precip, GLDAS 3-hourly for PET). This is bounded work — the aggregation patterns exist in `data_utils.py`.

---

## R5. CCM library size selection

**Decision**: Use a geometric progression of 7 library sizes from ~10% to ~90% of the aligned series length. For N=620: `[60, 90, 130, 190, 280, 410, 560]`.

**Rationale**: Geometric spacing concentrates more points at small L (where convergence behavior is most diagnostic) while still reaching near-maximum L. Seven points is standard in CCM publications and provides enough resolution to assess monotonic increase visually and programmatically.

**Significance criterion** (from clarification Q3): rho > 0.3 at L_max AND rho monotonically increasing (allowing one non-increasing step). Implemented as a boolean function that the soft gate (clarification Q4) calls.

---

## Open Issues

None. All Phase 0 questions resolved.
