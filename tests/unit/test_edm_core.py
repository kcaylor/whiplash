"""Unit tests for embedding calibration core functions."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import xarray as xr
import yaml

from src.edm_core import (
    _select_parsimonious_E,
    _ts_to_pyedm_df,
    calibrate_region,
    load_embedding_results,
    load_skill_curves,
    optimize_embedding,
    reconstruct_attractor,
    save_embedding_results,
    save_skill_curves,
    smap_nonlinearity_test,
)


def _sinusoidal_ts(n: int = 180, freq: float = 12.0) -> xr.DataArray:
    time = pd.date_range("2000-01-01", periods=n, freq="10D")
    values = np.sin(2.0 * np.pi * np.arange(n) / freq)
    return xr.DataArray(values, dims=("time",), coords={"time": time}, name="rootzone_sm_mean")


def _white_noise_ts(n: int = 180, seed: int = 7) -> xr.DataArray:
    rng = np.random.default_rng(seed)
    time = pd.date_range("2000-01-01", periods=n, freq="10D")
    values = rng.standard_normal(n)
    return xr.DataArray(values, dims=("time",), coords={"time": time}, name="rootzone_sm_mean")


def test_ts_to_pyedm_df_valid_conversion() -> None:
    ts = _sinusoidal_ts(n=20)
    df, dt_index = _ts_to_pyedm_df(ts)

    assert df.columns.tolist() == ["Time", "value"]
    assert df["Time"].tolist() == list(range(1, 21))
    assert len(dt_index) == 20
    assert isinstance(dt_index, pd.DatetimeIndex)


def test_ts_to_pyedm_df_nan_raises() -> None:
    ts = _sinusoidal_ts(n=15).copy()
    ts[3] = np.nan
    with pytest.raises(ValueError, match="contains 1 NaN values"):
        _ts_to_pyedm_df(ts)


def test_ts_to_pyedm_df_missing_time_raises() -> None:
    ts = xr.DataArray(np.array([1.0, 2.0, 3.0]), dims=("x",), coords={"x": [0, 1, 2]})
    with pytest.raises(ValueError, match="must have a 'time' coordinate"):
        _ts_to_pyedm_df(ts)


def test_ts_to_pyedm_df_empty_raises() -> None:
    ts = xr.DataArray(np.array([]), dims=("time",), coords={"time": []})
    with pytest.raises(ValueError, match="empty"):
        _ts_to_pyedm_df(ts)


def test_select_parsimonious_E_uses_smallest_in_plateau() -> None:
    optimal_e, plateau, low_skill = _select_parsimonious_E(
        rho_values=[0.70, 0.80, 0.84, 0.83],
        E_values=[1, 2, 3, 4],
        threshold=0.05,
    )
    assert optimal_e == 2
    assert plateau == [2, 3, 4]
    assert low_skill is False


def test_select_parsimonious_E_plateau_and_low_skill_warning() -> None:
    optimal_e, plateau, low_skill = _select_parsimonious_E(
        rho_values=[0.25, 0.29, 0.27, 0.22],
        E_values=[1, 2, 3, 4],
        threshold=0.05,
    )
    assert optimal_e == 1
    assert plateau == [1, 2, 3]
    assert low_skill is True


def test_optimize_embedding_sinusoid_expected_skill() -> None:
    ts = _sinusoidal_ts(n=240)
    result = optimize_embedding(ts)

    assert 2 <= result["optimal_E"] <= 4
    assert result["peak_rho"] > 0.5
    assert result["optimal_E"] in result["plateau_range"]


def test_optimize_embedding_white_noise_low_rho() -> None:
    ts = _white_noise_ts(n=240, seed=21)
    result = optimize_embedding(ts)
    assert result["peak_rho"] < 0.5


def test_optimize_embedding_result_contract_shape() -> None:
    ts = _sinusoidal_ts(n=240)
    result = optimize_embedding(ts)

    required_keys = {
        "optimal_E",
        "optimal_tau",
        "peak_rho",
        "mae_at_optimal_E",
        "plateau_range",
        "low_skill_warning",
        "skill_curves",
    }
    assert required_keys.issubset(result.keys())

    e_sweep = result["skill_curves"]["E_sweep"]
    tau_sweep = result["skill_curves"]["tau_sweep"]
    assert set(["E", "rho"]).issubset(e_sweep.columns)
    assert len(e_sweep) == 10
    assert set(["tau", "rho"]).issubset(tau_sweep.columns)
    assert len(tau_sweep) == 3


def test_optimize_embedding_short_series_raises() -> None:
    ts = _sinusoidal_ts(n=15)
    with pytest.raises(ValueError, match="insufficient"):
        optimize_embedding(ts, E_range=range(1, 11))


def test_smap_nonlinearity_test_contract() -> None:
    ts = _sinusoidal_ts(n=200)
    result = smap_nonlinearity_test(ts, E=3, tau=1)

    assert {"optimal_theta", "nonlinearity_confirmed", "theta_sweep"}.issubset(result.keys())
    theta_sweep = result["theta_sweep"]
    assert set(["Theta", "rho"]).issubset(theta_sweep.columns)
    assert len(theta_sweep) >= 9
    assert isinstance(result["nonlinearity_confirmed"], bool)


def test_smap_nonlinearity_test_nan_raises() -> None:
    ts = _sinusoidal_ts(n=120).copy()
    ts[5] = np.nan
    with pytest.raises(ValueError, match="NaN"):
        smap_nonlinearity_test(ts, E=3, tau=1)


def test_reconstruct_attractor_shape_and_indices() -> None:
    ts = _sinusoidal_ts(n=120)
    coords, time_idx, month_idx = reconstruct_attractor(ts, E=3, tau=1)

    assert coords.shape == (120 - 2, 3)
    assert len(time_idx) == coords.shape[0]
    assert len(month_idx) == coords.shape[0]
    assert np.all((month_idx >= 1) & (month_idx <= 12))


def test_reconstruct_attractor_too_short_raises() -> None:
    ts = _sinusoidal_ts(n=4)
    with pytest.raises(ValueError, match="insufficient"):
        reconstruct_attractor(ts, E=6, tau=1)


def test_reconstruct_attractor_nan_raises() -> None:
    ts = _sinusoidal_ts(n=50).copy()
    ts[0] = np.nan
    with pytest.raises(ValueError, match="NaN"):
        reconstruct_attractor(ts, E=3, tau=1)


def test_persistence_round_trip_yaml_and_skill_curves(tmp_path: Path) -> None:
    ts = _sinusoidal_ts(n=200)
    result = calibrate_region(ts, region_id="east_africa_2010_2011")
    results_map = {result["region_id"]: result}

    yaml_path = tmp_path / "embedding_results.yaml"
    save_embedding_results(results_map, output_path=yaml_path)
    assert yaml_path.exists()

    payload = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
    assert "metadata" in payload
    assert "results" in payload

    loaded = load_embedding_results(yaml_path)
    loaded_region = loaded[result["region_id"]]
    for field in (
        "optimal_E",
        "optimal_tau",
        "optimal_theta",
        "peak_rho",
        "mae_at_optimal_E",
        "nonlinearity_confirmed",
        "plateau_range",
        "low_skill_warning",
    ):
        assert field in loaded_region

    curves_path = tmp_path / "embedding_skill_curves.nc"
    save_skill_curves(results_map, output_path=curves_path)
    assert curves_path.exists()

    curves_ds = load_skill_curves(curves_path)
    for variable in ("rho_E", "mae_E", "rho_tau", "rho_theta"):
        assert variable in curves_ds.data_vars
    for dim in ("region", "E_value", "tau_value", "theta_value"):
        assert dim in curves_ds.dims

    expected_rho = float(result["skill_curves"]["E_sweep"]["rho"].iloc[0])
    actual_rho = float(curves_ds["rho_E"].sel(region=result["region_id"]).isel(E_value=0).item())
    assert np.isclose(actual_rho, np.float32(expected_rho), atol=1e-6, rtol=1e-6)
