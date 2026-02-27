# Data Model: Embedding Calibration and Attractor Reconstruction

**Feature Branch**: `003-embedding-calibration`
**Date**: 2026-02-26

## Entities

### EmbeddingResult

Per-region output of the full embedding calibration workflow.

| Field | Type | Description | Constraints |
|-------|------|-------------|-------------|
| region_id | string | Event catalog identifier (e.g., `east_africa_2010_2011`) | Must match an `id` in `config/events.yaml` |
| optimal_E | int | Selected embedding dimension (parsimony rule) | 2 ≤ E ≤ 10 |
| optimal_tau | int | Selected time delay in dekads | 1 ≤ τ ≤ 3 |
| optimal_theta | float | S-map θ at peak nonlinear skill | 0.0 ≤ θ ≤ 8.0 |
| peak_rho | float | Best Pearson ρ from E sweep | 0.0 ≤ ρ ≤ 1.0 |
| mae_at_optimal_E | float | MAE at optimal E and τ | ≥ 0.0 |
| nonlinearity_confirmed | bool | Whether θ > 0 improves over θ = 0 | — |
| plateau_range | list[int] | All E values within 0.05 of peak ρ | Subset of 1..10 |
| low_skill_warning | bool | True if peak ρ < 0.3 | — |

**Lifecycle**: Created during embedding optimization → persisted to `config/embedding_results.yaml` → loaded by downstream notebooks (04_velocity_anomaly onward).

### SkillCurve

Prediction skill as a function of a swept parameter. One curve per (region, sweep_type) combination.

| Field | Type | Description | Constraints |
|-------|------|-------------|-------------|
| region_id | string | Event catalog identifier | Must match events.yaml |
| sweep_type | string | Parameter being swept | One of: `E_sweep`, `tau_sweep`, `theta_sweep` |
| parameter_values | array[float] | Swept parameter values | Monotonically increasing |
| rho_values | array[float] | Pearson ρ at each parameter value | Same length as parameter_values |
| mae_values | array[float] or null | MAE values (only for E_sweep) | Same length or null |

**Lifecycle**: Created during optimization → saved to `data/processed/embedding_skill_curves.nc` → loaded for plotting.

### AttractorArray

Delay-coordinate embedded time series for visualization.

| Field | Type | Description | Constraints |
|-------|------|-------------|-------------|
| region_id | string | Event catalog identifier | Must match events.yaml |
| E | int | Embedding dimension used | Matches optimal_E or explicit override |
| tau | int | Time delay used (dekads) | Matches optimal_tau |
| coordinates | array[float] shape (N', E) | Embedded state vectors | N' = N − (E−1)×τ |
| time_index | array[datetime] length N' | Aligned timestamps for each state vector | Dekadal midpoints |
| month_index | array[int] length N' | Calendar month (1–12) for each point | Derived from time_index |

**Lifecycle**: Constructed in memory from regional time series + embedding parameters → used for visualization → not persisted (cheap to recompute).

## Relationships

```text
EventCatalog (config/events.yaml)
  └── 1:N → EmbeddingResult (config/embedding_results.yaml)
                ├── 1:3 → SkillCurve (data/processed/embedding_skill_curves.nc)
                │           (E_sweep, tau_sweep, theta_sweep per region)
                └── 1:N → AttractorArray (in memory, constructed on demand)
                            └── used by visualization functions
```

## File Formats

### config/embedding_results.yaml

```yaml
metadata:
  created: "2026-02-27"
  source_data: "GLDAS-2.1 dekadal rootzone_sm_mean"
  variable: "rootzone_sm_mean"
  cross_validation: "lib=pred with exclusionRadius=1"
  plateau_threshold: 0.05

results:
  east_africa_2010_2011:
    optimal_E: 4
    optimal_tau: 1
    optimal_theta: 3.0
    peak_rho: 0.85
    mae_at_optimal_E: 12.3
    nonlinearity_confirmed: true
    plateau_range: [3, 4, 5]
    low_skill_warning: false
  # ... additional regions
```

### data/processed/embedding_skill_curves.nc

NetCDF with dimensions:
- `region`: string coordinate (event IDs)
- `E_value`: int coordinate (1..10) for E sweep
- `tau_value`: int coordinate (1..3) for τ sweep
- `theta_value`: float coordinate (0..8) for θ sweep

Variables:
- `rho_E(region, E_value)`: ρ from E sweep
- `mae_E(region, E_value)`: MAE from E sweep
- `rho_tau(region, tau_value)`: ρ from τ sweep
- `rho_theta(region, theta_value)`: ρ from θ sweep

## Input Data Dependencies

| Source | Path | Variable | Format |
|--------|------|----------|--------|
| GLDAS dekadal pipeline | `data/processed/*.nc` | `rootzone_sm_mean` | xarray DataArray, dekadal time coordinate |
| Event catalog | `config/events.yaml` | region definitions, event periods, normal_comparison years | YAML (new catalog schema) |

## Validation Rules

- `optimal_E` must be in `plateau_range`
- `plateau_range` must contain only values where ρ ≥ (peak_rho − 0.05)
- `optimal_tau` must be the τ with highest ρ from the τ sweep
- `nonlinearity_confirmed` must be True if and only if max(rho_theta for θ > 0) > rho_theta at θ = 0
- All `rho_values` arrays must have the same length as their corresponding `parameter_values`
- `time_index` in AttractorArray must be strictly increasing with dekadal spacing
