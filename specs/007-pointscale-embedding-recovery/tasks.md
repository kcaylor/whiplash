---
description: "Task list for Feature 007 — Point-Scale Embedding Recovery"
---

# Tasks: Point-Scale Embedding Recovery

**Input**: Design documents from `/specs/007-pointscale-embedding-recovery/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Test tasks are included for the new pure-function code (cell selection, temporal aggregation) per Constitution III ("Module functions in `src/` SHOULD have unit tests for core algorithms"). No tests are generated for orchestration glue or for `edm_core.py` (reused unchanged).

**Organization**: Tasks are grouped by user story. User Story 1 (P1: grid-cell calibration) is the MVP; User Story 4 (P2: synthesis) is the final deliverable.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1, US2, US3, US4)
- All paths are absolute repo-root-relative

## Path Conventions

Single-project layout. New code lives under `src/`, `notebooks/`, `config/`, `data/`, `tests/`, `docs/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project scaffolding for the new feature.

- [X] T001 Create directory scaffolding: `data/raw/gldas_pointcells/` and `data/processed/pointcells/` with `.gitkeep` files; ensure both paths are listed in `.gitignore`
- [X] T002 Create empty new module file `src/diagnostics.py` with module docstring referencing this feature
- [X] T003 [P] Create empty new test files `tests/unit/test_pointcell_aggregation.py` and `tests/unit/test_cell_selection.py` with pytest skeletons

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared data structures, configuration schema validation, and the GLDAS-2.1 3-hourly download mechanism — all blocking prerequisites for any user story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T004 Add typed dataclasses `SelectedCell`, `CellTimeSeries`, `ClusterTimeSeries`, `CalibrationResult`, `DiagnosticSummary` to `src/diagnostics.py` per `specs/007-pointscale-embedding-recovery/data-model.md` (frozen dataclasses with `to_dict()` for YAML serialization)
- [X] T005 [P] Add YAML schema validator helper `validate_pointcell_yaml(path, schema_kind)` to `src/diagnostics.py` enforcing the structure in `specs/007-pointscale-embedding-recovery/contracts/pointcell_config.schema.yaml`
- [X] T006 Implement `download_gldas_3hourly_pointcells()` in `src/data_utils.py` per signature in `specs/007-pointscale-embedding-recovery/contracts/diagnostics_api.md`; year-by-year chunking, idempotent (skip existing per-cell NetCDFs), reuses existing `earthaccess` auth path
- [X] T007 Implement `aggregate_temporal(ds_3hourly, resolution, min_valid_fraction=0.5)` in `src/data_utils.py` per signature in contracts; daily = unweighted mean of 8 sub-daily values; pentadal aligned to month-anchored 1-5/6-10/.../26-end; dekadal aligned to standard 1-10/11-20/21-end convention
- [X] T008 [P] Write unit tests in `tests/unit/test_pointcell_aggregation.py`: synthetic 3-hourly DataArray over 2 months, verify (a) daily aggregation produces 8-value-mean exactly, (b) pentadal boundaries align to month days, (c) dekadal output matches existing `aggregate_to_dekadal()` on overlapping range, (d) periods with <50% valid sub-period values become NaN

**Checkpoint**: Foundation ready — entities defined, schema validation works, raw download + temporal aggregation are tested. User stories can now begin.

---

## Phase 3: User Story 1 — Run Embedding Calibration at Grid-Cell Scale (Priority: P1) 🎯 MVP

**Goal**: Run the existing embedding calibration on a single GLDAS grid cell's daily soil-moisture time series and compare its (E, tau, theta, rho) against the regional-average baseline.

**Independent Test**: Pick one grid cell within East Africa, run the pipeline end-to-end (select → download → aggregate to daily → calibrate), and produce a single-row table comparing its (E, tau, theta, rho) to the existing `config/embedding_results.yaml` value for that region.

### Implementation for User Story 1

- [X] T009 [P] [US1] Implement `select_cells_stratified(region_id, regional_dekadal_path, cells_per_tercile, valid_dekads_threshold_pct, seed)` in `src/diagnostics.py` per contract; tercile partition by long-term mean SM, balanced random draw with fixed seed
- [X] T010 [P] [US1] Write unit tests in `tests/unit/test_cell_selection.py`: synthetic regional DataArray with known mean-SM gradient, verify (a) tercile partition is balanced ±1, (b) cells with >20% missing dekads are excluded, (c) same seed yields identical cell list across runs, (d) different seeds yield different lists
- [X] T011 [US1] Implement `build_cluster_series(cell, scale="single", resolution="daily", raw_dir, regional_cache_dir)` in `src/data_utils.py` for the `single` + `daily` case only (other scales/resolutions added in later stories)
- [X] T012 [US1] Implement `run_calibration_for_one(cluster_series, region_id, cell_id, tercile, spatial_scale, temporal_resolution) -> CalibrationResult` in `src/diagnostics.py`; calls existing `edm_core.optimize_embedding()` and `edm_core.smap_nonlinearity_test()` unchanged; records `processing_time_sec`
- [X] T013 [US1] Implement `persist_calibration_results(results: list[CalibrationResult], parquet_path, yaml_path)` in `src/diagnostics.py`; appends to existing parquet/yaml if present (idempotent — keyed on (region_id, cell_id, spatial_scale, temporal_resolution))
- [X] T014 [US1] Create `notebooks/07_pointscale_diagnostic.ipynb` with sections matching `specs/007-pointscale-embedding-recovery/quickstart.md`; in this story, populate Sections 1-3 only for ONE cell (any East Africa region, any tercile) at single + daily, persist `config/pointcell_selection.yaml` with that one cell, and produce an inline comparison table vs. regional baseline

**Checkpoint**: One cell, one resolution, one scale produces a calibration result; comparison vs. regional baseline is visible in the notebook. The MVP question — "does point-scale daily data yield E>1?" — is answered for at least one case.

---

## Phase 4: User Story 2 — Compare Embedding Parameters Across Temporal Resolutions (Priority: P1)

**Goal**: For one grid cell, run calibration at daily, pentadal, and dekadal resolutions and present results side-by-side.

**Independent Test**: Same cell as US1, three calibration runs (daily/pentadal/dekadal), one comparison table showing (E, tau, theta, rho) per resolution.

### Implementation for User Story 2

- [ ] T015 [US2] Extend `build_cluster_series()` in `src/data_utils.py` to handle `resolution in {"daily","pentadal","dekadal"}` for `scale="single"` (calls `aggregate_temporal()` with the requested resolution)
- [ ] T016 [US2] Add `run_calibration_for_cell(cell, scale, resolutions=("daily","pentadal","dekadal")) -> list[CalibrationResult]` orchestration helper to `src/diagnostics.py`
- [ ] T017 [US2] Extend `notebooks/07_pointscale_diagnostic.ipynb` with a Section 3b: for the same cell as US1, run calibration at all three temporal resolutions and render a 3-row comparison table; flag where nonlinearity_confirmed flips

**Checkpoint**: Researcher can see whether finer temporal resolution recovers attractor structure for at least one cell.

---

## Phase 5: User Story 3 — Compare Embedding Parameters Across Spatial Scales (Priority: P2)

**Goal**: For one region, run calibration across spatial scales (single, 3x3, 5x5, regional) at a fixed temporal resolution.

**Independent Test**: Pick one cell (the same US1 cell), run at all four scales at one resolution (e.g., dekadal), produce a 4-row comparison table.

### Implementation for User Story 3

- [ ] T018 [US3] Extend `build_cluster_series()` in `src/data_utils.py` to handle `scale in {"3x3","5x5"}`: load 3-hourly NetCDFs for the (scale × scale) cells centered on the anchor, exclude all-NaN/water cells, compute area-weighted mean, then call `aggregate_temporal()` for the requested resolution
- [ ] T019 [US3] Extend `build_cluster_series()` in `src/data_utils.py` to handle `scale="regional"`: load existing regional dekadal NetCDF from `regional_cache_dir`; if requested resolution is daily/pentadal, document in the docstring that this is unavailable for the regional scale (existing cache is dekadal-only) and return None with a logged warning
- [ ] T020 [US3] Add `download_neighborhood_cells_for_clusters(anchor_cells, raw_dir)` helper in `src/data_utils.py` that ensures all 3-hourly NetCDFs needed for 5x5 neighborhoods around each anchor are downloaded (calls `download_gldas_3hourly_pointcells` with the union of anchor + neighbor cells)
- [ ] T021 [US3] Add `run_calibration_for_cell_all_scales(cell, scales=("single","3x3","5x5","regional"), resolution) -> list[CalibrationResult]` orchestration helper to `src/diagnostics.py`
- [ ] T022 [US3] Extend `notebooks/07_pointscale_diagnostic.ipynb` with a Section 3c: for the same anchor cell as US1, run calibration at all four spatial scales at dekadal resolution and render a 4-row comparison table; flag the scale at which E or theta transitions

**Checkpoint**: Researcher can see whether smaller spatial averaging recovers attractor structure for at least one anchor.

---

## Phase 6: User Story 4 — Produce Diagnostic Summary Across All Scales (Priority: P2)

**Goal**: Run the full diagnostic across all 3 regions × ~7 cells × 4 spatial scales × 3 temporal resolutions, and produce the synthesis figure + written interpretation memo.

**Independent Test**: After completion, `data/processed/pointcells/results.parquet` has ~250 rows; the synthesis figure and per-region heatmaps exist in `figures/png/` and `figures/pdf/`; `docs/pointscale_diagnostic_memo.md` contains the researcher's interpretation.

### Implementation for User Story 4

- [ ] T023 [US4] Implement `run_full_diagnostic(selection_yaml, raw_dir, processed_dir, spatial_scales, temporal_resolutions) -> pd.DataFrame` in `src/diagnostics.py` per contract; iterates over all (region × cell × scale × resolution) combinations; persists incrementally after each calibration so a crash mid-run is recoverable; skips combinations whose result already exists in the output parquet (idempotent)
- [ ] T024 [P] [US4] Implement `build_diagnostic_summary(results_df, region_id) -> DiagnosticSummary` in `src/diagnostics.py` per contract; constructs E_matrix and theta_matrix (cell-mean across the spatial × temporal grid), nonlinearity_count_matrix, and identifies best_combination
- [ ] T025 [P] [US4] Implement `diagnostic_heatmap(summary, output_dir, region_id, formats=("png","pdf"), dpi=300)` in `src/viz.py` per contract; two-panel figure (E left, theta right), cells with `nonlinearity_confirmed=True` outlined in bold, follows existing publication-quality conventions (Constitution IV)
- [ ] T026 [P] [US4] Implement `diagnostic_synthesis_figure(all_summaries, output_dir, formats, dpi)` in `src/viz.py` per contract; 3-row × 2-column matrix (rows=regions, cols=E/theta heatmaps)
- [ ] T027 [US4] Run cell selection for all 3 regions and write `config/pointcell_selection.yaml` (notebook 07 Section 1 fully populated, ~6-9 cells per region)
- [ ] T028 [US4] Run `download_neighborhood_cells_for_clusters` for all selected anchors + their 5x5 neighborhoods over 2001-2024 (notebook 07 Section 2; long-running, ~8-16 hours; depends on T020, T027)
- [ ] T029 [US4] Run `run_full_diagnostic()` end-to-end (notebook 07 Section 3 fully populated; ~4-12 hours; depends on T023, T028)
- [ ] T030 [US4] Build per-region summaries and call `diagnostic_heatmap()` for each region; call `diagnostic_synthesis_figure()` once across all regions (notebook 07 Section 4; depends on T024, T025, T026, T029)
- [ ] T031 [US4] Create `docs/pointscale_diagnostic_memo.md` with the researcher's written interpretation per FR-007a and quickstart Step 5: headline finding, trends across spatial scale, trends across temporal resolution, cross-cell consistency, and assessment of methodological viability (NO automated verdict per clarification Q4)

**Checkpoint**: Full diagnostic complete; researcher has the evidence + interpretation needed to decide whether to proceed with the attractor methodology, pivot to multivariate (Feature 008), or abandon.

---

## Phase 7: Polish & Cross-Cutting Concerns

- [ ] T032 [P] Update root `README.md` with a short paragraph linking to `notebooks/07_pointscale_diagnostic.ipynb` and `docs/pointscale_diagnostic_memo.md`, describing this as the diagnostic that interrogates the E=1 finding from Feature 003
- [ ] T033 [P] Run `ruff check src/diagnostics.py src/data_utils.py src/viz.py` and resolve any lint issues introduced by this feature
- [ ] T034 [P] Run `pytest tests/unit/test_pointcell_aggregation.py tests/unit/test_cell_selection.py` and confirm all tests pass
- [ ] T035 Validate quickstart end-to-end: clean checkout, follow `specs/007-pointscale-embedding-recovery/quickstart.md` Steps 1-5, confirm artifacts produced match expectations
- [ ] T036 Strip notebook outputs in `notebooks/07_pointscale_diagnostic.ipynb` (per Constitution: "All notebooks MUST be version-controlled with cleared outputs") before final commit

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately.
- **Foundational (Phase 2)**: Depends on Setup. **Blocks all user stories.**
- **User Story 1 (Phase 3)**: Depends on Foundational; delivers MVP.
- **User Story 2 (Phase 4)**: Depends on US1 (reuses cell + result-persistence machinery).
- **User Story 3 (Phase 5)**: Depends on US1; can run in parallel with US2 (touches different file regions in `data_utils.py` and `diagnostics.py` but coordinated via clear function boundaries).
- **User Story 4 (Phase 6)**: Depends on US1, US2, US3 (synthesis requires all single-axis variations to work first).
- **Polish (Phase 7)**: Depends on US4.

### Within Each User Story

- Aggregation/selection tests (T008, T010) are independent of implementation files and marked [P].
- Within US4, the three orchestration/figure functions (T024, T025, T026) operate on different files and are [P]; T027/T028/T029/T030 are sequential because they consume each other's outputs; T031 (memo) requires T030's figures.

### Parallel Opportunities

- T003 (test scaffold), T005 (schema validator), T008 (aggregation tests) can run in parallel within Foundational once T002 and T004 are done.
- T009 + T010 in parallel (different files: `diagnostics.py` and `tests/unit/test_cell_selection.py`).
- T024 + T025 + T026 in parallel within US4 (different files and pure functions).
- T032, T033, T034 in parallel in Polish.

---

## Parallel Example: User Story 1

```bash
# After Foundational checkpoint, kick off the two parallelizable tasks together:
Task: "T009 Implement select_cells_stratified() in src/diagnostics.py"
Task: "T010 Write unit tests in tests/unit/test_cell_selection.py"

# Then sequentially:
T011 → T012 → T013 → T014
```

## Parallel Example: User Story 4

```bash
# After T023 (run_full_diagnostic) is implemented, parallelize the pure functions:
Task: "T024 Implement build_diagnostic_summary in src/diagnostics.py"
Task: "T025 Implement diagnostic_heatmap in src/viz.py"
Task: "T026 Implement diagnostic_synthesis_figure in src/viz.py"

# Then sequential, long-running data tasks:
T027 → T028 → T029 → T030 → T031
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup).
2. Complete Phase 2 (Foundational) — entities, schema, download, aggregation all tested.
3. Complete Phase 3 (US1) — one cell, one resolution, one scale, one comparison.
4. **STOP and VALIDATE**: Does that single cell yield E>1 or E=1? If E>1, the hypothesis is supported and full diagnostic is worth the 24-hour run. If E=1 even at point scale, this single-cell result already substantially answers the question and may motivate skipping straight to Feature 008.

### Incremental Delivery

1. Setup + Foundational → ready to run any single calibration.
2. US1 → MVP: one cell answers the headline question.
3. US2 → adds temporal-axis variation; researcher sees if resolution matters.
4. US3 → adds spatial-axis variation; researcher sees if cluster size matters.
5. US4 → full grid + synthesis + memo. The publishable diagnostic.

### Key Risk Mitigations

- **Download budget (T028)**: Use `chunk_by_year=True` so disk stays under 50 GB. Idempotent — restartable.
- **Calibration budget (T029)**: ~250 runs ≈ 4-12 hours. Persist incrementally (T013, T023). If runtime balloons, fall back to smoke-test variant from quickstart.md (3 cells × 2 scales × 2 resolutions).
- **Hypothesis disconfirmation**: If even point-scale daily data yields E=1, that is itself a valid finding. The memo (T031) must report this faithfully — it directly motivates Feature 008.

---

## Notes

- Tests are included only for pure-function code (T008, T010); orchestration glue and the reused `edm_core.py` are validated end-to-end by the notebook running successfully.
- `edm_core.py` is reused unchanged — this is a hard constraint of the feature. Do not modify it in any task.
- `config/embedding_results.yaml` (Feature 003 output) is read-only in this feature; the new results go to `config/pointcell_results.yaml` to preserve the original baseline for comparison.
- Commit after each user story's checkpoint — each phase produces a coherent, demoable increment.
