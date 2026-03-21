# Data Model: Synthesis Figures and Narrative

**Feature**: 006-synthesis-figures-narrative
**Date**: 2026-03-02

## Entities

### 1. Synthesis Style Configuration

A centralized dictionary defining the visual language shared across all composite figures.

| Field | Type | Description |
|-------|------|-------------|
| `colors.drought` | hex string | Warm tone for drought periods (`#E69F00`) |
| `colors.flood` | hex string | Cool tone for flood periods (`#0072B2`) |
| `colors.whiplash` | hex string | Vermillion for whiplash events (`#D55E00`) |
| `colors.normal` | hex string | Gray for non-event periods (`#999999`) |
| `colors.control_year` | hex string | Sky blue for normal comparison year (`#56B4E9`) |
| `colors.velocity_metric` | hex string | Bluish green for velocity index (`#009E73`) |
| `colors.conventional` | hex string | Reddish purple for SPI/conventional (`#CC79A7`) |
| `colors.timeseries` | hex string | Black for primary time series (`#000000`) |
| `colors.climatology` | hex string | Gray for climatology reference (`#999999`) |
| `fonts.label_size` | int | Font size for axis labels (9) |
| `fonts.title_size` | int | Font size for panel titles (12) |
| `fonts.tick_size` | int | Font size for tick labels (8) |
| `fonts.panel_label_size` | int | Font size for (a), (b), (c) labels (14) |
| `fonts.family` | string | Font family ("sans-serif") |
| `lines.primary_width` | float | Line width for primary data (1.0) |
| `lines.reference_width` | float | Line width for reference/climatology (0.8) |
| `lines.reference_style` | string | Line style for reference ("--") |

**Validation**: All color values must be valid hex strings. Font sizes must be positive integers.

### 2. Event Dataset Bundle

The collection of pre-computed data for a single event, loaded from notebooks 02–05 outputs.

| Field | Source | Type | Description |
|-------|--------|------|-------------|
| `event` | `config/events.yaml` | dict | Event metadata (region, periods, comparison year) |
| `sm_ts` | `data/processed/{id}_dekadal.nc` | `xr.DataArray` | Dekadal soil moisture time series (620 timesteps) |
| `velocity_ds` | `data/processed/{id}_velocity_field.nc` | `xr.Dataset` | Full velocity field (13 variables) |
| `climatology` | computed from `velocity_ds` | `pd.DataFrame` | Seasonal velocity climatology (36 dekads) |
| `whiplash_flags` | computed from `velocity_ds` + `climatology` | `pd.Series` | Boolean whiplash classification |
| `spi_df` | computed from `{id}_chirps_monthly.csv` | `pd.DataFrame` | SPI-1, SPI-3, SPI-6 monthly series |
| `spei_df` | computed from precip + PET CSVs | `pd.DataFrame` | SPEI-1, SPEI-3, SPEI-6 monthly series |
| `percentile_output` | computed from `sm_ts` | dict | Percentile classification and values |
| `comparison_df` | computed via `compare_methods()` | `pd.DataFrame` | Method comparison results |
| `coordinates` | computed via `reconstruct_attractor()` | `np.ndarray` | E-dimensional delay embedding (shape N×E) |
| `attractor_time` | computed via `reconstruct_attractor()` | `pd.DatetimeIndex` | Time index aligned to attractor |
| `embedding_params` | `config/embedding_results.yaml` | dict | Calibrated E, tau, theta per region |

**Identity**: Each bundle is identified by the event `id` field (e.g., `east_africa_2010_2011`).

**Lifecycle**: Read-only. All fields are loaded from pre-computed outputs; nothing is re-computed except lightweight derived products (climatology, whiplash flags, SPI/SPEI from existing CSVs).

### 3. Composite Figure

A multi-panel matplotlib figure assembled from one or more event dataset bundles.

| Field | Type | Description |
|-------|------|-------------|
| `figure_id` | string | Identifier: `fig1_conceptual_framework`, `fig2_proof_of_concept`, `fig3_seasonal_discrimination`, `fig4_geographic_context` |
| `fig` | `plt.Figure` | Matplotlib figure object |
| `axes` | list/dict of `plt.Axes` | Panel axes (may include Axes3D and GeoAxes) |
| `events_used` | list of string | Event IDs contributing to this figure |
| `png_path` | `Path` | Output path for raster export |
| `pdf_path` | `Path` | Output path for vector export |

**Lifecycle**: Created → populated with data → styled → saved → closed.

### 4. Narrative Memo

A structured markdown document exported from the notebook.

| Field | Type | Description |
|-------|------|-------------|
| `sections` | list of (heading, body) | Five sections: problem, framework, results, comparison, implications |
| `word_count` | int | Total word count across all sections (target: 2,500–3,500) |
| `figure_references` | list of string | Figure filenames referenced in text |
| `output_path` | `Path` | Export path (`docs/synthesis_narrative.md`) |

**Validation**: Word count within range. All four figure IDs referenced. All five section headings present.

## Relationships

```
Event Record (config/events.yaml)
    │
    ├── 1:1 ──→ Dekadal SM (data/processed/{id}_dekadal.nc)
    ├── 1:1 ──→ Velocity Field (data/processed/{id}_velocity_field.nc)
    ├── 1:1 ──→ Monthly Precip CSV (data/processed/{id}_chirps_monthly.csv)
    ├── 1:1 ──→ Monthly PET CSV (data/processed/{id}_pet_monthly.csv)
    └── 1:1 ──→ Embedding Params (config/embedding_results.yaml[id])
         │
         └── all bundled into ──→ Event Dataset Bundle
                                     │
                                     ├── N:1 ──→ Composite Figure (Fig 2 uses all 3 bundles)
                                     ├── 1:1 ──→ Composite Figure (Fig 1 uses 1 bundle)
                                     ├── 1:1 ──→ Composite Figure (Fig 3 uses 1 bundle, auto-selected)
                                     └── N:1 ──→ Composite Figure (Fig 4 uses region info from all 3)

Synthesis Style Config ──→ applied to all Composite Figures

All Composite Figures + Event results ──→ Narrative Memo
```
