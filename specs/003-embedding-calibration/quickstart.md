# Quickstart: Embedding Calibration and Attractor Reconstruction

**Feature Branch**: `003-embedding-calibration`
**Date**: 2026-02-26

## Prerequisites

1. GLDAS dekadal data has been processed (feature 001) — regional NetCDF files exist in `data/processed/`.
2. Event catalog is configured (feature 002) — `config/events.yaml` has 3 events with region definitions.
3. Dependencies installed: `pip install pyEDM` (in addition to existing project dependencies).

## Quick Usage

### 1. Run embedding calibration for a single region

```python
import xarray as xr
from src.edm_core import calibrate_region

# Load dekadal rootzone SM for a region
ds = xr.open_dataset("data/processed/east_africa_2010_2011_dekadal.nc")
ts = ds["rootzone_sm_mean"]  # 1D time series, gap-free

# Full calibration: E sweep → τ sweep → θ sweep
result = calibrate_region(ts, region_id="east_africa_2010_2011")
print(f"Optimal E={result['optimal_E']}, τ={result['optimal_tau']}, θ={result['optimal_theta']}")
print(f"Peak ρ={result['peak_rho']:.3f}, Nonlinear={result['nonlinearity_confirmed']}")
```

### 2. Reconstruct and visualize the attractor

```python
from src.edm_core import reconstruct_attractor
from src.viz import plot_attractor_3d, plot_phase_portrait_2d, save_figure

coords, time_idx, months = reconstruct_attractor(ts, E=result['optimal_E'], tau=result['optimal_tau'])

# 3D seasonal loop
fig, ax = plot_attractor_3d(coords, time_idx, color_by="month",
                            title="East Africa 2010-2011 attractor")
save_figure(fig, "east_africa_2010_2011_attractor_3d")

# Event-highlighted view
fig, ax = plot_attractor_3d(coords, time_idx,
    highlight_periods={
        "drought": ("2010-10-01", "2011-06-30"),
        "normal": ("2013-01-01", "2013-12-31"),
    },
    title="East Africa: Drought vs Normal trajectory")
save_figure(fig, "east_africa_2010_2011_event_highlight")

# 2D phase portrait
fig, ax = plot_phase_portrait_2d(coords, time_idx, color_by="month")
save_figure(fig, "east_africa_2010_2011_phase_2d")
```

### 3. Save and reload results

```python
from src.edm_core import save_embedding_results, load_embedding_results

# After calibrating all regions
all_results = {
    "east_africa_2010_2011": result_ea2010,
    "southern_africa_2015_2017": result_sa2015,
    "east_africa_2019_2020": result_ea2019,
}
save_embedding_results(all_results)

# In a downstream notebook
loaded = load_embedding_results()
E = loaded["east_africa_2010_2011"]["optimal_E"]
```

## Notebook Workflow

Run `notebooks/03_embedding_calibration.ipynb` which executes the full pipeline:

1. Loads dekadal rootzone SM for all 3 catalog regions
2. Runs `calibrate_region()` for each
3. Prints summary table
4. Generates all visualization types per region
5. Saves results to `config/embedding_results.yaml` and `data/processed/embedding_skill_curves.nc`
6. Exports figures to `figures/png/` and `figures/pdf/`

## New Dependency

Add to `pyproject.toml`:
```toml
"pyEDM>=2.0.0",
```

## New Files Created

| File | Purpose |
|------|---------|
| `src/edm_core.py` | EDM functions: embedding optimization, attractor reconstruction, S-map fitting |
| `tests/unit/test_edm_core.py` | Unit tests for edm_core module |
| `notebooks/03_embedding_calibration.ipynb` | Calibration workflow notebook |
| `config/embedding_results.yaml` | Persisted optimal parameters (output) |
| `data/processed/embedding_skill_curves.nc` | Persisted skill curves (output) |
