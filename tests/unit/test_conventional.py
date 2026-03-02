"""Unit tests for conventional benchmark methods."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.conventional import (
    _rolling_accumulation,
    compare_methods,
    compute_spei,
    compute_spi,
    detect_spi_transitions,
    percentile_threshold_detection,
)


@pytest.fixture
def synthetic_precip() -> pd.Series:
    n = 540  # 45 years of monthly data
    idx = pd.date_range("1980-01-01", periods=n, freq="MS")
    t = np.arange(n)
    rng = np.random.default_rng(11)
    signal = 80.0 + 35.0 * np.sin(2.0 * np.pi * t / 12.0)
    noise = rng.normal(0.0, 8.0, n)
    values = np.maximum(signal + noise, 0.0)
    return pd.Series(values, index=idx, name="precip")


@pytest.fixture
def synthetic_pet(synthetic_precip: pd.Series) -> pd.Series:
    idx = synthetic_precip.index
    t = np.arange(len(idx))
    rng = np.random.default_rng(13)
    seasonal = 58.0 + 12.0 * np.sin(2.0 * np.pi * (t + 2) / 12.0)
    noise = rng.normal(0.0, 4.0, len(idx))
    values = np.maximum(seasonal + noise, 0.0)
    return pd.Series(values, index=idx, name="pet")


@pytest.fixture
def mock_events() -> list[dict]:
    return [
        {
            "id": "region_a",
            "name": "Region A",
            "drought_period": ["2010-01-01", "2010-04-01"],
            "flood_period": ["2010-07-01", "2010-09-01"],
            "peak_flood_date": "2010-08-01",
            "normal_comparison": {"year": 2012},
        },
        {
            "id": "region_b",
            "name": "Region B",
            "drought_period": ["2016-01-01", "2016-03-01"],
            "flood_period": ["2016-06-01", "2016-08-01"],
            "peak_flood_date": "2016-07-01",
            "normal_comparison": {"year": 2014},
        },
    ]


def test_compute_spi_standardized_properties(synthetic_precip: pd.Series) -> None:
    spi = compute_spi(synthetic_precip, accumulation_months=[1, 3, 6])
    assert set(spi.columns) == {"spi_1", "spi_3", "spi_6"}

    valid = spi["spi_3"].dropna()
    assert abs(float(valid.mean())) < 0.25
    assert 0.6 < float(valid.std()) < 1.4
    assert spi["spi_3"].notna().mean() > 0.95


def test_compute_spi_zero_inflation_and_accumulation_nan_count(synthetic_precip: pd.Series) -> None:
    arid = synthetic_precip.copy()
    arid.iloc[::2] = 0.0

    spi = compute_spi(arid, accumulation_months=[1, 3], min_nonzero=10)
    assert spi["spi_1"].notna().sum() > 0
    assert spi["spi_3"].isna().iloc[:2].all()
    assert spi["spi_3"].isna().sum() >= 2


def test_compute_spi_short_series_raises() -> None:
    idx = pd.date_range("2010-01-01", periods=12, freq="MS")
    precip = pd.Series(np.ones(12), index=idx)
    with pytest.raises(ValueError, match="at least 24 months"):
        compute_spi(precip)


def test_compute_spei_standardized_and_negative_water_balance(
    synthetic_precip: pd.Series,
    synthetic_pet: pd.Series,
) -> None:
    spei = compute_spei(synthetic_precip, synthetic_pet, accumulation_months=[1, 3, 6])
    assert set(spei.columns) == {"spei_1", "spei_3", "spei_6"}
    assert spei["spei_3"].notna().mean() > 0.95

    valid = spei["spei_1"].dropna()
    assert abs(float(valid.mean())) < 0.4
    assert 0.6 < float(valid.std()) < 1.5


def test_compute_spei_time_alignment_and_fit_failure() -> None:
    idx_p = pd.date_range("1980-01-01", periods=120, freq="MS")
    idx_e = pd.date_range("1990-01-01", periods=120, freq="MS")
    precip = pd.Series(np.full(120, 30.0), index=idx_p)
    pet = pd.Series(np.full(120, 35.0), index=idx_e)

    with pytest.raises(ValueError, match="non-overlapping"):
        compute_spei(precip, pet)

    idx = pd.date_range("1980-01-01", periods=240, freq="MS")
    flat_p = pd.Series(np.full(240, 20.0), index=idx)
    flat_pet = pd.Series(np.full(240, 20.0), index=idx)
    spei = compute_spei(flat_p, flat_pet, accumulation_months=[1])
    assert spei["spei_1"].isna().all()


def test_percentile_threshold_detection_and_transitions() -> None:
    idx = pd.date_range("2000-01-01", periods=60, freq="10D")
    values = np.concatenate(
        [
            np.full(15, 90.0),
            np.full(10, 20.0),  # drought block
            np.full(5, 55.0),
            np.full(10, 105.0),  # flood block
            np.full(20, 70.0),
        ]
    )
    sm = pd.Series(values, index=idx, name="region_a")

    res = percentile_threshold_detection(sm, drought_pct=10.0, flood_pct=90.0, transition_window_dekads=6)
    classification = res["classification"]
    pct = res["percentile_values"]

    assert pct.between(0.0, 100.0).all()
    assert {"drought", "normal", "flood"}.issuperset(set(classification.unique()))
    assert len(res["transitions"]) >= 1


def test_percentile_threshold_detection_multiple_windows() -> None:
    idx = pd.date_range("2001-01-01", periods=50, freq="10D")
    vals = np.concatenate([np.full(20, 20.0), np.full(5, 70.0), np.full(10, 100.0), np.full(15, 60.0)])
    sm = pd.Series(vals, index=idx, name="region_a")

    counts = []
    for window in (3, 6, 9):
        res = percentile_threshold_detection(sm, transition_window_dekads=window)
        counts.append(len(res["transitions"]))
    assert counts[0] <= counts[1] <= counts[2]


def test_detect_spi_transitions_finds_known_crossing() -> None:
    idx = pd.date_range("2005-01-01", periods=24, freq="MS")
    values = np.array(
        [
            -0.2,
            -1.3,
            -1.5,
            -0.8,
            0.1,
            1.2,
            1.4,
            0.7,
            -0.1,
            -0.2,
            0.0,
            0.3,
            -0.4,
            -0.6,
            -1.2,
            -0.7,
            0.5,
            1.3,
            1.1,
            0.2,
            0.0,
            -0.1,
            -0.2,
            0.1,
        ]
    )
    spi = pd.Series(values, index=idx)
    transitions = detect_spi_transitions(spi, method_name="spi_3", transition_window_months=6)
    assert len(transitions) >= 2
    assert all(t["method"] == "spi_3" for t in transitions)


def test_compare_methods_hit_miss_false_alarm_lead_and_seasonal_counts(mock_events: list[dict]) -> None:
    method_transitions = {
        "spi_3": [
            {
                "method": "spi_3",
                "region_id": "region_a",
                "drought_start": pd.Timestamp("2010-02-01"),
                "drought_end": pd.Timestamp("2010-04-01"),
                "flood_start": pd.Timestamp("2010-07-15"),
                "flood_end": pd.Timestamp("2010-08-15"),
                "peak_severity": 2.0,
            },
            {
                "method": "spi_3",
                "region_id": "region_a",
                "drought_start": pd.Timestamp("2012-06-01"),
                "drought_end": pd.Timestamp("2012-06-20"),
                "flood_start": pd.Timestamp("2012-07-10"),
                "flood_end": pd.Timestamp("2012-07-20"),
                "peak_severity": 1.4,
            },
        ],
        "percentile": [
            {
                "method": "percentile",
                "region_id": "region_a",
                "drought_start": pd.Timestamp("2011-01-01"),
                "drought_end": pd.Timestamp("2011-02-01"),
                "flood_start": pd.Timestamp("2011-03-01"),
                "flood_end": pd.Timestamp("2011-04-01"),
                "peak_severity": 40.0,
            }
        ],
    }

    normal_years = {"region_a": 2012, "region_b": 2014}
    comparison = compare_methods(method_transitions, mock_events, normal_years)

    assert set(["event_id", "method", "hit", "false_alarm_count", "lead_time_dekads", "seasonal_false_positive_count"]).issubset(
        comparison.columns
    )

    row_hit = comparison[(comparison["event_id"] == "region_a") & (comparison["method"] == "spi_3")].iloc[0]
    assert bool(row_hit["hit"]) is True
    assert float(row_hit["lead_time_dekads"]) > 0.0
    assert int(row_hit["false_alarm_count"]) >= 0
    assert int(row_hit["seasonal_false_positive_count"]) >= 1

    row_miss = comparison[(comparison["event_id"] == "region_b") & (comparison["method"] == "percentile")].iloc[0]
    assert bool(row_miss["hit"]) is False
    assert pd.isna(row_miss["lead_time_dekads"])
    assert isinstance(row_miss["diagnostic_notes"], str)


def test_rolling_accumulation_contract(synthetic_precip: pd.Series) -> None:
    out = _rolling_accumulation(synthetic_precip, window=6)
    assert out.index.equals(synthetic_precip.index)
    assert out.isna().iloc[:5].all()
    assert out.notna().iloc[6:].all()
