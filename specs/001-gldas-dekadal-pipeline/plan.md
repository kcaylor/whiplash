# Implementation Plan: GLDAS Data Acquisition and Dekadal Processing Pipeline

**Branch**: `001-gldas-dekadal-pipeline` | **Date**: 2026-02-26 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-gldas-dekadal-pipeline/spec.md`

## Summary

Build a scalable data pipeline that downloads GLDAS-2.1 daily root-zone soil moisture for specified African regions, aggregates to dekadal (10-day) means following the FEWS NET convention, and outputs CF-compliant NetCDF datasets ready for embedding analysis. The pipeline must work for MVP (5 regional boxes) while being architected to scale to full Sub-Saharan Africa (~25K pixels at 0.25° resolution).

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: xarray, dask, numpy, earthaccess, matplotlib, cartopy, pyyaml
**Storage**: NetCDF files (CF-compliant) for processed data; YAML for configuration
**Testing**: pytest for unit tests; notebooks serve as integration tests
**Target Platform**: macOS/Linux workstations with NASA Earthdata credentials
**Project Type**: Scientific data pipeline (library + notebooks)
**Performance Goals**: Process 24 years of dekadal data for a 2°×2° region in <30 min (excluding download)
**Constraints**: Must handle datasets 100x larger via config changes only; dask-ready I/O
**Scale/Scope**: MVP: 5 regions × 24 years × 36 dekads/year ≈ 4,320 time points per region

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Evidence |
|-----------|--------|----------|
| I. Reproducibility-First | ✅ PASS | Config in YAML (FR-011), pinned deps in pyproject.toml, provenance in NetCDF metadata (FR-006) |
| II. Scalability by Design | ✅ PASS | xarray/dask I/O (Assumptions), 1D functions mappable to spatial dims (FR-012), SC-007 |
| III. Separation of Concerns | ✅ PASS | `src/data_utils.py` for pipeline logic, notebooks for exploration, `config/` for data |
| IV. Publication-Quality Output | ✅ PASS | QC figures meet publication standards (SC-005), PNG+PDF output (FR-010) |
| V. Validation Against Ground Truth | ✅ PASS | Comparison to FLDAS monthly means (SC-004), event catalog in events.yaml |
| VI. Incremental Development | ✅ PASS | Notebook 01_data_acquisition.ipynb is first phase, outputs to data/processed/ |

**Gate Result**: PASS — No violations. Proceed to Phase 0.

## Project Structure

### Documentation (this feature)

```text
specs/001-gldas-dekadal-pipeline/
├── plan.md              # This file
├── research.md          # Phase 0 output: NASA data access patterns
├── data-model.md        # Phase 1 output: Entity definitions
├── quickstart.md        # Phase 1 output: Getting started guide
├── contracts/           # Phase 1 output: Function signatures
└── tasks.md             # Phase 2 output (/speckit.tasks command)
```

### Source Code (repository root)

```text
src/
├── __init__.py
└── data_utils.py        # Data acquisition, aggregation, masking (FR-001 to FR-013)

config/
├── events.yaml          # Region definitions with lat/lon bounds
└── params.yaml          # Processing parameters (date range, variables)

data/
├── raw/                 # Downloaded GLDAS NetCDF (gitignored)
├── processed/           # Dekadal aggregates, regional extracts
└── external/            # Reference data (FLDAS monthly for validation)

notebooks/
└── 01_data_acquisition.ipynb  # Pipeline execution and QC figures

figures/
├── png/                 # 300 dpi raster figures
└── pdf/                 # Vector figures

tests/
└── unit/
    └── test_data_utils.py  # Unit tests for aggregation logic
```

**Structure Decision**: Single project structure following constitution's Separation of Concerns (Principle III). The `src/data_utils.py` module contains all reusable functions; `notebooks/01_data_acquisition.ipynb` orchestrates the pipeline and generates QC figures.

## Complexity Tracking

> No constitution violations requiring justification.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| N/A | N/A | N/A |
