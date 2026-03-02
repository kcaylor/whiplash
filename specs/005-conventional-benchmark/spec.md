# Feature Specification: Conventional Index Benchmarking

**Feature Branch**: `005-conventional-benchmark`
**Created**: 2026-02-27
**Status**: Draft
**Input**: User description: "Compute SPI and SPEI at 1-month and 3-month accumulations for all event regions, and produce direct side-by-side comparisons with the velocity anomaly whiplash metric to demonstrate where the EDM approach outperforms conventional threshold-based detection."

## Clarifications

### Session 2026-02-27

- Q: What precipitation temporal resolution should we use for SPI/SPEI computation? → A: Use existing CHIRPS monthly data and compute SPI/SPEI at 1-month, 3-month, and 6-month accumulation scales (traditional approach), leveraging the existing download infrastructure. The comparison with dekadal velocity metrics is qualitative (event detection), not sample-exact.
- Q: How should SPI/SPEI fitting be implemented? → A: Implement directly using scipy.stats (gamma CDF for SPI, log-logistic CDF for SPEI), no new dependencies. Approximately 50 lines of code with full control over zero-inflation handling.
- Q: How should PET for SPEI be obtained? → A: Use GLDAS pre-computed PotEvap_tavg variable directly. One additional variable download, physically consistent with the soil moisture data, no PET estimation code needed.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Compute Conventional Drought/Flood Indices (Priority: P1)

As a researcher, I want to compute Standardized Precipitation Index (SPI) and Standardized Precipitation-Evapotranspiration Index (SPEI) at 1-month, 3-month, and 6-month accumulation windows for all event regions, and apply percentile-based soil moisture thresholds to detect drought and flood conditions, so that I have a complete set of conventional benchmarks for comparison.

SPI and SPEI are the standard tools for drought monitoring. Percentile-based soil moisture thresholds (drought < 10th percentile, flood > 90th percentile) are the conventional approach for compound event detection. SPI/SPEI are computed at monthly resolution (the traditional scale) using existing CHIRPS monthly precipitation, while the percentile thresholds and velocity metric operate at dekadal resolution. The comparison is qualitative — detecting the same events — not sample-exact.

**Why this priority**: Without the conventional indices computed, no comparison is possible. This is the data prerequisite for all downstream analysis. It also satisfies Constitution Principle V which mandates side-by-side comparison with SPI and SPEI.

**Independent Test**: Can be tested by computing SPI, SPEI, and percentile thresholds for one region and verifying: (a) SPI/SPEI values follow standard distributional properties (mean ≈ 0, std ≈ 1 over the calibration period), (b) percentile thresholds correctly identify known dry and wet periods, (c) outputs are time-aligned with existing dekadal soil moisture data.

**Acceptance Scenarios**:

1. **Given** CHIRPS monthly precipitation data for a region spanning the full analysis period, **When** SPI is computed at accumulation windows of 1, 3, and 6 months, **Then** the system produces a monthly time series of standardized values where SPI < -1 indicates drought conditions and SPI > 1 indicates wet conditions.

2. **Given** CHIRPS monthly precipitation and GLDAS monthly potential evapotranspiration data for a region, **When** SPEI is computed at the same accumulation windows, **Then** the system produces values comparable in interpretation to SPI but incorporating evaporative demand.

3. **Given** dekadal soil moisture data for a region spanning the full analysis period, **When** percentile-based thresholds are applied, **Then** the system flags timesteps below the 10th percentile as drought and above the 90th percentile as flood, and identifies drought-to-flood transitions occurring within a configurable window (default: 6 dekads).

4. **Given** a region where CHIRPS or PET data are unavailable or incomplete, **When** index computation is attempted, **Then** the system reports missing data coverage and skips that index gracefully without failing the entire pipeline.

---

### User Story 2 — Compare Detection Performance Across Methods (Priority: P1)

As a researcher, I want to systematically compare the detection performance of the velocity anomaly whiplash metric against SPI, SPEI, and percentile-based thresholds for all documented compound events, computing hit rates, false alarm rates, lead times, and seasonal false positive rates, so that I can quantify where the EDM approach adds value.

This is the core analytical contribution. For each event and each method, the comparison framework answers: does it detect the event? How many false alarms does it produce? Does it fire during normal seasonal transitions? How early does it signal relative to documented agricultural impact?

**Why this priority**: Equal priority to US1 because the comparison framework is the scientific purpose of this feature. The velocity anomaly's value proposition rests entirely on this comparison.

**Independent Test**: Can be tested by running the comparison framework for one event across all methods and verifying: (a) the hit/miss determination is correct relative to the documented reversal window, (b) false alarm counts are plausible, (c) lead time is computed correctly relative to the documented impact date.

**Acceptance Scenarios**:

1. **Given** computed indices (SPI, SPEI, percentile thresholds, velocity whiplash) and a documented compound event with a reversal window, **When** detection is evaluated, **Then** the system determines for each method whether it flags an event within the reversal window (hit) or not (miss).

2. **Given** the full time series of detections for each method, **When** false alarms are counted, **Then** the system counts how many times each method flags an event outside any documented compound event window, with special attention to normal wet season onsets.

3. **Given** methods that flag events at specific timesteps and documented agricultural impact dates, **When** lead time is computed, **Then** the system reports the number of dekads between the method's first detection and the documented impact, where positive values indicate early warning.

4. **Given** a region with a strong unimodal rainy season and multiple normal years, **When** seasonal false positive rates are computed, **Then** the system specifically tallies how often each method flags normal wet season onset as a compound event transition.

---

### User Story 3 — Generate Benchmark Comparison Figures (Priority: P2)

As a researcher, I want to generate three types of comparison figures — the "Method Comparison Dashboard" (five-panel time series), the "Seasonal False Positive Figure" (multi-year discrimination test), and the "Detection Summary" (heatmap table) — so that I can visually communicate where the velocity approach outperforms and complements conventional methods.

These figures are the publication-quality visual arguments for the method's contribution. The Method Comparison Dashboard shows agreement and disagreement between methods at each timestep. The Seasonal False Positive Figure demonstrates the key advantage: the velocity approach discriminates anomalous transitions from normal seasonal onsets. The Detection Summary provides the compact heatmap for the overall comparison.

**Why this priority**: While essential for the final proof-of-concept, these figures depend on US1 and US2 being complete. The underlying computation and comparison must work before generating publication figures.

**Independent Test**: Can be tested by generating all three figure types for one event and verifying: (a) the Dashboard has 5 correctly labeled rows with correct shading, (b) the Seasonal False Positive Figure shows multiple years with method-specific markers, (c) the Detection Summary heatmap has one cell per event-method combination with correct coloring.

**Acceptance Scenarios**:

1. **Given** all computed indices and the velocity whiplash metric for an event region, **When** the Method Comparison Dashboard is generated, **Then** it contains five vertically-stacked panels sharing an x-axis: (Row 1) raw soil moisture with event shading, (Row 2) SPI-3 with drought/wet shading, (Row 3) SM percentile with 10th/90th shading, (Row 4) whiplash index with 2σ shading, (Row 5) binary detection bars per method.

2. **Given** a representative region with 3–5 years of data including one compound event and several normal years, **When** the Seasonal False Positive Figure is generated, **Then** it marks every timestep where each method flags a rapid transition, showing that the percentile method flags every normal onset while the velocity approach discriminates.

3. **Given** detection results for all events and all methods, **When** the Detection Summary is generated, **Then** it displays a heatmap with events as rows and methods as columns, cells colored by detected/missed and early/late/on-time, providing a compact visual summary.

---

### User Story 4 — Produce Benchmark Comparison Notebook (Priority: P3)

As a researcher, I want a complete analysis notebook that computes all conventional indices, runs the comparison framework, generates all figures, and presents a narrative discussion of where the velocity approach adds value and where conventional methods perform equally well, so that I have a self-contained proof-of-concept document.

This notebook (05_benchmark_comparison) is the culminating analytical deliverable that ties together the conventional indices, the velocity metric, and the comparison framework into a coherent scientific narrative.

**Why this priority**: This is the integration step that assembles all components from US1–US3 into a complete workflow. It adds no new computation but provides the narrative context and honest assessment of method strengths and limitations.

**Independent Test**: Can be tested by running the full notebook and verifying: (a) all conventional indices are computed for all 3 regions, (b) all 3 figure types are generated for each event, (c) the comparison table is complete, and (d) the discussion addresses both strengths and limitations.

**Acceptance Scenarios**:

1. **Given** a complete notebook execution environment with all prerequisite data and computed velocity fields, **When** the notebook is run end-to-end, **Then** it produces conventional indices for all regions, generates all comparison figures, and saves figures to standard output directories.

2. **Given** the comparison results, **When** the narrative discussion is presented, **Then** it explicitly addresses: what the velocity approach adds (reduced false positives, better event timing, events other methods miss), and where conventional methods perform equally well (e.g., clear drought-only events).

---

### Edge Cases

- **Insufficient precipitation data**: Some regions may have incomplete CHIRPS coverage at the edges of the time period. The system must report coverage gaps and compute indices only over periods with complete data, rather than producing unreliable values from short records.
- **Zero precipitation months**: In arid regions, months with zero precipitation are common and can cause fitting issues with the gamma distribution used for SPI. The system must handle zero-inflated distributions appropriately (standard practice: separate the probability of zero from the continuous distribution).
- **PET data unavailability**: If GLDAS PotEvap_tavg data cannot be obtained for a region, the system must fall back to computing SPI only (without SPEI) and note this limitation, rather than failing entirely.
- **No false positives from velocity method**: If the velocity method produces zero false positives, the comparison is still valid — the seasonal false positive rate is simply 0, which is reported as a strength.
- **Velocity method misses a known event**: If the velocity metric fails to detect an event that conventional methods catch, this must be honestly reported with diagnostic context, not suppressed. The goal is a fair comparison, not advocacy.
- **Transition window sensitivity**: The percentile-based compound event detection depends on the transition window parameter (N dekads). Results must be reported for multiple window sizes (3, 6, 9 dekads) to show sensitivity, not cherry-picked for the most favorable result.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST compute SPI from CHIRPS monthly precipitation at accumulation windows of 1, 3, and 6 months for all catalog regions, using gamma distribution fitting with appropriate handling of zero-precipitation months.
- **FR-002**: System MUST compute SPEI from CHIRPS monthly precipitation and GLDAS monthly PET data at accumulation windows of 1, 3, and 6 months for all catalog regions, using log-logistic distribution fitting.
- **FR-003**: System MUST compute percentile-based soil moisture thresholds (drought < 10th percentile, flood > 90th percentile) from the full dekadal soil moisture record for each region.
- **FR-004**: System MUST identify compound event transitions as drought-to-flood sequences within a configurable window (default 6 dekads), testing at least 3 window sizes (3, 6, 9 dekads).
- **FR-005**: System MUST compute detection performance metrics for each method against each documented event: hit/miss within the reversal window, false alarm count outside event windows, lead time relative to documented agricultural impact, and seasonal false positive rate during normal wet season onsets.
- **FR-006**: System MUST include the velocity anomaly whiplash metric (from feature 004) as one of the compared methods, using its 2σ exceedance as the detection criterion.
- **FR-007**: System MUST generate a Method Comparison Dashboard figure (5-panel) for each event showing: raw SM, SPI-3, SM percentile, whiplash index, and binary detection comparison.
- **FR-008**: System MUST generate a Seasonal False Positive Figure for at least one representative region showing 3–5 years of data with per-method transition flagging.
- **FR-009**: System MUST generate a Detection Summary heatmap showing events (rows) × methods (columns) with cells colored by detection outcome and timing.
- **FR-010**: System MUST produce a comparison DataFrame with one row per event-method combination containing all performance metrics.
- **FR-011**: System MUST handle missing or incomplete precipitation/PET data gracefully, computing available indices and reporting which indices could not be computed for which regions.
- **FR-012**: System MUST acquire CHIRPS monthly precipitation data for all event regions, spatially averaged over the same bounding boxes used for soil moisture data, using the existing download infrastructure.
- **FR-013**: System MUST acquire monthly PET data for SPEI computation from the GLDAS 2.1 pre-computed PotEvap_tavg variable for all event regions, spatially averaged over the same bounding boxes.

### Key Entities

- **ConventionalIndex**: A time series of standardized drought/flood index values (SPI or SPEI) at a specific accumulation period for a region. Attributes: region ID, index type (SPI/SPEI), accumulation period, time-aligned values.
- **PercentileThreshold**: Per-timestep soil moisture classification (drought/normal/flood) based on empirical percentile thresholds for a region. Attributes: region ID, drought percentile, flood percentile, per-timestep classification.
- **CompoundTransition**: A detected drought-to-flood transition event from any method. Attributes: method name, start time, end time, peak severity, transition window used.
- **DetectionComparison**: Per-event, per-method detection performance record. Attributes: event ID, method name, hit/miss, false alarm count, lead time (dekads), seasonal false positive count, diagnostic notes.

### Assumptions

- CHIRPS v3.0 monthly precipitation data is available for all catalog regions and time periods via the existing `download_chirps_monthly()` function in `data_utils.py`.
- GLDAS 2.1 provides a pre-computed PotEvap_tavg variable that can be downloaded and spatially averaged over the same region bounding boxes using the existing data acquisition pipeline.
- The velocity anomaly whiplash metric has been computed and persisted for all regions (feature 004 prerequisite).
- The event catalog (feature 002) provides documented drought/flood periods and normal comparison years for defining reversal windows and computing false alarm rates.
- SPI/SPEI fitting requires a minimum calibration period of ~30 years for stable gamma/log-logistic parameters; the CHIRPS record (1981–present) provides ~44 years, which is sufficient.
- SPI/SPEI are computed at standard monthly accumulation scales using scipy.stats gamma (SPI) and log-logistic (SPEI) distribution fitting. No new dependencies are required.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: SPI and SPEI are computed for all 3 catalog regions at all 3 accumulation windows (1, 3, 6 months), producing valid values at ≥95% of monthly timesteps per region.
- **SC-002**: The detection comparison table is complete with one row per event-method combination (3 events × 4 methods = 12 rows minimum) and all performance metric columns populated.
- **SC-003**: The velocity anomaly method produces fewer seasonal false positives than the percentile-based threshold method for at least 2 of the 3 catalog regions.
- **SC-004**: The Method Comparison Dashboard, Seasonal False Positive Figure, and Detection Summary figures are generated for all events, with each figure clearly showing method agreement and disagreement.
- **SC-005**: The comparison narrative explicitly addresses both strengths (where velocity approach adds value) and limitations (where conventional methods perform equally well or better), demonstrating scientific honesty.
- **SC-006**: All conventional index computations complete within 10 minutes per region on a standard workstation.
- **SC-007**: The comparison framework correctly identifies at least 2 of the 3 documented events as hits for the velocity method (consistent with feature 004 SC-003).
