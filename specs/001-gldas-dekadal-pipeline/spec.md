# Feature Specification: GLDAS Data Acquisition and Dekadal Processing Pipeline

**Feature Branch**: `001-gldas-dekadal-pipeline`
**Created**: 2026-02-26
**Status**: Draft
**Input**: User description: "Build a robust, scalable data pipeline that downloads GLDAS-2.1 daily root-zone soil moisture for specified African regions, aggregates to dekadal (10-day) means, and outputs clean xarray Datasets ready for embedding."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Download Regional Soil Moisture Data (Priority: P1)

As a researcher, I want to download GLDAS-2.1 soil moisture data for a specific African region defined in my configuration file, so that I have raw data available for processing without manually navigating NASA data portals.

**Why this priority**: Data acquisition is the foundation of the entire pipeline. Without reliable access to raw soil moisture data, no downstream analysis is possible. This enables the MVP to proceed with real data.

**Independent Test**: Can be fully tested by providing a region configuration (lat/lon bounds, date range) and verifying that raw NetCDF files are downloaded to the expected location with the correct spatial extent and temporal coverage.

**Acceptance Scenarios**:

1. **Given** a region definition in events.yaml with lat/lon bounds and a date range (2001-2024), **When** I run the data download function, **Then** raw NetCDF files containing root-zone and surface soil moisture are saved to data/raw/ with correct spatial subsetting.

2. **Given** NASA Earthdata credentials are configured, **When** I request data for a 2x2 degree African region, **Then** only data within those bounds is downloaded (not global files), minimizing storage and bandwidth.

3. **Given** a download request for an extended period (e.g., 24 years), **When** the download runs, **Then** progress is reported periodically and the process can be resumed if interrupted.

---

### User Story 2 - Aggregate to Dekadal Means (Priority: P2)

As a researcher, I want to aggregate daily soil moisture data into dekadal (10-day) means following the FEWS NET convention, so that the temporal resolution matches what is standard for agricultural monitoring and reduces noise in the time series.

**Why this priority**: Dekadal aggregation is essential for the embedding analysis but depends on having raw data first. This step transforms raw inputs into the primary working dataset.

**Independent Test**: Can be fully tested by providing a sample daily xarray Dataset and verifying the output has correct dekadal timestamps, properly handles variable-length third dekads, and produces area-weighted spatial means.

**Acceptance Scenarios**:

1. **Given** daily soil moisture data for a month with 31 days, **When** I run dekadal aggregation, **Then** three dekads are produced: days 1-10 (dekad 1), days 11-20 (dekad 2), and days 21-31 (dekad 3, 11 days).

2. **Given** daily data for a month with 28 days (February, non-leap year), **When** I run dekadal aggregation, **Then** the third dekad covers days 21-28 (8 days) with the mean computed over those 8 days.

3. **Given** a spatial grid with varying latitudes, **When** computing regional mean, **Then** the result is area-weighted using cosine of latitude to account for grid cell area differences.

4. **Given** daily data with the time dimension labeled by date, **When** aggregation completes, **Then** output timestamps represent dekad midpoints (day 5, day 15, day 25 or 26 of each month).

---

### User Story 3 - Quality Control and Validation (Priority: P3)

As a researcher, I want automatic quality checks on processed data with diagnostic figures, so that I can identify and address data issues before proceeding to embedding analysis.

**Why this priority**: Quality control ensures data integrity but can be run after the core processing pipeline works. It provides confidence in results and documents any anomalies.

**Independent Test**: Can be fully tested by running QC on a processed dekadal dataset and verifying that the QC report flags known issues (e.g., injected gaps, out-of-range values) and produces readable diagnostic figures.

**Acceptance Scenarios**:

1. **Given** a dekadal soil moisture dataset, **When** I run quality checks, **Then** a report identifies: temporal gaps, out-of-range values (outside 0-0.5 m3/m3), and spatial completeness percentage.

2. **Given** isolated missing dekads (1-2 consecutive), **When** QC runs with interpolation enabled, **Then** gaps are filled using linear interpolation and flagged in metadata.

3. **Given** a processed regional time series, **When** I generate QC figures, **Then** I receive: (a) a time series plot showing dekadal soil moisture with any gap-filled points marked, and (b) a map showing the region boundary on a continental basemap.

---

### User Story 4 - Export Combined Regional Dataset (Priority: P4)

As a researcher, I want all processed regional time series combined into a single analysis-ready file, so that I can easily load all regions for comparative analysis and embedding.

**Why this priority**: Combines individual outputs into the final deliverable. Lower priority because each region can be used independently, but the combined file streamlines downstream workflows.

**Independent Test**: Can be fully tested by processing multiple regions and verifying the combined file contains all regions with consistent coordinates and complete metadata.

**Acceptance Scenarios**:

1. **Given** processed dekadal files for 5 regions, **When** I run the combination step, **Then** a single NetCDF file is created with dimensions (region, time) containing all regional mean time series.

2. **Given** individual region files with full spatial fields, **When** combining, **Then** the combined file includes both regional means and an option to access the full (time, lat, lon) grids per region.

3. **Given** the combined output file, **When** I inspect metadata, **Then** attributes include: data source (GLDAS-2.1), processing steps applied, date range, and region definitions.

---

### Edge Cases

- What happens when NASA Earthdata servers are unavailable or rate-limited? The system retries with exponential backoff (3 attempts, 30s/60s/120s delays) before failing with a clear error message.

- What happens when a region spans the prime meridian (e.g., longitude -10 to +10)? The download function handles longitude wrapping correctly, either by making two requests or using appropriate subsetting syntax.

- What happens when requested dates extend beyond available data? The system downloads available data, logs a warning about missing dates, and documents the actual date range in output metadata.

- What happens when the entire third dekad is missing (e.g., data ends on day 20 of a month)? The partial dekad is excluded from output and documented in QC report rather than producing an incomplete mean.

- What happens when soil moisture values are masked (e.g., over water bodies within region)? Masked values are excluded from spatial means, and the percentage of valid cells is recorded in metadata.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST download GLDAS-2.1 Noah Land Surface Model data for user-specified lat/lon bounding boxes without requiring full global file downloads.

- **FR-002**: System MUST extract both root-zone soil moisture (RootMoist_inst or SoilMoi100_200cm_inst) and surface soil moisture (SoilMoi0_10cm_inst) variables.

- **FR-003**: System MUST aggregate sub-daily or daily data to daily means if source data is 3-hourly.

- **FR-004**: System MUST aggregate daily data to dekadal means following the FEWS NET convention: dekad 1 (days 1-10), dekad 2 (days 11-20), dekad 3 (days 21-end of month).

- **FR-005**: System MUST compute area-weighted spatial means using cosine(latitude) weighting.

- **FR-006**: System MUST output processed data as CF-compliant NetCDF files with proper metadata including source attribution, processing steps, coordinate reference system, and variable units.

- **FR-007**: System MUST preserve full spatial fields (time, lat, lon) in addition to regional mean time series for future pixel-level analysis.

- **FR-008**: System MUST validate soil moisture values are within physically reasonable bounds (0 to 0.5 m3/m3 for root zone) and flag outliers.

- **FR-009**: System MUST detect and report temporal gaps in the data, with optional interpolation for isolated missing dekads.

- **FR-010**: System MUST generate diagnostic figures for each region: time series plots and regional maps.

- **FR-011**: System MUST read region definitions and processing parameters from configuration files (YAML format), not hardcoded values.

- **FR-012**: System MUST support processing arbitrary regions by accepting lat/lon bounds as function parameters, enabling future scaling beyond MVP regions.

- **FR-013**: System MUST authenticate with NASA Earthdata using the earthaccess library or equivalent credential management.

### Key Entities

- **Region**: A geographic area of interest defined by name, lat/lon bounding box, and associated metadata (known events, references). Stored in config/events.yaml.

- **Dekadal Time Series**: A 1D time series of soil moisture values indexed by dekad midpoint dates, representing either a regional spatial mean or a single pixel.

- **Spatial Field**: A 3D array (time, lat, lon) of soil moisture values at native GLDAS resolution (0.25 degrees) within a region's bounding box.

- **QC Report**: A structured summary of data quality metrics for a processed dataset, including gap count, value range statistics, and spatial completeness.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Researchers can download and process soil moisture data for a new 2x2 degree African region in under 30 minutes (excluding download time, which depends on network speed).

- **SC-002**: Processed dekadal time series have no unexplained temporal gaps; any interpolated values are explicitly flagged and represent less than 2% of total observations.

- **SC-003**: All soil moisture values in processed outputs fall within the physically valid range (0-0.5 m3/m3), with outliers documented in QC reports.

- **SC-004**: Regional mean computation using area-weighting produces values within 5% of independent reference calculations (e.g., FLDAS monthly means for overlapping periods).

- **SC-005**: QC figures are publication-ready: properly labeled axes, clear legends, readable at journal column width (3.5 inches).

- **SC-006**: A researcher unfamiliar with the codebase can successfully process a new region by following the notebook documentation, without requiring code modifications.

- **SC-007**: Processing functions can handle datasets 100x larger than MVP (e.g., full Sub-Saharan Africa at 0.25 degree resolution) by changing only configuration parameters, not source code.

## Assumptions

- NASA Earthdata credentials are available and properly configured in the user's environment (via .netrc or earthaccess authentication).
- The GLDAS-2.1 data product remains available through GES DISC with consistent variable naming throughout the 2001-2024 period.
- Network connectivity is sufficient for downloading multi-gigabyte datasets; the system handles interruptions gracefully but does not guarantee offline operation.
- The project uses xarray for all NetCDF I/O and can leverage dask for chunked processing when scaling beyond MVP.
- Figure outputs use matplotlib; no GUI or interactive plotting is required.
