"""Conventional drought/flood index benchmarking utilities."""

from __future__ import annotations

from collections.abc import Iterable

import numpy as np
import pandas as pd
import xarray as xr
from scipy.stats import fisk, gamma, norm

from src.velocity import compute_reversal_window

__all__ = [
    "compute_spi",
    "compute_spei",
    "percentile_threshold_detection",
    "detect_spi_transitions",
    "compare_methods",
]


def _as_monthly_series(series: pd.Series, name: str) -> pd.Series:
    if not isinstance(series, pd.Series):
        raise ValueError(f"{name} must be a pandas Series.")
    if not isinstance(series.index, pd.DatetimeIndex):
        raise ValueError(f"{name} must have a DatetimeIndex.")

    out = series.copy().sort_index().astype(float)
    out.index = pd.DatetimeIndex(out.index).tz_localize(None)
    return out


def _rolling_accumulation(monthly_series: pd.Series, window: int) -> pd.Series:
    """Compute trailing N-month rolling sum."""
    win = int(window)
    if win < 1:
        raise ValueError("window must be >= 1.")
    series = _as_monthly_series(monthly_series, "monthly_series")
    return series.rolling(window=win, min_periods=win).sum()


def _fit_gamma_spi(values: np.ndarray, min_nonzero: int = 10) -> tuple[float, float, float] | None:
    """Fit gamma distribution with zero-inflation for one calendar month."""
    data = np.asarray(values, dtype=float)
    data = data[np.isfinite(data)]
    if data.size == 0:
        return None

    nonzero = data[data > 0.0]
    if nonzero.size < int(min_nonzero):
        return None

    q = float(np.mean(data <= 0.0))
    try:
        shape, _loc, scale = gamma.fit(nonzero, floc=0.0)
    except Exception:
        return None

    if not np.isfinite(shape) or not np.isfinite(scale) or shape <= 0.0 or scale <= 0.0:
        return None
    return q, float(shape), float(scale)


def _fit_fisk_spei(values: np.ndarray) -> tuple[float, float, float] | None:
    """Fit log-logistic distribution (scipy.stats.fisk) for one calendar month."""
    data = np.asarray(values, dtype=float)
    data = data[np.isfinite(data)]
    if data.size < 4:
        return None
    if np.nanstd(data) <= 0.0:
        return None

    try:
        c, loc, scale = fisk.fit(data)
    except Exception:
        return None

    if not np.isfinite(c) or not np.isfinite(loc) or not np.isfinite(scale) or c <= 0.0 or scale <= 0.0:
        return None
    return float(c), float(loc), float(scale)


def _coerce_windows(accumulation_months: Iterable[int]) -> list[int]:
    values = sorted({int(w) for w in accumulation_months})
    if not values or any(v < 1 for v in values):
        raise ValueError("accumulation_months must contain positive integers.")
    return values


def compute_spi(
    precip_monthly: pd.Series,
    accumulation_months: list[int] = [1, 3, 6],
    min_nonzero: int = 10,
) -> pd.DataFrame:
    """Compute SPI at multiple accumulation windows from monthly precipitation."""
    precip = _as_monthly_series(precip_monthly, "precip_monthly")
    if len(precip) < 24:
        raise ValueError("precip_monthly must have at least 24 months of data.")

    windows = _coerce_windows(accumulation_months)
    out = pd.DataFrame(index=precip.index)

    for window in windows:
        accum = _rolling_accumulation(precip, window)
        spi = np.full(len(accum), np.nan, dtype=float)

        for month in range(1, 13):
            month_mask = (accum.index.month == month) & np.isfinite(accum.values)
            if not np.any(month_mask):
                continue

            month_vals = accum.values[month_mask]
            fit = _fit_gamma_spi(month_vals, min_nonzero=min_nonzero)
            if fit is None:
                continue

            q, shape, scale = fit
            x = month_vals
            h = np.where(
                x <= 0.0,
                q,
                q + (1.0 - q) * gamma.cdf(x, a=shape, loc=0.0, scale=scale),
            )
            h = np.clip(h, 1e-6, 1.0 - 1e-6)
            spi[month_mask] = norm.ppf(h)

        out[f"spi_{window}"] = spi

    return out


def compute_spei(
    precip_monthly: pd.Series,
    pet_monthly: pd.Series,
    accumulation_months: list[int] = [1, 3, 6],
) -> pd.DataFrame:
    """Compute SPEI at multiple accumulation windows from precipitation and PET."""
    precip = _as_monthly_series(precip_monthly, "precip_monthly")
    pet = _as_monthly_series(pet_monthly, "pet_monthly")

    overlap = precip.index.intersection(pet.index)
    if overlap.empty:
        raise ValueError("precip and PET series have non-overlapping time indices.")

    precip = precip.reindex(overlap)
    pet = pet.reindex(overlap)
    if len(overlap) < 24:
        raise ValueError("SPEI requires at least 24 overlapping monthly timesteps.")

    water_balance = precip - pet
    windows = _coerce_windows(accumulation_months)
    out = pd.DataFrame(index=overlap)

    for window in windows:
        accum = _rolling_accumulation(water_balance, window)
        spei = np.full(len(accum), np.nan, dtype=float)

        for month in range(1, 13):
            month_mask = (accum.index.month == month) & np.isfinite(accum.values)
            if not np.any(month_mask):
                continue

            month_vals = accum.values[month_mask]
            fit = _fit_fisk_spei(month_vals)
            if fit is None:
                continue

            c, loc, scale = fit
            f = fisk.cdf(month_vals, c=c, loc=loc, scale=scale)
            f = np.clip(f, 1e-6, 1.0 - 1e-6)
            spei[month_mask] = norm.ppf(f)

        out[f"spei_{window}"] = spei

    return out


def _contiguous_runs(mask: np.ndarray) -> list[tuple[int, int]]:
    runs: list[tuple[int, int]] = []
    if mask.size == 0:
        return runs

    start = None
    for idx, flag in enumerate(mask):
        if flag and start is None:
            start = idx
        elif not flag and start is not None:
            runs.append((start, idx - 1))
            start = None
    if start is not None:
        runs.append((start, len(mask) - 1))
    return runs


def percentile_threshold_detection(
    sm_dekadal: pd.Series,
    drought_pct: float = 10.0,
    flood_pct: float = 90.0,
    transition_window_dekads: int = 6,
) -> dict:
    """Detect compound transitions using percentile-based soil moisture thresholds."""
    sm = _as_monthly_series(sm_dekadal, "sm_dekadal")
    if not (0.0 <= float(drought_pct) < float(flood_pct) <= 100.0):
        raise ValueError("drought_pct and flood_pct must satisfy 0 <= drought_pct < flood_pct <= 100.")

    percentiles = sm.rank(pct=True, method="average") * 100.0
    classification = pd.Series("normal", index=sm.index, dtype=object)
    classification.loc[percentiles < float(drought_pct)] = "drought"
    classification.loc[percentiles > float(flood_pct)] = "flood"

    drought_mask = classification.values == "drought"
    flood_mask = classification.values == "flood"
    drought_runs = _contiguous_runs(drought_mask)
    flood_runs = _contiguous_runs(flood_mask)

    transitions: list[dict] = []
    used_flood_run = set()
    max_gap = int(transition_window_dekads)

    for d_start, d_end in drought_runs:
        matched = None
        for run_idx, (f_start, f_end) in enumerate(flood_runs):
            if run_idx in used_flood_run:
                continue
            if f_start <= d_end:
                continue
            if (f_start - d_end) <= max_gap:
                matched = (run_idx, f_start, f_end)
                break
            if f_start - d_end > max_gap:
                break

        if matched is None:
            continue

        run_idx, f_start, f_end = matched
        used_flood_run.add(run_idx)

        drought_min = float(np.nanmin(percentiles.iloc[d_start : d_end + 1]))
        flood_max = float(np.nanmax(percentiles.iloc[f_start : f_end + 1]))
        peak_severity = max(float(drought_pct - drought_min), float(flood_max - flood_pct))

        transitions.append(
            {
                "method": "percentile",
                "region_id": str(sm.name) if sm.name else "unknown",
                "drought_start": sm.index[d_start],
                "drought_end": sm.index[d_end],
                "flood_start": sm.index[f_start],
                "flood_end": sm.index[f_end],
                "transition_window_dekads": int(transition_window_dekads),
                "peak_severity": float(peak_severity),
            }
        )

    return {
        "classification": classification,
        "percentile_values": percentiles,
        "transitions": transitions,
    }


def detect_spi_transitions(
    spi_series: pd.Series,
    drought_threshold: float = -1.0,
    wet_threshold: float = 1.0,
    transition_window_months: int = 6,
    method_name: str = "spi",
) -> list[dict]:
    """Detect drought-to-flood transitions from SPI/SPEI series."""
    spi = _as_monthly_series(spi_series, "spi_series")

    drought_mask = np.isfinite(spi.values) & (spi.values < float(drought_threshold))
    wet_mask = np.isfinite(spi.values) & (spi.values > float(wet_threshold))
    drought_runs = _contiguous_runs(drought_mask)
    wet_runs = _contiguous_runs(wet_mask)

    transitions: list[dict] = []
    used_wet = set()
    max_gap = int(transition_window_months)

    for d_start, d_end in drought_runs:
        match = None
        for run_idx, (w_start, w_end) in enumerate(wet_runs):
            if run_idx in used_wet:
                continue
            if w_start <= d_end:
                continue
            if (w_start - d_end) <= max_gap:
                match = (run_idx, w_start, w_end)
                break
            if w_start - d_end > max_gap:
                break

        if match is None:
            continue

        run_idx, w_start, w_end = match
        used_wet.add(run_idx)

        section = spi.iloc[d_start : w_end + 1]
        peak_severity = float(np.nanmax(np.abs(section.values))) if np.isfinite(section.values).any() else np.nan

        transitions.append(
            {
                "method": method_name,
                "drought_start": spi.index[d_start],
                "drought_end": spi.index[d_end],
                "flood_start": spi.index[w_start],
                "flood_end": spi.index[w_end],
                "transition_window_months": int(transition_window_months),
                "peak_severity": peak_severity,
            }
        )

    return transitions


def _transition_time(transition: dict) -> pd.Timestamp:
    for key in ("flood_start", "drought_end", "drought_start"):
        if key in transition and transition[key] is not None:
            return pd.Timestamp(transition[key]).tz_localize(None)
    return pd.Timestamp("NaT")


def _transition_interval(transition: dict) -> tuple[pd.Timestamp, pd.Timestamp]:
    start = pd.Timestamp(
        transition.get("drought_start")
        or transition.get("drought_end")
        or transition.get("flood_start")
        or transition.get("flood_end")
    ).tz_localize(None)
    end = pd.Timestamp(
        transition.get("flood_end")
        or transition.get("flood_start")
        or transition.get("drought_end")
        or transition.get("drought_start")
    ).tz_localize(None)
    if end < start:
        start, end = end, start
    return start, end


def _filter_transitions_for_event(transitions: list[dict], event_id: str) -> list[dict]:
    out: list[dict] = []
    for transition in transitions:
        region_id = transition.get("region_id")
        if region_id is None or str(region_id) == str(event_id):
            out.append(transition)
    return out


def compare_methods(
    method_transitions: dict[str, list[dict]],
    events: list[dict],
    normal_years: dict[str, int],
) -> pd.DataFrame:
    """Compare method detection performance against documented events."""
    if not isinstance(method_transitions, dict) or not method_transitions:
        raise ValueError("method_transitions must be a non-empty mapping.")

    method_names = sorted(method_transitions.keys())
    event_windows = {}
    for event in events:
        event_id = str(event.get("id", ""))
        if not event_id:
            continue
        event_windows[event_id] = compute_reversal_window(event)

    all_windows = list(event_windows.values())
    rows: list[dict[str, object]] = []

    for event in events:
        event_id = str(event.get("id", ""))
        if not event_id:
            continue

        window_start, window_end = event_windows[event_id]
        impact_date = pd.Timestamp(
            event.get("peak_flood_date")
            or event.get("peak_drought_date")
            or event.get("flood_period", [None, None])[0]
        ).tz_localize(None)
        normal_year = int(normal_years.get(event_id, event.get("normal_comparison", {}).get("year", impact_date.year)))

        onset_month = pd.Timestamp(event.get("flood_period", [impact_date, impact_date])[0]).month
        seasonal_months = {((onset_month - 2) % 12) + 1, onset_month, (onset_month % 12) + 1}

        for method in method_names:
            transitions = _filter_transitions_for_event(method_transitions.get(method, []), event_id)
            intervals = []
            for transition in transitions:
                try:
                    interval = _transition_interval(transition)
                except Exception:
                    continue
                intervals.append(interval)
            times = [interval[0] for interval in intervals]

            in_window = [
                interval[0]
                for interval in intervals
                if interval[0] <= window_end and interval[1] >= window_start
            ]
            hit = len(in_window) > 0
            detection_time = min(in_window) if in_window else pd.NaT

            if hit and pd.notna(detection_time) and pd.notna(impact_date):
                lead_time = float((impact_date - detection_time).days / 10.0)
            else:
                lead_time = np.nan

            false_alarm_count = 0
            for interval_start, interval_end in intervals:
                overlaps_any = any(interval_start <= end and interval_end >= start for start, end in all_windows)
                if not overlaps_any:
                    false_alarm_count += 1

            seasonal_false_positive_count = 0
            for interval_start, _interval_end in intervals:
                if int(interval_start.year) == normal_year and int(interval_start.month) in seasonal_months:
                    seasonal_false_positive_count += 1

            if hit:
                diagnostic = ""
            elif not transitions:
                diagnostic = "No transitions were detected for this method/region."
            else:
                diagnostic = "Transitions detected, but none fell inside the documented reversal window."

            rows.append(
                {
                    "event_id": event_id,
                    "method": method,
                    "hit": bool(hit),
                    "false_alarm_count": int(false_alarm_count),
                    "lead_time_dekads": lead_time,
                    "seasonal_false_positive_count": int(seasonal_false_positive_count),
                    "diagnostic_notes": diagnostic,
                }
            )

    return pd.DataFrame(rows)
