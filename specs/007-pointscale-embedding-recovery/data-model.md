# Data Model: Point-Scale Embedding Recovery

**Date**: 2026-04-14

## Entities

### SelectedCell

Represents a single GLDAS grid cell chosen for diagnostic calibration via climatology stratification.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| region_id | str | Must match a key in `config/events.yaml` | e.g., `east_africa_2010_2011` |
| cell_id | str | Unique within (region_id) | Format: `{REGION_ABBR}_{TERCILE}_{SEQ}` e.g., `EAF_T1_03` |
| lat | float | Within region's bounding box | GLDAS centroid (0.25° grid) |
| lon | float | Within region's bounding box | GLDAS centroid (0.25° grid) |
| tercile | enum | {`dry`, `mid`, `wet`} | From long-term mean SM tercile partition |
| long_term_mean_sm | float | ≥ 0 | Used for tercile assignment, kept for audit |
| valid_dekads_pct | float | ≥ 80.0 | Cells below 80% are excluded before sampling |
| selection_seed | int | Fixed (e.g., 42) | For reproducibility |

**Lifecycle**: Created once per region during the cell-selection step (Task in Phase 2). Persisted to `config/pointcell_selection.yaml`. Read-only after creation.

**Relationships**: One SelectedCell → many CellTimeSeries (one per temporal resolution). Each SelectedCell is the anchor for three ClusterTimeSeries (3x3, 5x5, regional uses the original regional average).

---

### CellTimeSeries

A soil moisture time series for a single grid cell at a single temporal resolution.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| cell_id | str | FK → SelectedCell | |
| temporal_resolution | enum | {`daily`, `pentadal`, `dekadal`} | |
| time | array of datetime64 | Monotonic, regular spacing within resolution | UTC |
| value | array of float | Same length as `time`; missing = NaN | Root-zone SM, kg/m² |
| n_obs | int | = len(value) without NaN | |
| pct_missing | float | < 50% | Otherwise series rejected |

**Persistence**: NetCDF at `data/processed/pointcells/{cell_id}_{temporal_resolution}.nc`, CF-compliant per Constitution II.

**Validation rules**:
- Daily series must span 2001-01-01 → 2024-12-31 (allow trailing/leading gaps).
- Pentadal/dekadal aligned to standard month-anchored periods (R3 in research.md).
- Reject if `pct_missing` ≥ 50% — log to selection report.

---

### ClusterTimeSeries

A soil moisture time series for a spatial cluster anchored on a SelectedCell.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| anchor_cell_id | str | FK → SelectedCell | |
| spatial_scale | enum | {`single`, `3x3`, `5x5`, `regional`} | `single` is identity (anchor cell only); `regional` reuses existing regional NetCDF |
| temporal_resolution | enum | {`daily`, `pentadal`, `dekadal`} | |
| n_cells_included | int | ≤ scale × scale; valid cells only | e.g., 3x3 over coastline may have <9 |
| time | array | Same as CellTimeSeries | |
| value | array | Area-weighted mean over included cells | |
| pct_missing | float | < 50% | |

**Persistence**: NetCDF at `data/processed/pointcells/{anchor_cell_id}_{spatial_scale}_{temporal_resolution}.nc`.

**Notes**:
- For `spatial_scale="single"`, this is identical to the corresponding CellTimeSeries (stored once, referenced as ClusterTimeSeries for uniformity).
- For `spatial_scale="regional"`, the existing regional dekadal/daily series is reused; only the temporal resolution dimension varies.

---

### CalibrationResult

The output of one embedding calibration run on one ClusterTimeSeries.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| region_id | str | FK | Denormalized for query convenience |
| cell_id | str | FK → SelectedCell | Anchor cell |
| tercile | enum | Denormalized | |
| spatial_scale | enum | {`single`, `3x3`, `5x5`, `regional`} | |
| temporal_resolution | enum | {`daily`, `pentadal`, `dekadal`} | |
| series_length | int | Number of valid observations fed to pyEDM | |
| optimal_E | int | 1 ≤ E ≤ 10 | From `optimize_embedding()` |
| optimal_tau | int | ∈ {1, 2, 3} | |
| optimal_theta | float | ≥ 0 | From `smap_nonlinearity_test()` |
| peak_rho | float | ∈ [-1, 1] | |
| mae_at_optimal_E | float | ≥ 0 | |
| nonlinearity_confirmed | bool | True iff max_rho(theta>0) > rho(theta=0) | |
| low_skill_warning | bool | True if peak_rho < 0.3 | From existing `_select_parsimonious_E` |
| processing_time_sec | float | ≥ 0 | Per FR-009 |
| run_timestamp | ISO 8601 str | UTC | |

**Persistence**:
- Authoritative: `data/processed/pointcells/results.parquet` (long format)
- Mirror: `config/pointcell_results.yaml` (human-readable)

**Cardinality estimate**: 3 regions × ~7 cells × 4 spatial scales × 3 temporal resolutions ≈ 252 rows.

**Validation rules**:
- `series_length` ≥ 2 × `optimal_E` (pyEDM requirement).
- If `low_skill_warning=True`, the row is still kept but flagged in the diagnostic summary.

---

### DiagnosticSummary

A region-level aggregation of CalibrationResults used for the diagnostic figure and written interpretation.

| Field | Type | Notes |
|-------|------|-------|
| region_id | str | |
| n_cells | int | Number of cells contributing to summary |
| max_E_observed | int | Across all (cell, scale, resolution) combinations |
| any_nonlinearity_confirmed | bool | True if any cell × scale × resolution shows confirmed nonlinearity |
| best_combination | dict | {spatial_scale, temporal_resolution} that maximizes E (and confirms nonlinearity if any do) |
| E_matrix | 2D array (scales × resolutions) | Cell-mean E |
| theta_matrix | 2D array (scales × resolutions) | Cell-mean theta |
| nonlinearity_count_matrix | 2D array | Count of cells with nonlinearity_confirmed at each (scale, resolution) |

**Persistence**: Constructed in-memory in notebook 07 from the results parquet; not separately persisted (figures and the memo are the deliverable).

---

## State Transitions

There are no in-place mutations. The pipeline is a one-shot DAG:

```text
events.yaml + dekadal regional NetCDFs
        │
        ▼
[select_cells] ──────► SelectedCell (config/pointcell_selection.yaml)
        │
        ▼
[download_3hourly_per_cell] ──────► raw 3-hourly per-cell NetCDFs
        │
        ▼
[aggregate_temporal] ──────► CellTimeSeries × {daily, pentadal, dekadal}
        │
        ▼
[build_clusters] ──────► ClusterTimeSeries × {single, 3x3, 5x5, regional}
        │
        ▼
[run_calibration] ──────► CalibrationResult (results.parquet, pointcell_results.yaml)
        │
        ▼
[build_summary + figure] ──────► DiagnosticSummary, diagnostic figures, written memo
```

If a downstream step fails, only that step (and beyond) needs re-running — earlier intermediates persist on disk per Constitution VI.
