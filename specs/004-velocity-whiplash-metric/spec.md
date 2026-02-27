# Feature Specification: Velocity Field and Whiplash Metric Computation

**Feature Branch**: `004-velocity-whiplash-metric`
**Created**: 2026-02-27
**Status**: Draft
**Input**: User description: "Compute the S-map Jacobians across the attractor, derive the expected velocity field, calculate the velocity anomaly (whiplash) metric at every timestep, and validate that it behaves as theoretically predicted — quiet during normal seasons, activated during known compound events."

## Clarifications

### Session 2026-02-27

- Q: What should the default minimum |v_expected| threshold be? → A: Relative threshold — 1st percentile of |v_expected| across all timesteps for that region.
- Q: How should the "transition period" be defined for whiplash detection validation? → A: Reversal window — drought_end minus 3 dekads through flood_start plus 3 dekads.
- Q: What should the default minimum library size be for a valid S-map fit? → A: 2×(E+1) — double the number of coefficients for practical stability.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Compute Velocity Field from S-map Jacobians (Priority: P1)

As a researcher, I want to compute the local Jacobian at every point on the reconstructed attractor using seasonally-windowed S-map fits, so that I can derive expected and observed velocity vectors and calculate the whiplash metric at each timestep.

At each point on the attractor, the S-map estimates a locally-weighted linear map that predicts how the system should move next. Comparing this prediction against actual movement produces a velocity anomaly — the core whiplash metric. This user story delivers the fundamental computation: for every timestep in every region, produce the Jacobian, the expected/observed velocity vectors, and the four scalar metrics (speed ratio, direction anomaly, whiplash index, signed whiplash components).

**Why this priority**: This is the foundational computation that all other stories depend on. Without the velocity field, no validation or visualization is possible. It is the core methodological contribution of the project.

**Independent Test**: Can be fully tested by running the velocity computation on a single region (e.g., East Africa 2010–2011) and verifying that the output contains valid Jacobian matrices, velocity vectors, and scalar metrics for every timestep. Delivers the complete per-timestep whiplash index time series.

**Acceptance Scenarios**:

1. **Given** a gap-free dekadal soil moisture time series and calibrated embedding parameters (E, τ, θ) for a region, **When** the velocity field is computed, **Then** the system produces a time-aligned dataset containing: the E×E Jacobian matrix, the intercept vector, expected velocity, observed velocity, speed ratio, direction anomaly, and whiplash index at every timestep.

2. **Given** a timestep where the predicted velocity magnitude is near zero (below a configurable minimum threshold), **When** the velocity metrics are computed, **Then** the speed ratio and whiplash index are clamped or flagged rather than producing infinite or undefined values.

3. **Given** the seasonal windowing strategy (±1 dekad, leave-one-year-out), **When** the S-map is fitted for a target timestep, **Then** the library excludes all timesteps from the target year and includes only timesteps from the matching calendar window across other years, yielding approximately 66–72 library points per fit.

4. **Given** a library window that yields fewer than a configurable minimum number of neighbor points, **When** the S-map fit is attempted, **Then** the system flags that timestep as having insufficient data and records NaN for all velocity metrics at that timestep.

---

### User Story 2 — Characterize Seasonal Velocity Climatology (Priority: P2)

As a researcher, I want to compute the seasonal climatology of velocity — the mean and standard deviation of observed speed for each calendar dekad across all years — so that I can distinguish normal seasonal dynamics from anomalous whiplash events.

Before interpreting velocity anomalies, the normal velocity field must be characterized. This climatology shows when the system typically speeds up (wet season onset) and slows down (dry season), establishing the baseline against which the whiplash metric is evaluated.

**Why this priority**: The climatology provides essential context for interpreting the whiplash metric. Without it, a spike in whiplash during a normally high-velocity season cannot be distinguished from a genuine anomaly.

**Independent Test**: Can be tested by computing the climatology for a region and verifying that the resulting 36-dekad (or similar) seasonal profile shows a plausible cycle with higher speeds during known onset periods and lower speeds during dry seasons.

**Acceptance Scenarios**:

1. **Given** a complete velocity field for a region spanning multiple years, **When** the seasonal climatology is computed, **Then** the system produces mean and standard deviation of observed speed for each of the 36 calendar dekads.

2. **Given** the seasonal climatology, **When** it is compared against known regional phenology (e.g., East African long rains onset in March–April), **Then** the velocity peaks align with expected seasonal transitions.

---

### User Story 3 — Validate Whiplash Metric with Key Figures (Priority: P2)

As a researcher, I want to generate three types of validation figures — the "Money Plot" (multi-panel time series), the "Attractor Departure" (3D velocity vectors on the attractor), and the "Speed Profile" (polar climatology chart) — so that I can visually confirm the whiplash metric activates during documented compound events and stays quiet during normal periods.

These figures are the core proof-of-concept output. They demonstrate that the abstract dynamical systems framework produces a concrete, interpretable signal aligned with known climate events.

**Why this priority**: Visualization is how the method is communicated and validated. The Money Plot is the single most important figure for demonstrating the method works. Equal priority to US2 because both are needed for meaningful validation.

**Independent Test**: Can be tested by generating all three figure types for one event region and verifying: (a) the Money Plot shows whiplash spikes during the documented event window, (b) the Attractor Departure shows velocity arrows diverging from the loop during the event, (c) the Speed Profile shows the event year departing from the climatological envelope.

**Acceptance Scenarios**:

1. **Given** a velocity field, seasonal climatology, and event configuration for a region, **When** the Money Plot is generated, **Then** it contains three vertically-stacked panels sharing an x-axis: (Row 1) dekadal soil moisture with drought periods shaded red and flood periods shaded blue, (Row 2) speed ratio with a reference line at 1.0 and seasonal climatology as a gray envelope, (Row 3) whiplash index time series.

2. **Given** a reconstructed attractor and velocity vectors for a region, **When** the Attractor Departure figure is generated, **Then** it displays a 3D attractor with arrows at each timestep colored by whiplash index magnitude (cool colors for normal, hot colors for anomalous), and arrows during the compound event visibly diverge from the seasonal loop.

3. **Given** a seasonal velocity climatology and an event year's speed profile, **When** the Speed Profile polar chart is generated, **Then** it displays a radar/rose chart with angle representing calendar dekad, radius representing mean speed, and the event year's profile overlaid to show departures from climatology.

---

### User Story 4 — Event Detection Summary Table (Priority: P3)

As a researcher, I want to produce a summary table across all catalog events showing whether the whiplash index exceeds 2σ during each event's reversal window (drought_end − 3 dekads through flood_start + 3 dekads), the peak whiplash value, and the calendar dekad of the peak — so that I can assess the method's detection capability systematically.

This summary consolidates the per-event results into a single table that answers the key question: does the method work across all known events?

**Why this priority**: While critical for the final proof-of-concept, this story is a synthesis of results from US1–US3 and adds no new computation. It can be deferred if the underlying computation and visualization stories are still being refined.

**Independent Test**: Can be tested by running the full pipeline for all three catalog events and verifying the summary table contains one row per event with all required columns populated.

**Acceptance Scenarios**:

1. **Given** computed velocity fields for all catalog regions, **When** the summary table is generated, **Then** it contains one row per event with columns: event ID, region, reversal window (drought_end − 3 dekads through flood_start + 3 dekads), peak whiplash index, calendar dekad of peak, whether the peak exceeds 2σ of the seasonal climatology, and the 2σ threshold value.

2. **Given** an event where the whiplash index does not exceed 2σ, **When** the summary is presented, **Then** the table flags this event and the system provides diagnostic context (e.g., whether the event is visible in raw soil moisture data, or whether spatial averaging may be washing out the signal).

---

### Edge Cases

- **Near-zero predicted velocity**: When the S-map predicts near-zero displacement (|v_expected| below the 1st percentile of all |v_expected| values for that region), the speed ratio and whiplash index become undefined or infinite. The system must flag these timesteps. The threshold is configurable but defaults to the 1st percentile.
- **Insufficient library size**: At the edges of the time series or for regions with data gaps, the seasonal window may yield fewer than 2×(E+1) library points (the default minimum for a stable S-map fit). The system must detect this and record NaN rather than producing unreliable metrics.
- **Singular or ill-conditioned Jacobian**: When library points are nearly collinear in embedding space, the S-map fit may produce a degenerate Jacobian. The system must detect ill-conditioning and flag affected timesteps.
- **Event not detected**: If a known compound event does not produce a whiplash signal exceeding 2σ, the system must not silently ignore it — the summary table must flag it and the notebook must include diagnostic discussion (e.g., event may be too gradual, or spatial averaging washes out the signal, or the event is not captured in the input soil moisture data).
- **Low embedding dimension (E < 3)**: When the calibrated embedding dimension is 1 or 2, the 3D attractor departure figure cannot be generated directly. The system must handle this gracefully: for E=1, direction_anomaly is 0 or π (scalars have only two directions) and dv_perpendicular is always 0.0; for E<3, plot_attractor_vectors should use delay-coordinate padding (reconstruct with E_display=3 using tau) or degrade to a 2D plot.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST fit a seasonally-windowed S-map at each target timestep, using a library composed of timesteps from ±1 calendar dekad across all years except the target year (leave-one-year-out cross-validation).
- **FR-002**: System MUST extract the E×E Jacobian matrix (C) and intercept vector (c₀) from each S-map fit.
- **FR-003**: System MUST compute the expected velocity as v_expected = C · x_t + c₀ − x_t at each timestep.
- **FR-004**: System MUST compute the observed velocity as v_observed = x_{t+1} − x_t at each timestep.
- **FR-005**: System MUST compute four scalar metrics at each timestep: speed ratio (|v_observed| / |v_expected|), direction anomaly (angle between v_observed and v_expected), whiplash index (|Δv| / |v_expected|), and signed whiplash components (parallel and perpendicular to the local attractor tangent).
- **FR-006**: System MUST enforce a configurable minimum velocity threshold for |v_expected| (default: 1st percentile of |v_expected| across all timesteps for that region); when |v_expected| falls below this threshold, velocity-ratio metrics must be flagged or clamped to prevent undefined values.
- **FR-007**: System MUST detect when the seasonal library window yields fewer than a configurable minimum number of neighbor points (default: 2×(E+1)) and record NaN for all velocity metrics at that timestep.
- **FR-008**: System MUST compute the seasonal velocity climatology: mean and standard deviation of |v_observed| for each of the 36 calendar dekads, aggregated across all years.
- **FR-009**: System MUST classify timesteps as whiplash events when the whiplash index exceeds a configurable threshold (default: 2σ above the seasonal climatology mean for that dekad).
- **FR-010**: System MUST generate a multi-panel "Money Plot" figure for each event showing: (Row 1) soil moisture with drought/flood shading, (Row 2) speed ratio with seasonal envelope, (Row 3) whiplash index time series.
- **FR-011**: System MUST generate an "Attractor Departure" 3D figure for each event showing velocity arrows on the attractor colored by whiplash index magnitude.
- **FR-012**: System MUST generate a "Speed Profile" polar chart for each event showing climatological speed vs. event-year speed by calendar dekad.
- **FR-013**: System MUST produce a summary table across all catalog events showing: event ID, region, reversal window (drought_end − 3 dekads through flood_start + 3 dekads), peak whiplash index, calendar dekad of peak, whether peak exceeds 2σ, and the 2σ threshold.
- **FR-014**: System MUST persist the full velocity field (Jacobians, velocities, scalar metrics) for each region, aligned with the original time coordinates and storable alongside input soil moisture data.
- **FR-015**: System MUST provide a diagnostic flag and NaN output when Jacobian estimation fails due to ill-conditioned or singular matrices.
- **FR-016**: System SHOULD support parallel computation across independent regions or pixels for scalability. The MVP sequential implementation is sufficient for 3 regions; parallel wrapping (e.g., dask.delayed) is deferred to full-scale spatial analysis.

### Key Entities

- **VelocityField**: Per-timestep record containing the Jacobian matrix, intercept vector, expected velocity, observed velocity, and all scalar metrics. Aligned with the original time coordinate of the soil moisture time series.
- **SeasonalClimatology**: Per-calendar-dekad aggregate statistics (mean, standard deviation) of observed speed, computed across all years for a given region. Contains 36 entries (one per dekad).
- **WhiplashEvent**: A timestep or contiguous set of timesteps where the whiplash index exceeds the detection threshold. Attributes include peak magnitude, calendar dekad, and association with a catalog event.
- **ValidationSummary**: Per-event summary record containing detection outcome (yes/no), peak whiplash value, peak timing, threshold used, and diagnostic notes for non-detections.

### Assumptions

- Embedding calibration (feature 003) has been completed, providing optimal E, τ, and θ for each region.
- Gap-free dekadal rootzone soil moisture time series are available from the GLDAS pipeline (feature 001).
- The event catalog (feature 002) provides drought/flood periods and normal comparison years for all regions.
- The seasonal window width of ±1 dekad and leave-one-year-out strategy yields sufficient library points (~66–72) for reliable S-map fitting at E ≤ 5.
- The pyEDM SMap() function returns coefficients with column ordering: intercept first, then one column per embedding dimension.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The velocity field computation completes for all three catalog regions, producing valid (non-NaN) scalar metrics at ≥95% of timesteps per region.
- **SC-002**: The seasonal velocity climatology for each region shows a recognizable seasonal cycle with at least one peak and one trough aligned with known regional phenology (e.g., onset/dry season).
- **SC-003**: The whiplash index exceeds 2σ of the seasonal climatology during the reversal window (drought_end − 3 dekads through flood_start + 3 dekads) for at least 2 of the 3 catalog events.
- **SC-004**: The whiplash index remains below 2σ for ≥90% of timesteps during the designated normal comparison periods.
- **SC-005**: The Money Plot, Attractor Departure, and Speed Profile figures are generated for all three events, with each figure clearly distinguishing the compound event period from normal periods.
- **SC-006**: The summary table is complete with all columns populated for every catalog event, and any non-detections include diagnostic notes.
- **SC-007**: All velocity field outputs are persisted in a format that preserves time alignment with the input soil moisture data and supports downstream spatial analysis.
- **SC-008**: The per-region velocity computation completes within 5 minutes on a standard workstation for the MVP proof-of-concept (single-pixel regional average, not full spatial grid).
