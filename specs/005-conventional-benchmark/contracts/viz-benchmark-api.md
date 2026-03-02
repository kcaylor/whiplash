# API Contract: Benchmark Visualization Functions (additions to src/viz.py)

**Purpose**: Three new visualization functions for benchmark comparison figures.

## Public API

### `plot_method_comparison_dashboard`

```python
def plot_method_comparison_dashboard(
    sm_ts: xr.DataArray,
    spi_series: pd.Series,
    percentile_values: pd.Series,
    whiplash_ts: xr.DataArray,
    classifications: dict[str, pd.Series],
    event: dict,
    title: str | None = None,
) -> tuple[plt.Figure, list[plt.Axes]]:
    """Generate 5-panel Method Comparison Dashboard figure.

    Panels (top to bottom, shared x-axis):
    1. Raw soil moisture with drought (#d1495b) / flood (#2a9d8f) event shading
    2. SPI-3 with shading: < -1 drought (red), > 1 wet (blue)
    3. SM percentile with shading: < 10th (red), > 90th (blue)
    4. Whiplash index with 2σ threshold shading (gray envelope, exceedance in orange)
    5. Binary detection bars: horizontal bars per method showing when each flags
       drought, flood, or compound event

    Args:
        sm_ts: Dekadal soil moisture DataArray with 'time' coordinate.
        spi_series: Monthly SPI-3 Series with DatetimeIndex.
        percentile_values: Dekadal SM percentile rank Series (0-100).
        whiplash_ts: Velocity dataset with 'whiplash_index' variable.
        classifications: Mapping of method_name -> boolean Series flagging
            compound event detections.
        event: Event catalog entry dict with drought_period, flood_period.
        title: Optional figure title.

    Returns:
        Tuple of (Figure, list of 5 Axes).
    """
```

### `plot_seasonal_false_positive`

```python
def plot_seasonal_false_positive(
    sm_ts: xr.DataArray,
    method_detections: dict[str, pd.Series],
    event: dict,
    n_years: int = 5,
    title: str | None = None,
) -> tuple[plt.Figure, plt.Axes]:
    """Generate Seasonal False Positive Figure.

    Shows multiple years of data with per-method transition flagging.
    Highlights: normal wet season onsets where percentile method fires
    but velocity method discriminates.

    Args:
        sm_ts: Full dekadal soil moisture time series.
        method_detections: Mapping of method_name -> boolean Series where
            True indicates a flagged rapid transition at that timestep.
        event: Event catalog entry (used for event year highlighting and
            region context).
        n_years: Number of years to display (centered on event year).
        title: Optional figure title.

    Returns:
        Tuple of (Figure, Axes).
    """
```

### `plot_detection_summary`

```python
def plot_detection_summary(
    comparison_df: pd.DataFrame,
    title: str | None = None,
) -> tuple[plt.Figure, plt.Axes]:
    """Generate Detection Summary heatmap figure.

    Heatmap with events as rows and methods as columns. Cell color
    encodes: detected/missed and timing (early/on-time/late).

    Color scheme:
    - Hit + early: dark green
    - Hit + on-time: medium green
    - Hit + late: light green/yellow
    - Miss: red

    Args:
        comparison_df: Output from compare_methods() with columns:
            event_id, method, hit, lead_time_dekads.
        title: Optional figure title.

    Returns:
        Tuple of (Figure, Axes).
    """
```

## Shared Conventions

- All figures use explicit matplotlib styling (no default styles) per Constitution Principle IV
- All figures are saved via existing `save_figure()` in both PNG (300 dpi) and PDF
- Color palette: drought = `#d1495b`, flood = `#2a9d8f`, velocity exceedance = `#e07b39`
- Shared x-axis for multi-panel figures with aligned time coordinates
