# API Contract: src/velocity.py

**Feature Branch**: `004-velocity-whiplash-metric`
**Date**: 2026-02-27

## Module Purpose

Compute S-map Jacobians, velocity fields, scalar whiplash metrics, seasonal climatology, and event classification for dekadal soil moisture time series.

---

## Function: compute_smap_jacobian

Compute the S-map Jacobian and velocity field for every timestep in a region.

### Signature

```python
def compute_smap_jacobian(
    ts: xr.DataArray,
    E: int,
    tau: int,
    theta: float,
    seasonal_window_width: int = 1,
    min_library_size: int | None = None,
    min_velocity_percentile: float = 1.0,
) -> xr.Dataset
```

### Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| ts | xr.DataArray | required | Gap-free dekadal soil moisture, 1D with `time` coordinate |
| E | int | required | Embedding dimension (from calibration) |
| tau | int | required | Time delay in dekads (from calibration) |
| theta | float | required | S-map nonlinearity parameter (from calibration) |
| seasonal_window_width | int | 1 | Half-width of seasonal window in dekads (±width) |
| min_library_size | int or None | None | Minimum library points; defaults to 2×(E+1) if None |
| min_velocity_percentile | float | 1.0 | Percentile of |v_expected| used as minimum velocity threshold |

### Returns

`xr.Dataset` with dimension `(time,)` and variables:

| Variable | Shape | Type | Description |
|----------|-------|------|-------------|
| jacobian_flat | (time, E*E) | float64 | Flattened Jacobian matrices |
| intercept | (time, E) | float64 | Intercept vectors |
| v_expected | (time, E) | float64 | Expected velocity vectors |
| v_observed | (time, E) | float64 | Observed velocity vectors |
| speed_expected | (time,) | float64 | |v_expected| |
| speed_observed | (time,) | float64 | |v_observed| |
| speed_ratio | (time,) | float64 | |v_observed| / max(|v_expected|, v_min) |
| direction_anomaly | (time,) | float64 | Angle between vectors (radians), NaN if stagnant |
| whiplash_index | (time,) | float64 | |Δv| / max(|v_expected|, v_min) |
| dv_parallel | (time,) | float64 | Signed parallel Δv component |
| dv_perpendicular | (time,) | float64 | Unsigned perpendicular Δv component |
| is_near_stagnant | (time,) | bool | True when |v_expected| < threshold |
| is_ill_conditioned | (time,) | bool | True when Jacobian condition number > 1e10 |
| library_size | (time,) | int32 | Number of library points used per fit |

### Raises

- `ValueError`: If ts contains NaN, lacks `time` coordinate, or E < 1
- `ValueError`: If time series is too short for embedding (< 2×E×tau)

### Behavior Notes

- Last timestep has NaN for v_observed (no x_{t+1} available)
- First (E-1)×tau timesteps have NaN (insufficient embedding history)
- Uses `validLib` boolean vector per target timestep for seasonal windowing
- Jacobian is reconstructed as full E×E using companion matrix structure

---

## Function: seasonal_velocity_climatology

Compute mean and standard deviation of velocity metrics per calendar dekad.

### Signature

```python
def seasonal_velocity_climatology(
    velocity_ds: xr.Dataset,
) -> pd.DataFrame
```

### Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| velocity_ds | xr.Dataset | Output from `compute_smap_jacobian` |

### Returns

`pd.DataFrame` with 36 rows (one per dekad) and columns:

| Column | Type | Description |
|--------|------|-------------|
| dekad | int | Calendar dekad (1–36) |
| speed_mean | float | Mean |v_observed| for this dekad |
| speed_std | float | Std of |v_observed| |
| whiplash_mean | float | Mean whiplash_index for this dekad |
| whiplash_std | float | Std of whiplash_index |
| n_years | int | Number of years contributing |

### Raises

- `ValueError`: If velocity_ds is missing required variables

---

## Function: classify_whiplash

Identify timesteps where the whiplash index exceeds the seasonal threshold.

### Signature

```python
def classify_whiplash(
    velocity_ds: xr.Dataset,
    climatology: pd.DataFrame,
    threshold_sigma: float = 2.0,
) -> pd.Series
```

### Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| velocity_ds | xr.Dataset | required | Output from `compute_smap_jacobian` |
| climatology | pd.DataFrame | required | Output from `seasonal_velocity_climatology` |
| threshold_sigma | float | 2.0 | Number of standard deviations above mean |

### Returns

`pd.Series` (boolean, time-indexed): True where whiplash_index exceeds `mean + threshold_sigma * std` for that timestep's calendar dekad.

### Raises

- `ValueError`: If climatology does not contain all 36 dekads

---

## Function: compute_reversal_window

Compute the reversal window dates for a catalog event.

### Signature

```python
def compute_reversal_window(
    event: dict,
    padding_dekads: int = 3,
) -> tuple[pd.Timestamp, pd.Timestamp]
```

### Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| event | dict | required | Event from catalog with drought_period and flood_period |
| padding_dekads | int | 3 | Number of dekads to pad before drought_end and after flood_start |

### Returns

Tuple of (window_start, window_end) as pd.Timestamp.

---

## Function: generate_validation_summary

Produce the per-event detection summary table.

### Signature

```python
def generate_validation_summary(
    velocity_datasets: dict[str, xr.Dataset],
    climatologies: dict[str, pd.DataFrame],
    events: list[dict],
    threshold_sigma: float = 2.0,
) -> pd.DataFrame
```

### Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| velocity_datasets | dict[str, xr.Dataset] | Region ID → velocity field dataset |
| climatologies | dict[str, pd.DataFrame] | Region ID → seasonal climatology |
| events | list[dict] | Event catalog entries |
| threshold_sigma | float | Detection threshold (default 2.0) |

### Returns

`pd.DataFrame` with one row per event and columns: event_id, region, reversal_window_start, reversal_window_end, detected, peak_whiplash, peak_dekad, threshold_2sigma, diagnostic_notes.

---

## Function: save_velocity_field / load_velocity_field

Persist and reload velocity field datasets.

### Signatures

```python
def save_velocity_field(
    velocity_ds: xr.Dataset,
    region_id: str,
    output_dir: str | Path = "data/processed",
) -> Path

def load_velocity_field(
    region_id: str,
    input_dir: str | Path = "data/processed",
) -> xr.Dataset
```
