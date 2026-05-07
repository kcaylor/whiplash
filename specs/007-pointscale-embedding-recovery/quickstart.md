# Quickstart: Point-Scale Embedding Recovery

**Date**: 2026-04-14
**Audience**: Researcher running the diagnostic for the first time.

## Prerequisites

1. Existing whiplash environment installed (`pyproject.toml`).
2. NASA Earthdata credentials configured (same as notebook 01).
3. Existing dekadal regional NetCDFs present in `data/processed/` for all three event regions.
4. ~50 GB of free disk space for raw 3-hourly data staging.

## End-to-End Walkthrough

### Step 1 — Cell selection (cheap, run once)

```python
from src.diagnostics import select_cells_stratified
from pathlib import Path
import yaml

regions = ["east_africa_2010_2011", "southern_africa_2015_2017", "east_africa_2019_2020"]
selection = {"metadata": {...}, "regions": {}}
for region_id in regions:
    cells = select_cells_stratified(
        region_id=region_id,
        regional_dekadal_path=Path(f"data/processed/{region_id}_dekadal.nc"),
        cells_per_tercile=3,
        seed=42,
    )
    selection["regions"][region_id] = {"cells": [c.to_dict() for c in cells], ...}

Path("config/pointcell_selection.yaml").write_text(yaml.safe_dump(selection))
```

**Verify**: open `config/pointcell_selection.yaml` and confirm 6-9 cells per region with balanced tercile coverage.

### Step 2 — Download 3-hourly data (slow, run overnight)

```python
from src.data_utils import download_gldas_3hourly_pointcells

selection = yaml.safe_load(Path("config/pointcell_selection.yaml").read_text())
all_cells = [c for region in selection["regions"].values() for c in region["cells"]]

download_gldas_3hourly_pointcells(
    cells=all_cells,
    start_date="2001-01-01",
    end_date="2024-12-31",
    raw_dir=Path("data/raw/gldas_pointcells/"),
    chunk_by_year=True,  # bounds disk usage
)
```

**Expected runtime**: 8-16 hours depending on network.
**Verify**: one NetCDF per cell at `data/raw/gldas_pointcells/{cell_id}_3hourly.nc`, ~5 MB each.

### Step 3 — Run the full diagnostic (CPU-bound, run during business day)

```python
from src.diagnostics import run_full_diagnostic

results_df = run_full_diagnostic(
    selection_yaml=Path("config/pointcell_selection.yaml"),
    raw_dir=Path("data/raw/gldas_pointcells/"),
    processed_dir=Path("data/processed/pointcells/"),
)
results_df.to_parquet("data/processed/pointcells/results.parquet")
```

The function persists incrementally — if it crashes mid-loop, re-running picks up where it left off (skips combinations whose CalibrationResult already exists).

**Expected runtime**: ~250 calibration runs × ~1-3 minutes each ≈ 4-12 hours total.
**Verify**: `results.parquet` has ~252 rows; spot-check a row to confirm all fields populated.

### Step 4 — Build figures and summary

```python
from src.diagnostics import build_diagnostic_summary
from src.viz import diagnostic_heatmap, diagnostic_synthesis_figure
import pandas as pd

results_df = pd.read_parquet("data/processed/pointcells/results.parquet")
summaries = [build_diagnostic_summary(results_df, r) for r in regions]

for s in summaries:
    diagnostic_heatmap(s, output_dir=Path("figures/png/"), region_id=s.region_id)

diagnostic_synthesis_figure(summaries, output_dir=Path("figures/png/"))
```

**Verify**: 4 PNG/PDF pairs in `figures/png/` and `figures/pdf/` (one per region + one synthesis).

### Step 5 — Write the interpretation memo

Open `docs/pointscale_diagnostic_memo.md` (template scaffold provided by task list) and fill in:

- **Headline finding**: did E rise above 1 anywhere? Did nonlinearity get confirmed anywhere?
- **Trends across spatial scale**: does smaller scale → higher E? Monotonic or sharp threshold?
- **Trends across temporal resolution**: does finer resolution → higher E? Trade-off with series length?
- **Cross-cell consistency**: are results uniform within a region or driven by outlier cells?
- **Researcher's assessment**: viability of attractor methodology given these results. Recommended next steps. (No automated verdict — see clarification Q4.)

## Smoke-Test (Faster Variant)

For initial debugging without committing to the full 24-hour run:

1. In Step 1, set `cells_per_tercile=1` (3 cells per region, 9 total).
2. In Step 2, restrict to a 5-year window (e.g., `start_date="2010-01-01"`, `end_date="2014-12-31"`).
3. In Step 3, restrict `spatial_scales=("single", "regional")` and `temporal_resolutions=("daily", "dekadal")`.

Expected smoke-test runtime: ~2 hours end-to-end. Validates the pipeline before the full run.

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| `download_gldas_3hourly_pointcells` hangs on auth | Stale earthaccess token | Re-run `earthaccess.login()` in the notebook |
| Per-cell NetCDF missing for a year | Granule download failure | Re-run Step 2; the function is idempotent (skips existing files) |
| `optimize_embedding` errors with "insufficient length" | Cell has too much missing data at daily resolution | Investigate `pct_missing` for that CellTimeSeries; raise threshold in cell selection if multiple cells affected |
| Calibration runtime budget exceeded | Series too long at daily resolution + high E | Verify pyEDM is using `numProcess=1` (current behavior); consider downsampling daily to every-2-days as last resort (document deviation) |
| All cells still yield E=1 | The hypothesis under test (smoothing causes E=1) was wrong | Document this finding faithfully in the memo — that itself is a valid scientific result and the input to Feature 008 (multivariate embedding) |
