# Phase 0 Research: Point-Scale Embedding Recovery

**Date**: 2026-04-14
**Branch**: `007-pointscale-embedding-recovery`

This document resolves all open technical questions before design (Phase 1). All clarifications from `/speckit.clarify` have already been integrated into `spec.md`; this file captures the technical research needed to implement those clarified requirements.

---

## R1. GLDAS-2.1 3-hourly download mechanism for individual grid cells

**Decision**: Use the existing `earthaccess` library (already used by `src/data_utils.py` for dekadal downloads) to query GLDAS-2.1 3-hourly granules for the date range 2001-01-01 → 2024-12-31, then perform spatial subsetting in xarray after download (download whole-globe granules but only retain the selected cell coordinates).

**Rationale**:
- The earthaccess credentials and authentication flow are already configured (notebook 01).
- GLDAS-2.1 3-hourly granules (`GLDAS_NOAH025_3H_2.1`) are ~5 MB each compressed; for 2001-2024 that's ~24 GB total per region if downloaded whole-globe, but only ~70k records per cell after subsetting.
- The OPeNDAP/Hyrax server-side subsetting via `xarray.open_dataset` with a remote URL is unreliable for long time ranges; downloading granules locally and subsetting is more robust.
- Total per-cell post-subset NetCDF is small (<5 MB) and can be checked in to `data/processed/pointcells/` (gitignored).

**Alternatives considered**:
- **Server-side OPeNDAP subsetting**: Avoids local granule storage but unreliable for batch jobs and prone to timeouts on the GES DISC server. Rejected.
- **Use existing dekadal cache**: Cannot — the existing cache only stores dekadal aggregates, losing the sub-dekadal resolution we need to recover. Rejected (already settled in Q1 of clarifications).
- **NASA GIBS WMS**: Not appropriate for time-series extraction. Rejected.

**Implementation note**: Disk usage for raw 3-hourly globe granules over 24 years (~70k granules × 5 MB ≈ 350 GB) is too large for one-shot download. Strategy: download year-by-year, extract cells, delete raw granule, then proceed to next year. Net steady-state disk usage stays under 50 GB.

---

## R2. Climatology-stratified cell sampling

**Decision**: For each region, (1) load existing dekadal regional NetCDF, (2) compute long-term mean (2001-2024) of root-zone soil moisture for every grid cell within the region's bounding box, (3) discard cells with >20% missing dekads, (4) partition remaining cells into terciles (dry / mid / wet) by long-term mean, (5) draw 2-3 cells from each tercile uniformly at random with `numpy.random.default_rng(seed=42)`, yielding 6-9 cells per region. Store cell coordinates, tercile assignment, and seed in `config/pointcell_selection.yaml`.

**Rationale**:
- Reuses the existing dekadal cache for selection (no extra download just to pick cells).
- Tercile partition is a clean, defensible stratification; balanced draw within terciles ensures no climatic regime is over- or under-represented.
- Fixed seed ensures the selection is reproducible and can be re-derived from spec + code alone.
- 6-9 cells × 3 regions = 18-27 cells total, well within the "5-10 per region" assumption.

**Alternatives considered**:
- **K-means clustering on multivariate climatology** (mean SM, seasonality amplitude, trend): more sophisticated but introduces hyperparameters. Rejected for this diagnostic — terciles on mean SM are sufficient.
- **Quantile partition with more bins** (e.g., quintiles): would yield more cells per region but increase calibration time linearly. Rejected — terciles are the minimum for "spans the gradient."

---

## R3. Temporal aggregation (3-hourly → daily/pentadal/dekadal)

**Decision**: Use unweighted arithmetic means at every step.
- **Daily**: mean of all 8 sub-daily values within each calendar day (UTC).
- **Pentadal**: mean of 5 consecutive daily values aligned to fixed pentads-of-month (days 1-5, 6-10, 11-15, 16-20, 21-25, 26-end-of-month). End-of-month pentad has variable length (3-6 days).
- **Dekadal**: mean of consecutive daily values within standard climatology dekads (days 1-10, 11-20, 21-end-of-month), matching the existing dekadal pipeline convention.

For all three resolutions, drop any aggregation period with fewer than 50% valid sub-period observations.

**Rationale**:
- Matches existing dekadal convention (`src/data_utils.py:aggregate_to_dekadal`) for downstream compatibility.
- Unweighted mean is robust and matches what was clarified in spec Q3.
- 50% validity threshold prevents single-observation periods from biasing the time series while not being so strict that cells with sparse data are entirely dropped.
- Pentadal alignment to month boundaries (rather than rolling 5-day) preserves seasonal structure and matches CHIRPS pentad conventions used elsewhere in the literature.

**Alternatives considered**:
- **Sub-daily preserved (no daily aggregation)**: Would mean ~70k observations per cell, too many for pyEDM `Simplex` to handle efficiently in the E-sweep. Also inconsistent with clarification Q3. Rejected.
- **Rolling means**: Would induce serial correlation that violates EDM independence assumptions for cross-validation. Rejected.

---

## R4. Storage format for nested calibration results

**Decision**: Long-format pandas DataFrame with one row per calibration run, persisted as `config/pointcell_results.yaml` (small file, human-inspectable) AND mirrored as `data/processed/pointcells/results.parquet` (efficient columnar binary for plotting). Schema:

```text
columns:
  region_id: str         # e.g., "east_africa_2010_2011"
  cell_id: str           # e.g., "EAF_T1_03" (region_tercile_seq)
  lat: float
  lon: float
  tercile: str           # "dry" | "mid" | "wet"
  spatial_scale: str     # "single" | "3x3" | "5x5" | "regional"
  temporal_resolution: str  # "daily" | "pentadal" | "dekadal"
  series_length: int
  optimal_E: int
  optimal_tau: int
  optimal_theta: float
  peak_rho: float
  mae_at_optimal_E: float
  nonlinearity_confirmed: bool
  low_skill_warning: bool
  processing_time_sec: float
```

**Rationale**:
- Long format is trivial to filter, group, and plot with pandas/seaborn.
- YAML mirror provides a human-readable audit trail per run; parquet provides fast loading for the figure-generation step.
- `processing_time_sec` (FR-009) tracked per-row enables the 24-hour budget check (SC-005).
- Schema is a strict superset of the existing `config/embedding_results.yaml` schema, so existing parsing code patterns can be reused.

**Alternatives considered**:
- **Nested YAML mirroring directory structure**: harder to plot/filter. Rejected.
- **NetCDF for results**: overkill for ~250 rows of scalar metadata. Rejected.
- **JSON Lines**: viable but YAML matches existing project convention (Constitution I). Rejected on consistency grounds.

---

## R5. Diagnostic figure design

**Decision**: One composite figure per region, with two side-by-side heatmap panels:
- **Left panel**: optimal E as a function of (spatial_scale × temporal_resolution), aggregated across cells (cell-mean), with cell-level scatter overlay showing variability.
- **Right panel**: optimal theta on the same axes, with cells where `nonlinearity_confirmed=True` outlined in bold.

Plus a fourth synthesis figure across all three regions: a single 3-row panel matrix (one row per region) showing the same E heatmap, allowing direct cross-region comparison. PNG (300dpi) + PDF, generated via new `viz.diagnostic_heatmap()` function following the existing publication-quality conventions (Constitution IV).

**Rationale**:
- Heatmap with scale on one axis and resolution on the other directly visualizes the "smoothing trade-off" hypothesis.
- Showing E and theta side-by-side lets the researcher see whether they covary (both rise as smoothing decreases) or diverge.
- Cell-level overlay (rather than only mean) shows whether dynamical structure is consistent across cells or driven by outliers — important for the written interpretation (FR-007a).
- Bold outlining of nonlinearity-confirmed cells is a categorical signal layered on the continuous heatmap; matches the spec's emphasis that nonlinearity is the gate criterion (SC-003).

**Alternatives considered**:
- **Separate small-multiples grid (one subplot per cell)**: too many panels (~25), hard to read. Rejected.
- **Line plots of E vs resolution at each scale**: less compact, harder to spot patterns across both axes. Rejected.
- **3D surface**: pretty but harder to read precisely. Rejected.

---

## Open Issues

None. All Phase 0 questions resolved.
