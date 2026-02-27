"""Unit tests for attractor visualization functions."""

from __future__ import annotations

import matplotlib
import numpy as np
import pandas as pd
import xarray as xr
from mpl_toolkits.mplot3d import Axes3D

from src.edm_core import reconstruct_attractor
from src.viz import (
    plot_attractor_3d,
    plot_embedding_comparison,
    plot_phase_portrait_2d,
    plot_skill_curves,
)

matplotlib.use("Agg")


def _example_coordinates(n: int = 80) -> tuple[np.ndarray, pd.DatetimeIndex]:
    t = np.linspace(0.0, 8.0 * np.pi, n)
    coords = np.column_stack((np.sin(t), np.cos(t), np.sin(2.0 * t)))
    time = pd.date_range("2005-01-01", periods=n, freq="10D")
    return coords, time


def _example_series(n: int = 120) -> xr.DataArray:
    time = pd.date_range("2005-01-01", periods=n, freq="10D")
    values = np.sin(2.0 * np.pi * np.arange(n) / 12.0)
    return xr.DataArray(values, dims=("time",), coords={"time": time}, name="rootzone_sm_mean")


def test_plot_attractor_3d_returns_figure_and_axes3d() -> None:
    coords, time = _example_coordinates()
    fig, ax = plot_attractor_3d(coords, time, color_by="month")
    assert fig is not None
    assert isinstance(ax, Axes3D)
    fig.clf()


def test_plot_phase_portrait_2d_returns_figure_and_axes() -> None:
    coords, time = _example_coordinates()
    fig, ax = plot_phase_portrait_2d(coords[:, :2], time, color_by="month")
    assert fig is not None
    assert hasattr(ax, "scatter")
    fig.clf()


def test_plot_embedding_comparison_returns_expected_panels() -> None:
    ts = _example_series()
    fig, axes = plot_embedding_comparison(ts, tau=1, E_values=(2, 3, 4))
    assert fig is not None
    assert len(axes) == 3
    fig.clf()


def test_plot_skill_curves_returns_three_axes() -> None:
    skill_data = {
        "E_sweep": pd.DataFrame({"E": [1, 2, 3], "rho": [0.4, 0.6, 0.55]}),
        "tau_sweep": pd.DataFrame({"tau": [1, 2, 3], "rho": [0.61, 0.54, 0.5]}),
        "theta_sweep": pd.DataFrame({"Theta": [0.0, 1.0, 2.0], "rho": [0.45, 0.58, 0.57]}),
    }
    fig, axes = plot_skill_curves(skill_data, region_id="test_region")
    assert fig is not None
    assert len(axes) == 3
    fig.clf()


def test_plot_attractor_3d_with_highlight_periods_renders() -> None:
    coords, time = _example_coordinates()
    highlights = {
        "drought": ("2005-02-01", "2005-08-01"),
        "flood": ("2005-09-01", "2006-03-01"),
    }
    fig, ax = plot_attractor_3d(coords, time, highlight_periods=highlights)
    assert fig is not None
    assert isinstance(ax, Axes3D)
    fig.clf()


def test_color_by_month_and_time_both_work() -> None:
    coords, time = _example_coordinates()
    fig1, _ = plot_attractor_3d(coords, time, color_by="month")
    fig2, _ = plot_attractor_3d(coords, time, color_by="time")
    fig3, _ = plot_phase_portrait_2d(coords[:, :2], time, color_by="month")
    fig4, _ = plot_phase_portrait_2d(coords[:, :2], time, color_by="time")
    fig1.clf()
    fig2.clf()
    fig3.clf()
    fig4.clf()


def test_reconstruct_attractor_used_by_embedding_comparison() -> None:
    ts = _example_series(140)
    coords, _, _ = reconstruct_attractor(ts, E=3, tau=1)
    assert coords.shape[1] == 3
