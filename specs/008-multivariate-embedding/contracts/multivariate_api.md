# Internal API Contracts: Multivariate Attractor Embedding

**Date**: 2026-04-17
**Scope**: Function signatures for new and extended functions. Strictly internal.

---

## `src/multivariate.py` (new module)

### `align_multivariate_series(...)`

```python
def align_multivariate_series(
    region_id: str,
    sm_path: Path,
    precip_path: Path,
    pet_path: Path,
    sm_variable: str = "rootzone_sm_mean",
    output_path: Path | None = None,
) -> pd.DataFrame:
    """
    Load dekadal SM, precip, and PET for one region and align to a common
    time axis via inner-join. Drop timesteps with any NaN. Optionally save
    as CSV.

    Returns DataFrame with columns: time, sm, precip, pet.
    """
```

### `run_ccm_all_pairs(...)`

```python
def run_ccm_all_pairs(
    aligned_df: pd.DataFrame,
    variables: list[str] = ["sm", "precip", "pet"],
    E_per_var: dict[str, int] | None = None,
    library_sizes: list[int] | None = None,
    sample: int = 100,
    seed: int = 42,
) -> list[CCMResult]:
    """
    Run pairwise CCM for all ordered pairs among the given variables.
    Each call to pyEDM.CCM() produces both directions automatically.

    E_per_var: mapping variable -> embedding dimension for CCM. Defaults
    to E=1 for sm (from Feature 003), E=2 for precip and pet.
    library_sizes: if None, auto-computed as geometric progression from
    10% to 90% of series length.

    Returns list of CCMResult (one per unordered pair, containing both directions).
    """
```

### `build_ccm_summary(...)`

```python
def build_ccm_summary(
    ccm_results: list[CCMResult],
    region_id: str,
    rho_threshold: float = 0.3,
    allow_non_monotonic_steps: int = 1,
) -> MultivariateCCMSummary:
    """
    Aggregate pairwise CCM results for one region. Apply significance
    criterion (rho > threshold at max L, monotonically increasing with
    at most allow_non_monotonic_steps exceptions). Return summary with
    soft-gate recommendation.
    """
```

### `soft_gate_check(summary)`

```python
def soft_gate_check(summary: MultivariateCCMSummary) -> bool:
    """
    Return True if at least one SM↔driver pair shows significant coupling.
    If False, print a warning recommending against proceeding (but do not
    raise or halt). The researcher decides.
    """
```

---

## `src/edm_core.py` (extended)

### `run_ccm(...)`

```python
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
    """
    Thin wrapper around pyEDM.CCM(). Returns the LibMeans DataFrame
    with columns [LibSize, "{columns}:{target}", "{target}:{columns}"].
    """
```

### `multivariate_simplex_sweep(...)`

```python
def multivariate_simplex_sweep(
    df: pd.DataFrame,
    columns: list[str],
    target: str,
    E_range: range = range(1, 6),
    tau_range: tuple[int, ...] = (1, 2, 3),
    exclusion_radius: int = 1,
) -> dict[str, Any]:
    """
    Sweep E and tau for a multivariate Simplex configuration.
    Columns are passed as a space-separated string to pyEDM.Simplex().

    Returns dict with: optimal_E, optimal_tau, peak_rho, skill_curves (E_sweep, tau_sweep).
    """
```

### `multivariate_smap_nonlinearity(...)`

```python
def multivariate_smap_nonlinearity(
    df: pd.DataFrame,
    columns: list[str],
    target: str,
    E: int,
    tau: int = 1,
    theta_range: tuple[float, ...] = (0, 0.5, 1, 1.5, 2, 3, 4, 5, 6, 7, 8),
    exclusion_radius: int = 1,
) -> dict[str, Any]:
    """
    S-map theta sweep on a multivariate embedding. Same logic as
    smap_nonlinearity_test() but accepting multiple columns.

    Returns: optimal_theta, nonlinearity_confirmed, theta_sweep DataFrame.
    """
```

---

## `src/velocity.py` (extended)

### `compute_multivariate_velocity(...)`

```python
def compute_multivariate_velocity(
    aligned_df: pd.DataFrame,
    columns: list[str],
    target: str,
    E: int,
    tau: int,
    theta: float,
    exclusion_radius: int = 1,
) -> xr.Dataset:
    """
    Compute velocity metrics on the multivariate manifold.

    Uses the existing compute_smap_jacobian() pattern (SMap with multi-column
    input, extract coefficients, build companion Jacobian) but with the
    multivariate column set. Velocity vectors are multi-dimensional;
    speed = Euclidean norm, direction_anomaly = angle between expected and
    observed velocity vectors.

    Returns xr.Dataset with variables: speed_expected, speed_observed,
    direction_anomaly, whiplash_index, plus metadata attrs.
    """
```

---

## `src/viz.py` (extended)

### `ccm_convergence_plot(...)`

```python
def ccm_convergence_plot(
    ccm_results: list[CCMResult],
    region_id: str,
    output_dir: Path,
    formats: tuple[str, ...] = ("png", "pdf"),
    dpi: int = 300,
) -> dict[str, Path]:
    """
    Grid of convergence curves: one subplot per unordered pair,
    both directions plotted. Significant pairs highlighted.
    Threshold line at rho=0.3.
    """
```

### `multivariate_comparison_figure(...)`

```python
def multivariate_comparison_figure(
    univariate_velocity: xr.Dataset,
    multivariate_velocity: xr.Dataset,
    event_config: dict,
    region_id: str,
    output_dir: Path,
    formats: tuple[str, ...] = ("png", "pdf"),
    dpi: int = 300,
) -> dict[str, Path]:
    """
    Side-by-side comparison: univariate vs multivariate whiplash_index
    time series, with event window shading. Same style as Feature 006
    money plots.
    """
```

---

## `src/edm_core.py` — REUSED UNCHANGED

`optimize_embedding()`, `smap_nonlinearity_test()`, `calibrate_region()` — these univariate functions are not modified. They remain the baseline against which multivariate results are compared.

## `src/velocity.py` — REUSED PATTERNS

`compute_smap_jacobian()`, `_build_companion_jacobian()`, `_compute_velocity_metrics()`, `seasonal_velocity_climatology()`, `classify_whiplash()` — the core Jacobian and velocity patterns are reused. The new `compute_multivariate_velocity()` calls these internal functions with multivariate column inputs.
