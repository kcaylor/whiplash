# Quickstart: Velocity Field and Whiplash Metric Computation

**Feature Branch**: `004-velocity-whiplash-metric`
**Date**: 2026-02-27

## Prerequisites

1. GLDAS dekadal data has been processed (feature 001) — regional NetCDF files exist in `data/processed/`.
2. Event catalog is configured (feature 002) — `config/events.yaml` has 3 events with region definitions.
3. Embedding calibration is complete (feature 003) — `config/embedding_results.yaml` has optimal E, τ, θ per region.
4. Dependencies installed: `pyEDM>=2.0.0`, `numpy`, `xarray`, `pandas`, `matplotlib` (all in pyproject.toml).

## Quick Usage

### 1. Compute velocity field for a single region

```python
import xarray as xr
from src.edm_core import load_embedding_results
from src.velocity import compute_smap_jacobian

# Load data and calibrated parameters
ds = xr.open_dataset("data/processed/east_africa_2010_2011_dekadal.nc")
ts = ds["rootzone_sm_mean"]
params = load_embedding_results()["east_africa_2010_2011"]

# Compute full velocity field
velocity_ds = compute_smap_jacobian(
    ts,
    E=params["optimal_E"],
    tau=params["optimal_tau"],
    theta=params["optimal_theta"],
)
print(f"Valid timesteps: {(~velocity_ds['whiplash_index'].isnull()).sum().item()}")
print(f"Near-stagnant: {velocity_ds['is_near_stagnant'].sum().item()}")
```

### 2. Compute seasonal climatology

```python
from src.velocity import seasonal_velocity_climatology

climatology = seasonal_velocity_climatology(velocity_ds)
print(climatology[["dekad", "speed_mean", "speed_std"]].to_string(index=False))
```

### 3. Classify whiplash events

```python
from src.velocity import classify_whiplash

detected = classify_whiplash(velocity_ds, climatology, threshold_sigma=2.0)
print(f"Timesteps above 2σ: {detected.sum()}")
```

### 4. Generate the Money Plot

```python
from src.events import load_events, get_event_by_id
from src.viz import plot_money_figure, save_figure

catalog = load_events()
event = get_event_by_id("east_africa_2010_2011", catalog)

fig, axes = plot_money_figure(ts, velocity_ds, climatology, event)
save_figure(fig, "east_africa_2010_2011_money_plot")
```

### 5. Generate Attractor Departure figure

```python
from src.edm_core import reconstruct_attractor
from src.viz import plot_attractor_vectors

coords, time_idx, _ = reconstruct_attractor(
    ts, E=params["optimal_E"], tau=params["optimal_tau"]
)

# Align velocity vectors with attractor coordinates
v_obs = velocity_ds["v_observed"].values
whiplash = velocity_ds["whiplash_index"].values

fig, ax = plot_attractor_vectors(
    coords, time_idx, v_obs, whiplash,
    highlight_periods={
        "drought": tuple(event["drought_period"]),
        "flood": tuple(event["flood_period"]),
    },
    title="East Africa 2010-2011: Attractor Departure",
)
save_figure(fig, "east_africa_2010_2011_attractor_departure")
```

### 6. Generate Speed Profile polar chart

```python
from src.viz import plot_speed_profile_polar

# Extract event year speeds
event_year = velocity_ds.sel(
    time=velocity_ds.time.dt.year.isin([2010, 2011])
)
event_speed = event_year["speed_observed"].to_dataframe().reset_index()
from src.velocity import _compute_dekad
event_speed["dekad"] = _compute_dekad(event_speed["time"])

fig, ax = plot_speed_profile_polar(
    climatology, event_speed,
    event_name="2010-2011",
    title="East Africa Speed Profile",
)
save_figure(fig, "east_africa_2010_2011_speed_profile")
```

### 7. Generate validation summary table

```python
from src.velocity import generate_validation_summary

# After computing velocity fields for all regions
summary = generate_validation_summary(
    velocity_datasets={"east_africa_2010_2011": vel_ea2010, ...},
    climatologies={"east_africa_2010_2011": clim_ea2010, ...},
    events=catalog["events"],
)
print(summary.to_string(index=False))
```

## Notebook Workflow

Run `notebooks/04_velocity_anomaly.ipynb` which executes the full pipeline:

1. Loads dekadal rootzone SM and embedding parameters for all 3 catalog regions
2. Runs `compute_smap_jacobian()` for each region
3. Computes seasonal velocity climatology per region
4. Generates Money Plot, Attractor Departure, and Speed Profile for each event
5. Produces the validation summary table
6. Discusses diagnostic results for any non-detections
7. Saves velocity fields to `data/processed/` and figures to `figures/png/` and `figures/pdf/`

## New Files Created

| File | Purpose |
|------|---------|
| `src/velocity.py` | Velocity field computation, whiplash metrics, seasonal climatology, event classification |
| `tests/unit/test_velocity.py` | Unit tests for velocity module |
| `notebooks/04_velocity_anomaly.ipynb` | Full velocity analysis and validation notebook |
| `data/processed/{region}_velocity_field.nc` | Persisted velocity fields (output) |
