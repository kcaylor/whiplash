# Feature Specification: Multivariate Attractor Embedding

**Feature Branch**: `008-multivariate-embedding`  
**Created**: 2026-04-17  
**Status**: Draft  
**Input**: Extend the EDM framework to use multivariate delay embedding with soil moisture, precipitation, and PET as co-embedded variables. Optimize joint embedding parameters, test for cross-variable coupling (CCM), reconstruct higher-dimensional attractors, and recompute velocity anomalies / whiplash classification on the multivariate manifold.

## Clarifications

### Session 2026-04-17

- Q: At what temporal resolution should SM, precip, and PET be aligned for multivariate embedding? → A: Dekadal. Dekadal (or daily-aggregated-to-dekadal) precipitation and PET data are available, so all three variables align natively at dekadal resolution (~620 time steps) with no interpolation required.
- Q: Should the multivariate pipeline operate on regional-average, point-scale, or both? → A: Regional-average first (using existing dekadal regional means); extend to point-scale as a follow-up if regional results are promising.
- Q: What defines "significant" CCM convergence? → A: rho > 0.3 at maximum library size AND monotonically increasing rho from smallest to largest library size (standard CCM convention per Sugihara et al. 2012).
- Q: If CCM finds no significant SM↔driver coupling, does the pipeline stop or continue? → A: Soft gate — report null result with a warning recommending against proceeding, but allow the researcher to override and continue to US2.
- Q: Does the multivariate velocity pipeline replace, complement, or compete with the univariate one? → A: Complement — both pipelines run; side-by-side comparison of detection performance for all documented events.

## Motivation

Feature 007 (point-scale embedding recovery) conclusively showed that univariate soil moisture embedding yields E=1 regardless of spatial or temporal resolution — the 1-dimensional attractor is a genuine property of the signal, not a smoothing artifact. However, partial nonlinearity was confirmed at point scale (theta=0.5 in 3 of 7 runs), indicating that nonlinear dynamical structure exists but cannot be captured in a single variable.

This feature investigates whether co-embedding soil moisture with precipitation and potential evapotranspiration (PET) — the primary atmospheric drivers of SM dynamics — produces a higher-dimensional attractor (E >= 2) with confirmed nonlinearity, restoring the theoretical foundation for attractor-based velocity anomaly detection of compound drought-flood events.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Test Cross-Variable Coupling via CCM (Priority: P1)

A researcher runs Convergent Cross-Mapping (CCM) between soil moisture, precipitation, and PET to determine whether these variables are causally coupled in the dynamical systems sense. CCM quantifies whether the state of one variable can be recovered from the attractor reconstructed from another — a prerequisite for multivariate embedding to add information beyond univariate SM alone.

**Why this priority**: If CCM shows no significant coupling between SM and the candidate co-embedding variables, multivariate embedding will not improve on univariate E=1. This is a soft go/no-go gate: the pipeline reports a null result with a warning recommending against proceeding, but the researcher may override and continue to US2 if they judge it worthwhile (e.g., CCM may miss coupling in short or nonstationary series).

**Independent Test**: Run CCM for all pairwise combinations (SM→Precip, SM→PET, Precip→SM, PET→SM, Precip→PET, PET→Precip) on one region's dekadal time series. Produce a cross-map skill table showing convergent rho for each pair. If any SM↔driver pair shows significant convergence (rho > 0.3 and increasing with library size), the feature is worth pursuing.

**Acceptance Scenarios**:

1. **Given** dekadal regional time series for SM, precipitation, and PET for East Africa 2010-2011, **When** CCM is run for all 6 pairwise combinations, **Then** the pipeline produces a convergence table with rho values at multiple library sizes (L) for each pair.
2. **Given** the CCM convergence table, **When** reviewed by the researcher, **Then** they can identify which variable pairs exhibit significant convergent cross-mapping (rho increases as L grows) and which do not.

---

### User Story 2 - Optimize Multivariate Embedding Parameters (Priority: P1)

A researcher runs multivariate simplex projection using SM as the target variable and one or more additional columns (precipitation, PET) as co-embedded dimensions. The pipeline sweeps over the number of co-embedded variables and their lags to find the combination that maximizes prediction skill (rho) beyond the univariate baseline.

**Why this priority**: This is the core calibration step — it determines the optimal multivariate embedding that replaces the univariate E=1 result. It directly answers whether adding precipitation and PET raises E above 1.

**Independent Test**: Run multivariate simplex on one region with SM + Precip, SM + PET, and SM + Precip + PET configurations, each swept over E=1..5 and tau=1..3. Produce a comparison table showing the best (E, tau, rho) for each configuration versus the univariate baseline.

**Acceptance Scenarios**:

1. **Given** aligned dekadal time series for SM, precipitation, and PET for one region, **When** multivariate simplex projection is run with varying numbers of co-embedded variables, **Then** the best configuration and its (E, tau, rho) are identified for each combination.
2. **Given** the multivariate calibration results, **When** compared against the univariate baseline (E=1, rho=0.997), **Then** the researcher can determine whether additional variables improve prediction skill and increase effective dimensionality.

---

### User Story 3 - Test Multivariate Nonlinearity via S-map (Priority: P2)

A researcher runs the S-map theta sweep using the optimal multivariate embedding (from US2) to determine whether nonlinearity is confirmed in the joint state space. This repeats the nonlinearity test from Feature 003 but in the higher-dimensional multivariate manifold.

**Why this priority**: Nonlinearity is required for the velocity anomaly framework to be theoretically justified. Feature 007 showed partial nonlinearity at point scale in the univariate case; this story tests whether it strengthens in the multivariate embedding.

**Independent Test**: Run the S-map theta sweep (theta=0..8) on the optimal multivariate embedding for one region. Compare theta=0 (linear) vs theta>0 (nonlinear) rho values. Report whether nonlinearity_confirmed changes from the univariate result.

**Acceptance Scenarios**:

1. **Given** the optimal multivariate embedding configuration from US2, **When** the S-map theta sweep is run, **Then** the pipeline produces rho values at each theta and identifies whether theta>0 outperforms theta=0.
2. **Given** the nonlinearity test result, **When** compared against the univariate baseline (nonlinearity_confirmed=False at regional scale), **Then** the researcher can determine whether the multivariate embedding recovers nonlinear structure.

---

### User Story 4 - Reconstruct Multivariate Attractor and Compute Velocity Anomalies (Priority: P2)

A researcher reconstructs the multivariate attractor using the optimal embedding from US2, computes the S-map Jacobian in the joint state space, and derives velocity anomaly metrics (speed_expected, speed_observed, whiplash_index) on the multivariate manifold. These are then compared against the univariate velocity metrics from Feature 004 and the conventional benchmarks from Feature 005.

**Why this priority**: This is the payoff — it produces the multivariate whiplash metric that the project ultimately needs. However, it only has value if US1-US3 confirm that multivariate embedding meaningfully improves dimensionality and nonlinearity.

**Independent Test**: For one region and one documented event (e.g., East Africa 2010-2011), reconstruct the multivariate attractor, compute velocity anomalies during the drought-to-flood transition window, and produce a side-by-side comparison figure against univariate velocity anomalies and SPI/SPEI benchmarks.

**Acceptance Scenarios**:

1. **Given** the optimal multivariate embedding for one region, **When** attractor reconstruction and velocity anomaly computation are performed, **Then** the pipeline produces time series of multivariate velocity metrics (speed_expected, speed_observed, whiplash_index) for the full study period.
2. **Given** multivariate and univariate velocity anomaly time series for the same region, **When** compared during a documented event window, **Then** the researcher can assess whether the multivariate metric provides clearer event detection (higher signal-to-noise, fewer false positives, earlier detection) than the univariate metric.

---

### User Story 5 - Run Full Diagnostic Across All Three Regions (Priority: P3)

A researcher runs the complete multivariate pipeline (CCM, calibration, nonlinearity, velocity anomalies) across all three study regions and produces a synthesis comparison figure showing univariate vs. multivariate detection performance for all documented events.

**Why this priority**: This is the full-scale validation that covers all 3 case studies. It depends on US1-US4 working on at least one region.

**Independent Test**: After completion, a synthesis figure exists showing detection performance (hit/miss/false alarm) for each event under univariate vs. multivariate vs. conventional methods. A written interpretation accompanies the figure.

**Acceptance Scenarios**:

1. **Given** multivariate pipeline results for all 3 regions, **When** detection performance is summarized, **Then** a comparison table shows hit/miss/false alarm for each (event × method) combination.
2. **Given** the synthesis comparison, **When** reviewed by the researcher, **Then** they can make an informed decision about whether the multivariate approach outperforms the univariate and conventional baselines.

---

### Edge Cases

- What happens when precipitation or PET data has gaps that don't align with SM gaps? The pipeline should align all variables to a common time axis, dropping timesteps where any variable is missing, and report the resulting series length and gap locations.
- What happens when CCM shows coupling in one direction but not the other (asymmetric causality)? The pipeline should report directionality explicitly and allow the researcher to include or exclude weakly-coupled variables from the embedding.
- What happens when the optimal multivariate embedding still yields E=1? The pipeline should report this faithfully as a null result — the system is genuinely 1-dimensional even with multiple variables, which would close the EDM line of investigation.
- What happens when multivariate S-map is unstable due to high dimensionality and short time series? The pipeline should report when the effective degrees of freedom (series length relative to embedding dimension) drops below safe thresholds and warn the researcher.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The pipeline MUST align soil moisture, precipitation, and PET time series to a common dekadal temporal grid (~620 time steps over 2001-2024), using natively dekadal data for all three variables (no interpolation from coarser resolutions). Timesteps where any variable is missing MUST be dropped.
- **FR-002**: The pipeline MUST compute pairwise Convergent Cross-Mapping (CCM) for all 6 ordered pairs among SM, precipitation, and PET, reporting cross-map skill (rho) at multiple library sizes.
- **FR-003**: The pipeline MUST identify which variable pairs exhibit significant convergent cross-mapping, defined as: cross-map rho > 0.3 at the maximum library size AND rho monotonically increasing (or near-monotonically, allowing one non-increasing step) from the smallest to the largest library size tested.
- **FR-004**: The pipeline MUST run multivariate simplex projection using SM as the target with configurable co-embedded columns (any subset of precipitation, PET), sweeping over embedding dimension (E=1..5 minimum) and time delay (tau=1..3 minimum).
- **FR-005**: The pipeline MUST compare multivariate prediction skill against the univariate baseline for each configuration and identify the best-performing multivariate setup.
- **FR-006**: The pipeline MUST run the S-map theta sweep on the optimal multivariate embedding and report whether nonlinearity is confirmed (theta>0 outperforms theta=0).
- **FR-007**: The pipeline MUST reconstruct the multivariate attractor using the optimal embedding and compute S-map Jacobian-based velocity metrics (speed_expected, speed_observed, direction_anomaly, whiplash_index) in the joint state space.
- **FR-008**: The pipeline MUST classify whiplash events from the multivariate velocity anomalies using the same seasonal-baseline method as Feature 004 (whiplash_index > mean + 2*std per dekad).
- **FR-009**: The pipeline MUST produce comparison figures showing multivariate vs. univariate vs. conventional (SPI/SPEI) detection for each documented event. The univariate velocity pipeline (Feature 004) MUST continue to run alongside the multivariate pipeline; the two complement each other and neither replaces the other.
- **FR-010**: The pipeline MUST be runnable on all three existing study regions and produce results for all documented events in the event catalog.
- **FR-011**: The pipeline MUST persist all calibration results (CCM tables, multivariate E/tau/theta/rho, velocity fields) in structured formats consistent with existing project conventions.

### Key Entities

- **Aligned Multivariate Series**: A time-aligned dataset containing SM, precipitation, and PET on a common dekadal temporal grid for one region. The primary pipeline uses regional-average time series; a follow-up extension to point-scale is planned if regional results are promising. Key attributes: region_id, spatial_scale (regional or point), temporal_resolution (dekadal), number of aligned timesteps, variables included, gap statistics.
- **CCM Result**: The output of one pairwise convergent cross-mapping test. Key attributes: source variable, target variable, library sizes tested, rho at each library size, convergence significance.
- **Multivariate Calibration Result**: The output of a multivariate simplex/S-map sweep. Key attributes: co-embedded variables, optimal E, optimal tau, optimal theta, peak rho, nonlinearity_confirmed, comparison to univariate baseline.
- **Multivariate Velocity Field**: Time series of velocity metrics computed from the multivariate S-map Jacobian. Key attributes: region_id, embedding configuration, speed_expected, speed_observed, direction_anomaly, whiplash_index.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: CCM analysis completes for all 6 pairwise combinations across all 3 regions, and the researcher can identify which pairs exhibit significant convergent coupling within 1 minute of viewing the results.
- **SC-002**: At least one multivariate embedding configuration achieves prediction skill (rho) equal to or exceeding the univariate baseline for at least 2 of 3 regions.
- **SC-003**: The optimal multivariate embedding yields a higher effective dimensionality (E > 1) or confirmed nonlinearity (theta > 0) in at least 2 of 3 regions — or the null result is clearly documented if neither holds.
- **SC-004**: For each documented event, the multivariate whiplash metric is compared side-by-side with univariate and conventional metrics, and detection performance (hit/miss, timing, false alarm rate) is quantified.
- **SC-005**: The full pipeline (all 3 regions, all user stories) completes within 24 hours on a standard workstation.
- **SC-006**: A written interpretation accompanies the results, assessing whether multivariate embedding provides sufficient improvement to justify its complexity over simpler alternatives.

## Assumptions

- Dekadal precipitation (CHIRPS) and PET (GLDAS) data are available at dekadal resolution (or derivable from daily sources aggregated to dekadal) for all three study regions. No monthly-to-dekadal interpolation is required.
- The existing `edm_core.py` functions can be extended (not replaced) to support multivariate inputs, or new multivariate-specific wrappers can be built alongside them.
- pyEDM >=2.0 supports multivariate simplex, multivariate S-map, and CCM through its `columns` parameter (accepting multiple column names).
- The 620-dekad regional-average time series (2001-2024) provides sufficient length for multivariate embedding with E up to 5 and CCM convergence testing.
- If no multivariate configuration improves on univariate E=1 linear, that is itself a valid and publishable finding that closes the EDM investigation and motivates alternative approaches.

## Dependencies

- Feature 002 (event catalog): CHIRPS monthly precipitation CSVs per region.
- Feature 003 (embedding calibration): Univariate baseline results in `config/embedding_results.yaml`.
- Feature 004 (velocity whiplash metric): Univariate velocity fields for comparison.
- Feature 005 (conventional benchmark): SPI/SPEI results for comparison.
- Feature 007 (point-scale recovery): Motivation and baseline nonlinearity findings (theta=0.5 at point-scale).
