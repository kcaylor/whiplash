# Data Model: Multivariate Attractor Embedding

**Date**: 2026-04-17

## Entities

### AlignedMultivariateSeries

A time-aligned dataset containing SM, precipitation, and PET on a common dekadal grid for one region.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| region_id | str | Must match a key in `config/events.yaml` | |
| spatial_scale | str | `"regional"` (primary) or `"point"` (follow-up) | |
| temporal_resolution | str | `"dekadal"` | Fixed per clarification Q1 |
| n_aligned | int | Number of timesteps after inner-join | Should be close to 620 |
| n_dropped | int | Timesteps dropped due to NaN in any variable | |
| variables | list[str] | `["sm", "precip", "pet"]` | Column names in the DataFrame |
| data | DataFrame | Columns: time, sm, precip, pet | All values non-NaN |

**Persistence**: CSV at `data/processed/{region_id}_aligned_multivariate.csv`.

---

### CCMResult

The output of one pairwise CCM test (which produces both directions automatically).

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| region_id | str | | |
| var_a | str | Source variable name | e.g., `"sm"` |
| var_b | str | Target variable name | e.g., `"precip"` |
| E | int | Embedding dimension used | |
| library_sizes | list[int] | Geometric progression | e.g., [60, 90, 130, ...] |
| rho_a_to_b | list[float] | Cross-map rho at each L for var_a → var_b | |
| rho_b_to_a | list[float] | Cross-map rho at each L for var_b → var_a | |
| significant_a_to_b | bool | rho > 0.3 at max L AND monotonically increasing | Per clarification Q3 |
| significant_b_to_a | bool | Same criterion, reverse direction | |

**Cardinality**: 3 pairs × 3 regions = 9 CCMResult objects (each containing both directions).

---

### MultivariateCCMSummary

Region-level summary of all pairwise CCM results, used for the soft gate decision.

| Field | Type | Notes |
|-------|------|-------|
| region_id | str | |
| n_significant_pairs | int | Count of (ordered) pairs with significant convergence |
| any_sm_coupling | bool | True if any SM↔driver pair is significant (either direction) |
| gate_recommendation | str | `"proceed"` if any_sm_coupling, `"warn"` otherwise |
| ccm_results | list[CCMResult] | All pairwise results for this region |

---

### MultivariateCalibrationResult

The output of multivariate simplex/S-map optimization for one variable configuration.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| region_id | str | | |
| columns | list[str] | Subset of `["sm", "precip", "pet"]` | e.g., `["sm", "precip"]` |
| target | str | Always `"sm"` | SM prediction is the objective |
| optimal_E | int | 1 ≤ E ≤ 5 | E for the collective embedding |
| optimal_tau | int | ∈ {1, 2, 3} | |
| peak_rho | float | ∈ [-1, 1] | Best simplex prediction skill |
| rho_improvement | float | peak_rho minus univariate baseline rho | Positive = improvement |
| total_dimensions | int | len(columns) × optimal_E | Effective state-space dimensionality |
| optimal_theta | float | ≥ 0 | From S-map theta sweep |
| nonlinearity_confirmed | bool | theta>0 outperforms theta=0 | |
| processing_time_sec | float | | |

**Persistence**: `config/multivariate_results.yaml` (human-readable) mirroring a parquet file.

**Cardinality**: 4 configurations × 3 regions = 12 rows (SM-only, SM+precip, SM+PET, SM+precip+PET).

---

### MultivariateVelocityField

Time series of velocity metrics computed from the multivariate S-map Jacobian.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| region_id | str | | |
| columns | list[str] | Embedding configuration | |
| E | int | Embedding dimension | |
| tau | int | Time delay | |
| theta | float | S-map localization | |
| time | array of datetime64 | Dekadal time axis | |
| speed_expected | array of float | Euclidean norm of Jacobian-predicted velocity vector | |
| speed_observed | array of float | Euclidean norm of observed state-change vector | |
| direction_anomaly | array of float | Angle between expected and observed velocity vectors (degrees) | |
| whiplash_index | array of float | Normalized velocity anomaly | |

**Persistence**: NetCDF at `data/processed/{region_id}_multivariate_velocity_field.nc`, CF-compliant.

---

## State Transitions

One-shot DAG, same pattern as Feature 007:

```text
Dekadal SM NetCDFs + Precip/PET sources
        │
        ▼
[align_multivariate_series] ──────► AlignedMultivariateSeries (CSV)
        │
        ▼
[run_ccm_all_pairs] ──────► CCMResult × 3 pairs ──► MultivariateCCMSummary
        │                                               │
        │  ◄──── soft gate check (warn if no SM coupling)
        ▼
[multivariate_simplex_sweep] ──────► MultivariateCalibrationResult × 4 configs
        │
        ▼
[multivariate_smap_nonlinearity] ──► theta sweep results added to CalibrationResult
        │
        ▼
[compute_multivariate_velocity] ──► MultivariateVelocityField (NetCDF)
        │
        ▼
[classify_whiplash + comparison figures] ──► detection summary + synthesis
```
