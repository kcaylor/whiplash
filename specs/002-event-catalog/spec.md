# Feature Specification: Event Catalog and Historical Documentation

**Feature Branch**: `002-event-catalog`
**Created**: 2026-02-26
**Status**: Draft
**Input**: User description: "Identify, document, and configure 3-5 well-documented compound drought-to-flood events in Sub-Saharan Africa where the hydrometeorological sequence is well-established in the literature, agricultural damage is documented, and the event is geographically and temporally bounded enough to serve as a clear test case."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Validate Velocity Metric Against Known Events (Priority: P1)

As a researcher developing a soil moisture velocity anomaly metric, I need a catalog of well-documented compound drought-to-flood events so that I can validate whether my metric correctly activates (shows anomalous velocity) during periods when ground truth confirms a rapid hydrometeorological transition occurred.

**Why this priority**: This is the core purpose of the feature. The entire MVP depends on demonstrating that the velocity anomaly metric "lights up" for known compound events. Without validated positive controls, the method has no credibility.

**Independent Test**: Can be fully tested by running the velocity metric calculation on one event's time series and comparing the peak anomaly dates against documented drought/flood transition dates from literature.

**Acceptance Scenarios**:

1. **Given** an event entry in the catalog with documented transition dates, **When** a researcher loads the event configuration, **Then** they can extract geographic bounds (lat/lon box), drought period dates, flood period dates, and transition window dates in a machine-readable format.
2. **Given** an event with literature references, **When** a researcher reviews the event documentation, **Then** they can trace each date boundary back to a specific peer-reviewed paper, FEWS NET report, or EM-DAT record.
3. **Given** the precipitation time series for an event region, **When** compared to the documented drought and flood periods, **Then** the CHIRPS anomaly pattern visually confirms the dry-to-wet transition described in the literature.

---

### User Story 2 - Verify Metric Stays Quiet During Normal Periods (Priority: P2)

As a researcher, I need negative control periods (normal seasonal transitions without compound events) for the same regions so that I can verify my velocity metric does NOT show anomalous values when conditions are normal.

**Why this priority**: Positive controls alone are insufficient. A metric that always shows high values provides no useful signal. Negative controls prove the metric has discriminating power.

**Independent Test**: Can be tested by running the velocity metric on a negative control year for any event region and confirming the output remains within normal bounds (no anomalous spikes).

**Acceptance Scenarios**:

1. **Given** an event entry with a normal_comparison_year specified, **When** a researcher loads that year's data for the same region, **Then** the configuration provides identical geographic bounds but a different temporal window covering typical seasonal progression.
2. **Given** a negative control year, **When** checked against FEWS NET and EM-DAT records, **Then** no drought or flood disasters are documented for that region and year.

---

### User Story 3 - Review Event Narratives for Publication (Priority: P3)

As a researcher preparing a manuscript, I need concise literature-backed narratives for each event so that I can include a well-documented case study section in a paper without re-doing the literature search.

**Why this priority**: Publication-ready documentation saves significant time and ensures scientific rigor. However, this is lower priority than the core validation capability.

**Independent Test**: Can be tested by reading the event narrative in the notebook and verifying it contains 2-3 paragraphs with inline citations that could be directly adapted for a methods/study area section of a paper.

**Acceptance Scenarios**:

1. **Given** an event in the catalog, **When** a researcher opens the event catalog notebook, **Then** they find a narrative of 2-3 paragraphs describing the hydrometeorological sequence, climate drivers, and agricultural impacts with literature citations.
2. **Given** an event narrative, **When** reviewed by a domain expert, **Then** the chronology and causal chain (drought → transition → flood → agricultural damage) are scientifically accurate per cited sources.

---

### User Story 4 - Visualize Event Regions and Temporal Patterns (Priority: P3)

As a researcher or stakeholder, I need maps and time series visualizations for each event so that I can quickly understand the geographic extent and temporal evolution of each case study.

**Why this priority**: Visualizations support communication and verification but are not strictly required for metric validation.

**Independent Test**: Can be tested by opening the notebook and confirming each event has a map showing the study region and a precipitation anomaly time series plot.

**Acceptance Scenarios**:

1. **Given** an event region, **When** displayed on a map, **Then** the bounding box is shown overlaid on a basemap with country boundaries and major agricultural zones identifiable.
2. **Given** an event's temporal bounds, **When** CHIRPS precipitation anomaly is plotted, **Then** the drought period shows negative anomalies, the transition period shows the shift, and the flood period shows positive anomalies.

---

### Edge Cases

- What happens when literature sources disagree on exact event dates? The catalog should document the range of reported dates and select bounds that encompass the consensus period, noting discrepancies in the references section.
- What happens when a candidate event lacks sufficient documentation for agricultural impacts? The event should be excluded from the catalog rather than included with incomplete data. Quality over quantity.
- What happens when CHIRPS data is unavailable for a historical period? Events must be constrained to the CHIRPS coverage period (1981-present). Earlier events cannot be included.
- What happens when a "normal" comparison year has minor localized events? The normal year need not be perfectly event-free but should have no regional-scale drought or flood disasters in the specific study area.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The catalog MUST contain at least 3 and no more than 5 well-documented compound drought-to-flood events in Sub-Saharan Africa.
- **FR-002**: Each event MUST have documented hydrometeorological sequence confirmed by at least one peer-reviewed publication or official agency report (FEWS NET, FAO GIEWS, or equivalent).
- **FR-003**: Each event MUST have documented agricultural damage (crop failure, yield loss, or food security deterioration) from a credible source.
- **FR-004**: Each event entry MUST include geographic bounds as a latitude/longitude bounding box (approximately 2° × 2° to 4° × 4° centered on the most affected agricultural area).
- **FR-005**: Each event entry MUST include temporal bounds: drought_period (start, end), flood_period (start, end), and transition_window (start, end) dates.
- **FR-006**: Each event entry MUST include peak drought date and peak flood date based on literature or inferred from data.
- **FR-007**: Each event entry MUST list climate drivers (ENSO phase, IOD, MJO, or other relevant modes of variability).
- **FR-008**: Each event entry MUST include at least 2 literature references with full citation information.
- **FR-009**: Each event entry MUST include a narrative description of agricultural impact including affected crops and food security classification (IPC phase) where available.
- **FR-010**: Each event MUST have a designated normal_comparison_year for the same region where no compound event is documented.
- **FR-011**: The catalog MUST include at least 2 negative control periods total across all events.
- **FR-012**: Event configurations MUST be stored in a structured YAML format that can be programmatically loaded.
- **FR-013**: An accompanying notebook MUST present each event with a 2-3 paragraph literature-sourced narrative.
- **FR-014**: The notebook MUST display a map of each event region showing the bounding box on a basemap.
- **FR-015**: The notebook MUST plot CHIRPS precipitation anomaly time series for each event period and its normal comparison year.

### Key Entities

- **Event**: A documented compound drought-to-flood (or flood-to-drought) episode. Key attributes: name, region bounds, temporal periods, climate drivers, references, agricultural impact narrative, normal comparison year.
- **Region**: A geographic bounding box defined by lat_min, lat_max, lon_min, lon_max encompassing the primary area affected by the event.
- **Temporal Period**: A date range (start_date, end_date) representing a phase of the event: drought_period, flood_period, or transition_window.
- **Reference**: A literature citation with sufficient detail for traceability (author, year, publication, title or report identifier).
- **Normal Comparison Period**: A year in the same region with typical seasonal progression and no documented compound event, serving as a negative control.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The catalog contains 3-5 events, each with complete metadata (all required fields populated with non-placeholder values).
- **SC-002**: 100% of events have at least 2 traceable literature references that can be retrieved and verified.
- **SC-003**: 100% of events have CHIRPS precipitation data coverage for both the event period and normal comparison year.
- **SC-004**: 100% of documented drought periods show negative precipitation anomalies when CHIRPS data is analyzed, confirming literature-reported drought conditions.
- **SC-005**: 100% of documented flood periods show positive precipitation anomalies when CHIRPS data is analyzed, confirming literature-reported wet conditions.
- **SC-006**: At least 2 negative control periods are included and show no documented drought/flood disasters in EM-DAT or FEWS NET records.
- **SC-007**: The event catalog notebook renders completely without errors and displays all required visualizations (maps and time series).
- **SC-008**: Each event narrative accurately reflects the cited sources (no factual errors when cross-referenced with original literature).

## Assumptions

- CHIRPS precipitation data is available at sufficient spatial and temporal resolution for all candidate events (1981-present coverage assumed).
- The existing whiplash project infrastructure includes or will include CHIRPS data access capabilities (consistent with the GLDAS dekadal pipeline patterns).
- Peer-reviewed literature and agency reports are accessible for the candidate events (East Africa 2010-2011, Southern Africa 2015-2017, Sahel, East Africa 2019-2020, West Africa flooding).
- Agricultural damage documentation exists for the selected events in sources like FAO GIEWS, IPC reports, EM-DAT, or peer-reviewed impact assessments.
- The 2° × 2° to 4° × 4° bounding box resolution is appropriate for capturing regional-scale compound events while remaining computationally tractable.

## Dependencies

- CHIRPS precipitation data access (for anomaly time series visualization).
- Mapping libraries compatible with the project stack (matplotlib, cartopy per CLAUDE.md).
- Literature access (FEWS NET archive, Google Scholar, EM-DAT database).

## Out of Scope

- Real-time event detection or forecasting.
- Events outside Sub-Saharan Africa.
- Events without documented agricultural impacts (urban/infrastructure-only events).
- Automated literature mining or natural language processing of source documents.
- Soil moisture data analysis (this feature focuses on precipitation-based confirmation; soil moisture analysis is a separate feature).
