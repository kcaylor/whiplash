# Tasks: Event Catalog and Historical Documentation

**Input**: Design documents from `/specs/002-event-catalog/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: No explicit test requirements in specification. Notebook execution serves as integration test per plan.md.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

## Path Conventions

Per plan.md, this feature uses the existing single-project structure:
- Config: `config/`
- Notebooks: `notebooks/`
- Source modules: `src/`
- Data cache: `data/external/chirps/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create directory structure and ensure dependencies are available

- [X] T001 Create CHIRPS data cache directory at data/external/chirps/
- [X] T002 [P] Verify cartopy, matplotlib, pyyaml dependencies in pyproject.toml
- [X] T003 [P] Add requests dependency to pyproject.toml for CHIRPS HTTP access

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Create core data access and utility functions that all user stories depend on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Create event loading utilities in src/events.py with load_events() and get_event_by_id() functions per data-model.md usage patterns
- [X] T005 [P] Add CHIRPS download function download_chirps_monthly() to src/data_utils.py for fetching NetCDF from https://data.chc.ucsb.edu/products/CHIRPS/v3.0/
- [X] T006 [P] Add compute_precipitation_anomaly() function to src/data_utils.py using 1991-2020 climatology
- [X] T007 Add extract_regional_timeseries() function to src/data_utils.py using cosine(latitude) weighting per existing patterns

**Checkpoint**: Foundation ready - CHIRPS access and event loading utilities available

---

## Phase 3: User Story 1 - Validate Velocity Metric Against Known Events (Priority: P1) 🎯 MVP

**Goal**: Create the complete event catalog with machine-readable configuration for all 3 events, enabling researchers to load event bounds and validate velocity metrics

**Independent Test**: Load config/events.yaml, extract geographic/temporal bounds for one event, verify all required fields are present and dates are parseable

### Implementation for User Story 1

- [X] T008 [US1] Backup existing config/events.yaml to config/events_legacy.yaml
- [X] T009 [US1] Create enhanced config/events.yaml with metadata section and 3 events (East Africa 2010-2011, Southern Africa 2015-2017, East Africa 2019-2020) per data-model.md complete schema
- [X] T010 [P] [US1] Add East Africa 2010-2011 event entry with all fields: region bounds (-2° to 6°N, 38° to 48°E), drought_period, flood_period, transition_window, peak dates, climate_drivers, 2+ references, agricultural_impact, normal_comparison year 2013
- [X] T011 [P] [US1] Add Southern Africa 2015-2017 event entry with all fields: region bounds (-24° to -15°S, 26° to 36°E), drought_period, flood_period, transition_window, peak dates, climate_drivers, 2+ references, agricultural_impact, normal_comparison year 2014
- [X] T012 [P] [US1] Add East Africa 2019-2020 event entry with all fields: region bounds (-2° to 10°N, 36° to 48°E), drought_period, flood_period, transition_window, peak dates, climate_drivers, 2+ references, agricultural_impact, normal_comparison year 2018
- [X] T013 [US1] Validate config/events.yaml loads correctly using src/events.py load_events() function

**Checkpoint**: User Story 1 complete - event catalog is machine-readable and contains all required metadata for metric validation

---

## Phase 4: User Story 2 - Verify Metric Stays Quiet During Normal Periods (Priority: P2)

**Goal**: Ensure each event has a documented negative control year that can be loaded with identical region bounds

**Independent Test**: For any event, load the normal_comparison year and verify region bounds are identical to event period

### Implementation for User Story 2

- [X] T014 [US2] Verify each event in config/events.yaml has normal_comparison.year and normal_comparison.justification fields populated
- [X] T015 [US2] Add helper function get_normal_comparison_period() to src/events.py that returns region bounds and full-year date range for comparison year
- [X] T016 [US2] Validate that normal comparison years (2013, 2014, 2018) have no documented disasters in EM-DAT or FEWS NET records (document verification in config/events.yaml comments or justification field)

**Checkpoint**: User Story 2 complete - negative controls are defined and accessible programmatically

---

## Phase 5: User Story 3 - Review Event Narratives for Publication (Priority: P3)

**Goal**: Create publication-ready event documentation with literature-backed narratives

**Independent Test**: Open notebook, read event narrative, verify it contains 2-3 paragraphs with inline citations

### Implementation for User Story 3

- [X] T017 [US3] Create notebooks/02_event_catalog.ipynb with initial markdown cell stating purpose and dependencies
- [X] T018 [US3] Add imports cell: yaml, xarray, matplotlib, cartopy, src.events, src.data_utils, src.viz
- [X] T019 [US3] Add cell to load event catalog using load_events() from src/events.py
- [X] T020 [P] [US3] Write 2-3 paragraph narrative for East Africa 2010-2011 event with inline citations to Lott et al. (2013) and FSNAU/FEWS NET (2013), covering hydrometeorological sequence, La Niña driver, famine declaration, and agricultural impacts
- [X] T021 [P] [US3] Write 2-3 paragraph narrative for Southern Africa 2015-2017 event with inline citations to Cuthbert et al. (2019) and FEWS NET (2016), covering El Niño drought, Cyclone Dineo, and maize losses
- [X] T022 [P] [US3] Write 2-3 paragraph narrative for East Africa 2019-2020 event with inline citations to Wainwright et al. (2021) and FEWS NET (2020), covering IOD driver, flooding, and locust cascade

**Checkpoint**: User Story 3 complete - publication-ready narratives available in notebook

---

## Phase 6: User Story 4 - Visualize Event Regions and Temporal Patterns (Priority: P3)

**Goal**: Create regional maps and CHIRPS precipitation anomaly time series for all events and negative controls

**Independent Test**: Execute notebook, verify each event has a map showing bounding box and a precipitation time series plot

### Implementation for User Story 4

- [X] T023 [US4] Add plot_event_region() function to src/viz.py that displays bounding box on cartopy basemap with country boundaries using PlateCarree projection
- [X] T024 [US4] Add plot_precipitation_anomaly() function to src/viz.py for time series with drought/flood periods shaded
- [X] T025 [US4] Download CHIRPS monthly data for East Africa region (lat -2 to 10, lon 36 to 48) for 2009-2021 covering all East Africa events and controls, save to data/external/chirps/
- [X] T026 [US4] Download CHIRPS monthly data for Southern Africa region (lat -24 to -15, lon 26 to 36) for 2013-2018 covering Southern Africa event and control, save to data/external/chirps/
- [X] T027 [P] [US4] Add notebook cell: Map of East Africa 2010-2011 region showing bounding box on basemap with Horn of Africa geography
- [X] T028 [P] [US4] Add notebook cell: Map of Southern Africa 2015-2017 region showing bounding box on basemap with Limpopo-Zambezi geography
- [X] T029 [P] [US4] Add notebook cell: Map of East Africa 2019-2020 region showing bounding box on basemap with Greater Horn geography
- [X] T030 [P] [US4] Add notebook cell: CHIRPS precipitation anomaly time series for East Africa 2010-2011 (2009-2012) with drought period (negative anomaly) and flood period (positive anomaly) shaded
- [X] T031 [P] [US4] Add notebook cell: CHIRPS precipitation anomaly time series for East Africa 2010-2011 normal comparison year 2013 showing no extreme anomalies
- [X] T032 [P] [US4] Add notebook cell: CHIRPS precipitation anomaly time series for Southern Africa 2015-2017 (2015-2017) with drought and flood periods shaded
- [X] T033 [P] [US4] Add notebook cell: CHIRPS precipitation anomaly time series for Southern Africa 2015-2017 normal comparison year 2014 showing no extreme anomalies
- [X] T034 [P] [US4] Add notebook cell: CHIRPS precipitation anomaly time series for East Africa 2019-2020 (2019-2020) with drought and flood periods shaded
- [X] T035 [P] [US4] Add notebook cell: CHIRPS precipitation anomaly time series for East Africa 2019-2020 normal comparison year 2018 showing no extreme anomalies
- [X] T036 [US4] Add figure export cells saving all figures to PNG (300 dpi) and PDF per constitution requirements

**Checkpoint**: User Story 4 complete - all visualizations render in notebook, figures exported

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Final validation and documentation

- [X] T037 Execute full notebook notebooks/02_event_catalog.ipynb and verify renders without errors (SC-007)
- [X] T038 Verify all drought periods show negative CHIRPS anomalies (SC-004)
- [X] T039 Verify all flood periods show positive CHIRPS anomalies (SC-005)
- [X] T040 [P] Clear notebook outputs and ensure .gitignore excludes data/external/chirps/*.nc per constitution version control requirements
- [X] T041 Run quickstart.md validation: load events, extract bounds, verify all fields present

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational (T004-T007)
- **User Story 2 (Phase 4)**: Depends on User Story 1 (needs events.yaml)
- **User Story 3 (Phase 5)**: Depends on User Story 1 (needs events.yaml for loading)
- **User Story 4 (Phase 6)**: Depends on Foundational (CHIRPS functions) and User Story 1 (events.yaml)
- **Polish (Phase 7)**: Depends on all user stories being complete

### User Story Dependencies

```text
Phase 1 (Setup)
    ↓
Phase 2 (Foundational) ──────────────────────┐
    ↓                                        │
Phase 3 (US1: Event Catalog) ◄───────────────┤
    ↓                                        │
Phase 4 (US2: Negative Controls) ◄───────────┤
    ↓                                        │
Phase 5 (US3: Narratives) ◄──────────────────┤
    ↓                                        │
Phase 6 (US4: Visualizations) ◄──────────────┘
    ↓
Phase 7 (Polish)
```

### Parallel Opportunities

**Within Phase 2 (Foundational)**:
- T005, T006 can run in parallel (different functions in data_utils.py)

**Within Phase 3 (User Story 1)**:
- T010, T011, T012 can run in parallel (different event entries)

**Within Phase 5 (User Story 3)**:
- T020, T021, T022 can run in parallel (different narrative sections)

**Within Phase 6 (User Story 4)**:
- T027, T028, T029 can run in parallel (different map cells)
- T030, T031, T032, T033, T034, T035 can run in parallel (different time series cells)

---

## Parallel Example: User Story 4 (Visualizations)

```bash
# Launch all map cells in parallel:
Task: "Add notebook cell: Map of East Africa 2010-2011 region"
Task: "Add notebook cell: Map of Southern Africa 2015-2017 region"
Task: "Add notebook cell: Map of East Africa 2019-2020 region"

# Launch all time series cells in parallel:
Task: "CHIRPS anomaly for East Africa 2010-2011"
Task: "CHIRPS anomaly for East Africa 2010-2011 control (2013)"
Task: "CHIRPS anomaly for Southern Africa 2015-2017"
Task: "CHIRPS anomaly for Southern Africa 2015-2017 control (2014)"
Task: "CHIRPS anomaly for East Africa 2019-2020"
Task: "CHIRPS anomaly for East Africa 2019-2020 control (2018)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001-T003)
2. Complete Phase 2: Foundational (T004-T007)
3. Complete Phase 3: User Story 1 (T008-T013)
4. **STOP and VALIDATE**: Load events.yaml, verify all fields present and parseable
5. MVP delivered: Researchers can load event configurations for metric validation

### Incremental Delivery

1. Setup + Foundational → Foundation ready
2. Add User Story 1 → Event catalog machine-readable (MVP!)
3. Add User Story 2 → Negative controls documented
4. Add User Story 3 → Literature narratives in notebook
5. Add User Story 4 → Visualizations complete
6. Polish → Full validation, export ready

### Success Criteria Mapping

| Success Criterion | Tasks |
|-------------------|-------|
| SC-001: 3-5 events with complete metadata | T009-T013 |
| SC-002: 2+ traceable references per event | T010-T012 |
| SC-003: CHIRPS coverage for all periods | T025-T026 |
| SC-004: Drought shows negative anomalies | T038 |
| SC-005: Flood shows positive anomalies | T039 |
| SC-006: 2+ negative controls | T014-T016 |
| SC-007: Notebook renders without errors | T037 |
| SC-008: Narratives accurate to sources | T020-T022 |

---

## Notes

- [P] tasks = different files or notebook cells, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Constitution compliance verified: all config in YAML, all figures PNG+PDF, notebook cleared before commit
