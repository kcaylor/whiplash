# Quickstart: Multivariate Attractor Embedding

**Date**: 2026-04-17
**Audience**: Researcher running the multivariate pipeline for the first time.

## Prerequisites

1. Existing whiplash environment installed (`pyproject.toml`, pyEDM >=2.0).
2. Dekadal SM regional NetCDFs present in `data/processed/` for all 3 regions.
3. Dekadal precipitation and PET data available (or daily sources to aggregate from).
4. Univariate baseline results in `config/embedding_results.yaml` (Feature 003).
5. Univariate velocity fields in `data/processed/` (Feature 004).

## End-to-End Walkthrough

### Step 1 — Align multivariate series (fast, no downloads)

```python
from src.multivariate import align_multivariate_series

aligned = align_multivariate_series(
    region_id="east_africa_2010_2011",
    sm_path=Path("data/processed/east_africa_2010_2011_dekadal.nc"),
    precip_path=Path("data/processed/east_africa_2010_2011_precip_dekadal.csv"),
    pet_path=Path("data/processed/east_africa_2010_2011_pet_dekadal.csv"),
    output_path=Path("data/processed/east_africa_2010_2011_aligned_multivariate.csv"),
)
```

**Verify**: CSV has ~620 rows with columns `time, sm, precip, pet`, no NaN.

### Step 2 — Run CCM (soft go/no-go gate, ~5 min)

```python
from src.multivariate import run_ccm_all_pairs, build_ccm_summary, soft_gate_check

ccm_results = run_ccm_all_pairs(aligned)
summary = build_ccm_summary(ccm_results, region_id="east_africa_2010_2011")

if soft_gate_check(summary):
    print("CCM gate passed — at least one SM↔driver pair shows coupling.")
else:
    print("WARNING: No significant SM↔driver coupling detected.")
    print("Proceeding is not recommended, but you may override.")
```

**Verify**: CCM convergence table shows rho values at 7 library sizes for each pair. Inspect for monotonic increase.

### Step 3 — Multivariate simplex calibration (~10 min)

```python
from src.edm_core import multivariate_simplex_sweep

configs = [
    (["sm"], "sm"),                    # univariate baseline
    (["sm", "precip"], "sm"),          # SM + precip
    (["sm", "pet"], "sm"),             # SM + PET
    (["sm", "precip", "pet"], "sm"),   # SM + precip + PET
]
for columns, target in configs:
    result = multivariate_simplex_sweep(aligned, columns=columns, target=target)
    print(f"{columns}: E={result['optimal_E']} rho={result['peak_rho']:.4f}")
```

**Verify**: At least one multi-variable configuration achieves rho >= univariate baseline.

### Step 4 — Nonlinearity test (~5 min)

```python
from src.edm_core import multivariate_smap_nonlinearity

# Use the best configuration from Step 3
result = multivariate_smap_nonlinearity(
    aligned, columns=best_columns, target="sm", E=best_E, tau=best_tau,
)
print(f"theta={result['optimal_theta']:.2f} nonlinear={result['nonlinearity_confirmed']}")
```

### Step 5 — Multivariate velocity anomalies (~10 min)

```python
from src.velocity import compute_multivariate_velocity

mv_velocity = compute_multivariate_velocity(
    aligned, columns=best_columns, target="sm",
    E=best_E, tau=best_tau, theta=best_theta,
)
mv_velocity.to_netcdf("data/processed/east_africa_2010_2011_multivariate_velocity_field.nc")
```

### Step 6 — Comparison figures

```python
from src.viz import multivariate_comparison_figure
import xarray as xr

uv_velocity = xr.open_dataset("data/processed/east_africa_2010_2011_velocity_field.nc")
multivariate_comparison_figure(uv_velocity, mv_velocity, event_config, region_id, output_dir)
```

## Smoke-Test (Faster Variant)

Run Steps 1-3 only on East Africa 2010-2011. If multivariate simplex shows rho improvement, proceed to Steps 4-6. Skip the other two regions until one-region results are validated.

**Expected smoke-test runtime**: ~20 minutes end-to-end.

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| Aligned series has <<620 rows | Large gap overlap between variables | Check individual variable coverage; may need to gap-fill one source |
| CCM shows no convergence for any pair | Variables may not be causally coupled at this resolution | This is the null result — document faithfully, consider Feature 008 closed |
| Multivariate simplex rho < univariate | Added variables introduce noise, not signal | Try SM+precip only or SM+PET only; one driver may dominate |
| S-map crashes with singular matrix | E×columns > safe threshold relative to N | Reduce E or drop one co-embedded variable |
| Velocity metrics all near zero | Multivariate Jacobian near-identity | Embedding may not capture dynamics; check theta (should be >0) |
