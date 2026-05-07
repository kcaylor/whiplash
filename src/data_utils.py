"""Utilities for GLDAS data acquisition, processing, and quality control."""

from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

import numpy as np
import pandas as pd
import requests
import xarray as xr
import yaml

DEFAULT_SOIL_MOISTURE_VARIABLES = [
    "SoilMoi0_10cm_inst",
    "SoilMoi10_40cm_inst",
    "SoilMoi40_100cm_inst",
    "SoilMoi100_200cm_inst",
]

RETRY_BACKOFF_SECONDS = (30, 60, 120)
CHIRPS_V3_MONTHLY_BASE_URL = "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/netcdf/by_year"
CHIRPS_V3_FILE_TEMPLATE = "chirps-v3.0.{year}.monthly.nc"


def _load_yaml(config_path: str | Path) -> Any:
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Configuration file not found: {path}")
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    return data


def _require_region_keys(region_name: str, config: dict[str, Any]) -> None:
    required = {"lat_min", "lat_max", "lon_min", "lon_max"}
    missing = sorted(required.difference(config))
    if missing:
        joined = ", ".join(missing)
        raise ValueError(f"Region '{region_name}' is missing required keys: {joined}")


def _iter_bbox_queries(region_config: dict[str, Any]) -> list[tuple[float, float, float, float]]:
    lat_min = float(region_config["lat_min"])
    lat_max = float(region_config["lat_max"])
    lon_min = float(region_config["lon_min"])
    lon_max = float(region_config["lon_max"])

    if lon_min < 0 < lon_max:
        # Regions that straddle 0E can fail for some CMR backends when queried
        # as a single box; split into west/east windows.
        return [(-180.0, lat_min, lon_max, lat_max), (lon_min, lat_min, 180.0, lat_max)]
    return [(lon_min, lat_min, lon_max, lat_max)]


def _granule_id(granule: Any) -> str:
    if hasattr(granule, "meta"):
        meta = granule.meta
        if isinstance(meta, dict):
            for key in ("native-id", "concept-id", "producer_granule_id"):
                value = meta.get(key)
                if value:
                    return str(value)
    if hasattr(granule, "data_links"):
        try:
            links = granule.data_links()
            if links:
                return str(links[0]).split("/")[-1]
        except Exception:
            pass
    if isinstance(granule, dict):
        for key in ("id", "concept-id", "producer_granule_id"):
            value = granule.get(key)
            if value:
                return str(value)
    return repr(granule)


def _write_progress(progress_path: Path, completed: set[str]) -> None:
    payload = {
        "completed": sorted(completed),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    progress_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _midpoint_day(year: int, month: int, dekad: int) -> int:
    if dekad == 1:
        return 5
    if dekad == 2:
        return 15
    month_days = pd.Period(f"{year:04d}-{month:02d}").days_in_month
    return 26 if month_days == 31 else 25


def _expected_dekad_dates(start: pd.Timestamp, end: pd.Timestamp) -> list[pd.Timestamp]:
    month_cursor = pd.Timestamp(year=start.year, month=start.month, day=1)
    end_month = pd.Timestamp(year=end.year, month=end.month, day=1)
    expected: list[pd.Timestamp] = []

    while month_cursor <= end_month:
        year = month_cursor.year
        month = month_cursor.month
        for dekad in (1, 2, 3):
            candidate = pd.Timestamp(year=year, month=month, day=_midpoint_day(year, month, dekad))
            if start <= candidate <= end:
                expected.append(candidate)
        month_cursor = month_cursor + pd.offsets.MonthBegin(1)
    return expected


def _normalize_time_index(values: np.ndarray) -> pd.DatetimeIndex:
    return pd.DatetimeIndex(values).tz_localize(None)


def _netcdf_write_options() -> tuple[dict[str, Any], bool]:
    try:
        import netCDF4  # noqa: F401

        return {"engine": "netcdf4", "format": "NETCDF4"}, True
    except Exception:
        try:
            import h5netcdf  # noqa: F401

            return {"engine": "h5netcdf", "format": "NETCDF4"}, True
        except Exception:
            return {"engine": "scipy", "format": "NETCDF3_64BIT"}, False


def _download_file(url: str, destination: Path, timeout: int = 120) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = destination.with_suffix(destination.suffix + ".tmp")
    with requests.get(url, stream=True, timeout=timeout) as response:
        response.raise_for_status()
        with tmp_path.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    handle.write(chunk)
    tmp_path.replace(destination)
    return destination


def _select_precip_var(ds: xr.Dataset) -> str:
    candidate_names = (
        "precip",
        "precipitation",
        "chirps",
        "CHIRPS",
    )
    for name in candidate_names:
        if name in ds.data_vars:
            return name
    if len(ds.data_vars) == 1:
        return next(iter(ds.data_vars))
    raise KeyError("Unable to infer CHIRPS precipitation variable name.")


def authenticate_earthdata() -> bool:
    """Authenticate with NASA Earthdata using earthaccess.

    Returns:
        True when an Earthdata session is available, otherwise False.
    """
    try:
        import earthaccess
    except Exception as exc:
        print(f"earthaccess is unavailable: {exc}")
        return False

    try:
        is_authenticated = getattr(earthaccess, "is_authenticated", None)
        if callable(is_authenticated) and is_authenticated():
            print("Earthdata session already authenticated.")
            return True

        has_env_creds = bool(os.getenv("EARTHDATA_USERNAME")) and bool(os.getenv("EARTHDATA_PASSWORD"))
        if has_env_creds:
            earthaccess.login()
        else:
            earthaccess.login(persist=True)

        if callable(is_authenticated):
            return bool(is_authenticated())
        return True
    except Exception as exc:
        print(f"Earthdata authentication failed: {exc}")
        return False


def download_gldas_region(
    region_config: dict,
    date_range: tuple[str, str],
    output_dir: str | Path,
    variables: list[str] | None = None,
    resume: bool = True,
) -> Path:
    """Download GLDAS granules for a region and date range.

    Args:
        region_config: Region dictionary with geographic bounds and optional name.
        date_range: Inclusive start/end date strings (`YYYY-MM-DD`).
        output_dir: Destination directory for downloaded granules.
        variables: Optional variable filter list.
        resume: Skip previously completed granules when True.

    Returns:
        Directory containing downloaded `.nc4` files.

    Raises:
        ValueError: If required region fields are missing.
        ConnectionError: If authentication or download retries fail.
    """
    _require_region_keys(region_config.get("name", "region"), region_config)
    try:
        import earthaccess
    except Exception as exc:
        raise ConnectionError(f"earthaccess is required for downloading: {exc}") from exc

    if not authenticate_earthdata():
        raise ConnectionError("Unable to authenticate with NASA Earthdata.")

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    progress_path = output_path / "download_progress.json"

    completed: set[str] = set()
    if resume and progress_path.exists():
        try:
            payload = json.loads(progress_path.read_text(encoding="utf-8"))
            completed = set(payload.get("completed", []))
        except json.JSONDecodeError:
            completed = set()

    region_name = region_config.get("name", "region")
    temporal = tuple(date_range)
    variables = variables or DEFAULT_SOIL_MOISTURE_VARIABLES

    all_granules: dict[str, Any] = {}
    for bbox in _iter_bbox_queries(region_config):
        found = earthaccess.search_data(
            short_name="GLDAS_NOAH025_3H",
            version="2.1",
            temporal=temporal,
            bounding_box=bbox,
        )
        for granule in found:
            gid = _granule_id(granule)
            all_granules[gid] = granule

    pending = [(gid, granule) for gid, granule in sorted(all_granules.items()) if gid not in completed]
    if not pending:
        _write_progress(progress_path, completed)
        return output_path

    for idx, (gid, granule) in enumerate(pending, start=1):
        for attempt, wait_seconds in enumerate(RETRY_BACKOFF_SECONDS, start=1):
            try:
                earthaccess.download([granule], output_path)
                completed.add(gid)
                if idx % 10 == 0 or idx == len(pending):
                    _write_progress(progress_path, completed)
                break
            except Exception as exc:
                if attempt == len(RETRY_BACKOFF_SECONDS):
                    raise ConnectionError(
                        f"Failed to download granule '{gid}' for region '{region_name}' "
                        f"after {len(RETRY_BACKOFF_SECONDS)} attempts: {exc}"
                    ) from exc
                time.sleep(wait_seconds)

    _write_progress(progress_path, completed)

    if variables:
        _ = variables  # Reserved for downstream variable-level extraction.

    return output_path


def aggregate_to_daily(ds: xr.Dataset, method: str = "mean") -> xr.Dataset:
    """Aggregate 3-hourly GLDAS data to daily resolution.

    Args:
        ds: Input dataset containing a `time` dimension.
        method: Aggregation method (`mean` or `sum`).

    Returns:
        Dataset aggregated to daily timesteps.

    Raises:
        ValueError: If `time` is missing or method is unsupported.
    """
    if "time" not in ds.dims:
        raise ValueError("Input dataset must include a 'time' dimension.")
    if method not in {"mean", "sum"}:
        raise ValueError("method must be either 'mean' or 'sum'.")

    var_attrs = {name: dict(data_var.attrs) for name, data_var in ds.data_vars.items()}

    if method == "mean":
        daily = ds.resample(time="1D").mean(keep_attrs=True)
    else:
        daily = ds.resample(time="1D").sum(keep_attrs=True)

    for name, attrs in var_attrs.items():
        if name in daily:
            daily[name].attrs.update(attrs)
    return daily


def aggregate_to_dekadal(ds: xr.Dataset, method: str = "mean") -> xr.Dataset:
    """Aggregate daily data to FEWS NET dekadal means.

    Args:
        ds: Daily dataset with `time` dimension.
        method: Aggregation method (`mean` or `sum`).

    Returns:
        Dataset at dekadal resolution with midpoint `time` and `dekad` coordinate.

    Raises:
        ValueError: If frequency is not daily or method unsupported.
    """
    if "time" not in ds.dims:
        raise ValueError("Input dataset must include a 'time' dimension.")
    if method not in {"mean", "sum"}:
        raise ValueError("method must be either 'mean' or 'sum'.")

    time_index = _normalize_time_index(ds["time"].values)
    if len(time_index) >= 2:
        min_delta = np.diff(np.sort(time_index.values)).min()
        if min_delta < np.timedelta64(1, "D"):
            raise ValueError("Input dataset must be daily; found sub-daily resolution.")

    dekad_labels = []
    records = []
    for ts in time_index:
        if ts.day <= 10:
            dekad = 1
        elif ts.day <= 20:
            dekad = 2
        else:
            dekad = 3
        key = f"{ts.year:04d}-{ts.month:02d}-{dekad}"
        dekad_labels.append(key)
        records.append((key, ts.year, ts.month, dekad))

    label_da = xr.DataArray(
        np.array(dekad_labels, dtype=object),
        coords={"time": ds["time"]},
        dims=("time",),
        name="dekad_group",
    )

    if method == "mean":
        grouped = ds.groupby(label_da).mean("time", keep_attrs=True)
    else:
        grouped = ds.groupby(label_da).sum("time", keep_attrs=True)
    counts = label_da.groupby(label_da).count()

    valid_groups = [str(value) for value in counts["dekad_group"].values if int(counts.sel(dekad_group=value)) >= 5]
    if not valid_groups:
        empty = grouped.isel(dekad_group=slice(0, 0)).rename({"dekad_group": "time"})
        empty = empty.assign_coords(time=("time", np.array([], dtype="datetime64[ns]")))
        empty = empty.assign_coords(dekad=("time", np.array([], dtype=int)))
        return empty

    grouped = grouped.sel(dekad_group=valid_groups)

    record_df = (
        pd.DataFrame(records, columns=["group", "year", "month", "dekad"])
        .drop_duplicates("group")
        .set_index("group")
        .loc[valid_groups]
    )
    midpoint_times = [
        pd.Timestamp(year=row.year, month=row.month, day=_midpoint_day(int(row.year), int(row.month), int(row.dekad)))
        for row in record_df.itertuples()
    ]

    dekadal = grouped.rename({"dekad_group": "time"})
    dekadal = dekadal.assign_coords(time=("time", np.array(midpoint_times, dtype="datetime64[ns]")))
    dekadal = dekadal.assign_coords(dekad=("time", record_df["dekad"].astype(int).to_numpy()))
    return dekadal


def compute_rootzone_sm(
    ds: xr.Dataset,
    layers: list[str] = ["SoilMoi10_40cm_inst", "SoilMoi40_100cm_inst"],
) -> xr.DataArray:
    """Compute root-zone soil moisture from selected depth layers.

    Args:
        ds: Input dataset containing soil moisture variables.
        layers: Variables to average for root-zone moisture.

    Returns:
        DataArray named `rootzone_sm` with `kg m-2` units.

    Raises:
        KeyError: If any required layer is absent.
    """
    missing = [layer for layer in layers if layer not in ds.data_vars]
    if missing:
        raise KeyError(f"Missing required soil moisture layer(s): {', '.join(missing)}")

    rootzone = sum(ds[layer] for layer in layers) / float(len(layers))
    rootzone = rootzone.rename("rootzone_sm")
    rootzone.attrs.update(
        {
            "long_name": "Root-zone soil moisture (10-100 cm)",
            "units": "kg m-2",
        }
    )
    return rootzone


def compute_regional_mean(da: xr.DataArray, weights: str | xr.DataArray = "cosine") -> xr.DataArray:
    """Compute an area-weighted mean over latitude/longitude.

    Args:
        da: DataArray with `lat` and `lon` dimensions.
        weights: `cosine` for latitude weighting or custom weights DataArray.

    Returns:
        Time series DataArray containing weighted regional means.

    Raises:
        ValueError: If required dimensions are absent or weights value is invalid.
    """
    if "lat" not in da.dims or "lon" not in da.dims:
        raise ValueError("Input DataArray must include 'lat' and 'lon' dimensions.")

    if isinstance(weights, str):
        if weights != "cosine":
            raise ValueError("weights must be 'cosine' or an xarray.DataArray.")
        weight_da = xr.DataArray(
            np.cos(np.deg2rad(da["lat"])),
            coords={"lat": da["lat"]},
            dims=("lat",),
            name="lat_weights",
        )
    else:
        weight_da = weights

    mean_ts = da.weighted(weight_da).mean(dim=("lat", "lon"), skipna=True)
    mean_ts.attrs.update(da.attrs)
    mean_ts.name = f"{da.name}_mean" if da.name else "regional_mean"
    return mean_ts


def download_gldas_monthly_pet(
    region_config: dict,
    date_range: tuple[str, str],
    output_path: str | Path,
) -> Path:
    """Download and process GLDAS monthly PET into a regional mm/month series.

    Args:
        region_config: Region dictionary with lat/lon bounds.
        date_range: Inclusive start/end date strings (`YYYY-MM-DD`).
        output_path: Output NetCDF path for regional PET.

    Returns:
        Path to the written regional PET NetCDF.
    """
    _require_region_keys(region_config.get("name", "region"), region_config)
    try:
        import earthaccess
    except Exception as exc:
        raise ConnectionError(f"earthaccess is required for downloading: {exc}") from exc

    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists():
        return out_path

    if not authenticate_earthdata():
        raise ConnectionError("Unable to authenticate with NASA Earthdata.")

    temporal = tuple(date_range)
    all_granules: dict[str, Any] = {}
    for bbox in _iter_bbox_queries(region_config):
        found = earthaccess.search_data(
            short_name="GLDAS_NOAH025_M",
            version="2.1",
            temporal=temporal,
            bounding_box=bbox,
        )
        for granule in found:
            gid = _granule_id(granule)
            all_granules[gid] = granule

    if not all_granules:
        raise ValueError("No GLDAS monthly granules found for requested domain and period.")

    cache_dir = out_path.parent / "_gldas_pet_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)

    for gid, granule in sorted(all_granules.items()):
        for attempt, wait_seconds in enumerate(RETRY_BACKOFF_SECONDS, start=1):
            try:
                earthaccess.download([granule], cache_dir)
                break
            except Exception as exc:
                if attempt == len(RETRY_BACKOFF_SECONDS):
                    raise ConnectionError(f"Failed downloading GLDAS PET granule '{gid}': {exc}") from exc
                time.sleep(wait_seconds)

    files = sorted(cache_dir.glob("*.nc*"))
    if not files:
        raise ValueError("GLDAS PET download produced no NetCDF files.")

    pet_series: list[xr.DataArray] = []
    lat_min = float(region_config["lat_min"])
    lat_max = float(region_config["lat_max"])
    lon_min = float(region_config["lon_min"])
    lon_max = float(region_config["lon_max"])

    for file_path in files:
        ds = xr.open_dataset(file_path)
        try:
            pet_name = "PotEvap_tavg"
            if pet_name not in ds.data_vars:
                candidates = [name for name in ds.data_vars if "PotEvap" in name and "tavg" in name]
                if not candidates:
                    continue
                pet_name = candidates[0]

            lat_name = "lat" if "lat" in ds.coords else "latitude"
            lon_name = "lon" if "lon" in ds.coords else "longitude"
            if lat_name not in ds.coords or lon_name not in ds.coords:
                continue

            lat_values = ds[lat_name]
            lat_slice = (
                slice(lat_max, lat_min)
                if float(lat_values[0]) > float(lat_values[-1])
                else slice(lat_min, lat_max)
            )
            subset = ds[[pet_name]].sel({lat_name: lat_slice, lon_name: slice(lon_min, lon_max)})
            rename_map = {}
            if lat_name != "lat":
                rename_map[lat_name] = "lat"
            if lon_name != "lon":
                rename_map[lon_name] = "lon"
            if rename_map:
                subset = subset.rename(rename_map)

            pet_wm2 = subset[pet_name]
            pet_regional = compute_regional_mean(pet_wm2).load()

            time_index = pd.DatetimeIndex(pet_regional["time"].values).tz_localize(None)
            seconds = xr.DataArray(
                time_index.days_in_month.astype(float) * 86400.0,
                coords={"time": pet_regional["time"]},
                dims=("time",),
            )
            # W/m^2 * seconds -> J/m^2; divide latent heat (J/kg) and multiply by 1000 for mm.
            pet_mm = pet_regional * seconds / 2.45e6 * 1000.0
            pet_mm = pet_mm.rename("pet_mm_monthly")
            pet_mm.attrs.update(
                {
                    "long_name": "Potential evapotranspiration",
                    "units": "mm/month",
                    "source_variable": pet_name,
                }
            )
            pet_series.append(pet_mm)
        finally:
            ds.close()

    if not pet_series:
        raise ValueError("No PotEvap_tavg data were extracted from downloaded granules.")

    merged = xr.concat(pet_series, dim="time").sortby("time")
    merged = merged.groupby("time").mean("time", skipna=True)
    output_ds = xr.Dataset({"pet_mm_monthly": merged})
    output_ds.attrs.update(
        {
            "source": "GLDAS_NOAH025_M v2.1",
            "history": (
                f"{datetime.now(timezone.utc).isoformat()} - "
                f"Regional PET subset lat=[{lat_min}, {lat_max}] lon=[{lon_min}, {lon_max}]"
            ),
        }
    )

    netcdf_opts, supports_compression = _netcdf_write_options()
    encoding: dict[str, dict[str, Any]] = {"pet_mm_monthly": {"dtype": "float32"}}
    if supports_compression:
        encoding["pet_mm_monthly"].update({"zlib": True, "complevel": 4})
    output_ds.to_netcdf(out_path, encoding=encoding, **netcdf_opts)
    return out_path


def download_chirps_monthly(
    lat_min: float,
    lat_max: float,
    lon_min: float,
    lon_max: float,
    start_year: int,
    end_year: int,
    output_path: str | Path,
    base_url: str = CHIRPS_V3_MONTHLY_BASE_URL,
    timeout: int = 120,
    overwrite: bool = False,
    keep_yearly_files: bool = False,
) -> Path:
    """Download CHIRPS monthly precipitation and save a regional subset to NetCDF.

    Args:
        lat_min: Southern latitude bound.
        lat_max: Northern latitude bound.
        lon_min: Western longitude bound.
        lon_max: Eastern longitude bound.
        start_year: First calendar year to include.
        end_year: Last calendar year to include.
        output_path: NetCDF path for the merged regional monthly dataset.
        base_url: CHIRPS by-year NetCDF base URL.
        timeout: Per-request timeout in seconds.
        overwrite: Overwrite the output dataset when it already exists.
        keep_yearly_files: Preserve downloaded by-year files for reuse.

    Returns:
        Path to the written regional CHIRPS NetCDF.
    """
    if end_year < start_year:
        raise ValueError("end_year must be greater than or equal to start_year.")
    if lat_max <= lat_min:
        raise ValueError("lat_max must be greater than lat_min.")
    if lon_max <= lon_min:
        raise ValueError("lon_max must be greater than lon_min.")

    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists() and not overwrite:
        return out_path

    yearly_cache_dir = out_path.parent / "_yearly_cache"
    yearly_cache_dir.mkdir(parents=True, exist_ok=True)

    subset_frames: list[xr.Dataset] = []
    for year in range(int(start_year), int(end_year) + 1):
        filename = CHIRPS_V3_FILE_TEMPLATE.format(year=year)
        url = f"{base_url}/{filename}"
        cached_file = yearly_cache_dir / filename
        if not cached_file.exists():
            print(f"Downloading CHIRPS monthly file for {year}...")
            _download_file(url, cached_file, timeout=timeout)
        else:
            print(f"Using cached CHIRPS monthly file for {year}.")

        ds_year = xr.open_dataset(cached_file)
        try:
            precip_name = _select_precip_var(ds_year)
            lat_name = "lat" if "lat" in ds_year.coords else "latitude"
            lon_name = "lon" if "lon" in ds_year.coords else "longitude"
            if lat_name not in ds_year.coords or lon_name not in ds_year.coords:
                raise ValueError(f"CHIRPS file {cached_file} is missing latitude/longitude coordinates.")

            lat_values = ds_year[lat_name]
            lat_slice = (
                slice(float(lat_max), float(lat_min))
                if float(lat_values[0]) > float(lat_values[-1])
                else slice(float(lat_min), float(lat_max))
            )
            subset = ds_year[[precip_name]].sel({lat_name: lat_slice, lon_name: slice(float(lon_min), float(lon_max))})
            rename_coords: dict[str, str] = {}
            if lat_name != "lat":
                rename_coords[lat_name] = "lat"
            if lon_name != "lon":
                rename_coords[lon_name] = "lon"
            if rename_coords:
                subset = subset.rename(rename_coords)
            if "time" not in subset.coords:
                raise ValueError(f"CHIRPS file {cached_file} is missing 'time' coordinate.")
            subset = subset.load()
            if precip_name != "precip":
                subset = subset.rename({precip_name: "precip"})
            subset_frames.append(subset)
            print(f"Extracted regional subset for {year}.")
        finally:
            ds_year.close()
            if not keep_yearly_files and cached_file.exists():
                cached_file.unlink()

    if not subset_frames:
        raise ValueError("No CHIRPS data was loaded for the requested range.")

    merged = xr.concat(subset_frames, dim="time").sortby("time")
    merged.attrs.update(
        {
            "source": "CHIRPS v3.0 monthly",
            "source_url": base_url,
            "history": (
                f"{datetime.now(timezone.utc).isoformat()} - "
                f"Subset lat=[{lat_min}, {lat_max}] lon=[{lon_min}, {lon_max}]"
            ),
        }
    )
    merged["precip"].attrs.setdefault("units", "mm/month")
    merged["precip"].attrs.setdefault("long_name", "CHIRPS monthly precipitation")

    netcdf_opts, supports_compression = _netcdf_write_options()
    encoding: dict[str, dict[str, Any]] = (
        {"precip": {"zlib": True, "complevel": 4, "dtype": "float32"}}
        if supports_compression
        else {"precip": {"dtype": "float32"}}
    )
    merged.to_netcdf(out_path, encoding=encoding, **netcdf_opts)
    return out_path


def compute_precipitation_anomaly(
    data: xr.Dataset | xr.DataArray,
    variable: str | None = None,
    climatology_years: tuple[int, int] = (1991, 2020),
) -> xr.DataArray:
    """Compute monthly precipitation anomalies relative to a climatology baseline.

    Args:
        data: Dataset/DataArray with `time` and precipitation values.
        variable: Optional variable name when `data` is a Dataset.
        climatology_years: Inclusive baseline years.

    Returns:
        DataArray of monthly anomalies (`precip_anomaly`).
    """
    if isinstance(data, xr.Dataset):
        var_name = variable or _select_precip_var(data)
        da = data[var_name]
    else:
        da = data

    if "time" not in da.coords:
        raise ValueError("Input precipitation data must include a 'time' coordinate.")

    clim_start, clim_end = climatology_years
    climatology_period = da.sel(time=slice(f"{clim_start}-01-01", f"{clim_end}-12-31"))
    if climatology_period.sizes.get("time", 0) == 0:
        climatology_period = da

    monthly_climatology = climatology_period.groupby("time.month").mean("time", skipna=True)
    anomaly = da.groupby("time.month") - monthly_climatology
    anomaly = anomaly.rename("precip_anomaly")
    anomaly.attrs.update(
        {
            "long_name": f"Monthly precipitation anomaly ({clim_start}-{clim_end} baseline)",
            "units": da.attrs.get("units", "mm/month"),
            "climatology_years": f"{clim_start}-{clim_end}",
        }
    )
    return anomaly


def extract_regional_timeseries(
    data: xr.Dataset | xr.DataArray,
    variable: str | None = None,
    weights: str | xr.DataArray = "cosine",
) -> xr.DataArray:
    """Extract area-weighted regional precipitation series from gridded data.

    Args:
        data: Dataset/DataArray containing `lat` and `lon`.
        variable: Optional variable name when `data` is a Dataset.
        weights: Weighting method (`cosine`) or explicit weights DataArray.

    Returns:
        Weighted regional mean time series.
    """
    if isinstance(data, xr.Dataset):
        var_name = variable or _select_precip_var(data)
        da = data[var_name]
    else:
        da = data

    regional = compute_regional_mean(da, weights=weights)
    regional.name = "regional_precipitation"
    regional.attrs.update(da.attrs)
    return regional


def detect_gaps(da: xr.DataArray, expected_freq: str = "10D") -> list[dict]:
    """Detect temporal gaps in a time series.

    Args:
        da: DataArray with `time` coordinate.
        expected_freq: Expected cadence (`10D` uses dekadal midpoint logic).

    Returns:
        List of gap dictionaries with start/end timestamps and missing count.
    """
    if "time" not in da.coords:
        raise ValueError("Input DataArray must include a 'time' coordinate.")
    time_index = _normalize_time_index(da["time"].values).sort_values()
    if len(time_index) < 2:
        return []

    if expected_freq == "10D":
        expected = _expected_dekad_dates(time_index[0], time_index[-1])
        expected_index = pd.DatetimeIndex(expected)
    else:
        expected_index = pd.date_range(start=time_index[0], end=time_index[-1], freq=expected_freq)

    actual_set = set(time_index.to_list())
    missing = [ts for ts in expected_index if ts not in actual_set]
    if not missing:
        return []

    expected_position = {ts: idx for idx, ts in enumerate(expected_index)}
    gaps: list[dict] = []
    group_start = missing[0]
    previous = missing[0]

    for current in missing[1:]:
        if expected_position[current] == expected_position[previous] + 1:
            previous = current
            continue
        gaps.append({"start": group_start.to_pydatetime(), "end": previous.to_pydatetime(), "n_missing": 1})
        group_start = current
        previous = current

    gaps.append({"start": group_start.to_pydatetime(), "end": previous.to_pydatetime(), "n_missing": 1})

    # Replace placeholder n_missing with true contiguous lengths.
    for gap in gaps:
        start_idx = expected_position[pd.Timestamp(gap["start"])]
        end_idx = expected_position[pd.Timestamp(gap["end"])]
        gap["n_missing"] = (end_idx - start_idx) + 1
    return gaps


def interpolate_gaps(
    da: xr.DataArray,
    max_gap: int = 2,
    method: str = "linear",
) -> tuple[xr.DataArray, xr.DataArray]:
    """Interpolate short temporal gaps in a time series.

    Args:
        da: Input DataArray with possible NaN values over `time`.
        max_gap: Maximum consecutive missing timesteps to fill.
        method: Interpolation method passed to xarray (`linear`/`nearest`).

    Returns:
        Tuple of `(filled_data, interpolation_flags)`.
    """
    if "time" not in da.dims:
        raise ValueError("Input DataArray must include a 'time' dimension.")

    original_missing = da.isnull()
    filled = da.interpolate_na(dim="time", method=method, limit=max_gap)
    interpolated = (original_missing & filled.notnull()).astype(bool).rename("is_interpolated")
    return filled, interpolated


def validate_values(
    da: xr.DataArray,
    valid_min: float = 0.0,
    valid_max: float = 500.0,
) -> dict:
    """Validate values against physical bounds.

    Args:
        da: Input DataArray.
        valid_min: Minimum valid value.
        valid_max: Maximum valid value.

    Returns:
        Dictionary containing validation metrics and pass/fail flag.
    """
    n_total = int(da.size)
    n_nan = int(da.isnull().sum().item())
    n_below_min = int((da < valid_min).sum().item())
    n_above_max = int((da > valid_max).sum().item())
    n_valid = n_total - n_nan - n_below_min - n_above_max
    return {
        "n_total": n_total,
        "n_valid": n_valid,
        "n_below_min": n_below_min,
        "n_above_max": n_above_max,
        "n_nan": n_nan,
        "passed": n_below_min == 0 and n_above_max == 0,
    }


def compute_spatial_completeness(da: xr.DataArray) -> float:
    """Compute the fraction of non-NaN cells over the entire array.

    Args:
        da: Spatial DataArray.

    Returns:
        Fraction of valid cells in the interval `[0.0, 1.0]`.
    """
    if da.size == 0:
        return 0.0
    valid_cells = int(da.notnull().sum().item())
    return valid_cells / float(da.size)


def generate_qc_report(ds: xr.Dataset, region_name: str, is_interpolated: xr.DataArray) -> dict:
    """Generate quality control metrics for a processed region dataset.

    Args:
        ds: Processed dataset.
        region_name: Region identifier.
        is_interpolated: Boolean flags indicating interpolated timesteps.

    Returns:
        Dictionary matching the QC report schema.
    """
    if "rootzone_sm_mean" in ds:
        series = ds["rootzone_sm_mean"]
    elif "rootzone_sm" in ds and {"lat", "lon"}.issubset(ds["rootzone_sm"].dims):
        series = compute_regional_mean(ds["rootzone_sm"])
    else:
        first_var = next(iter(ds.data_vars))
        series = ds[first_var]

    gaps = detect_gaps(series)
    value_check = validate_values(series)

    min_val = float(series.min(skipna=True).item()) if series.size else float("nan")
    max_val = float(series.max(skipna=True).item()) if series.size else float("nan")
    mean_val = float(series.mean(skipna=True).item()) if series.size else float("nan")
    std_val = float(series.std(skipna=True).item()) if series.size else float("nan")

    if "rootzone_sm" in ds:
        spatial_completeness = compute_spatial_completeness(ds["rootzone_sm"])
    else:
        spatial_completeness = compute_spatial_completeness(series)

    n_interpolated = int(is_interpolated.sum().item()) if is_interpolated.size else 0
    n_dekads = int(series.sizes.get("time", series.size))
    interpolation_fraction = (n_interpolated / n_dekads) if n_dekads else 0.0

    warnings: list[str] = []
    if not value_check["passed"]:
        warnings.append("Detected values outside physical bounds (0-500 kg/m2).")
    if spatial_completeness < 0.80:
        warnings.append("Spatial completeness below 80%.")
    elif spatial_completeness < 0.95:
        warnings.append("Spatial completeness below 95%.")
    if interpolation_fraction > 0.02:
        warnings.append("More than 2% of dekads were interpolated.")
    elif n_interpolated > 0:
        warnings.append("One or more dekads were interpolated.")
    if gaps:
        warnings.append(f"Detected {len(gaps)} temporal gap block(s).")

    if (
        (not value_check["passed"])
        or spatial_completeness < 0.80
        or interpolation_fraction > 0.02
    ):
        status = "FAIL"
    elif n_interpolated > 0 or spatial_completeness < 0.95:
        status = "WARN"
    else:
        status = "PASS"

    time_index = _normalize_time_index(series["time"].values) if "time" in series.coords else pd.DatetimeIndex([])
    start_date = time_index.min().date().isoformat() if len(time_index) else None
    end_date = time_index.max().date().isoformat() if len(time_index) else None

    interpolated_dates: list[str] = []
    if "time" in is_interpolated.coords:
        flagged = is_interpolated.where(is_interpolated, drop=True)
        interpolated_dates = [pd.Timestamp(value).date().isoformat() for value in flagged["time"].values]

    return {
        "region_name": region_name,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "temporal_coverage": {
            "start_date": start_date,
            "end_date": end_date,
            "n_dekads": n_dekads,
            "n_gaps": int(sum(gap["n_missing"] for gap in gaps)),
        },
        "value_statistics": {
            "min": min_val,
            "max": max_val,
            "mean": mean_val,
            "std": std_val,
            "n_outliers": int(value_check["n_below_min"] + value_check["n_above_max"]),
        },
        "spatial_completeness": float(spatial_completeness),
        "interpolation_summary": {
            "n_interpolated": n_interpolated,
            "dates": interpolated_dates,
        },
        "validation_status": status,
        "warnings": warnings,
    }


def save_to_netcdf(
    ds: xr.Dataset,
    output_path: str | Path,
    region_config: dict,
    processing_config: dict,
) -> Path:
    """Save a dataset to CF-1.8 compliant NetCDF-4 output.

    Args:
        ds: Dataset to serialize.
        output_path: Destination file path.
        region_config: Region metadata dictionary.
        processing_config: Processing configuration dictionary.

    Returns:
        Path to the written NetCDF file.
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    ds_to_save = ds.copy()
    history_entry = f"{datetime.now(timezone.utc).isoformat()} - Saved by whiplash.save_to_netcdf"
    old_history = ds_to_save.attrs.get("history", "")
    ds_to_save.attrs.update(
        {
            "source": "GLDAS-2.1 Noah Land Surface Model",
            "institution": "NASA GES DISC",
            "Conventions": "CF-1.8",
            "region_name": region_config.get("name", "unknown"),
            "processing_config": json.dumps(processing_config, sort_keys=True),
            "history": f"{old_history}\n{history_entry}".strip(),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
    )

    for var_name, data_array in ds_to_save.data_vars.items():
        if "units" not in data_array.attrs:
            data_array.attrs["units"] = "kg m-2"

    encoding: dict[str, dict[str, Any]] = {}
    netcdf_opts, supports_compression = _netcdf_write_options()
    for var_name, data_array in ds_to_save.data_vars.items():
        if np.issubdtype(data_array.dtype, np.floating):
            if supports_compression:
                encoding[var_name] = {"zlib": True, "complevel": 4, "dtype": "float32"}
            else:
                encoding[var_name] = {"dtype": "float32"}
        else:
            if supports_compression:
                encoding[var_name] = {"zlib": True, "complevel": 4}

    ds_to_save.to_netcdf(path, encoding=encoding, **netcdf_opts)
    return path


def load_region_config(config_path: str | Path) -> dict[str, dict]:
    """Load and validate region definitions from YAML.

    Args:
        config_path: Path to events configuration file.

    Returns:
        Mapping of region names to region config dictionaries.

    Raises:
        ValueError: If configuration structure or bounds are invalid.
    """
    payload = _load_yaml(config_path)
    if not isinstance(payload, dict) or not payload:
        raise ValueError("Region config must be a non-empty mapping.")

    regions: dict[str, dict] = {}

    # New catalog schema: {"metadata": ..., "events": [{id, region, ...}, ...]}
    if isinstance(payload.get("events"), list):
        for event in payload["events"]:
            if not isinstance(event, dict):
                raise ValueError("Each event in catalog schema must be a mapping.")
            event_id = str(event.get("id", "")).strip()
            if not event_id:
                raise ValueError("Each event must include a non-empty 'id'.")

            region_config = event.get("region")
            if not isinstance(region_config, dict):
                raise ValueError(f"Event '{event_id}' is missing a valid 'region' mapping.")

            _require_region_keys(event_id, region_config)
            lat_min = float(region_config["lat_min"])
            lat_max = float(region_config["lat_max"])
            lon_min = float(region_config["lon_min"])
            lon_max = float(region_config["lon_max"])

            if lat_max <= lat_min:
                raise ValueError(f"Region '{event_id}' has invalid latitude bounds.")
            if lon_max == lon_min:
                raise ValueError(f"Region '{event_id}' has zero-width longitude bounds.")
            if not (-90.0 <= lat_min <= 90.0 and -90.0 <= lat_max <= 90.0):
                raise ValueError(f"Region '{event_id}' latitude must be within [-90, 90].")
            if not (-180.0 <= lon_min <= 180.0 and -180.0 <= lon_max <= 180.0):
                raise ValueError(f"Region '{event_id}' longitude must be within [-180, 180].")

            region_data = dict(region_config)
            region_data["name"] = event_id
            region_data["event_name"] = event.get("name", event_id)
            regions[event_id] = region_data
        return regions

    # Legacy schema: top-level region mapping.
    for region_name, region_config in payload.items():
        if not isinstance(region_config, dict):
            raise ValueError(f"Region '{region_name}' must map to a dictionary.")
        if region_name == "metadata":
            continue
        _require_region_keys(region_name, region_config)

        lat_min = float(region_config["lat_min"])
        lat_max = float(region_config["lat_max"])
        lon_min = float(region_config["lon_min"])
        lon_max = float(region_config["lon_max"])

        if lat_max <= lat_min:
            raise ValueError(f"Region '{region_name}' has invalid latitude bounds.")
        if lon_max == lon_min:
            raise ValueError(f"Region '{region_name}' has zero-width longitude bounds.")
        if not (-90.0 <= lat_min <= 90.0 and -90.0 <= lat_max <= 90.0):
            raise ValueError(f"Region '{region_name}' latitude must be within [-90, 90].")
        if not (-180.0 <= lon_min <= 180.0 and -180.0 <= lon_max <= 180.0):
            raise ValueError(f"Region '{region_name}' longitude must be within [-180, 180].")

        region_data = dict(region_config)
        region_data["name"] = region_name
        regions[region_name] = region_data
    return regions


def load_processing_config(config_path: str | Path) -> dict:
    """Load pipeline processing configuration from YAML.

    Args:
        config_path: Path to processing parameter config file.

    Returns:
        Dictionary of processing parameters.
    """
    payload = _load_yaml(config_path)
    if payload is None:
        return {}
    if not isinstance(payload, dict):
        raise ValueError("Processing config must be a mapping.")
    return payload


def combine_regional_datasets(
    input_files: Sequence[str | Path],
    output_path: str | Path = "data/processed/all_regions_timeseries.nc",
) -> Path:
    """Combine per-region processed datasets into a single regional cube.

    Args:
        input_files: Paths to region NetCDF files.
        output_path: Target path for combined NetCDF output.

    Returns:
        Path to the combined file.

    Raises:
        ValueError: If no valid input files are provided or time axes differ.
    """
    if not input_files:
        raise ValueError("At least one input dataset is required.")

    prepared: list[xr.Dataset] = []
    expected_time: np.ndarray | None = None
    region_names: list[str] = []

    for file_path in input_files:
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Missing regional dataset: {path}")

        ds = xr.open_dataset(path)
        try:
            region_name = str(ds.attrs.get("region_name") or path.stem.replace("_dekadal_sm", ""))
            if "time" not in ds.coords:
                raise ValueError(f"Dataset {path} is missing 'time' coordinate.")

            current_time = ds["time"].values
            if expected_time is None:
                expected_time = current_time
            elif len(current_time) != len(expected_time) or not np.array_equal(current_time, expected_time):
                raise ValueError(f"Dataset {path} has a time axis that does not match other regions.")

            time_vars = [
                name
                for name, da in ds.data_vars.items()
                if da.dims == ("time",)
            ]
            if not time_vars:
                raise ValueError(f"Dataset {path} has no 1D time-series variables to merge.")

            subset = ds[time_vars].expand_dims(region=[region_name])
            prepared.append(subset)
            region_names.append(region_name)
        finally:
            ds.close()

    combined = xr.concat(prepared, dim="region")
    combined.attrs.update(
        {
            "Conventions": "CF-1.8",
            "title": "Combined regional dekadal soil moisture time series",
            "history": f"{datetime.now(timezone.utc).isoformat()} - Combined regional outputs",
            "region_count": len(region_names),
            "regions": ",".join(region_names),
        }
    )

    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    netcdf_opts, supports_compression = _netcdf_write_options()
    encoding: dict[str, dict[str, Any]] = {
        name: (
            {"zlib": True, "complevel": 4, "dtype": "float32"}
            if supports_compression
            else {"dtype": "float32"}
        )
        for name, da in combined.data_vars.items()
        if np.issubdtype(da.dtype, np.floating)
    }
    combined.to_netcdf(out_path, encoding=encoding, **netcdf_opts)
    return out_path


# ---------------------------------------------------------------------------
# Point-scale embedding recovery (Feature 007)
# ---------------------------------------------------------------------------

_GLDAS_LAT_START = -59.875
_GLDAS_LON_START = -179.875
_GLDAS_STEP = 0.25
_GLDAS_OPENDAP_BASE = (
    "https://hydro1.gesdisc.eosdis.nasa.gov/opendap/GLDAS/GLDAS_NOAH025_3H.2.1"
)


def _gldas_lat_idx(lat: float) -> int:
    return int(round((float(lat) - _GLDAS_LAT_START) / _GLDAS_STEP))


def _gldas_lon_idx(lon: float) -> int:
    return int(round((float(lon) - _GLDAS_LON_START) / _GLDAS_STEP))


def _snap_to_gldas_grid(lat: float, lon: float) -> tuple[float, float]:
    """Snap an arbitrary (lat, lon) to the nearest GLDAS 0.25 degree centroid."""
    lat_snap = round((float(lat) + 89.875) / 0.25) * 0.25 - 89.875
    lon_snap = round((float(lon) + 179.875) / 0.25) * 0.25 - 179.875
    return round(lat_snap, 3), round(lon_snap, 3)


def _neighborhood_coords(center_lat: float, center_lon: float, scale: str) -> list[tuple[float, float]]:
    """Return list of (lat, lon) centroids for a (scale x scale) neighborhood."""
    size = {"single": 1, "3x3": 3, "5x5": 5}.get(scale)
    if size is None:
        raise ValueError(f"Unsupported cluster scale: {scale!r}")
    offsets = [0.25 * (i - size // 2) for i in range(size)]
    lat_c, lon_c = _snap_to_gldas_grid(center_lat, center_lon)
    coords: list[tuple[float, float]] = []
    for dlat in offsets:
        for dlon in offsets:
            coords.append((round(lat_c + dlat, 3), round(lon_c + dlon, 3)))
    return coords


def _opendap_granule_url(dt: datetime) -> str:
    doy = dt.timetuple().tm_yday
    return (
        f"{_GLDAS_OPENDAP_BASE}/{dt.year}/{doy:03d}/"
        f"GLDAS_NOAH025_3H.A{dt.strftime('%Y%m%d')}.{dt.strftime('%H%M')}.021.nc4"
    )


def _parse_opendap_ascii(text: str) -> dict[str, np.ndarray]:
    """Parse an OPeNDAP .ascii response into variable arrays.

    The GES DISC OPeNDAP ASCII format for a 3-D variable slice looks like::

        VarName.lon, 36.125, 36.375, ...
        VarName.VarName[VarName.time=T][VarName.lat=L], v1, v2, ...
        VarName.VarName[VarName.time=T][VarName.lat=L], v1, v2, ...

    Each ``VarName.VarName[...][...], ...`` line is one lat row of data.

    Returns a dict mapping variable names to 2-D numpy arrays (lat × lon).
    """
    result: dict[str, np.ndarray] = {}
    current_var: str | None = None
    rows: list[list[float]] = []

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("Dataset:"):
            continue

        # Coordinate header: "VarName.lon, ..." — skip (we reconstruct coords).
        if ".lon," in line or ".lat," in line or ".time," in line:
            # But extract the variable name as context.
            token = line.split(".")[0]
            if token and token != current_var:
                if current_var is not None and rows:
                    result[current_var] = np.array(rows, dtype="float32")
                current_var = token
                rows = []
            continue

        # Data row: "VarName.VarName[...][...], val1, val2, ..."
        if "[" in line and "]," in line:
            idx = line.index("],") + 2
            vals_str = line[idx:]
            try:
                vals = [float(v.strip()) for v in vals_str.split(",") if v.strip()]
                if vals:
                    rows.append(vals)
            except ValueError:
                pass
            continue

    if current_var is not None and rows:
        result[current_var] = np.array(rows, dtype="float32")
    return result


def download_gldas_3hourly_opendap(
    cells: Sequence[Any],
    start_date: str,
    end_date: str,
    raw_dir: str | Path,
    variables: list[str] | None = None,
    max_workers: int = 10,
    max_retries: int = 3,
) -> dict[str, Path]:
    """Download GLDAS-2.1 3-hourly data via OPeNDAP point extraction.

    Instead of downloading full global granules (~5 MB each), this function
    queries the GES DISC OPeNDAP server with spatial constraints, transferring
    only the bounding-box slice that covers the requested cells (~7 KB per
    granule). With 10 concurrent workers, throughput is approximately
    10 minutes per year of data.

    Requires NASA Earthdata credentials in ``~/.netrc`` with an entry for
    ``urs.earthdata.nasa.gov`` and GES DISC data access authorization.

    Returns mapping ``cell_id -> Path`` to per-cell 3-hourly NetCDFs.
    """
    import netrc as _netrc
    from concurrent.futures import ThreadPoolExecutor, as_completed
    from datetime import timedelta

    raw_dir = Path(raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    variables = variables or ["SoilMoi10_40cm_inst", "SoilMoi40_100cm_inst"]

    cell_list = list(cells)
    anchor_lookup = {
        getattr(c, "cell_id"): (_snap_to_gldas_grid(float(getattr(c, "lat")), float(getattr(c, "lon"))))
        for c in cell_list
    }
    per_cell_paths: dict[str, Path] = {
        cid: raw_dir / f"{cid}_3hourly.nc" for cid in anchor_lookup
    }

    # Idempotency: skip if all per-cell NetCDFs exist and span the requested range.
    start_ts = pd.Timestamp(start_date)
    end_ts = pd.Timestamp(end_date)
    all_done = True
    for cid, path in per_cell_paths.items():
        if not path.exists():
            all_done = False
            break
        try:
            with xr.open_dataset(path) as ds_existing:
                tvals = pd.DatetimeIndex(ds_existing["time"].values)
                if tvals.min() > start_ts or tvals.max() < end_ts:
                    all_done = False
                    break
        except Exception:
            all_done = False
            break
    if all_done:
        print(f"All {len(per_cell_paths)} per-cell NetCDFs already span {start_date}–{end_date}; skipping download.")
        return per_cell_paths

    # Earthdata credentials from ~/.netrc.
    try:
        nr = _netrc.netrc()
        ea_user, _, ea_pwd = nr.authenticators("urs.earthdata.nasa.gov")
    except Exception as exc:
        raise ConnectionError(
            "NASA Earthdata credentials not found in ~/.netrc. "
            "Run: python -c \"import earthaccess; earthaccess.login(persist=True)\""
        ) from exc

    # Compute bounding-box grid indices across all cells.
    all_lats = [v[0] for v in anchor_lookup.values()]
    all_lons = [v[1] for v in anchor_lookup.values()]
    lat_lo = _gldas_lat_idx(min(all_lats))
    lat_hi = _gldas_lat_idx(max(all_lats))
    lon_lo = _gldas_lon_idx(min(all_lons))
    lon_hi = _gldas_lon_idx(max(all_lons))
    constraint = ",".join(
        f"{v}[0:1:0][{lat_lo}:{lat_hi}][{lon_lo}:{lon_hi}]" for v in variables
    )

    # Build the grid coordinates for the bbox slice.
    bbox_lats = np.array(
        [_GLDAS_LAT_START + i * _GLDAS_STEP for i in range(lat_lo, lat_hi + 1)]
    )
    bbox_lons = np.array(
        [_GLDAS_LON_START + i * _GLDAS_STEP for i in range(lon_lo, lon_hi + 1)]
    )

    # Map each cell_id to its (lat_idx, lon_idx) within the bbox slice.
    cell_bbox_idx: dict[str, tuple[int, int]] = {}
    for cid, (clat, clon) in anchor_lookup.items():
        li = int(np.argmin(np.abs(bbox_lats - clat)))
        lo = int(np.argmin(np.abs(bbox_lons - clon)))
        cell_bbox_idx[cid] = (li, lo)

    # Generate all 3-hourly timestamps.
    timestamps = pd.date_range(start_date, end_date, freq="3h")
    urls = [(ts.to_pydatetime(), _opendap_granule_url(ts.to_pydatetime())) for ts in timestamps]
    n_total = len(urls)
    print(f"Fetching {n_total} granules via OPeNDAP ({lat_hi-lat_lo+1}×{lon_hi-lon_lo+1} bbox)…")

    # Accumulate per-cell data.
    cell_times: dict[str, list] = {cid: [] for cid in anchor_lookup}
    cell_values: dict[str, dict[str, list]] = {
        cid: {v: [] for v in variables} for cid in anchor_lookup
    }

    def _fetch_one(ts_url: tuple) -> tuple | None:
        ts, url = ts_url
        s = requests.Session()
        s.auth = (ea_user, ea_pwd)
        for attempt in range(int(max_retries)):
            try:
                r = s.get(f"{url}.ascii?{constraint}", allow_redirects=True, timeout=60)
                if r.status_code == 200:
                    parsed = _parse_opendap_ascii(r.text)
                    return (ts, parsed)
                if r.status_code in (429, 503):
                    time.sleep(1 + attempt)
            except Exception:
                time.sleep(1)
        return None

    completed = 0
    with ThreadPoolExecutor(max_workers=int(max_workers)) as pool:
        futures = {pool.submit(_fetch_one, u): u for u in urls}
        for fut in as_completed(futures):
            result = fut.result()
            completed += 1
            if completed % 500 == 0 or completed == n_total:
                print(f"  {completed}/{n_total} granules processed…")
            if result is None:
                continue
            ts, parsed = result
            for cid, (li, lo) in cell_bbox_idx.items():
                cell_times[cid].append(np.datetime64(ts))
                for v in variables:
                    arr = parsed.get(v)
                    if arr is not None and li < arr.shape[0] and lo < arr.shape[1]:
                        cell_values[cid][v].append(float(arr[li, lo]))
                    else:
                        cell_values[cid][v].append(float("nan"))

    # Save per-cell NetCDFs.
    netcdf_opts, _ = _netcdf_write_options()
    for cid in anchor_lookup:
        if not cell_times[cid]:
            continue
        sort_idx = np.argsort(cell_times[cid])
        time_arr = np.array(cell_times[cid])[sort_idx]
        ds_out = xr.Dataset(
            {
                v: xr.DataArray(
                    np.array(cell_values[cid][v], dtype="float32")[sort_idx],
                    coords={"time": time_arr},
                    dims=("time",),
                    attrs={"units": "kg m-2"},
                )
                for v in variables
            },
            attrs={
                "source": "GLDAS-2.1 3-hourly via OPeNDAP (GLDAS_NOAH025_3H v2.1)",
                "cell_id": cid,
                "feature": "007-pointscale-embedding-recovery",
            },
        )
        ds_out.to_netcdf(per_cell_paths[cid], **netcdf_opts)
        print(f"  Saved {cid}: {per_cell_paths[cid]} ({len(time_arr)} timesteps)")

    return per_cell_paths


def download_gldas_3hourly_pointcells(
    cells: Sequence[Any],
    start_date: str,
    end_date: str,
    raw_dir: str | Path,
    chunk_by_year: bool = True,
    neighborhood_scale: str = "single",
    variables: list[str] | None = None,
) -> dict[str, Path]:
    """Download GLDAS-2.1 3-hourly granules and extract per-cell time series.

    Args:
        cells: Iterable of SelectedCell-like objects with ``cell_id``, ``lat``,
            ``lon`` attributes.
        start_date: Inclusive start (``YYYY-MM-DD``).
        end_date: Inclusive end (``YYYY-MM-DD``).
        raw_dir: Directory to write per-cell NetCDF extracts.
        chunk_by_year: If True, process one year at a time and delete the
            globe granules between years to bound disk usage.
        neighborhood_scale: ``"single"`` (default), ``"3x3"``, or ``"5x5"``.
            When > single, per-cell NetCDFs are still written, but the union
            of neighborhood cells is extracted per anchor so subsequent
            cluster builds can reuse them.
        variables: Optional subset of soil-moisture variables to retain.

    Returns:
        Mapping ``cell_id -> Path`` of per-cell 3-hourly NetCDFs. Each file
        contains a single (lat, lon) point and the selected variables over
        the date range.

    Notes:
        * Idempotent: skips cells whose per-cell NetCDF already covers the
          requested date range.
        * Requires earthaccess auth (uses :func:`authenticate_earthdata`).
    """
    try:
        import earthaccess
    except Exception as exc:  # pragma: no cover - optional dependency check
        raise ConnectionError(f"earthaccess is required for downloading: {exc}") from exc

    raw_dir = Path(raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    variables = variables or DEFAULT_SOIL_MOISTURE_VARIABLES

    cell_list = list(cells)
    anchor_lookup = {getattr(c, "cell_id"): (float(getattr(c, "lat")), float(getattr(c, "lon"))) for c in cell_list}

    # Expand anchors to the full set of (lat, lon) points we need to extract.
    point_to_anchors: dict[tuple[float, float], list[str]] = {}
    for cell_id, (lat, lon) in anchor_lookup.items():
        for plat, plon in _neighborhood_coords(lat, lon, neighborhood_scale):
            point_to_anchors.setdefault((plat, plon), []).append(cell_id)

    per_cell_paths: dict[str, Path] = {cid: raw_dir / f"{cid}_3hourly.nc" for cid in anchor_lookup}
    start_ts = pd.Timestamp(start_date)
    end_ts = pd.Timestamp(end_date)

    # Quick idempotent check: per-cell NetCDF already spans the range.
    to_download_anchors: list[str] = []
    for cid, path in per_cell_paths.items():
        if path.exists():
            try:
                with xr.open_dataset(path) as ds_existing:
                    tvals = pd.DatetimeIndex(ds_existing["time"].values)
                    if tvals.min() <= start_ts and tvals.max() >= end_ts:
                        continue
            except Exception:
                pass
        to_download_anchors.append(cid)

    if not to_download_anchors:
        return per_cell_paths

    if not authenticate_earthdata():
        raise ConnectionError("Unable to authenticate with NASA Earthdata.")

    # Compute overall lat/lon bounding box that covers every needed point.
    all_lats = [p[0] for p in point_to_anchors]
    all_lons = [p[1] for p in point_to_anchors]
    # Pad slightly so we capture the exact cells.
    bbox = (
        float(min(all_lons) - 0.2),
        float(min(all_lats) - 0.2),
        float(max(all_lons) + 0.2),
        float(max(all_lats) + 0.2),
    )

    # Iterate by year to keep disk footprint bounded.
    years = range(start_ts.year, end_ts.year + 1) if chunk_by_year else [None]
    accumulated: dict[str, list[xr.Dataset]] = {cid: [] for cid in to_download_anchors}

    for year in years:
        if year is None:
            temporal = (start_date, end_date)
        else:
            y_start = max(start_ts, pd.Timestamp(f"{year}-01-01")).strftime("%Y-%m-%d")
            y_end = min(end_ts, pd.Timestamp(f"{year}-12-31")).strftime("%Y-%m-%d")
            temporal = (y_start, y_end)

        granules = earthaccess.search_data(
            short_name="GLDAS_NOAH025_3H",
            version="2.1",
            temporal=temporal,
            bounding_box=bbox,
        )
        if not granules:
            continue

        year_dir = raw_dir / f"_staging_{year or 'all'}"
        year_dir.mkdir(parents=True, exist_ok=True)
        earthaccess.download(list(granules), str(year_dir))

        granule_files = sorted(year_dir.glob("*.nc4"))
        if not granule_files:
            continue

        ds_globe = xr.open_mfdataset(
            [str(f) for f in granule_files],
            combine="by_coords",
            parallel=False,
        )
        ds_globe = ds_globe[[v for v in variables if v in ds_globe.data_vars]]

        for cell_id in to_download_anchors:
            anchor_lat, anchor_lon = anchor_lookup[cell_id]
            plat, plon = _snap_to_gldas_grid(anchor_lat, anchor_lon)
            try:
                cell_slice = ds_globe.sel(lat=plat, lon=plon, method="nearest").load()
            except Exception:
                continue
            accumulated[cell_id].append(cell_slice)

        ds_globe.close()

        # Delete staged globe granules for this year to free disk.
        for f in granule_files:
            try:
                f.unlink()
            except OSError:
                pass
        try:
            year_dir.rmdir()
        except OSError:
            pass

    netcdf_opts, _ = _netcdf_write_options()
    for cell_id, pieces in accumulated.items():
        if not pieces:
            continue
        combined = xr.concat(pieces, dim="time").sortby("time")
        # Drop duplicate timestamps if any (granule boundaries overlap).
        _, idx = np.unique(combined["time"].values, return_index=True)
        combined = combined.isel(time=sorted(idx))
        combined.attrs.update(
            {
                "source": "GLDAS-2.1 3-hourly (GLDAS_NOAH025_3H v2.1)",
                "cell_id": cell_id,
                "feature": "007-pointscale-embedding-recovery",
            }
        )
        out_path = per_cell_paths[cell_id]
        combined.to_netcdf(out_path, **netcdf_opts)
        combined.close()

    return per_cell_paths


def _pentad_index(timestamps: pd.DatetimeIndex) -> np.ndarray:
    """Assign each timestamp to an integer pentad-of-month index.

    Pentads are month-anchored: days 1-5 -> 0, 6-10 -> 1, 11-15 -> 2,
    16-20 -> 3, 21-25 -> 4, 26-end -> 5.
    """
    day = np.asarray(timestamps.day)
    idx = np.clip((day - 1) // 5, 0, 5)
    return idx.astype(int)


def aggregate_temporal(
    ds_3hourly: xr.Dataset | xr.DataArray,
    resolution: str,
    min_valid_fraction: float = 0.5,
) -> xr.Dataset | xr.DataArray:
    """Aggregate a 3-hourly dataset to daily / pentadal / dekadal resolution.

    All aggregations are unweighted arithmetic means. Periods with fewer than
    ``min_valid_fraction`` of the expected sub-period observations valid are
    set to NaN.

    Pentads are month-anchored (1-5, 6-10, 11-15, 16-20, 21-25, 26-end).
    Dekads follow the standard convention (1-10, 11-20, 21-end) used by
    :func:`aggregate_to_dekadal`.
    """
    if resolution not in {"daily", "pentadal", "dekadal"}:
        raise ValueError(f"resolution must be daily|pentadal|dekadal, got {resolution!r}")

    return_dataarray = isinstance(ds_3hourly, xr.DataArray)
    ds = ds_3hourly.to_dataset(name=ds_3hourly.name or "value") if return_dataarray else ds_3hourly

    if "time" not in ds.dims:
        raise ValueError("Input must include a 'time' dimension.")

    # Step 1: daily aggregation with min-valid-fraction mask.
    daily_mean = ds.resample(time="1D").mean(keep_attrs=True)
    daily_counts = ds.resample(time="1D").count()
    # Expected 8 sub-daily obs per day for 3-hourly GLDAS.
    expected_per_day = 8
    daily_valid = daily_counts >= (expected_per_day * float(min_valid_fraction))
    daily = daily_mean.where(daily_valid)

    if resolution == "daily":
        out = daily
    elif resolution == "pentadal":
        ts = pd.DatetimeIndex(daily["time"].values)
        pentad_idx = _pentad_index(ts)
        group_labels = np.array(
            [f"{t.year:04d}-{t.month:02d}-P{p}" for t, p in zip(ts, pentad_idx)], dtype=object
        )
        group_da = xr.DataArray(group_labels, coords={"time": daily["time"]}, dims=("time",), name="pentad_group")
        grouped_mean = daily.groupby(group_da).mean("time", keep_attrs=True)
        grouped_count = daily.notnull().astype(int).groupby(group_da).sum("time")
        # Expected daily-obs per pentad ~5 (except last which is 3-6).
        grouped_mean = grouped_mean.where(grouped_count >= max(1, int(round(5 * float(min_valid_fraction)))))

        # Rebuild the time axis using the pentad midpoint date.
        pentad_mid_day = {0: 3, 1: 8, 2: 13, 3: 18, 4: 23, 5: 28}
        labels = list(grouped_mean["pentad_group"].values)
        midpoints = []
        for label in labels:
            year_str, month_str, pen_str = label.split("-")
            midpoints.append(
                pd.Timestamp(year=int(year_str), month=int(month_str), day=pentad_mid_day[int(pen_str[1:])])
            )
        out = grouped_mean.rename({"pentad_group": "time"})
        out = out.assign_coords(time=("time", np.array(midpoints, dtype="datetime64[ns]")))
        out = out.sortby("time")
    else:  # dekadal
        ts = pd.DatetimeIndex(daily["time"].values)
        dekad_of_day = np.where(ts.day <= 10, 1, np.where(ts.day <= 20, 2, 3))
        group_labels = np.array(
            [f"{t.year:04d}-{t.month:02d}-D{d}" for t, d in zip(ts, dekad_of_day)], dtype=object
        )
        group_da = xr.DataArray(group_labels, coords={"time": daily["time"]}, dims=("time",), name="dekad_group")
        grouped_mean = daily.groupby(group_da).mean("time", keep_attrs=True)
        grouped_count = daily.notnull().astype(int).groupby(group_da).sum("time")
        # Expected daily-obs per dekad ~10 (except last which is 8-11).
        grouped_mean = grouped_mean.where(grouped_count >= max(1, int(round(10 * float(min_valid_fraction)))))

        midpoints = []
        for label in list(grouped_mean["dekad_group"].values):
            year_str, month_str, dek_str = label.split("-")
            dekad = int(dek_str[1:])
            midpoints.append(
                pd.Timestamp(year=int(year_str), month=int(month_str), day=_midpoint_day(int(year_str), int(month_str), dekad))
            )
        out = grouped_mean.rename({"dekad_group": "time"})
        out = out.assign_coords(time=("time", np.array(midpoints, dtype="datetime64[ns]")))
        out = out.sortby("time")

    if return_dataarray:
        name = next(iter(out.data_vars))
        return out[name]
    return out


def build_cluster_series(
    cell: Any,
    scale: str,
    resolution: str,
    raw_dir: str | Path,
    regional_cache_dir: str | Path | None = None,
    sm_variable: str = "rootzone_sm",
    depth_layers: tuple[str, ...] = ("SoilMoi10_40cm_inst", "SoilMoi40_100cm_inst"),
    min_valid_fraction: float = 0.5,
):
    """Construct a ClusterTimeSeries for one (cell, scale, resolution).

    * ``scale="single"``: returns the anchor cell's 3-hourly NetCDF aggregated.
    * ``scale in {"3x3","5x5"}``: area-weighted mean of the neighborhood.
    * ``scale="regional"``: loads the existing regional dekadal NetCDF. The
      regional cache is dekadal-only; if ``resolution`` is ``"daily"`` or
      ``"pentadal"``, returns ``None`` (the cluster is unavailable).
    """
    from src.diagnostics import ClusterTimeSeries

    raw_dir = Path(raw_dir)

    if scale == "regional":
        if resolution != "dekadal":
            return None
        if regional_cache_dir is None:
            raise ValueError("regional_cache_dir required for scale='regional'.")
        region_id = getattr(cell, "region_id")
        candidates = [
            Path(regional_cache_dir) / f"{region_id}_dekadal.nc",
            Path(regional_cache_dir) / f"{region_id}_dekadal_sm.nc",
        ]
        path = next((c for c in candidates if c.exists()), None)
        if path is None:
            raise FileNotFoundError(f"No regional dekadal cache for {region_id} in {regional_cache_dir}.")
        with xr.open_dataset(path) as ds:
            if "rootzone_sm_mean" in ds.data_vars:
                data = ds["rootzone_sm_mean"].load()
            else:
                da = ds[sm_variable].load() if sm_variable in ds.data_vars else ds[list(ds.data_vars)[0]].load()
                data = compute_regional_mean(da) if ("lat" in da.dims and "lon" in da.dims) else da
        n_missing = int(data.isnull().sum().item())
        pct_missing = 100.0 * n_missing / max(1, data.sizes.get("time", 1))
        return ClusterTimeSeries(
            anchor_cell_id=getattr(cell, "cell_id"),
            spatial_scale="regional",
            temporal_resolution="dekadal",
            n_cells_included=-1,
            data=data.rename(getattr(cell, "cell_id")),
            pct_missing=pct_missing,
        )

    if scale not in {"single", "3x3", "5x5"}:
        raise ValueError(f"Unknown scale: {scale!r}")

    anchor_lat = float(getattr(cell, "lat"))
    anchor_lon = float(getattr(cell, "lon"))
    coords = _neighborhood_coords(anchor_lat, anchor_lon, scale)

    if scale == "single":
        path = raw_dir / f"{getattr(cell, 'cell_id')}_3hourly.nc"
        if not path.exists():
            raise FileNotFoundError(f"Missing 3-hourly NetCDF for {getattr(cell, 'cell_id')}: {path}")
        ds_3h = xr.open_dataset(path)
    else:
        # Expect the caller to have pre-downloaded each neighborhood cell as its own NetCDF.
        # Naming convention: {anchor_cell_id}__nbr_{lat}_{lon}_3hourly.nc. If not present,
        # attempt to slice from the anchor's 3-hourly file (single-point only).
        raise NotImplementedError(
            "Multi-cell cluster building (3x3 / 5x5) is scheduled for US3 (T018-T020); "
            "US1/US2 only require scale='single' or scale='regional'."
        )

    # Compute rootzone SM if raw layers present; otherwise assume the variable already is rootzone.
    if all(layer in ds_3h.data_vars for layer in depth_layers):
        rootzone = compute_rootzone_sm(ds_3h, layers=list(depth_layers))
        ds_input = rootzone.to_dataset(name="rootzone_sm")
    elif sm_variable in ds_3h.data_vars:
        ds_input = ds_3h[[sm_variable]].rename({sm_variable: "rootzone_sm"})
    else:
        raise KeyError(
            f"No rootzone layers or {sm_variable!r} variable found in {path}; "
            f"have {list(ds_3h.data_vars)}."
        )

    aggregated = aggregate_temporal(ds_input, resolution=resolution, min_valid_fraction=min_valid_fraction)
    data = aggregated["rootzone_sm"] if isinstance(aggregated, xr.Dataset) else aggregated
    data = data.rename(getattr(cell, "cell_id"))

    n_total = int(data.sizes.get("time", 0))
    n_missing = int(data.isnull().sum().item())
    pct_missing = 100.0 * n_missing / max(1, n_total)

    ds_3h.close()
    return ClusterTimeSeries(
        anchor_cell_id=getattr(cell, "cell_id"),
        spatial_scale=scale,
        temporal_resolution=resolution,
        n_cells_included=1,
        data=data,
        pct_missing=pct_missing,
    )
