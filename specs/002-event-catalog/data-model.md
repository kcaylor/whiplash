# Data Model: Event Catalog

**Branch**: `002-event-catalog` | **Date**: 2026-02-26

## Overview

This document defines the data model for the compound event catalog stored in `config/events.yaml`. The schema is designed to support both human readability and programmatic access while satisfying all functional requirements (FR-001 through FR-012).

---

## Entity Definitions

### Event

The primary entity representing a documented compound drought-to-flood event.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | Yes | Human-readable display name (e.g., "East Africa 2010-2011") |
| `id` | string | Yes | Machine-readable identifier (e.g., "east_africa_2010_2011") |
| `region` | Region | Yes | Geographic bounding box definition |
| `drought_period` | [date, date] | Yes | Start and end dates of drought phase |
| `flood_period` | [date, date] | Yes | Start and end dates of flood phase |
| `transition_window` | [date, date] | Yes | Window encompassing drought end through flood onset |
| `peak_drought_date` | date | Yes | Date of maximum drought severity |
| `peak_flood_date` | date | Yes | Date of maximum flood severity |
| `climate_drivers` | [string] | Yes | List of climate drivers (e.g., ["La Niña", "negative IOD"]) |
| `references` | [Reference] | Yes | Minimum 2 literature references (FR-008) |
| `agricultural_impact` | AgriculturalImpact | Yes | Documented agricultural damage (FR-009) |
| `normal_comparison` | NormalComparison | Yes | Negative control period (FR-010) |

**Validation Rules**:
- `drought_period[0]` < `drought_period[1]` (start before end)
- `flood_period[0]` < `flood_period[1]`
- `drought_period[1]` < `flood_period[0]` (drought ends before flood starts)
- `transition_window` overlaps end of drought and start of flood
- `len(references)` >= 2
- `peak_drought_date` within `drought_period`
- `peak_flood_date` within `flood_period`

---

### Region

Geographic bounding box for spatial subsetting.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `lat_min` | float | Yes | Southern boundary in decimal degrees (-90 to 90) |
| `lat_max` | float | Yes | Northern boundary in decimal degrees |
| `lon_min` | float | Yes | Western boundary in decimal degrees (-180 to 180) |
| `lon_max` | float | Yes | Eastern boundary in decimal degrees |
| `description` | string | No | Brief geographic description |

**Validation Rules**:
- `lat_min` < `lat_max`
- `lon_min` < `lon_max` (for non-antimeridian-crossing regions)
- Box area approximately 2° × 2° to 4° × 4° per FR-004

---

### Reference

Literature citation for traceability.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `citation` | string | Yes | Full citation (author, year, title, journal/source) |
| `url` | string | No | DOI link or URL to source |
| `type` | enum | Yes | One of: "peer-reviewed", "agency-report", "database" |

**Validation Rules**:
- At least one reference per event must be type "peer-reviewed" or "agency-report"
- URLs should be DOI links when available (https://doi.org/...)

---

### AgriculturalImpact

Documentation of agricultural damage from the compound event.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `narrative` | string | Yes | 2-3 sentence description of agricultural impacts |
| `crops_affected` | [string] | Yes | List of affected crops (e.g., ["maize", "sorghum"]) |
| `yield_loss` | string | No | Quantified yield loss if available (e.g., "-70% maize") |
| `ipc_phase` | integer | No | Maximum IPC phase reached (1-5) |
| `population_affected` | integer | No | Number of people affected |

**Validation Rules**:
- `narrative` should be substantive (> 50 characters)
- `ipc_phase` in range [1, 5] if provided
- `population_affected` > 0 if provided

---

### NormalComparison

Negative control period for validation.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `year` | integer | Yes | Calendar year for normal comparison |
| `justification` | string | Yes | Brief explanation of why this year is suitable |

**Validation Rules**:
- `year` within CHIRPS coverage (1981-present)
- `year` should not overlap with any documented event in the same region

---

### CatalogMetadata

Top-level metadata for the catalog file.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `version` | string | Yes | Semantic version of catalog schema |
| `created` | date | Yes | Initial creation date |
| `last_updated` | date | Yes | Most recent update date |
| `curator` | string | Yes | Responsible party for catalog maintenance |

---

## YAML Schema (Complete)

```yaml
# config/events.yaml
# Compound Drought-to-Flood Event Catalog for Whiplash MVP

metadata:
  version: "1.0.0"
  created: "2026-02-26"
  last_updated: "2026-02-26"
  curator: "Whiplash Project"

events:
  - name: "East Africa 2010-2011"
    id: "east_africa_2010_2011"
    region:
      lat_min: -2.0
      lat_max: 6.0
      lon_min: 38.0
      lon_max: 48.0
      description: "Horn of Africa - Southern Somalia focus"
    drought_period: ["2010-07-01", "2011-06-30"]
    flood_period: ["2011-10-01", "2011-12-31"]
    transition_window: ["2011-06-01", "2011-11-30"]
    peak_drought_date: "2011-06-15"
    peak_flood_date: "2011-10-31"
    climate_drivers:
      - "La Niña"
      - "negative IOD"
    references:
      - citation: "Lott et al. (2013). Can the 2011 East African drought be attributed to human-induced climate change? Geophysical Research Letters."
        url: "https://doi.org/10.1002/grl.50235"
        type: "peer-reviewed"
      - citation: "FSNAU/FEWS NET (2013). Mortality among populations of southern and central Somalia affected by severe food insecurity and famine during 2010-2012."
        url: "https://reliefweb.int/report/somalia/mortality-among-populations-southern-and-central-somalia-affected-severe-food"
        type: "agency-report"
    agricultural_impact:
      narrative: "Complete crop failure across southern Somalia with 40-60% livestock mortality. First UN-declared famine since 1984-85, with 258,000 excess deaths including 133,000 children under 5."
      crops_affected:
        - "sorghum"
        - "maize"
        - "cowpea"
      yield_loss: "Near-total failure in southern Somalia"
      ipc_phase: 5
      population_affected: 13000000
    normal_comparison:
      year: 2013
      justification: "Average rainfall year with no documented compound events in the Horn of Africa region"

  - name: "Southern Africa 2015-2017"
    id: "southern_africa_2015_2017"
    region:
      lat_min: -24.0
      lat_max: -15.0
      lon_min: 26.0
      lon_max: 36.0
      description: "Limpopo-Zambezi corridor - Mozambique, Zimbabwe, Malawi focus"
    drought_period: ["2015-10-01", "2016-06-30"]
    flood_period: ["2017-01-01", "2017-03-31"]
    transition_window: ["2016-06-01", "2017-02-28"]
    peak_drought_date: "2016-01-15"
    peak_flood_date: "2017-02-17"
    climate_drivers:
      - "El Niño"
      - "La Niña transition"
    references:
      - citation: "Cuthbert et al. (2019). The El Niño event of 2015-2016: climate anomalies and their impact on groundwater resources in East and Southern Africa. Hydrology and Earth System Sciences, 23, 1751-1762."
        url: "https://doi.org/10.5194/hess-23-1751-2019"
        type: "peer-reviewed"
      - citation: "FEWS NET (March 2016). Illustrating the extent and severity of the 2015-16 drought. Special Report."
        url: "https://fews.net/southern-africa/special-report/march-2016"
        type: "agency-report"
    agricultural_impact:
      narrative: "Worst drought in 35 years caused 70% maize decline in Zimbabwe, 42% in Malawi. Cyclone Dineo and subsequent flooding damaged recovering crops, affecting 40 million people with 23 million requiring humanitarian assistance."
      crops_affected:
        - "maize"
        - "sorghum"
        - "groundnut"
        - "tobacco"
      yield_loss: "-70% maize (Zimbabwe), -42% maize (Malawi)"
      ipc_phase: 4
      population_affected: 40000000
    normal_comparison:
      year: 2014
      justification: "Typical seasonal progression with average rainfall, no major drought or flood events in the region"

  - name: "East Africa 2019-2020"
    id: "east_africa_2019_2020"
    region:
      lat_min: -2.0
      lat_max: 10.0
      lon_min: 36.0
      lon_max: 48.0
      description: "Greater Horn of Africa - Somalia, Kenya, Ethiopia focus"
    drought_period: ["2019-03-01", "2019-06-30"]
    flood_period: ["2019-10-01", "2020-01-31"]
    transition_window: ["2019-06-01", "2019-11-30"]
    peak_drought_date: "2019-05-15"
    peak_flood_date: "2019-11-15"
    climate_drivers:
      - "positive IOD"
    references:
      - citation: "Wainwright et al. (2021). Extreme rainfall in East Africa, October 2019-January 2020 and context under future climate change. Weather, 76, 26-31."
        url: "https://doi.org/10.1002/wea.3824"
        type: "peer-reviewed"
      - citation: "FEWS NET (January 2020). 2019 Short Rains in East Africa Among the Wettest on Historical Record. Special Report."
        url: "https://fews.net/east-africa/special-report/january-2020"
        type: "agency-report"
    agricultural_impact:
      narrative: "MAM 2019 long rains failure followed by OND 2019 flooding (200-400% of normal). 73,000 ha cropland damaged by floods. Wet conditions enabled desert locust outbreak causing estimated $8.5B crop damage across region."
      crops_affected:
        - "maize"
        - "sorghum"
        - "beans"
        - "teff"
      yield_loss: "Variable; locust damage extensive"
      ipc_phase: 3
      population_affected: 3400000
    normal_comparison:
      year: 2018
      justification: "Relatively typical OND season without extreme IOD forcing or major flood events"
```

---

## Relationships

```
┌─────────────┐
│   Catalog   │
│  (events.yaml)
└──────┬──────┘
       │ contains 3-5
       ▼
┌─────────────┐
│    Event    │
└──────┬──────┘
       │
       ├── has 1 ───────► Region
       │
       ├── has 2+ ──────► Reference
       │
       ├── has 1 ───────► AgriculturalImpact
       │
       └── has 1 ───────► NormalComparison
```

---

## Usage Patterns

### Loading Events in Python

```python
import yaml
from pathlib import Path

def load_events(config_path: Path = Path("config/events.yaml")) -> dict:
    """Load event catalog from YAML."""
    with open(config_path) as f:
        catalog = yaml.safe_load(f)
    return catalog

def get_event_by_id(event_id: str, catalog: dict) -> dict | None:
    """Retrieve specific event by ID."""
    for event in catalog["events"]:
        if event["id"] == event_id:
            return event
    return None

def get_region_bounds(event: dict) -> tuple[float, float, float, float]:
    """Extract region bounds as tuple (lat_min, lat_max, lon_min, lon_max)."""
    r = event["region"]
    return (r["lat_min"], r["lat_max"], r["lon_min"], r["lon_max"])
```

### Extracting Time Periods

```python
from datetime import datetime

def parse_period(period: list[str]) -> tuple[datetime, datetime]:
    """Parse period [start, end] strings to datetime objects."""
    return (
        datetime.fromisoformat(period[0]),
        datetime.fromisoformat(period[1])
    )

# Usage
event = get_event_by_id("east_africa_2010_2011", catalog)
drought_start, drought_end = parse_period(event["drought_period"])
```

---

## Validation Checklist

| Requirement | Schema Support |
|-------------|----------------|
| FR-001: 3-5 events | `len(events)` check |
| FR-002: Documented sequence | `references` with type validation |
| FR-003: Agricultural damage | `agricultural_impact.narrative` required |
| FR-004: Geographic bounds | `region` with lat/lon fields |
| FR-005: Temporal bounds | `drought_period`, `flood_period`, `transition_window` |
| FR-006: Peak dates | `peak_drought_date`, `peak_flood_date` |
| FR-007: Climate drivers | `climate_drivers` list |
| FR-008: 2+ references | `len(references) >= 2` validation |
| FR-009: Agricultural narrative | `agricultural_impact` nested object |
| FR-010: Normal comparison | `normal_comparison.year` |
| FR-011: 2+ negative controls | Sum of `normal_comparison` across events >= 2 |
| FR-012: YAML format | Native YAML structure |
