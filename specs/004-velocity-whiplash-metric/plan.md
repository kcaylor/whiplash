# Implementation Plan: Velocity Field and Whiplash Metric Computation

**Branch**: `004-velocity-whiplash-metric` | **Date**: 2026-02-27 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/004-velocity-whiplash-metric/spec.md`

## Summary

Compute S-map Jacobians at every point on the reconstructed attractor using seasonally-windowed leave-one-year-out cross-validation, derive expected and observed velocity fields, calculate scalar whiplash metrics (speed ratio, direction anomaly, whiplash index, signed decomposition), characterize seasonal velocity climatology, and validate the metrics against three documented drought-to-flood compound events with publication-quality figures (Money Plot, Attractor Departure, Speed Profile).

Key technical approach: Use pyEDM SMap() with `embedded=True` and `validLib` boolean vectors for seasonal windowing. Reconstruct the full E×E Jacobian from the single SMap coefficient row using the companion matrix structure for univariate delay embeddings. Handle near-zero velocity with 1st-percentile clamping and the Kahan formula for numerically stable direction computation.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: pyEDM ≥2.0.0, xarray, dask, numpy, pandas, matplotlib, cartopy, pyyaml (all existing in pyproject.toml)
**Storage**: NetCDF (CF-compliant) for velocity fields, YAML for configuration (existing patterns)
**Testing**: pytest (existing configuration in pyproject.toml)
**Target Platform**: Local workstation / Jupyter notebooks
**Project Type**: Scientific analysis library + notebooks
**Performance Goals**: MVP targets 3 regional time series (~180–876 timesteps each); each S-map fit uses ~70 library points and completes in ~ms. Full pipeline per region should complete in <5 minutes.
**Constraints**: No new dependencies needed. pyEDM SMap() requires `validLib` for non-contiguous library selection. Jacobian companion matrix structure is exact for univariate delay embeddings.
**Scale/Scope**: MVP: 3 regions × ~800 timesteps = ~2,400 S-map fits. Future: 150K pixels × 876 timesteps = ~130M fits (parallelizable).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| I. Reproducibility-First | PASS | All parameters from config YAML. Velocity fields persisted as NetCDF. Notebook has narrative structure. |
| II. Scalability by Design | PASS | `compute_smap_jacobian` operates on 1D time series, mappable via apply_ufunc. NetCDF output with proper coordinates. FR-016 requires parallel support. |
| III. Separation of Concerns | PASS | `src/velocity.py` for computation, `src/viz.py` for figures, `notebooks/04_*.ipynb` for workflow. No complex logic in notebooks. |
| IV. Publication-Quality Output | PASS | Three figure types with explicit matplotlib styling, PNG+PDF output, proper labels/colorbars/units. |
| V. Validation Against Ground Truth | PASS | Core purpose of this feature — whiplash metric validated against 3 documented events with positive and negative cases. |
| VI. Incremental Development | PASS | Notebook 04 follows notebook 03. Intermediate outputs saved to data/processed/. Builds on features 001–003. |

**Post-design re-check**: All principles still pass. No new dependencies required. The `validLib` approach for seasonal windowing is pure pyEDM API usage, no custom C++/compilation needed.

## Project Structure

### Documentation (this feature)

```text
specs/004-velocity-whiplash-metric/
├── plan.md
├── spec.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── velocity-api.md
│   └── viz-velocity-api.md
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
src/
├── velocity.py              # NEW: S-map Jacobian, velocity field, whiplash metrics
├── edm_core.py              # EXISTING: embedding calibration, attractor reconstruction
├── viz.py                   # MODIFIED: add plot_money_figure, plot_attractor_vectors, plot_speed_profile_polar
├── events.py                # EXISTING: event catalog access
└── data_utils.py            # EXISTING: data I/O utilities

tests/
└── unit/
    ├── test_velocity.py     # NEW: unit tests for velocity module
    └── test_viz_velocity.py # NEW: unit tests for velocity visualization functions

notebooks/
└── 04_velocity_anomaly.ipynb # NEW: full velocity analysis and validation workflow

config/
├── events.yaml              # EXISTING: event catalog
└── embedding_results.yaml   # EXISTING: calibrated E, τ, θ per region

data/processed/
├── {region}_velocity_field.nc  # OUTPUT: persisted velocity fields
└── ...

figures/
├── png/                     # OUTPUT: PNG figures (300 dpi)
└── pdf/                     # OUTPUT: PDF figures (vector)
```

**Structure Decision**: Follows the existing flat module structure in `src/`. The new `velocity.py` module joins `edm_core.py`, `viz.py`, `events.py`, and `data_utils.py` as a peer module. This matches Constitution Principle III — each module has a single, well-defined purpose. The constitution explicitly names `velocity.py` for "Velocity field computation, anomaly metrics."

## Complexity Tracking

No constitution violations. No complexity tracking needed.
