"""Point-scale embedding recovery diagnostic.

Feature 007: investigates whether the E=1 linear embedding result obtained at
the regional-average dekadal scale is an artifact of excessive spatial/temporal
smoothing. Provides:

* Entity dataclasses describing selected cells, time series, clusters, and
  calibration results.
* Climatology-stratified grid-cell selection.
* Orchestration around the unchanged embedding calibration in ``src.edm_core``.
* YAML persistence matching ``specs/007-pointscale-embedding-recovery/contracts/``.
"""

from __future__ import annotations

import time as _time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Literal, Sequence

import numpy as np
import pandas as pd
import xarray as xr
import yaml

SpatialScale = Literal["single", "3x3", "5x5", "regional"]
TemporalResolution = Literal["daily", "pentadal", "dekadal"]
Tercile = Literal["dry", "mid", "wet"]


_REGION_ABBR = {
    "east_africa_2010_2011": "EAF1",
    "east_africa_2019_2020": "EAF2",
    "southern_africa_2015_2017": "SAF",
}


@dataclass(frozen=True)
class SelectedCell:
    """A grid cell chosen for diagnostic calibration via climatology stratification."""

    region_id: str
    cell_id: str
    lat: float
    lon: float
    tercile: Tercile
    long_term_mean_sm: float
    valid_dekads_pct: float
    selection_seed: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "SelectedCell":
        return cls(
            region_id=str(payload["region_id"]),
            cell_id=str(payload["cell_id"]),
            lat=float(payload["lat"]),
            lon=float(payload["lon"]),
            tercile=str(payload["tercile"]),  # type: ignore[arg-type]
            long_term_mean_sm=float(payload["long_term_mean_sm"]),
            valid_dekads_pct=float(payload["valid_dekads_pct"]),
            selection_seed=int(payload["selection_seed"]),
        )


@dataclass(frozen=True)
class CellTimeSeries:
    """A soil moisture time series for a single cell at a single temporal resolution."""

    cell_id: str
    temporal_resolution: TemporalResolution
    data: xr.DataArray = field(repr=False)
    n_obs: int
    pct_missing: float


@dataclass(frozen=True)
class ClusterTimeSeries:
    """A soil moisture time series for a spatial cluster anchored on a cell."""

    anchor_cell_id: str
    spatial_scale: SpatialScale
    temporal_resolution: TemporalResolution
    n_cells_included: int
    data: xr.DataArray = field(repr=False)
    pct_missing: float


@dataclass(frozen=True)
class CalibrationResult:
    """Output of one embedding calibration run."""

    region_id: str
    cell_id: str
    tercile: Tercile
    spatial_scale: SpatialScale
    temporal_resolution: TemporalResolution
    series_length: int
    optimal_E: int
    optimal_tau: int
    optimal_theta: float
    peak_rho: float
    mae_at_optimal_E: float
    nonlinearity_confirmed: bool
    low_skill_warning: bool
    processing_time_sec: float
    run_timestamp: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class DiagnosticSummary:
    """Region-level aggregation of calibration results used for plotting and the memo."""

    region_id: str
    n_cells: int
    scales: list[str]
    resolutions: list[str]
    max_E_observed: int
    any_nonlinearity_confirmed: bool
    best_combination: dict[str, Any]
    E_matrix: np.ndarray
    theta_matrix: np.ndarray
    nonlinearity_count_matrix: np.ndarray


# ---------------------------------------------------------------------------
# Schema validation
# ---------------------------------------------------------------------------


def validate_pointcell_yaml(path: str | Path, schema_kind: Literal["selection", "results"]) -> dict[str, Any]:
    """Load and lightly validate a pointcell YAML file.

    The full JSON-Schema mirror lives at
    ``specs/007-pointscale-embedding-recovery/contracts/pointcell_config.schema.yaml``;
    here we enforce the structural invariants that the rest of the pipeline
    depends on. Raises ``ValueError`` on violation.
    """
    path = Path(path)
    with path.open("r", encoding="utf-8") as handle:
        payload = yaml.safe_load(handle)
    if not isinstance(payload, dict):
        raise ValueError(f"{path}: top-level must be a mapping.")

    if schema_kind == "selection":
        if "regions" not in payload or not isinstance(payload["regions"], dict):
            raise ValueError(f"{path}: missing 'regions' mapping.")
        for region_id, region_data in payload["regions"].items():
            if not isinstance(region_data, dict):
                raise ValueError(f"{path}: region '{region_id}' must be a mapping.")
            if "cells" not in region_data or not isinstance(region_data["cells"], list):
                raise ValueError(f"{path}: region '{region_id}' missing 'cells' list.")
            for cell in region_data["cells"]:
                missing = {"cell_id", "lat", "lon", "tercile", "long_term_mean_sm", "valid_dekads_pct"} - cell.keys()
                if missing:
                    raise ValueError(f"{path}: cell missing keys {sorted(missing)}: {cell}")
                if cell["tercile"] not in {"dry", "mid", "wet"}:
                    raise ValueError(f"{path}: tercile must be dry|mid|wet, got {cell['tercile']!r}.")
    elif schema_kind == "results":
        if "results" not in payload or not isinstance(payload["results"], list):
            raise ValueError(f"{path}: missing 'results' list.")
        required = {
            "region_id", "cell_id", "tercile", "spatial_scale", "temporal_resolution",
            "series_length", "optimal_E", "optimal_tau", "optimal_theta",
            "peak_rho", "mae_at_optimal_E", "nonlinearity_confirmed",
            "low_skill_warning", "processing_time_sec", "run_timestamp",
        }
        for row in payload["results"]:
            missing = required - row.keys()
            if missing:
                raise ValueError(f"{path}: result row missing keys {sorted(missing)}.")
            if row["spatial_scale"] not in {"single", "3x3", "5x5", "regional"}:
                raise ValueError(f"{path}: invalid spatial_scale {row['spatial_scale']!r}.")
            if row["temporal_resolution"] not in {"daily", "pentadal", "dekadal"}:
                raise ValueError(f"{path}: invalid temporal_resolution {row['temporal_resolution']!r}.")
    else:
        raise ValueError(f"Unknown schema_kind: {schema_kind!r}")

    return payload


# ---------------------------------------------------------------------------
# Cell selection
# ---------------------------------------------------------------------------


def _region_abbr(region_id: str) -> str:
    return _REGION_ABBR.get(region_id, region_id[:4].upper())


def _format_cell_id(region_id: str, tercile: Tercile, lat: float, lon: float, seq: int) -> str:
    tercile_code = {"dry": "T1", "mid": "T2", "wet": "T3"}[tercile]
    return f"{_region_abbr(region_id)}_{tercile_code}_{seq:02d}"


def select_cells_stratified(
    region_id: str,
    regional_dekadal_path: str | Path,
    cells_per_tercile: int = 3,
    valid_dekads_threshold_pct: float = 80.0,
    seed: int = 42,
    sm_variable: str = "rootzone_sm",
) -> list[SelectedCell]:
    """Select grid cells spanning the wet/dry climatology gradient.

    Computes the long-term mean soil moisture for each cell in the region,
    drops cells with too much missing data, partitions the remainder into
    three terciles by mean SM, and draws ``cells_per_tercile`` cells uniformly
    at random from each tercile using a fixed seed.

    The input NetCDF must contain a gridded ``sm_variable`` (default
    ``rootzone_sm``) over a dekadal time axis with lat/lon dimensions.
    """
    path = Path(regional_dekadal_path)
    with xr.open_dataset(path) as ds:
        if sm_variable not in ds.data_vars:
            raise KeyError(f"{path}: variable {sm_variable!r} not found (have {list(ds.data_vars)}).")
        da = ds[sm_variable].load()

    if "lat" not in da.dims or "lon" not in da.dims or "time" not in da.dims:
        raise ValueError(f"{path}: expected dims (time, lat, lon), got {da.dims}.")

    n_time = da.sizes["time"]
    valid_counts = da.notnull().sum(dim="time")
    valid_pct = (valid_counts.astype(float) / float(n_time)) * 100.0
    keep_mask = valid_pct >= float(valid_dekads_threshold_pct)

    mean_sm = da.mean(dim="time", skipna=True)
    mean_sm = mean_sm.where(keep_mask)

    # Flatten to a DataFrame of candidate cells.
    df = (
        mean_sm.to_dataframe(name="long_term_mean_sm")
        .reset_index()
        .dropna(subset=["long_term_mean_sm"])
    )
    valid_pct_df = valid_pct.to_dataframe(name="valid_dekads_pct").reset_index()
    df = df.merge(valid_pct_df, on=["lat", "lon"], how="left")

    if df.empty:
        raise ValueError(f"No valid cells found for region {region_id!r} in {path}.")

    # Tercile assignment by mean SM (lowest third = dry, middle = mid, highest = wet).
    df = df.sort_values("long_term_mean_sm").reset_index(drop=True)
    n = len(df)
    t1 = n // 3
    t2 = 2 * n // 3
    df["tercile"] = "mid"
    df.loc[: t1 - 1, "tercile"] = "dry"
    df.loc[t2:, "tercile"] = "wet"

    rng = np.random.default_rng(int(seed))
    selected: list[SelectedCell] = []
    for tercile_name in ("dry", "mid", "wet"):
        pool = df[df["tercile"] == tercile_name].reset_index(drop=True)
        n_pool = len(pool)
        if n_pool == 0:
            continue
        n_draw = min(int(cells_per_tercile), n_pool)
        idx = rng.choice(n_pool, size=n_draw, replace=False)
        # Sort for stable ordering independent of rng draw order.
        for seq_offset, row_idx in enumerate(sorted(int(i) for i in idx), start=1):
            row = pool.iloc[row_idx]
            cell_id = _format_cell_id(region_id, tercile_name, float(row["lat"]), float(row["lon"]), seq_offset)
            selected.append(
                SelectedCell(
                    region_id=region_id,
                    cell_id=cell_id,
                    lat=float(row["lat"]),
                    lon=float(row["lon"]),
                    tercile=tercile_name,  # type: ignore[arg-type]
                    long_term_mean_sm=float(row["long_term_mean_sm"]),
                    valid_dekads_pct=float(row["valid_dekads_pct"]),
                    selection_seed=int(seed),
                )
            )
    return selected


def write_selection_yaml(
    selection: dict[str, list[SelectedCell]],
    path: str | Path,
    cells_per_tercile: int,
    selection_seed: int,
    valid_dekads_threshold_pct: float = 80.0,
    source_data: str = "GLDAS-2.1 dekadal rootzone_sm (existing cache)",
) -> Path:
    """Persist a cell selection dictionary to YAML per contract schema."""
    path = Path(path)
    payload = {
        "metadata": {
            "created": datetime.now(timezone.utc).date().isoformat(),
            "source_data": source_data,
            "selection_seed": int(selection_seed),
            "terciles_per_region": 3,
            "cells_per_tercile": int(cells_per_tercile),
            "valid_dekads_threshold_pct": float(valid_dekads_threshold_pct),
        },
        "regions": {
            region_id: {
                "cells": [cell.to_dict() for cell in cells],
            }
            for region_id, cells in selection.items()
        },
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        yaml.safe_dump(payload, handle, sort_keys=False)
    return path


def read_selection_yaml(path: str | Path) -> dict[str, list[SelectedCell]]:
    """Load a selection YAML written by :func:`write_selection_yaml`."""
    payload = validate_pointcell_yaml(path, schema_kind="selection")
    return {
        region_id: [SelectedCell.from_dict(cell) for cell in region_data.get("cells", [])]
        for region_id, region_data in payload["regions"].items()
    }


# ---------------------------------------------------------------------------
# Calibration orchestration
# ---------------------------------------------------------------------------


def run_calibration_for_one(
    cluster_series: ClusterTimeSeries,
    region_id: str,
    cell_id: str,
    tercile: Tercile,
) -> CalibrationResult:
    """Run the unchanged ``edm_core`` calibration on one ClusterTimeSeries."""
    from src.edm_core import optimize_embedding, smap_nonlinearity_test

    ts = cluster_series.data.dropna(dim="time")
    if ts.sizes.get("time", 0) < 20:
        raise ValueError(
            f"ClusterTimeSeries for {cell_id}/{cluster_series.spatial_scale}/"
            f"{cluster_series.temporal_resolution} has <20 valid points."
        )

    start = _time.perf_counter()
    embedding = optimize_embedding(ts)
    nonlinearity = smap_nonlinearity_test(
        ts,
        E=int(embedding["optimal_E"]),
        tau=int(embedding["optimal_tau"]),
    )
    elapsed = _time.perf_counter() - start

    return CalibrationResult(
        region_id=region_id,
        cell_id=cell_id,
        tercile=tercile,
        spatial_scale=cluster_series.spatial_scale,
        temporal_resolution=cluster_series.temporal_resolution,
        series_length=int(ts.sizes["time"]),
        optimal_E=int(embedding["optimal_E"]),
        optimal_tau=int(embedding["optimal_tau"]),
        optimal_theta=float(nonlinearity["optimal_theta"]),
        peak_rho=float(embedding["peak_rho"]),
        mae_at_optimal_E=float(embedding["mae_at_optimal_E"]),
        nonlinearity_confirmed=bool(nonlinearity["nonlinearity_confirmed"]),
        low_skill_warning=bool(embedding["low_skill_warning"]),
        processing_time_sec=float(elapsed),
        run_timestamp=datetime.now(timezone.utc).isoformat(),
    )


def _result_key(row: dict[str, Any]) -> tuple[str, str, str, str]:
    return (row["region_id"], row["cell_id"], row["spatial_scale"], row["temporal_resolution"])


def persist_calibration_results(
    results: Iterable[CalibrationResult],
    parquet_path: str | Path,
    yaml_path: str | Path,
    theta_range: Sequence[float] = (0, 0.5, 1, 1.5, 2, 3, 4, 5, 6, 7, 8),
    plateau_threshold: float = 0.05,
) -> tuple[Path, Path]:
    """Append-or-replace calibration results to parquet and YAML mirrors.

    Idempotent on the composite key (region_id, cell_id, spatial_scale,
    temporal_resolution): re-running replaces any existing row with the same key.
    """
    parquet_path = Path(parquet_path)
    yaml_path = Path(yaml_path)
    parquet_path.parent.mkdir(parents=True, exist_ok=True)
    yaml_path.parent.mkdir(parents=True, exist_ok=True)

    new_rows = [r.to_dict() for r in results]
    if parquet_path.exists():
        existing = pd.read_parquet(parquet_path)
        existing_rows = existing.to_dict(orient="records")
    else:
        existing_rows = []

    keyed = {_result_key(row): row for row in existing_rows}
    for row in new_rows:
        keyed[_result_key(row)] = row

    merged = list(keyed.values())
    df = pd.DataFrame(merged)
    df.to_parquet(parquet_path, index=False)

    yaml_payload = {
        "metadata": {
            "created": datetime.now(timezone.utc).isoformat(),
            "source_data": "GLDAS-2.1 3-hourly rootzone_sm (re-downloaded per feature 007)",
            "calibration_module": "src.edm_core (unchanged from feature 003)",
            "plateau_threshold": float(plateau_threshold),
            "theta_range": [float(v) for v in theta_range],
        },
        "results": merged,
    }
    with yaml_path.open("w", encoding="utf-8") as handle:
        yaml.safe_dump(yaml_payload, handle, sort_keys=False)

    return parquet_path, yaml_path


__all__ = [
    "SelectedCell",
    "CellTimeSeries",
    "ClusterTimeSeries",
    "CalibrationResult",
    "DiagnosticSummary",
    "validate_pointcell_yaml",
    "select_cells_stratified",
    "write_selection_yaml",
    "read_selection_yaml",
    "run_calibration_for_one",
    "persist_calibration_results",
]
