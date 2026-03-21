# Research: Synthesis Figures and Narrative

**Feature**: 006-synthesis-figures-narrative
**Date**: 2026-03-02

## R1: Colorblind-Safe Palette Strategy

**Decision**: Use an Okabe-Ito-derived palette with project-specific semantic mapping, defined as a centralized `STYLE` dictionary in `src/viz.py`.

**Rationale**: The existing `src/viz.py` uses hardcoded hex colors scattered across 20+ functions with no shared palette. This feature introduces a centralized style config that:
- Maps semantic roles (drought, flood, whiplash, normal) to specific colors
- Ensures colorblind safety (Okabe-Ito avoids red-green ambiguity)
- Can be imported by any notebook or function

**Semantic color mapping**:
| Role | Okabe-Ito Color | Hex | Usage |
|------|----------------|-----|-------|
| Drought | Orange | `#E69F00` | Drought period shading, drought annotations |
| Flood | Blue | `#0072B2` | Flood period shading, flood annotations |
| Whiplash event | Vermillion | `#D55E00` | Event trajectory highlight, whiplash spikes |
| Normal / background | Gray | `#999999` | Non-event years, reference lines |
| Normal comparison year | Sky blue | `#56B4E9` | Control year trajectory |
| Velocity metric | Bluish green | `#009E73` | Whiplash index line |
| SPI/conventional | Reddish purple | `#CC79A7` | SPI line, conventional method markers |
| SM time series | Black | `#000000` | Primary time series line |
| Climatology reference | Gray dashed | `#999999` | Climatological envelope |

**Alternatives considered**:
- Seaborn palettes: Good but not optimized for the specific drought/flood semantic mapping needed
- Existing project colors: Not colorblind-safe (uses red `#d1495b` and green `#2a9d8f` which are problematic for deuteranopia)
- Viridis-based: Excellent for continuous data but doesn't map well to categorical drought/flood semantics

## R2: Multi-Panel Figure Composition with Matplotlib

**Decision**: Use `matplotlib.gridspec.GridSpec` with nested `GridSpecFromSubplotSpec` for complex layouts. Use `fig.add_subplot()` for 3D panels (Axes3D) and standard 2D panels in the same figure.

**Rationale**: The proof-of-concept figure (Figure 2) requires mixing 3D attractor plots with 2D time series and bar charts in a 3×3 grid. `GridSpec` provides the flexibility to:
- Control row heights and column widths independently
- Mix 3D and 2D axes in the same figure
- Add colorbars and annotations without disturbing layout

**Key patterns**:
- Figure 2 (3×3): `GridSpec(3, 3, ...)` with `projection='3d'` for column 1
- Figure 1 (conceptual): `GridSpec(1, 3, ...)` or `subplot_mosaic` for asymmetric panels
- Figure 3 (stacked): `GridSpec(2, 1, ...)` with shared x-axis
- Figure 4 (map): Single `GeoAxes` via cartopy

**Alternatives considered**:
- `plt.subplots()`: Too rigid for mixed 2D/3D layouts
- `subplot_mosaic`: Doesn't support `projection='3d'`; useful only for Figure 1 if all panels are 2D
- Separate figures stitched in post: Loses vector quality, harder to maintain alignment

## R3: Conceptual Framework Figure (Figure 1) — Data Approach

**Decision**: Use real data from the clearest event (`east_africa_2010_2011`) with schematic annotations overlaid. Panel A uses the dekadal SM time series with matplotlib arrows and text annotations. Panel B uses `reconstruct_attractor()` with E=3 for visual clarity. Panel C is a schematic constructed from the actual velocity decomposition (v_expected, v_observed, dv) at a single representative timestep.

**Rationale**: Real data with annotations is more convincing than synthetic curves and requires no fabrication of examples. East Africa 2010-2011 has the strongest drought-to-flood signal and longest event catalog. Using E=3 for the attractor (regardless of calibrated E=1) provides the 3D visual needed for the conceptual figure.

**Alternatives considered**:
- Fully synthetic data: Cleaner but less credible; audience may question whether real data looks this clean
- Southern Africa event: Longer transition window makes the "whiplash" concept less visually dramatic
- E=1 (calibrated): Only 1D, no attractor structure to visualize; E=3 shows the concept even if linear dynamics dominate

## R4: Seasonal Discrimination Event Selection (Figure 3)

**Decision**: Programmatically select the event with the highest ratio of (conventional false positive rate on normal onsets) to (velocity false positive rate on normal onsets). Use `compare_methods()` output — specifically `seasonal_false_positive_count` — to rank events. The event where the velocity method has the fewest seasonal false positives while SPI has the most is the best candidate.

**Rationale**: The seasonal discrimination figure's power comes from showing that the velocity method does NOT fire on normal seasonal transitions while SPI does. The event with the greatest contrast makes the strongest visual argument.

**Implementation**: Load `comparison_df` from `compare_methods()`, compute `spi_fp - velocity_fp` per event, select the event with the maximum difference.

**Alternatives considered**:
- Manual selection: Fragile; changes if data is reprocessed
- All events overlaid: Too cluttered for a single "killer figure"
- Threshold-based filtering: Over-complicated for 3 events

## R5: Narrative Generation Approach

**Decision**: Write the narrative as markdown cells in the synthesis notebook. Programmatically insert computed values (event metrics, detection rates, lead times) into template strings within the cells. Export the final narrative by concatenating all markdown cells tagged with a `# NARRATIVE` comment into a single `.md` file.

**Rationale**: This keeps the narrative co-located with the figures that illustrate it, allows Jupyter's markdown rendering for preview, and produces a clean exported document. The researcher can edit prose directly in the notebook and re-export.

**Implementation**: A helper function `export_narrative()` reads the notebook's own `.ipynb` JSON, extracts markdown cells with a specific tag, and writes them to `docs/synthesis_narrative.md`.

**Alternatives considered**:
- Jinja2 templates: Over-engineered for a single document; adds a dependency
- Pure static markdown file: No computed values; requires manual updates when data changes
- Separate markdown file with includes: Splits the narrative from its figures; harder to maintain

## R6: Existing viz.py Function Reuse Strategy

**Decision**: The synthesis figures compose existing `src/viz.py` functions as sub-panel renderers, passing an `ax` parameter where the existing functions accept one, and creating wrapper functions where they don't.

**Functions directly reusable** (accept `ax` or return `fig, ax`):
- `plot_attractor_3d()` — returns `(fig, ax)`; for Figure 2, need to render onto a provided Axes3D
- `plot_region_map()` — returns `(fig, ax)`; for Figure 4, need to render onto a provided GeoAxes

**Functions requiring adaptation**:
- `plot_money_figure()` — creates its own 3-panel figure; need to extract panel-level logic into a reusable helper
- `plot_method_comparison_dashboard()` — creates its own 5-panel figure; need to extract the detection timeline bar (panel 4) into a standalone function
- `plot_detection_summary()` — standalone, can be called directly but Figure 2 column 3 needs a per-event bar not the full heatmap

**Strategy**: Add new functions that accept `ax` parameters for sub-panel rendering. Do not modify existing functions (backward compatibility with notebooks 02–05).

**New functions needed in src/viz.py**:
1. `SYNTHESIS_STYLE` — dict constant with the centralized palette, font sizes, line weights
2. `apply_synthesis_style(ax)` — apply common styling (fonts, grid, spine cleanup) to an axis
3. `add_panel_label(ax, label)` — add bold (a), (b), (c) label to top-left
4. `plot_conceptual_framework(event, ts, velocity_ds, embedding_params)` — Figure 1
5. `plot_proof_of_concept(events, datasets)` — Figure 2
6. `plot_seasonal_discrimination(event_id, whiplash_ts, spi_ts, event)` — Figure 3
7. `plot_geographic_context(events)` — Figure 4
8. `plot_attractor_3d_panel(ax, coordinates, time_index, ...)` — render attractor onto existing Axes3D
9. `plot_timeseries_metrics_panel(ax, sm_ts, velocity_ds, climatology, event)` — render SM + speed ratio + whiplash onto stacked axes
10. `plot_detection_bar_panel(ax, classifications, event)` — render method detection timeline onto a single axis
