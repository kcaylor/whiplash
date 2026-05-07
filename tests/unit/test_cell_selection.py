"""Unit tests for climatology-stratified cell selection (Feature 007, T010)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from src.diagnostics import select_cells_stratified


@pytest.fixture
def synthetic_regional_dekadal(tmp_path: Path) -> Path:
    """Synthetic regional dekadal NetCDF with a clean wet/dry gradient over lon."""
    lat = np.arange(-2.0, 2.25, 0.25)
    lon = np.arange(36.0, 40.25, 0.25)
    # 36 dekads (~ 1 year): values in kg/m² with a spatial SM gradient.
    time = pd.to_datetime([
        pd.Timestamp(year=2020, month=m, day=d)
        for m in range(1, 13)
        for d in (5, 15, 25)
    ])
    # Mean SM increases with longitude (drier west, wetter east), plus mild seasonal cycle.
    lon_grid, lat_grid = np.meshgrid(lon, lat)
    lon_field = lon_grid.astype("float32")
    mean_field = 50.0 + (lon_field - 36.0) * 20.0  # 50 (dry west) → 134 (wet east).
    season = 10.0 * np.sin(np.linspace(0, 2 * np.pi, len(time))).astype("float32")
    values = (mean_field[None, :, :] + season[:, None, None]).astype("float32")

    da = xr.DataArray(
        values,
        coords={"time": time, "lat": lat, "lon": lon},
        dims=("time", "lat", "lon"),
        name="rootzone_sm",
    )
    ds = da.to_dataset()
    path = tmp_path / "synthetic_region_dekadal.nc"
    ds.to_netcdf(path)
    return path


def test_tercile_partition_balanced(synthetic_regional_dekadal: Path) -> None:
    cells = select_cells_stratified(
        region_id="test_region",
        regional_dekadal_path=synthetic_regional_dekadal,
        cells_per_tercile=3,
        seed=42,
    )
    # With 17 × 17 cells split into 3 terciles, we should get 3 from each.
    counts = {t: sum(1 for c in cells if c.tercile == t) for t in ("dry", "mid", "wet")}
    assert counts["dry"] == 3
    assert counts["mid"] == 3
    assert counts["wet"] == 3
    # And dry cells must actually have lower mean SM than wet cells.
    dry_means = [c.long_term_mean_sm for c in cells if c.tercile == "dry"]
    wet_means = [c.long_term_mean_sm for c in cells if c.tercile == "wet"]
    assert max(dry_means) < min(wet_means)


def test_same_seed_yields_identical_selection(synthetic_regional_dekadal: Path) -> None:
    first = select_cells_stratified(
        region_id="test_region",
        regional_dekadal_path=synthetic_regional_dekadal,
        cells_per_tercile=3,
        seed=42,
    )
    second = select_cells_stratified(
        region_id="test_region",
        regional_dekadal_path=synthetic_regional_dekadal,
        cells_per_tercile=3,
        seed=42,
    )
    assert [(c.lat, c.lon, c.tercile) for c in first] == [(c.lat, c.lon, c.tercile) for c in second]


def test_different_seed_yields_different_selection(synthetic_regional_dekadal: Path) -> None:
    a = select_cells_stratified(
        region_id="test_region",
        regional_dekadal_path=synthetic_regional_dekadal,
        cells_per_tercile=3,
        seed=42,
    )
    b = select_cells_stratified(
        region_id="test_region",
        regional_dekadal_path=synthetic_regional_dekadal,
        cells_per_tercile=3,
        seed=999,
    )
    coords_a = {(c.lat, c.lon) for c in a}
    coords_b = {(c.lat, c.lon) for c in b}
    # Extremely unlikely to draw identical sets from 17 × 17 grid.
    assert coords_a != coords_b


def test_cells_with_too_much_missing_are_excluded(tmp_path: Path) -> None:
    lat = np.arange(-2.0, 2.25, 0.25)
    lon = np.arange(36.0, 40.25, 0.25)
    time = pd.to_datetime([pd.Timestamp(year=2020, month=m, day=d) for m in range(1, 13) for d in (5, 15, 25)])
    lon_grid, _ = np.meshgrid(lon, lat)
    values = (50.0 + (lon_grid.astype("float32") - 36.0) * 20.0)[None, :, :].repeat(len(time), axis=0)
    # Corrupt one specific cell to be >50% NaN (below 80% threshold).
    values[:30, 0, 0] = np.nan  # 30/36 = 83% missing
    da = xr.DataArray(values, coords={"time": time, "lat": lat, "lon": lon}, dims=("time", "lat", "lon"), name="rootzone_sm")
    path = tmp_path / "partial_missing.nc"
    da.to_dataset().to_netcdf(path)

    cells = select_cells_stratified(
        region_id="test_region",
        regional_dekadal_path=path,
        cells_per_tercile=10,
        valid_dekads_threshold_pct=80.0,
        seed=42,
    )
    # The (lat[0], lon[0]) cell must not be in the selection.
    assert not any(abs(c.lat - lat[0]) < 1e-6 and abs(c.lon - lon[0]) < 1e-6 for c in cells)
