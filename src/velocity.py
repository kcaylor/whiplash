"""Velocity field and whiplash metric computation utilities."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pyEDM
import xarray as xr

from src.data_utils import _netcdf_write_options

__all__ = [
    "compute_smap_jacobian",
    "seasonal_velocity_climatology",
    "classify_whiplash",
    "compute_reversal_window",
    "generate_validation_summary",
    "save_velocity_field",
    "load_velocity_field",
]


def _compute_dekad(timestamps: pd.DatetimeIndex | pd.Series | np.ndarray | list) -> np.ndarray:
    """Convert timestamps to calendar dekad indices in [1, 36]."""
    dt_index = pd.DatetimeIndex(timestamps).tz_localize(None)
    month = dt_index.month.to_numpy(dtype=int)
    day = dt_index.day.to_numpy(dtype=int)

    dekad_of_month = np.where(day <= 10, 1, np.where(day <= 20, 2, 3))
    dekad = (month - 1) * 3 + dekad_of_month
    return dekad.astype(int)


def _seasonal_window(target_dekad: int, width: int = 1) -> set[int]:
    """Return the modular seasonal neighborhood around a dekad."""
    target = int(target_dekad)
    window = int(width)
    if target < 1 or target > 36:
        raise ValueError("target_dekad must be in [1, 36].")
    if window < 0:
        raise ValueError("width must be >= 0.")

    return {((target - 1 + offset) % 36) + 1 for offset in range(-window, window + 1)}


def _angle_kahan(a: np.ndarray, b: np.ndarray) -> float:
    """Compute a numerically stable angle between vectors using Kahan's formula."""
    vec_a = np.asarray(a, dtype=float).reshape(-1)
    vec_b = np.asarray(b, dtype=float).reshape(-1)
    if vec_a.shape != vec_b.shape:
        raise ValueError("a and b must have the same shape.")

    norm_a = float(np.linalg.norm(vec_a))
    norm_b = float(np.linalg.norm(vec_b))
    if norm_a <= 0.0 or norm_b <= 0.0:
        return float("nan")

    left = np.linalg.norm(vec_a * norm_b - vec_b * norm_a)
    right = np.linalg.norm(vec_a * norm_b + vec_b * norm_a)
    return float(2.0 * np.arctan2(left, right))


def _build_companion_jacobian(smap_coef_row: np.ndarray, E: int) -> np.ndarray:
    """Reconstruct full E x E Jacobian from first-row S-map coefficients."""
    e_dim = int(E)
    coef = np.asarray(smap_coef_row, dtype=float).reshape(-1)
    if e_dim < 1:
        raise ValueError("E must be >= 1.")
    if coef.size < e_dim:
        raise ValueError("smap_coef_row must have length >= E.")

    jac = np.zeros((e_dim, e_dim), dtype=float)
    jac[0, :] = coef[:e_dim]
    for idx in range(1, e_dim):
        jac[idx, idx - 1] = 1.0
    return jac


def _build_embedded_df(ts: xr.DataArray, E: int, tau: int) -> pd.DataFrame:
    """Construct a delay-embedded DataFrame for pyEDM `embedded=True` usage."""
    if "time" not in ts.coords:
        raise ValueError("Input series must include a 'time' coordinate.")
    if int(E) < 1:
        raise ValueError("E must be >= 1.")
    if int(tau) < 1:
        raise ValueError("tau must be >= 1.")

    values = np.asarray(ts.values, dtype=float).reshape(-1)
    if np.isnan(values).any():
        n_nan = int(np.isnan(values).sum())
        raise ValueError(f"Input series contains {n_nan} NaN values. Gap-free data required.")

    n_points = len(values)
    e_dim = int(E)
    delay = int(tau)
    min_required = 2 * e_dim * delay
    if n_points < min_required:
        raise ValueError(
            f"Time series length {n_points} is insufficient for E={e_dim}, tau={delay} (need at least {min_required})."
        )

    time_index = pd.DatetimeIndex(ts["time"].values).tz_localize(None)

    embedded_cols: dict[str, np.ndarray] = {}
    for k in range(e_dim):
        lag = k * delay
        column = np.full(n_points, np.nan, dtype=float)
        column[lag:] = values[: n_points - lag]
        embedded_cols[f"x{k + 1}"] = column

    frame = pd.DataFrame(embedded_cols)
    frame["Time"] = np.arange(1, n_points + 1, dtype=int)
    frame["time"] = time_index
    frame["year"] = time_index.year.astype(int)
    frame["dekad"] = _compute_dekad(time_index)
    frame["orig_index"] = np.arange(n_points, dtype=int)

    frame = frame.dropna(axis=0, how="any").reset_index(drop=True)
    frame["Time"] = np.arange(1, len(frame) + 1, dtype=int)
    return frame


def _build_validlib(
    target_idx: int,
    dekads: np.ndarray,
    years: np.ndarray,
    target_year: int,
    window_dekads: set[int],
) -> np.ndarray:
    """Build a leave-one-year-out seasonal library mask."""
    target = int(target_idx)
    if target < 0 or target >= len(dekads):
        raise ValueError("target_idx is out of bounds.")

    dekad_values = np.asarray(dekads, dtype=int)
    year_values = np.asarray(years, dtype=int)

    mask = np.isin(dekad_values, np.array(sorted(window_dekads), dtype=int))
    mask &= year_values != int(target_year)
    mask[target] = False
    return mask


def _fit_single_timestep(
    embedded_df: pd.DataFrame,
    pred_row: int,
    validlib: np.ndarray,
    theta: float,
    E: int,
    target_col: str,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:
    """Run one S-map fit and extract Jacobian first row, intercept, and singular values."""
    n_rows = len(embedded_df)
    pred_idx = int(pred_row)
    if pred_idx < 0 or pred_idx >= n_rows - 1:
        raise ValueError("pred_row must be within [0, len(embedded_df)-2].")

    valid = np.asarray(validlib, dtype=bool).reshape(-1)
    if valid.size != n_rows:
        raise ValueError("validlib length must match embedded_df length.")

    # Build a compact dataframe so pyEDM gets a contiguous library and stable knn sizing.
    row_ids = np.arange(n_rows)
    pred_ids = {pred_idx, pred_idx + 1}
    lib_rows = embedded_df.loc[valid & ~np.isin(row_ids, list(pred_ids)), [f"x{i + 1}" for i in range(int(E))]].copy()
    if lib_rows.empty:
        raise ValueError("No valid library points for this timestep.")

    pred_rows = embedded_df.loc[pred_idx : pred_idx + 1, [f"x{i + 1}" for i in range(int(E))]].copy()
    if len(pred_rows) != 2:
        raise ValueError("Unable to construct prediction rows for this timestep.")

    work = pd.concat([lib_rows, pred_rows], ignore_index=True)
    work.insert(0, "Time", np.arange(1, len(work) + 1, dtype=int))

    n_lib = len(lib_rows)
    smap_out = pyEDM.SMap(
        dataFrame=work,
        columns=" ".join(f"x{i + 1}" for i in range(int(E))),
        target=target_col,
        lib=f"1 {n_lib}",
        pred=f"{n_lib + 1} {n_lib + 2}",
        E=int(E),
        Tp=1,
        tau=-1,
        theta=float(theta),
        knn=max(2, n_lib - 1),
        embedded=True,
        validLib=pd.Series(np.ones(len(work), dtype=bool)),
        showPlot=False,
    )

    coef_df = smap_out["coefficients"].dropna(axis=0, how="any")
    sv_df = smap_out["singularValues"].dropna(axis=0, how="any")
    if coef_df.empty or sv_df.empty:
        raise ValueError("SMap returned no valid coefficient rows.")

    coef_row = coef_df.iloc[0]
    c0 = float(coef_row.iloc[1])
    jac_row = coef_row.iloc[2 : 2 + int(E)].to_numpy(dtype=float)

    singular_row = sv_df.iloc[0].iloc[1:].to_numpy(dtype=float)
    intercept = np.full(int(E), c0, dtype=float)
    return jac_row, intercept, singular_row, int(n_lib - 1)


def _compute_velocity_metrics(
    jacobian: np.ndarray,
    intercept: np.ndarray,
    x_t: np.ndarray,
    x_t1: np.ndarray,
    v_min: float,
) -> dict[str, float | np.ndarray | bool]:
    """Compute expected/observed velocity vectors and scalar whiplash metrics."""
    x_now = np.asarray(x_t, dtype=float).reshape(-1)
    x_next = np.asarray(x_t1, dtype=float).reshape(-1)
    c0 = np.asarray(intercept, dtype=float).reshape(-1)

    v_expected = np.asarray(jacobian @ x_now + c0 - x_now, dtype=float)
    v_observed = np.asarray(x_next - x_now, dtype=float)
    dv = v_observed - v_expected

    speed_expected = float(np.linalg.norm(v_expected))
    speed_observed = float(np.linalg.norm(v_observed))
    denom = max(float(v_min), speed_expected)

    direction = _angle_kahan(v_observed, v_expected)
    speed_ratio = speed_observed / denom
    whiplash_index = float(np.linalg.norm(dv)) / denom

    if speed_expected > 0.0:
        tangent = v_expected / speed_expected
        dv_parallel = float(np.dot(dv, tangent))
        dv_perpendicular = float(np.linalg.norm(dv - dv_parallel * tangent))
    else:
        dv_parallel = float("nan")
        dv_perpendicular = float("nan")

    return {
        "v_expected": v_expected,
        "v_observed": v_observed,
        "speed_expected": speed_expected,
        "speed_observed": speed_observed,
        "speed_ratio": float(speed_ratio),
        "direction_anomaly": float(direction) if np.isfinite(direction) else float("nan"),
        "whiplash_index": float(whiplash_index),
        "dv_parallel": dv_parallel,
        "dv_perpendicular": dv_perpendicular,
        "is_near_stagnant": bool(speed_expected < float(v_min)),
    }


def _finalize_near_stagnant_metrics(
    speed_expected: np.ndarray,
    speed_observed: np.ndarray,
    v_expected: np.ndarray,
    v_observed: np.ndarray,
    direction_anomaly: np.ndarray,
    dv_parallel: np.ndarray,
    dv_perpendicular: np.ndarray,
    min_velocity_percentile: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, float]:
    """Apply near-zero post-processing per FR-006 and R6."""
    valid_speed = speed_expected[np.isfinite(speed_expected)]
    if valid_speed.size == 0:
        v_min = 0.0
    else:
        v_min = float(np.nanpercentile(valid_speed, float(min_velocity_percentile)))

    denom = np.maximum(speed_expected, v_min)
    speed_ratio = speed_observed / denom

    dv_mag = np.linalg.norm(v_observed - v_expected, axis=1)
    whiplash_index = dv_mag / denom

    is_near_stagnant = speed_expected < v_min
    direction_out = direction_anomaly.copy()
    direction_out[is_near_stagnant] = np.nan

    # E=1 has no perpendicular component by construction.
    if v_expected.shape[1] == 1:
        dv_perpendicular = np.where(np.isfinite(dv_perpendicular), 0.0, dv_perpendicular)

    return speed_ratio, whiplash_index, direction_out, is_near_stagnant, v_min


def _condition_number(singular_values: np.ndarray) -> float:
    valid = np.asarray(singular_values, dtype=float)
    valid = valid[np.isfinite(valid)]
    if valid.size == 0:
        return float("inf")
    s_max = float(np.max(valid))
    s_min = float(np.min(valid))
    if s_min <= 0.0:
        return float("inf")
    return s_max / s_min


def compute_smap_jacobian(
    ts: xr.DataArray,
    E: int,
    tau: int,
    theta: float,
    seasonal_window_width: int = 1,
    min_library_size: int | None = None,
    min_velocity_percentile: float = 1.0,
) -> xr.Dataset:
    """Compute Jacobian-derived velocity metrics at each timestep."""
    if "time" not in ts.coords:
        raise ValueError("Input must include a 'time' coordinate.")
    if int(E) < 1:
        raise ValueError("E must be >= 1.")
    if int(tau) < 1:
        raise ValueError("tau must be >= 1.")

    values = np.asarray(ts.values, dtype=float).reshape(-1)
    if np.isnan(values).any():
        n_nan = int(np.isnan(values).sum())
        raise ValueError(f"Input time series contains {n_nan} NaN values. Gap-free data required.")

    e_dim = int(E)
    delay = int(tau)
    min_lib = int(min_library_size) if min_library_size is not None else 2 * (e_dim + 1)

    embedded_df = _build_embedded_df(ts, E=e_dim, tau=delay)
    n_total = len(ts["time"])
    n_embed = len(embedded_df)

    jacobian_flat = np.full((n_total, e_dim * e_dim), np.nan, dtype=float)
    intercept = np.full((n_total, e_dim), np.nan, dtype=float)
    v_expected = np.full((n_total, e_dim), np.nan, dtype=float)
    v_observed = np.full((n_total, e_dim), np.nan, dtype=float)
    speed_expected = np.full(n_total, np.nan, dtype=float)
    speed_observed = np.full(n_total, np.nan, dtype=float)
    direction_anomaly = np.full(n_total, np.nan, dtype=float)
    dv_parallel = np.full(n_total, np.nan, dtype=float)
    dv_perpendicular = np.full(n_total, np.nan, dtype=float)
    library_size = np.zeros(n_total, dtype=np.int32)
    is_ill_conditioned = np.zeros(n_total, dtype=bool)

    years = embedded_df["year"].to_numpy(dtype=int)
    dekads = embedded_df["dekad"].to_numpy(dtype=int)
    coords = embedded_df.loc[:, [f"x{i + 1}" for i in range(e_dim)]].to_numpy(dtype=float)

    for row in range(n_embed - 1):
        target_year = int(years[row])
        target_dekad = int(dekads[row])
        window = _seasonal_window(target_dekad, width=int(seasonal_window_width))
        validlib = _build_validlib(
            target_idx=row,
            dekads=dekads,
            years=years,
            target_year=target_year,
            window_dekads=window,
        )
        lib_count = int(np.sum(validlib))

        out_idx = int(embedded_df.iloc[row]["orig_index"])
        if lib_count < min_lib:
            library_size[out_idx] = np.int32(lib_count)
            continue

        try:
            jac_row, c0_vec, singular_values, effective_lib_size = _fit_single_timestep(
                embedded_df=embedded_df,
                pred_row=row,
                validlib=validlib,
                theta=float(theta),
                E=e_dim,
                target_col="x1",
            )
        except Exception:
            library_size[out_idx] = np.int32(lib_count)
            continue

        jac = _build_companion_jacobian(jac_row, e_dim)
        metrics = _compute_velocity_metrics(
            jacobian=jac,
            intercept=c0_vec,
            x_t=coords[row],
            x_t1=coords[row + 1],
            v_min=np.finfo(float).eps,
        )

        jacobian_flat[out_idx, :] = jac.reshape(-1)
        intercept[out_idx, :] = c0_vec
        v_expected[out_idx, :] = metrics["v_expected"]
        v_observed[out_idx, :] = metrics["v_observed"]
        speed_expected[out_idx] = float(metrics["speed_expected"])
        speed_observed[out_idx] = float(metrics["speed_observed"])
        direction_anomaly[out_idx] = float(metrics["direction_anomaly"])
        dv_parallel[out_idx] = float(metrics["dv_parallel"])
        dv_perpendicular[out_idx] = float(metrics["dv_perpendicular"])
        library_size[out_idx] = np.int32(max(effective_lib_size, 0))

        cond = _condition_number(singular_values)
        is_ill_conditioned[out_idx] = bool(cond > 1e10)

    speed_ratio, whiplash_index, direction_anomaly, is_near_stagnant, v_min = _finalize_near_stagnant_metrics(
        speed_expected=speed_expected,
        speed_observed=speed_observed,
        v_expected=v_expected,
        v_observed=v_observed,
        direction_anomaly=direction_anomaly,
        dv_parallel=dv_parallel,
        dv_perpendicular=dv_perpendicular,
        min_velocity_percentile=float(min_velocity_percentile),
    )

    ds = xr.Dataset(
        data_vars={
            "jacobian_flat": (("time", "E_flat"), jacobian_flat),
            "intercept": (("time", "E"), intercept),
            "v_expected": (("time", "E"), v_expected),
            "v_observed": (("time", "E"), v_observed),
            "speed_expected": ("time", speed_expected),
            "speed_observed": ("time", speed_observed),
            "speed_ratio": ("time", speed_ratio),
            "direction_anomaly": ("time", direction_anomaly),
            "whiplash_index": ("time", whiplash_index),
            "dv_parallel": ("time", dv_parallel),
            "dv_perpendicular": ("time", dv_perpendicular),
            "is_near_stagnant": ("time", is_near_stagnant.astype(bool)),
            "is_ill_conditioned": ("time", is_ill_conditioned.astype(bool)),
            "library_size": ("time", library_size.astype(np.int32)),
        },
        coords={
            "time": pd.DatetimeIndex(ts["time"].values).tz_localize(None),
            "E_flat": np.arange(e_dim * e_dim, dtype=int),
            "E": np.arange(e_dim, dtype=int),
        },
        attrs={
            "embedding_dimension": e_dim,
            "tau": delay,
            "theta": float(theta),
            "seasonal_window_width": int(seasonal_window_width),
            "min_library_size": int(min_lib),
            "min_velocity_percentile": float(min_velocity_percentile),
            "v_min_threshold": float(v_min),
            "history": f"{datetime.now(timezone.utc).isoformat()} - computed by whiplash.compute_smap_jacobian",
        },
    )

    return ds


def seasonal_velocity_climatology(velocity_ds: xr.Dataset) -> pd.DataFrame:
    """Compute per-dekad speed and whiplash climatology."""
    required_vars = {"speed_observed", "whiplash_index"}
    missing = required_vars.difference(set(velocity_ds.data_vars))
    if missing:
        raise ValueError(f"velocity_ds is missing required variables: {sorted(missing)}")
    if "time" not in velocity_ds.coords:
        raise ValueError("velocity_ds must include a 'time' coordinate.")

    time_index = pd.DatetimeIndex(velocity_ds["time"].values).tz_localize(None)
    frame = pd.DataFrame(
        {
            "time": time_index,
            "year": time_index.year,
            "dekad": _compute_dekad(time_index),
            "speed_observed": np.asarray(velocity_ds["speed_observed"].values, dtype=float),
            "whiplash_index": np.asarray(velocity_ds["whiplash_index"].values, dtype=float),
        }
    )

    grouped = frame.groupby("dekad", sort=True)
    out = grouped.agg(
        speed_mean=("speed_observed", "mean"),
        speed_std=("speed_observed", "std"),
        whiplash_mean=("whiplash_index", "mean"),
        whiplash_std=("whiplash_index", "std"),
        n_years=("year", "nunique"),
    )

    out = out.reindex(np.arange(1, 37, dtype=int))
    out["n_years"] = out["n_years"].fillna(0).astype(int)
    out = out.reset_index().rename(columns={"index": "dekad"})
    return out[["dekad", "speed_mean", "speed_std", "whiplash_mean", "whiplash_std", "n_years"]]


def classify_whiplash(
    velocity_ds: xr.Dataset,
    climatology: pd.DataFrame,
    threshold_sigma: float = 2.0,
) -> pd.Series:
    """Classify timesteps where whiplash index exceeds seasonal threshold."""
    required_cols = {"dekad", "whiplash_mean", "whiplash_std"}
    if not required_cols.issubset(climatology.columns):
        raise ValueError("climatology is missing required columns.")

    dekad_values = sorted(int(v) for v in pd.unique(climatology["dekad"]))
    if dekad_values != list(range(1, 37)):
        raise ValueError("climatology must contain all dekads from 1 to 36.")

    time_index = pd.DatetimeIndex(velocity_ds["time"].values).tz_localize(None)
    dekad = _compute_dekad(time_index)
    whiplash = np.asarray(velocity_ds["whiplash_index"].values, dtype=float)

    clim = climatology.set_index("dekad")
    threshold = clim["whiplash_mean"] + float(threshold_sigma) * clim["whiplash_std"]
    threshold_lookup = threshold.reindex(np.arange(1, 37)).to_numpy(dtype=float)

    per_time_threshold = threshold_lookup[dekad - 1]
    detected = np.isfinite(whiplash) & np.isfinite(per_time_threshold) & (whiplash > per_time_threshold)

    return pd.Series(detected, index=time_index, name="is_whiplash")


def compute_reversal_window(
    event: dict,
    padding_dekads: int = 3,
) -> tuple[pd.Timestamp, pd.Timestamp]:
    """Compute reversal window as drought_end - pad to flood_start + pad."""
    if "drought_period" not in event or "flood_period" not in event:
        raise ValueError("event must include drought_period and flood_period.")

    drought_end = pd.Timestamp(event["drought_period"][1]).tz_localize(None)
    flood_start = pd.Timestamp(event["flood_period"][0]).tz_localize(None)
    pad = pd.Timedelta(days=10 * int(padding_dekads))
    return drought_end - pad, flood_start + pad


def generate_validation_summary(
    velocity_datasets: dict[str, xr.Dataset],
    climatologies: dict[str, pd.DataFrame],
    events: list[dict],
    threshold_sigma: float = 2.0,
) -> pd.DataFrame:
    """Generate per-event whiplash detection summary."""
    rows: list[dict[str, object]] = []

    for event in events:
        event_id = str(event.get("id", ""))
        if not event_id:
            continue

        region_label = str(event.get("name", event_id))
        window_start, window_end = compute_reversal_window(event)
        velocity_ds = velocity_datasets.get(event_id)
        climatology = climatologies.get(event_id)

        row: dict[str, object] = {
            "event_id": event_id,
            "region": region_label,
            "reversal_window_start": window_start,
            "reversal_window_end": window_end,
            "detected": False,
            "peak_whiplash": np.nan,
            "peak_dekad": np.nan,
            "threshold_2sigma": np.nan,
            "diagnostic_notes": "",
        }

        if velocity_ds is None or climatology is None:
            row["diagnostic_notes"] = "Missing velocity dataset or climatology for event region."
            rows.append(row)
            continue

        subset = velocity_ds.sel(time=slice(window_start, window_end))
        if subset.sizes.get("time", 0) == 0:
            row["diagnostic_notes"] = "No timesteps fall inside reversal window."
            rows.append(row)
            continue

        whiplash = np.asarray(subset["whiplash_index"].values, dtype=float)
        if np.all(~np.isfinite(whiplash)):
            row["diagnostic_notes"] = "Whiplash index is NaN throughout reversal window."
            rows.append(row)
            continue

        finite_idx = np.where(np.isfinite(whiplash))[0]
        peak_local = int(finite_idx[np.nanargmax(whiplash[finite_idx])])
        peak_value = float(whiplash[peak_local])
        peak_time = pd.Timestamp(subset["time"].values[peak_local]).tz_localize(None)
        peak_dekad = int(_compute_dekad([peak_time])[0])

        clim = climatology.set_index("dekad")
        threshold_value = float(
            clim.loc[peak_dekad, "whiplash_mean"] + float(threshold_sigma) * clim.loc[peak_dekad, "whiplash_std"]
        )
        detected = bool(np.isfinite(threshold_value) and peak_value > threshold_value)

        row.update(
            {
                "detected": detected,
                "peak_whiplash": peak_value,
                "peak_dekad": peak_dekad,
                "threshold_2sigma": threshold_value,
                "diagnostic_notes": "" if detected else "Peak whiplash does not exceed seasonal threshold in window.",
            }
        )
        rows.append(row)

    return pd.DataFrame(rows)


def save_velocity_field(
    velocity_ds: xr.Dataset,
    region_id: str,
    output_dir: str | Path = "data/processed",
) -> Path:
    """Persist a velocity field dataset to NetCDF."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{region_id}_velocity_field.nc"

    ds_to_save = velocity_ds.copy()
    ds_to_save.attrs.update(
        {
            "region_id": region_id,
            "saved_at": datetime.now(timezone.utc).isoformat(),
        }
    )

    netcdf_opts, supports_compression = _netcdf_write_options()
    encoding: dict[str, dict[str, object]] = {}
    for var in ds_to_save.data_vars:
        if ds_to_save[var].dtype.kind in {"f", "i", "u", "b"}:
            encoding[var] = {}
            if ds_to_save[var].dtype.kind == "f":
                encoding[var]["dtype"] = "float32"
            if supports_compression:
                encoding[var].update({"zlib": True, "complevel": 4})

    ds_to_save.to_netcdf(out_path, encoding=encoding, **netcdf_opts)
    return out_path


def load_velocity_field(
    region_id: str,
    input_dir: str | Path = "data/processed",
) -> xr.Dataset:
    """Load a persisted velocity field from NetCDF."""
    in_path = Path(input_dir) / f"{region_id}_velocity_field.nc"
    if not in_path.exists():
        raise FileNotFoundError(f"Velocity field file not found: {in_path}")
    return xr.open_dataset(in_path)
