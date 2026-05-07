# Internal API Contracts: Point-Scale Embedding Recovery

**Date**: 2026-04-14
**Scope**: Function signatures for new and extended functions in `src/`. Strictly internal — no external-facing API.

---

## `src/data_utils.py` (extended)

### `download_gldas_3hourly_pointcells(...)`

```python
def download_gldas_3hourly_pointcells(
    cells: list[SelectedCell],
    start_date: str,                   # "2001-01-01"
    end_date: str,                     # "2024-12-31"
    raw_dir: Path,                     # data/raw/gldas_pointcells/
    chunk_by_year: bool = True,        # download year-by-year, delete globe granules after extraction
) -> dict[str, Path]:
    """
    Download GLDAS-2.1 3-hourly granules and extract per-cell time series.

    Returns mapping cell_id -> path to per-cell 3-hourly NetCDF.

    Side effects: writes per-cell NetCDFs; if chunk_by_year=True, deletes raw globe
    granules after each year's extraction to bound disk usage to <50 GB.
    """
```

### `aggregate_temporal(ds_3hourly, resolution)`

```python
def aggregate_temporal(
    ds_3hourly: xr.Dataset,
    resolution: Literal["daily", "pentadal", "dekadal"],
    min_valid_fraction: float = 0.5,
) -> xr.Dataset:
    """
    Aggregate a 3-hourly soil-moisture dataset to the requested temporal resolution
    via unweighted means. Periods with < min_valid_fraction valid sub-period
    observations are set to NaN.

    Pentads aligned to month-anchored boundaries (1-5, 6-10, ..., 26-end).
    Dekads aligned to standard convention (1-10, 11-20, 21-end).
    """
```

### `build_cluster_series(cell, scale, resolution, raw_dir)`

```python
def build_cluster_series(
    cell: SelectedCell,
    scale: Literal["single", "3x3", "5x5", "regional"],
    resolution: Literal["daily", "pentadal", "dekadal"],
    raw_dir: Path,
    regional_cache_dir: Path,         # for scale="regional"
) -> xr.DataArray:
    """
    Construct a ClusterTimeSeries for one (cell, scale, resolution) combination.

    For scale="single": returns the anchor cell's time series.
    For scale in {"3x3","5x5"}: area-weighted mean of (scale × scale) cells centered
        on the anchor; cells over water or with all-NaN excluded.
    For scale="regional": loads the existing regional aggregate from regional_cache_dir
        and re-aggregates to the requested temporal resolution if needed.
    """
```

---

## `src/diagnostics.py` (new module)

### `select_cells_stratified(...)`

```python
def select_cells_stratified(
    region_id: str,
    regional_dekadal_path: Path,
    cells_per_tercile: int = 3,
    valid_dekads_threshold_pct: float = 80.0,
    seed: int = 42,
) -> list[SelectedCell]:
    """
    Compute long-term mean SM for all cells in the region, drop cells with too
    much missing data, partition into terciles (dry/mid/wet) by mean SM, and draw
    cells_per_tercile cells uniformly at random from each tercile using a fixed
    seed.
    """
```

### `run_full_diagnostic(...)`

```python
def run_full_diagnostic(
    selection_yaml: Path,
    raw_dir: Path,
    processed_dir: Path,
    spatial_scales: tuple[str, ...] = ("single", "3x3", "5x5", "regional"),
    temporal_resolutions: tuple[str, ...] = ("daily", "pentadal", "dekadal"),
) -> pd.DataFrame:
    """
    Orchestrate the full diagnostic loop: for each cell × scale × resolution,
    build the time series, run optimize_embedding() and smap_nonlinearity_test()
    from edm_core (unchanged), record CalibrationResult, and persist incrementally
    so a crash mid-loop does not lose completed work.

    Returns the long-format CalibrationResult DataFrame.
    """
```

### `build_diagnostic_summary(results_df, region_id)`

```python
def build_diagnostic_summary(
    results_df: pd.DataFrame,
    region_id: str,
) -> DiagnosticSummary:
    """
    Aggregate CalibrationResults for a single region into a DiagnosticSummary
    suitable for plotting and inclusion in the written memo.
    """
```

---

## `src/viz.py` (extended)

### `diagnostic_heatmap(summary, output_dir, region_id)`

```python
def diagnostic_heatmap(
    summary: DiagnosticSummary,
    output_dir: Path,
    region_id: str,
    formats: tuple[str, ...] = ("png", "pdf"),
    dpi: int = 300,
) -> dict[str, Path]:
    """
    Two-panel composite figure for one region: E heatmap (left) + theta heatmap
    (right) over (spatial_scale × temporal_resolution), with cells where
    nonlinearity_confirmed=True bold-outlined. Returns mapping format -> path.
    """
```

### `diagnostic_synthesis_figure(all_summaries, output_dir)`

```python
def diagnostic_synthesis_figure(
    all_summaries: list[DiagnosticSummary],
    output_dir: Path,
    formats: tuple[str, ...] = ("png", "pdf"),
    dpi: int = 300,
) -> dict[str, Path]:
    """
    Cross-region synthesis: 3-row × 2-column matrix (rows=regions, cols=E and theta
    heatmaps). Single deliverable answering the headline question.
    """
```

---

## `src/edm_core.py` — REUSED UNCHANGED

`optimize_embedding()` and `smap_nonlinearity_test()` are called as-is. This is a
hard constraint of the feature: the diagnostic only varies the input data, never
the calibration algorithm.
