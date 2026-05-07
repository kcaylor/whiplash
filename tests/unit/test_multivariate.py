"""Unit tests for multivariate alignment and CCM significance (Feature 008)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from src.multivariate import _is_ccm_significant, align_multivariate_series


# ---------------------------------------------------------------------------
# Alignment tests (T006)
# ---------------------------------------------------------------------------


@pytest.fixture
def synthetic_sm_netcdf(tmp_path: Path) -> Path:
    """Dekadal SM with 36 time steps, some with NaN."""
    time = pd.date_range("2020-01-05", periods=36, freq="10D")
    values = np.arange(36, dtype="float32") + 100.0
    values[5] = np.nan  # gap at index 5
    da = xr.DataArray(values, coords={"time": time}, dims=("time",), name="rootzone_sm_mean")
    path = tmp_path / "sm_dekadal.nc"
    da.to_dataset().to_netcdf(path)
    return path


@pytest.fixture
def synthetic_precip_csv(tmp_path: Path) -> Path:
    """Monthly precip overlapping with SM range, one gap."""
    time = pd.date_range("2020-01-01", periods=12, freq="MS")
    values = np.arange(12, dtype="float64") * 10.0 + 50.0
    values[2] = np.nan  # gap at March 2020
    df = pd.DataFrame({"time": time, "precip": values})
    path = tmp_path / "precip_monthly.csv"
    df.to_csv(path, index=False)
    return path


@pytest.fixture
def synthetic_pet_csv(tmp_path: Path) -> Path:
    """Monthly PET overlapping with SM range, no gaps."""
    time = pd.date_range("2020-01-01", periods=12, freq="MS")
    values = np.arange(12, dtype="float64") * 5.0 + 30.0
    df = pd.DataFrame({"time": time, "pet": values})
    path = tmp_path / "pet_monthly.csv"
    df.to_csv(path, index=False)
    return path


def test_alignment_drops_nan_rows(
    synthetic_sm_netcdf: Path,
    synthetic_precip_csv: Path,
    synthetic_pet_csv: Path,
) -> None:
    aligned = align_multivariate_series(
        region_id="test",
        sm_path=synthetic_sm_netcdf,
        precip_path=synthetic_precip_csv,
        pet_path=synthetic_pet_csv,
        align_resolution="monthly",
    )
    # March 2020 precip is NaN → that month should be dropped.
    assert aligned["precip"].isna().sum() == 0
    assert aligned["sm"].isna().sum() == 0
    assert aligned["pet"].isna().sum() == 0


def test_alignment_column_names(
    synthetic_sm_netcdf: Path,
    synthetic_precip_csv: Path,
    synthetic_pet_csv: Path,
) -> None:
    aligned = align_multivariate_series(
        region_id="test",
        sm_path=synthetic_sm_netcdf,
        precip_path=synthetic_precip_csv,
        pet_path=synthetic_pet_csv,
        align_resolution="monthly",
    )
    assert list(aligned.columns) == ["time", "sm", "precip", "pet"]


def test_alignment_time_sorted_unique(
    synthetic_sm_netcdf: Path,
    synthetic_precip_csv: Path,
    synthetic_pet_csv: Path,
) -> None:
    aligned = align_multivariate_series(
        region_id="test",
        sm_path=synthetic_sm_netcdf,
        precip_path=synthetic_precip_csv,
        pet_path=synthetic_pet_csv,
        align_resolution="monthly",
    )
    times = pd.DatetimeIndex(aligned["time"])
    assert times.is_monotonic_increasing
    assert times.is_unique


def test_alignment_saves_csv(
    tmp_path: Path,
    synthetic_sm_netcdf: Path,
    synthetic_precip_csv: Path,
    synthetic_pet_csv: Path,
) -> None:
    out = tmp_path / "aligned.csv"
    align_multivariate_series(
        region_id="test",
        sm_path=synthetic_sm_netcdf,
        precip_path=synthetic_precip_csv,
        pet_path=synthetic_pet_csv,
        output_path=out,
        align_resolution="monthly",
    )
    assert out.exists()
    df = pd.read_csv(out)
    assert "sm" in df.columns


# ---------------------------------------------------------------------------
# CCM significance criterion tests (T008)
# ---------------------------------------------------------------------------


def test_significant_monotonic_above_threshold() -> None:
    rhos = [0.1, 0.15, 0.22, 0.28, 0.33, 0.38, 0.42]
    assert _is_ccm_significant(rhos, rho_threshold=0.3) is True


def test_not_significant_below_threshold() -> None:
    rhos = [0.05, 0.08, 0.12, 0.15, 0.18, 0.22, 0.25]
    assert _is_ccm_significant(rhos, rho_threshold=0.3) is False


def test_not_significant_flat_series() -> None:
    rhos = [0.35, 0.34, 0.33, 0.32, 0.31, 0.30, 0.29]  # decreasing
    assert _is_ccm_significant(rhos, rho_threshold=0.3) is False


def test_significant_with_one_non_monotonic_step() -> None:
    rhos = [0.1, 0.15, 0.14, 0.22, 0.28, 0.33, 0.40]  # one dip at index 2
    assert _is_ccm_significant(rhos, rho_threshold=0.3, allow_non_monotonic_steps=1) is True


def test_not_significant_with_two_non_monotonic_steps() -> None:
    rhos = [0.1, 0.15, 0.14, 0.22, 0.20, 0.33, 0.40]  # two dips
    assert _is_ccm_significant(rhos, rho_threshold=0.3, allow_non_monotonic_steps=1) is False


def test_empty_series_not_significant() -> None:
    assert _is_ccm_significant([], rho_threshold=0.3) is False
