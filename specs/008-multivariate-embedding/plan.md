# Implementation Plan: Multivariate Attractor Embedding

**Branch**: `008-multivariate-embedding` | **Date**: 2026-04-17 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/008-multivariate-embedding/spec.md`

## Summary

Extend the EDM framework to use multivariate delay embedding, co-embedding soil moisture with precipitation and PET. The pipeline proceeds in stages: (1) test cross-variable coupling via CCM as a soft go/no-go gate, (2) optimize multivariate simplex/S-map embedding parameters, (3) test nonlinearity in the joint state space, (4) compute multivariate velocity anomalies alongside the existing univariate pipeline, and (5) produce a three-region synthesis comparison. All analysis uses regional-average dekadal time series (~620 time steps); point-scale is a follow-up if regional results are promising.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: pyEDM ≥2.0.0 (CCM, multivariate Simplex, multivariate SMap), xarray, dask, numpy, pandas, matplotlib, pyyaml (all already in `pyproject.toml`)
**Storage**: NetCDF (CF-compliant) for multivariate velocity fields; YAML for calibration results and CCM tables; CSV for aligned multivariate series
**Testing**: pytest for new functions in `src/`; integration verification via the diagnostic notebook
**Target Platform**: Local research workstation (macOS/Linux), notebook-driven workflow
**Project Type**: Research analysis pipeline (single-project layout, extends existing `src/` modules)
**Performance Goals**: Full pipeline (3 regions × CCM + calibration + nonlinearity + velocity) completes within 24 hours
**Constraints**: Must reuse existing `edm_core.py` calibration functions where possible; must not alter Feature 004 univariate velocity fields; multivariate pipeline complements (not replaces) univariate
**Scale/Scope**: ~620 dekadal observations per region; 3 regions; 3 variables (SM, precip, PET); CCM with 6 pairwise combinations per region; multivariate simplex sweeps over E=1..5, tau=1..3, and 3 variable combinations

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Compliance | Notes |
|-----------|------------|-------|
| I. Reproducibility-First | ✅ Pass | CCM uses fixed seed; all parameters in YAML config. New notebook follows narrative structure. |
| II. Scalability by Design | ✅ Pass | Per-region pipeline operates on 1D time series; mappable to spatial grids via apply_ufunc if later scaled. |
| III. Separation of Concerns | ✅ Pass | New code extends `src/edm_core.py` (CCM + multivariate wrappers) and `src/velocity.py` (multivariate Jacobian); new `src/multivariate.py` for alignment and orchestration. Notebook 08 imports from `src/`. |
| IV. Publication-Quality Output | ✅ Pass | Comparison figures follow existing PNG-300dpi + PDF conventions. |
| V. Validation Against Ground Truth | ✅ Pass | Multivariate metrics compared side-by-side against univariate and SPI/SPEI for all 3 documented events. |
| VI. Incremental Development | ✅ Pass | Notebook 08 phases match user stories (CCM → calibration → nonlinearity → velocity → synthesis). Intermediate outputs saved at each step. |

**Result**: All gates pass.

## Project Structure

### Documentation (this feature)

```text
specs/008-multivariate-embedding/
├── plan.md              # This file
├── spec.md              # Feature spec (existing)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   └── multivariate_api.md
├── checklists/
│   └── requirements.md  # Existing
└── tasks.md             # Phase 2 output (from /speckit.tasks)
```

### Source Code (repository root)

```text
src/
├── edm_core.py          # EXTEND: add run_ccm(), multivariate_simplex_sweep(), multivariate_smap_nonlinearity()
├── velocity.py          # EXTEND: add compute_multivariate_velocity() using existing _build_companion_jacobian
├── multivariate.py      # NEW: align_multivariate_series(), build_ccm_summary(), soft_gate_check(), orchestration
├── viz.py               # EXTEND: add ccm_convergence_plot(), multivariate_comparison_figure()
└── (existing modules unchanged: data_utils.py, conventional.py, events.py, diagnostics.py)

notebooks/
├── 08_multivariate_embedding.ipynb  # NEW: CCM → calibration → nonlinearity → velocity → synthesis

config/
├── multivariate_results.yaml        # NEW: CCM tables + multivariate calibration results

data/
└── processed/
    ├── {region_id}_multivariate_velocity_field.nc  # NEW: multivariate velocity fields
    └── {region_id}_aligned_multivariate.csv        # NEW: aligned SM+precip+PET series
```

**Structure Decision**: Single-project layout. New work adds one module (`src/multivariate.py`), extends two existing modules (`edm_core.py` for CCM/multivariate wrappers, `velocity.py` for multivariate Jacobian), and adds one notebook. The key architectural insight from research: `velocity.py` already implements multivariate S-map with Jacobian extraction — the existing `_build_companion_jacobian()` and coefficient extraction patterns work unchanged with multivariate column inputs.

## Phase 0: Research

See `research.md`. Resolved questions:
1. pyEDM CCM API — `pyEDM.CCM()` runs bidirectionally, returns `LibMeans` DataFrame with per-direction rho at each library size
2. pyEDM multivariate Simplex — `columns` parameter accepts space-separated names; E applies to the collective embedding
3. pyEDM multivariate S-map Jacobian — already implemented in `velocity.py`; coefficient extraction and companion matrix construction work unchanged
4. Data alignment strategy — all three variables available at dekadal; inner-join on time axis
5. CCM library size selection — use geometric progression from 10 to 90% of series length

## Phase 1: Design Artifacts

- **`data-model.md`**: Entity definitions for AlignedMultivariateSeries, CCMResult, MultivariateCCMSummary, MultivariateCalibrationResult, MultivariateVelocityField
- **`contracts/multivariate_api.md`**: Function signatures for new/extended functions
- **`quickstart.md`**: Step-by-step researcher walkthrough

## Complexity Tracking

No constitutional violations; section intentionally empty.
