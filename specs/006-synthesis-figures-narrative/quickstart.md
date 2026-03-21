# Quickstart: Synthesis Figures and Narrative

**Feature**: 006-synthesis-figures-narrative
**Date**: 2026-03-02

## Prerequisites

1. **Completed notebooks 02–05**: All pre-computed data must exist:
   - `data/processed/{event_id}_dekadal.nc` (3 files)
   - `data/processed/{event_id}_velocity_field.nc` (3 files)
   - `data/processed/{event_id}_chirps_monthly.csv` (3 files)
   - `data/processed/{event_id}_pet_monthly.csv` (3 files, if SPEI needed)
   - `config/events.yaml` and `config/embedding_results.yaml`

2. **Python environment**: All dependencies already in `pyproject.toml` — no new packages needed.

## Development Sequence

### Step 1: Add style configuration and utility functions to src/viz.py

Add `SYNTHESIS_STYLE` dict, `apply_synthesis_style()`, and `add_panel_label()` to the bottom of `src/viz.py`. These are the foundation for all synthesis figures.

**Verify**: `python -c "from src.viz import SYNTHESIS_STYLE; print(SYNTHESIS_STYLE['colors']['drought'])"`

### Step 2: Add sub-panel renderer functions to src/viz.py

Add `plot_attractor_3d_panel()`, `plot_timeseries_metrics_panel()`, and `plot_detection_bar_panel()`. These render individual panels onto provided axes.

**Verify**: Unit tests in `tests/unit/test_viz_synthesis.py`

### Step 3: Add composite figure functions to src/viz.py

Add `plot_conceptual_framework()`, `plot_proof_of_concept()`, `plot_seasonal_discrimination()`, and `plot_geographic_context()`. Each composes sub-panel renderers into a complete figure.

**Verify**: Unit tests confirm each function returns `(fig, axes)` with correct panel count.

### Step 4: Add narrative export utility

Add `export_narrative()` function to `src/viz.py` (or a small helper module).

**Verify**: Unit test with a mock notebook JSON.

### Step 5: Create notebook 06_synthesis_figures.ipynb

Build the synthesis notebook with cells that:
1. Load all pre-computed data into event bundles
2. Generate each composite figure and save via `save_figure()`
3. Write the narrative in tagged markdown cells
4. Export the narrative to `docs/synthesis_narrative.md`

**Verify**: `jupyter nbconvert --execute notebooks/06_synthesis_figures.ipynb` completes without error and produces 4 figure pairs (PNG + PDF) plus the narrative markdown.

### Step 6: Write unit tests

Add `tests/unit/test_viz_synthesis.py` covering:
- Style config completeness
- Panel label placement
- Each composite figure function returns valid figure/axes
- Narrative export extracts tagged cells correctly

**Verify**: `pytest tests/unit/test_viz_synthesis.py -v`

## Quick Validation

After implementation, run this checklist:

```bash
# 1. Run tests
pytest tests/unit/test_viz_synthesis.py -v

# 2. Execute the notebook
jupyter nbconvert --to notebook --execute notebooks/06_synthesis_figures.ipynb

# 3. Check figure outputs exist
ls figures/png/fig{1,2,3,4}_*.png
ls figures/pdf/fig{1,2,3,4}_*.pdf

# 4. Check narrative
wc -w docs/synthesis_narrative.md   # Should be 2500-3500

# 5. Verify colorblind safety (manual)
# Open figures in a colorblind simulator (e.g., Coblis)
```
