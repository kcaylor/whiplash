# Research: Embedding Calibration and Attractor Reconstruction

**Feature Branch**: `003-embedding-calibration`
**Date**: 2026-02-26

## R1: pyEDM Library API and Integration Strategy

**Decision**: Use pyEDM v2.x convenience functions (`EmbedDimension`, `PredictNonlinear`) for parameter sweeps, and `SMap` with coefficient extraction for downstream Jacobian work.

**Rationale**: pyEDM v2.x is a pure-Python reimplementation (no C++ compilation) with pandas DataFrame I/O. It provides three convenience sweep functions that directly implement the spec's requirements:
- `EmbedDimension(maxE=10)` → sweeps E from 1 to maxE, returns DataFrame with `E` and `rho` columns (FR-001, FR-002).
- `PredictNonlinear(theta="0 0.5 1 1.5 2 3 4 5 6 7 8")` → sweeps θ, returns DataFrame with `Theta` and `rho` columns (FR-005).
- `Simplex()` → for τ sensitivity sweeps with explicit parameter control (FR-004).
- `SMap()` → returns dict with `predictions`, `coefficients`, and `singularValues` DataFrames. The `coefficients` key provides the local Jacobian elements needed downstream.

**Alternatives considered**:
- Hand-rolling simplex/S-map from numpy: Rejected — pyEDM is the canonical implementation from the Sugihara Lab, ensures methodological fidelity, and handles edge cases (exclusion radius, temporal neighbors).
- R rEDM via rpy2: Rejected — adds heavy dependency for identical functionality now available in pure Python.

## R2: Cross-Validation Strategy for EDM

**Decision**: Use `lib = pred` (full time series as both library and prediction set) with `exclusionRadius = 1` for leave-one-out-style cross-validation.

**Rationale**: pyEDM does not have an explicit LOO flag. Setting `lib = pred` with `exclusionRadius = 1` excludes the prediction point and its immediate temporal neighbors from the library search, preventing temporal autocorrelation from inflating skill. This is the standard approach in EDM literature (Sugihara et al. 2012, Ye et al. 2015) and matches the spec's "leave-one-out or rolling-origin" requirement. Full-series lib/pred maximizes data utilization for short time series (~180-720 points per region).

**Alternatives considered**:
- Separate lib/pred split (e.g., first half train, second half test): Rejected for MVP — wastes half the data and may introduce bias if climate regimes shift between halves.
- k-fold: Not natively supported by pyEDM; would require manual implementation with no clear advantage over exclusion-radius LOO.

## R3: Data Format Bridge (xarray → pyEDM)

**Decision**: Convert regional `rootzone_sm_mean` xarray DataArray to a pandas DataFrame with columns `["Time", "rootzone_sm"]` before passing to pyEDM functions. Time column uses integer row indices (1-indexed) to match pyEDM's lib/pred convention; the original datetime index is preserved separately for plotting and period alignment.

**Rationale**: pyEDM requires a pandas DataFrame with the first column as a time/index column. Using integer indices avoids date-parsing issues in pyEDM while maintaining alignment via a parallel datetime array.

**Alternatives considered**:
- Passing datetime strings directly as Time column: Rejected — pyEDM parses the first column generically and integer indices are simpler and faster.
- Using `noTime=True` with numpy arrays: Possible but loses the time alignment needed for lib/pred specification.

## R4: Attractor Reconstruction Method

**Decision**: Use `pyEDM.MakeBlock()` for delay-coordinate embedding when constructing the attractor array for visualization. For EDM forecasting (simplex/S-map), let pyEDM handle embedding internally.

**Rationale**: `MakeBlock(dataFrame, E, tau, columnNames)` returns a DataFrame with lagged columns (e.g., `rootzone_sm(t-0)`, `rootzone_sm(t-1)`, ..., `rootzone_sm(t-(E-1))`). This provides the exact E-dimensional array needed for 3D/2D attractor visualization (FR-006). The `deletePartial=True` option removes rows with NaN from partial embedding (start of series), giving a clean (N − (E−1)×τ, E) array.

**Alternatives considered**:
- Manual numpy roll/shift: Simple but would duplicate MakeBlock logic and miss edge-case handling.
- scipy.spatial.delay_embedding: Not a standard scipy function; would need custom implementation.

## R5: MAE Computation Strategy

**Decision**: Compute MAE from the `Observations` and `Predictions` columns returned by `Simplex()`, since `EmbedDimension()` only returns `rho`. Run `Simplex()` at the optimal E to get the full prediction DataFrame, then compute `MAE = mean(|obs - pred|)`.

**Rationale**: `EmbedDimension()` only returns `(E, rho)` pairs. To satisfy FR-002 (both ρ and MAE), a follow-up `Simplex()` call at the optimal E extracts the prediction DataFrame for MAE computation. This adds minimal cost (single additional call per region).

**Alternatives considered**:
- Custom MAE computation during the E sweep: Would require re-implementing the sweep loop instead of using the convenience function. Acceptable but unnecessary since the convenience function is fast.

## R6: Persistence Format for Embedding Results

**Decision**: Save optimization results as a YAML file at `config/embedding_results.yaml` containing per-region dictionaries with optimal E, τ, θ, peak ρ, MAE, nonlinearity flag, and plateau range. Skill curves (E-sweep, τ-sweep, θ-sweep) are saved as a companion NetCDF at `data/processed/embedding_skill_curves.nc` with region as a coordinate dimension.

**Rationale**: YAML aligns with the constitution's config convention (human-readable, versionable). NetCDF aligns with the data architecture (xarray-native, CF-metadata capable). Splitting summary parameters from full curves keeps config files small while enabling curve re-plotting without re-running optimization.

**Alternatives considered**:
- Single JSON file for everything: Skill curves are numerical arrays poorly suited to JSON.
- Single NetCDF for everything: Optimal parameters are better as human-readable YAML config.
- pickle: Not reproducible across Python versions; violates Principle I.

## R7: 3D Visualization Camera Angles

**Decision**: Use matplotlib `mpl_toolkits.mplot3d` with default camera angles `elev=25, azim=135` as starting point, then save multiple viewpoints (front, side, top-down) per region. The notebook will include an interactive exploration cell using plotly for angle discovery, but all saved figures use static matplotlib.

**Rationale**: 3D attractor geometry depends heavily on viewing angle. A single static viewpoint risks hiding the seasonal loop. Saving 2-3 viewpoints per plot ensures at least one reveals the loop structure clearly. Plotly in-notebook is for exploration only; matplotlib ensures reproducible, publication-quality PDF output per Principle IV.

**Alternatives considered**:
- plotly-only: Not suitable for PDF publication figures.
- matplotlib animation (rotating GIF): Interesting for presentations but not for the MVP spec; could be added later.
