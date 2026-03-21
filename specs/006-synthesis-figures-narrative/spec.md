# Feature Specification: Synthesis Figures and Narrative

**Feature Branch**: `006-synthesis-figures-narrative`
**Created**: 2026-03-02
**Status**: Draft
**Input**: User description: "Produce 3-4 publication-quality composite figures and a concise written narrative constituting a complete proof-of-concept demonstration for the whiplash detection method."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Generate Proof-of-Concept Figure (Priority: P1)

A researcher runs the synthesis notebook and produces Figure 2 ("Proof of Concept") — a multi-panel composite figure showing all three case study events side-by-side, each with its 3D attractor, time series metrics, and method comparison. This single figure tells the full story: every event, every method, one figure.

**Why this priority**: This is the most important deliverable — the figure that demonstrates the method works across all events and compares it against conventional approaches. It anchors every presentation and is the core evidence for the dissertation chapter.

**Independent Test**: Can be fully tested by running the notebook cell that generates Figure 2 and verifying it produces a correctly-laid-out multi-panel figure with one row per event and three columns (attractor, time series, method comparison), saved as both PNG and PDF.

**Acceptance Scenarios**:

1. **Given** pre-computed velocity fields and benchmark results exist for all three events, **When** the user runs the Figure 2 generation cell, **Then** a composite figure is produced with 3 rows × 3 columns, each panel correctly populated with event-specific data.
2. **Given** the figure is generated, **When** the user inspects the output, **Then** the event trajectories are highlighted in red on the attractor, normal years in blue, background years in gray, and the method comparison column shows detection timing for velocity, SPI, and percentile methods.
3. **Given** the figure is generated, **When** saved to disk, **Then** both PNG (300 dpi) and PDF (vector) versions exist in the figures directory.

---

### User Story 2 - Generate Conceptual Framework Figure (Priority: P1)

A researcher produces Figure 1 ("Conceptual Framework") — a schematic figure that explains the whiplash detection method to a non-specialist audience. This figure is understandable without reading any text and serves as the method explanation for talks, posters, and the dissertation.

**Why this priority**: This figure is essential for communication — without it, the method is opaque to anyone outside the immediate research group. It must be produced alongside the proof-of-concept figure for any presentation.

**Independent Test**: Can be fully tested by running the Figure 1 cell and verifying it produces a 3-panel figure with (a) an annotated soil moisture time series, (b) a 3D attractor with velocity annotations, and (c) the velocity anomaly concept with whiplash metric inset.

**Acceptance Scenarios**:

1. **Given** pre-computed data for at least one event, **When** the user runs the Figure 1 cell, **Then** a 3-panel figure is produced with panels labeled (a), (b), (c).
2. **Given** the figure is generated, **When** a non-specialist views it, **Then** the panels show: (a) a soil moisture time series with "normal onset" and "whiplash event" annotated, (b) the same data as a 3D attractor colored by season with velocity arrows, and (c) the velocity anomaly decomposition with a whiplash metric inset.

---

### User Story 3 - Generate Seasonal Discrimination Figure (Priority: P2)

A researcher produces Figure 3 ("Seasonal Discrimination") — the figure that proves the velocity method outperforms conventional approaches by showing it does not false-alarm on normal seasonal transitions. This is the scientific argument in one glance.

**Why this priority**: This is the "killer figure" that differentiates the method. However, it depends on identifying the single best event for contrast, making it slightly less urgent than Figures 1 and 2.

**Independent Test**: Can be tested by running the Figure 3 cell and verifying it shows 10+ years of the whiplash metric alongside a conventional index, with annotations distinguishing normal onsets from the actual compound event.

**Acceptance Scenarios**:

1. **Given** the full time series of whiplash metric and SPI exist for the selected event, **When** the figure is generated, **Then** it shows two vertically-stacked panels covering 10+ years.
2. **Given** the figure is generated, **When** inspected, **Then** normal wet season onsets are visible as spikes in the conventional metric but absent from the velocity metric, and the compound event spike appears in both, with arrows annotating each case.

---

### User Story 4 - Generate Geographic Context Figure (Priority: P2)

A researcher produces Figure 4 ("Geographic Context and Scalability") — a map of Sub-Saharan Africa showing the MVP event regions, major agro-ecological zones, and cropland extent, framing the proof of concept within the larger dissertation scope.

**Why this priority**: Important for framing and context but does not demonstrate the method's technical merit. Needed for committee presentations and the dissertation chapter but not for the core scientific argument.

**Independent Test**: Can be tested by running the Figure 4 cell and verifying it produces a map with three labeled event regions on a Sub-Saharan Africa basemap.

**Acceptance Scenarios**:

1. **Given** event region boundaries from the catalog, **When** the figure is generated, **Then** all three event regions appear as colored boxes on a basemap of Sub-Saharan Africa.
2. **Given** the figure is generated, **When** inspected, **Then** the Cartopy basemap provides geographic context (coastlines, borders, land shading), and text annotations indicate the scope of a full-scale analysis.

---

### User Story 5 - Produce Narrative Technical Memo (Priority: P2)

A researcher runs the synthesis notebook and produces a markdown document (~2,500-3,500 words) that walks through the complete argument: problem statement, framework description, results for each event, comparison with conventional methods, and implications for the dissertation.

**Why this priority**: The narrative ties the figures together into a coherent argument. Without it, the figures lack the written context needed for a committee meeting or conference abstract. It is slightly less urgent than the figures themselves.

**Independent Test**: Can be tested by verifying the exported markdown file contains all five sections, is within the target word count, references all four figures, and reads as a coherent technical memo.

**Acceptance Scenarios**:

1. **Given** all figures have been generated, **When** the narrative cell is executed, **Then** a markdown file is exported containing sections for problem statement, framework, results (per event), comparison, and implications.
2. **Given** the narrative is exported, **When** word count is checked, **Then** it falls within the 2,500-3,500 word range.
3. **Given** the narrative is exported, **When** reviewed, **Then** it references all four composite figures and provides a self-contained technical argument suitable for a group or committee meeting.

---

### User Story 6 - Consistent Visual Styling Across All Figures (Priority: P1)

All four composite figures share a unified visual language: the same colorblind-safe palette, the same font sizes, the same line weights, and the same panel labeling convention. The styling functions are parameterized so they can be reused for additional regions without modification.

**Why this priority**: Without consistent styling, the figures look like they come from four different projects. Styling coherence is essential for publication quality and credibility in any presentation context.

**Independent Test**: Can be tested by visually comparing the four figures and verifying they use identical colors for the same data categories (drought=warm, flood=cool, whiplash=red, normal=gray), consistent font sizes, and (a)/(b)/(c) panel labels.

**Acceptance Scenarios**:

1. **Given** all four figures are generated, **When** compared side-by-side, **Then** they use the same color palette (colorblind-safe), font family (sans-serif), font sizes (8-10pt labels, 12pt panel titles), and panel labeling convention.
2. **Given** the styling configuration, **When** a new event region is added, **Then** the same figure functions produce correctly styled outputs without any code changes to the styling logic.

---

### Edge Cases

- What happens when a velocity field file is missing for one event? The notebook should report a clear error indicating which event data is missing and continue generating figures for available events.
- What happens when the whiplash metric shows no seasonal discrimination for any event? The seasonal discrimination figure should still be generated with the best available contrast, and the narrative should honestly describe the finding.
- What happens when the conceptual framework schematic data (synthetic or real) produces visual artifacts in 3D rendering? Fallback to a pre-selected "clean" event with known good rendering properties.
- How does the system handle events with different time spans when laid out in the same multi-panel figure? Time axes should be independently scaled per row, with consistent formatting.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST produce a 3-panel conceptual framework figure (Figure 1) with annotated soil moisture time series, 3D attractor with velocity arrows, and velocity anomaly decomposition — all from a single event's pre-computed data.
- **FR-002**: System MUST produce a multi-panel proof-of-concept figure (Figure 2) with one row per event (3 rows) and three columns: 3D attractor, time series metrics, and method comparison bars.
- **FR-003**: System MUST produce a seasonal discrimination figure (Figure 3) showing 10+ years of the whiplash metric and a conventional index, with annotations distinguishing normal onsets from compound events.
- **FR-004**: System MUST produce a geographic context figure (Figure 4) showing event regions as labeled boxes on a Cartopy Sub-Saharan Africa basemap. No external land cover datasets required.
- **FR-005**: System MUST produce a narrative technical memo as a markdown file containing five sections: problem statement, framework, results, comparison, and implications — totaling 2,500-3,500 words.
- **FR-006**: All figures MUST be saved in both PNG (300 dpi) and PDF (vector) formats.
- **FR-007**: All figures MUST use a consistent colorblind-safe color palette with drought in warm tones, flood in cool tones, whiplash events in red, and normal periods in gray.
- **FR-008**: All figure panels MUST use (a), (b), (c) bold labels in the top-left corner, sans-serif fonts (8-10pt labels, 12pt panel titles), and no grid lines (or very faint if needed).
- **FR-009**: Figure generation functions MUST be parameterized to accept any region's data, enabling reuse when scaling beyond the three MVP events.
- **FR-010**: The synthesis notebook MUST load all required data from pre-computed outputs of notebooks 02-05, with no re-computation of velocity fields, embedding calibrations, or benchmark indices.
- **FR-011**: System MUST select the single best event for the seasonal discrimination figure based on the greatest contrast between the velocity metric and conventional indices on normal seasonal transitions.
- **FR-012**: The narrative document MUST reference all four composite figures and describe findings for each of the three case study events.

### Key Entities

- **Composite Figure**: A multi-panel publication-quality figure assembled from pre-computed data, consisting of coordinated sub-panels sharing a consistent visual style. Four composite figures total (conceptual framework, proof of concept, seasonal discrimination, geographic context).
- **Velocity Field**: Pre-computed dataset per event containing speed_ratio, whiplash_index, direction_anomaly, and quality flags at dekadal resolution (620 timesteps per region).
- **Benchmark Results**: Pre-computed SPI, SPEI, and percentile-threshold detection outputs from the conventional comparison module, including hit rates, false alarm rates, and detection lead times.
- **Event Record**: Metadata from the event catalog (config/events.yaml) defining region boundaries, drought/flood periods, climate drivers, and comparison years for each of the three case study events.
- **Narrative Memo**: A structured markdown document (~2,500-3,500 words) presenting the scientific argument in five sections, suitable for a committee meeting or conference abstract skeleton.

## Clarifications

### Session 2026-03-02

- Q: Should Figure 4 geographic layers use downloaded satellite data (MODIS/GFSAD) or schematic polygons? → A: Use Cartopy built-in basemap only — no external land cover data downloads. Event regions as labeled boxes on the basemap.

## Assumptions

- All three event regions have complete pre-computed outputs: dekadal soil moisture, embedding calibrations, velocity fields, and benchmark comparison results from notebooks 02-05.
- The existing `src/viz.py` functions provide building blocks (e.g., `plot_attractor_3d`, `plot_money_figure`, `plot_method_comparison_dashboard`) that the synthesis figures compose into larger layouts.
- The Okabe-Ito colorblind-safe palette will be used as the default color scheme unless a project-specific palette is already established.
- Figure 4 uses only Cartopy's built-in Natural Earth basemap features (coastlines, borders, land shading). No external satellite-derived land cover or cropland datasets are required.
- The narrative is a technical memo for internal and committee use, not a polished journal manuscript — informal but rigorous tone.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: All four composite figures are generated without errors from a single notebook run, with each figure saved as both PNG and PDF.
- **SC-002**: The proof-of-concept figure (Figure 2) displays all three events in a single figure with correctly populated attractor, time series, and method comparison panels.
- **SC-003**: The seasonal discrimination figure (Figure 3) demonstrates at least one normal wet season onset that triggers a false alarm in the conventional metric but not in the velocity metric.
- **SC-004**: The narrative document contains all five required sections and falls within the 2,500-3,500 word target range.
- **SC-005**: A non-specialist can identify the method's key steps from the conceptual framework figure (Figure 1) without reading any accompanying text.
- **SC-006**: All four figures pass a colorblind-safety check — no information is conveyed solely through red-green contrast.
- **SC-007**: Figure generation functions accept region configuration as a parameter, enabling production of the same figure types for any new event without code changes to the plotting logic.
- **SC-008**: The complete notebook execution (data loading through figure export and narrative generation) completes in under 5 minutes on a standard laptop, since all data is pre-computed.
