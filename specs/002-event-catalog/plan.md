# Implementation Plan: Event Catalog and Historical Documentation

**Branch**: `002-event-catalog` | **Date**: 2026-02-26 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/002-event-catalog/spec.md`

## Summary

Create a well-documented catalog of 3-5 compound drought-to-flood events in Sub-Saharan Africa with complete metadata (geographic bounds, temporal periods, climate drivers, literature references, agricultural impacts) stored in `config/events.yaml`, along with an event catalog notebook (`notebooks/02_event_catalog.ipynb`) that provides literature-backed narratives, regional maps, and CHIRPS precipitation anomaly time series for both event periods and negative controls.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: xarray, dask, numpy, matplotlib, cartopy, pyyaml, requests (for CHIRPS access)
**Storage**: YAML (config/events.yaml), NetCDF (CHIRPS data cache), Jupyter notebooks
**Testing**: pytest for utility functions, notebook execution as integration test
**Target Platform**: Local development / research workstation
**Project Type**: Research artifact (configuration + documentation notebook)
**Performance Goals**: Notebook renders all visualizations in <60 seconds
**Constraints**: CHIRPS data coverage 1981-present; events must have peer-reviewed documentation
**Scale/Scope**: 3-5 events with ~15 visualizations total (maps + time series per event and controls)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Requirement | Compliance |
|-----------|-------------|------------|
| I. Reproducibility-First | Configuration in YAML, not hardcoded | ✅ events.yaml stores all event parameters |
| I. Reproducibility-First | Data provenance tracked | ✅ Literature references in YAML, CHIRPS source documented |
| II. Scalability by Design | xarray with lazy loading for NetCDF | ✅ CHIRPS access will use xarray |
| II. Scalability by Design | Outputs as CF-compliant NetCDF | ⚠️ N/A for this feature (output is notebook + YAML) |
| III. Separation of Concerns | src/ for modules, notebooks/ for exploration | ✅ Visualization utilities in src/viz.py, event loading can use existing patterns |
| III. Separation of Concerns | Config in config/, no code | ✅ events.yaml is data-only |
| IV. Publication-Quality Output | Explicit matplotlib styling | ✅ Will use project's viz.py patterns |
| IV. Publication-Quality Output | PNG + PDF output | ✅ Notebook figures saved in both formats |
| V. Validation Against Ground Truth | Event catalog with literature references | ✅ **This feature creates the catalog** |
| V. Validation Against Ground Truth | Positive and negative controls | ✅ Spec requires both event periods and normal_comparison_years |
| VI. Incremental Development | Notebook 02 in sequence | ✅ Follows existing notebook 01 |
| VI. Incremental Development | Intermediate outputs to data/processed/ | ✅ CHIRPS extracts cached locally |

**Gate Status**: PASS - All applicable principles satisfied.

## Project Structure

### Documentation (this feature)

```text
specs/002-event-catalog/
├── plan.md              # This file
├── research.md          # Phase 0: Event research findings
├── data-model.md        # Phase 1: YAML schema definition
├── quickstart.md        # Phase 1: Usage guide
└── tasks.md             # Phase 2: Implementation tasks (created by /speckit.tasks)
```

### Source Code (repository root)

```text
config/
└── events.yaml              # Enhanced event catalog (primary deliverable)

notebooks/
├── 01_data_acquisition.ipynb  # Existing
└── 02_event_catalog.ipynb     # New: Event documentation notebook

src/
├── __init__.py              # Existing
├── data_utils.py            # Existing (may add CHIRPS access)
└── viz.py                   # Existing (may add event visualization helpers)

data/
└── external/
    └── chirps/              # Cached CHIRPS precipitation data
```

**Structure Decision**: Extends existing single-project structure. Primary outputs are config/events.yaml (enhanced schema) and notebooks/02_event_catalog.ipynb (new notebook in the established sequence).

## Complexity Tracking

No constitution violations requiring justification. The feature aligns with all principles.
