# Tasks: GLDAS Data Acquisition and Dekadal Processing Pipeline

**Input**: Design documents from `/specs/001-gldas-dekadal-pipeline/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/

**Tests**: Unit tests for core aggregation logic as specified in plan.md (pytest).

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

## Path Conventions

- **Single project**: `src/`, `tests/`, `config/`, `notebooks/` at repository root
- Paths follow the structure defined in plan.md

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization, directory structure, and dependency configuration

- [X] T001 Create directory structure per plan.md: src/, config/, data/raw/, data/processed/, data/external/, notebooks/, figures/png/, figures/pdf/, tests/unit/
- [X] T002 Initialize Python project with pyproject.toml including dependencies: xarray, dask, numpy, earthaccess, matplotlib, cartopy, pyyaml, pytest
- [X] T003 [P] Create src/__init__.py with package metadata
- [X] T004 [P] Create .gitignore with entries for data/raw/, *.nc4, *.nc, __pycache__, .env

**Checkpoint**: Project structure ready for development

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Configuration files and shared utilities that ALL user stories depend on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Create config/events.yaml with 5 MVP region definitions (east_africa_2010, southern_africa_2015, sahel_2012, horn_2011, zambezi_2019) per data-model.md schema
- [X] T006 [P] Create config/params.yaml with processing parameters (date_start, date_end, variables, interpolate_gaps, output_spatial, output_figures) per data-model.md ProcessingConfig schema
- [X] T007 [P] Implement load_region_config() in src/data_utils.py per contracts/data_utils.md
- [X] T008 [P] Implement load_processing_config() in src/data_utils.py per contracts/data_utils.md

**Checkpoint**: Foundation ready - configuration loading works, user story implementation can begin

---

## Phase 3: User Story 1 - Download Regional Soil Moisture Data (Priority: P1) 🎯 MVP

**Goal**: Download GLDAS-2.1 soil moisture data for regions defined in config/events.yaml

**Independent Test**: Run download for one region (east_africa_2010) for a 1-month period; verify .nc4 files in data/raw/ with correct spatial extent

### Implementation for User Story 1

- [X] T009 [US1] Implement authenticate_earthdata() in src/data_utils.py per contracts/data_utils.md - handles env vars, .netrc, interactive login
- [X] T010 [US1] Implement download_gldas_region() in src/data_utils.py per contracts/data_utils.md - uses earthaccess.search_data() and earthaccess.download()
- [X] T011 [US1] Add resumable download with progress tracking (download_progress.json) in download_gldas_region()
- [X] T012 [US1] Add retry logic with exponential backoff (3 attempts, 30s/60s/120s) for network failures in download_gldas_region()
- [X] T013 [US1] Create notebooks/01_data_acquisition.ipynb Section 1: Authentication and single-region download demonstration
- [X] T014 [US1] Add prime meridian handling in download_gldas_region() for regions spanning lon -10 to +10

**Checkpoint**: User Story 1 complete - can download GLDAS data for any configured region

---

## Phase 4: User Story 2 - Aggregate to Dekadal Means (Priority: P2)

**Goal**: Aggregate downloaded 3-hourly data to dekadal (10-day) means following FEWS NET convention

**Independent Test**: Load downloaded .nc4 files, run aggregation, verify output has 36 dekads per year with correct midpoint timestamps (day 5, 15, 25/26)

### Unit Tests for User Story 2

- [X] T015 [P] [US2] Create tests/unit/test_data_utils.py with test_aggregate_to_dekadal() - verify 31-day month produces 3 dekads, 28-day month produces correct third dekad
- [X] T016 [P] [US2] Add test_compute_regional_mean() to tests/unit/test_data_utils.py - verify cosine weighting produces correct area-weighted mean

### Implementation for User Story 2

- [X] T017 [US2] Implement aggregate_to_daily() in src/data_utils.py per contracts/data_utils.md - resample 3-hourly to daily mean
- [X] T018 [US2] Implement aggregate_to_dekadal() in src/data_utils.py per contracts/data_utils.md - FEWS NET dekad convention with midpoint timestamps
- [X] T019 [US2] Implement compute_rootzone_sm() in src/data_utils.py per contracts/data_utils.md - average of SoilMoi10_40cm_inst and SoilMoi40_100cm_inst
- [X] T020 [US2] Implement compute_regional_mean() in src/data_utils.py per contracts/data_utils.md - cosine(lat) weighted spatial mean
- [X] T021 [US2] Add notebooks/01_data_acquisition.ipynb Section 2: Load raw data, aggregate to dekadal, compute regional means

**Checkpoint**: User Story 2 complete - can produce dekadal soil moisture time series from raw downloads

---

## Phase 5: User Story 3 - Quality Control and Validation (Priority: P3)

**Goal**: Automatic QC checks with diagnostic figures for processed dekadal data

**Independent Test**: Run QC on processed dataset with injected gaps; verify QC report detects gaps, interpolation flags values, figures are generated

### Implementation for User Story 3

- [X] T022 [US3] Implement detect_gaps() in src/data_utils.py per contracts/data_utils.md - find temporal gaps in dekadal series
- [X] T023 [US3] Implement interpolate_gaps() in src/data_utils.py per contracts/data_utils.md - linear interpolation for gaps ≤ max_gap, return is_interpolated flags
- [X] T024 [US3] Implement validate_values() in src/data_utils.py per contracts/data_utils.md - check bounds 0-500 kg/m², count outliers
- [X] T025 [US3] Implement compute_spatial_completeness() in src/data_utils.py per contracts/data_utils.md - fraction of non-NaN cells
- [X] T026 [US3] Implement generate_qc_report() in src/data_utils.py per contracts/data_utils.md - return QCReport dict with validation_status
- [X] T027 [US3] Create src/viz.py with plot_timeseries() function - dekadal soil moisture with interpolated points marked, publication styling
- [X] T028 [US3] Add plot_region_map() to src/viz.py - region boundary on Africa basemap using cartopy, publication styling
- [X] T029 [US3] Add save_figure() helper to src/viz.py - save to both figures/png/ (300 dpi) and figures/pdf/ (vector)
- [X] T030 [US3] Add notebooks/01_data_acquisition.ipynb Section 3: Run QC, generate diagnostic figures, save to figures/

**Checkpoint**: User Story 3 complete - can validate data quality and produce publication-ready QC figures

---

## Phase 6: User Story 4 - Export Combined Regional Dataset (Priority: P4)

**Goal**: Combine all processed regional time series into a single analysis-ready NetCDF file

**Independent Test**: Process 2+ regions, run combination, verify output has (region, time) dimensions with complete CF-compliant metadata

### Implementation for User Story 4

- [X] T031 [US4] Implement save_to_netcdf() in src/data_utils.py per contracts/data_utils.md - CF-1.8 compliant with compression, history attribute
- [X] T032 [US4] Create combine_regional_datasets() in src/data_utils.py - merge per-region files into data/processed/all_regions_timeseries.nc per data-model.md schema
- [X] T033 [US4] Add notebooks/01_data_acquisition.ipynb Section 4: Process all regions, combine, save final output
- [X] T034 [US4] Add metadata validation in combine_regional_datasets() - verify all regions have same time dimension, add global attributes

**Checkpoint**: User Story 4 complete - single analysis-ready file with all regions for downstream embedding

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, validation, and cleanup

- [X] T035 [P] Create README.md with setup instructions, data acquisition steps, and notebook execution order
- [X] T036 [P] Add docstrings to all functions in src/data_utils.py following Google style
- [X] T037 [P] Add docstrings to all functions in src/viz.py following Google style
- [X] T038 Run notebooks/01_data_acquisition.ipynb end-to-end for one region and verify outputs match quickstart.md expectations
- [X] T039 Validate SC-004: Compare regional mean to FLDAS monthly data in data/external/ - verify within 5%
- [X] T040 [P] Add type hints to all function signatures in src/data_utils.py and src/viz.py

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational - provides raw data for US2-US4
- **User Story 2 (Phase 4)**: Depends on US1 completion (needs downloaded data to aggregate)
- **User Story 3 (Phase 5)**: Depends on US2 completion (needs dekadal data to validate)
- **User Story 4 (Phase 6)**: Depends on US2 and US3 completion (needs validated data to combine)
- **Polish (Phase 7)**: Depends on all user stories being complete

### User Story Dependencies

```text
Phase 1 (Setup)
    ↓
Phase 2 (Foundational)
    ↓
Phase 3 (US1: Download)
    ↓
Phase 4 (US2: Aggregate) ←── depends on US1 output
    ↓
Phase 5 (US3: QC/Validate) ←── depends on US2 output
    ↓
Phase 6 (US4: Export Combined) ←── depends on US2 + US3 output
    ↓
Phase 7 (Polish)
```

### Within Each User Story

- Config loaders (T007-T008) before data functions
- Core processing functions before notebook integration
- Unit tests can run in parallel with implementation
- Save/export functions after processing functions

### Parallel Opportunities

**Phase 1 (Setup)**:
```text
T003 and T004 can run in parallel (different files)
```

**Phase 2 (Foundational)**:
```text
T006, T007, T008 can run in parallel after T005 (different files)
```

**Phase 4 (US2)**:
```text
T015 and T016 can run in parallel (test file, no deps)
T017, T018, T019, T020 are sequential (same file, logical order)
```

**Phase 5 (US3)**:
```text
T022-T026 are sequential (same file)
T027, T028, T029 can run in parallel (same file but independent functions)
```

**Phase 7 (Polish)**:
```text
T035, T036, T037, T040 can run in parallel (different files)
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Download works for east_africa_2010 region
5. Can demo raw data acquisition capability

### Full Pipeline (All User Stories)

1. Complete Setup + Foundational → Configuration ready
2. Complete User Story 1 → Raw data downloaded
3. Complete User Story 2 → Dekadal aggregates computed
4. Complete User Story 3 → Data validated with QC figures
5. Complete User Story 4 → Combined dataset ready for embedding
6. Complete Polish → Documentation and validation complete

### Sequential Flow (Recommended)

This pipeline has sequential dependencies (download → aggregate → validate → export), so work proceeds:

```text
Setup → Foundational → US1 → US2 → US3 → US4 → Polish
```

Within each phase, use [P] markers to identify parallel opportunities.

---

## Notes

- [P] tasks = different files, no dependencies within phase
- [Story] label maps task to specific user story for traceability
- US1 output required for US2; US2 output required for US3/US4
- Unit tests (T015, T016) can be written alongside implementation
- Notebook sections (T013, T021, T030, T033) integrate the module functions
- All figures must be publication-quality per Constitution Principle IV
- All NetCDF outputs must be CF-1.8 compliant per FR-006
