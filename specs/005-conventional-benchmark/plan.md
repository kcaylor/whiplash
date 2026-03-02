# Implementation Plan: Conventional Index Benchmarking

**Branch**: `005-conventional-benchmark` | **Date**: 2026-02-27 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/005-conventional-benchmark/spec.md`

## Summary

Compute SPI and SPEI at 1, 3, and 6 month accumulation windows for all catalog regions using scipy.stats (gamma for SPI, fisk/log-logistic for SPEI), apply percentile-based soil moisture thresholds for compound event detection, and build a systematic comparison framework evaluating hit rates, false alarms, lead times, and seasonal false positive rates against the velocity anomaly whiplash metric. Produces three publication-quality comparison figures (Method Comparison Dashboard, Seasonal False Positive, Detection Summary heatmap) and an analysis notebook.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: scipy.stats (gamma, fisk, norm), xarray, numpy, pandas, matplotlib (all existing or transitive)
**Storage**: In-memory DataFrames for indices; NetCDF for downloaded CHIRPS/GLDAS data; PNG/PDF for figures
**Testing**: pytest (`tests/unit/test_conventional.py`)
**Target Platform**: macOS/Linux workstation
**Project Type**: Scientific analysis library + Jupyter notebook
**Performance Goals**: All conventional index computations complete within 10 minutes per region (SC-006)
**Constraints**: No new package dependencies; scipy is already installed as pyEDM transitive dependency (will add explicitly to pyproject.toml)
**Scale/Scope**: 3 catalog regions, ~44 years of monthly data each (~528 monthly timesteps), ~1500 dekadal timesteps per region

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| I. Reproducibility-First | PASS | All configs in YAML, notebook has clear narrative structure, data provenance tracked |
| II. Scalability by Design | PASS | Functions operate on 1D time series (pd.Series), mappable over spatial dimensions. No pixel-level Python loops. |
| III. Separation of Concerns | PASS | `src/conventional.py` for computation (named in constitution), `src/viz.py` for figures, `notebooks/05_benchmark_comparison.ipynb` for exploration. Notebooks import from `src/`. |
| IV. Publication-Quality Output | PASS | Three figure types with explicit matplotlib styling, saved in PNG (300 dpi) + PDF via `save_figure()` |
| V. Validation Against Ground Truth | PASS | This feature IS the validation comparison mandated by Principle V. Side-by-side SPI/SPEI comparison. Both positive and negative validation cases included. |
| VI. Incremental Development | PASS | Notebook 05 in the defined sequence. Dependencies on features 001, 002, 004 (all complete). Intermediate outputs saved. |

**Post-Design Re-check**: All principles still PASS. No violations introduced during design.

## Project Structure

### Documentation (this feature)

```text
specs/005-conventional-benchmark/
├── plan.md              # This file
├── research.md          # Phase 0: SPI/SPEI algorithms, GLDAS PET, comparison design
├── data-model.md        # Phase 1: ConventionalIndex, PercentileThreshold, CompoundTransition, DetectionComparison
├── quickstart.md        # Phase 1: Validation code snippets
├── contracts/
│   ├── conventional-api.md    # src/conventional.py public API
│   └── viz-benchmark-api.md   # Benchmark viz functions for src/viz.py
└── tasks.md             # Phase 2 output (/speckit.tasks command)
```

### Source Code (repository root)

```text
src/
├── conventional.py      # NEW: SPI/SPEI computation, percentile detection, comparison framework
├── data_utils.py        # MODIFIED: Add download_gldas_monthly_pet() function
├── viz.py               # MODIFIED: Add 3 benchmark comparison figure functions
├── velocity.py          # EXISTING: load_velocity_field(), classify_whiplash() (read-only dependency)
└── events.py            # EXISTING: load_events() (read-only dependency)

tests/
└── unit/
    └── test_conventional.py  # NEW: Unit tests for SPI, SPEI, percentile, comparison

notebooks/
└── 05_benchmark_comparison.ipynb  # NEW: Complete analysis notebook

pyproject.toml           # MODIFIED: Add scipy to explicit dependencies
```

**Structure Decision**: Single project layout (existing pattern). New module `src/conventional.py` follows constitution naming. Three new viz functions added to existing `src/viz.py`. One new data acquisition function added to existing `src/data_utils.py`.

## Complexity Tracking

> No constitution violations. No complexity justifications needed.
