# Feature Specification: Embedding Calibration and Attractor Reconstruction

**Feature Branch**: `003-embedding-calibration`
**Created**: 2026-02-26
**Status**: Draft
**Input**: User description: "For each region's dekadal soil moisture time series, determine optimal embedding parameters (E, τ), reconstruct the attractor, and produce visualizations of the attractor geometry that clearly show the seasonal loop structure."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Determine Optimal Embedding Dimension (Priority: P1)

A researcher loads a dekadal soil moisture time series for a catalog region and runs an embedding optimization procedure that sweeps embedding dimension E from 1 to 10 (with τ fixed at 1 dekad). The system performs simplex projection with cross-validation at each E, computes prediction skill (Pearson ρ) and mean absolute error, and returns the optimal E where skill peaks or plateaus. The researcher reviews a skill-vs-E curve and a summary table reporting the optimal E, peak ρ, and MAE for the region.

**Why this priority**: Everything downstream (S-maps, Jacobians, velocity anomalies) depends on a correctly chosen embedding dimension. Without this, no further dynamical analysis is possible.

**Independent Test**: Can be fully tested by providing any dekadal time series (real or synthetic), running the optimization, and verifying that the returned E maximizes out-of-sample prediction skill. Delivers a validated embedding dimension ready for attractor reconstruction.

**Acceptance Scenarios**:

1. **Given** a dekadal soil moisture time series with at least 5 years of data, **When** the researcher runs embedding optimization with E = 1..10 and τ = 1, **Then** the system returns the optimal E, peak ρ, and MAE, along with skill values for every tested E.
2. **Given** a purely random (white noise) time series, **When** embedding optimization is run, **Then** prediction skill remains low across all E values (no spurious peak), confirming the method does not overfit noise.
3. **Given** all three catalog regions, **When** embedding optimization is run for each, **Then** results are compiled into a summary table with columns: region, optimal E, peak ρ, MAE at optimal E.

---

### User Story 2 - Validate Embedding Parameters (τ Sensitivity and Nonlinearity) (Priority: P2)

After determining the optimal E for a region, the researcher validates the embedding by (a) checking τ sensitivity — running simplex projection at τ = 1, 2, 3 dekads with E fixed — and (b) running an S-map nonlinearity test that sweeps the localization parameter θ from 0 to 8. The researcher reviews skill-vs-τ and skill-vs-θ curves to confirm that τ = 1 is adequate and that nonlinear dynamics (θ > 0) improve prediction, justifying the use of locally-weighted S-maps in downstream analysis.

**Why this priority**: Validates the assumptions underpinning the entire dynamical framework. If τ = 1 is suboptimal or dynamics are linear, the downstream methodology must be adjusted before proceeding.

**Independent Test**: Can be tested by running the τ sweep and S-map θ sweep on each region's time series and verifying the output curves are produced with correct parameter ranges. The summary table should include optimal τ and optimal θ per region.

**Acceptance Scenarios**:

1. **Given** an optimal E for a region, **When** the researcher runs τ sensitivity for τ = 1, 2, 3, **Then** the system returns prediction skill at each τ and identifies whether τ = 1 is optimal or a different lag performs better.
2. **Given** an optimal E and τ for a region, **When** the researcher runs the S-map θ sweep from 0 to 8, **Then** the system returns prediction skill at each θ and reports whether nonlinearity (θ > 0) significantly improves over the linear case (θ = 0).
3. **Given** all three catalog regions, **When** both validation procedures are run, **Then** results are appended to the summary table with columns: optimal τ, optimal θ, and a flag indicating whether nonlinearity is confirmed.

---

### User Story 3 - Reconstruct and Visualize Attractors (Priority: P2)

With validated embedding parameters, the researcher reconstructs the delay-coordinate attractor for each region and generates a suite of visualizations: (a) a 3D attractor plot colored by calendar month showing the seasonal loop, (b) a 3D attractor plot with compound event and normal-comparison periods highlighted in contrasting colors, (c) a 2D phase portrait (SM_t vs SM_{t−τ}), and (d) a comparison panel showing the attractor at E = 2, 3, and 4 to illustrate how additional dimensions resolve collapsed structure. These figures are saved as publication-quality static images.

**Why this priority**: Equal to P2 because the visualizations are the primary deliverable for communicating the dynamical systems approach to collaborators and reviewers. However, they depend on having correct embedding parameters from P1.

**Independent Test**: Can be tested by providing a time series with known embedding parameters, reconstructing the attractor, and verifying that the output array has the correct shape (n_points × E) and that all four visualization types render without error. Visual inspection confirms seasonal loop structure.

**Acceptance Scenarios**:

1. **Given** a region's time series and validated E and τ, **When** the researcher reconstructs the attractor, **Then** the output is an array of shape (N − (E−1)×τ, E) with an aligned time index.
2. **Given** a reconstructed attractor and a calendar-month color mapping, **When** the 3D seasonal plot is generated, **Then** the figure shows a continuous trajectory with distinct seasonal coloring (DJF, MAM, JJA, SON occupy different regions of the attractor).
3. **Given** a reconstructed attractor and event period definitions from the catalog, **When** the event-highlighted 3D plot is generated, **Then** the compound event trajectory is visually distinguishable from the normal-comparison trajectory, and both are overlaid on the full attractor in muted background color.
4. **Given** a time series, **When** the embedding dimension comparison panel is generated for E = 2, 3, 4, **Then** the panel shows three subplots illustrating increasing structural resolution with higher E.

---

### User Story 4 - Persist and Reuse Embedding Results (Priority: P3)

The researcher runs the full embedding calibration workflow once and the system saves all optimization results (optimal E, τ, θ, skill curves) to a structured file that downstream notebooks can load without re-running the optimization. This supports the scalability requirement of eventually running per-pixel analysis across Sub-Saharan Africa.

**Why this priority**: Convenience and scalability enabler, but not required for the core analytical workflow. The researcher can always re-run optimization if results are not cached.

**Independent Test**: Can be tested by running optimization, saving results, loading them in a separate session, and verifying they match the original outputs exactly.

**Acceptance Scenarios**:

1. **Given** completed embedding optimization for all regions, **When** results are saved, **Then** a structured file is written containing per-region optimal E, τ, θ, and full skill curves.
2. **Given** a saved results file, **When** a downstream notebook loads it, **Then** all values are recoverable without re-running optimization.

---

### Edge Cases

- What happens when a time series is too short for the requested embedding dimension (N < 2×E)? The system should raise a clear error before attempting simplex projection.
- What happens when the time series contains gaps (NaN values from the GLDAS QC pipeline)? The system requires gap-free input and raises a clear error if any NaN values remain. Gap interpolation must be completed upstream in the GLDAS QC pipeline before data enters the embedding module.
- What happens when prediction skill is uniformly poor across all E values? The system should still return a result (the E with highest ρ) but flag that peak ρ is below an acceptable threshold (e.g., ρ < 0.3), indicating the time series may not be suitable for EDM analysis.
- What happens when multiple E values produce nearly identical skill (plateau behavior)? The system selects the smallest E whose ρ is within 0.05 of the peak (parsimony principle) and documents the plateau range (all E values meeting this threshold).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST perform simplex projection for embedding dimensions E = 1 through 10 on the rootzone soil moisture time series (`rootzone_sm_mean`, 10–100 cm composite), using cross-validation and a 1-dekad prediction horizon.
- **FR-002**: System MUST compute both Pearson correlation (ρ) and mean absolute error (MAE) as prediction skill metrics for each tested E value.
- **FR-003**: System MUST identify the optimal embedding dimension as the smallest E whose prediction skill (ρ) is within 0.05 of the peak ρ across all tested E values (parsimony principle).
- **FR-004**: System MUST perform a τ sensitivity analysis by running simplex projection at τ = 1, 2, 3 dekads with E fixed at the optimum.
- **FR-005**: System MUST perform an S-map nonlinearity test by sweeping θ from 0 to 8 (at minimum 9 values) with optimal E and τ, and report whether nonlinear dynamics are confirmed.
- **FR-006**: System MUST reconstruct the delay-coordinate attractor as an array of shape (N − (E−1)×τ, E) with an aligned time index.
- **FR-007**: System MUST generate a 3D attractor visualization colored by calendar month, showing the seasonal loop trajectory.
- **FR-008**: System MUST generate a 3D attractor visualization highlighting compound event and normal-comparison periods from the event catalog in distinct contrasting colors.
- **FR-009**: System MUST generate a 2D phase portrait (SM_t vs SM_{t−τ}) colored by time or season.
- **FR-010**: System MUST generate an embedding dimension comparison panel showing the attractor at E = 2, 3, and 4.
- **FR-011**: System MUST compile a summary table across all regions with columns: region ID, optimal E, optimal τ, peak ρ, MAE at optimal E, optimal θ, and nonlinearity confirmed (yes/no).
- **FR-012**: System MUST persist optimization results to a structured file that can be loaded by downstream analysis without re-running the calibration.
- **FR-013**: System MUST raise a clear error when the input time series is too short for the requested embedding (fewer than 2×E data points).
- **FR-014**: System MUST warn when peak prediction skill (ρ) falls below 0.3, flagging the time series as potentially unsuitable for EDM analysis.
- **FR-015**: The embedding optimization function MUST accept any 1D time series input to support future per-pixel or per-region scalability.
- **FR-016**: System MUST validate that the input time series is gap-free (no NaN values) before performing any embedding operation, raising a clear error if NaNs are detected.

### Key Entities

- **Embedding Parameters**: The set {E, τ, θ} that defines how a scalar time series is mapped into state space. E is the embedding dimension, τ is the time delay (in dekads), and θ is the S-map nonlinearity parameter.
- **Attractor**: The geometric object in E-dimensional space traced by the delay-coordinate trajectory of the rootzone soil moisture time series (`rootzone_sm_mean`). Represents the system's dynamics, including seasonal loops and event deviations.
- **Skill Curve**: A series of prediction skill values (ρ or MAE) as a function of a swept parameter (E, τ, or θ). Used to select optimal embedding parameters.
- **Summary Table**: A per-region compilation of optimal embedding parameters and diagnostic flags, serving as the handoff artifact to downstream analysis steps.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Embedding optimization completes for all three catalog regions and returns an optimal E in the range 2–10 with peak ρ > 0.3 for each region.
- **SC-002**: τ sensitivity analysis produces skill values for τ = 1, 2, 3 dekads, confirming the chosen τ for each region.
- **SC-003**: S-map θ sweep produces skill values for at least 9 θ values between 0 and 8, and reports whether nonlinearity improves prediction for each region.
- **SC-004**: All four visualization types (3D seasonal, 3D event-highlighted, 2D phase portrait, E-comparison panel) render successfully for each region and are saved as publication-quality figures.
- **SC-005**: The summary table is complete for all regions with no missing values.
- **SC-006**: Saved optimization results can be loaded in a fresh session and reproduce identical parameter values.
- **SC-007**: 3D attractor plots show visually distinct seasonal regions (DJF, MAM, JJA, SON occupy separable areas of the plot) as assessed by visual inspection.
- **SC-008**: Event-highlighted plots show visible departure of compound event trajectories from the normal-comparison trajectories.

## Clarifications

### Session 2026-02-26

- Q: Which soil moisture variable should be embedded? → A: Rootzone soil moisture (10–100 cm composite, `rootzone_sm_mean`), the regional area-weighted average already computed by the GLDAS pipeline.
- Q: How should NaN gaps in the input time series be handled? → A: Require gap-free input; raise an error if any NaN values remain after upstream QC.
- Q: What threshold defines "plateau" when selecting optimal E by parsimony? → A: Within 0.05 of peak ρ. The smallest E whose ρ is within 0.05 of the maximum is selected.

## Assumptions

- Dekadal soil moisture time series from the GLDAS pipeline (feature 001) are available and have been through QC processing (gap detection, interpolation, validation).
- The event catalog (feature 002) provides region bounding boxes and event/normal-comparison period definitions.
- Time series length is sufficient for meaningful EDM analysis (at least 5 years of dekadal data, approximately 180+ data points per region).
- τ = 1 dekad (10 days) is the default starting assumption for time delay, based on the sub-monthly dynamics of the soil moisture system.
- Simplex projection uses leave-one-out or rolling-origin cross-validation as the standard skill assessment method.
- The parsimony principle (smallest E in plateau) is the default selection rule when multiple E values yield similar skill.
- Figures are saved as both PNG (for notebooks) and PDF (for publication) using the existing `save_figure` utility.
