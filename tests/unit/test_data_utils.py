"""Unit tests for GLDAS processing utilities."""

from __future__ import annotations

import numpy as np
import pandas as pd
import xarray as xr

from src.data_utils import aggregate_to_dekadal, compute_regional_mean


def test_aggregate_to_dekadal_handles_31_and_28_day_months() -> None:
    """Dekadal aggregation should emit 3 dekads per month with FEWS midpoint days."""
    time = pd.date_range("2021-01-01", "2021-02-28", freq="D")
    ds = xr.Dataset(
        {
            "SoilMoi10_40cm_inst": ("time", np.arange(len(time), dtype=float)),
        },
        coords={"time": time},
    )

    dekadal = aggregate_to_dekadal(ds)

    assert dekadal.sizes["time"] == 6
    out_days = pd.DatetimeIndex(dekadal["time"].values).day.tolist()
    assert out_days == [5, 15, 26, 5, 15, 25]
    out_dekads = dekadal["dekad"].values.tolist()
    assert out_dekads == [1, 2, 3, 1, 2, 3]

    jan_first = float(dekadal["SoilMoi10_40cm_inst"].isel(time=0).item())
    feb_third = float(dekadal["SoilMoi10_40cm_inst"].isel(time=5).item())
    assert np.isclose(jan_first, np.mean(np.arange(0, 10)))
    assert np.isclose(feb_third, np.mean(np.arange(51, 59)))


def test_compute_regional_mean_uses_cosine_weighting() -> None:
    """Regional mean should weight by cos(latitude)."""
    da = xr.DataArray(
        np.array(
            [
                [[10.0, 10.0], [20.0, 20.0]],
            ]
        ),
        dims=("time", "lat", "lon"),
        coords={"time": [pd.Timestamp("2021-01-05")], "lat": [0.0, 60.0], "lon": [36.0, 36.25]},
        name="rootzone_sm",
    )

    mean_ts = compute_regional_mean(da)
    expected = (10.0 * 2.0 + 20.0 * 1.0) / 3.0

    assert mean_ts.dims == ("time",)
    assert np.isclose(float(mean_ts.item()), expected)
