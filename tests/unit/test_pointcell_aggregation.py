"""Unit tests for point-scale temporal aggregation (Feature 007, T008)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from src.data_utils import aggregate_temporal


@pytest.fixture
def synthetic_3hourly_dataset() -> xr.Dataset:
    """Deterministic 3-hourly soil-moisture dataset over Jan-Feb 2020 (single point)."""
    time = pd.date_range("2020-01-01 00:00", "2020-02-28 21:00", freq="3h")
    # Value = day-of-year (reveals aggregation behavior cleanly).
    values = np.array([float(t.dayofyear) for t in time], dtype="float32")
    da = xr.DataArray(values, coords={"time": time}, dims=("time",), name="rootzone_sm")
    return da.to_dataset()


def test_daily_mean_equals_unweighted_mean_of_8_subdaily(synthetic_3hourly_dataset: xr.Dataset) -> None:
    daily = aggregate_temporal(synthetic_3hourly_dataset, resolution="daily")
    assert "time" in daily.dims
    assert daily.sizes["time"] == 59  # Jan (31) + Feb (28, 2020 leap but Feb 28 is last day in range)

    # Each day's mean equals its dayofyear (because we injected dayofyear as the value).
    expected = np.arange(1, 60, dtype="float32")
    np.testing.assert_allclose(daily["rootzone_sm"].values, expected, rtol=1e-6)


def test_pentadal_boundaries_month_anchored(synthetic_3hourly_dataset: xr.Dataset) -> None:
    pentadal = aggregate_temporal(synthetic_3hourly_dataset, resolution="pentadal")
    times = pd.DatetimeIndex(pentadal["time"].values)

    # First 3 pentad midpoints of January: days 3, 8, 13.
    assert times[0] == pd.Timestamp("2020-01-03")
    assert times[1] == pd.Timestamp("2020-01-08")
    assert times[2] == pd.Timestamp("2020-01-13")

    # Values: pentad 1-5 Jan = mean(1..5) = 3.0; pentad 6-10 = mean(6..10) = 8.0.
    np.testing.assert_allclose(pentadal["rootzone_sm"].values[0], 3.0, rtol=1e-6)
    np.testing.assert_allclose(pentadal["rootzone_sm"].values[1], 8.0, rtol=1e-6)

    # There should be 12 pentads across Jan + Feb (6 per month).
    assert pentadal.sizes["time"] == 12


def test_dekadal_matches_standard_convention(synthetic_3hourly_dataset: xr.Dataset) -> None:
    dekadal = aggregate_temporal(synthetic_3hourly_dataset, resolution="dekadal")
    times = pd.DatetimeIndex(dekadal["time"].values)

    # Jan dekad-1 midpoint = Jan 5; dekad-2 = Jan 15; dekad-3 = Jan 26 (31-day month).
    assert times[0] == pd.Timestamp("2020-01-05")
    assert times[1] == pd.Timestamp("2020-01-15")
    assert times[2] == pd.Timestamp("2020-01-26")

    # Values: dekad 1-10 Jan = mean(1..10) = 5.5; dekad 11-20 = mean(11..20) = 15.5.
    np.testing.assert_allclose(dekadal["rootzone_sm"].values[0], 5.5, rtol=1e-6)
    np.testing.assert_allclose(dekadal["rootzone_sm"].values[1], 15.5, rtol=1e-6)

    # 2020 Feb has 29 days (leap year); dekad-3 midpoint = Feb 25 (30-day rule) or 26 (31-day rule).
    # _midpoint_day returns 25 for months with <=30 days, 26 for 31-day months.
    assert times[5] == pd.Timestamp("2020-02-25")


def test_missing_subperiod_observations_yield_nan() -> None:
    # Build a 3-hourly series where one day has only 3 of 8 obs (below 50% threshold).
    full_time = pd.date_range("2020-01-01 00:00", "2020-01-10 21:00", freq="3h")
    values = np.ones(len(full_time), dtype="float32")
    da = xr.DataArray(values, coords={"time": full_time}, dims=("time",), name="rootzone_sm")
    # Drop the last 5 of 8 timestamps of 2020-01-05 so only 3 remain (below 4 = 50%).
    day5_mask = (full_time.date == pd.Timestamp("2020-01-05").date()) & (np.arange(len(full_time)) % 8 >= 3)
    da = da.where(~xr.DataArray(day5_mask, coords={"time": full_time}, dims=("time",)))

    daily = aggregate_temporal(da.to_dataset(), resolution="daily", min_valid_fraction=0.5)
    vals = daily["rootzone_sm"].values
    # Jan 5 index is 4 (0-based). Should be NaN.
    assert np.isnan(vals[4])
    # Surrounding days remain valid.
    assert not np.isnan(vals[3])
    assert not np.isnan(vals[5])


def test_dataarray_input_returns_dataarray(synthetic_3hourly_dataset: xr.Dataset) -> None:
    da = synthetic_3hourly_dataset["rootzone_sm"]
    out = aggregate_temporal(da, resolution="daily")
    assert isinstance(out, xr.DataArray)
    assert out.sizes["time"] == 59


def test_invalid_resolution_raises(synthetic_3hourly_dataset: xr.Dataset) -> None:
    with pytest.raises(ValueError, match="resolution must be"):
        aggregate_temporal(synthetic_3hourly_dataset, resolution="monthly")
