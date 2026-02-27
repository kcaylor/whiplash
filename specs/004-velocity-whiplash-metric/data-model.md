# Data Model: Velocity Field and Whiplash Metric Computation

**Feature Branch**: `004-velocity-whiplash-metric`
**Date**: 2026-02-27

## Entity: VelocityField

Per-timestep velocity field record for a single region.

### Attributes

| Attribute | Type | Description |
|-----------|------|-------------|
| time | datetime | Dekadal timestamp aligned to input soil moisture |
| year | integer | Calendar year of the timestep |
| dekad | integer (1–36) | Calendar dekad within year |
| jacobian_flat | float array (E×E) | Flattened Jacobian matrix C from S-map fit |
| intercept | float array (E) | Intercept vector c₀ from S-map fit |
| v_expected | float array (E) | Expected velocity: C·x_t + c₀ − x_t |
| v_observed | float array (E) | Observed velocity: x_{t+1} − x_t |
| speed_expected | float | Magnitude |v_expected| |
| speed_observed | float | Magnitude |v_observed| |
| speed_ratio | float | |v_observed| / max(|v_expected|, v_min) |
| direction_anomaly | float (radians) | Angle between v_observed and v_expected (Kahan formula) |
| whiplash_index | float | |Δv| / max(|v_expected|, v_min) |
| dv_parallel | float | Signed parallel component of Δv along attractor tangent |
| dv_perpendicular | float | Unsigned perpendicular component of Δv |
| is_near_stagnant | boolean | True when |v_expected| < 1st percentile threshold |
| is_ill_conditioned | boolean | True when Jacobian condition number exceeds threshold |
| library_size | integer | Number of neighbor points used in the S-map fit |

### Validation Rules

- `time` must be unique within a region's velocity field
- `dekad` must be in range [1, 36]
- `library_size` must be ≥ 2×(E+1) or the timestep is flagged as NaN
- `speed_ratio` is clamped using max(|v_expected|, v_min) where v_min = 1st percentile
- `direction_anomaly` is NaN when `is_near_stagnant` is True
- `jacobian_flat` length must equal E×E
- `v_expected`, `v_observed`, `intercept` length must equal E

### Persistence

- Format: NetCDF at `data/processed/{region_id}_velocity_field.nc`
- Dimensions: `(time,)` for scalars, `(time, E_flat)` for Jacobian, `(time, E)` for vectors
- Coordinates: time (datetime64), with E and region_id as attributes

---

## Entity: SeasonalClimatology

Seasonal velocity profile aggregated across all years for a single region.

### Attributes

| Attribute | Type | Description |
|-----------|------|-------------|
| dekad | integer (1–36) | Calendar dekad |
| speed_mean | float | Mean |v_observed| across all years for this dekad |
| speed_std | float | Standard deviation of |v_observed| across all years |
| n_years | integer | Number of years contributing to the statistic |
| whiplash_mean | float | Mean whiplash_index across all years for this dekad |
| whiplash_std | float | Standard deviation of whiplash_index |

### Validation Rules

- Must contain exactly 36 entries (one per dekad)
- `n_years` must be ≥ 2 for standard deviation to be meaningful
- `speed_std` must be non-negative

### Persistence

- Embedded within the region's velocity field NetCDF as additional variables with dimension `(dekad,)`

---

## Entity: WhiplashEvent

A detected whiplash event — a contiguous run of timesteps exceeding the detection threshold.

### Attributes

| Attribute | Type | Description |
|-----------|------|-------------|
| event_start | datetime | First timestep in the detected run |
| event_end | datetime | Last timestep in the detected run |
| peak_time | datetime | Timestep with maximum whiplash_index |
| peak_dekad | integer (1–36) | Calendar dekad of peak |
| peak_whiplash | float | Maximum whiplash_index in the run |
| threshold_sigma | float | Detection threshold in σ units (default: 2.0) |
| threshold_value | float | Absolute threshold value at peak dekad |
| duration_dekads | integer | Number of contiguous timesteps above threshold |

### Validation Rules

- `event_start` ≤ `peak_time` ≤ `event_end`
- `peak_whiplash` > `threshold_value`
- `duration_dekads` ≥ 1

### Relationships

- Derived from VelocityField + SeasonalClimatology
- Compared against catalog events from `config/events.yaml` for validation

---

## Entity: ValidationSummary

Per-catalog-event detection summary for the validation table.

### Attributes

| Attribute | Type | Description |
|-----------|------|-------------|
| event_id | string | Catalog event identifier (e.g., "east_africa_2010_2011") |
| region | string | Human-readable region description |
| reversal_window_start | datetime | drought_end − 3 dekads |
| reversal_window_end | datetime | flood_start + 3 dekads |
| detected | boolean | Whether whiplash_index exceeds 2σ in reversal window |
| peak_whiplash | float | Maximum whiplash_index within reversal window |
| peak_dekad | integer (1–36) | Calendar dekad of peak within reversal window |
| threshold_2sigma | float | 2σ threshold value at peak dekad |
| diagnostic_notes | string | Explanation if not detected (empty if detected) |

### Validation Rules

- One entry per catalog event (currently 3 events)
- `diagnostic_notes` must be non-empty when `detected` is False
- `reversal_window_start` < `reversal_window_end`

### Persistence

- Output as a pandas DataFrame displayed in the notebook
- No separate file persistence (embedded in notebook output)
