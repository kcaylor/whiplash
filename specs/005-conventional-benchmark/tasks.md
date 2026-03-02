# Tasks: Conventional Index Benchmarking

**Input**: Design documents from `/specs/005-conventional-benchmark/`
**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included — plan.md specifies `tests/unit/test_conventional.py` and `tests/unit/test_viz_benchmark.py` as new files.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create module scaffolds, test files, and dependency updates

- [X] T001 Create `src/conventional.py` module with imports (numpy, pandas, scipy.stats, xarray), module docstring, and `__all__` list per conventional-api.md contract
- [X] T002 [P] Create `tests/unit/test_conventional.py` scaffold with imports, pytest fixtures for synthetic monthly precipitation series (sinusoidal with noise), synthetic PET series, and mock event catalog entries
- [X] T003 [P] Create `tests/unit/test_viz_benchmark.py` scaffold with imports, pytest fixtures for synthetic comparison DataFrames, mock SPI/SPEI series, and mock detection records
- [X] T004 [P] Add `"scipy>=1.12.0"` to `pyproject.toml` dependencies list per research.md R5 (currently transitive via pyEDM, making explicit)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared helper functions and data acquisition used across multiple user stories

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Implement `_rolling_accumulation(monthly_series, window)` helper that computes trailing N-month rolling sum returning pd.Series with NaN for the first N-1 timesteps in `src/conventional.py`
- [X] T006 [P] Implement `_fit_gamma_spi(values, min_nonzero=10)` helper that fits gamma distribution to non-zero values with `floc=0`, computes zero-inflation probability q, returns (q, shape, scale) or None on failure per research.md R1 in `src/conventional.py`
- [X] T007 [P] Implement `_fit_fisk_spei(values)` helper that fits log-logistic distribution via `scipy.stats.fisk.fit(data)` with free loc parameter, returns (c, loc, scale) or None on failure per research.md R2 in `src/conventional.py`
- [X] T008 [P] Implement `download_gldas_monthly_pet(region_config, date_range, output_path)` function that downloads GLDAS_NOAH025_M v2.1 monthly granules via earthaccess, extracts PotEvap_tavg, spatially subsets/averages over region bounding box, converts W/m² to mm/month, and saves to NetCDF per research.md R3 in `src/data_utils.py`

**Checkpoint**: Foundation ready — user story implementation can now begin

---

## Phase 3: User Story 1 — Compute Conventional Drought/Flood Indices (Priority: P1) 🎯 MVP

**Goal**: Compute SPI, SPEI, and percentile-based SM thresholds for all catalog regions

**Independent Test**: Compute SPI, SPEI, and percentile thresholds for one region and verify: (a) SPI/SPEI values follow standard distributional properties (mean ≈ 0, std ≈ 1), (b) percentile thresholds correctly identify known dry and wet periods, (c) ≥95% valid timesteps

### Implementation for User Story 1

- [X] T009 [US1] Implement `compute_spi(precip_monthly, accumulation_months, min_nonzero)` that iterates over accumulation windows, calls `_rolling_accumulation`, groups by calendar month, fits gamma via `_fit_gamma_spi`, applies mixed CDF H(x) = q + (1-q)*gamma.cdf(x), transforms to normal via `norm.ppf(clip(H, 1e-6, 1-1e-6))`, returns DataFrame with columns spi_1, spi_3, spi_6 per conventional-api.md in `src/conventional.py`
- [X] T010 [US1] Implement `compute_spei(precip_monthly, pet_monthly, accumulation_months)` that computes water balance D=P-PET, calls `_rolling_accumulation`, groups by calendar month, fits fisk via `_fit_fisk_spei`, transforms to normal via `norm.ppf(clip(F, 1e-6, 1-1e-6))`, returns DataFrame with columns spei_1, spei_3, spei_6 per conventional-api.md in `src/conventional.py`
- [X] T011 [US1] Implement `percentile_threshold_detection(sm_dekadal, drought_pct, flood_pct, transition_window_dekads)` that computes empirical percentile ranks over the full record, classifies each timestep as drought/normal/flood, detects drought-to-flood transitions within configurable window, returns dict with classification, percentile_values, and transitions list per conventional-api.md in `src/conventional.py`
- [X] T012 [US1] Implement `detect_spi_transitions(spi_series, drought_threshold, wet_threshold, transition_window_months, method_name)` that scans SPI/SPEI series for drought-to-wet crossings (< drought_threshold to > wet_threshold within window), returns list of CompoundTransition dicts per conventional-api.md in `src/conventional.py`
- [X] T013 [P] [US1] Write unit tests for `compute_spi()`: test with synthetic sinusoidal precipitation that output has mean≈0 and std≈1 over calibration period, test zero-inflation handling with arid-region synthetic data (50% zeros), test accumulation windows produce correct NaN count at start, test minimum data length validation in `tests/unit/test_conventional.py`
- [X] T014 [P] [US1] Write unit tests for `compute_spei()`: test with synthetic P and PET that output is standardized, test negative water balance handling, test time alignment between P and PET, test fit failure returns NaN in `tests/unit/test_conventional.py`
- [X] T015 [P] [US1] Write unit tests for `percentile_threshold_detection()`: test percentile computation accuracy, test classification thresholds (drought<10th, flood>90th), test transition detection with known drought-to-flood sequence, test multiple window sizes (3, 6, 9 dekads) in `tests/unit/test_conventional.py`

**Checkpoint**: User Story 1 complete — all conventional indices computable for any region

---

## Phase 4: User Story 2 — Compare Detection Performance Across Methods (Priority: P1)

**Goal**: Systematically compare hit rates, false alarms, lead times, and seasonal false positives across all methods

**Independent Test**: Run comparison for one event across all methods and verify: (a) hit/miss correct for known events, (b) false alarm counts plausible, (c) lead time computed correctly relative to documented impact date

### Implementation for User Story 2

- [X] T016 [US2] Implement `compare_methods(method_transitions, events, normal_years)` that for each (event, method) pair: computes reversal window (using `compute_reversal_window` from velocity.py), checks for hits within window, counts false alarms outside all event windows, calculates lead time relative to agricultural impact date, tallies seasonal false positives during normal comparison years, returns DataFrame with 12+ rows (3 events × 4 methods) per conventional-api.md in `src/conventional.py`
- [X] T017 [P] [US2] Write unit tests for `compare_methods()`: test hit detection within reversal window, test miss when no transition in window, test false alarm counting outside event windows, test lead time calculation (positive=early, negative=late), test seasonal false positive counting during normal years in `tests/unit/test_conventional.py`

**Checkpoint**: User Stories 1 AND 2 complete — full computation and comparison framework functional

---

## Phase 5: User Story 3 — Generate Benchmark Comparison Figures (Priority: P2)

**Goal**: Generate Method Comparison Dashboard (5-panel), Seasonal False Positive Figure, and Detection Summary heatmap

**Independent Test**: Generate all three figure types for one event and verify: (a) Dashboard has 5 correctly labeled rows with correct shading, (b) Seasonal False Positive shows multiple years with per-method markers, (c) Detection Summary has one cell per event-method combination

### Implementation for User Story 3

- [X] T018 [US3] Implement `plot_method_comparison_dashboard()` five-panel figure in `src/viz.py`: Row 1 raw SM with drought (#d1495b)/flood (#2a9d8f) shading, Row 2 SPI-3 with <-1/>1 shading, Row 3 SM percentile with 10th/90th shading, Row 4 whiplash index with 2σ envelope, Row 5 binary detection bars per method — shared x-axis per viz-benchmark-api.md contract
- [X] T019 [US3] Implement `plot_seasonal_false_positive()` figure in `src/viz.py`: show 3-5 years of data centered on event year, mark every timestep where each method flags a rapid transition, use distinct markers/colors per method, highlight compound event year vs normal years per viz-benchmark-api.md contract
- [X] T020 [US3] Implement `plot_detection_summary()` heatmap figure in `src/viz.py`: events as rows, methods as columns, cells colored by detected/missed and timing (early=dark green, on-time=medium green, late=yellow, miss=red), include lead time values as cell text per viz-benchmark-api.md contract
- [X] T021 [P] [US3] Write unit tests for benchmark viz functions: test `plot_method_comparison_dashboard` returns Figure with 5 axes, test `plot_seasonal_false_positive` creates axes with correct year range, test `plot_detection_summary` creates heatmap with correct dimensions in `tests/unit/test_viz_benchmark.py`

**Checkpoint**: User Stories 1, 2, AND 3 complete — all computation, comparison, and visualization functional

---

## Phase 6: User Story 4 — Produce Benchmark Comparison Notebook (Priority: P3)

**Goal**: Complete analysis notebook computing all indices, running comparison, generating figures, and presenting narrative

**Independent Test**: Run full notebook and verify: (a) all conventional indices computed for 3 regions, (b) all 3 figure types generated for each event, (c) comparison table complete, (d) discussion addresses strengths and limitations

### Implementation for User Story 4

- [X] T022 [US4] Create `notebooks/05_benchmark_comparison.ipynb` Section 1: Load CHIRPS monthly precipitation and GLDAS monthly PET for all 3 regions using existing `download_chirps_monthly()` and new `download_gldas_monthly_pet()`, compute spatially-averaged regional time series, report data coverage
- [X] T023 [US4] Add Section 2 to `notebooks/05_benchmark_comparison.ipynb`: Compute SPI and SPEI at 1, 3, 6 month windows for all regions via `compute_spi()` and `compute_spei()`, display distributional validation (mean≈0, std≈1), print summary tables
- [X] T024 [US4] Add Section 3 to `notebooks/05_benchmark_comparison.ipynb`: Compute percentile thresholds for all regions, detect compound transitions at window sizes 3, 6, 9 dekads, load velocity fields and classify whiplash events, convert velocity 2σ exceedance detections into CompoundTransition dict format (method, drought_start, drought_end, flood_start, flood_end, peak_severity), collect all method transitions into method_transitions dict for compare_methods()
- [X] T025 [US4] Add Section 4 to `notebooks/05_benchmark_comparison.ipynb`: Run `compare_methods()` for all events, display comparison DataFrame, generate Method Comparison Dashboard for each event via `plot_method_comparison_dashboard()`, save to `figures/png/` and `figures/pdf/`
- [X] T026 [US4] Add Section 5 to `notebooks/05_benchmark_comparison.ipynb`: Generate Seasonal False Positive Figure for representative region via `plot_seasonal_false_positive()`, generate Detection Summary heatmap via `plot_detection_summary()`, save all figures
- [X] T027 [US4] Add Section 6 to `notebooks/05_benchmark_comparison.ipynb`: Present narrative discussion addressing velocity approach strengths (reduced false positives, better event timing, events missed by others) and limitations (cases where conventional methods perform equally well), with honest assessment per SC-005

**Checkpoint**: All user stories complete — full pipeline functional

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Integration testing and end-to-end validation

- [X] T028 Run all tests (`pytest tests/`) and verify all pass including new conventional and viz benchmark tests
- [X] T029 Run quickstart.md validation — execute code snippets from quickstart.md and verify outputs match expected behavior
- [X] T030 Verify success criteria SC-001 through SC-007: SPI/SPEI ≥95% valid, comparison table complete (12 rows), velocity fewer seasonal false positives than percentile for ≥2 regions, all figures generated, narrative addresses strengths and limitations, <10 min per region, ≥2/3 events detected

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on T001 — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Phase 2 completion (T005–T008)
- **US2 (Phase 4)**: Depends on US1 completion (needs SPI/SPEI/percentile outputs and velocity data)
- **US3 (Phase 5)**: Depends on US1 and US2 completion (needs index outputs + comparison DataFrame)
- **US4 (Phase 6)**: Depends on US1, US2, and US3 completion (assembles all into notebook)
- **Polish (Phase 7)**: Depends on all user stories complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Phase 2 — no dependencies on other stories
- **User Story 2 (P1)**: Depends on US1 (requires SPI/SPEI/percentile transitions as input)
- **User Story 3 (P2)**: Depends on US1 + US2 (requires index outputs + comparison DataFrame for figures)
- **User Story 4 (P3)**: Depends on US1 + US2 + US3 (assembles all computation + figures into notebook)

### Within Each User Story

- Helper functions (Phase 2) before core implementation
- Core computation before tests (tests can run in parallel once functions exist)
- Services before visualization (indices before figures)

### Parallel Opportunities

- T002, T003, T004 can run in parallel with T001 (different files)
- T006, T007, T008 can run in parallel within Phase 2 (independent helpers/different files)
- T013, T014, T015 can run in parallel within US1 (test files, after T009–T012 complete)
- T018, T019, T020 are sequential within US3 (all modify `src/viz.py`) but T021 (tests) can run in parallel
- T022–T027 are sequential (notebook sections build on each other)

---

## Parallel Example: User Story 1

```bash
# After T009-T012 implementation tasks complete, launch all US1 tests in parallel:
Task: "Unit tests for compute_spi() in tests/unit/test_conventional.py"
Task: "Unit tests for compute_spei() in tests/unit/test_conventional.py"
Task: "Unit tests for percentile_threshold_detection() in tests/unit/test_conventional.py"
```

Note: T013–T015 all modify the same test file `tests/unit/test_conventional.py` — execute sequentially or merge carefully.

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001–T004)
2. Complete Phase 2: Foundational helpers (T005–T008)
3. Complete Phase 3: User Story 1 (T009–T015)
4. **STOP and VALIDATE**: Run `compute_spi()` and `compute_spei()` on East Africa 2010-2011, verify ≥95% valid timesteps, mean≈0, std≈1
5. This alone delivers all conventional indices — the data prerequisite for comparison

### Incremental Delivery

1. Setup + Foundational → Helpers ready
2. Add US1 → Test independently → SPI/SPEI/percentile indices (MVP!)
3. Add US2 → Test independently → Detection comparison framework
4. Add US3 → Test independently → Publication-quality comparison figures
5. Add US4 → Test independently → Complete analysis notebook
6. Add Polish → Full proof-of-concept validated

### Sequential Execution (recommended for single developer)

Due to data dependencies (US2–US4 all need US1 output), sequential execution in priority order is the natural workflow: P1 (US1) → P1 (US2) → P2 (US3) → P3 (US4) → Polish.

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- US2, US3, US4 depend on US1 output — these cannot be truly parallelized without US1 completing first
- All viz functions (T018–T020) modify the same file `src/viz.py` — execute sequentially or merge carefully
- The notebook (T022–T027) is split into 6 sequential tasks to enable checkpoint validation after each section
- `src/data_utils.py` modification (T008) adds one function; does not change existing functions
- scipy is already installed but adding explicit dependency to pyproject.toml is good practice
- Commit after each phase completion for clean git history
