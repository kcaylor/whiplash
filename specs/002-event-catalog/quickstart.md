# Quickstart: Event Catalog

**Branch**: `002-event-catalog` | **Date**: 2026-02-26

## Overview

The Event Catalog provides a curated collection of 3-5 compound drought-to-flood events in Sub-Saharan Africa for validating the soil moisture velocity anomaly metric. This document explains how to use the catalog.

---

## Files

| File | Purpose |
|------|---------|
| `config/events.yaml` | Event metadata catalog (primary configuration) |
| `notebooks/02_event_catalog.ipynb` | Literature narratives and visualizations |
| `data/external/chirps/` | Cached CHIRPS precipitation data |

---

## Loading the Event Catalog

```python
import yaml
from pathlib import Path

# Load catalog
with open("config/events.yaml") as f:
    catalog = yaml.safe_load(f)

# List all events
for event in catalog["events"]:
    print(f"- {event['name']} ({event['id']})")
```

Output:
```
- East Africa 2010-2011 (east_africa_2010_2011)
- Southern Africa 2015-2017 (southern_africa_2015_2017)
- East Africa 2019-2020 (east_africa_2019_2020)
```

---

## Accessing Event Details

```python
# Get specific event
event = next(e for e in catalog["events"] if e["id"] == "east_africa_2010_2011")

# Extract region bounds for data subsetting
region = event["region"]
lat_slice = slice(region["lat_max"], region["lat_min"])  # Note: max first for lat
lon_slice = slice(region["lon_min"], region["lon_max"])

# Extract temporal periods
drought_start, drought_end = event["drought_period"]
flood_start, flood_end = event["flood_period"]

# Get normal comparison year for negative control
normal_year = event["normal_comparison"]["year"]

# Print climate drivers
print(f"Climate drivers: {', '.join(event['climate_drivers'])}")
```

---

## Using with xarray

```python
import xarray as xr

# Load CHIRPS data (example)
ds = xr.open_dataset("data/external/chirps/chirps_monthly.nc")

# Subset to event region
regional = ds.sel(lat=lat_slice, lon=lon_slice)

# Subset to drought period
drought_data = regional.sel(time=slice(drought_start, drought_end))

# Subset to flood period
flood_data = regional.sel(time=slice(flood_start, flood_end))
```

---

## Notebook Usage

The event catalog notebook (`notebooks/02_event_catalog.ipynb`) provides:

1. **Event Narratives**: 2-3 paragraph literature summaries for each event
2. **Regional Maps**: Bounding boxes overlaid on basemaps with country boundaries
3. **Precipitation Anomaly Time Series**: CHIRPS-based confirmation of drought-flood sequences
4. **Negative Controls**: Normal comparison years for each region

Run the notebook:
```bash
cd notebooks
jupyter lab 02_event_catalog.ipynb
```

---

## Validation Workflow

To validate the velocity anomaly metric against these events:

1. **Load event configuration**:
   ```python
   event = catalog["events"][0]  # East Africa 2010-2011
   ```

2. **Extract GLDAS soil moisture for the region and transition window**:
   ```python
   transition_start, transition_end = event["transition_window"]
   sm_data = load_gldas_regional(event["region"], transition_start, transition_end)
   ```

3. **Compute velocity anomaly metric**:
   ```python
   velocity = compute_velocity_anomaly(sm_data)
   ```

4. **Compare peak velocity date to documented peak dates**:
   ```python
   peak_drought = event["peak_drought_date"]
   peak_flood = event["peak_flood_date"]
   # Velocity should show anomaly during transition between these dates
   ```

5. **Repeat for negative control year**:
   ```python
   normal_year = event["normal_comparison"]["year"]
   # Velocity should remain within normal bounds
   ```

---

## Event Selection Criteria

Events in this catalog were selected based on:

1. **Documented hydrometeorological sequence**: Peer-reviewed papers or agency reports confirm drought-to-flood transition
2. **Agricultural damage**: Crop failure, yield loss, or food security crisis documented
3. **Geographic bounds**: Well-defined study region (2°×2° to 4°×4° bounding box)
4. **Temporal bounds**: Clear drought, transition, and flood periods
5. **CHIRPS coverage**: Event falls within 1981-present data availability

---

## References

Full citations for each event are stored in `events.yaml` under the `references` field. Key sources:

- **East Africa 2010-2011**: Lott et al. (2013), FSNAU/FEWS NET (2013)
- **Southern Africa 2015-2017**: Cuthbert et al. (2019), FEWS NET (2016)
- **East Africa 2019-2020**: Wainwright et al. (2021), FEWS NET (2020)

See `research.md` for comprehensive research findings.
