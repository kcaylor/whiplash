"""Unit tests for velocity visualization functions."""

from __future__ import annotations

import matplotlib
import numpy as np
import pandas as pd
import xarray as xr
from mpl_toolkits.mplot3d import Axes3D

from src.viz import plot_attractor_vectors, plot_money_figure, plot_speed_profile_polar

matplotlib.use("Agg")


def _sample_climatology() -> pd.DataFrame:
    dekad = np.arange(1, 37)
    speed_mean = 1.0 + 0.2 * np.sin(2.0 * np.pi * (dekad - 1) / 36.0)
    speed_std = np.full(36, 0.15)
    whiplash_mean = 0.8 + 0.1 * np.cos(2.0 * np.pi * (dekad - 1) / 36.0)
    whiplash_std = np.full(36, 0.2)
    return pd.DataFrame(
        {
            "dekad": dekad,
            "speed_mean": speed_mean,
            "speed_std": speed_std,
            "whiplash_mean": whiplash_mean,
            "whiplash_std": whiplash_std,
            "n_years": np.full(36, 8),
        }
    )


def _sample_velocity_ds(n: int = 120, E: int = 2) -> xr.Dataset:
    time = pd.date_range("2010-01-01", periods=n, freq="10D")
    t = np.arange(n)
    speed_ratio = 1.0 + 0.3 * np.sin(2.0 * np.pi * t / 36.0)
    whiplash = 0.7 + 0.5 * np.maximum(0.0, np.sin(2.0 * np.pi * t / 20.0))

    v_obs = np.column_stack([np.sin(t / 8.0), np.cos(t / 10.0)])
    if E == 1:
        v_obs = v_obs[:, :1]

    return xr.Dataset(
        data_vars={
            "speed_ratio": ("time", speed_ratio),
            "whiplash_index": ("time", whiplash),
            "v_observed": (("time", "E"), v_obs),
        },
        coords={"time": time, "E": np.arange(v_obs.shape[1])},
    )


def test_plot_money_figure_returns_three_axes() -> None:
    n = 120
    time = pd.date_range("2010-01-01", periods=n, freq="10D")
    sm_values = np.sin(2.0 * np.pi * np.arange(n) / 36.0)
    sm_ts = xr.DataArray(sm_values, dims=("time",), coords={"time": time}, name="rootzone_sm_mean")

    velocity_ds = _sample_velocity_ds(n=n, E=2)
    climatology = _sample_climatology()
    event = {
        "id": "event_1",
        "name": "Event 1",
        "drought_period": ["2010-05-01", "2010-10-31"],
        "flood_period": ["2011-01-01", "2011-03-31"],
        "normal_comparison": {"year": 2012},
    }

    fig, axes = plot_money_figure(sm_ts, velocity_ds, climatology, event)
    assert fig is not None
    assert len(axes) == 3
    fig.clf()


def test_plot_attractor_vectors_creates_3d_axes_with_quiver() -> None:
    n = 90
    t = np.linspace(0.0, 8.0 * np.pi, n)
    coordinates = np.column_stack([np.sin(t), np.cos(t)])
    time_index = pd.date_range("2011-01-01", periods=n, freq="10D")
    v_observed = np.column_stack([np.cos(t), -np.sin(t)])
    whiplash = np.linspace(0.2, 2.0, n)

    fig, ax = plot_attractor_vectors(
        coordinates=coordinates,
        time_index=time_index,
        v_observed=v_observed,
        whiplash_index=whiplash,
        highlight_periods={"drought": ("2011-03-01", "2011-06-01")},
    )

    assert fig is not None
    assert isinstance(ax, Axes3D)
    assert len(ax.collections) > 0
    fig.clf()


def test_plot_speed_profile_polar_creates_polar_axes() -> None:
    climatology = _sample_climatology()
    event_year_speed = pd.DataFrame(
        {
            "dekad": np.arange(1, 37),
            "speed": 1.05 + 0.35 * np.sin(2.0 * np.pi * np.arange(36) / 36.0),
        }
    )

    fig, ax = plot_speed_profile_polar(climatology, event_year_speed, event_name="2010-2011")
    assert fig is not None
    assert ax.name == "polar"
    fig.clf()
