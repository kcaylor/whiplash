# Data Model: Conventional Index Benchmarking

**Branch**: `005-conventional-benchmark` | **Date**: 2026-02-27

## Entities

### ConventionalIndex

A monthly time series of standardized drought/flood index values (SPI or SPEI) at a specific accumulation period for a region.

| Field | Type | Description |
|-------|------|-------------|
| region_id | str | Event/region identifier from catalog (e.g., `east_africa_2010_2011`) |
| index_type | str | `"SPI"` or `"SPEI"` |
| accumulation_months | int | Accumulation window: 1, 3, or 6 |
| time | pd.DatetimeIndex | Monthly timestamps aligned to month midpoints |
| values | np.ndarray[float] | Standardized index values (mean ≈ 0, std ≈ 1 over calibration period) |
| fit_params | dict[int, dict] | Per-calendar-month distribution parameters (shape, loc, scale) |
| zero_fraction | dict[int, float] | Per-calendar-month zero-precipitation fraction (SPI only) |
| n_valid | int | Count of non-NaN values in the output series |

**Storage**: In-memory as `pd.DataFrame` with columns `time`, `spi_1`, `spi_3`, `spi_6`, `spei_1`, `spei_3`, `spei_6`. Not persisted to NetCDF (computed on-the-fly from CHIRPS/GLDAS data).

**Validation Rules**:
- SPI/SPEI values should have mean ≈ 0 and std ≈ 1 over the full calibration period
- ≥95% of monthly timesteps should have valid (non-NaN) values per region
- Values outside [-3.5, 3.5] are rare but valid (extreme events)

### PercentileThreshold

Per-dekadal soil moisture classification based on empirical percentile thresholds.

| Field | Type | Description |
|-------|------|-------------|
| region_id | str | Event/region identifier |
| drought_percentile | float | Lower threshold (default: 10.0) |
| flood_percentile | float | Upper threshold (default: 90.0) |
| time | pd.DatetimeIndex | Dekadal timestamps from existing SM data |
| sm_values | np.ndarray[float] | Raw soil moisture values |
| percentile_values | np.ndarray[float] | Empirical percentile rank (0–100) of each timestep |
| classification | np.ndarray[str] | Per-timestep label: `"drought"`, `"normal"`, `"flood"` |

**Storage**: In-memory as `pd.DataFrame`. Computed from existing dekadal SM NetCDF files.

**Validation Rules**:
- Percentile values must be in [0, 100]
- Classification must be one of: `"drought"`, `"normal"`, `"flood"`
- Drought fraction should be approximately `drought_percentile/100` over the full record

### CompoundTransition

A detected drought-to-flood transition event from any detection method.

| Field | Type | Description |
|-------|------|-------------|
| method | str | Detection method: `"spi"`, `"spei"`, `"percentile"`, `"velocity"` |
| region_id | str | Event/region identifier |
| drought_start | pd.Timestamp | Start of the drought phase |
| drought_end | pd.Timestamp | End of the drought phase |
| flood_start | pd.Timestamp | Start of the flood phase |
| flood_end | pd.Timestamp | End of the flood phase |
| transition_window_dekads | int | Maximum dekads between drought end and flood start |
| peak_severity | float | Maximum absolute index value during the transition |

**Storage**: In-memory as list of dicts, collected into a DataFrame for analysis.

**Validation Rules**:
- drought_end must precede flood_start
- flood_start - drought_end must be ≤ transition_window_dekads × 10 days
- method must be one of the four recognized methods

### DetectionComparison

Per-event, per-method detection performance record.

| Field | Type | Description |
|-------|------|-------------|
| event_id | str | Documented event identifier from catalog |
| method | str | Detection method name |
| hit | bool | True if method flagged a transition within the reversal window |
| false_alarm_count | int | Flagged transitions outside any documented event window |
| lead_time_dekads | float | Dekads between first detection and documented agricultural impact (positive = early) |
| seasonal_false_positive_count | int | Flagged transitions during normal wet season onsets |
| diagnostic_notes | str | Free-text notes for non-detections or edge cases |

**Storage**: In-memory as `pd.DataFrame` with one row per event-method combination. The final comparison table has `n_events × n_methods` rows (3 × 4 = 12 for MVP).

**Validation Rules**:
- One row per unique (event_id, method) pair
- false_alarm_count ≥ 0
- lead_time_dekads can be negative (late detection), positive (early), or NaN (miss)
- If hit is False, lead_time_dekads should be NaN

## Relationships

```
ConventionalIndex  ──produces──>  CompoundTransition (via threshold crossing detection)
PercentileThreshold ──produces──> CompoundTransition (via percentile-based detection)
VelocityField (from 004) ──produces──> CompoundTransition (via 2σ exceedance)
CompoundTransition ──evaluated against──> EventCatalog ──produces──> DetectionComparison
```

## Data Flow

```
CHIRPS monthly precip ─┐
                       ├─> compute_spi()  ─> ConventionalIndex (SPI-1, SPI-3, SPI-6)
                       │
GLDAS monthly PET ─────┤
                       └─> compute_spei() ─> ConventionalIndex (SPEI-1, SPEI-3, SPEI-6)

Dekadal SM ────────────────> percentile_threshold_detection() ─> PercentileThreshold + CompoundTransition

VelocityField (from 004) ──> classify_whiplash() ─> CompoundTransition

All CompoundTransitions + EventCatalog ──> compare_methods() ─> DetectionComparison DataFrame
```

## External Data Dependencies

| Source | Format | Resolution | Variables | Acquisition |
|--------|--------|------------|-----------|-------------|
| CHIRPS v3.0 monthly | NetCDF | Monthly, 0.05° | precip (mm/month) | `download_chirps_monthly()` in data_utils.py |
| GLDAS 2.1 monthly | NetCDF | Monthly, 0.25° | PotEvap_tavg (W/m²) | New `download_gldas_monthly_pet()` in data_utils.py |
| Dekadal SM | NetCDF | Dekadal, regional mean | rootzone_sm_mean (kg/m²) | Already processed (feature 001) |
| Velocity fields | NetCDF | Dekadal | whiplash_index, etc. | Already computed (feature 004) |
| Event catalog | YAML | N/A | Event metadata | config/events.yaml (feature 002) |
