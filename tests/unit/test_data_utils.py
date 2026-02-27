"""Unit tests for GLDAS processing utilities."""

from __future__ import annotations

import numpy as np
import pandas as pd
import xarray as xr

from src.data_utils import (
    aggregate_to_dekadal,
    compute_precipitation_anomaly,
    compute_regional_mean,
    extract_regional_timeseries,
    load_region_config,
)


def test_aggregate_to_dekadal_handles_31_and_28_day_months() -> None:
    """Dekadal aggregation should emit 3 dekads per month with FEWS midpoint days."""
    time = pd.date_range("2021-01-01", "2021-02-28", freq="D")
    ds = xr.Dataset(
        {
            "SoilMoi10_40cm_inst": ("time", np.arange(len(time), dtype=float)),
        },
        coords={"time": time},
    )

    dekadal = aggregate_to_dekadal(ds)

    assert dekadal.sizes["time"] == 6
    out_days = pd.DatetimeIndex(dekadal["time"].values).day.tolist()
    assert out_days == [5, 15, 26, 5, 15, 25]
    out_dekads = dekadal["dekad"].values.tolist()
    assert out_dekads == [1, 2, 3, 1, 2, 3]

    jan_first = float(dekadal["SoilMoi10_40cm_inst"].isel(time=0).item())
    feb_third = float(dekadal["SoilMoi10_40cm_inst"].isel(time=5).item())
    assert np.isclose(jan_first, np.mean(np.arange(0, 10)))
    assert np.isclose(feb_third, np.mean(np.arange(51, 59)))


def test_compute_regional_mean_uses_cosine_weighting() -> None:
    """Regional mean should weight by cos(latitude)."""
    da = xr.DataArray(
        np.array(
            [
                [[10.0, 10.0], [20.0, 20.0]],
            ]
        ),
        dims=("time", "lat", "lon"),
        coords={"time": [pd.Timestamp("2021-01-05")], "lat": [0.0, 60.0], "lon": [36.0, 36.25]},
        name="rootzone_sm",
    )

    mean_ts = compute_regional_mean(da)
    expected = (10.0 * 2.0 + 20.0 * 1.0) / 3.0

    assert mean_ts.dims == ("time",)
    assert np.isclose(float(mean_ts.item()), expected)


def test_compute_precipitation_anomaly_returns_monthly_departures() -> None:
    """Anomalies should be computed against monthly climatology."""
    time = pd.to_datetime(["2019-01-01", "2020-01-01", "2021-01-01"])
    da = xr.DataArray(
        [10.0, 20.0, 40.0],
        dims=("time",),
        coords={"time": time},
        name="precip",
        attrs={"units": "mm/month"},
    )

    anomaly = compute_precipitation_anomaly(da, climatology_years=(2019, 2020))

    assert anomaly.name == "precip_anomaly"
    assert np.isclose(float(anomaly.sel(time="2019-01-01").item()), -5.0)
    assert np.isclose(float(anomaly.sel(time="2020-01-01").item()), 5.0)
    assert np.isclose(float(anomaly.sel(time="2021-01-01").item()), 25.0)


def test_extract_regional_timeseries_from_dataset() -> None:
    """Regional extraction should produce a time-indexed weighted mean."""
    da = xr.DataArray(
        np.array([[[10.0, 10.0], [20.0, 20.0]]]),
        dims=("time", "lat", "lon"),
        coords={"time": [pd.Timestamp("2021-01-01")], "lat": [0.0, 60.0], "lon": [36.0, 36.25]},
        name="precip",
    )
    ds = xr.Dataset({"precip": da})

    series = extract_regional_timeseries(ds, variable="precip")
    expected = (10.0 * 2.0 + 20.0 * 1.0) / 3.0
    assert series.dims == ("time",)
    assert np.isclose(float(series.item()), expected)


def test_load_region_config_supports_event_catalog_schema(tmp_path) -> None:
    """Region loader should parse the new events.yaml schema."""
    config_file = tmp_path / "events.yaml"
    config_file.write_text(
        """
metadata:
  version: "1.0.0"
events:
  - name: "Example Event"
    id: "example_event"
    region:
      lat_min: -2.0
      lat_max: 6.0
      lon_min: 38.0
      lon_max: 48.0
""".strip(),
        encoding="utf-8",
    )

    regions = load_region_config(config_file)
    assert "example_event" in regions
    assert regions["example_event"]["lat_min"] == -2.0
    assert regions["example_event"]["name"] == "example_event"
