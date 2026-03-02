"""Unit tests for benchmark visualization functions."""

from __future__ import annotations

import matplotlib
import numpy as np
import pandas as pd
import xarray as xr
from matplotlib import dates as mdates

from src.viz import (
    plot_detection_summary,
    plot_method_comparison_dashboard,
    plot_seasonal_false_positive,
)

matplotlib.use("Agg")


def _sample_sm_ts(n: int = 220) -> xr.DataArray:
    time = pd.date_range("2008-01-01", periods=n, freq="10D")
    t = np.arange(n)
    values = 70.0 + 8.0 * np.sin(2.0 * np.pi * t / 36.0)
    return xr.DataArray(values, dims=("time",), coords={"time": time}, name="rootzone_sm_mean")


def test_plot_method_comparison_dashboard_returns_five_axes() -> None:
    sm = _sample_sm_ts(220)
    sm_time = pd.DatetimeIndex(sm["time"].values)

    spi_time = pd.date_range(sm_time.min().floor("D"), periods=80, freq="MS")
    spi_vals = np.sin(np.linspace(0.0, 8.0, len(spi_time)))
    spi = pd.Series(spi_vals, index=spi_time, name="spi_3")

    percentile = pd.Series(50.0 + 40.0 * np.sin(np.linspace(0.0, 10.0, len(sm_time))), index=sm_time)

    whiplash = xr.Dataset(
        data_vars={"whiplash_index": ("time", 0.7 + 0.4 * np.maximum(0.0, np.sin(np.linspace(0.0, 14.0, len(sm_time)))))},
        coords={"time": sm_time},
    )

    classifications = {
        "spi_3": pd.Series((np.arange(len(sm_time)) % 30 == 0), index=sm_time),
        "percentile": pd.Series((np.arange(len(sm_time)) % 45 == 0), index=sm_time),
        "velocity": pd.Series((np.arange(len(sm_time)) % 52 == 0), index=sm_time),
    }

    event = {
        "id": "event_a",
        "name": "Event A",
        "drought_period": ["2009-03-01", "2009-07-15"],
        "flood_period": ["2009-10-01", "2010-01-31"],
    }

    fig, axes = plot_method_comparison_dashboard(
        sm_ts=sm,
        spi_series=spi,
        percentile_values=percentile,
        whiplash_ts=whiplash,
        classifications=classifications,
        event=event,
    )
    assert fig is not None
    assert len(axes) == 5
    fig.clf()


def test_plot_seasonal_false_positive_year_range() -> None:
    sm = _sample_sm_ts(260)
    sm_time = pd.DatetimeIndex(sm["time"].values)

    detections = {
        "percentile": pd.Series((np.arange(len(sm_time)) % 23 == 0), index=sm_time),
        "velocity": pd.Series((np.arange(len(sm_time)) % 41 == 0), index=sm_time),
        "spi_3": pd.Series((np.arange(len(sm_time)) % 37 == 0), index=sm_time),
    }

    event = {
        "id": "event_b",
        "name": "Event B",
        "drought_period": ["2010-01-01", "2010-05-01"],
        "flood_period": ["2010-09-01", "2010-11-30"],
    }

    fig, ax = plot_seasonal_false_positive(sm, detections, event=event, n_years=5)
    assert fig is not None
    xmin, xmax = ax.get_xlim()
    xmin_dt = pd.Timestamp(mdates.num2date(xmin)).tz_localize(None)
    xmax_dt = pd.Timestamp(mdates.num2date(xmax)).tz_localize(None)
    year_span = xmax_dt.year - xmin_dt.year
    assert year_span >= 3
    fig.clf()


def test_plot_detection_summary_heatmap_dimensions() -> None:
    comparison = pd.DataFrame(
        {
            "event_id": ["e1", "e1", "e2", "e2", "e3", "e3"],
            "method": ["spi_3", "velocity", "spi_3", "velocity", "spi_3", "velocity"],
            "hit": [True, True, False, True, True, False],
            "lead_time_dekads": [4.0, 1.0, np.nan, -4.0, 2.0, np.nan],
        }
    )

    fig, ax = plot_detection_summary(comparison)
    assert fig is not None
    image = ax.images[0]
    assert image.get_array().shape == (3, 2)
    fig.clf()
