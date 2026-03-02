# API Contract: src/conventional.py

**Module Purpose**: SPI/SPEI computation, percentile-based detection, and method comparison framework.

## Public API

### `compute_spi`

```python
def compute_spi(
    precip_monthly: pd.Series,
    accumulation_months: list[int] = [1, 3, 6],
    min_nonzero: int = 10,
) -> pd.DataFrame:
    """Compute SPI at multiple accumulation windows from monthly precipitation.

    Args:
        precip_monthly: Monthly precipitation time series (mm/month) with
            DatetimeIndex. Must span at least 30 years for stable fitting.
        accumulation_months: List of accumulation window sizes in months.
        min_nonzero: Minimum non-zero values per calendar month for fitting.

    Returns:
        DataFrame with DatetimeIndex and columns 'spi_{N}' for each
        accumulation window N. Values are standardized (mean ≈ 0, std ≈ 1).
        NaN for timesteps where fitting failed or insufficient data.

    Raises:
        ValueError: If precip_monthly has fewer than 24 months of data.
    """
```

### `compute_spei`

```python
def compute_spei(
    precip_monthly: pd.Series,
    pet_monthly: pd.Series,
    accumulation_months: list[int] = [1, 3, 6],
) -> pd.DataFrame:
    """Compute SPEI at multiple accumulation windows from precipitation and PET.

    Args:
        precip_monthly: Monthly precipitation (mm/month) with DatetimeIndex.
        pet_monthly: Monthly potential evapotranspiration (mm/month) with
            DatetimeIndex. Must be time-aligned with precip_monthly.
        accumulation_months: List of accumulation window sizes in months.

    Returns:
        DataFrame with DatetimeIndex and columns 'spei_{N}' for each
        accumulation window N. Values are standardized (mean ≈ 0, std ≈ 1).
        NaN for timesteps where fitting failed.

    Raises:
        ValueError: If precip and PET series have non-overlapping time indices.
    """
```

### `percentile_threshold_detection`

```python
def percentile_threshold_detection(
    sm_dekadal: pd.Series,
    drought_pct: float = 10.0,
    flood_pct: float = 90.0,
    transition_window_dekads: int = 6,
) -> dict:
    """Detect compound events via percentile-based soil moisture thresholds.

    Args:
        sm_dekadal: Dekadal soil moisture time series with DatetimeIndex.
        drought_pct: Percentile threshold for drought classification.
        flood_pct: Percentile threshold for flood classification.
        transition_window_dekads: Maximum dekads between drought exit and
            flood entry to classify as a compound transition.

    Returns:
        Dictionary with keys:
        - 'classification': pd.Series of per-timestep labels
            ('drought', 'normal', 'flood')
        - 'percentile_values': pd.Series of empirical percentile ranks (0-100)
        - 'transitions': list[dict] of detected CompoundTransition records
            with keys: method, region_id, drought_start, drought_end,
            flood_start, flood_end, transition_window_dekads, peak_severity
    """
```

### `detect_spi_transitions`

```python
def detect_spi_transitions(
    spi_series: pd.Series,
    drought_threshold: float = -1.0,
    wet_threshold: float = 1.0,
    transition_window_months: int = 6,
    method_name: str = "spi",
) -> list[dict]:
    """Detect drought-to-flood transitions from SPI/SPEI time series.

    Args:
        spi_series: Monthly SPI or SPEI time series with DatetimeIndex.
        drought_threshold: SPI value below which drought is flagged.
        wet_threshold: SPI value above which wet/flood is flagged.
        transition_window_months: Maximum months between drought exit and
            flood entry.
        method_name: Label for the detection method (e.g., 'spi_3', 'spei_6').

    Returns:
        List of CompoundTransition dicts with keys: method, drought_start,
        drought_end, flood_start, flood_end, peak_severity.
    """
```

### `compare_methods`

```python
def compare_methods(
    method_transitions: dict[str, list[dict]],
    events: list[dict],
    normal_years: dict[str, int],
) -> pd.DataFrame:
    """Compare detection performance of multiple methods against documented events.

    Args:
        method_transitions: Mapping of method_name -> list of CompoundTransition
            dicts. Must include at least: 'spi_3', 'percentile', 'velocity'.
        events: List of event catalog entries (from config/events.yaml).
        normal_years: Mapping of region_id -> normal comparison year for
            seasonal false positive computation.

    Returns:
        DataFrame with one row per (event_id, method) combination. Columns:
        - event_id: str
        - method: str
        - hit: bool (transition detected within reversal window)
        - false_alarm_count: int (transitions outside all event windows)
        - lead_time_dekads: float (dekads before agricultural impact, NaN if miss)
        - seasonal_false_positive_count: int (transitions during normal wet onset)
        - diagnostic_notes: str
    """
```

## Internal Helpers

### `_fit_gamma_spi`

```python
def _fit_gamma_spi(
    values: np.ndarray,
    min_nonzero: int = 10,
) -> tuple[float, float, float] | None:
    """Fit gamma distribution with zero-inflation for one calendar month.

    Returns (zero_prob, shape, scale) or None if fitting fails.
    """
```

### `_fit_fisk_spei`

```python
def _fit_fisk_spei(
    values: np.ndarray,
) -> tuple[float, float, float] | None:
    """Fit log-logistic (fisk) distribution for one calendar month.

    Returns (c, loc, scale) or None if fitting fails.
    """
```

### `_rolling_accumulation`

```python
def _rolling_accumulation(
    monthly_series: pd.Series,
    window: int,
) -> pd.Series:
    """Compute trailing N-month rolling sum."""
```

## Module-Level Constants

```python
__all__ = [
    "compute_spi",
    "compute_spei",
    "percentile_threshold_detection",
    "detect_spi_transitions",
    "compare_methods",
]
```
