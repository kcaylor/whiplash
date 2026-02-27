# Implementation Plan: Embedding Calibration and Attractor Reconstruction

**Branch**: `003-embedding-calibration` | **Date**: 2026-02-26 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/003-embedding-calibration/spec.md`

## Summary

Implement Empirical Dynamic Modeling (EDM) embedding calibration for dekadal rootzone soil moisture time series across three Sub-Saharan Africa drought-to-flood event regions. The system uses pyEDM to determine optimal embedding parameters (E, τ, θ) via simplex projection and S-map analysis, reconstructs delay-coordinate attractors, and produces publication-quality visualizations of attractor geometry with seasonal loops and event-period highlighting. All results are persisted for downstream velocity-field analysis.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: pyEDM ≥ 2.0.0, xarray, dask, numpy, pandas, matplotlib (mpl_toolkits.mplot3d), pyyaml
**Storage**: YAML (config), NetCDF (skill curves), PNG/PDF (figures)
**Testing**: pytest with synthetic time series fixtures
**Target Platform**: Local workstation / Jupyter notebook environment
**Project Type**: Scientific analysis pipeline (library + notebooks)
**Performance Goals**: Embedding calibration completes within minutes per region (3 regions total for MVP)
**Constraints**: Input time series must be gap-free; pyEDM requires pandas DataFrame format
**Scale/Scope**: 3 regions (MVP); function signatures support future per-pixel scaling (~25K-150K pixels)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| I. Reproducibility-First | PASS | Config stored in YAML; cross-validation method documented; no stochastic methods (deterministic nearest-neighbor) |
| II. Scalability by Design | PASS | `optimize_embedding` accepts any 1D DataArray; mappable via apply_ufunc; results saved as NetCDF |
| III. Separation of Concerns | PASS | `edm_core.py` handles EDM logic; `viz.py` handles plotting; notebook orchestrates |
| IV. Publication-Quality Output | PASS | matplotlib static figures, PNG 300dpi + PDF, explicit styling, proper labels |
| V. Validation Against Ground Truth | PASS | Attractor visualizations compare event vs. normal-comparison periods from catalog |
| VI. Incremental Development | PASS | Notebook 03 follows 01→02 sequence; intermediate results saved to config/ and data/processed/ |

**Post-Phase 1 re-check**: All principles still pass. Data model uses YAML for config + NetCDF for arrays, consistent with constitution. API contracts follow separation of concerns.

## Project Structure

### Documentation (this feature)

```text
specs/003-embedding-calibration/
├── plan.md              # This file
├── spec.md              # Feature specification
├── research.md          # Phase 0: pyEDM API, cross-validation, data format decisions
├── data-model.md        # Phase 1: EmbeddingResult, SkillCurve, AttractorArray
├── quickstart.md        # Phase 1: usage examples
├── contracts/
│   ├── edm-core-api.md  # Phase 1: src/edm_core.py public API contract
│   └── viz-api.md       # Phase 1: src/viz.py additions contract
├── checklists/
│   └── requirements.md  # Spec quality checklist
└── tasks.md             # Phase 2 output (created by /speckit.tasks)
```

### Source Code (repository root)

```text
src/
├── __init__.py          # existing
├── data_utils.py        # existing — provides load_region_config, compute_regional_mean
├── events.py            # existing — provides load_events, get_event_by_id
├── edm_core.py          # NEW — optimize_embedding, reconstruct_attractor, smap_nonlinearity_test, calibrate_region, save/load results
└── viz.py               # MODIFIED — add plot_attractor_3d, plot_phase_portrait_2d, plot_embedding_comparison, plot_skill_curves

tests/
├── conftest.py          # existing
└── unit/
    ├── test_data_utils.py   # existing
    ├── test_events.py       # existing
    ├── test_viz.py          # existing
    ├── test_edm_core.py     # NEW — unit tests for embedding optimization, attractor reconstruction, persistence
    └── test_viz_attractor.py # NEW — unit tests for attractor visualization functions

notebooks/
├── 01_data_acquisition.ipynb    # existing
├── 02_event_catalog.ipynb       # existing
└── 03_embedding_calibration.ipynb # NEW — full calibration workflow, summary table, all visualizations

config/
├── events.yaml              # existing
├── params.yaml              # existing
└── embedding_results.yaml   # NEW (output) — persisted optimal E, τ, θ per region

data/processed/
└── embedding_skill_curves.nc # NEW (output) — E/τ/θ sweep curves per region

figures/
├── png/                     # NEW attractor and skill curve figures
└── pdf/                     # NEW attractor and skill curve figures
```

**Structure Decision**: Single-project structure (existing pattern). New module `edm_core.py` follows the constitution's module naming convention (`src/` for reusable code, `notebooks/` for exploration). Visualization additions go into existing `viz.py` rather than a new file, maintaining separation of concerns.

## Complexity Tracking

No constitution violations requiring justification. All principles pass.
