"""Unit tests for visualization helpers."""

from __future__ import annotations

import matplotlib
import pandas as pd
import xarray as xr

from src.viz import plot_event_region, plot_precipitation_anomaly

matplotlib.use("Agg")


def test_plot_event_region_returns_figure_and_axis() -> None:
    event = {
        "name": "Example Event",
        "id": "example_event",
        "region": {"lat_min": -2.0, "lat_max": 6.0, "lon_min": 38.0, "lon_max": 48.0},
    }

    fig, ax = plot_event_region(event)
    assert fig is not None
    assert ax is not None
    fig.clf()


def test_plot_precipitation_anomaly_accepts_period_shading() -> None:
    series = xr.DataArray(
        [0.0, -10.0, 5.0, 12.0],
        dims=("time",),
        coords={"time": pd.date_range("2010-01-01", periods=4, freq="MS")},
        name="precip_anomaly",
    )
    fig, ax = plot_precipitation_anomaly(
        series,
        drought_period=("2010-01-01", "2010-02-01"),
        flood_period=("2010-03-01", "2010-04-01"),
    )
    assert ax.get_ylabel() == "Precipitation anomaly (mm/month)"
    fig.clf()
