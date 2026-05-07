# Implementation Plan: Point-Scale Embedding Recovery

**Branch**: `007-pointscale-embedding-recovery` | **Date**: 2026-04-14 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/007-pointscale-embedding-recovery/spec.md`

## Summary

Diagnose whether the EDM whiplash framework's collapse to E=1 linear is an artifact of excessive smoothing (regional spatial averaging + dekadal temporal aggregation) or a genuine property of the soil moisture signal. Re-download GLDAS-2.1 raw 3-hourly data for a climatology-stratified subset of grid cells (5-10 per region across the wet/dry gradient), aggregate to daily / pentadal / dekadal resolutions, and run the existing embedding calibration across nested spatial scales (single cell, 3x3, 5x5, full regional). Produce a structured diagnostic comparison of (E, tau, theta, rho, nonlinearity_confirmed) across all scale × resolution combinations plus a written interpretation that lets the researcher judge methodological viability.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: pyEDM ≥2.0.0, xarray, dask, numpy, pandas, matplotlib, earthaccess, pyyaml (all already in `pyproject.toml`)
**Storage**: NetCDF (CF-compliant) for raw and aggregated grid-cell time series; YAML for cell selection metadata and calibration results; CSV/Markdown for diagnostic summary
**Testing**: pytest for new functions in `src/`; integration verification via the diagnostic notebook
**Target Platform**: Local research workstation (macOS/Linux), notebook-driven workflow
**Project Type**: Research analysis pipeline (single-project layout, extends existing `src/` modules)
**Performance Goals**: Full diagnostic (3 regions × ~7 cells × 3 temporal resolutions × 4 spatial scales ≈ 250 calibration runs) completes within 24 hours on a standard workstation
**Constraints**: Must reuse existing `edm_core.optimize_embedding()` and `edm_core.smap_nonlinearity_test()` without modification; must not alter existing dekadal cache or break existing notebooks 01-06
**Scale/Scope**: Grid-cell time series of length ~8,400 daily / ~1,680 pentadal / ~840 dekadal observations over 2001-2024; data download volume modest (per-cell 3-hourly × ~25 years ≈ 70k records per cell)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Compliance | Notes |
|-----------|------------|-------|
| I. Reproducibility-First | ✅ Pass | Cell selection uses fixed random seed within terciles (FR-001a). All parameters in YAML config. New notebook follows narrative structure. |
| II. Scalability by Design | ✅ Pass | Per-cell extraction uses xarray; calibration loop iterates over cells without nested Python pixel loops. The diagnostic itself is a small fixed grid; if it succeeds, the validated method can later be apply_ufunc-ed across continental grids. |
| III. Separation of Concerns | ✅ Pass | New code lives in `src/` modules: `data_utils.py` (point-cell download/aggregation), `edm_core.py` (unchanged — reused), new `diagnostics.py` for cell selection and result aggregation. Notebook 07 imports and orchestrates. |
| IV. Publication-Quality Output | ✅ Pass | Diagnostic figure (E and theta heatmaps across scale × resolution) follows existing PNG-300dpi + PDF convention via `viz.py` extensions. |
| V. Validation Against Ground Truth | ✅ Pass (scoped) | This feature is itself a validation/diagnostic for the methodology; its "ground truth" is the embedding theory's expectation that point-scale data should yield E>1 with confirmed nonlinearity. No new whiplash metrics introduced. |
| VI. Incremental Development | ✅ Pass | Adds notebook 07 as a new phase; does not modify earlier notebooks. Intermediate outputs (raw NetCDFs, aggregated NetCDFs, calibration results) saved at each step for checkpoint recovery. |

**Result**: All gates pass. No constitutional violations. No Complexity Tracking entries required.

## Project Structure

### Documentation (this feature)

```text
specs/007-pointscale-embedding-recovery/
├── plan.md              # This file
├── spec.md              # Feature spec (existing)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output (config schemas, function signatures)
│   ├── pointcell_config.schema.yaml
│   └── diagnostics_api.md
├── checklists/
│   └── requirements.md  # Existing (from /speckit.specify)
└── tasks.md             # Phase 2 output (from /speckit.tasks)
```

### Source Code (repository root)

```text
src/
├── data_utils.py        # EXTEND: add point-cell GLDAS download + multi-resolution aggregation
├── edm_core.py          # REUSE unchanged: optimize_embedding(), smap_nonlinearity_test()
├── diagnostics.py       # NEW: cell selection (climatology stratification), result aggregation, summary table builders
├── viz.py               # EXTEND: diagnostic heatmap (E, theta over scale × resolution)
└── (existing modules unchanged: velocity.py, conventional.py, events.py)

notebooks/
├── 07_pointscale_diagnostic.ipynb  # NEW: orchestrates download → aggregation → calibration → summary

config/
├── pointcell_selection.yaml         # NEW: per-region selected cell coordinates + tercile assignments (output of selection step, checked in for reproducibility)
└── pointcell_results.yaml           # NEW: calibration results indexed by (region, cell_id, spatial_scale, temporal_resolution)

data/
├── raw/gldas_pointcells/            # NEW (gitignored): 3-hourly NetCDFs per cell
└── processed/pointcells/            # NEW (gitignored): aggregated daily/pentadal/dekadal NetCDFs per cell

tests/
├── unit/test_pointcell_aggregation.py  # NEW: daily/pentadal/dekadal aggregation correctness
└── unit/test_cell_selection.py         # NEW: climatology stratification reproducibility

docs/
└── pointscale_diagnostic_memo.md    # NEW: written interpretation deliverable (FR-007a)
```

**Structure Decision**: Single-project layout consistent with existing whiplash repo. New work extends `src/data_utils.py` (download/aggregation) and adds one new module (`src/diagnostics.py`), one new notebook (`07_pointscale_diagnostic.ipynb`), and one new memo document. The existing `edm_core.py` is reused unchanged — this is a key constraint, since the whole point is to test whether the same calibration algorithm gives different answers when fed differently-preprocessed data.

## Phase 0: Research

See `research.md`. Resolved questions:
1. GLDAS-2.1 3-hourly download mechanism (earthaccess granules, per-cell subsetting)
2. Climatology-stratified sampling implementation (tercile partition, balanced draw)
3. Aggregation to daily/pentadal/dekadal (unweighted means, edge handling at series boundary)
4. Output format for nested calibration results (long-format DataFrame indexed by region/cell/scale/resolution)
5. Diagnostic figure design (heatmap matrix per region, with overlay of nonlinearity_confirmed)

## Phase 1: Design Artifacts

- **`data-model.md`**: Entity definitions for SelectedCell, CellTimeSeries, ClusterTimeSeries, CalibrationResult, DiagnosticSummary
- **`contracts/pointcell_config.schema.yaml`**: YAML schema for `pointcell_selection.yaml` and `pointcell_results.yaml`
- **`contracts/diagnostics_api.md`**: Function signatures for new functions in `data_utils.py`, `diagnostics.py`, and `viz.py`
- **`quickstart.md`**: Step-by-step researcher walkthrough for running the diagnostic end-to-end

## Complexity Tracking

No constitutional violations; section intentionally empty.
