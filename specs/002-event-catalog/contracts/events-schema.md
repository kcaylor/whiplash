# Event Catalog Schema Contract

**Version**: 1.0.0
**File**: `config/events.yaml`

## Purpose

This document defines the contract for programmatic consumers of the event catalog. Any code that reads `config/events.yaml` can rely on this schema remaining stable within the same major version.

---

## Guaranteed Structure

```yaml
metadata:
  version: string      # Semantic version (e.g., "1.0.0")
  created: date        # ISO 8601 date
  last_updated: date   # ISO 8601 date
  curator: string      # Responsible party

events: list           # 3-5 event objects (see below)
```

---

## Event Object Contract

Every event object in `events` is guaranteed to have:

| Field | Type | Guaranteed |
|-------|------|------------|
| `name` | string | Always present |
| `id` | string | Always present, unique, lowercase with underscores |
| `region.lat_min` | float | Always present |
| `region.lat_max` | float | Always present |
| `region.lon_min` | float | Always present |
| `region.lon_max` | float | Always present |
| `drought_period` | [date, date] | Always present, ISO 8601 strings |
| `flood_period` | [date, date] | Always present, ISO 8601 strings |
| `transition_window` | [date, date] | Always present, ISO 8601 strings |
| `peak_drought_date` | date | Always present |
| `peak_flood_date` | date | Always present |
| `climate_drivers` | [string] | Always present, non-empty |
| `references` | [object] | Always present, length >= 2 |
| `agricultural_impact.narrative` | string | Always present |
| `agricultural_impact.crops_affected` | [string] | Always present |
| `normal_comparison.year` | integer | Always present |
| `normal_comparison.justification` | string | Always present |

### Optional Fields

| Field | Type | May be absent |
|-------|------|---------------|
| `region.description` | string | Yes |
| `agricultural_impact.yield_loss` | string | Yes |
| `agricultural_impact.ipc_phase` | integer (1-5) | Yes |
| `agricultural_impact.population_affected` | integer | Yes |
| `references[].url` | string | Yes |

---

## Reference Object Contract

Each reference object is guaranteed to have:

| Field | Type | Guaranteed |
|-------|------|------------|
| `citation` | string | Always present |
| `type` | string | Always present: "peer-reviewed" \| "agency-report" \| "database" |

---

## Invariants

Consuming code can rely on these invariants:

1. `len(events) >= 3 and len(events) <= 5`
2. `drought_period[0] < drought_period[1]` (dates are chronological)
3. `flood_period[0] < flood_period[1]`
4. `drought_period[1] < flood_period[0]` (drought ends before flood starts)
5. `len(references) >= 2` for each event
6. All `id` values are unique across the catalog
7. All date strings are valid ISO 8601 format (YYYY-MM-DD)

---

## Breaking Changes

The following changes will increment the major version:

- Removing a guaranteed field
- Changing the type of a guaranteed field
- Changing the meaning of a field
- Removing an invariant

The following changes are backward-compatible (minor/patch):

- Adding new optional fields
- Adding new event objects (within 3-5 limit)
- Updating event data (dates, narratives, references)
- Adding new `type` values for references
