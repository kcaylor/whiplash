# Whiplash: GLDAS Dekadal Soil Moisture Pipeline

Whiplash provides a reproducible workflow to download GLDAS-2.1 soil moisture data, aggregate 3-hourly observations to FEWS NET dekadal means, run quality control, and export analysis-ready NetCDF outputs.

## Requirements

- Python 3.11+
- NASA Earthdata account credentials
- macOS or Linux environment

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Earthdata Authentication

Use either environment variables:

```bash
export EARTHDATA_USERNAME="your_username"
export EARTHDATA_PASSWORD="your_password"
```

or interactive login:

```python
import earthaccess
earthaccess.login(persist=True)
```

## Project Layout

- `config/events.yaml`: Region definitions.
- `config/params.yaml`: Processing parameters.
- `src/data_utils.py`: Download, aggregation, QC, and export logic.
- `src/viz.py`: Publication-style plotting utilities.
- `notebooks/01_data_acquisition.ipynb`: End-to-end implementation notebook.
- `tests/unit/test_data_utils.py`: Unit tests for dekadal aggregation and weighting.

## Notebook Execution Order

1. Run Section 1 to authenticate and download one region.
2. Run Section 2 to aggregate daily and dekadal values.
3. Run Section 3 to produce QC outputs and figures.
4. Run Section 4 to process all regions, combine outputs, and run SC-004 validation logic.

## Data Outputs

- Raw downloads: `data/raw/{region_name}/`
- Regional processed files: `data/processed/{region_name}_dekadal_sm.nc`
- Combined regional file: `data/processed/all_regions_timeseries.nc`
- Figures: `figures/png/*.png` and `figures/pdf/*.pdf`

## Testing

```bash
pytest
```
