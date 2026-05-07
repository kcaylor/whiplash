"""EDM embedding calibration and attractor reconstruction utilities."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any, Sequence

import numpy as np
import pandas as pd
import pyEDM
import xarray as xr
import yaml

from src.data_utils import _netcdf_write_options


def _ts_to_pyedm_df(ts: xr.DataArray) -> tuple[pd.DataFrame, pd.DatetimeIndex]:
    """Convert a 1D DataArray to pyEDM format (`Time`, `value`)."""
    if "time" not in ts.coords:
        raise ValueError("Input must have a 'time' coordinate.")
    if ts.size == 0:
        raise ValueError("Input time series is empty.")

    nan_count = int(ts.isnull().sum().item())
    if nan_count:
        raise ValueError(f"Input time series contains {nan_count} NaN values. Gap-free data required.")

    values = np.asarray(ts.values, dtype=float).reshape(-1)
    time_index = pd.DatetimeIndex(ts["time"].values).tz_localize(None)
    if len(time_index) != len(values):
        raise ValueError("Input time coordinate length does not match values length.")

    df = pd.DataFrame(
        {
            "Time": np.arange(1, len(values) + 1, dtype=int),
            "value": values,
        }
    )
    return df, time_index


def _select_parsimonious_E(
    rho_values: Sequence[float],
    E_values: Sequence[int],
    threshold: float = 0.05,
) -> tuple[int, list[int], bool]:
    """Select the smallest E inside the near-peak skill plateau."""
    rho = np.asarray(rho_values, dtype=float)
    e = np.asarray(E_values, dtype=int)
    if rho.size == 0 or e.size == 0 or rho.size != e.size:
        raise ValueError("rho_values and E_values must be non-empty and equal length.")

    peak_rho = float(np.nanmax(rho))
    plateau_mask = rho >= (peak_rho - float(threshold))
    plateau_range = sorted(int(value) for value in e[plateau_mask])
    if not plateau_range:
        raise ValueError("Unable to determine a valid embedding plateau.")

    optimal_E = int(min(plateau_range))
    low_skill_warning = peak_rho < 0.3
    return optimal_E, plateau_range, low_skill_warning


def _simplex_skill(simplex_output: pd.DataFrame) -> tuple[float, float]:
    """Compute rho and MAE from pyEDM Simplex output."""
    expected_cols = {"Observations", "Predictions"}
    if not expected_cols.issubset(simplex_output.columns):
        raise ValueError("Simplex output is missing required columns.")

    valid = simplex_output.loc[:, ["Observations", "Predictions"]].dropna()
    if valid.empty:
        return float("nan"), float("nan")

    rho = float(valid["Observations"].corr(valid["Predictions"]))
    mae = float((valid["Observations"] - valid["Predictions"]).abs().mean())
    return rho, mae


def optimize_embedding(
    ts: xr.DataArray,
    E_range: range = range(1, 11),
    tau_range: Sequence[int] = (1, 2, 3),
    tp: int = 1,
    exclusion_radius: int = 1,
) -> dict[str, Any]:
    """Determine optimal embedding parameters from simplex sweeps."""
    df, _ = _ts_to_pyedm_df(ts)
    n_points = len(df)
    e_values = sorted({int(value) for value in E_range})
    if not e_values:
        raise ValueError("E_range must contain at least one embedding dimension.")

    max_e = max(e_values)
    if n_points < 2 * max_e:
        raise ValueError(f"Time series length {n_points} is insufficient for E={max_e} (need at least {2 * max_e}).")

    e_sweep = pyEDM.EmbedDimension(
        dataFrame=df,
        columns="value",
        target="value",
        lib=f"1 {n_points}",
        pred=f"1 {n_points}",
        maxE=max_e,
        Tp=tp,
        tau=-1,
        exclusionRadius=exclusion_radius,
        showPlot=False,
        numProcess=1,
        mpMethod="fork",
    )
    e_sweep = e_sweep[e_sweep["E"].isin(e_values)].copy()
    e_sweep["E"] = e_sweep["E"].astype(int)
    e_sweep["rho"] = e_sweep["rho"].astype(float)
    e_sweep = e_sweep.sort_values("E").reset_index(drop=True)

    optimal_E, plateau_range, low_skill_warning = _select_parsimonious_E(
        rho_values=e_sweep["rho"].to_numpy(),
        E_values=e_sweep["E"].to_numpy(),
        threshold=0.05,
    )
    peak_rho = float(e_sweep["rho"].max())

    simplex_at_optimal = pyEDM.Simplex(
        dataFrame=df,
        columns="value",
        target="value",
        lib=f"1 {n_points}",
        pred=f"1 {n_points}",
        E=optimal_E,
        Tp=tp,
        tau=-1,
        exclusionRadius=exclusion_radius,
        showPlot=False,
    )
    _, mae_at_optimal_e = _simplex_skill(simplex_at_optimal)

    e_mae_records: list[dict[str, float | int]] = []
    for e_val in e_values:
        simplex_df = pyEDM.Simplex(
            dataFrame=df,
            columns="value",
            target="value",
            lib=f"1 {n_points}",
            pred=f"1 {n_points}",
            E=int(e_val),
            Tp=tp,
            tau=-1,
            exclusionRadius=exclusion_radius,
            showPlot=False,
        )
        _, mae = _simplex_skill(simplex_df)
        e_mae_records.append({"E": int(e_val), "mae": float(mae)})
    e_mae = pd.DataFrame(e_mae_records)

    tau_records: list[dict[str, float | int]] = []
    for tau in tau_range:
        tau_value = int(tau)
        simplex_tau = pyEDM.Simplex(
            dataFrame=df,
            columns="value",
            target="value",
            lib=f"1 {n_points}",
            pred=f"1 {n_points}",
            E=optimal_E,
            Tp=tp,
            tau=-tau_value,
            exclusionRadius=exclusion_radius,
            showPlot=False,
        )
        rho_tau, _ = _simplex_skill(simplex_tau)
        tau_records.append({"tau": tau_value, "rho": float(rho_tau)})

    tau_sweep = pd.DataFrame(tau_records).sort_values("tau").reset_index(drop=True)
    tau_best = tau_sweep.sort_values(["rho", "tau"], ascending=[False, True]).iloc[0]
    optimal_tau = int(tau_best["tau"])

    return {
        "optimal_E": optimal_E,
        "optimal_tau": optimal_tau,
        "peak_rho": peak_rho,
        "mae_at_optimal_E": float(mae_at_optimal_e),
        "plateau_range": plateau_range,
        "low_skill_warning": bool(low_skill_warning),
        "skill_curves": {
            "E_sweep": e_sweep.loc[:, ["E", "rho"]].copy(),
            "E_mae": e_mae,
            "tau_sweep": tau_sweep,
        },
    }


def smap_nonlinearity_test(
    ts: xr.DataArray,
    E: int,
    tau: int = 1,
    theta_range: Sequence[float] = (0, 0.5, 1, 1.5, 2, 3, 4, 5, 6, 7, 8),
    exclusion_radius: int = 1,
) -> dict[str, Any]:
    """Test for nonlinearity using an S-map theta sweep."""
    df, _ = _ts_to_pyedm_df(ts)
    n_points = len(df)
    theta_values = [float(value) for value in theta_range]
    theta_str = " ".join(str(value) for value in theta_values)

    theta_sweep = pyEDM.PredictNonlinear(
        dataFrame=df,
        columns="value",
        target="value",
        lib=f"1 {n_points}",
        pred=f"1 {n_points}",
        E=int(E),
        Tp=1,
        tau=-int(tau),
        theta=theta_str,
        exclusionRadius=exclusion_radius,
        showPlot=False,
        numProcess=1,
        mpMethod="fork",
    )

    if "Theta" not in theta_sweep.columns and "theta" in theta_sweep.columns:
        theta_sweep = theta_sweep.rename(columns={"theta": "Theta"})
    theta_sweep = theta_sweep.loc[:, ["Theta", "rho"]].copy()
    theta_sweep["Theta"] = theta_sweep["Theta"].astype(float)
    theta_sweep["rho"] = theta_sweep["rho"].astype(float)
    theta_sweep = theta_sweep.sort_values("Theta").reset_index(drop=True)

    rho_at_zero_row = theta_sweep.loc[np.isclose(theta_sweep["Theta"], 0.0)]
    if rho_at_zero_row.empty:
        rho_at_zero = float(theta_sweep.iloc[0]["rho"])
    else:
        rho_at_zero = float(rho_at_zero_row.iloc[0]["rho"])

    positive_theta = theta_sweep.loc[theta_sweep["Theta"] > 0.0]
    max_nonzero_rho = float(positive_theta["rho"].max()) if not positive_theta.empty else float("-inf")
    nonlinearity_confirmed = bool(max_nonzero_rho > rho_at_zero)

    optimal_theta_row = theta_sweep.sort_values(["rho", "Theta"], ascending=[False, True]).iloc[0]
    optimal_theta = float(optimal_theta_row["Theta"])

    return {
        "optimal_theta": optimal_theta,
        "nonlinearity_confirmed": nonlinearity_confirmed,
        "theta_sweep": theta_sweep,
    }


def calibrate_region(
    ts: xr.DataArray,
    region_id: str,
) -> dict[str, Any]:
    """Run full EDM calibration for a single region."""
    embedding = optimize_embedding(ts)
    nonlinearity = smap_nonlinearity_test(
        ts,
        E=int(embedding["optimal_E"]),
        tau=int(embedding["optimal_tau"]),
    )

    skill_curves = dict(embedding["skill_curves"])
    skill_curves["theta_sweep"] = nonlinearity["theta_sweep"]

    return {
        "region_id": region_id,
        "optimal_E": int(embedding["optimal_E"]),
        "optimal_tau": int(embedding["optimal_tau"]),
        "optimal_theta": float(nonlinearity["optimal_theta"]),
        "peak_rho": float(embedding["peak_rho"]),
        "mae_at_optimal_E": float(embedding["mae_at_optimal_E"]),
        "nonlinearity_confirmed": bool(nonlinearity["nonlinearity_confirmed"]),
        "plateau_range": list(embedding["plateau_range"]),
        "low_skill_warning": bool(embedding["low_skill_warning"]),
        "skill_curves": skill_curves,
    }


def reconstruct_attractor(
    ts: xr.DataArray,
    E: int,
    tau: int = 1,
) -> tuple[np.ndarray, pd.DatetimeIndex, np.ndarray]:
    """Build delay-coordinate embedding arrays for attractor visualization."""
    if int(E) < 2:
        raise ValueError("Embedding dimension E must be >= 2.")
    if int(tau) < 1:
        raise ValueError("Time delay tau must be >= 1.")

    df, time_index = _ts_to_pyedm_df(ts)
    expected_rows = len(df) - (int(E) - 1) * int(tau)
    if expected_rows <= 0:
        raise ValueError(f"Time series length {len(df)} is insufficient for E={E} and tau={tau}.")

    try:
        block_df = pyEDM.MakeBlock(
            dataFrame=df,
            E=int(E),
            tau=-int(tau),
            columnNames=["value"],
            deletePartial=True,
        )
    except RuntimeError:
        embedded = pyEDM.Embed(
            dataFrame=df,
            E=int(E),
            tau=-int(tau),
            columns="value",
            includeTime=False,
        )
        block_df = embedded.dropna(axis=0, how="any")

    if block_df.empty:
        raise ValueError("Unable to construct attractor coordinates from the provided series.")

    coordinates = block_df.to_numpy(dtype=float)
    aligned_time = time_index[-coordinates.shape[0] :]
    month_index = aligned_time.month.to_numpy(dtype=int)
    return coordinates, aligned_time, month_index


def _to_python_native(value: Any) -> Any:
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.floating):
        return float(value)
    if isinstance(value, np.ndarray):
        return [_to_python_native(v) for v in value.tolist()]
    if isinstance(value, list):
        return [_to_python_native(v) for v in value]
    if isinstance(value, dict):
        return {k: _to_python_native(v) for k, v in value.items()}
    return value


def save_embedding_results(
    results: dict[str, dict[str, Any]],
    output_path: str | Path = "config/embedding_results.yaml",
) -> Path:
    """Persist region calibration results as YAML."""
    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    fields = (
        "optimal_E",
        "optimal_tau",
        "optimal_theta",
        "peak_rho",
        "mae_at_optimal_E",
        "nonlinearity_confirmed",
        "plateau_range",
        "low_skill_warning",
    )

    serialized_results: dict[str, dict[str, Any]] = {}
    for region_id, result in results.items():
        serialized_results[region_id] = {
            field: _to_python_native(result[field])
            for field in fields
            if field in result
        }

    payload = {
        "metadata": {
            "created": date.today().isoformat(),
            "source_data": "GLDAS-2.1 dekadal rootzone_sm_mean",
            "variable": "rootzone_sm_mean",
            "cross_validation": "lib=pred with exclusionRadius=1",
            "plateau_threshold": 0.05,
        },
        "results": serialized_results,
    }

    with out_path.open("w", encoding="utf-8") as handle:
        yaml.safe_dump(payload, handle, sort_keys=False)
    return out_path


def load_embedding_results(
    input_path: str | Path = "config/embedding_results.yaml",
) -> dict[str, dict[str, Any]]:
    """Load persisted embedding results from YAML."""
    in_path = Path(input_path)
    if not in_path.exists():
        raise FileNotFoundError(f"Embedding results file not found: {in_path}")

    with in_path.open("r", encoding="utf-8") as handle:
        payload = yaml.safe_load(handle)
    if not isinstance(payload, dict) or "results" not in payload or not isinstance(payload["results"], dict):
        raise ValueError("Embedding results YAML missing required 'results' mapping.")
    return payload["results"]


def _extract_skill_curves(curve_payload: dict[str, Any]) -> dict[str, pd.DataFrame]:
    if "skill_curves" in curve_payload and isinstance(curve_payload["skill_curves"], dict):
        source = curve_payload["skill_curves"]
    else:
        source = curve_payload

    result: dict[str, pd.DataFrame] = {}
    for key in ("E_sweep", "E_mae", "tau_sweep", "theta_sweep"):
        if key in source:
            value = source[key]
            if isinstance(value, pd.DataFrame):
                result[key] = value.copy()
            else:
                result[key] = pd.DataFrame(value)
    return result


def save_skill_curves(
    curves: dict[str, dict[str, Any]],
    output_path: str | Path = "data/processed/embedding_skill_curves.nc",
) -> Path:
    """Save E/tau/theta skill curves as a NetCDF dataset."""
    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    region_ids = sorted(curves.keys())
    extracted = {region: _extract_skill_curves(payload) for region, payload in curves.items()}

    e_values = sorted({int(v) for region in extracted.values() for v in region.get("E_sweep", pd.DataFrame()).get("E", [])})
    tau_values = sorted({int(v) for region in extracted.values() for v in region.get("tau_sweep", pd.DataFrame()).get("tau", [])})
    theta_values = sorted(
        {
            float(v)
            for region in extracted.values()
            for v in region.get("theta_sweep", pd.DataFrame()).get("Theta", region.get("theta_sweep", pd.DataFrame()).get("theta", []))
        }
    )

    if not e_values:
        e_values = [1]
    if not tau_values:
        tau_values = [1]
    if not theta_values:
        theta_values = [0.0]

    rho_e = np.full((len(region_ids), len(e_values)), np.nan, dtype=np.float32)
    mae_e = np.full((len(region_ids), len(e_values)), np.nan, dtype=np.float32)
    rho_tau = np.full((len(region_ids), len(tau_values)), np.nan, dtype=np.float32)
    rho_theta = np.full((len(region_ids), len(theta_values)), np.nan, dtype=np.float32)

    e_to_idx = {value: idx for idx, value in enumerate(e_values)}
    tau_to_idx = {value: idx for idx, value in enumerate(tau_values)}
    theta_to_idx = {value: idx for idx, value in enumerate(theta_values)}

    for region_idx, region in enumerate(region_ids):
        skill = extracted[region]

        e_sweep = skill.get("E_sweep", pd.DataFrame())
        if not e_sweep.empty and {"E", "rho"}.issubset(e_sweep.columns):
            for row in e_sweep.itertuples(index=False):
                rho_e[region_idx, e_to_idx[int(row.E)]] = np.float32(row.rho)

        e_mae = skill.get("E_mae", pd.DataFrame())
        if not e_mae.empty and {"E", "mae"}.issubset(e_mae.columns):
            for row in e_mae.itertuples(index=False):
                mae_e[region_idx, e_to_idx[int(row.E)]] = np.float32(row.mae)

        tau_sweep = skill.get("tau_sweep", pd.DataFrame())
        if not tau_sweep.empty and {"tau", "rho"}.issubset(tau_sweep.columns):
            for row in tau_sweep.itertuples(index=False):
                rho_tau[region_idx, tau_to_idx[int(row.tau)]] = np.float32(row.rho)

        theta_sweep = skill.get("theta_sweep", pd.DataFrame())
        if not theta_sweep.empty:
            theta_col = "Theta" if "Theta" in theta_sweep.columns else "theta"
            if theta_col in theta_sweep.columns and "rho" in theta_sweep.columns:
                for row in theta_sweep.itertuples(index=False):
                    theta_value = float(getattr(row, theta_col))
                    rho_theta[region_idx, theta_to_idx[theta_value]] = np.float32(row.rho)

    ds = xr.Dataset(
        data_vars={
            "rho_E": (("region", "E_value"), rho_e),
            "mae_E": (("region", "E_value"), mae_e),
            "rho_tau": (("region", "tau_value"), rho_tau),
            "rho_theta": (("region", "theta_value"), rho_theta),
        },
        coords={
            "region": np.array(region_ids, dtype=object),
            "E_value": np.array(e_values, dtype=int),
            "tau_value": np.array(tau_values, dtype=int),
            "theta_value": np.array(theta_values, dtype=float),
        },
    )
    ds.attrs.update(
        {
            "title": "Embedding calibration skill curves",
            "created": date.today().isoformat(),
            "source": "pyEDM sweeps",
        }
    )

    netcdf_opts, supports_compression = _netcdf_write_options()
    encoding: dict[str, dict[str, Any]] = {}
    for var in ("rho_E", "mae_E", "rho_tau", "rho_theta"):
        encoding[var] = {"dtype": "float32"}
        if supports_compression:
            encoding[var].update({"zlib": True, "complevel": 4})

    ds.to_netcdf(out_path, encoding=encoding, **netcdf_opts)
    return out_path


def load_skill_curves(
    input_path: str | Path = "data/processed/embedding_skill_curves.nc",
) -> xr.Dataset:
    """Load saved skill-curve dataset from NetCDF."""
    in_path = Path(input_path)
    if not in_path.exists():
        raise FileNotFoundError(f"Skill-curve file not found: {in_path}")
    return xr.open_dataset(in_path)


# ---------------------------------------------------------------------------
# Multivariate EDM wrappers (Feature 008)
# ---------------------------------------------------------------------------


def run_ccm(
    df: pd.DataFrame,
    columns: str,
    target: str,
    E: int = 1,
    lib_sizes: list[int] | None = None,
    sample: int = 100,
    seed: int = 42,
    exclusion_radius: int = 1,
) -> pd.DataFrame:
    """Run Convergent Cross-Mapping via ``pyEDM.CCM()``.

    Returns the ``LibMeans`` DataFrame with columns
    ``[LibSize, "{columns}:{target}", "{target}:{columns}"]``.
    """
    n_points = len(df)
    if lib_sizes is None:
        lib_sizes = [int(n_points * f) for f in (0.1, 0.2, 0.3, 0.5, 0.7, 0.9)]

    lib_sizes_str = " ".join(str(s) for s in lib_sizes)

    ccm_out = pyEDM.CCM(
        dataFrame=df,
        columns=columns,
        target=target,
        libSizes=lib_sizes_str,
        sample=int(sample),
        E=int(E),
        Tp=0,
        tau=-1,
        exclusionRadius=int(exclusion_radius),
        seed=int(seed) if seed is not None else None,
        showPlot=False,
    )

    # pyEDM.CCM returns a dict; the main result is under 'LibMeans'.
    if isinstance(ccm_out, dict):
        lib_means = ccm_out.get("LibMeans", ccm_out)
    else:
        lib_means = ccm_out

    if not isinstance(lib_means, pd.DataFrame):
        raise ValueError(f"Unexpected CCM output type: {type(lib_means)}")

    return lib_means


def multivariate_simplex_sweep(
    df: pd.DataFrame,
    columns: list[str],
    target: str,
    E_range: range = range(1, 6),
    tau_range: tuple[int, ...] = (1, 2, 3),
    exclusion_radius: int = 1,
) -> dict[str, Any]:
    """Sweep E and tau for a multivariate Simplex configuration.

    ``columns`` are passed as a space-separated string to ``pyEDM.Simplex()``.
    With N columns and embedding dimension E, pyEDM constructs N×E lagged
    dimensions.

    Returns dict with: optimal_E, optimal_tau, peak_rho, total_dimensions,
    skill_curves (E_sweep DataFrame, tau_sweep DataFrame).
    """
    n_points = len(df)
    columns_str = " ".join(columns)
    n_cols = len(columns)

    # --- E sweep at tau=1 ---
    e_records: list[dict[str, float | int]] = []
    for E in E_range:
        total_dims = n_cols * int(E)
        if total_dims > n_points / 5:
            break  # DoF safety: skip if dimensions > series_length/5
        simplex_out = pyEDM.Simplex(
            dataFrame=df,
            columns=columns_str,
            target=target,
            lib=f"1 {n_points}",
            pred=f"1 {n_points}",
            E=int(E),
            Tp=1,
            tau=-1,
            exclusionRadius=exclusion_radius,
            showPlot=False,
        )
        rho, mae = _simplex_skill(simplex_out)
        e_records.append({"E": int(E), "rho": float(rho), "mae": float(mae), "total_dims": total_dims})

    e_sweep = pd.DataFrame(e_records)
    if e_sweep.empty:
        raise ValueError(f"No valid E values for columns={columns} on series of length {n_points}.")

    best_e_row = e_sweep.sort_values(["rho", "E"], ascending=[False, True]).iloc[0]
    optimal_E = int(best_e_row["E"])
    peak_rho_e = float(best_e_row["rho"])

    # --- tau sweep at optimal E ---
    tau_records: list[dict[str, float | int]] = []
    for tau in tau_range:
        simplex_out = pyEDM.Simplex(
            dataFrame=df,
            columns=columns_str,
            target=target,
            lib=f"1 {n_points}",
            pred=f"1 {n_points}",
            E=optimal_E,
            Tp=1,
            tau=-int(tau),
            exclusionRadius=exclusion_radius,
            showPlot=False,
        )
        rho, _ = _simplex_skill(simplex_out)
        tau_records.append({"tau": int(tau), "rho": float(rho)})

    tau_sweep = pd.DataFrame(tau_records)
    best_tau_row = tau_sweep.sort_values(["rho", "tau"], ascending=[False, True]).iloc[0]
    optimal_tau = int(best_tau_row["tau"])
    peak_rho = float(best_tau_row["rho"])

    return {
        "optimal_E": optimal_E,
        "optimal_tau": optimal_tau,
        "peak_rho": peak_rho,
        "total_dimensions": n_cols * optimal_E,
        "skill_curves": {
            "E_sweep": e_sweep,
            "tau_sweep": tau_sweep,
        },
    }


def _build_multivariate_embedded_df(
    df: pd.DataFrame,
    columns: list[str],
    E: int,
    tau: int,
) -> tuple[pd.DataFrame, list[str]]:
    """Pre-embed multivariate columns with delay lags for ``embedded=True`` usage.

    For N columns and embedding dimension E, creates N×E lagged columns.
    Returns the embedded DataFrame (with ``Time`` column) and the list of
    embedded column names.
    """
    n_points = len(df)
    delay = abs(int(tau))
    e_dim = int(E)

    embedded_cols: dict[str, np.ndarray] = {}
    col_names: list[str] = []
    for col in columns:
        values = df[col].values.astype(float)
        for k in range(e_dim):
            lag = k * delay
            name = f"{col}_lag{k}"
            arr = np.full(n_points, np.nan, dtype=float)
            arr[lag:] = values[: n_points - lag]
            embedded_cols[name] = arr
            col_names.append(name)

    frame = pd.DataFrame(embedded_cols)
    frame.insert(0, "Time", np.arange(1, n_points + 1, dtype=int))
    # Add the target column unlagged (needed for pyEDM).
    if "target_col" not in frame.columns:
        frame["target_col"] = df[columns[0]].values.astype(float)  # target = first column by default
    # Drop rows with NaN from embedding.
    frame = frame.dropna().reset_index(drop=True)
    frame["Time"] = np.arange(1, len(frame) + 1, dtype=int)
    return frame, col_names


def multivariate_smap_nonlinearity(
    df: pd.DataFrame,
    columns: list[str],
    target: str,
    E: int,
    tau: int = 1,
    theta_range: tuple[float, ...] = (0, 0.5, 1, 1.5, 2, 3, 4, 5, 6, 7, 8),
    exclusion_radius: int = 1,
) -> dict[str, Any]:
    """S-map theta sweep on a multivariate embedding.

    pyEDM requires ``embedded=True`` for multivariate S-map. This function
    pre-embeds the columns with delay lags and sweeps theta manually.

    Returns: optimal_theta, nonlinearity_confirmed, theta_sweep DataFrame.
    """
    # Pre-embed.
    embedded_df, col_names = _build_multivariate_embedded_df(df, columns, E=E, tau=tau)
    # Overwrite target column with the actual target values.
    target_vals = df[target].values.astype(float)
    max_lag = (E - 1) * abs(tau)
    embedded_df["target_col"] = target_vals[max_lag: max_lag + len(embedded_df)]

    n_points = len(embedded_df)
    columns_str = " ".join(col_names)

    records: list[dict[str, float]] = []
    for theta in theta_range:
        try:
            smap_out = pyEDM.SMap(
                dataFrame=embedded_df,
                columns=columns_str,
                target="target_col",
                lib=f"1 {n_points}",
                pred=f"1 {n_points}",
                E=len(col_names),
                Tp=1,
                tau=-1,
                theta=float(theta),
                exclusionRadius=exclusion_radius,
                embedded=True,
                showPlot=False,
            )
            if isinstance(smap_out, dict):
                pred = smap_out.get("predictions", smap_out)
            else:
                pred = smap_out
            valid = pred[["Observations", "Predictions"]].dropna()
            if valid.empty:
                rho = float("nan")
            else:
                rho = float(valid["Observations"].corr(valid["Predictions"]))
        except Exception:
            rho = float("nan")
        records.append({"Theta": float(theta), "rho": rho})

    theta_sweep = pd.DataFrame(records).sort_values("Theta").reset_index(drop=True)

    rho_at_zero_row = theta_sweep.loc[np.isclose(theta_sweep["Theta"], 0.0)]
    if rho_at_zero_row.empty:
        rho_at_zero = float(theta_sweep.iloc[0]["rho"])
    else:
        rho_at_zero = float(rho_at_zero_row.iloc[0]["rho"])

    positive_theta = theta_sweep.loc[theta_sweep["Theta"] > 0.0]
    max_nonzero_rho = float(positive_theta["rho"].max()) if not positive_theta.empty else float("-inf")
    nonlinearity_confirmed = bool(max_nonzero_rho > rho_at_zero)

    optimal_theta_row = theta_sweep.sort_values(["rho", "Theta"], ascending=[False, True]).iloc[0]
    optimal_theta = float(optimal_theta_row["Theta"])

    return {
        "optimal_theta": optimal_theta,
        "nonlinearity_confirmed": nonlinearity_confirmed,
        "theta_sweep": theta_sweep,
    }
