---
description: "Task list for Feature 008 — Multivariate Attractor Embedding"
---

# Tasks: Multivariate Attractor Embedding

**Input**: Design documents from `/specs/008-multivariate-embedding/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included for core pure functions (CCM significance criterion, data alignment). Orchestration validated end-to-end by notebook execution.

**Organization**: Tasks grouped by user story. US1 (CCM gate) is the MVP — if it shows no coupling, the feature stops early with a valid null result.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1, US2, US3, US4, US5)
- All paths are repo-root-relative

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Module scaffolding and data preprocessing.

- [X] T001 Create empty new module file `src/multivariate.py` with module docstring referencing Feature 008
- [X] T002 [P] Verify dekadal precipitation data exists for all 3 regions; if only monthly CSVs exist, implement a dekadal precipitation derivation step in `src/multivariate.py` using daily CHIRPS (aggregated to dekadal via `data_utils.aggregate_temporal`) and document the source path
- [X] T003 [P] Verify dekadal PET data exists for all 3 regions; if only monthly CSVs exist, implement a dekadal PET derivation step in `src/multivariate.py` using GLDAS daily PET (aggregated to dekadal) and document the source path

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data alignment, shared entity dataclasses, and CCM wrapper — all blocking prerequisites.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T004 Add dataclasses `CCMResult`, `MultivariateCCMSummary`, `MultivariateCalibrationResult` to `src/multivariate.py` per `specs/008-multivariate-embedding/data-model.md` (frozen dataclasses with `to_dict()` for YAML serialization)
- [X] T005 Implement `align_multivariate_series(region_id, sm_path, precip_path, pet_path, sm_variable, output_path)` in `src/multivariate.py` per contract; inner-join on dekadal time axis, drop NaN rows, optionally save CSV; return DataFrame with columns `time, sm, precip, pet`
- [X] T006 [P] Write unit test in `tests/unit/test_multivariate.py`: synthetic 3-variable DataFrame with known gaps, verify (a) inner-join drops correct rows, (b) output has no NaN, (c) column names are `sm, precip, pet`, (d) time axis is sorted and unique
- [X] T007 Implement `run_ccm(df, columns, target, E, lib_sizes, sample, seed, exclusion_radius)` in `src/edm_core.py` per contract; thin wrapper around `pyEDM.CCM()` returning LibMeans DataFrame
- [X] T008 [P] Write unit test in `tests/unit/test_multivariate.py`: test CCM significance criterion function — synthetic rho series that is monotonically increasing and exceeds 0.3 at max L → significant=True; flat series below 0.3 → significant=False; series with >1 non-increasing step → significant=False

**Checkpoint**: Data alignment works, CCM wrapper runs, significance criterion tested. User stories can begin.

---

## Phase 3: User Story 1 — Test Cross-Variable Coupling via CCM (Priority: P1) 🎯 MVP

**Goal**: Run pairwise CCM for all 6 ordered pairs among SM, precip, PET on one region. Produce convergence table + soft gate decision.

**Independent Test**: CCM convergence table for East Africa 2010-2011 exists with rho values at 7 library sizes for each pair. Researcher can identify which pairs show significant coupling.

### Implementation for User Story 1

- [X] T009 [US1] Implement `run_ccm_all_pairs(aligned_df, variables, E_per_var, library_sizes, sample, seed) -> list[CCMResult]` in `src/multivariate.py` per contract; iterate over 3 unordered pairs, call `edm_core.run_ccm()` for each, parse both directions from LibMeans, return list of CCMResult
- [X] T010 [US1] Implement `build_ccm_summary(ccm_results, region_id, rho_threshold=0.3, allow_non_monotonic_steps=1) -> MultivariateCCMSummary` in `src/multivariate.py` per contract; apply significance criterion per clarification Q3, set gate_recommendation
- [X] T011 [US1] Implement `soft_gate_check(summary) -> bool` in `src/multivariate.py` per contract; return True if any SM↔driver pair significant, print warning if False (do not raise)
- [ ] T012 [P] [US1] Implement `ccm_convergence_plot(ccm_results, region_id, output_dir, formats, dpi)` in `src/viz.py` per contract; grid of convergence curves, threshold line at rho=0.3, significant pairs highlighted
- [ ] T013 [US1] Create `notebooks/08_multivariate_embedding.ipynb` with Section 1 (CCM): load aligned series for East Africa 2010-2011, run `run_ccm_all_pairs()`, build summary, call `soft_gate_check()`, produce convergence plot, print convergence table
- [X] T014 [US1] Implement `persist_multivariate_results(ccm_summary, calibration_results, yaml_path)` in `src/multivariate.py` for writing CCM tables and calibration results to `config/multivariate_results.yaml`; call it at end of Section 1 to save CCM results

**Checkpoint**: CCM gate answered for one region. If coupling found → proceed to US2. If not → null result documented, feature may stop here.

---

## Phase 4: User Story 2 — Optimize Multivariate Embedding Parameters (Priority: P1)

**Goal**: Sweep multivariate simplex configurations (SM-only, SM+precip, SM+PET, SM+precip+PET) over E and tau. Identify best configuration.

**Independent Test**: Comparison table for East Africa 2010-2011 showing (columns, E, tau, peak_rho) for each configuration, with univariate baseline highlighted.

### Implementation for User Story 2

- [ ] T015 [US2] Implement `multivariate_simplex_sweep(df, columns, target, E_range, tau_range, exclusion_radius) -> dict` in `src/edm_core.py` per contract; sweep E=1..5 and tau=1..3 for each configuration, return optimal_E, optimal_tau, peak_rho, skill_curves
- [ ] T016 [US2] Extend `notebooks/08_multivariate_embedding.ipynb` with Section 2 (Calibration): run `multivariate_simplex_sweep()` for 4 configurations (SM, SM+precip, SM+PET, SM+precip+PET), produce comparison table vs univariate baseline (E=1, rho=0.997), identify best configuration
- [ ] T017 [US2] Persist calibration results for all 4 configurations to `config/multivariate_results.yaml` via `persist_multivariate_results()`

**Checkpoint**: Researcher knows whether adding variables improves prediction skill and raises effective E.

---

## Phase 5: User Story 3 — Test Multivariate Nonlinearity via S-map (Priority: P2)

**Goal**: Run S-map theta sweep on the optimal multivariate embedding. Determine whether nonlinearity is confirmed in the joint state space.

**Independent Test**: Theta sweep table for best configuration showing rho at each theta value. nonlinearity_confirmed reported vs univariate baseline.

### Implementation for User Story 3

- [ ] T018 [US3] Implement `multivariate_smap_nonlinearity(df, columns, target, E, tau, theta_range, exclusion_radius) -> dict` in `src/edm_core.py` per contract; S-map theta sweep on multivariate embedding, return optimal_theta, nonlinearity_confirmed, theta_sweep DataFrame
- [ ] T019 [US3] Extend `notebooks/08_multivariate_embedding.ipynb` with Section 3 (Nonlinearity): run theta sweep on best configuration from US2, compare to univariate baseline (nonlinearity_confirmed=False), update calibration results YAML

**Checkpoint**: Researcher knows whether multivariate embedding recovers nonlinear structure. Combined with US2, this answers whether the attractor-based methodology is theoretically justified.

---

## Phase 6: User Story 4 — Reconstruct Multivariate Attractor and Compute Velocity Anomalies (Priority: P2)

**Goal**: Compute velocity metrics on the multivariate manifold and compare against univariate metrics for one documented event.

**Independent Test**: For East Africa 2010-2011, multivariate velocity field NetCDF exists, and a side-by-side comparison figure shows multivariate vs univariate whiplash_index during the event window.

### Implementation for User Story 4

- [ ] T020 [US4] Implement `compute_multivariate_velocity(aligned_df, columns, target, E, tau, theta, exclusion_radius) -> xr.Dataset` in `src/velocity.py` per contract; reuse existing `compute_smap_jacobian()` pattern with multivariate columns, compute Euclidean-norm speed and vector-angle direction_anomaly, apply whiplash_index normalization
- [ ] T021 [US4] Extend `notebooks/08_multivariate_embedding.ipynb` with Section 4 (Velocity): compute multivariate velocity field for East Africa 2010-2011 using best configuration, save NetCDF to `data/processed/east_africa_2010_2011_multivariate_velocity_field.nc`
- [ ] T022 [US4] Run `classify_whiplash()` (from existing `velocity.py`) on the multivariate velocity field; compare detection windows against univariate classifications from Feature 004
- [ ] T023 [P] [US4] Implement `multivariate_comparison_figure(univariate_velocity, multivariate_velocity, event_config, region_id, output_dir, formats, dpi)` in `src/viz.py` per contract; side-by-side whiplash_index time series with event window shading
- [ ] T024 [US4] Generate comparison figure for East Africa 2010-2011 in the notebook; save to `figures/png/` and `figures/pdf/`

**Checkpoint**: One-region multivariate velocity field complete with visual comparison against univariate. Detection performance (hit/miss, timing) assessed.

---

## Phase 7: User Story 5 — Run Full Diagnostic Across All Three Regions (Priority: P3)

**Goal**: Run the complete pipeline for all 3 regions and produce synthesis comparison.

**Independent Test**: Synthesis figure shows detection performance for all 3 events × 3 methods (multivariate, univariate, conventional). Written interpretation in a memo.

### Implementation for User Story 5

- [ ] T025 [US5] Extend `notebooks/08_multivariate_embedding.ipynb` with Section 5a: run Sections 1-4 for Southern Africa 2015-2017 (align, CCM, calibrate, nonlinearity, velocity, classify)
- [ ] T026 [US5] Extend `notebooks/08_multivariate_embedding.ipynb` with Section 5b: run Sections 1-4 for East Africa 2019-2020
- [ ] T027 [US5] Extend `notebooks/08_multivariate_embedding.ipynb` with Section 6 (Synthesis): produce detection summary table (event × method → hit/miss/false alarm) for multivariate vs univariate vs SPI/SPEI across all 3 regions
- [ ] T028 [P] [US5] Implement synthesis comparison figure in `src/viz.py`: 3-row panel (one per event) showing multivariate, univariate, and SPI whiplash_index time series overlaid with event windows
- [ ] T029 [US5] Generate synthesis figure in notebook; save to `figures/png/` and `figures/pdf/`
- [ ] T030 [US5] Create `docs/multivariate_embedding_memo.md` with written interpretation per SC-006: headline finding (did multivariate improve dimensionality/nonlinearity?), detection comparison across regions, assessment of whether the approach justifies its complexity vs simpler alternatives

**Checkpoint**: Full 3-region diagnostic complete. Researcher has evidence + interpretation to decide whether multivariate EDM is the right methodology.

---

## Phase 8: Polish & Cross-Cutting Concerns

- [ ] T031 [P] Run `ruff check src/multivariate.py src/edm_core.py src/velocity.py src/viz.py` and resolve any lint issues introduced by this feature
- [ ] T032 [P] Run `pytest tests/unit/test_multivariate.py` and confirm all tests pass
- [ ] T033 [P] Run full test suite `pytest tests/unit/` to verify no regressions in existing 82+ tests
- [ ] T034 Strip notebook outputs in `notebooks/08_multivariate_embedding.ipynb` per Constitution (cleared outputs for version control)
- [ ] T035 Validate quickstart end-to-end: follow `specs/008-multivariate-embedding/quickstart.md` Steps 1-6 for East Africa 2010-2011 and verify artifacts match expectations

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately.
- **Foundational (Phase 2)**: Depends on Setup. **Blocks all user stories.**
- **User Story 1 (Phase 3, P1)**: Depends on Foundational; delivers MVP (CCM gate).
- **User Story 2 (Phase 4, P1)**: Depends on US1 (needs aligned data + CCM results for context).
- **User Story 3 (Phase 5, P2)**: Depends on US2 (needs optimal multivariate embedding configuration).
- **User Story 4 (Phase 6, P2)**: Depends on US3 (needs optimal theta for velocity computation).
- **User Story 5 (Phase 7, P3)**: Depends on US4 (synthesis requires one-region velocity working first).
- **Polish (Phase 8)**: Depends on US5.

### Within Each User Story

- US1: T009 → T010 → T011 sequential (each builds on the previous); T012 in parallel with T009-T011 (different file); T013 depends on all; T014 last.
- US2: T015 → T016 → T017 sequential.
- US3: T018 → T019 sequential.
- US4: T020 → T021 → T022 sequential; T023 in parallel (different file); T024 depends on both.
- US5: T025, T026 can be parallel; T027 depends on both; T028 in parallel (different file); T029-T030 last.

### Parallel Opportunities

- T002 + T003 in parallel (independent data verification)
- T006 + T008 in parallel (independent test files)
- T012 parallel with T009-T011 (different files: viz.py vs multivariate.py)
- T023 parallel with T020-T022 (viz.py vs velocity.py)
- T025 + T026 in parallel (different regions, same code)
- T028 in parallel with T025-T027 (viz.py)
- T031 + T032 + T033 in parallel in Polish

---

## Parallel Example: User Story 1

```bash
# Foundational must complete first. Then:

# Parallel: implementation + visualization
Task: "T009 Implement run_ccm_all_pairs in src/multivariate.py"
Task: "T012 Implement ccm_convergence_plot in src/viz.py"

# Sequential: T009 → T010 → T011 → T013 → T014
```

## Parallel Example: User Story 5

```bash
# After US4 is complete:

# Parallel: two regions + synthesis figure
Task: "T025 Run pipeline for Southern Africa"
Task: "T026 Run pipeline for East Africa 2019-2020"
Task: "T028 Implement synthesis figure in src/viz.py"

# Then sequential: T027 → T029 → T030
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup) — verify data availability.
2. Complete Phase 2 (Foundational) — alignment + CCM wrapper + tests.
3. Complete Phase 3 (US1) — CCM gate for one region.
4. **STOP and VALIDATE**: Does any SM↔driver pair show significant convergent coupling? If yes, proceed. If no, this is the null result — document it in the memo and consider Feature 008 closed.

### Incremental Delivery

1. Setup + Foundational → data aligned, CCM ready.
2. US1 → CCM gate answered (MVP).
3. US2 → multivariate calibration; researcher sees if E rises above 1.
4. US3 → nonlinearity test; combined with US2, answers theoretical justification.
5. US4 → one-region velocity comparison; first real detection performance data.
6. US5 → full 3-region synthesis + memo. The publishable deliverable.

### Key Risk Mitigations

- **CCM null result (most likely risk)**: US1 is explicitly designed as a soft gate. The pipeline warns but doesn't hard-stop. Even a null result is publishable and closes the EDM investigation cleanly.
- **Dekadal precip/PET availability**: T002/T003 verify this upfront. If only monthly exists, a preprocessing step is added before any downstream work begins.
- **S-map instability at high E**: Multivariate S-map with 3 variables × E=3 = 9 dimensions on 620 observations. The effective degrees of freedom check (R2 in research.md) should warn if E is too high. Cap at E=5 and report conditioning diagnostics.
- **Multivariate velocity interpretation**: The shift from 1D to multi-dimensional velocity is conceptually straightforward (Euclidean norms, vector angles) but may produce unfamiliar-looking metrics. The comparison figure (T023/T024) is critical for interpretability.

---

## Notes

- `edm_core.py` univariate functions (`optimize_embedding`, `smap_nonlinearity_test`, `calibrate_region`) are NOT modified — they remain the baseline.
- Feature 004 univariate velocity fields are NOT modified — multivariate complements, not replaces.
- The notebook (08) follows the same narrative structure as notebooks 01-07 per Constitution VI.
- If CCM shows no SM↔driver coupling for any region, US2-US5 may be skipped entirely. The memo (T030) should still be written to document the null finding.
