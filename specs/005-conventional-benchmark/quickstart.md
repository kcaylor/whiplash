# Quickstart: Conventional Index Benchmarking

**Feature**: `005-conventional-benchmark`

## Prerequisites

- Feature 001 (GLDAS dekadal pipeline): Dekadal SM data in `data/processed/`
- Feature 002 (Event catalog): `config/events.yaml` with 3 documented events
- Feature 004 (Velocity whiplash): Velocity fields in `data/processed/`
- CHIRPS monthly precipitation downloaded for all regions
- GLDAS monthly PET downloaded for all regions

## Quick Validation

### 1. Compute SPI for one region

```python
import pandas as pd
from src.conventional import compute_spi

# Load CHIRPS monthly precipitation (already spatially averaged)
precip = pd.read_csv("data/processed/east_africa_2010_2011_chirps_monthly.csv",
                      index_col="time", parse_dates=True).squeeze()

# Compute SPI at 1, 3, and 6 month accumulations
spi_df = compute_spi(precip, accumulation_months=[1, 3, 6])

# Verify: mean ≈ 0, std ≈ 1 over the full record
print(spi_df.describe())
assert spi_df["spi_1"].mean() < 0.2  # close to 0
assert 0.7 < spi_df["spi_1"].std() < 1.3  # close to 1
assert spi_df["spi_3"].notna().mean() > 0.95  # ≥95% valid
```

### 2. Compute SPEI for one region

```python
from src.conventional import compute_spei

# Load PET (already converted to mm/month)
pet = pd.read_csv("data/processed/east_africa_2010_2011_pet_monthly.csv",
                   index_col="time", parse_dates=True).squeeze()

# Compute SPEI
spei_df = compute_spei(precip, pet, accumulation_months=[1, 3, 6])

print(spei_df.describe())
assert spei_df["spei_3"].notna().mean() > 0.95
```

### 3. Percentile-based detection

```python
import xarray as xr
from src.conventional import percentile_threshold_detection

# Load dekadal soil moisture
ds = xr.open_dataset("data/processed/east_africa_2010_2011_dekadal.nc")
sm = ds["rootzone_sm_mean"].to_series()

# Detect with multiple window sizes
for window in [3, 6, 9]:
    result = percentile_threshold_detection(
        sm, drought_pct=10, flood_pct=90, transition_window_dekads=window
    )
    print(f"Window={window} dekads: {len(result['transitions'])} transitions detected")
    print(f"  Drought timesteps: {(result['classification'] == 'drought').sum()}")
    print(f"  Flood timesteps: {(result['classification'] == 'flood').sum()}")
```

### 4. Compare methods for one event

```python
from src.conventional import compare_methods, detect_spi_transitions
from src.events import load_events
from src.velocity import load_velocity_field, classify_whiplash, seasonal_velocity_climatology

catalog = load_events("config/events.yaml")
events = catalog["events"]

# Collect transitions from each method
method_transitions = {
    "spi_3": detect_spi_transitions(spi_df["spi_3"], method_name="spi_3"),
    "spei_3": detect_spi_transitions(spei_df["spei_3"], method_name="spei_3"),
    "percentile": result["transitions"],  # from step 3
    # velocity transitions extracted from whiplash exceedance
}

# Add velocity detections
vel = load_velocity_field("east_africa_2010_2011", input_dir="data/processed")
clim = seasonal_velocity_climatology(vel)
whiplash_flags = classify_whiplash(vel, clim, threshold_sigma=2.0)
# Convert velocity flags to transition format...

normal_years = {e["id"]: e["normal_comparison"]["year"] for e in events}
comparison = compare_methods(method_transitions, events, normal_years)
print(comparison.to_string(index=False))
```

### 5. Generate comparison figures

```python
from src.viz import (
    plot_method_comparison_dashboard,
    plot_seasonal_false_positive,
    plot_detection_summary,
    save_figure,
)

# Method Comparison Dashboard
fig, axes = plot_method_comparison_dashboard(
    sm_ts=ds["rootzone_sm_mean"],
    spi_series=spi_df["spi_3"],
    percentile_values=result["percentile_values"],
    whiplash_ts=vel,
    classifications={"spi": ..., "percentile": ..., "velocity": ...},
    event=events[0],
    title="East Africa 2010-2011: Method Comparison",
)
save_figure(fig, "east_africa_method_comparison")

# Detection Summary heatmap
fig, ax = plot_detection_summary(comparison, title="Detection Summary")
save_figure(fig, "detection_summary_heatmap")
```

## Expected Outputs

| Artifact | Location | Description |
|----------|----------|-------------|
| SPI/SPEI DataFrames | In-memory | Monthly standardized indices per region |
| Comparison DataFrame | In-memory | 12 rows (3 events × 4 methods) with metrics |
| Method Comparison Dashboard | `figures/png/`, `figures/pdf/` | 5-panel figure per event |
| Seasonal False Positive Figure | `figures/png/`, `figures/pdf/` | Multi-year discrimination test |
| Detection Summary | `figures/png/`, `figures/pdf/` | Heatmap of events × methods |

## Success Criteria Validation

- SC-001: Check `spi_df.notna().mean() >= 0.95` for all regions and windows
- SC-002: Check `len(comparison) == 12` (3 events × 4 methods)
- SC-003: Compare `seasonal_false_positive_count` columns: velocity < percentile for ≥2 regions
- SC-006: Time each region's computation: should complete within 10 minutes
