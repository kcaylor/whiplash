# whiplash Development Guidelines

Auto-generated from all feature plans. Last updated: 2026-02-26

## Active Technologies
- Python 3.11+ + xarray, dask, numpy, matplotlib, cartopy, pyyaml, requests (for CHIRPS access) (002-event-catalog)
- YAML (config/events.yaml), NetCDF (CHIRPS data cache), Jupyter notebooks (002-event-catalog)
- Python 3.11+ + pyEDM ≥ 2.0.0, xarray, dask, numpy, pandas, matplotlib (mpl_toolkits.mplot3d), pyyaml (003-embedding-calibration)
- YAML (config), NetCDF (skill curves), PNG/PDF (figures) (003-embedding-calibration)
- Python 3.11+ + pyEDM ≥2.0.0, xarray, dask, numpy, pandas, matplotlib, cartopy, pyyaml (all existing in pyproject.toml) (004-velocity-whiplash-metric)
- NetCDF (CF-compliant) for velocity fields, YAML for configuration (existing patterns) (004-velocity-whiplash-metric)
- Python 3.11+ + scipy.stats (gamma, fisk, norm), xarray, numpy, pandas, matplotlib (all existing or transitive) (005-conventional-benchmark)
- In-memory DataFrames for indices; NetCDF for downloaded CHIRPS/GLDAS data; PNG/PDF for figures (005-conventional-benchmark)
- Python 3.11+ + matplotlib (gridspec, subplot_mosaic), cartopy, numpy, pandas, xarray, pyyaml — all already in pyproject.toml (006-synthesis-figures-narrative)
- Pre-computed NetCDF (velocity fields, dekadal SM), CSV (monthly precip/PET), YAML (events, embedding results) — read-only (006-synthesis-figures-narrative)

- Python 3.11+ + xarray, dask, numpy, earthaccess, matplotlib, cartopy, pyyaml (001-gldas-dekadal-pipeline)

## Project Structure

```text
src/
tests/
```

## Commands

cd src [ONLY COMMANDS FOR ACTIVE TECHNOLOGIES][ONLY COMMANDS FOR ACTIVE TECHNOLOGIES] pytest [ONLY COMMANDS FOR ACTIVE TECHNOLOGIES][ONLY COMMANDS FOR ACTIVE TECHNOLOGIES] ruff check .

## Code Style

Python 3.11+: Follow standard conventions

## Recent Changes
- 006-synthesis-figures-narrative: Added Python 3.11+ + matplotlib (gridspec, subplot_mosaic), cartopy, numpy, pandas, xarray, pyyaml — all already in pyproject.toml
- 005-conventional-benchmark: Added Python 3.11+ + scipy.stats (gamma, fisk, norm), xarray, numpy, pandas, matplotlib (all existing or transitive)
- 004-velocity-whiplash-metric: Added Python 3.11+ + pyEDM ≥2.0.0, xarray, dask, numpy, pandas, matplotlib, cartopy, pyyaml (all existing in pyproject.toml)


<!-- MANUAL ADDITIONS START -->
<!-- MANUAL ADDITIONS END -->
