# Feature Specification: Point-Scale Embedding Recovery

**Feature Branch**: `007-pointscale-embedding-recovery`  
**Created**: 2026-04-13  
**Status**: Draft  
**Input**: Rework the data pipeline to feed pyEDM finer-grained time series (individual GLDAS grid cells or small clusters) instead of regional averages, at pentadal or daily resolution, with minimal interpolation. Re-run embedding calibration to determine whether E>1 and nonlinearity emerge when spatial/temporal smoothing is reduced. Produce a diagnostic comparison across resolutions and spatial scales.

## Clarifications

### Session 2026-04-14

- Q: Where does the daily-resolution data come from? → A: Re-download GLDAS-2.1 3-hourly data for selected grid cells, then aggregate locally to daily/pentadal/dekadal.
- Q: How are the 5-10 representative grid cells chosen per region? → A: Stratified by climatology — span wet/dry gradient via long-term mean-SM terciles.
- Q: How should 3-hourly values be reduced to daily? → A: Daily mean of all 8 sub-daily values.
- Q: Should the diagnostic deliverable include an automated viability verdict? → A: No — produce structured evidence plus a written interpretation in a summary notebook/memo, but no automated PROCEED/PIVOT/ABANDON verdict.
- Q: How are 3x3 and 5x5 clusters positioned relative to the selected single cells? → A: Center each cluster on each selected single cell (nested comparison: same anchor, growing radius).

## Motivation

The current EDM pipeline produces embedding calibration results of E=1, tau=1, theta=0.0 with peak_rho > 0.995 across all three study regions. This indicates that regional-average dekadal soil moisture behaves as a 1-dimensional linear process — collapsing the attractor-based velocity anomaly framework to a simple rate-of-change detector. The likely cause is excessive smoothing: spatial averaging across large regions and dekadal temporal aggregation remove the dynamical complexity that EDM is designed to exploit. This feature investigates whether finer-grained data recovers meaningful attractor structure (E>1, confirmed nonlinearity).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run Embedding Calibration at Grid-Cell Scale (Priority: P1)

A researcher selects a single GLDAS grid cell within a study region and runs the embedding calibration pipeline on its soil moisture time series at the native 3-hourly (aggregated to daily) resolution. They examine the resulting E, tau, theta, and rho values to determine whether point-scale data yields higher-dimensional, nonlinear embeddings compared to regional averages.

**Why this priority**: This is the fundamental diagnostic — if point-scale daily data still yields E=1 linear, the entire EDM approach needs rethinking. Everything else depends on this answer.

**Independent Test**: Can be tested by running embedding calibration on a single grid cell time series and comparing the output (E, tau, theta, rho) against the existing regional-average results in `config/embedding_results.yaml`.

**Acceptance Scenarios**:

1. **Given** a GLDAS grid cell within the East Africa study region, **When** embedding calibration is run on its daily soil moisture time series, **Then** the pipeline produces valid E, tau, theta, and rho values without errors.
2. **Given** calibration results for a grid cell, **When** compared to the regional-average baseline (E=1, theta=0), **Then** the comparison is presented in a clear tabular or visual format showing whether dimensionality or nonlinearity increased.

---

### User Story 2 - Compare Embedding Parameters Across Temporal Resolutions (Priority: P1)

A researcher takes the same spatial location (grid cell or small cluster) and runs embedding calibration at multiple temporal resolutions — daily, pentadal (5-day), and dekadal (10-day) — to identify which resolution preserves sufficient dynamical complexity for attractor reconstruction.

**Why this priority**: Equally critical to Story 1 — temporal resolution is the other smoothing axis. Together, Stories 1 and 2 answer the core question of where attractor structure lives.

**Independent Test**: Can be tested by running calibration at three resolutions for one grid cell and producing a comparison table of (E, tau, theta, rho) by resolution.

**Acceptance Scenarios**:

1. **Given** a grid cell time series at daily, pentadal, and dekadal resolution, **When** embedding calibration is run at each resolution, **Then** results are produced for all three and presented side-by-side.
2. **Given** the multi-resolution comparison, **When** E or theta varies across resolutions, **Then** the resolution at which nonlinearity first emerges (if any) is clearly identified.

---

### User Story 3 - Compare Embedding Parameters Across Spatial Scales (Priority: P2)

A researcher runs embedding calibration across a gradient of spatial scales — individual grid cell, small cluster (3x3 cells), medium cluster (5x5), and the existing full regional average — at a fixed temporal resolution. This identifies how much spatial aggregation can be tolerated before attractor structure collapses.

**Why this priority**: Important for understanding the practical trade-off between spatial smoothing and dynamical complexity, but secondary to establishing that point-scale data works at all.

**Independent Test**: Can be tested by running calibration at four spatial scales for one region and one temporal resolution, producing a comparison of (E, tau, theta, rho) by scale.

**Acceptance Scenarios**:

1. **Given** soil moisture time series at four spatial scales within East Africa, **When** embedding calibration is run at each scale, **Then** results show a clear trend in E and/or theta as a function of spatial aggregation.
2. **Given** the spatial-scale comparison, **When** a transition from E>1 to E=1 occurs, **Then** the critical aggregation threshold is identified and reported.

---

### User Story 4 - Produce Diagnostic Summary Across All Scales (Priority: P2)

A researcher generates a comprehensive diagnostic figure and table summarizing embedding parameters (E, tau, theta, rho, nonlinearity_confirmed) across all combinations of spatial scale and temporal resolution tested. This serves as the key deliverable for deciding whether to proceed with the attractor-based methodology or pivot.

**Why this priority**: This is the synthesis step that turns individual calibration runs into an actionable decision. Depends on Stories 1-3 being complete.

**Independent Test**: Can be tested by verifying that the summary includes results from at least 3 temporal resolutions and 3 spatial scales, with clear visual indication of where E>1 and nonlinearity emerge.

**Acceptance Scenarios**:

1. **Given** completed calibration runs across multiple scales and resolutions, **When** the diagnostic summary is generated, **Then** it includes a heatmap or matrix showing E and theta as functions of spatial scale and temporal resolution.
2. **Given** the diagnostic summary, **When** reviewed by a researcher, **Then** they can identify the "sweet spot" (finest resolution that yields E>1 and nonlinearity) within 30 seconds of viewing.

---

### Edge Cases

- What happens when a grid cell has gaps or missing data at daily resolution? The pipeline should handle missing values gracefully (e.g., skip cells with >20% missing data, report which cells were excluded).
- What happens when the time series is too short for high-E embeddings at daily resolution? The pipeline should validate that series length is sufficient for the requested E range and warn if not.
- What happens when a small spatial cluster spans a land-water boundary? Cells over water or with no valid soil moisture data should be excluded from cluster averaging.
- What happens when nonlinearity is confirmed at fine scales but the signal is noisy? The pipeline should report confidence intervals or variability across grid cells, not just single-cell results.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The pipeline MUST extract soil moisture time series for individual GLDAS grid cells (0.25-degree resolution) within each study region's bounding box, by re-downloading GLDAS-2.1 raw 3-hourly data for the selected grid cells (not from existing dekadal cache).
- **FR-001a**: The pipeline MUST select grid cells via climatology-stratified sampling — compute long-term mean soil moisture for all valid cells in the region, partition cells into terciles (dry / mid / wet), and draw a balanced sample (e.g., 2-4 cells per tercile) such that the resulting 5-10 cells span the regional wet/dry gradient. Selection MUST be reproducible (e.g., fixed random seed within each tercile).
- **FR-002**: The pipeline MUST produce time series at daily, pentadal (5-day mean), and dekadal (10-day mean) temporal resolutions by aggregating the freshly downloaded 3-hourly source data. Daily values MUST be computed as the unweighted mean of all eight 3-hourly observations within each calendar day; pentadal and dekadal values MUST be unweighted means of the resulting daily series.
- **FR-003**: The pipeline MUST run the existing embedding calibration (E-sweep, tau-sweep, nonlinearity test) on each extracted time series without modification to the calibration algorithm itself.
- **FR-004**: The pipeline MUST support spatial clustering at configurable scales (single cell, 3x3, 5x5, full regional average) by area-weighted averaging. The 3x3 and 5x5 clusters MUST be centered on each selected single cell, producing a nested comparison in which single-cell, 3x3, and 5x5 results share the same anchor location and differ only in spatial averaging radius.
- **FR-005**: The pipeline MUST exclude grid cells with more than 20% missing values at a given temporal resolution and report which cells were excluded.
- **FR-006**: The pipeline MUST store calibration results (E, tau, theta, rho, nonlinearity_confirmed) for each spatial-scale / temporal-resolution combination in a structured format.
- **FR-007**: The pipeline MUST produce a diagnostic comparison (table and/or figure) of embedding parameters across all tested scales and resolutions.
- **FR-007a**: The pipeline MUST produce a written interpretation of the diagnostic results in a summary markdown/notebook document, including: (a) which scale/resolution combinations (if any) yielded E ≥ 2 with confirmed nonlinearity, (b) observed trends in E and theta as functions of spatial and temporal aggregation, and (c) the researcher's narrative assessment of methodological implications. The deliverable MUST NOT include an automated PROCEED/PIVOT/ABANDON verdict; the viability judgment is left to the researcher.
- **FR-008**: The pipeline MUST be runnable on all three existing study regions (East Africa 2010-2011, Southern Africa 2015-2017, East Africa 2019-2020).
- **FR-009**: The pipeline MUST report processing time per calibration run so the researcher can estimate feasibility of scaling to more grid cells.

### Key Entities

- **Grid Cell Time Series**: Soil moisture values for a single 0.25-degree GLDAS pixel at a given temporal resolution. Key attributes: lat, lon, temporal resolution, number of valid observations, percentage missing.
- **Spatial Cluster**: An area-weighted average of grid cells within a defined neighborhood (e.g., 3x3). Key attributes: center lat/lon, cluster size, number of valid cells included.
- **Calibration Result**: The output of embedding optimization for one time series. Key attributes: E, tau, theta, peak_rho, nonlinearity_confirmed, series length, processing time.
- **Diagnostic Comparison**: A structured collection of calibration results indexed by spatial scale and temporal resolution, for a given study region.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Embedding calibration completes successfully for at least 80% of grid cells within each study region at daily resolution (remaining cells excluded due to missing data or insufficient length).
- **SC-002**: The diagnostic comparison clearly shows whether optimal E increases beyond 1 at any tested spatial/temporal scale, with results presented for at least 3 temporal resolutions and 3 spatial scales per region.
- **SC-003**: The diagnostic comparison clearly shows whether nonlinearity (theta > 0 outperforming theta = 0) emerges at any tested scale, with the transition point (if any) identified.
- **SC-004**: A researcher can determine from the diagnostic output and accompanying written interpretation whether the attractor-based methodology is viable — i.e., whether there exists a practical scale combination yielding E >= 2 and confirmed nonlinearity. The deliverable supports this judgment but does not automate it.
- **SC-005**: The full diagnostic pipeline (all scales, all resolutions, all three regions) completes within a reasonable time frame for a research workflow (under 24 hours on a standard workstation).

## Assumptions

- GLDAS-2.1 3-hourly / 0.25-degree raw data is downloadable via the same earthaccess credentials and APIs used by the existing data acquisition pipeline; for the small number of selected grid cells (5-10 per region) over 2001-2024, download volume is modest.
- The existing `edm_core.optimize_embedding()` and `edm_core.smap_nonlinearity_test()` functions work correctly on time series of varying lengths and resolutions without modification.
- A climatology-stratified subset of 5-10 grid cells per region (sampled across long-term mean-SM terciles) is sufficient for the diagnostic comparison; exhaustive calibration of all cells is not required for this investigative feature.
- Daily resolution over the 2001-2024 GLDAS period yields approximately 8,400 observations per cell, which is sufficient for E-sweeps up to E=10.

## Dependencies

- Existing data acquisition pipeline (Feature 001 — GLDAS dekadal pipeline) for raw data access.
- Existing embedding calibration code (Feature 003 — `src/edm_core.py`) for E-sweep, tau-sweep, and nonlinearity testing.
- Existing event catalog (Feature 002 — `config/events.yaml`) for study region bounding boxes.
