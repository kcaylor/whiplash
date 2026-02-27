# Tasks: Embedding Calibration and Attractor Reconstruction

**Input**: Design documents from `/specs/003-embedding-calibration/`
**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Unit tests are included per the project's testing conventions (`src/` modules SHOULD have unit tests — constitution).

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add pyEDM dependency and create module skeleton

- [X] T001 Add `pyEDM>=2.0.0` and `pandas>=2.1.0` to dependencies in pyproject.toml
- [X] T002 Create src/edm_core.py module skeleton with docstring, imports (pyEDM, xarray, numpy, pandas, yaml, pathlib), and empty public function stubs matching the contract in specs/003-embedding-calibration/contracts/edm-core-api.md

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Internal helpers and input validation that ALL user stories depend on

**CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Implement `_ts_to_pyedm_df(ts)` helper in src/edm_core.py that converts an xarray DataArray with 'time' coordinate to a pandas DataFrame with columns `["Time", "value"]` where Time is 1-indexed integers. Must validate: (1) ts has 'time' coordinate, (2) ts is not empty, (3) ts contains no NaN values (raise ValueError per error contract). Preserve the datetime index as a separate return value for downstream alignment.
- [X] T004 Implement `_select_parsimonious_E(rho_values, E_values, threshold=0.05)` helper in src/edm_core.py that returns `(optimal_E, plateau_range)` where optimal_E is the smallest E whose rho is within `threshold` of the peak, and plateau_range is the list of all E values meeting that criterion. Also return `low_skill_warning=True` if peak rho < 0.3.
- [X] T005 [P] Write unit tests for `_ts_to_pyedm_df` and `_select_parsimonious_E` in tests/unit/test_edm_core.py. Test cases: (1) valid DataArray converts correctly with 1-indexed Time, (2) NaN input raises ValueError with count, (3) missing time coord raises ValueError, (4) empty DataArray raises ValueError, (5) parsimony selects smallest E in plateau, (6) plateau_range includes all E within 0.05, (7) low_skill_warning triggers when peak rho < 0.3.

**Checkpoint**: Foundation ready — helpers tested, user story implementation can begin

---

## Phase 3: User Story 1 — Determine Optimal Embedding Dimension (Priority: P1) MVP

**Goal**: Sweep E = 1..10 via simplex projection, compute rho and MAE, select optimal E by parsimony rule, produce skill-vs-E curve and summary for each region.

**Independent Test**: Provide a synthetic sinusoidal time series with known structure, run optimize_embedding, verify optimal E matches expected value and rho is high. Provide white noise, verify no spurious peak (all rho values low).

### Tests for User Story 1

- [X] T006 [P] [US1] Write unit tests for `optimize_embedding` in tests/unit/test_edm_core.py. Test cases: (1) sinusoidal series returns E in range 2-4 with rho > 0.5, (2) white noise returns low rho across all E (peak rho < 0.5), (3) result dict contains all required keys (optimal_E, optimal_tau, peak_rho, mae_at_optimal_E, plateau_range, low_skill_warning, skill_curves), (4) skill_curves['E_sweep'] is a DataFrame with columns E and rho with 10 rows, (5) skill_curves['tau_sweep'] is a DataFrame with columns tau and rho with 3 rows, (6) raises ValueError when ts length < 2 * max(E_range), (7) optimal_E is in plateau_range.

### Implementation for User Story 1

- [X] T007 [US1] Implement `optimize_embedding(ts, E_range, tau_range, tp, exclusion_radius)` in src/edm_core.py. Step 1: Validate input via `_ts_to_pyedm_df`. Step 2: Call `pyEDM.EmbedDimension(dataFrame, columns='value', target='value', lib=f'1 {N}', pred=f'1 {N}', maxE=max(E_range), Tp=tp, tau=-1, exclusionRadius=exclusion_radius, showPlot=False)` to get E-sweep rho. Step 3: Apply `_select_parsimonious_E` to find optimal E. Step 4: Call `pyEDM.Simplex` at optimal E to get predictions, compute MAE as `mean(|obs - pred|)` from the returned DataFrame. Step 5: Sweep tau values — for each tau in tau_range, call `pyEDM.Simplex` with optimal E and `tau=-tau`, collect rho. Select optimal_tau as tau with highest rho. Step 6: Return result dict per contract.

**Checkpoint**: optimize_embedding works on synthetic and real data, tests pass

---

## Phase 4: User Story 2 — Validate Embedding Parameters (Priority: P2)

**Goal**: Run tau sensitivity analysis and S-map theta sweep to confirm tau=1 is adequate and nonlinear dynamics (theta > 0) improve prediction.

**Independent Test**: Run smap_nonlinearity_test on a known nonlinear system (e.g., logistic map); verify theta > 0 improves over theta = 0.

### Tests for User Story 2

- [X] T008 [P] [US2] Write unit tests for `smap_nonlinearity_test` in tests/unit/test_edm_core.py. Test cases: (1) returns dict with keys optimal_theta, nonlinearity_confirmed, theta_sweep, (2) theta_sweep is a DataFrame with columns Theta and rho, (3) theta_sweep has at least 9 rows (matching default theta_range length), (4) nonlinearity_confirmed is bool, (5) raises ValueError if ts contains NaN.

### Implementation for User Story 2

- [X] T009 [US2] Implement `smap_nonlinearity_test(ts, E, tau, theta_range, exclusion_radius)` in src/edm_core.py. Validate input via `_ts_to_pyedm_df`. Build theta string from theta_range (space-separated). Call `pyEDM.PredictNonlinear(dataFrame, columns='value', target='value', lib=f'1 {N}', pred=f'1 {N}', E=E, Tp=1, tau=-tau, theta=theta_str, exclusionRadius=exclusion_radius, showPlot=False)`. Extract rho at theta=0 and find max rho for theta > 0. Set nonlinearity_confirmed = (max_rho_nonzero > rho_at_zero). Return result dict per contract.
- [X] T010 [US2] Implement `calibrate_region(ts, region_id)` in src/edm_core.py. Calls `optimize_embedding(ts)` then `smap_nonlinearity_test(ts, E=result['optimal_E'], tau=result['optimal_tau'])`. Merges both result dicts into a single EmbeddingResult-shaped dict with region_id field added. Returns the merged dict per data-model.md schema.

**Checkpoint**: Full calibration pipeline (E + tau + theta) works end-to-end for any region

---

## Phase 5: User Story 3 — Reconstruct and Visualize Attractors (Priority: P2)

**Goal**: Build delay-coordinate attractor arrays and generate 4 visualization types: 3D seasonal, 3D event-highlighted, 2D phase portrait, and E-comparison panel.

**Independent Test**: Reconstruct attractor from synthetic series, verify output shape is (N-(E-1)*tau, E). Generate all 4 plot types without error.

### Tests for User Story 3

- [X] T011 [P] [US3] Write unit tests for `reconstruct_attractor` in tests/unit/test_edm_core.py. Test cases: (1) output shape is (N-(E-1)*tau, E) for E=3, tau=1, (2) time_index length matches coordinates rows, (3) month_index values are all in 1..12, (4) raises ValueError if ts too short for embedding, (5) raises ValueError if NaN in input.
- [X] T012 [P] [US3] Write unit tests for attractor visualization functions in tests/unit/test_viz_attractor.py. Test cases: (1) plot_attractor_3d returns (Figure, Axes3D) for E>=3 coordinates, (2) plot_phase_portrait_2d returns (Figure, Axes) for E>=2 coordinates, (3) plot_embedding_comparison returns (Figure, list of Axes) with len(E_values) subplots, (4) plot_skill_curves returns (Figure, list of 3 Axes), (5) plot_attractor_3d with highlight_periods renders without error, (6) color_by="month" and color_by="time" both work.

### Implementation for User Story 3

- [X] T013 [US3] Implement `reconstruct_attractor(ts, E, tau)` in src/edm_core.py. Validate input (NaN check, length check). Use `pyEDM.MakeBlock(dataFrame, E=E, tau=-tau, columnNames=['value'], deletePartial=True)` to build the embedded array. Extract the numpy array from the resulting DataFrame. Compute aligned time_index by slicing the original datetime array to match the embedded rows (drop first (E-1)*tau entries). Derive month_index from time_index. Return (coordinates, time_index, month_index) tuple per contract.
- [X] T014 [P] [US3] Implement `plot_attractor_3d(coordinates, time_index, color_by, highlight_periods, title, elev, azim, labels)` in src/viz.py per contract in specs/003-embedding-calibration/contracts/viz-api.md. Use mpl_toolkits.mplot3d.Axes3D. When color_by="month", use twilight_shifted colormap on month values (1-12). When highlight_periods is set, plot full trajectory in gray (#cccccc, alpha=0.3), then overlay each named period in its designated color (drought=#d1495b, flood=#2a9d8f, normal=#457b9d) at alpha=0.8. Set proper axis labels, title, and camera angles.
- [X] T015 [P] [US3] Implement `plot_phase_portrait_2d(coordinates, time_index, color_by, highlight_periods, title, labels)` in src/viz.py per contract. Use first 2 columns of coordinates. Same color_by and highlight_periods logic as plot_attractor_3d but on a 2D scatter plot. Add grid lines (alpha=0.25, dashed).
- [X] T016 [P] [US3] Implement `plot_embedding_comparison(ts, tau, E_values, title)` in src/viz.py per contract. For each E in E_values, call `reconstruct_attractor(ts, E, tau)` and create a subplot: 2D scatter for E=2, 3D scatter for E>=3. Use 1-row N-column subplot layout. Color by month. Add per-panel title showing E value.
- [X] T017 [P] [US3] Implement `plot_skill_curves(skill_data, region_id, title)` in src/viz.py per contract. Create 3-panel figure (1 row, 3 cols). Panel 1: E vs rho from skill_data['E_sweep']. Panel 2: tau vs rho from skill_data['tau_sweep']. Panel 3: Theta vs rho from skill_data['theta_sweep']. Mark optimal parameter with red dot (#e63946). Use dark blue line (#1f4e79). Add grid, proper axis labels.

**Checkpoint**: All 4 visualization types render correctly for any region's attractor

---

## Phase 6: User Story 4 — Persist and Reuse Embedding Results (Priority: P3)

**Goal**: Save per-region calibration results to YAML (config) and NetCDF (skill curves) so downstream notebooks can load them without re-running optimization.

**Independent Test**: Save results, load in a fresh scope, verify all values match originals exactly.

### Tests for User Story 4

- [X] T018 [P] [US4] Write unit tests for save/load functions in tests/unit/test_edm_core.py. Test cases: (1) save_embedding_results writes valid YAML to specified path with metadata section, (2) load_embedding_results recovers identical dict values, (3) round-trip preserves all fields (optimal_E, tau, theta, peak_rho, mae, nonlinearity_confirmed, plateau_range, low_skill_warning), (4) save_skill_curves writes valid NetCDF, (5) load_skill_curves returns xr.Dataset with expected variables and dimensions, (6) round-trip preserves rho values to float32 precision.

### Implementation for User Story 4

- [X] T019 [US4] Implement `save_embedding_results(results, output_path)` in src/edm_core.py. Build YAML structure per data-model.md: metadata section (created date, source_data, variable, cross_validation method, plateau_threshold) + results section mapping region_id to EmbeddingResult fields. Convert numpy types to Python natives for YAML serialization. Write with pyyaml.
- [X] T020 [US4] Implement `load_embedding_results(input_path)` in src/edm_core.py. Read YAML, return the results dict. Validate that file exists and contains required structure.
- [X] T021 [US4] Implement `save_skill_curves(curves, output_path)` in src/edm_core.py. Build xr.Dataset with dimensions (region, E_value, tau_value, theta_value) and variables (rho_E, mae_E, rho_tau, rho_theta) per data-model.md. Use existing `_netcdf_write_options` pattern from data_utils.py for engine selection. Save to output_path.
- [X] T022 [US4] Implement `load_skill_curves(input_path)` in src/edm_core.py. Open NetCDF with xarray, return Dataset.

**Checkpoint**: Full calibration results persist and load correctly across sessions

---

## Phase 7: Integration Notebook & Polish

**Purpose**: Orchestrate the full workflow in a notebook, generate summary table and all figures for all 3 regions

- [X] T023 Create notebooks/03_embedding_calibration.ipynb with setup cell: imports from src.edm_core (calibrate_region, reconstruct_attractor, save_embedding_results, save_skill_curves, load_embedding_results), src.viz (plot_attractor_3d, plot_phase_portrait_2d, plot_embedding_comparison, plot_skill_curves, save_figure), src.events (load_events, get_normal_comparison_period), and xarray. Set PROJECT_ROOT and sys.path per existing notebook pattern (see notebooks/02_event_catalog.ipynb).
- [X] T024 [US1] Add notebook cells that load dekadal rootzone SM time series for all 3 catalog regions from data/processed/ NetCDF files, extract `rootzone_sm_mean` DataArray for each, and verify gap-free status.
- [X] T025 [US1] Add notebook cells that run `calibrate_region()` for each region and compile results into a pandas DataFrame summary table with columns: region_id, optimal_E, optimal_tau, optimal_theta, peak_rho, mae_at_optimal_E, nonlinearity_confirmed. Display the table. Add narrative markdown cells interpreting regional differences in embedding complexity.
- [X] T026 [US2] Add notebook cells that plot skill curves (E-sweep, tau-sweep, theta-sweep) for each region using `plot_skill_curves()`. Save figures via `save_figure()`. Add markdown narrative interpreting tau sensitivity and nonlinearity results.
- [X] T027 [US3] Add notebook cells that for each region: (1) reconstruct attractor at optimal E and tau, (2) generate 3D seasonal attractor plot colored by month, (3) generate 3D event-highlighted plot with drought/flood periods from events.yaml and normal_comparison year, (4) generate 2D phase portrait, (5) generate embedding dimension comparison panel at E=2,3,4. Save all figures via `save_figure()`. Add markdown narrative describing attractor geometry and event deviations.
- [X] T028 [US4] Add notebook cells that save all embedding results to config/embedding_results.yaml and skill curves to data/processed/embedding_skill_curves.nc. Add a verification cell that loads them back and confirms values match.
- [X] T029 Run full test suite (`python -m pytest tests/ -v`) and verify all tests pass. Run `ruff check src/ tests/` and fix any linting issues in new files.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Phase 1 (T001, T002 complete)
- **US1 (Phase 3)**: Depends on Phase 2 (T003, T004 helpers ready)
- **US2 (Phase 4)**: Depends on Phase 3 (needs optimize_embedding for optimal E)
- **US3 (Phase 5)**: Depends on Phase 3 (needs reconstruct_attractor depends on foundational helpers); viz functions (T014-T017) can be developed in parallel with Phase 3/4
- **US4 (Phase 6)**: Depends on Phase 3 and 4 (needs result dicts to save); save/load functions can be developed in parallel with Phase 5
- **Polish (Phase 7)**: Depends on all previous phases

### User Story Dependencies

- **US1 (P1)**: Can start after Foundational — no story dependencies
- **US2 (P2)**: Depends on US1 (needs optimal_E as input to smap_nonlinearity_test)
- **US3 (P2)**: reconstruct_attractor depends on Foundational only; viz functions are independent — can develop T014-T017 in parallel with US1/US2
- **US4 (P3)**: save/load functions are independent of computation — can develop T019-T022 in parallel with US1-US3

### Parallel Opportunities

- T005 (foundational tests) can run in parallel with T003/T004 implementation
- T006, T008, T011, T012, T018 (all test tasks) can be written in parallel
- T014, T015, T016, T017 (viz functions) can all be developed in parallel — they touch the same file (viz.py) but are independent functions
- T019-T022 (persistence) can be developed in parallel with visualization work

---

## Parallel Example: User Story 3

```text
# Launch all viz implementations in parallel (different functions, same file):
Task T014: "Implement plot_attractor_3d in src/viz.py"
Task T015: "Implement plot_phase_portrait_2d in src/viz.py"
Task T016: "Implement plot_embedding_comparison in src/viz.py"
Task T017: "Implement plot_skill_curves in src/viz.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001-T002)
2. Complete Phase 2: Foundational (T003-T005)
3. Complete Phase 3: US1 — optimize_embedding (T006-T007)
4. **STOP and VALIDATE**: Run tests, verify embedding optimization works on real GLDAS data
5. Researcher can use optimal E immediately for manual exploration

### Incremental Delivery

1. Setup + Foundational → Helpers tested
2. Add US1 → E optimization works → Can inspect embedding quality (MVP!)
3. Add US2 → Full parameter validation → Confidence in embedding choices
4. Add US3 → Attractor visualizations → Primary visual deliverable
5. Add US4 → Results persist → Downstream notebooks can load without re-running
6. Polish → Notebook orchestrates everything → Publication-ready figures

---

## Notes

- [P] tasks = different files or independent functions, no dependencies
- [Story] label maps task to specific user story for traceability
- pyEDM uses pandas DataFrames with 1-indexed integer Time column — the `_ts_to_pyedm_df` helper handles this conversion
- All viz functions follow existing `save_figure(fig, stem)` pattern for PNG+PDF output
- The notebook (Phase 7) is the integration test — it exercises all modules end-to-end on real data
- Commit after each phase completion
