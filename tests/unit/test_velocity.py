"""Unit tests for velocity field and whiplash metric functions."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from src.velocity import (
    _angle_kahan,
    _build_companion_jacobian,
    _compute_dekad,
    _seasonal_window,
    classify_whiplash,
    compute_reversal_window,
    compute_smap_jacobian,
    generate_validation_summary,
    load_velocity_field,
    save_velocity_field,
    seasonal_velocity_climatology,
)


def _sinusoidal_ts(n: int = 240, freq: float = 36.0) -> xr.DataArray:
    time = pd.date_range("2000-01-01", periods=n, freq="10D")
    signal = np.sin(2.0 * np.pi * np.arange(n) / freq)
    seasonal = 0.35 * np.cos(2.0 * np.pi * np.arange(n) / (freq * 2.0))
    values = signal + seasonal
    return xr.DataArray(values, dims=("time",), coords={"time": time}, name="rootzone_sm_mean")


@pytest.fixture
def synthetic_ts() -> xr.DataArray:
    return _sinusoidal_ts(n=252, freq=36.0)


@pytest.fixture
def embedding_params() -> dict[str, float]:
    return {"E": 2, "tau": 1, "theta": 2.0}


def test_seasonal_window_wraparound() -> None:
    assert _seasonal_window(1, width=1) == {36, 1, 2}
    assert _seasonal_window(36, width=1) == {35, 36, 1}


def test_angle_kahan_known_angles() -> None:
    a = np.array([1.0, 0.0])
    b = np.array([0.0, 1.0])
    c = np.array([-1.0, 0.0])

    assert np.isclose(_angle_kahan(a, b), np.pi / 2.0, atol=1e-8)
    assert np.isclose(_angle_kahan(a, c), np.pi, atol=1e-8)


def test_build_companion_jacobian_structure() -> None:
    jac = _build_companion_jacobian(np.array([0.4, -0.2, 0.1]), E=3)
    expected = np.array(
        [
            [0.4, -0.2, 0.1],
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
        ]
    )
    assert np.allclose(jac, expected)


def test_compute_smap_jacobian_on_synthetic_data(synthetic_ts: xr.DataArray, embedding_params: dict[str, float]) -> None:
    velocity_ds = compute_smap_jacobian(
        synthetic_ts,
        E=int(embedding_params["E"]),
        tau=int(embedding_params["tau"]),
        theta=float(embedding_params["theta"]),
        seasonal_window_width=1,
    )

    assert velocity_ds["jacobian_flat"].shape == (synthetic_ts.size, 4)
    assert velocity_ds["v_expected"].shape == (synthetic_ts.size, 2)
    assert velocity_ds["v_observed"].shape == (synthetic_ts.size, 2)

    valid = np.isfinite(velocity_ds["whiplash_index"].values)
    valid_fraction = float(valid.mean())
    assert valid_fraction >= 0.95

    first_valid = int(np.where(valid)[0][0])
    assert first_valid >= (int(embedding_params["E"]) - 1) * int(embedding_params["tau"])
    assert np.isnan(velocity_ds["whiplash_index"].values[-1])


def test_save_load_velocity_round_trip(
    tmp_path: Path,
    synthetic_ts: xr.DataArray,
    embedding_params: dict[str, float],
) -> None:
    velocity_ds = compute_smap_jacobian(
        synthetic_ts,
        E=int(embedding_params["E"]),
        tau=int(embedding_params["tau"]),
        theta=float(embedding_params["theta"]),
    )

    out_path = save_velocity_field(velocity_ds, "test_region", output_dir=tmp_path)
    assert out_path.exists()

    loaded = load_velocity_field("test_region", input_dir=tmp_path)
    assert set(velocity_ds.data_vars).issubset(set(loaded.data_vars))
    assert loaded.sizes["time"] == velocity_ds.sizes["time"]


def test_seasonal_velocity_climatology_has_36_rows(
    synthetic_ts: xr.DataArray,
    embedding_params: dict[str, float],
) -> None:
    velocity_ds = compute_smap_jacobian(
        synthetic_ts,
        E=int(embedding_params["E"]),
        tau=int(embedding_params["tau"]),
        theta=float(embedding_params["theta"]),
    )
    clim = seasonal_velocity_climatology(velocity_ds)

    assert len(clim) == 36
    assert clim["dekad"].tolist() == list(range(1, 37))


def test_classify_whiplash_threshold_logic() -> None:
    time = pd.date_range("2001-01-01", periods=8, freq="10D")
    dekad = _compute_dekad(time)

    whiplash = np.array([0.6, 0.7, 2.2, 0.4, 0.5, 2.5, 0.8, 0.9], dtype=float)
    ds = xr.Dataset(
        data_vars={
            "whiplash_index": ("time", whiplash),
            "speed_observed": ("time", np.ones_like(whiplash)),
        },
        coords={"time": time},
    )

    rows = []
    for d in range(1, 37):
        rows.append(
            {
                "dekad": d,
                "speed_mean": 1.0,
                "speed_std": 0.1,
                "whiplash_mean": 0.5 if d in dekad else 0.0,
                "whiplash_std": 0.4 if d in dekad else 0.1,
                "n_years": 5,
            }
        )
    climatology = pd.DataFrame(rows)

    detected = classify_whiplash(ds, climatology, threshold_sigma=2.0)
    assert detected.dtype == bool
    assert detected.sum() >= 1


def test_compute_reversal_window_dates() -> None:
    event = {
        "drought_period": ["2010-10-01", "2011-06-30"],
        "flood_period": ["2011-10-01", "2011-12-31"],
    }
    start, end = compute_reversal_window(event, padding_dekads=3)

    assert start == pd.Timestamp("2011-05-31")
    assert end == pd.Timestamp("2011-10-31")


def test_generate_validation_summary_outputs_columns_and_non_detection_flagging() -> None:
    time = pd.date_range("2011-01-01", periods=12, freq="10D")
    whiplash = np.array([0.2, 0.3, 0.4, 0.35, 0.45, 0.5, 0.4, 0.35, 0.3, 0.25, 0.2, 0.1], dtype=float)

    velocity_ds = xr.Dataset(
        data_vars={
            "whiplash_index": ("time", whiplash),
            "speed_observed": ("time", np.ones_like(whiplash)),
        },
        coords={"time": time},
    )

    climatology = pd.DataFrame(
        {
            "dekad": np.arange(1, 37),
            "speed_mean": np.ones(36),
            "speed_std": np.full(36, 0.1),
            "whiplash_mean": np.full(36, 0.4),
            "whiplash_std": np.full(36, 0.2),
            "n_years": np.full(36, 5),
        }
    )

    events = [
        {
            "id": "test_event",
            "name": "Test Event",
            "drought_period": ["2011-02-01", "2011-03-15"],
            "flood_period": ["2011-03-20", "2011-04-10"],
        }
    ]

    summary = generate_validation_summary(
        velocity_datasets={"test_event": velocity_ds},
        climatologies={"test_event": climatology},
        events=events,
        threshold_sigma=2.0,
    )

    expected_cols = {
        "event_id",
        "region",
        "reversal_window_start",
        "reversal_window_end",
        "detected",
        "peak_whiplash",
        "peak_dekad",
        "threshold_2sigma",
        "diagnostic_notes",
    }
    assert expected_cols.issubset(summary.columns)
    assert len(summary) == 1
    assert bool(summary.loc[0, "detected"]) is False
    assert summary.loc[0, "diagnostic_notes"] != ""
