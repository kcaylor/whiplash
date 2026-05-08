# EDM Whiplash Detection MVP — Speckit Plan

## 1. Constitution Prompt

Use this with `/speckit.constitution` to establish the project.

---

```
PROJECT: Attractor Velocity Whiplash Detection for African Agriculture

GOAL: Build a minimum viable proof-of-concept demonstrating that Empirical Dynamic
Modeling (EDM) — specifically, S-map-derived velocity anomalies on a reconstructed
soil moisture attractor — can detect compound drought-to-flood "whiplash" events
in Sub-Saharan Africa more effectively than conventional threshold-based indicators
(SPI, SPEI, percentile exceedance).

SCIENTIFIC PREMISE:
Soil moisture dynamics trace an attractor in delay-coordinate embedding space.
The attractor has a characteristic velocity field — the system moves through
different regions of state space at predictable speeds tied to seasonal cycles
and memory structure. "Whiplash" is operationally defined as anomalous
acceleration or deceleration on the attractor surface: the system traversing
a region of state space significantly faster, slower, or in a different direction
than its own dynamical history predicts. This definition is self-calibrating
(thresholds emerge from the system's own dynamics, not external percentiles),
season-aware (normal wet-season onset produces high absolute velocity but low
velocity anomaly), and physically meaningful (rate-of-change stress maps
directly onto agricultural impact).

MVP SCOPE:
- 3-5 well-documented drought-to-flood compound events in Africa with known
  agricultural damage (e.g., East Africa 2010-2011, Southern Africa events,
  Sahel transitions)
- GLDAS-2.1 daily root-zone soil moisture, aggregated to dekadal (10-day) means
- Regional spatial averages (~2°×2° boxes), not pixel-level analysis
- Single-variable embedding of soil moisture (multivariate SM+precip is a
  stretch goal)
- Comparison against SPI-1/SPI-3 and SPEI-1/SPEI-3 for the same regions/periods
- Emphasis on clear, publication-quality figures that visually demonstrate the
  method works

KEY DESIGN DECISIONS:
- Temporal resolution: Dekadal (10-day aggregated from daily GLDAS-2.1)
- Embedding parameters: E=3-5 selected via simplex projection optimization; τ=1 dekad
- S-map neighborhood: Seasonal moving window (±1 dekad centered on target calendar
  position, pooled across all years) giving ~72 neighbors per target point
- Whiplash metric: Ratio and direction of observed vs Jacobian-predicted velocity
  in embedding space
- Validation: Does the metric activate for known compound events while remaining
  quiet during normal seasonal transitions?

SCALABILITY REQUIREMENTS:
All code must be written to scale from the MVP (5 regional time series) to a
full Sub-Saharan Africa analysis (~150K pixels at 0.1° FLDAS resolution, or
~25K pixels at 0.25° GLDAS resolution). This means:
- Data I/O through xarray with lazy loading (dask-ready)
- All analysis functions operate on 1D time series and can be mapped over spatial
  dimensions via xarray.apply_ufunc or simple loops
- Configuration (embedding params, event windows, region definitions) stored in
  YAML/JSON, not hardcoded
- Outputs saved as NetCDF with proper metadata and coordinates
- Reproducible environments via pyproject.toml or environment.yml

CODE STANDARDS:
- Python 3.11+, Jupyter notebooks for exploration, .py modules for reusable functions
- Core dependencies: xarray, dask, numpy, scipy, scikit-learn, matplotlib, cartopy,
  pyEDM (Sugihara group's package), climate-indices (for SPI/SPEI)
- All notebooks version-controlled, environment pinned
- Figures: matplotlib with publication styling (no default styles), saved as both
  PNG (300 dpi) and PDF vector
- Every notebook has a clear narrative: what question does it answer, what does
  each figure show, what's the conclusion?

DIRECTORY STRUCTURE:
whiplash-mvp/
├── README.md
├── pyproject.toml
├── config/
│   ├── events.yaml          # Event catalog with coordinates, dates, references
│   └── params.yaml           # Embedding parameters, thresholds, region definitions
├── data/
│   ├── raw/                  # Downloaded GLDAS NetCDF (gitignored)
│   ├── processed/            # Dekadal aggregates, regional extracts
│   └── external/             # SPI/SPEI reference data, yield data
├── src/
│   ├── data_utils.py         # Data download, aggregation, masking
│   ├── edm_core.py           # Embedding, S-map, Jacobian extraction
│   ├── velocity.py           # Velocity field computation, anomaly metrics
│   ├── conventional.py       # SPI/SPEI computation for benchmarking
│   ├── viz.py                # Publication-quality figure functions
│   └── regions.py            # Region definition utilities (for future scaling)
├── notebooks/
│   ├── 01_data_acquisition.ipynb
│   ├── 02_event_catalog.ipynb
│   ├── 03_embedding_calibration.ipynb
│   ├── 04_velocity_anomaly.ipynb
│   ├── 05_benchmark_comparison.ipynb
│   └── 06_synthesis_figures.ipynb
└── figures/
    ├── png/
    └── pdf/

WHAT SUCCESS LOOKS LIKE:
The MVP is successful if it produces 2-3 clear figures showing:
1. For known compound events, the velocity anomaly metric spikes while
   conventional seasonal transitions produce low anomaly values
2. Side-by-side with SPI/SPEI, the velocity metric either detects events the
   conventional indices miss, or cleanly separates compound events from normal
   variability where SPI/SPEI cannot
3. The attractor geometry itself is visually compelling — you can SEE the
   seasonal loop, SEE where normal traversal happens, and SEE where the
   compound event trajectory departs from expected dynamics

These figures should be clear enough to convince a hydrology PhD committee that
this framework warrants a full dissertation chapter, and sharp enough to anchor
a conference talk at AGU/EGU.
```

---

## 2. Step Specifications

### Step 1: Data Acquisition and Dekadal Processing Pipeline

Use with `/speckit.specify`:

```
STEP: Data Acquisition and Dekadal Processing Pipeline

OBJECTIVE: Build a robust, scalable data pipeline that downloads GLDAS-2.1 daily
root-zone soil moisture for specified African regions, aggregates to dekadal
(10-day) means, and outputs clean xarray Datasets ready for embedding.

CONTEXT: This is the foundation layer. Everything downstream depends on clean,
properly aggregated dekadal soil moisture time series. The pipeline must work
for the MVP (5 small regional boxes) but be architected to scale to full
Sub-Saharan Africa extraction later.

INPUTS:
- GLDAS-2.1 Noah Land Surface Model L4, daily, 0.25° resolution
  Product: GLDAS_NOAH025_3H (3-hourly, aggregate to daily first) or
  GLDAS_NOAH025_NOAH10_M if daily composites are available
  Variable: root-zone soil moisture (SoilMoi100_200cm_inst or RootMoist_inst)
  Also extract: SoilMoi0_10cm_inst (surface SM for comparison)
  Source: NASA GES DISC (https://disc.gsfc.nasa.gov/)
  Period: 2001-01-01 to 2024-12-31
- Region definitions from config/events.yaml (lat/lon bounding boxes)

DATA ACCESS APPROACH:
- Use OPeNDAP or the GES DISC subset API to avoid downloading full global files
- If OPeNDAP is unreliable, fall back to earthaccess Python package for
  NASA Earthdata authentication and granule discovery
- Store raw downloads as NetCDF in data/raw/ (gitignored)

PROCESSING STEPS:
1. For each region defined in events.yaml, extract the spatial subset
2. If using 3-hourly data: aggregate to daily means first
3. Aggregate daily to dekadal (10-day) means:
   - Dekad 1: days 1-10 of each month
   - Dekad 2: days 11-20 of each month
   - Dekad 3: days 21-end of each month (variable length, 8-11 days)
   - This follows the FEWS NET dekadal convention
4. Compute spatial mean over each region box (area-weighted by cos(lat))
5. Output: one xarray Dataset per region with dimensions (time,) where time
   is labeled by dekad midpoint dates
6. Also output the full spatial field per region (time, lat, lon) for future
   pixel-level analysis

QUALITY CHECKS:
- No gaps in temporal coverage (interpolate isolated missing dekads if needed,
  flag and document)
- Soil moisture values physically reasonable (0 to ~0.5 m³/m³ for root zone)
- Spatial completeness within each region box
- Compare dekadal means against FLDAS monthly means for overlapping period
  as a sanity check

OUTPUTS:
- data/processed/{region_name}_dekadal_sm.nc for each region
  Variables: rootzone_sm, surface_sm
  Coordinates: time (dekad midpoints), lat, lon (for spatial version)
  Attributes: source, processing steps, region bounds, date range
- data/processed/all_regions_timeseries.nc combining all regional means
- A summary QC figure per region: time series of dekadal SM with monthly
  FLDAS overlay, plus a map showing the region box on a basemap

MODULE: src/data_utils.py should contain:
- download_gldas_region(region_config, date_range) -> xr.Dataset
- aggregate_to_dekadal(daily_ds) -> xr.Dataset
- compute_regional_mean(spatial_ds, weights='cosine') -> xr.DataArray
- basic_qc(ds) -> qc_report dict

NOTEBOOK: notebooks/01_data_acquisition.ipynb should:
- Load region configs from events.yaml
- Run the pipeline for all regions
- Generate QC figures
- Document any data issues encountered

SCALABILITY NOTES:
- The download function should accept arbitrary lat/lon bounds, not just
  the MVP regions
- The dekadal aggregation function should work on any daily xarray Dataset
  with a 'time' dimension
- For full SSA, the pipeline would loop over tiles or use dask for
  out-of-core processing — design the functions so this is a config change,
  not a code rewrite
```

---

### Step 2: Event Catalog and Historical Documentation

Use with `/speckit.specify`:

````
STEP: Event Catalog and Historical Documentation

OBJECTIVE: Identify, document, and configure 3-5 well-documented compound
drought-to-flood events in Sub-Saharan Africa where (a) the hydrometeorological
sequence is well-established in the literature, (b) agricultural damage is
documented, and (c) the event is geographically and temporally bounded enough
to serve as a clear test case.

CONTEXT: The MVP lives or dies on whether the velocity anomaly metric activates
for KNOWN events. We need events where the ground truth is unambiguous —
peer-reviewed papers, FEWS NET reports, or EM-DAT records confirming that a
drought-to-flood (or flood-to-drought) transition occurred and caused
agricultural damage. These events become the "positive controls" for the method.
We also need 2-3 "negative controls" — periods of normal seasonal transitions
in the same regions — to show the metric stays quiet when it should.

CANDIDATE EVENTS (research and confirm these):
1. East Africa 2010-2011: La Niña drought (2010 short rains failure) followed
   by 2011 Deyr season flooding. Somali famine (2011) is the canonical
   food security disaster. Region: Horn of Africa / Greater East Africa.
2. Southern Africa 2015-2016 → 2016-2017: El Niño drought (worst in 35 years
   across Malawi, Zimbabwe, Mozambique) followed by Cyclone Dineo and heavy
   rains in early 2017. Well-documented crop losses both ways.
3. Sahel whiplash events: The Sahel has several documented cases where
   late-onset rains following prolonged dry spells caused flash flooding on
   hardened soils. Check FEWS NET archives for specific years.
4. East Africa 2019 drought → 2019-2020 IOD-driven floods → 2020-2021 desert
   locust crisis. Complex compound event with multiple hazards.
5. West Africa / Nigeria flooding events: Several recent years with extreme
   rainfall following dry periods.

FOR EACH EVENT, DOCUMENT:
- Geographic bounds (lat/lon box, ~2°×2° centered on most affected area)
- Temporal bounds (start of drought phase, transition period, end of flood phase)
- Peak drought date and peak flood date
- Literature references (peer-reviewed papers, FEWS NET reports, EM-DAT entries)
- Agricultural impact: what crops were affected, estimated yield loss if available,
  food security classification (IPC phase)
- Relevant climate drivers (ENSO, IOD, MJO, etc.)
- A "normal comparison period" — a year in the same region with typical seasonal
  progression and no reported compound event (this is the negative control)

OUTPUT:
- config/events.yaml with structured entries for each event:
  ```yaml
  events:
    - name: "East Africa 2010-2011"
      region:
        lat_min: -2.0
        lat_max: 6.0
        lon_min: 38.0
        lon_max: 48.0
      drought_period: ["2010-07-01", "2010-12-31"]
      flood_period: ["2011-04-01", "2011-07-31"]
      transition_window: ["2010-10-01", "2011-05-31"]
      normal_comparison_year: 2013
      climate_drivers: ["La Niña"]
      references:
        - "Lott et al. 2013, GRL"
        - "FEWS NET East Africa Special Report, Aug 2011"
      agricultural_impact: "Complete crop failure across southern Somalia..."
  ```

- notebooks/02_event_catalog.ipynb should:
  - Present each event with a brief narrative (2-3 paragraphs from literature)
  - Show a map of each region on a basemap with major agricultural zones
  - Plot CHIRPS precipitation anomaly time series for each event period
    (this provides independent confirmation that the drought-flood sequence
    is visible in rainfall data, before we even touch soil moisture)
  - Include the negative control periods
  - This notebook IS the literature review component — it should read like
    a concise event description section of a paper

RESEARCH APPROACH:
- Search FEWS NET archive (fews.net) for food security alerts in each candidate
  region/period
- Search EM-DAT for disaster records matching drought + flood in same region
  within 12 months
- Check recent compound event literature (Swain et al. 2025, the systematic
  reviews) for African case studies they cite
- Search Google Scholar for "[region] drought flood compound event agriculture"
- For agricultural impact specifically: FAO GIEWS reports, HarvestStat data,
  IPC classification maps

CRITICAL: The event selection determines the entire MVP's persuasiveness. Choose
events where the compound nature and agricultural impact are unambiguous. Avoid
events where the drought and flood are debatable or where impacts are primarily
urban/infrastructure rather than agricultural. One well-documented event with
clear yield data is worth three ambiguous ones.
````

---

### Step 3: Embedding Calibration and Attractor Reconstruction

Use with `/speckit.specify`:

```
STEP: Embedding Calibration and Attractor Reconstruction

OBJECTIVE: For each region's dekadal soil moisture time series, determine
optimal embedding parameters (E, τ), reconstruct the attractor, and produce
visualizations of the attractor geometry that clearly show the seasonal loop
structure.

CONTEXT: This is where we move from data preparation to dynamical systems
analysis. The embedding transforms a 1D soil moisture time series into an
E-dimensional state space where the system's dynamics are geometrically
represented as a trajectory on an attractor. The quality of everything
downstream — S-maps, Jacobians, velocity anomalies — depends on getting the
embedding right.

THEORETICAL FRAMEWORK:
By Takens' theorem, a delay-coordinate embedding of a single variable from a
deterministic dynamical system reconstructs the topology of the full system's
attractor, provided E > 2d (where d is the attractor dimension) and τ is
chosen appropriately. For soil moisture:
- The underlying dynamics are driven by P, ET, drainage — maybe 3-5 effective
  degrees of freedom depending on the region
- We expect E in the range of 3-6
- τ = 1 dekad is our starting assumption (10-day lag captures sub-monthly
  dynamics while avoiding the oversampling problems of daily lags)

PROCEDURE:

1. SIMPLEX PROJECTION FOR E SELECTION
   For each region's time series:
   - Run simplex projection (nearest-neighbor forecasting in embedding space)
     for E = 1, 2, 3, ..., 10 with τ = 1 dekad
   - Use leave-one-out or rolling-origin cross-validation
   - Prediction horizon: 1 dekad ahead (tp=1)
   - Plot prediction skill (ρ = Pearson correlation between predicted and
     observed) vs E
   - Optimal E is where ρ peaks or plateaus
   - Also compute MAE vs E for a complementary view
   - Do this for all regions and compile a summary table

2. τ SENSITIVITY CHECK
   With E fixed at the optimal value:
   - Run simplex projection for τ = 1, 2, 3 dekads
   - τ=1 dekad (10 days) should work well but verify
   - If τ=2 (20 days) significantly outperforms τ=1, that suggests the
     relevant dynamics are slower than we assumed

3. S-MAP LINEARITY TEST
   - Run S-map for the optimal E with θ (nonlinearity parameter) varying
     from 0 to 8
   - Plot prediction skill vs θ
   - If skill improves substantially for θ > 0, the dynamics are nonlinear
     and S-maps (rather than simple linear maps) are justified
   - θ > 0 is expected and desired — it means the local Jacobians vary
     across the attractor, which is the whole basis for the velocity field
     approach

4. ATTRACTOR VISUALIZATION
   This is critical for the MVP's visual persuasiveness. For each region:

   a) 3D attractor plot: Plot the trajectory in the first 3 embedding
      dimensions (SM_t, SM_{t-τ}, SM_{t-2τ}). Color by calendar month.
      The seasonal loop should be clearly visible — a thickened elliptical
      orbit where DJF, MAM, JJA, SON occupy distinct regions.

   b) Attractor with event highlighted: Same 3D plot, but overlay the
      compound event period in a contrasting color (red) and the normal
      comparison period in another (blue). The compound event trajectory
      should visibly depart from the normal seasonal loop — cutting across
      it, moving through sparsely occupied regions, or traversing normal
      regions at visually different spacing (indicating speed).

   c) 2D phase portrait: Plot SM_t vs SM_{t-τ} (the simplest embedding).
      This is easier to interpret visually and can be a panel in the
      summary figure. Again, color by time/season, highlight events.

   d) Embedding dimension comparison: Show the attractor at E=2, 3, 4 to
      illustrate how additional dimensions resolve structure that's
      collapsed in lower embeddings.

IMPLEMENTATION:
- Use pyEDM (pip install pyEDM) for simplex projection and S-map fitting
- pyEDM's Simplex() and SMap() functions handle the cross-validation
- For visualization, use matplotlib's mpl_toolkits.mplot3d for 3D plots
  with careful camera angles — choose viewpoints that show the loop structure
  clearly (experiment with elev/azim)
- Consider interactive 3D plots (plotly) in the notebook for exploration,
  but save static matplotlib versions for figures

MODULE: src/edm_core.py should contain:
- optimize_embedding(ts, E_range, tau_range, tp=1) -> dict with optimal E, τ,
  skill curves
- reconstruct_attractor(ts, E, tau) -> np.ndarray of shape (n_points, E)
- smap_fit(ts, E, tau, theta) -> pyEDM output with coefficients
- plot_attractor_3d(attractor, time_index, highlight_periods=None) -> fig

NOTEBOOK: notebooks/03_embedding_calibration.ipynb should:
- Run embedding optimization for all regions
- Present results as a compact summary table (region, optimal E, optimal τ,
  peak ρ, optimal θ)
- Show the skill-vs-E and skill-vs-θ curves for each region
- Generate all attractor visualizations described above
- Narrative: interpret what the embedding parameters tell us about the
  dynamical complexity of soil moisture in each region. Do arid regions
  have lower E (simpler dynamics)? Do regions with bimodal rainfall have
  higher E? Is nonlinearity stronger in certain climate zones?

EXPECTED RESULTS:
- E likely 3-5 for most regions
- τ = 1 dekad should work (the system is driven by ~monthly precipitation
  cycles and ~seasonal ET cycles, both well-sampled at dekadal resolution)
- θ > 0 should improve skill, confirming nonlinearity
- The attractor should show clear seasonal loop structure with compound
  event trajectories visibly deviating from the normal loop

SCALABILITY NOTES:
- optimize_embedding should accept any 1D time series — when scaling to
  full SSA, it gets called per-pixel or per-region
- Results should be saved as a DataFrame/dict that can be loaded by
  downstream notebooks without re-running optimization
- For full-SSA pixel-level analysis, we'd vectorize the simplex projection
  or parallelize with dask.delayed — design the function signature to
  support this
```

---

### Step 4: Velocity Field and Whiplash Metric Computation

Use with `/speckit.specify`:

```
STEP: Velocity Field and Whiplash Metric Computation

OBJECTIVE: Compute the S-map Jacobians across the attractor, derive the
expected velocity field, calculate the velocity anomaly (whiplash) metric
at every timestep, and validate that it behaves as theoretically predicted
— quiet during normal seasons, activated during known compound events.

CONTEXT: This is the core methodological contribution. The S-map provides
a locally-weighted linear map at each point on the attractor — essentially
the local Jacobian of the dynamics. The Jacobian predicts how the system
should move from its current state. The discrepancy between predicted and
observed movement is the whiplash metric. This step transforms the
abstract dynamical systems framework into a concrete, interpretable
time series that can be compared against conventional indices.

THEORETICAL DETAIL:

At each point x_t on the attractor, the S-map estimates a local linear map:
  x_{t+1} ≈ c_0 + C · x_t
where C is the E×E Jacobian matrix estimated from neighbors within the
seasonal window, weighted by exp(-θ · d/d_mean).

The EXPECTED velocity is:
  v_expected = C · x_t + c_0 - x_t
  (i.e., the predicted displacement from the current state)

The OBSERVED velocity is:
  v_observed = x_{t+1} - x_t
  (i.e., the actual displacement)

The VELOCITY ANOMALY is:
  Δv = v_observed - v_expected

From this vector, derive scalar metrics:
  - Speed ratio: |v_observed| / |v_expected|
    (>1 = system moving faster than expected; <1 = stalling)
  - Direction anomaly: angle between v_observed and v_expected
    (large angle = system moving in unexpected direction)
  - Whiplash index: |Δv| / |v_expected|
    (normalized magnitude of the velocity anomaly — the key metric)
  - Signed whiplash: decompose Δv into components parallel and
    perpendicular to the attractor's local tangent direction

IMPLEMENTATION PROCEDURE:

1. S-MAP WITH SEASONAL WINDOWING
   For each target timestep t at calendar position d:
   - Define the library: all timesteps from calendar positions [d-1, d, d+1]
     dekads across all years EXCEPT the target year (leave-one-year-out)
   - This gives ~66-72 library points (3 dekads × 22-23 other years)
   - Fit the S-map with the optimal θ from Step 3
   - Extract the Jacobian matrix C and intercept c_0

   IMPORTANT: pyEDM's SMap() function returns coefficients (SMap_coefficients)
   that include the intercept and the E Jacobian columns. Parse these carefully.
   The column ordering is: intercept, then one column per embedding dimension.

2. VELOCITY COMPUTATION
   At each timestep:
   - Compute v_expected from the Jacobian
   - Compute v_observed from the actual trajectory
   - Compute all scalar metrics above
   - Store as a time series aligned with the original SM data

3. SEASONAL CLIMATOLOGY OF VELOCITY
   Before interpreting anomalies, characterize the normal velocity field:
   - For each calendar dekad, compute the mean and std of |v_observed|
     across all years
   - This shows the seasonal velocity profile: when does the system
     normally speed up (onset) and slow down (dry season)?
   - Plot this as a seasonal cycle of speed — this figure is important
     for showing that the method captures known phenology

4. WHIPLASH METRIC TIME SERIES
   For each region, produce a time series of the whiplash index alongside:
   - Raw soil moisture
   - The seasonal velocity climatology (for context)
   - The event windows (drought period, transition, flood period)

5. KEY VALIDATION FIGURES

   Figure A — "The Money Plot" (one panel per event):
   Three-row panel for each event region:
   Row 1: Dekadal soil moisture time series. Shade drought period red,
   flood period blue. Mark the normal comparison year.
   Row 2: Speed ratio (|v_obs|/|v_exp|). Horizontal reference line at 1.0.
   Show the seasonal velocity climatology as a gray envelope.
   Row 3: Whiplash index (|Δv|/|v_exp|). This should spike during the
   compound event and stay low during the normal comparison period.
   X-axis shared, spanning ~3 years centered on the event.

   Figure B — "Attractor Departure" (one per event):
   3D attractor plot with the velocity vectors drawn as arrows at each
   timestep. During normal years, arrows follow the attractor loop.
   During the compound event, arrows point away from or across the loop.
   Color arrows by whiplash index magnitude (cool = normal, hot = anomalous).

   Figure C — "Speed Profile":
   Polar plot showing the seasonal velocity climatology as a radar/rose
   chart (angle = month/dekad, radius = mean speed). Overlay the compound
   event year's actual speed profile. Departures from the climatological
   profile are immediately visible.

MODULE: src/velocity.py should contain:
- compute_smap_jacobian(ts, E, tau, theta, seasonal_window_width=1)
  -> DataFrame with columns: time, C_matrix (flattened), c0, v_expected,
     v_observed, speed_ratio, direction_anomaly, whiplash_index
- seasonal_velocity_climatology(velocity_ds) -> DataFrame with mean/std
  speed per calendar dekad
- classify_whiplash(whiplash_ts, threshold_sigma=2.0) -> boolean series
  marking detected events

MODULE: src/viz.py should contain:
- plot_money_figure(sm_ts, velocity_ds, event_config) -> fig
- plot_attractor_vectors(attractor, velocity_vectors, whiplash_index) -> fig
- plot_speed_profile_polar(climatology, event_year_speed) -> fig

NOTEBOOK: notebooks/04_velocity_anomaly.ipynb should:
- Compute velocity fields for all regions
- Generate Figures A, B, C for each event
- Present a summary table: for each event, does the whiplash index exceed
  2σ during the documented transition period? What's the peak value?
  What calendar dekad does the peak occur?
- Discuss: do all events produce clear signals? If one doesn't, diagnose
  why (maybe the event was gradual, or the spatial averaging washes it out)
- This notebook is the core proof-of-concept result

FAILURE MODES TO WATCH FOR:
- If the whiplash index is noisy and spikes frequently outside event windows,
  the seasonal windowing may need widening or θ may need adjustment
- If the metric doesn't activate for a known event, check whether the event
  is visible in the raw SM time series at all — if GLDAS doesn't capture
  the event, the method can't detect it
- If v_expected ≈ 0 (the Jacobian predicts no movement), the speed ratio
  blows up — need to handle this edge case (set a minimum |v_expected|
  threshold)

SCALABILITY NOTES:
- compute_smap_jacobian is the computational bottleneck at full scale
  (one S-map fit per timestep per pixel). For 150K pixels × 876 timesteps,
  that's ~130M S-map fits. This parallelizes trivially (each pixel is
  independent) but needs to be wrapped in dask.delayed or joblib for
  practical execution.
- Store velocity fields as NetCDF with the same coordinates as the input
  SM data — this enables spatial analysis downstream
- The seasonal window approach means each S-map fit only uses ~70 points,
  so individual fits are fast (~ms) even at E=5
```

---

### Step 5: Conventional Index Benchmarking

Use with `/speckit.specify`:

```
STEP: Conventional Index Benchmarking

OBJECTIVE: Compute SPI and SPEI at 1-month and 3-month accumulations for
all event regions, and produce direct side-by-side comparisons with the
velocity anomaly whiplash metric to demonstrate where the EDM approach
outperforms conventional threshold-based detection.

CONTEXT: The velocity anomaly metric must be compared against the methods
the community actually uses. SPI and SPEI are the workhorses of drought
monitoring; percentile-based soil moisture thresholds are the standard for
compound event detection. If the velocity metric can't demonstrably improve
on these — either by detecting events they miss, reducing false positives
from seasonal transitions, or providing earlier warning — the methodological
contribution is weak. This step provides the quantitative evidence.

SPECIFIC COMPARISONS TO MAKE:

1. SPI/SPEI COMPUTATION
   - Use CHIRPS dekadal precipitation for SPI (this aligns temporally with
     the GLDAS dekadal SM data)
   - Use CHIRPS precip + ERA5 or GLDAS temperature/PET for SPEI
   - Compute at 1-dekad, 3-dekad, and 6-dekad accumulation windows
     (roughly equivalent to 10-day, 1-month, 2-month SPI/SPEI)
   - Use the climate-indices Python package or standard gamma/log-logistic
     fitting
   - Spatial averaging over the same region boxes as the SM data

2. PERCENTILE-BASED SM THRESHOLDS
   - For each region, compute the empirical CDF of dekadal SM from the
     full record
   - Define drought as SM < 10th percentile, flood as SM > 90th percentile
   - Flag "compound events" as drought-to-flood transitions within N dekads
     (test N = 3, 6, 9 dekads — i.e., 30, 60, 90 days)
   - This is the method Narjes was using — we need to show its failure modes

3. COMPARISON FRAMEWORK
   For each event and each method, compute:
   - Hit: does the method detect an event during the documented
     drought-to-flood transition window?
   - False alarm rate: how many "events" does the method flag outside
     known compound event windows?
   - Lead time: how many dekads before the documented agricultural impact
     does the method first signal?
   - Seasonal false positive rate: specifically, does the method flag
     normal wet season onset as a compound event? (This is the key
     failure mode the velocity approach should fix.)

4. KEY COMPARISON FIGURES

   Figure D — "Method Comparison Dashboard" (one per event):
   Five-row panel:
   Row 1: Raw SM time series with event shading
   Row 2: SPI-3 (or equivalent dekadal accumulation). Shade < -1 as
   drought, > 1 as flood.
   Row 3: SM percentile. Shade < 10th and > 90th.
   Row 4: Velocity anomaly whiplash index. Shade > 2σ.
   Row 5: Binary detection comparison — horizontal bars showing when each
   method flags "drought," "flood," and "compound event" active.
   This figure should make it immediately visually obvious where methods
   agree and disagree.

   Figure E — "The Seasonal False Positive Figure":
   For one representative region with a strong unimodal rainy season:
   Show 3-5 years of data including one compound event and several
   normal years. Mark every timestep where each method flags a "rapid
   transition." The percentile-based method should flag every normal
   onset. The SPI should flag some. The velocity anomaly should
   discriminate — flagging only the actual compound event onset.
   This is the figure that makes the Shaq/kindergartner argument
   quantitative.

   Figure F — "Detection Summary":
   A compact table-as-figure (heatmap style) showing events × methods,
   with cells colored by: detected/missed × early/late/on-time. A clean
   summary of where each method succeeds and fails.

MODULE: src/conventional.py should contain:
- compute_spi(precip_ts, accumulation_periods=[1,3,6]) -> DataFrame
- compute_spei(precip_ts, pet_ts, accumulation_periods=[1,3,6]) -> DataFrame
- percentile_threshold_detection(sm_ts, drought_pct=10, flood_pct=90,
  transition_window_dekads=6) -> event list
- compare_methods(velocity_events, spi_events, percentile_events,
  documented_events) -> comparison DataFrame

NOTEBOOK: notebooks/05_benchmark_comparison.ipynb should:
- Compute all conventional indices for all regions
- Generate Figures D, E, F
- Present the detection comparison table with discussion
- Be explicit about what the velocity approach adds: reduced false positives?
  better event timing? detection of events other methods miss?
- Acknowledge limitations: cases where conventional methods perform equally
  well, computational cost differences

DATA REQUIREMENTS:
- CHIRPS daily precipitation for the same regions and periods
  (download via CHIRPS FTP or Google Earth Engine)
- PET estimates (from GLDAS or ERA5) for SPEI computation
- These can be co-downloaded in Step 1 or fetched here

IMPORTANT FRAMING NOTE:
The goal is NOT to show that conventional methods are useless — they're
well-established for good reason. The goal is to show that for the specific
problem of compound event detection (drought-to-flood transitions), the
velocity approach provides information that SPI/SPEI/percentiles cannot:
namely, whether a transition is dynamically anomalous relative to the
system's own expected behavior at that point in its seasonal cycle. This
is a complementary capability, not a replacement.
```

---

### Step 6: Synthesis Figures and Narrative

Use with `/speckit.specify`:

```
STEP: Synthesis Figures and Narrative

OBJECTIVE: Produce 3-4 publication-quality composite figures and a concise
written narrative that together constitute a complete, compelling
proof-of-concept demonstration. These outputs should be sufficient to
(a) present at a group meeting or committee meeting, (b) anchor an AGU/EGU
poster or talk, and (c) form the skeleton of a dissertation chapter.

CONTEXT: The individual notebooks each produce component figures. This step
assembles them into a coherent visual argument with a clear narrative arc:
here's the problem → here's our framework → here's what the attractor looks
like → here's how the metric behaves on known events → here's how it
compares to conventional approaches → here's what this means for African
agriculture.

COMPOSITE FIGURES:

Figure 1 — "Conceptual Framework" (single figure, ~full page):
A schematic figure that explains the method to a non-specialist audience.
Layout: 2×2 or 3-panel composition.
Panel A: Cartoon of a soil moisture time series with seasonal cycle.
Annotate "normal onset" and "whiplash event" with arrows showing rate
of change.
Panel B: The same time series embedded as a 3D attractor, showing the
seasonal loop. Color by season. Arrow showing normal traversal direction
and speed. Separate arrow showing anomalous fast traversal during
compound event.
Panel C: The velocity anomaly concept — schematic showing v_expected
(arrow along attractor) vs v_observed (arrow departing from attractor),
with Δv labeled. Small inset showing the resulting whiplash metric time
series with a spike at the event.
This figure should be understandable without reading any text. It IS the
method explanation. Use clean, minimal styling — no chartjunk.

Figure 2 — "Proof of Concept" (multi-panel, most important figure):
One row per event (3-5 rows). Three columns:
Column 1: 3D attractor with compound event trajectory highlighted in red,
normal comparison year in blue, all other years in gray.
Column 2: Time series panel showing SM, speed ratio, and whiplash index
for a 3-year window centered on the event.
Column 3: Comparison bars showing when the velocity method vs SPI vs
percentile methods detect the event.
This figure is dense but tells the whole story in one place. Every event,
every method, one figure.

Figure 3 — "Seasonal Discrimination" (the killer figure):
The one that proves the method works better than alternatives for this
specific problem. Choose the single best event — the one where the contrast
is most dramatic. Show:
- Full time series (10+ years) of the whiplash metric
- Below it, the SPI or percentile equivalent
- Every normal wet season onset visible as a spike in the conventional
  metric but NOT in the velocity metric
- The actual compound event visible as a spike in BOTH
- Annotate with arrows: "normal onset — detected by SPI but not by
  velocity metric" vs "compound event — detected by both"
This figure makes the scientific argument in one glance.

Figure 4 — "Geographic Context and Scalability" (forward-looking):
Map of Sub-Saharan Africa showing:
- The MVP event regions as colored boxes on a basemap
- Major agro-ecological zones (semi-arid, sub-humid, humid)
- Cropland extent (from MODIS land cover or the GFSAD product)
- Text annotations indicating what a full-scale analysis would cover
This figure frames the MVP as a proof of concept for a much larger
analysis, signals the dissertation's scope, and provides geographic
context for readers unfamiliar with African agriculture.

NARRATIVE DOCUMENT:
Produce a markdown document (NOT slides) that walks through the argument:
1. Problem statement (2-3 paragraphs): Compound drought-flood events
   threaten African agriculture. Detection methods based on statistical
   thresholds can't distinguish normal seasonal transitions from
   anomalous whiplash events.
2. Framework (2-3 paragraphs): We propose using empirical dynamic modeling
   to reconstruct the soil moisture attractor and detect whiplash as
   anomalous velocity on the attractor surface. Brief explanation of
   embedding, S-maps, Jacobians, velocity anomaly.
3. Results (1-2 paragraphs per event): For each case study, what did we
   find? Does the metric work?
4. Comparison (2-3 paragraphs): How does this compare to SPI/SPEI and
   percentile methods? Where does it add value?
5. Implications and next steps (2-3 paragraphs): What this means for
   Narjes's dissertation — the regionalization chapter, the agricultural
   impact chapter, the scaling to continental analysis.

Total: ~2,500-3,500 words plus figures. This is a technical memo, not a
paper draft — informal but rigorous.

NOTEBOOK: notebooks/06_synthesis_figures.ipynb should:
- Load all pre-computed results from previous notebooks
- Assemble composite figures with matplotlib's subplot/gridspec
- Use consistent styling: same color palette, same fonts, same line
  weights across all panels
- Save all figures as both PNG (300 dpi) and PDF (vector)
- Export the narrative as a markdown file

STYLING REQUIREMENTS:
- Color palette: use a colorblind-safe palette (e.g., from seaborn or
  the Okabe-Ito palette)
- Drought shading: warm tones (amber/orange), Flood shading: cool tones
  (blue)
- Normal periods: gray
- Whiplash events: red/hot color
- Time series line: black, 1pt
- Reference/climatology: gray dashed
- Fonts: sans-serif, 8-10pt for labels, 12pt for panel titles
- No grid lines (or very faint if needed)
- Panel labels: (a), (b), (c) in bold, top-left corner

SCALABILITY NOTES:
- The figure functions in src/viz.py should be parameterized so they can
  generate the same figure types for any region — when scaling to full SSA,
  these become spatial maps rather than individual time series panels, but
  the styling and logic should carry over
- The narrative structure maps directly onto a dissertation chapter intro
  and a conference abstract
```

---

## Summary: Step Dependency Chain

```
Step 1: Data Acquisition ──────────────────────────────┐
                                                        │
Step 2: Event Catalog ─────────────────────────────────┤
        (can run in parallel with Step 1)               │
                                                        ▼
Step 3: Embedding Calibration ─────────────────────────┤
        (requires Step 1 outputs)                       │
                                                        ▼
Step 4: Velocity Anomaly ──────────────────────────────┤
        (requires Steps 1 + 3)                          │
                                                        │
Step 5: Benchmark Comparison ──────────────────────────┤
        (requires Steps 1 + 2 + 4;                      │
         CHIRPS download can start with Step 1)         │
                                                        ▼
Step 6: Synthesis ─────────────────────────────────────┘
        (requires all previous steps)
```

**Estimated timeline:** Steps 1-2 can run in parallel (~3-5 days). Steps 3-4 are the analytical core (~5-7 days). Step 5 is ~3-4 days. Step 6 is ~2-3 days. Total: ~2-3 weeks of focused work for the complete MVP.