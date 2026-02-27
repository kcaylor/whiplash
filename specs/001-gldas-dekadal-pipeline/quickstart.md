# Quickstart: GLDAS Data Acquisition and Dekadal Processing

**Feature**: 001-gldas-dekadal-pipeline
**Time to Complete**: ~15 minutes (plus download time)

---

## Prerequisites

1. **Python 3.11+** installed
2. **NASA Earthdata account** (free): https://urs.earthdata.nasa.gov/users/new
3. **Git** for cloning the repository

---

## Step 1: Clone and Install

```bash
# Clone the repository
git clone <repository-url>
cd whiplash

# Create virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -e .
```

---

## Step 2: Configure NASA Earthdata Credentials

Option A: Environment variables (recommended for scripts)
```bash
export EARTHDATA_USERNAME="your_username"
export EARTHDATA_PASSWORD="your_password"
```

Option B: Interactive login (credentials saved to ~/.netrc)
```python
import earthaccess
earthaccess.login(persist=True)
```

---

## Step 3: Define Your Region

Edit `config/events.yaml` to add your region of interest:

```yaml
# config/events.yaml
my_region:
  lat_min: -2.0
  lat_max: 2.0
  lon_min: 36.0
  lon_max: 40.0
  description: "My test region in East Africa"
```

---

## Step 4: Run the Pipeline

Open and run the data acquisition notebook:

```bash
jupyter notebook notebooks/01_data_acquisition.ipynb
```

Or run programmatically:

```python
from src.data_utils import (
    authenticate_earthdata,
    download_gldas_region,
    aggregate_to_daily,
    aggregate_to_dekadal,
    compute_rootzone_sm,
    compute_regional_mean,
    save_to_netcdf,
    load_region_config
)
from pathlib import Path

# 1. Authenticate
authenticate_earthdata()

# 2. Load region configuration
regions = load_region_config("config/events.yaml")
region = regions["my_region"]

# 3. Download GLDAS data (this takes time depending on date range)
raw_dir = download_gldas_region(
    region_config=region,
    date_range=("2020-01-01", "2020-12-31"),
    output_dir="data/raw/my_region"
)

# 4. Process: 3-hourly -> daily -> dekadal
import xarray as xr
ds = xr.open_mfdataset(str(raw_dir / "*.nc4"), combine="by_coords")
daily = aggregate_to_daily(ds)
dekadal = aggregate_to_dekadal(daily)

# 5. Compute root-zone soil moisture
rootzone = compute_rootzone_sm(dekadal)

# 6. Compute regional mean
regional_mean = compute_regional_mean(rootzone)

# 7. Save results
output_ds = xr.Dataset({
    "rootzone_sm": rootzone,
    "rootzone_sm_mean": regional_mean
})
save_to_netcdf(output_ds, "data/processed/my_region_dekadal_sm.nc", region, {})
```

---

## Step 5: Verify Output

Check that the output file exists and has expected structure:

```python
import xarray as xr

ds = xr.open_dataset("data/processed/my_region_dekadal_sm.nc")
print(ds)

# Expected output:
# Dimensions:          (time: 36, lat: 8, lon: 16)
# Coordinates:
#   * time             (time) datetime64[ns] ...
#   * lat              (lat) float64 ...
#   * lon              (lon) float64 ...
# Data variables:
#     rootzone_sm      (time, lat, lon) float32 ...
#     rootzone_sm_mean (time) float32 ...
```

---

## Expected Results

For a 1-year period (2020):
- **36 dekads** (3 per month × 12 months)
- **~8 lat × 16 lon** grid cells for a 2°×2° region at 0.25° resolution
- **Root-zone values**: typically 50-250 kg/m² for African regions

---

## Troubleshooting

### Authentication fails
```
AuthenticationError: Unable to authenticate with NASA Earthdata
```
- Verify your Earthdata username/password at https://urs.earthdata.nasa.gov
- Check that environment variables are set correctly
- Try interactive login: `earthaccess.login(persist=True)`

### Download hangs or times out
- Check network connectivity
- Reduce date range for testing
- The pipeline supports resume; rerun and it will skip completed files

### Missing variables in output
- Verify GLDAS product has the expected variable names
- Check `variables` parameter in download function

---

## Next Steps

1. **Add more regions**: Edit `config/events.yaml` with additional regions
2. **Generate QC figures**: Run remaining cells in the notebook
3. **Proceed to embedding**: Use output files with notebook `03_embedding_calibration.ipynb`

---

## File Locations

| Type | Location |
|------|----------|
| Configuration | `config/events.yaml`, `config/params.yaml` |
| Raw downloads | `data/raw/{region_name}/` (gitignored) |
| Processed data | `data/processed/{region_name}_dekadal_sm.nc` |
| QC figures | `figures/png/`, `figures/pdf/` |
| Pipeline notebook | `notebooks/01_data_acquisition.ipynb` |
