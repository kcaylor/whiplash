# Research: GLDAS Data Acquisition and Dekadal Processing

**Date**: 2026-02-26
**Feature**: 001-gldas-dekadal-pipeline

## Summary

This document captures research findings and technical decisions for the GLDAS-2.1 soil moisture data acquisition pipeline.

---

## Decision 1: GLDAS Product Selection

**Decision**: Use GLDAS-2.1 Noah 3-hourly data (GLDAS_NOAH025_3H v2.1) at 0.25° resolution.

**Rationale**:
- 3-hourly data provides the finest temporal resolution available, which we aggregate to daily then dekadal
- Version 2.1 covers 2000-present with consistent methodology
- 0.25° resolution matches MVP regional analysis needs and scales to full SSA

**Alternatives Considered**:
- GLDAS monthly products: Rejected because dekadal aggregation requires daily inputs
- FLDAS (0.1° Africa-specific): Considered for future scaling but GLDAS preferred for MVP due to wider documentation

---

## Decision 2: Soil Moisture Variables

**Decision**: Extract four variables and compute root-zone composite:
- `SoilMoi0_10cm_inst` (surface, 0-10 cm)
- `SoilMoi10_40cm_inst` (shallow, 10-40 cm)
- `SoilMoi40_100cm_inst` (mid-depth, 40-100 cm)
- `SoilMoi100_200cm_inst` (deep, 100-200 cm)

Root-zone soil moisture = (`SoilMoi10_40cm_inst` + `SoilMoi40_100cm_inst`) / 2 (10-100 cm average)

**Rationale**:
- GLDAS Noah does not provide a pre-computed RootMoist_inst variable
- The 10-100 cm profile captures the primary agricultural root zone
- Units are kg/m² (equivalent to mm water depth), physically meaningful for hydrological analysis

**Alternatives Considered**:
- Full 0-200 cm profile: Too deep for agricultural relevance
- Surface only (0-10 cm): Too shallow, misses root-zone dynamics

---

## Decision 3: Data Access Method

**Decision**: Use `earthaccess` library for authentication and download, followed by local subsetting with xarray.

**Rationale**:
- `earthaccess` handles NASA Earthdata OAuth2 authentication automatically
- Direct download is more reliable than OPeNDAP for 24-year time series (OPeNDAP timeouts on large ranges)
- Local subsetting with xarray allows chunked processing and dask integration

**Alternatives Considered**:
- OPeNDAP remote subsetting: Works well for small requests but unreliable for multi-decade downloads
- GES DISC web interface: Not programmable, unsuitable for reproducible workflows

---

## Decision 4: Authentication Strategy

**Decision**: Use `earthaccess.login(persist=True)` with environment variable fallback.

```python
import earthaccess
import os

if not earthaccess.is_authenticated():
    if os.getenv('EARTHDATA_USERNAME'):
        earthaccess.login()  # Uses env vars
    else:
        earthaccess.login(persist=True)  # Interactive, saves to .netrc
```

**Rationale**:
- Environment variables support CI/CD and headless operation
- `persist=True` saves credentials to .netrc for future sessions
- Avoids storing credentials in code or config files

**Alternatives Considered**:
- Manual .netrc file: Works but less secure than earthaccess session management
- Hardcoded credentials: Security risk, rejected

---

## Decision 5: Download Strategy for 24-Year Time Series

**Decision**: Implement resumable batch download with progress tracking.

**Implementation Pattern**:
1. Search for all granules in date range using `earthaccess.search_data()`
2. Track completed downloads in a JSON progress file
3. Skip already-downloaded files on resume
4. Save progress every 10 files
5. Use single-threaded downloads (NASA rate limits apply)

**Rationale**:
- 24 years × 365 days × 8 files/day ≈ 70,000 files (~280 GB)
- Network interruptions are inevitable; resumability is essential
- NASA allows ~1 request/second; parallel downloads don't significantly speed up

**Alternatives Considered**:
- Parallel downloads: Limited benefit due to rate limiting, adds complexity
- Year-by-year manual downloads: Not reproducible

---

## Decision 6: Dekadal Aggregation Convention

**Decision**: Follow FEWS NET dekadal convention exactly:
- Dekad 1: Days 1-10 of month
- Dekad 2: Days 11-20 of month
- Dekad 3: Days 21-end of month (8-11 days depending on month)

**Timestamp Convention**: Dekad midpoints:
- Dekad 1: Day 5
- Dekad 2: Day 15
- Dekad 3: Day 25 (or 26 for 31-day months)

**Rationale**:
- FEWS NET dekadal convention is standard in African agricultural monitoring
- Variable third dekad length is intentional (maintains monthly alignment)
- Midpoint timestamps allow consistent indexing across months

**Alternatives Considered**:
- Fixed 10-day periods ignoring month boundaries: Misaligns with calendar, complicates interpretation
- Pentadal (5-day): Higher temporal resolution not needed for embedding analysis

---

## Decision 7: Spatial Aggregation Method

**Decision**: Area-weighted mean using cosine(latitude) weighting.

```python
weights = np.cos(np.deg2rad(ds.lat))
weighted_mean = ds.weighted(weights).mean(dim=['lat', 'lon'])
```

**Rationale**:
- Grid cells at different latitudes have different areas (smaller toward poles)
- Cosine weighting corrects for this distortion in equal-angle grids
- xarray's `.weighted()` method provides clean implementation

**Alternatives Considered**:
- Simple arithmetic mean: Biases toward higher latitudes
- Cell-area computation from actual coordinates: More accurate but cosine is sufficient for 2° boxes

---

## Decision 8: Quality Control Bounds

**Decision**: Valid soil moisture range is 0 to 0.5 m³/m³ (volumetric) or 0 to 500 kg/m² (GLDAS units for 1m layer).

**Rationale**:
- GLDAS Noah outputs are in kg/m² (water mass per unit area)
- For 10-40 cm layer (0.3 m thick): max ~150 kg/m² at saturation
- For 40-100 cm layer (0.6 m thick): max ~300 kg/m² at saturation
- Values outside these ranges indicate data issues or masked ocean/lake cells

**Alternatives Considered**:
- No bounds checking: Risk of undetected data issues propagating
- Stricter bounds based on soil type: Requires auxiliary data, deferred to advanced QC

---

## Decision 9: Output File Format

**Decision**: CF-compliant NetCDF-4 with comprehensive metadata.

**Required Attributes**:
- `source`: "GLDAS-2.1 Noah Land Surface Model"
- `institution`: "NASA GES DISC"
- `history`: Processing steps with timestamps
- `Conventions`: "CF-1.8"
- Variable attributes: `units`, `long_name`, `standard_name`

**Rationale**:
- CF conventions ensure interoperability with standard climate analysis tools
- NetCDF-4 supports compression and chunking for efficient access
- Metadata enables data provenance tracking (Constitution Principle I)

**Alternatives Considered**:
- Zarr: Better for cloud storage but less universal tool support
- CSV/Parquet: Inappropriate for gridded data with coordinates

---

## Decision 10: File Organization

**Decision**: One NetCDF file per region containing both spatial fields and regional mean.

```
data/processed/{region_name}_dekadal_sm.nc
  Variables:
    - rootzone_sm(time, lat, lon): Full spatial field
    - surface_sm(time, lat, lon): Full spatial field
    - rootzone_sm_mean(time): Regional area-weighted mean
    - surface_sm_mean(time): Regional area-weighted mean
  Coordinates:
    - time: Dekad midpoint dates
    - lat: Latitude array
    - lon: Longitude array
```

**Rationale**:
- Single file per region simplifies downstream loading
- Preserving spatial fields enables future pixel-level analysis (FR-007)
- Regional means pre-computed for embedding workflows

**Alternatives Considered**:
- Separate files for spatial vs. mean: More files to manage
- Single file for all regions: Unwieldy for independent region processing

---

## Technical References

- GLDAS-2.1 Product Page: https://disc.gsfc.nasa.gov/datasets/GLDAS_NOAH025_3H_2.1/summary
- earthaccess Documentation: https://earthaccess.readthedocs.io/
- FEWS NET Dekadal Convention: https://fews.net/data/dekadal-data
- CF Conventions 1.8: https://cfconventions.org/Data/cf-conventions/cf-conventions-1.8/cf-conventions.html
