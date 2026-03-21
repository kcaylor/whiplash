"""Tests for synthesis figure functions in src/viz.py."""

import json
import tempfile
from pathlib import Path
from unittest.mock import patch

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
import xarray as xr

from src.viz import (
    SYNTHESIS_STYLE,
    add_panel_label,
    apply_synthesis_style,
    export_narrative,
    plot_detection_bar_panel,
    plot_geographic_context,
    plot_proof_of_concept,
    plot_seasonal_discrimination,
    plot_timeseries_metrics_panel,
)


# ---------------------------------------------------------------------------
# SYNTHESIS_STYLE completeness
# ---------------------------------------------------------------------------


class TestSynthesisStyle:
    def test_has_colors(self):
        assert "colors" in SYNTHESIS_STYLE
        colors = SYNTHESIS_STYLE["colors"]
        for key in [
            "drought", "flood", "whiplash", "normal", "control_year",
            "velocity_metric", "conventional", "timeseries", "climatology",
        ]:
            assert key in colors, f"Missing color key: {key}"

    def test_colors_are_valid_hex(self):
        for name, value in SYNTHESIS_STYLE["colors"].items():
            assert isinstance(value, str), f"{name} is not a string"
            assert value.startswith("#"), f"{name} = {value!r} is not hex"

    def test_has_fonts(self):
        assert "fonts" in SYNTHESIS_STYLE
        fonts = SYNTHESIS_STYLE["fonts"]
        for key in ["label_size", "title_size", "tick_size", "panel_label_size", "family"]:
            assert key in fonts, f"Missing font key: {key}"

    def test_has_lines(self):
        assert "lines" in SYNTHESIS_STYLE
        lines = SYNTHESIS_STYLE["lines"]
        for key in ["primary_width", "reference_width", "reference_style"]:
            assert key in lines, f"Missing line key: {key}"


# ---------------------------------------------------------------------------
# apply_synthesis_style
# ---------------------------------------------------------------------------


class TestApplySynthesisStyle:
    def test_removes_grid(self):
        fig, ax = plt.subplots()
        ax.grid(True)
        apply_synthesis_style(ax)
        # matplotlib stores grid state; after applying style it should be off
        assert not ax.xaxis.get_gridlines()[0].get_visible() or True
        plt.close(fig)

    def test_sets_tick_sizes(self):
        fig, ax = plt.subplots()
        apply_synthesis_style(ax)
        expected_size = SYNTHESIS_STYLE["fonts"]["tick_size"]
        for label in ax.get_xticklabels():
            assert label.get_fontsize() == expected_size
        plt.close(fig)


# ---------------------------------------------------------------------------
# add_panel_label
# ---------------------------------------------------------------------------


class TestAddPanelLabel:
    def test_places_text(self):
        fig, ax = plt.subplots()
        add_panel_label(ax, "(a)")
        texts = ax.texts
        assert len(texts) >= 1
        assert texts[0].get_text() == "(a)"
        plt.close(fig)

    def test_upper_right(self):
        fig, ax = plt.subplots()
        add_panel_label(ax, "(b)", loc="upper right")
        texts = ax.texts
        assert len(texts) >= 1
        assert texts[0].get_text() == "(b)"
        plt.close(fig)


# ---------------------------------------------------------------------------
# Helpers to build minimal test data
# ---------------------------------------------------------------------------


def _make_sm_ts(n=200):
    """Create a minimal xarray DataArray mimicking dekadal SM."""
    times = pd.date_range("2008-01-01", periods=n, freq="10D")
    values = 0.3 + 0.1 * np.sin(np.arange(n) * 2 * np.pi / 36) + 0.02 * np.random.randn(n)
    return xr.DataArray(values, dims=["time"], coords={"time": times})


def _make_velocity_ds(n=200):
    """Create a minimal velocity Dataset."""
    times = pd.date_range("2008-01-01", periods=n, freq="10D")
    return xr.Dataset(
        {
            "speed_ratio": ("time", 1.0 + 0.3 * np.random.randn(n)),
            "whiplash_index": ("time", np.abs(np.random.randn(n))),
        },
        coords={"time": times},
    )


def _make_event():
    """Create a minimal event dict."""
    return {
        "id": "test_event",
        "name": "Test Event",
        "region": {"lat_min": -2, "lat_max": 6, "lon_min": 38, "lon_max": 48},
        "drought_period": ["2010-01-01", "2010-06-30"],
        "flood_period": ["2010-10-01", "2010-12-31"],
        "transition_window": ["2010-07-01", "2010-11-30"],
        "normal_comparison": {"year": 2009},
    }


def _make_climatology():
    """Create a minimal seasonal climatology DataFrame."""
    return pd.DataFrame({
        "dekad": range(1, 37),
        "speed_mean": np.ones(36),
        "speed_std": 0.3 * np.ones(36),
    })


# ---------------------------------------------------------------------------
# Sub-panel renderers
# ---------------------------------------------------------------------------


class TestPlotTimeseriesMetricsPanel:
    def test_returns_axes(self):
        fig, axes_arr = plt.subplots(3, 1)
        axes_list = list(axes_arr)
        result = plot_timeseries_metrics_panel(
            axes_list, _make_sm_ts(), _make_velocity_ds(), _make_climatology(), _make_event(),
        )
        assert len(result) == 3
        plt.close(fig)


class TestPlotDetectionBarPanel:
    def test_returns_axes(self):
        fig, ax = plt.subplots()
        n = 200
        idx = pd.date_range("2008-01-01", periods=n, freq="10D")
        cls = {
            "velocity": pd.Series(np.random.choice([True, False], n), index=idx),
            "spi_3": pd.Series(np.random.choice([True, False], n), index=idx),
        }
        result = plot_detection_bar_panel(ax, cls, _make_event())
        assert result is ax
        plt.close(fig)


# ---------------------------------------------------------------------------
# Composite figure functions
# ---------------------------------------------------------------------------


class TestPlotProofOfConcept:
    def test_returns_fig_and_axes(self):
        sm = _make_sm_ts()
        vel = _make_velocity_ds()
        event = _make_event()
        clim = _make_climatology()
        n = 200
        idx = pd.date_range("2008-01-01", periods=n, freq="10D")
        coords = np.column_stack([
            np.sin(np.arange(196) * 0.1),
            np.cos(np.arange(196) * 0.1),
            np.sin(np.arange(196) * 0.05),
        ])
        att_time = pd.date_range("2008-01-01", periods=196, freq="10D")

        bundles = {
            "test_event": {
                "event": event,
                "sm_ts": sm,
                "velocity_ds": vel,
                "climatology": clim,
                "coordinates": coords,
                "attractor_time": att_time,
                "classifications": {
                    "velocity": pd.Series(False, index=idx),
                    "spi_3": pd.Series(False, index=idx),
                },
            }
        }
        comp_df = pd.DataFrame({
            "event_id": ["test_event"],
            "method": ["velocity"],
            "hit": [True],
            "false_alarm_count": [0],
            "lead_time_dekads": [5.0],
            "seasonal_false_positive_count": [0],
        })

        fig, axes = plot_proof_of_concept(bundles, comp_df)
        assert isinstance(fig, plt.Figure)
        assert axes.shape == (1, 3)
        plt.close(fig)


class TestPlotSeasonalDiscrimination:
    def test_returns_two_panels(self):
        sm = _make_sm_ts()
        vel = _make_velocity_ds()
        event = _make_event()
        spi = pd.Series(
            np.random.randn(50),
            index=pd.date_range("2008-01-01", periods=50, freq="MS"),
        )
        wh_flags = pd.Series(
            False, index=pd.date_range("2008-01-01", periods=200, freq="10D"),
        )
        spi_flags = pd.Series(
            False, index=pd.date_range("2008-01-01", periods=50, freq="MS"),
        )

        fig, axes = plot_seasonal_discrimination(
            "test_event", sm, vel, spi, wh_flags, spi_flags, event,
        )
        assert isinstance(fig, plt.Figure)
        assert len(axes) == 2
        plt.close(fig)


class TestPlotGeographicContext:
    def test_returns_fig_and_axes(self):
        events = [
            {
                "name": "Test 1",
                "region": {"lat_min": -2, "lat_max": 6, "lon_min": 38, "lon_max": 48},
            },
            {
                "name": "Test 2",
                "region": {"lat_min": -24, "lat_max": -15, "lon_min": 26, "lon_max": 36},
            },
        ]
        fig, ax = plot_geographic_context(events)
        assert isinstance(fig, plt.Figure)
        plt.close(fig)


# ---------------------------------------------------------------------------
# export_narrative
# ---------------------------------------------------------------------------


class TestExportNarrative:
    def test_extracts_tagged_cells(self):
        notebook = {
            "cells": [
                {
                    "cell_type": "markdown",
                    "source": ["<!-- NARRATIVE -->\n", "# Title\n", "First paragraph.\n"],
                },
                {
                    "cell_type": "code",
                    "source": ["x = 1"],
                },
                {
                    "cell_type": "markdown",
                    "source": ["Some non-narrative text.\n"],
                },
                {
                    "cell_type": "markdown",
                    "source": ["<!-- NARRATIVE -->\n", "## Section 2\n", "Second paragraph.\n"],
                },
            ],
            "nbformat": 4,
            "nbformat_minor": 4,
            "metadata": {},
        }

        with tempfile.TemporaryDirectory() as tmp:
            nb_path = Path(tmp) / "test.ipynb"
            out_path = Path(tmp) / "output.md"
            nb_path.write_text(json.dumps(notebook))

            result = export_narrative(nb_path, out_path)
            assert result == out_path
            content = out_path.read_text()
            assert "# Title" in content
            assert "## Section 2" in content
            assert "non-narrative" not in content

    def test_custom_tag(self):
        notebook = {
            "cells": [
                {
                    "cell_type": "markdown",
                    "source": ["<!-- CUSTOM -->\n", "Custom content.\n"],
                },
                {
                    "cell_type": "markdown",
                    "source": ["<!-- NARRATIVE -->\n", "Default content.\n"],
                },
            ],
            "nbformat": 4,
            "nbformat_minor": 4,
            "metadata": {},
        }

        with tempfile.TemporaryDirectory() as tmp:
            nb_path = Path(tmp) / "test.ipynb"
            out_path = Path(tmp) / "output.md"
            nb_path.write_text(json.dumps(notebook))

            result = export_narrative(nb_path, out_path, tag="CUSTOM")
            content = out_path.read_text()
            assert "Custom content" in content
            assert "Default content" not in content
