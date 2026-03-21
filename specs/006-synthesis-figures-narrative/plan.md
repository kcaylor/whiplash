# Implementation Plan: Synthesis Figures and Narrative

**Branch**: `006-synthesis-figures-narrative` | **Date**: 2026-03-02 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/006-synthesis-figures-narrative/spec.md`

## Summary

Produce 4 publication-quality composite figures and a ~3,000-word narrative technical memo that constitute a complete proof-of-concept demonstration of the whiplash detection method. The synthesis notebook (`notebooks/06_synthesis_figures.ipynb`) loads all pre-computed results from notebooks 02–05 and composes them into coordinated multi-panel figures with consistent styling. New reusable figure functions are added to `src/viz.py` with a centralized color/style configuration. The narrative is written as markdown cells in the notebook and exported as a standalone `.md` file.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: matplotlib (gridspec, subplot_mosaic), cartopy, numpy, pandas, xarray, pyyaml — all already in pyproject.toml
**Storage**: Pre-computed NetCDF (velocity fields, dekadal SM), CSV (monthly precip/PET), YAML (events, embedding results) — read-only
**Testing**: pytest (unit tests for new viz functions), notebook execution as integration test
**Target Platform**: macOS/Linux development, Jupyter notebook
**Project Type**: Scientific analysis pipeline (notebooks + library modules)
**Performance Goals**: Full notebook execution < 5 minutes (all data pre-computed)
**Constraints**: Colorblind-safe palette (Okabe-Ito based), publication-quality output (300 dpi PNG + vector PDF)
**Scale/Scope**: 3 events, 4 figures, 1 narrative document

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| I. Reproducibility-First | PASS | Notebook loads from config/YAML, no hardcoded parameters; figures generated from pre-computed data |
| II. Scalability by Design | PASS | Figure functions parameterized by event/region config; reusable for any number of events |
| III. Separation of Concerns | PASS | Reusable functions in `src/viz.py`; notebook handles composition and narrative only |
| IV. Publication-Quality Output | PASS | This feature IS the publication-quality output; explicit styling standards defined |
| V. Validation Against Ground Truth | PASS | Figures directly present validation results from notebooks 04–05 |
| VI. Incremental Development | PASS | Notebook 06 is the final pipeline phase; depends on 02–05 outputs which are complete |

No violations. No complexity tracking needed.

## Project Structure

### Documentation (this feature)

```text
specs/006-synthesis-figures-narrative/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   └── viz-synthesis-api.md
└── tasks.md             # Phase 2 output (created by /speckit.tasks)
```

### Source Code (repository root)

```text
src/
└── viz.py               # Extended with synthesis figure functions + style config

notebooks/
└── 06_synthesis_figures.ipynb   # New notebook

figures/
├── png/                 # 4 new composite figures (300 dpi)
│   ├── fig1_conceptual_framework.png
│   ├── fig2_proof_of_concept.png
│   ├── fig3_seasonal_discrimination.png
│   └── fig4_geographic_context.png
└── pdf/                 # 4 new composite figures (vector)
    ├── fig1_conceptual_framework.pdf
    ├── fig2_proof_of_concept.pdf
    ├── fig3_seasonal_discrimination.pdf
    └── fig4_geographic_context.pdf

docs/
└── synthesis_narrative.md   # Exported narrative memo

tests/
└── unit/
    └── test_viz_synthesis.py   # Tests for new viz functions
```

**Structure Decision**: Extends existing `src/viz.py` with new synthesis figure functions and a centralized style configuration dict. No new modules needed — the synthesis notebook composes existing data loaders and the new figure functions.

## Constitution Re-Check (Post-Design)

| Principle | Status | Design Verification |
|-----------|--------|---------------------|
| I. Reproducibility-First | PASS | Style config is a module-level constant; event selection for Figure 3 is programmatic (not manual); notebook loads all data from config paths |
| II. Scalability by Design | PASS | All figure functions accept event config dicts; `plot_proof_of_concept()` loops over an arbitrary number of event bundles; sub-panel renderers accept any `ax` |
| III. Separation of Concerns | PASS | 10 new functions in `src/viz.py`; notebook only orchestrates loading and calling; narrative export is a reusable utility |
| IV. Publication-Quality Output | PASS | Centralized `SYNTHESIS_STYLE` dict; `apply_synthesis_style()` enforces consistency; `add_panel_label()` for (a)/(b)/(c); all figures saved PNG+PDF |
| V. Validation Against Ground Truth | PASS | Figure 2 directly presents velocity vs SPI/percentile detection; Figure 3 explicitly shows false positive discrimination |
| VI. Incremental Development | PASS | Notebook 06 is the documented final phase; all inputs come from saved intermediates in `data/processed/` |

All gates pass. No complexity violations.
