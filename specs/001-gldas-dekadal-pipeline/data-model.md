# Data Model: GLDAS Data Acquisition and Dekadal Processing

**Date**: 2026-02-26
**Feature**: 001-gldas-dekadal-pipeline

## Overview

This document defines the data entities, their attributes, relationships, and validation rules for the GLDAS soil moisture data pipeline.

---

## Entity: Region

A geographic area of interest for soil moisture analysis.

### Attributes

| Attribute | Type | Required | Description |
|-----------|------|----------|-------------|
| `name` | string | Yes | Unique identifier (e.g., "east_africa_2010") |
| `lat_min` | float | Yes | Southern boundary (-90 to 90) |
| `lat_max` | float | Yes | Northern boundary (-90 to 90) |
| `lon_min` | float | Yes | Western boundary (-180 to 180) |
| `lon_max` | float | Yes | Eastern boundary (-180 to 180) |
| `description` | string | No | Human-readable description |
| `events` | list[Event] | No | Associated compound events |
| `references` | list[string] | No | Literature citations |

### Validation Rules

- `lat_max > lat_min`
- `lon_max > lon_min` (except when crossing prime meridian)
- Region size typically 2°×2° for MVP
- Name must be filesystem-safe (alphanumeric, underscores, hyphens)

### Example (YAML)

```yaml
east_africa_2010:
  lat_min: -2.0
  lat_max: 2.0
  lon_min: 36.0
  lon_max: 40.0
  description: "Horn of Africa - Kenya/Ethiopia border region"
  events:
    - name: "2010-2011 drought-flood sequence"
      drought_start: "2010-07-01"
      flood_start: "2011-10-01"
  references:
    - "Funk et al. (2014) DOI:10.1175/BAMS-D-13-00157.1"
```

---

## Entity: DekadalTimeSeries

A 1D time series of soil moisture values at dekadal (10-day) resolution.

### Attributes

| Attribute | Type | Required | Description |
|-----------|------|----------|-------------|
| `region_name` | string | Yes | Reference to parent Region |
| `variable` | string | Yes | One of: "rootzone_sm", "surface_sm" |
| `values` | array[float] | Yes | Soil moisture values (kg/m²) |
| `time` | array[datetime] | Yes | Dekad midpoint timestamps |
| `units` | string | Yes | Always "kg/m2" |
| `is_interpolated` | array[bool] | Yes | Flag for gap-filled values |

### Validation Rules

- `len(values) == len(time) == len(is_interpolated)`
- All values in range [0, 500] kg/m² (physical bounds)
- Time is monotonically increasing
- Interpolated values represent < 2% of total (SC-002)

### Derived Attributes

| Attribute | Computation |
|-----------|-------------|
| `n_dekads` | `len(time)` |
| `date_range` | `(min(time), max(time))` |
| `gap_fraction` | `sum(is_interpolated) / n_dekads` |
| `climatology` | 36-dekad mean by position in year |

---

## Entity: SpatialField

A 3D array of soil moisture values at native GLDAS resolution.

### Attributes

| Attribute | Type | Required | Description |
|-----------|------|----------|-------------|
| `region_name` | string | Yes | Reference to parent Region |
| `variable` | string | Yes | One of: "rootzone_sm", "surface_sm" |
| `values` | array[float] | Yes | Shape: (time, lat, lon) |
| `time` | array[datetime] | Yes | Dekad midpoint timestamps |
| `lat` | array[float] | Yes | Latitude coordinates |
| `lon` | array[float] | Yes | Longitude coordinates |
| `units` | string | Yes | Always "kg/m2" |

### Validation Rules

- `values.shape == (len(time), len(lat), len(lon))`
- Latitude spacing ≈ 0.25° (GLDAS native)
- Longitude spacing ≈ 0.25° (GLDAS native)
- NaN values represent masked cells (water bodies, etc.)

### Derived Attributes

| Attribute | Computation |
|-----------|-------------|
| `spatial_completeness` | `1 - (nan_count / total_cells)` |
| `area_weights` | `cos(deg2rad(lat))` |
| `regional_mean` | `weighted_mean(values, area_weights)` |

---

## Entity: QCReport

A structured summary of data quality for a processed dataset.

### Attributes

| Attribute | Type | Required | Description |
|-----------|------|----------|-------------|
| `region_name` | string | Yes | Reference to Region |
| `created_at` | datetime | Yes | Report generation timestamp |
| `temporal_coverage` | object | Yes | Start/end dates, gap count |
| `value_statistics` | object | Yes | Min, max, mean, std, outlier count |
| `spatial_completeness` | float | Yes | Fraction of valid cells (0-1) |
| `interpolation_summary` | object | Yes | Count and dates of interpolated dekads |
| `validation_status` | string | Yes | One of: "PASS", "WARN", "FAIL" |
| `warnings` | list[string] | No | Specific issues detected |

### Validation Status Rules

- **PASS**: No gaps, all values in bounds, spatial completeness > 95%
- **WARN**: 1-2 interpolated dekads OR spatial completeness 80-95%
- **FAIL**: > 2% interpolated OR values out of bounds OR spatial completeness < 80%

### Example (JSON)

```json
{
  "region_name": "east_africa_2010",
  "created_at": "2026-02-26T10:30:00Z",
  "temporal_coverage": {
    "start_date": "2001-01-05",
    "end_date": "2024-12-25",
    "n_dekads": 864,
    "n_gaps": 2
  },
  "value_statistics": {
    "min": 12.3,
    "max": 287.4,
    "mean": 145.2,
    "std": 42.1,
    "n_outliers": 0
  },
  "spatial_completeness": 0.98,
  "interpolation_summary": {
    "n_interpolated": 2,
    "dates": ["2003-04-15", "2008-11-25"]
  },
  "validation_status": "PASS",
  "warnings": []
}
```

---

## Entity: ProcessingConfig

Parameters controlling the data acquisition and processing pipeline.

### Attributes

| Attribute | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `date_start` | date | Yes | - | First date to download |
| `date_end` | date | Yes | - | Last date to download |
| `variables` | list[string] | No | all 4 | GLDAS variables to extract |
| `compute_rootzone` | bool | No | true | Compute 10-100 cm average |
| `interpolate_gaps` | bool | No | true | Fill isolated missing dekads |
| `max_gap_days` | int | No | 20 | Max gap size to interpolate |
| `output_spatial` | bool | No | true | Save full spatial fields |
| `output_figures` | bool | No | true | Generate QC figures |

### Example (YAML)

```yaml
# config/params.yaml
data_acquisition:
  date_start: "2001-01-01"
  date_end: "2024-12-31"
  variables:
    - SoilMoi0_10cm_inst
    - SoilMoi10_40cm_inst
    - SoilMoi40_100cm_inst
    - SoilMoi100_200cm_inst

processing:
  compute_rootzone: true
  interpolate_gaps: true
  max_gap_days: 20

output:
  output_spatial: true
  output_figures: true
  figure_dpi: 300
  figure_formats:
    - png
    - pdf
```

---

## Relationships

```text
Region (1) ──────────────────── (1) DekadalTimeSeries
   │                                     │
   │                                     │ (derived from)
   │                                     ▼
   └──────────────────────── (1) SpatialField
                                         │
                                         │ (validated by)
                                         ▼
                                    (1) QCReport

ProcessingConfig (1) ──────── (N) Region
```

- Each Region produces one DekadalTimeSeries (regional mean) and one SpatialField
- Each Region has one QCReport summarizing data quality
- ProcessingConfig applies to all Regions in a pipeline run

---

## NetCDF File Structure

### Per-Region Output (`data/processed/{region_name}_dekadal_sm.nc`)

```
Dimensions:
  time: N (number of dekads)
  lat: M (latitude points)
  lon: P (longitude points)

Coordinates:
  time(time): datetime64[ns]
  lat(lat): float64
  lon(lon): float64

Data Variables:
  rootzone_sm(time, lat, lon): float32
    - units: "kg m-2"
    - long_name: "Root zone soil moisture (10-100 cm)"
    - standard_name: "soil_moisture_content"

  surface_sm(time, lat, lon): float32
    - units: "kg m-2"
    - long_name: "Surface soil moisture (0-10 cm)"
    - standard_name: "soil_moisture_content"

  rootzone_sm_mean(time): float32
    - units: "kg m-2"
    - long_name: "Area-weighted regional mean root zone soil moisture"

  surface_sm_mean(time): float32
    - units: "kg m-2"
    - long_name: "Area-weighted regional mean surface soil moisture"

  is_interpolated(time): bool
    - long_name: "Flag indicating interpolated dekad"

Global Attributes:
  - title: "GLDAS-2.1 Dekadal Soil Moisture - {region_name}"
  - source: "GLDAS-2.1 Noah Land Surface Model"
  - institution: "NASA GES DISC"
  - history: "Created {date} by whiplash pipeline v{version}"
  - Conventions: "CF-1.8"
  - region_name: "{region_name}"
  - region_bounds: "{lat_min},{lat_max},{lon_min},{lon_max}"
  - processing_config: "{path_to_config}"
```

### Combined Regional Output (`data/processed/all_regions_timeseries.nc`)

```
Dimensions:
  time: N
  region: R (number of regions)

Coordinates:
  time(time): datetime64[ns]
  region(region): string

Data Variables:
  rootzone_sm(region, time): float32
  surface_sm(region, time): float32
  is_interpolated(region, time): bool

Coordinates (auxiliary):
  lat_center(region): float64
  lon_center(region): float64
```
