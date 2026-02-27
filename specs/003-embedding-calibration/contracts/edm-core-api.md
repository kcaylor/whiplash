# Contract: src/edm_core.py Public API

**Feature Branch**: `003-embedding-calibration`
**Date**: 2026-02-26

## Module Purpose

`src/edm_core.py` provides embedding calibration, attractor reconstruction, and S-map fitting functions for Empirical Dynamic Modeling of soil moisture time series.

## Public Functions

### optimize_embedding

```python
def optimize_embedding(
    ts: xr.DataArray,
    E_range: range = range(1, 11),
    tau_range: Sequence[int] = (1, 2, 3),
    tp: int = 1,
    exclusion_radius: int = 1,
) -> dict:
    """Determine optimal embedding parameters via simplex projection.

    Args:
        ts: 1D time series with 'time' coordinate (gap-free, no NaNs).
        E_range: Embedding dimensions to sweep (default 1..10).
        tau_range: Time delays (dekads) to test (default 1, 2, 3).
        tp: Prediction horizon in time steps (default 1).
        exclusion_radius: Temporal exclusion radius for LOO cross-validation.

    Returns:
        dict with keys:
            - optimal_E: int — smallest E within 0.05 of peak rho
            - optimal_tau: int — tau with highest rho at optimal E
            - peak_rho: float — best rho from E sweep
            - mae_at_optimal_E: float — MAE at optimal E and tau
            - plateau_range: list[int] — all E within 0.05 of peak rho
            - low_skill_warning: bool — True if peak_rho < 0.3
            - skill_curves: dict with:
                - E_sweep: DataFrame (columns: E, rho)
                - tau_sweep: DataFrame (columns: tau, rho)

    Raises:
        ValueError: If ts contains NaN values.
        ValueError: If ts is shorter than 2 * max(E_range) data points.
    """
```

### smap_nonlinearity_test

```python
def smap_nonlinearity_test(
    ts: xr.DataArray,
    E: int,
    tau: int = 1,
    theta_range: Sequence[float] = (0, 0.5, 1, 1.5, 2, 3, 4, 5, 6, 7, 8),
    exclusion_radius: int = 1,
) -> dict:
    """Test for nonlinearity via S-map theta sweep.

    Args:
        ts: 1D time series with 'time' coordinate (gap-free).
        E: Embedding dimension.
        tau: Time delay in dekads.
        theta_range: Theta values to sweep.
        exclusion_radius: Temporal exclusion for cross-validation.

    Returns:
        dict with keys:
            - optimal_theta: float — theta with highest rho
            - nonlinearity_confirmed: bool — True if best theta > 0 improves over theta = 0
            - theta_sweep: DataFrame (columns: Theta, rho)

    Raises:
        ValueError: If ts contains NaN values.
    """
```

### reconstruct_attractor

```python
def reconstruct_attractor(
    ts: xr.DataArray,
    E: int,
    tau: int = 1,
) -> tuple[np.ndarray, pd.DatetimeIndex, np.ndarray]:
    """Build delay-coordinate embedding array for visualization.

    Args:
        ts: 1D time series with 'time' coordinate (gap-free).
        E: Embedding dimension.
        tau: Time delay in dekads.

    Returns:
        Tuple of:
            - coordinates: np.ndarray of shape (N', E) — embedded state vectors
            - time_index: pd.DatetimeIndex of length N' — aligned timestamps
            - month_index: np.ndarray of int (1-12) of length N' — calendar months

        Where N' = len(ts) - (E - 1) * tau.

    Raises:
        ValueError: If ts is too short for the requested embedding.
        ValueError: If ts contains NaN values.
    """
```

### calibrate_region

```python
def calibrate_region(
    ts: xr.DataArray,
    region_id: str,
) -> dict:
    """Run full embedding calibration pipeline for a single region.

    Combines optimize_embedding + smap_nonlinearity_test into a single
    call that returns an EmbeddingResult-shaped dict ready for persistence.

    Args:
        ts: 1D time series with 'time' coordinate.
        region_id: Event catalog ID for labeling.

    Returns:
        dict matching the EmbeddingResult schema (see data-model.md).
    """
```

### save_embedding_results / load_embedding_results

```python
def save_embedding_results(
    results: dict[str, dict],
    output_path: str | Path = "config/embedding_results.yaml",
) -> Path:
    """Persist per-region embedding results to YAML."""

def load_embedding_results(
    input_path: str | Path = "config/embedding_results.yaml",
) -> dict[str, dict]:
    """Load persisted embedding results."""
```

### save_skill_curves / load_skill_curves

```python
def save_skill_curves(
    curves: dict[str, dict],
    output_path: str | Path = "data/processed/embedding_skill_curves.nc",
) -> Path:
    """Save per-region skill curves to NetCDF."""

def load_skill_curves(
    input_path: str | Path = "data/processed/embedding_skill_curves.nc",
) -> xr.Dataset:
    """Load saved skill curves."""
```

## Internal Helpers (not part of public API)

- `_ts_to_pyedm_df(ts: xr.DataArray) -> pd.DataFrame` — converts xarray DataArray to pyEDM-compatible DataFrame with `["Time", "value"]` columns
- `_select_parsimonious_E(rho_values: Sequence[float], E_values: Sequence[int], threshold: float = 0.05) -> tuple[int, list[int]]` — applies parsimony rule, returns (optimal_E, plateau_range)

## Error Contracts

| Condition | Error Type | Message Pattern |
|-----------|-----------|-----------------|
| NaN in input ts | ValueError | "Input time series contains {n} NaN values. Gap-free data required." |
| ts too short | ValueError | "Time series length {N} is insufficient for E={E} (need at least {2*E})." |
| No time coordinate | ValueError | "Input must have a 'time' coordinate." |
| Empty ts | ValueError | "Input time series is empty." |
