# Contract: src/data_utils.py

**Module Purpose**: Data acquisition, temporal aggregation, spatial processing, and quality control for GLDAS soil moisture data.

---

## Function: authenticate_earthdata

```python
def authenticate_earthdata() -> bool:
    """
    Authenticate with NASA Earthdata using earthaccess library.

    Attempts authentication in order:
    1. Environment variables (EARTHDATA_USERNAME, EARTHDATA_PASSWORD)
    2. Existing .netrc credentials
    3. Interactive prompt (with persist=True)

    Returns:
        bool: True if authentication successful, False otherwise

    Raises:
        No exceptions raised; returns False on failure

    Side Effects:
        - May create/update ~/.netrc file
        - Prints status messages to stdout

    Example:
        >>> if authenticate_earthdata():
        ...     print("Ready to download")
    """
```

---

## Function: download_gldas_region

```python
def download_gldas_region(
    region_config: dict,
    date_range: tuple[str, str],
    output_dir: str | Path,
    variables: list[str] | None = None,
    resume: bool = True
) -> Path:
    """
    Download GLDAS-2.1 3-hourly data for a specific region and date range.

    Args:
        region_config: Dict with keys 'lat_min', 'lat_max', 'lon_min', 'lon_max', 'name'
        date_range: Tuple of (start_date, end_date) as ISO strings "YYYY-MM-DD"
        output_dir: Directory to save downloaded files
        variables: List of GLDAS variable names; default all 4 soil moisture layers
        resume: If True, skip already-downloaded files

    Returns:
        Path: Directory containing downloaded .nc4 files

    Raises:
        AuthenticationError: If NASA Earthdata authentication fails
        ValueError: If region_config missing required keys
        ConnectionError: If download fails after max retries

    Side Effects:
        - Creates output_dir if not exists
        - Writes .nc4 files to output_dir
        - Creates/updates download_progress.json for resumability

    Example:
        >>> region = {'name': 'east_africa', 'lat_min': -2, 'lat_max': 2,
        ...           'lon_min': 36, 'lon_max': 40}
        >>> path = download_gldas_region(region, ('2020-01-01', '2020-12-31'),
        ...                               './data/raw')
    """
```

---

## Function: aggregate_to_daily

```python
def aggregate_to_daily(
    ds: xr.Dataset,
    method: str = 'mean'
) -> xr.Dataset:
    """
    Aggregate 3-hourly GLDAS data to daily resolution.

    Args:
        ds: xarray Dataset with 3-hourly time dimension
        method: Aggregation method ('mean' or 'sum')

    Returns:
        xr.Dataset: Dataset with daily time dimension

    Raises:
        ValueError: If ds has no 'time' dimension

    Notes:
        - Time labels are set to midnight of each day
        - Preserves all variable attributes

    Example:
        >>> daily = aggregate_to_daily(ds_3hourly)
        >>> assert len(daily.time) == len(ds_3hourly.time) // 8
    """
```

---

## Function: aggregate_to_dekadal

```python
def aggregate_to_dekadal(
    ds: xr.Dataset,
    method: str = 'mean'
) -> xr.Dataset:
    """
    Aggregate daily data to dekadal (10-day) means following FEWS NET convention.

    Dekadal periods:
    - Dekad 1: Days 1-10 of month
    - Dekad 2: Days 11-20 of month
    - Dekad 3: Days 21-end of month (8-11 days)

    Args:
        ds: xarray Dataset with daily time dimension
        method: Aggregation method ('mean' only for soil moisture)

    Returns:
        xr.Dataset: Dataset with dekadal time dimension
            - Time labels are dekad midpoints (day 5, 15, 25/26)
            - New coordinate 'dekad' (1, 2, or 3) added

    Raises:
        ValueError: If ds time resolution is not daily

    Notes:
        - Incomplete dekads (< 5 days of data) are excluded
        - Time dimension renamed but preserves datetime type

    Example:
        >>> dekadal = aggregate_to_dekadal(daily_ds)
        >>> assert dekadal.time[0].dt.day.item() == 5  # First dekad midpoint
    """
```

---

## Function: compute_rootzone_sm

```python
def compute_rootzone_sm(
    ds: xr.Dataset,
    layers: list[str] = ['SoilMoi10_40cm_inst', 'SoilMoi40_100cm_inst']
) -> xr.DataArray:
    """
    Compute root-zone soil moisture as average of specified layers.

    Args:
        ds: xarray Dataset containing soil moisture layer variables
        layers: List of variable names to average (default: 10-100 cm)

    Returns:
        xr.DataArray: Root-zone soil moisture with same dimensions as input
            - name: 'rootzone_sm'
            - units: 'kg m-2'

    Raises:
        KeyError: If any layer variable not found in ds

    Example:
        >>> rootzone = compute_rootzone_sm(ds)
        >>> assert rootzone.name == 'rootzone_sm'
    """
```

---

## Function: compute_regional_mean

```python
def compute_regional_mean(
    da: xr.DataArray,
    weights: str | xr.DataArray = 'cosine'
) -> xr.DataArray:
    """
    Compute area-weighted spatial mean over lat/lon dimensions.

    Args:
        da: xarray DataArray with 'lat' and 'lon' dimensions
        weights: Either 'cosine' for cos(lat) weighting, or custom DataArray

    Returns:
        xr.DataArray: Time series of regional mean values
            - Dimensions: (time,) only
            - Attributes preserved from input

    Raises:
        ValueError: If da missing lat or lon dimension

    Notes:
        - NaN values in da are excluded from mean
        - If all values are NaN for a timestep, result is NaN

    Example:
        >>> mean_ts = compute_regional_mean(spatial_field, weights='cosine')
        >>> assert 'lat' not in mean_ts.dims
    """
```

---

## Function: detect_gaps

```python
def detect_gaps(
    da: xr.DataArray,
    expected_freq: str = '10D'
) -> list[dict]:
    """
    Detect temporal gaps in a time series.

    Args:
        da: xarray DataArray with 'time' dimension
        expected_freq: Expected time frequency (default: dekadal)

    Returns:
        list[dict]: List of gap records with keys:
            - 'start': datetime of gap start
            - 'end': datetime of gap end
            - 'n_missing': number of missing timesteps

    Example:
        >>> gaps = detect_gaps(dekadal_ts)
        >>> for gap in gaps:
        ...     print(f"Gap from {gap['start']} to {gap['end']}")
    """
```

---

## Function: interpolate_gaps

```python
def interpolate_gaps(
    da: xr.DataArray,
    max_gap: int = 2,
    method: str = 'linear'
) -> tuple[xr.DataArray, xr.DataArray]:
    """
    Fill temporal gaps using interpolation.

    Args:
        da: xarray DataArray with potential NaN gaps
        max_gap: Maximum number of consecutive NaN values to fill
        method: Interpolation method ('linear' or 'nearest')

    Returns:
        tuple[xr.DataArray, xr.DataArray]:
            - Filled DataArray
            - Boolean DataArray marking interpolated values (True = interpolated)

    Notes:
        - Gaps larger than max_gap are left as NaN
        - Edge gaps (at start/end of series) are not filled

    Example:
        >>> filled, flags = interpolate_gaps(gappy_ts, max_gap=2)
        >>> assert flags.sum() < len(flags) * 0.02  # < 2% interpolated
    """
```

---

## Function: validate_values

```python
def validate_values(
    da: xr.DataArray,
    valid_min: float = 0.0,
    valid_max: float = 500.0
) -> dict:
    """
    Validate that values fall within physically reasonable bounds.

    Args:
        da: xarray DataArray of soil moisture values
        valid_min: Minimum valid value (default: 0 kg/m²)
        valid_max: Maximum valid value (default: 500 kg/m²)

    Returns:
        dict: Validation report with keys:
            - 'n_total': Total number of values
            - 'n_valid': Values within bounds
            - 'n_below_min': Values below valid_min
            - 'n_above_max': Values above valid_max
            - 'n_nan': NaN values
            - 'passed': bool, True if all non-NaN values in bounds

    Example:
        >>> report = validate_values(rootzone_sm)
        >>> assert report['passed'], f"Found {report['n_above_max']} outliers"
    """
```

---

## Function: compute_spatial_completeness

```python
def compute_spatial_completeness(
    da: xr.DataArray
) -> float:
    """
    Compute fraction of valid (non-NaN) spatial cells.

    Args:
        da: xarray DataArray with lat/lon dimensions

    Returns:
        float: Fraction of non-NaN cells (0.0 to 1.0)

    Notes:
        - Computed over entire array (all times)
        - Returns 0.0 if array is entirely NaN

    Example:
        >>> completeness = compute_spatial_completeness(spatial_field)
        >>> assert completeness > 0.95, "Too many masked cells"
    """
```

---

## Function: generate_qc_report

```python
def generate_qc_report(
    ds: xr.Dataset,
    region_name: str,
    is_interpolated: xr.DataArray
) -> dict:
    """
    Generate comprehensive quality control report.

    Args:
        ds: Processed xarray Dataset
        region_name: Name of the region
        is_interpolated: Boolean array marking interpolated values

    Returns:
        dict: QC report matching QCReport entity schema

    Example:
        >>> report = generate_qc_report(ds, 'east_africa', flags)
        >>> if report['validation_status'] == 'FAIL':
        ...     print("QC failed:", report['warnings'])
    """
```

---

## Function: save_to_netcdf

```python
def save_to_netcdf(
    ds: xr.Dataset,
    output_path: str | Path,
    region_config: dict,
    processing_config: dict
) -> Path:
    """
    Save dataset to CF-compliant NetCDF file.

    Args:
        ds: xarray Dataset to save
        output_path: Output file path
        region_config: Region configuration dict (for metadata)
        processing_config: Processing parameters dict (for metadata)

    Returns:
        Path: Path to saved file

    Side Effects:
        - Creates parent directories if needed
        - Overwrites existing file

    Notes:
        - Adds CF-1.8 compliant global attributes
        - Sets encoding for compression
        - Adds processing history

    Example:
        >>> path = save_to_netcdf(ds, 'data/processed/region.nc',
        ...                        region_cfg, proc_cfg)
    """
```

---

## Function: load_region_config

```python
def load_region_config(
    config_path: str | Path
) -> dict[str, dict]:
    """
    Load region definitions from YAML configuration file.

    Args:
        config_path: Path to events.yaml or similar config file

    Returns:
        dict[str, dict]: Mapping of region_name -> region_config

    Raises:
        FileNotFoundError: If config_path does not exist
        ValueError: If config file has invalid structure

    Example:
        >>> regions = load_region_config('config/events.yaml')
        >>> for name, cfg in regions.items():
        ...     print(f"{name}: {cfg['lat_min']} to {cfg['lat_max']}")
    """
```

---

## Function: load_processing_config

```python
def load_processing_config(
    config_path: str | Path
) -> dict:
    """
    Load processing parameters from YAML configuration file.

    Args:
        config_path: Path to params.yaml

    Returns:
        dict: Processing configuration

    Raises:
        FileNotFoundError: If config_path does not exist

    Example:
        >>> config = load_processing_config('config/params.yaml')
        >>> print(config['data_acquisition']['date_start'])
    """
```
