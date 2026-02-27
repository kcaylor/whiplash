# Tasks: Velocity Field and Whiplash Metric Computation

**Input**: Design documents from `/specs/004-velocity-whiplash-metric/`
**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included — plan.md specifies `tests/unit/test_velocity.py` and `tests/unit/test_viz_velocity.py` as new files.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create module scaffolds and test files

- [X] T001 Create `src/velocity.py` module with imports (numpy, pandas, xarray, pyEDM), module docstring, and `__all__` list per velocity-api.md contract
- [X] T002 [P] Create `tests/unit/test_velocity.py` scaffold with imports, pytest fixtures for synthetic sinusoidal time series and mock embedding parameters
- [X] T003 [P] Create `tests/unit/test_viz_velocity.py` scaffold with imports, pytest fixtures for synthetic velocity datasets and climatology DataFrames

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared helper functions used across multiple user stories

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Implement `_compute_dekad(timestamps)` helper that converts datetime timestamps to calendar dekad (1–36) using day-of-year mapping in `src/velocity.py`
- [X] T005 [P] Implement `_seasonal_window(target_dekad, width=1)` helper returning a set of dekad numbers with modular wrap-around per research.md R3 formula `(d-1+offset) % 36 + 1` in `src/velocity.py`
- [X] T006 [P] Implement `_angle_kahan(a, b)` helper computing numerically stable angle between E-dimensional vectors using Kahan formula per research.md R4 in `src/velocity.py`
- [X] T007 [P] Implement `_build_companion_jacobian(smap_coef_row, E)` helper that reconstructs the full E×E Jacobian from SMap first-row coefficients plus companion matrix structure per research.md R8 in `src/velocity.py`

**Checkpoint**: Foundation ready — user story implementation can now begin

---

## Phase 3: User Story 1 — Compute Velocity Field from S-map Jacobians (Priority: P1) 🎯 MVP

**Goal**: For every timestep in every region, produce the Jacobian, velocity vectors, and four scalar whiplash metrics

**Independent Test**: Run velocity computation on one region and verify output contains valid Jacobian matrices, velocity vectors, and scalar metrics at ≥95% of timesteps

### Implementation for User Story 1

- [X] T008 [US1] Implement `_build_embedded_df(ts, E, tau)` that constructs a pre-embedded pandas DataFrame with delay-coordinate columns for pyEDM `embedded=True` per research.md R1 in `src/velocity.py`
- [X] T009 [US1] Implement `_build_validlib(target_idx, dekads, years, target_year, window_dekads)` that builds a boolean `validLib` vector for leave-one-year-out seasonal windowing per research.md R1/R3 in `src/velocity.py`
- [X] T010 [US1] Implement `_fit_single_timestep(embedded_df, pred_row, validlib, theta, E, target_col)` that calls `pyEDM.SMap()` with `embedded=True` and `validLib`, extracts coefficients (C0 + E partial derivatives per research.md R2), and returns Jacobian row, intercept, and singular values in `src/velocity.py`
- [X] T011 [US1] Implement `_compute_velocity_metrics(jacobian, intercept, x_t, x_t1, v_min)` that computes v_expected, v_observed, speed ratio (clamped), direction anomaly (Kahan), whiplash index, and signed decomposition (parallel/perpendicular per research.md R5/R6) in `src/velocity.py`
- [X] T012 [US1] Implement near-zero velocity post-processing: compute 1st percentile of |v_expected| as v_min threshold, set `is_near_stagnant` flag, clamp speed_ratio/whiplash_index denominators, NaN direction_anomaly per FR-006 and research.md R6 in `src/velocity.py`
- [X] T013 [US1] Implement ill-conditioning detection: compute condition number from singular values, set `is_ill_conditioned` flag when condition number > 1e10, per FR-015 and research.md R7 in `src/velocity.py`
- [X] T014 [US1] Assemble `compute_smap_jacobian()` main function that iterates over all timesteps, builds per-timestep validLib, calls _fit_single_timestep, computes metrics, handles edge timesteps (first/last NaN), and returns xr.Dataset per velocity-api.md contract in `src/velocity.py`
- [X] T015 [P] [US1] Implement `save_velocity_field()` and `load_velocity_field()` for NetCDF persistence with proper dimensions (time, E_flat, E) and metadata attributes per data-model.md VelocityField entity and research.md R9 in `src/velocity.py`
- [X] T016 [P] [US1] Write unit tests for velocity computation: test _seasonal_window wrap-around, test _angle_kahan known angles, test _build_companion_jacobian structure, test compute_smap_jacobian on synthetic sinusoidal data (verify output shape, ≥95% valid, NaN at edges), test save/load round-trip in `tests/unit/test_velocity.py`

**Checkpoint**: User Story 1 complete — full velocity field computable and persistable for any region

---

## Phase 4: User Story 2 — Characterize Seasonal Velocity Climatology (Priority: P2)

**Goal**: Compute mean and standard deviation of velocity metrics per calendar dekad to establish the seasonal baseline

**Independent Test**: Compute climatology for one region and verify 36-dekad profile shows plausible seasonal cycle

### Implementation for User Story 2

- [X] T017 [US2] Implement `seasonal_velocity_climatology()` that groups velocity_ds by calendar dekad and computes speed_mean, speed_std, whiplash_mean, whiplash_std, n_years per velocity-api.md contract and data-model.md SeasonalClimatology entity in `src/velocity.py`
- [X] T018 [US2] Implement `classify_whiplash()` that compares whiplash_index against per-dekad threshold (mean + threshold_sigma × std from climatology) and returns boolean Series per velocity-api.md contract in `src/velocity.py`
- [X] T019 [P] [US2] Write unit tests for climatology: test 36 rows output, test correct grouping by dekad, test classify_whiplash threshold logic with synthetic data in `tests/unit/test_velocity.py`

**Checkpoint**: User Stories 1 AND 2 complete — velocity field and seasonal baseline established

---

## Phase 5: User Story 3 — Validate Whiplash Metric with Key Figures (Priority: P2)

**Goal**: Generate Money Plot, Attractor Departure, and Speed Profile figures for visual validation

**Independent Test**: Generate all three figure types for one event and verify panels, colors, and event highlighting match spec

### Implementation for User Story 3

- [X] T020 [P] [US3] Implement `plot_money_figure()` three-panel figure: Row 1 soil moisture with drought (#d1495b) / flood (#2a9d8f) shading, Row 2 speed ratio with reference line and gray climatology envelope, Row 3 whiplash index — shared x-axis per viz-velocity-api.md contract in `src/viz.py`
- [X] T021 [P] [US3] Implement `plot_attractor_vectors()` 3D figure with attractor trajectory as gray line, velocity arrows via quiver colored by whiplash_index using coolwarm colormap, highlight_periods support per viz-velocity-api.md contract in `src/viz.py`. Handle E<3 edge case: use delay-coordinate padding (reconstruct with E_display=3) or degrade to 2D plot per spec edge case
- [X] T022 [P] [US3] Implement `plot_speed_profile_polar()` radar chart with 36-dekad angular positions, climatological mean as gray polygon with ±1σ envelope, event year speed profile overlaid per viz-velocity-api.md contract in `src/viz.py`
- [X] T023 [P] [US3] Write unit tests for viz functions: test plot_money_figure returns Figure with 3 axes, test plot_attractor_vectors creates 3D axes with quiver, test plot_speed_profile_polar creates polar axes in `tests/unit/test_viz_velocity.py`

**Checkpoint**: User Stories 1, 2, AND 3 complete — all computation and visualization functional

---

## Phase 6: User Story 4 — Event Detection Summary Table (Priority: P3)

**Goal**: Produce summary table answering whether the whiplash metric detects each documented compound event

**Independent Test**: Run full pipeline for all 3 events and verify summary table has one row per event with all columns populated

### Implementation for User Story 4

- [X] T024 [US4] Implement `compute_reversal_window()` that computes (drought_end − 3 dekads, flood_start + 3 dekads) from event catalog entry per velocity-api.md contract and spec clarification in `src/velocity.py`
- [X] T025 [US4] Implement `generate_validation_summary()` that iterates over events, selects whiplash_index within reversal window, checks 2σ exceedance, produces diagnostic_notes for non-detections per velocity-api.md contract and data-model.md ValidationSummary entity in `src/velocity.py`
- [X] T026 [P] [US4] Write unit tests for summary generation: test compute_reversal_window dates, test generate_validation_summary output columns and non-detection flagging in `tests/unit/test_velocity.py`

**Checkpoint**: All user stories complete — full pipeline functional

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Integration notebook and end-to-end validation

- [X] T027 Create `notebooks/04_velocity_anomaly.ipynb` — Section 1: load dekadal SM and embedding parameters for all 3 regions, compute velocity fields via `compute_smap_jacobian()`, report per-region valid timestep counts
- [X] T028 Add Section 2 to `notebooks/04_velocity_anomaly.ipynb` — compute seasonal velocity climatology per region, classify whiplash events, print climatology tables
- [X] T029 Add Section 3 to `notebooks/04_velocity_anomaly.ipynb` — generate Money Plot, Attractor Departure, and Speed Profile figures for each of the 3 events, save to `figures/png/` and `figures/pdf/` via `save_figure()`
- [X] T030 Add Section 4 to `notebooks/04_velocity_anomaly.ipynb` — generate validation summary table, display with diagnostic discussion for any non-detections, save velocity fields to `data/processed/` via `save_velocity_field()`
- [X] T031 Run all tests (`pytest tests/`) and verify all pass including new velocity and viz tests
- [X] T032 Run quickstart.md validation — execute code snippets from quickstart.md and verify outputs match expected behavior

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on T001 — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Phase 2 completion (T004–T007)
- **US2 (Phase 4)**: Depends on US1 completion (needs velocity_ds output from compute_smap_jacobian)
- **US3 (Phase 5)**: Depends on US1 and US2 completion (needs velocity_ds and climatology)
- **US4 (Phase 6)**: Depends on US1 and US2 completion (needs velocity_ds and climatology for all regions)
- **Polish (Phase 7)**: Depends on all user stories complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Phase 2 — no dependencies on other stories
- **User Story 2 (P2)**: Depends on US1 (requires velocity_ds as input)
- **User Story 3 (P2)**: Depends on US1 + US2 (requires velocity_ds + climatology)
- **User Story 4 (P3)**: Depends on US1 + US2 (requires velocity_ds + climatology for all regions)

### Within Each User Story

- Helper functions (Phase 2) before core implementation
- Core computation before persistence/tests
- Tests can run in parallel with persistence tasks (different files)

### Parallel Opportunities

- T002, T003 can run in parallel with T001 (different files)
- T005, T006, T007 can run in parallel within Phase 2 (independent helpers)
- T015, T016 can run in parallel within US1 (persistence vs. tests, different files)
- T020, T021, T022, T023 can ALL run in parallel within US3 (independent figure types + tests, different files)
- T024, T025 are sequential but T026 (tests) can run in parallel once T025 is done

---

## Parallel Example: User Story 3

```bash
# Launch all viz implementations and tests in parallel (all different files):
Task: "Implement plot_money_figure() in src/viz.py"
Task: "Implement plot_attractor_vectors() in src/viz.py"
Task: "Implement plot_speed_profile_polar() in src/viz.py"
Task: "Write unit tests for viz functions in tests/unit/test_viz_velocity.py"
```

Note: T020–T022 all modify `src/viz.py` so should be done sequentially or carefully merged; T023 (tests) can genuinely run in parallel.

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001–T003)
2. Complete Phase 2: Foundational helpers (T004–T007)
3. Complete Phase 3: User Story 1 (T008–T016)
4. **STOP and VALIDATE**: Run `compute_smap_jacobian()` on East Africa 2010–2011, verify ≥95% valid timesteps and reasonable whiplash_index values
5. This alone delivers the core velocity field — the foundational scientific output

### Incremental Delivery

1. Setup + Foundational → Helpers ready
2. Add US1 → Test independently → Core velocity field (MVP!)
3. Add US2 → Test independently → Seasonal context for interpretation
4. Add US3 → Test independently → Publication-quality validation figures
5. Add US4 → Test independently → Summary detection table
6. Add Polish → Notebook workflow → Full proof-of-concept

### Sequential Execution (recommended for single developer)

Due to data dependencies (US2–US4 all need US1 output), sequential execution in priority order is the natural workflow: P1 → P2 (US2) → P2 (US3) → P3 (US4) → Polish.

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- US2, US3, US4 depend on US1 output — these cannot be truly parallelized without US1 completing first
- All viz functions (T020–T022) modify the same file `src/viz.py` — execute sequentially or merge carefully
- The notebook (T027–T030) is split into 4 sequential tasks to enable checkpoint validation after each section
- Commit after each phase completion for clean git history
