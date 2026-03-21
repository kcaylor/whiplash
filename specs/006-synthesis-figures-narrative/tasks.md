# Tasks: Synthesis Figures and Narrative

**Input**: Design documents from `/specs/006-synthesis-figures-narrative/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/viz-synthesis-api.md

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create notebook skeleton and output directories

- [x] T001 Create notebooks/06_synthesis_figures.ipynb skeleton with imports, data-loading cells for all 3 events (load events.yaml, embedding_results.yaml, dekadal SM, velocity fields, CHIRPS/PET CSVs), and compute derived products (climatology, whiplash flags, SPI, percentile, comparison_df, attractor coordinates) per data-model.md Event Dataset Bundle
- [x] T002 Create docs/ directory for narrative output

---

## Phase 2: Foundational — Visual Styling & Sub-Panel Renderers (US6, P1)

**Purpose**: Core styling infrastructure and reusable sub-panel functions that ALL figure stories depend on

**⚠️ CRITICAL**: No figure implementation can begin until this phase is complete

**Goal (US6)**: Establish a unified visual language — colorblind-safe Okabe-Ito palette, consistent fonts, panel labels — shared by all four composite figures.

**Independent Test**: Import `SYNTHESIS_STYLE` from `src.viz` and verify it contains all required color, font, and line keys per data-model.md Section 1.

- [x] T003 [US6] Add SYNTHESIS_STYLE dict constant to src/viz.py with all color mappings (drought=#E69F00, flood=#0072B2, whiplash=#D55E00, normal=#999999, control_year=#56B4E9, velocity_metric=#009E73, conventional=#CC79A7, timeseries=#000000, climatology=#999999), font sizes (label=9, title=12, tick=8, panel_label=14, family=sans-serif), and line weights (primary=1.0, reference=0.8, reference_style=dashed) per data-model.md and research.md R1
- [x] T004 [P] [US6] Add apply_synthesis_style(ax) function to src/viz.py — sets font family, removes grid lines, cleans spines, applies tick label sizes from SYNTHESIS_STYLE per contracts/viz-synthesis-api.md
- [x] T005 [P] [US6] Add add_panel_label(ax, label, loc="upper left") function to src/viz.py — places bold (a)/(b)/(c) text at 14pt in top-left corner per contracts/viz-synthesis-api.md
- [x] T006 [P] Add plot_attractor_3d_panel(ax, coordinates, time_index, highlight_periods, elev, azim) to src/viz.py — renders 3D attractor onto an existing Axes3D with SYNTHESIS_STYLE colors (whiplash for event year, control_year for normal, normal for background) per contracts/viz-synthesis-api.md
- [x] T007 [P] Add plot_timeseries_metrics_panel(axes, sm_ts, velocity_ds, climatology, event) to src/viz.py — renders SM + speed_ratio + whiplash_index onto 3 provided axes with drought/flood span shading and climatology envelope per contracts/viz-synthesis-api.md
- [x] T008 [P] Add plot_detection_bar_panel(ax, classifications, event) to src/viz.py — renders horizontal bar chart of method detection timelines (velocity, SPI, percentile) with reversal window shading per contracts/viz-synthesis-api.md
- [x] T009 Add export_narrative(notebook_path, output_path, tag="NARRATIVE") utility to src/viz.py — reads .ipynb JSON, extracts markdown cells containing `<!-- NARRATIVE -->` tag, concatenates source lines, writes to output .md file per contracts/viz-synthesis-api.md

**Checkpoint**: All styling utilities and sub-panel renderers importable from `src.viz`. Figure story implementation can now begin.

---

## Phase 3: User Story 1 — Proof-of-Concept Figure (Priority: P1) 🎯 MVP

**Goal**: Produce Figure 2 — the multi-panel composite showing all 3 events with attractor, time series, and method comparison columns. This is the single most important deliverable.

**Independent Test**: Run the Figure 2 notebook cell and verify it produces a 3-row × 3-column figure saved as both figures/png/fig2_proof_of_concept.png (300 dpi) and figures/pdf/fig2_proof_of_concept.pdf (vector).

- [x] T010 [US1] Implement plot_proof_of_concept(event_bundles, comparison_df) in src/viz.py — creates GridSpec(3, 3) figure mixing Axes3D (column 1) with 2D axes (columns 2-3); iterates over event_bundles dict calling plot_attractor_3d_panel (col 1), plot_timeseries_metrics_panel (col 2), plot_detection_bar_panel (col 3) per row; adds panel labels and row titles per event name; applies apply_synthesis_style to all 2D panels per contracts/viz-synthesis-api.md
- [x] T011 [US1] Add Figure 2 generation cell to notebooks/06_synthesis_figures.ipynb — assembles event_bundles dict from loaded data, calls plot_proof_of_concept(), saves via save_figure(fig, "fig2_proof_of_concept")

**Checkpoint**: Figure 2 renders correctly for all 3 events. MVP complete.

---

## Phase 4: User Story 2 — Conceptual Framework Figure (Priority: P1)

**Goal**: Produce Figure 1 — a 3-panel schematic explaining the whiplash detection method to non-specialists, using real data from east_africa_2010_2011 with E=3 for visual clarity.

**Independent Test**: Run the Figure 1 notebook cell and verify it produces a 3-panel figure with (a) annotated SM time series, (b) 3D attractor with velocity arrows, (c) velocity anomaly decomposition with whiplash metric inset, saved as figures/png/fig1_conceptual_framework.png and figures/pdf/fig1_conceptual_framework.pdf.

- [x] T012 [P] [US2] Implement plot_conceptual_framework(event, sm_ts, velocity_ds, embedding_params, E_display=3) in src/viz.py — creates GridSpec(1, 3) with panel (a) showing 2-year SM window with annotated arrows for "normal onset" and "whiplash event", panel (b) as Axes3D attractor colored by month (twilight_shifted cmap) with quiver arrows for velocity at key timesteps, panel (c) showing v_expected vs v_observed vector decomposition at a representative timestep with dv labeled and an inset axes showing the whiplash_index time series with event spike highlighted; uses real data from the provided event per research.md R3
- [ ] T013 [US2] Add Figure 1 generation cell to notebooks/06_synthesis_figures.ipynb — loads east_africa_2010_2011 bundle, calls plot_conceptual_framework() with E_display=3, saves via save_figure(fig, "fig1_conceptual_framework")

**Checkpoint**: Figure 1 is self-explanatory to a non-specialist audience.

---

## Phase 5: User Story 3 — Seasonal Discrimination Figure (Priority: P2)

**Goal**: Produce Figure 3 — the "killer figure" showing 10+ years of whiplash metric vs SPI, proving the velocity method does not false-alarm on normal seasonal transitions.

**Independent Test**: Run the Figure 3 notebook cell and verify it produces two vertically-stacked panels spanning 10+ years, with arrows annotating normal onsets (SPI fires, velocity does not) and the compound event (both fire), saved as figures/png/fig3_seasonal_discrimination.png and figures/pdf/fig3_seasonal_discrimination.pdf.

- [ ] T014 [P] [US3] Implement plot_seasonal_discrimination(event_id, sm_ts, velocity_ds, spi_series, whiplash_flags, spi_flags, event) in src/viz.py — creates GridSpec(2, 1) with shared x-axis spanning full time series; top panel plots whiplash_index (velocity_metric color) with 2σ rolling threshold band and event spike highlighted in whiplash color; bottom panel plots SPI-3 (conventional color) with ±1 threshold lines and drought/wet fills; adds arrow annotations identifying normal onsets (SPI spikes without velocity counterpart) and compound event (both spike); applies apply_synthesis_style and add_panel_label per contracts/viz-synthesis-api.md
- [ ] T015 [US3] Add event selection logic and Figure 3 generation cell to notebooks/06_synthesis_figures.ipynb — programmatically selects best event by computing max(spi_seasonal_fp_count - velocity_seasonal_fp_count) from comparison_df per research.md R4; calls plot_seasonal_discrimination() for selected event; saves via save_figure(fig, "fig3_seasonal_discrimination")

**Checkpoint**: Figure 3 clearly demonstrates seasonal discrimination advantage.

---

## Phase 6: User Story 4 — Geographic Context Figure (Priority: P2)

**Goal**: Produce Figure 4 — a Sub-Saharan Africa basemap with the 3 event regions as labeled boxes, framing the MVP within the larger dissertation scope.

**Independent Test**: Run the Figure 4 notebook cell and verify it produces a Cartopy basemap with 3 labeled event region boxes and text annotations, saved as figures/png/fig4_geographic_context.png and figures/pdf/fig4_geographic_context.pdf.

- [ ] T016 [P] [US4] Implement plot_geographic_context(events) in src/viz.py — creates single GeoAxes with PlateCarree projection, Africa extent [-20, 55, -36, 38]; adds Natural Earth coastlines, borders, land shading via Cartopy built-in features; draws colored rectangle patches for each event's region (lat_min/max, lon_min/max) with distinct colors from SYNTHESIS_STYLE; adds event name labels positioned near each box; adds text annotations indicating future full-scale SSA analysis scope; applies add_panel_label per contracts/viz-synthesis-api.md and spec clarification (Cartopy only, no external data)
- [ ] T017 [US4] Add Figure 4 generation cell to notebooks/06_synthesis_figures.ipynb — passes list of event dicts to plot_geographic_context(), saves via save_figure(fig, "fig4_geographic_context")

**Checkpoint**: Figure 4 provides clear geographic context for all 3 events.

---

## Phase 7: User Story 5 — Narrative Technical Memo (Priority: P2)

**Goal**: Produce a ~2,500–3,500 word markdown document walking through the complete scientific argument in 5 sections, referencing all 4 figures.

**Independent Test**: Verify docs/synthesis_narrative.md exists, contains all 5 section headings, falls within the word count range, and references all 4 figure filenames.

- [ ] T018 [US5] Write narrative markdown cells in notebooks/06_synthesis_figures.ipynb — add tagged `<!-- NARRATIVE -->` markdown cells for all 5 sections: (1) Problem Statement (2-3 paragraphs on compound drought-flood events threatening African agriculture, limitations of threshold-based detection), (2) Framework (2-3 paragraphs on EDM attractor reconstruction, S-map Jacobians, velocity anomaly concept), (3) Results (1-2 paragraphs per event with specific metrics from comparison_df — detection success, lead times), (4) Comparison (2-3 paragraphs comparing velocity vs SPI/SPEI/percentile with quantitative results), (5) Implications (2-3 paragraphs on dissertation next steps — regionalization, agricultural impact, continental scaling); insert computed values (detection rates, lead times, false positive counts) via Python f-strings in preceding code cells that set variables used in the markdown per research.md R5
- [ ] T019 [US5] Add narrative export cell to notebooks/06_synthesis_figures.ipynb — calls export_narrative(notebook_path="notebooks/06_synthesis_figures.ipynb", output_path="docs/synthesis_narrative.md") and prints word count confirmation

**Checkpoint**: Narrative is a coherent, self-contained technical memo suitable for a committee meeting.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Testing, validation, and quality assurance across all stories

- [ ] T020 [P] Write unit tests in tests/unit/test_viz_synthesis.py — test SYNTHESIS_STYLE completeness (all keys present, valid hex colors), apply_synthesis_style removes grid and sets fonts, add_panel_label places text at correct position, each composite function (plot_proof_of_concept, plot_conceptual_framework, plot_seasonal_discrimination, plot_geographic_context) returns (fig, axes) with correct panel count, export_narrative extracts tagged cells from mock notebook JSON
- [ ] T021 End-to-end notebook validation — execute notebooks/06_synthesis_figures.ipynb top-to-bottom, verify all 4 figure pairs (PNG+PDF) exist in figures/png/ and figures/pdf/, verify docs/synthesis_narrative.md exists with word count in 2500-3500 range
- [ ] T022 Run quickstart.md validation checklist per specs/006-synthesis-figures-narrative/quickstart.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all figure stories
- **US1 (Phase 3)**: Depends on Phase 2 completion
- **US2 (Phase 4)**: Depends on Phase 2 completion — can run in parallel with US1
- **US3 (Phase 5)**: Depends on Phase 2 completion — can run in parallel with US1/US2
- **US4 (Phase 6)**: Depends on Phase 2 completion — can run in parallel with US1/US2/US3
- **US5 (Phase 7)**: Depends on ALL figure stories (Phases 3–6) — narrative references all figures
- **Polish (Phase 8)**: Depends on all user stories being complete

### User Story Dependencies

- **US6 (Styling)**: Foundation — no dependencies on other stories; embedded in Phase 2
- **US1 (Figure 2)**: Depends on Phase 2 sub-panel renderers (T006, T007, T008)
- **US2 (Figure 1)**: Depends on Phase 2 sub-panel renderers (T006 primarily)
- **US3 (Figure 3)**: Depends on Phase 2 styling only (T003–T005) — no sub-panel dependency
- **US4 (Figure 4)**: Depends on Phase 2 styling only (T003–T005) — no sub-panel dependency
- **US5 (Narrative)**: Depends on all 4 figures complete + export_narrative utility (T009)

### Parallel Opportunities

- Within Phase 2: T004, T005 in parallel; T006, T007, T008 in parallel
- After Phase 2: US1, US2, US3, US4 figure functions (T010, T012, T014, T016) can all be developed in parallel since they're independent functions in src/viz.py
- Notebook cells must be added sequentially within the notebook file

---

## Parallel Example: Figure Functions (after Phase 2)

```text
# All four composite figure functions can be implemented in parallel:
Task T010: "Implement plot_proof_of_concept() in src/viz.py"         [US1]
Task T012: "Implement plot_conceptual_framework() in src/viz.py"     [US2]
Task T014: "Implement plot_seasonal_discrimination() in src/viz.py"  [US3]
Task T016: "Implement plot_geographic_context() in src/viz.py"       [US4]
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (notebook skeleton + data loading)
2. Complete Phase 2: Foundational (styling + sub-panel renderers)
3. Complete Phase 3: User Story 1 (Figure 2 — proof of concept)
4. **STOP and VALIDATE**: Figure 2 renders all 3 events with correct attractor/metrics/comparison panels
5. This single figure is sufficient for a preliminary group meeting presentation

### Incremental Delivery

1. Setup + Foundational → Styling infrastructure ready
2. Add US1 (Figure 2) → Core evidence figure → Can present at group meeting
3. Add US2 (Figure 1) → Method explanation → Can present to non-specialists
4. Add US3 (Figure 3) → Scientific argument → Can defend method at committee
5. Add US4 (Figure 4) → Geographic framing → Poster/talk ready
6. Add US5 (Narrative) → Written argument → Dissertation chapter skeleton complete

---

## Notes

- [P] tasks = different files or independent functions, no dependencies
- [Story] label maps task to specific user story for traceability
- All figure functions go in src/viz.py; notebook only orchestrates calls
- Existing viz.py functions are NOT modified — only new functions added (backward compatibility)
- Notebook cells are added sequentially but the underlying viz functions can be developed in parallel
- The narrative (US5) must come last since it references all 4 figures with computed metrics
