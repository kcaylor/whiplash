# whiplash Development Guidelines

Auto-generated from all feature plans. Last updated: 2026-02-26

## Active Technologies
- Python 3.11+ + xarray, dask, numpy, matplotlib, cartopy, pyyaml, requests (for CHIRPS access) (002-event-catalog)
- YAML (config/events.yaml), NetCDF (CHIRPS data cache), Jupyter notebooks (002-event-catalog)
- Python 3.11+ + pyEDM ≥ 2.0.0, xarray, dask, numpy, pandas, matplotlib (mpl_toolkits.mplot3d), pyyaml (003-embedding-calibration)
- YAML (config), NetCDF (skill curves), PNG/PDF (figures) (003-embedding-calibration)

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
- 003-embedding-calibration: Added Python 3.11+ + pyEDM ≥ 2.0.0, xarray, dask, numpy, pandas, matplotlib (mpl_toolkits.mplot3d), pyyaml
- 002-event-catalog: Added Python 3.11+ + xarray, dask, numpy, matplotlib, cartopy, pyyaml, requests (for CHIRPS access)

- 001-gldas-dekadal-pipeline: Added Python 3.11+ + xarray, dask, numpy, earthaccess, matplotlib, cartopy, pyyaml

<!-- MANUAL ADDITIONS START -->
<!-- MANUAL ADDITIONS END -->
