"""Multivariate attractor embedding diagnostic.

Feature 008: investigates whether co-embedding soil moisture with precipitation
and PET produces a higher-dimensional attractor with confirmed nonlinearity,
building on the Feature 007 finding that univariate SM yields E=1 regardless
of spatial/temporal resolution.

Provides:
* Data alignment (SM + precip + PET on a common time axis).
* Pairwise CCM orchestration and significance testing.
* Soft go/no-go gate based on cross-variable coupling strength.
* Result persistence to YAML.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal, Sequence

import numpy as np
import pandas as pd
import xarray as xr
import yaml


# ---------------------------------------------------------------------------
# Entity dataclasses
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class CCMResult:
    """Output of one pairwise CCM test (both directions)."""

    region_id: str
    var_a: str
    var_b: str
    E: int
    library_sizes: list[int]
    rho_a_to_b: list[float]
    rho_b_to_a: list[float]
    significant_a_to_b: bool
    significant_b_to_a: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class MultivariateCCMSummary:
    """Region-level summary of all pairwise CCM results."""

    region_id: str
    n_significant_pairs: int
    any_sm_coupling: bool
    gate_recommendation: str  # "proceed" or "warn"
    ccm_results: list[CCMResult] = field(repr=False)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["ccm_results"] = [r.to_dict() for r in self.ccm_results]
        return d


@dataclass(frozen=True)
class MultivariateCalibrationResult:
    """Output of a multivariate simplex/S-map optimization."""

    region_id: str
    columns: list[str]
    target: str
    optimal_E: int
    optimal_tau: int
    peak_rho: float
    rho_improvement: float
    total_dimensions: int
    optimal_theta: float
    nonlinearity_confirmed: bool
    processing_time_sec: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------------
# Data alignment
# ---------------------------------------------------------------------------


def align_multivariate_series(
    region_id: str,
    sm_path: str | Path,
    precip_path: str | Path,
    pet_path: str | Path,
    sm_variable: str = "rootzone_sm_mean",
    output_path: str | Path | None = None,
    align_resolution: Literal["monthly", "dekadal"] = "monthly",
) -> pd.DataFrame:
    """Align SM, precipitation, and PET on a common time axis.

    For ``align_resolution="monthly"``, the dekadal SM series is aggregated
    to monthly means to match the available monthly precip/PET CSVs. For
    ``"dekadal"``, all three inputs must already be at dekadal resolution.

    Returns a DataFrame with columns ``time, sm, precip, pet`` (no NaN rows).
    """
    # Load SM from NetCDF.
    sm_path = Path(sm_path)
    with xr.open_dataset(sm_path) as ds:
        if sm_variable not in ds.data_vars:
            raise KeyError(f"{sm_path}: variable {sm_variable!r} not found.")
        sm_da = ds[sm_variable].load()

    sm_df = pd.DataFrame({
        "time": pd.DatetimeIndex(sm_da["time"].values),
        "sm": sm_da.values.astype(float),
    })

    if align_resolution == "monthly":
        sm_df["time"] = sm_df["time"].dt.to_period("M").dt.to_timestamp()
        sm_df = sm_df.groupby("time", as_index=False).agg({"sm": "mean"})

    # Load precip CSV.
    precip_df = pd.read_csv(precip_path, parse_dates=["time"])
    precip_df = precip_df.rename(columns={c: "precip" for c in precip_df.columns if c != "time"})
    precip_df = precip_df[["time", "precip"]].copy()

    if align_resolution == "monthly":
        precip_df["time"] = precip_df["time"].dt.to_period("M").dt.to_timestamp()
        precip_df = precip_df.groupby("time", as_index=False).agg({"precip": "mean"})

    # Load PET CSV.
    pet_df = pd.read_csv(pet_path, parse_dates=["time"])
    pet_df = pet_df.rename(columns={c: "pet" for c in pet_df.columns if c != "time"})
    pet_df = pet_df[["time", "pet"]].copy()

    if align_resolution == "monthly":
        pet_df["time"] = pet_df["time"].dt.to_period("M").dt.to_timestamp()
        pet_df = pet_df.groupby("time", as_index=False).agg({"pet": "mean"})

    # Inner-join on time.
    merged = sm_df.merge(precip_df, on="time", how="inner")
    merged = merged.merge(pet_df, on="time", how="inner")
    merged = merged.dropna().sort_values("time").reset_index(drop=True)

    if merged.empty:
        raise ValueError(
            f"No overlapping non-NaN timesteps for region {region_id!r} "
            f"after aligning SM ({len(sm_df)}), precip ({len(precip_df)}), PET ({len(pet_df)})."
        )

    if output_path is not None:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        merged.to_csv(output_path, index=False)

    return merged


# ---------------------------------------------------------------------------
# CCM significance criterion
# ---------------------------------------------------------------------------


def _is_ccm_significant(
    rho_series: Sequence[float],
    rho_threshold: float = 0.3,
    allow_non_monotonic_steps: int = 1,
) -> bool:
    """Test whether a CCM rho series shows significant convergence.

    Criterion (per spec clarification Q3):
    * rho at the maximum library size exceeds ``rho_threshold`` (default 0.3).
    * rho is monotonically increasing from smallest to largest library size,
      allowing at most ``allow_non_monotonic_steps`` non-increasing steps.
    """
    rhos = list(rho_series)
    if not rhos:
        return False

    # Threshold check at max L.
    if rhos[-1] <= rho_threshold:
        return False

    # Monotonicity check.
    non_increasing = sum(1 for i in range(1, len(rhos)) if rhos[i] <= rhos[i - 1])
    return non_increasing <= int(allow_non_monotonic_steps)


# ---------------------------------------------------------------------------
# CCM orchestration
# ---------------------------------------------------------------------------


def _compute_library_sizes(series_length: int, n_sizes: int = 7) -> list[int]:
    """Geometric progression from ~10% to ~90% of series length."""
    lo = max(10, int(series_length * 0.1))
    hi = int(series_length * 0.9)
    if lo >= hi:
        return [lo]
    sizes = np.geomspace(lo, hi, num=n_sizes).astype(int).tolist()
    # Deduplicate and sort.
    return sorted(set(sizes))


def run_ccm_all_pairs(
    aligned_df: pd.DataFrame,
    variables: list[str] | None = None,
    E_per_var: dict[str, int] | None = None,
    library_sizes: list[int] | None = None,
    sample: int = 100,
    seed: int = 42,
    region_id: str = "",
) -> list[CCMResult]:
    """Run pairwise CCM for all ordered pairs among the given variables.

    Each ``pyEDM.CCM()`` call produces both directions automatically.
    Returns one :class:`CCMResult` per unordered pair (3 results for 3 variables).
    """
    from src.edm_core import run_ccm

    if variables is None:
        variables = ["sm", "precip", "pet"]
    if E_per_var is None:
        E_per_var = {"sm": 1, "precip": 2, "pet": 2}
    if library_sizes is None:
        library_sizes = _compute_library_sizes(len(aligned_df))

    # Prepare pyEDM-compatible DataFrame (integer Time column).
    pyedm_df = pd.DataFrame({"Time": np.arange(1, len(aligned_df) + 1, dtype=int)})
    for v in variables:
        pyedm_df[v] = aligned_df[v].values.astype(float)

    results: list[CCMResult] = []
    pairs = [(variables[i], variables[j]) for i in range(len(variables)) for j in range(i + 1, len(variables))]

    for var_a, var_b in pairs:
        E = E_per_var.get(var_a, 2)
        lib_means = run_ccm(
            df=pyedm_df,
            columns=var_a,
            target=var_b,
            E=E,
            lib_sizes=library_sizes,
            sample=sample,
            seed=seed,
        )

        # Extract rho columns. pyEDM CCM returns columns like "var_a:var_b" and "var_b:var_a".
        col_a_to_b = f"{var_a}:{var_b}"
        col_b_to_a = f"{var_b}:{var_a}"

        # Fallback: try other naming conventions.
        if col_a_to_b not in lib_means.columns:
            # Try column by position (LibSize is first, then two rho columns).
            rho_cols = [c for c in lib_means.columns if c != "LibSize"]
            if len(rho_cols) >= 2:
                col_a_to_b = rho_cols[0]
                col_b_to_a = rho_cols[1]
            else:
                raise ValueError(f"CCM output has unexpected columns: {list(lib_means.columns)}")

        rho_a_to_b = lib_means[col_a_to_b].tolist()
        rho_b_to_a = lib_means[col_b_to_a].tolist()

        results.append(CCMResult(
            region_id=region_id,
            var_a=var_a,
            var_b=var_b,
            E=E,
            library_sizes=lib_means["LibSize"].astype(int).tolist(),
            rho_a_to_b=rho_a_to_b,
            rho_b_to_a=rho_b_to_a,
            significant_a_to_b=_is_ccm_significant(rho_a_to_b),
            significant_b_to_a=_is_ccm_significant(rho_b_to_a),
        ))

    return results


def build_ccm_summary(
    ccm_results: list[CCMResult],
    region_id: str,
    rho_threshold: float = 0.3,
    allow_non_monotonic_steps: int = 1,
) -> MultivariateCCMSummary:
    """Aggregate pairwise CCM results for one region."""
    n_sig = sum(
        (1 if r.significant_a_to_b else 0) + (1 if r.significant_b_to_a else 0)
        for r in ccm_results
    )
    any_sm = any(
        (r.var_a == "sm" and (r.significant_a_to_b or r.significant_b_to_a))
        or (r.var_b == "sm" and (r.significant_a_to_b or r.significant_b_to_a))
        for r in ccm_results
    )
    gate = "proceed" if any_sm else "warn"

    return MultivariateCCMSummary(
        region_id=region_id,
        n_significant_pairs=n_sig,
        any_sm_coupling=any_sm,
        gate_recommendation=gate,
        ccm_results=ccm_results,
    )


def soft_gate_check(summary: MultivariateCCMSummary) -> bool:
    """Return True if at least one SM↔driver pair shows significant coupling.

    Prints a warning if no coupling detected (soft gate — does not raise).
    """
    if summary.any_sm_coupling:
        return True
    print(
        f"WARNING [Feature 008 soft gate]: No significant SM↔driver coupling "
        f"detected for region {summary.region_id!r} "
        f"({summary.n_significant_pairs} significant directed pairs total). "
        f"Proceeding to multivariate embedding is NOT recommended, "
        f"but you may override this gate."
    )
    return False


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------


def persist_multivariate_results(
    ccm_summary: MultivariateCCMSummary | None = None,
    calibration_results: list[MultivariateCalibrationResult] | None = None,
    yaml_path: str | Path = "config/multivariate_results.yaml",
) -> Path:
    """Write CCM and calibration results to YAML."""
    yaml_path = Path(yaml_path)
    yaml_path.parent.mkdir(parents=True, exist_ok=True)

    # Load existing if present.
    if yaml_path.exists():
        with yaml_path.open("r", encoding="utf-8") as handle:
            payload = yaml.safe_load(handle) or {}
    else:
        payload = {}

    payload.setdefault("metadata", {})
    payload["metadata"]["updated"] = datetime.now(timezone.utc).isoformat()
    payload["metadata"]["feature"] = "008-multivariate-embedding"

    if ccm_summary is not None:
        payload.setdefault("ccm", {})
        payload["ccm"][ccm_summary.region_id] = ccm_summary.to_dict()

    if calibration_results:
        payload.setdefault("calibration", [])
        existing_keys = {
            (r["region_id"], tuple(r["columns"]))
            for r in payload["calibration"]
        }
        for result in calibration_results:
            key = (result.region_id, tuple(result.columns))
            if key in existing_keys:
                # Replace existing.
                payload["calibration"] = [
                    r for r in payload["calibration"]
                    if (r["region_id"], tuple(r["columns"])) != key
                ]
            payload["calibration"].append(result.to_dict())

    with yaml_path.open("w", encoding="utf-8") as handle:
        yaml.safe_dump(payload, handle, sort_keys=False)

    return yaml_path


__all__ = [
    "CCMResult",
    "MultivariateCCMSummary",
    "MultivariateCalibrationResult",
    "align_multivariate_series",
    "run_ccm_all_pairs",
    "build_ccm_summary",
    "soft_gate_check",
    "persist_multivariate_results",
    "_is_ccm_significant",
]
