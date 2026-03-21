# Contract: Synthesis Visualization API

**Feature**: 006-synthesis-figures-narrative
**Date**: 2026-03-02
**Module**: `src/viz.py` (extended)

## Style Configuration

### `SYNTHESIS_STYLE`

Module-level dictionary constant defining the shared visual language.

```python
SYNTHESIS_STYLE: dict
```

**Structure**:
- `colors`: dict mapping semantic role names to hex color strings
- `fonts`: dict with `label_size`, `title_size`, `tick_size`, `panel_label_size`, `family`
- `lines`: dict with `primary_width`, `reference_width`, `reference_style`

**Usage**: Imported by any function or notebook that needs consistent styling.

---

### `apply_synthesis_style(ax) -> None`

Apply common styling to a matplotlib Axes: set font family, remove grid lines, clean spines.

**Parameters**:
| Name | Type | Required | Description |
|------|------|----------|-------------|
| `ax` | `plt.Axes` | yes | Target axes to style |

---

### `add_panel_label(ax, label, loc) -> None`

Add a bold panel label (e.g., "(a)") to the top-left corner of an axes.

**Parameters**:
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| `ax` | `plt.Axes` | yes | — | Target axes |
| `label` | `str` | yes | — | Label text, e.g. `"(a)"` |
| `loc` | `str` | no | `"upper left"` | Location: `"upper left"`, `"upper right"` |

---

## Composite Figure Functions

### `plot_conceptual_framework(event, sm_ts, velocity_ds, embedding_params, E_display) -> (Figure, dict[str, Axes])`

Generate Figure 1: 3-panel conceptual framework schematic.

**Parameters**:
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| `event` | `dict` | yes | — | Event record from events.yaml |
| `sm_ts` | `xr.DataArray` | yes | — | Dekadal SM with `time` coord |
| `velocity_ds` | `xr.Dataset` | yes | — | Velocity field dataset |
| `embedding_params` | `dict` | yes | — | Dict with `optimal_E`, `optimal_tau` |
| `E_display` | `int` | no | `3` | Embedding dimension for attractor visualization |

**Returns**: `(fig, axes_dict)` where `axes_dict` has keys `"a"`, `"b"`, `"c"`.

**Panels**:
- (a): Annotated SM time series with "normal onset" and "whiplash event" arrows
- (b): 3D attractor colored by season with velocity arrows
- (c): Velocity anomaly decomposition with whiplash metric inset

---

### `plot_proof_of_concept(event_bundles, comparison_df) -> (Figure, ndarray[Axes])`

Generate Figure 2: multi-panel proof-of-concept figure (3 rows × 3 columns).

**Parameters**:
| Name | Type | Required | Description |
|------|------|----------|-------------|
| `event_bundles` | `dict[str, dict]` | yes | Event ID → bundle dict with keys: `event`, `sm_ts`, `velocity_ds`, `climatology`, `coordinates`, `attractor_time`, `spi_df`, `classifications` |
| `comparison_df` | `pd.DataFrame` | yes | Output of `compare_methods()` |

**Returns**: `(fig, axes)` where `axes` is a 3×3 array of Axes objects.

**Layout** (per row = one event):
- Column 1: 3D attractor — event year in vermillion, control year in sky blue, other years in gray
- Column 2: Stacked time series — SM, speed ratio, whiplash index for ±1.5 year window
- Column 3: Detection timeline — horizontal bars showing when each method detects the event

---

### `plot_seasonal_discrimination(event_id, sm_ts, velocity_ds, spi_series, whiplash_flags, spi_flags, event) -> (Figure, list[Axes])`

Generate Figure 3: seasonal discrimination comparison over 10+ years.

**Parameters**:
| Name | Type | Required | Description |
|------|------|----------|-------------|
| `event_id` | `str` | yes | Selected event ID |
| `sm_ts` | `xr.DataArray` | yes | Full dekadal SM time series |
| `velocity_ds` | `xr.Dataset` | yes | Full velocity field dataset |
| `spi_series` | `pd.Series` | yes | SPI-3 monthly series (full record) |
| `whiplash_flags` | `pd.Series` | yes | Boolean whiplash detection series |
| `spi_flags` | `pd.Series` | yes | Boolean SPI detection series |
| `event` | `dict` | yes | Event record for annotation |

**Returns**: `(fig, [ax_top, ax_bottom])` — two vertically-stacked panels.

**Panels**:
- Top: Whiplash index time series with 2σ threshold, compound event spike highlighted
- Bottom: SPI-3 time series with ±1 threshold, normal onsets and compound event annotated

---

### `plot_geographic_context(events) -> (Figure, GeoAxes)`

Generate Figure 4: Sub-Saharan Africa basemap with event region boxes.

**Parameters**:
| Name | Type | Required | Description |
|------|------|----------|-------------|
| `events` | `list[dict]` | yes | List of event records from events.yaml |

**Returns**: `(fig, ax)` where `ax` is a cartopy GeoAxes.

**Content**: Cartopy basemap (coastlines, borders, land shading) with colored region boxes and event name labels. Text annotations indicating full-scale analysis scope.

---

## Sub-Panel Renderers

### `plot_attractor_3d_panel(ax, coordinates, time_index, highlight_periods, elev, azim) -> Axes`

Render a 3D attractor onto an existing Axes3D (for embedding in composite figures).

**Parameters**: Same as `plot_attractor_3d()` except `ax` is required and no new figure is created.

---

### `plot_timeseries_metrics_panel(axes, sm_ts, velocity_ds, climatology, event) -> list[Axes]`

Render SM + speed ratio + whiplash index onto 3 stacked axes (for Figure 2 column 2).

**Parameters**:
| Name | Type | Required | Description |
|------|------|----------|-------------|
| `axes` | `list[plt.Axes]` | yes | Exactly 3 axes (SM, speed, whiplash) |
| `sm_ts` | `xr.DataArray` | yes | Dekadal SM |
| `velocity_ds` | `xr.Dataset` | yes | Velocity field |
| `climatology` | `pd.DataFrame` | yes | Seasonal climatology |
| `event` | `dict` | yes | Event record for span shading |

---

### `plot_detection_bar_panel(ax, classifications, event) -> Axes`

Render a horizontal bar chart of method detection timelines onto a single axis (for Figure 2 column 3).

**Parameters**:
| Name | Type | Required | Description |
|------|------|----------|-------------|
| `ax` | `plt.Axes` | yes | Target axes |
| `classifications` | `dict[str, pd.Series]` | yes | Method name → boolean detection series |
| `event` | `dict` | yes | Event record for reversal window shading |

---

## Narrative Export

### `export_narrative(notebook_path, output_path, tag) -> Path`

Extract tagged markdown cells from a Jupyter notebook and write to a `.md` file.

**Parameters**:
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| `notebook_path` | `str or Path` | yes | — | Path to the `.ipynb` file |
| `output_path` | `str or Path` | yes | — | Output `.md` file path |
| `tag` | `str` | no | `"NARRATIVE"` | Comment tag to identify narrative cells |

**Returns**: `Path` to the exported file.

**Logic**: Read notebook JSON, filter markdown cells containing `<!-- NARRATIVE -->`, concatenate source lines, write to output path.
