"""Event catalog utilities."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

import yaml


def load_events(config_path: str | Path = "config/events.yaml") -> dict[str, Any]:
    """Load and validate the event catalog YAML."""
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Event catalog not found: {path}")

    with path.open("r", encoding="utf-8") as handle:
        catalog = yaml.safe_load(handle)

    if not isinstance(catalog, dict):
        raise ValueError("Event catalog must deserialize to a dictionary.")
    events = catalog.get("events")
    if not isinstance(events, list) or not events:
        raise ValueError("Event catalog must include a non-empty 'events' list.")

    seen_ids: set[str] = set()
    for event in events:
        if not isinstance(event, dict):
            raise ValueError("Each event entry must be a dictionary.")
        event_id = str(event.get("id", "")).strip()
        if not event_id:
            raise ValueError("Each event entry must include a non-empty 'id'.")
        if event_id in seen_ids:
            raise ValueError(f"Duplicate event ID found: {event_id}")
        seen_ids.add(event_id)

    return catalog


def get_event_by_id(event_id: str, catalog: dict[str, Any]) -> dict[str, Any] | None:
    """Return an event by machine ID, or None when missing."""
    for event in catalog.get("events", []):
        if event.get("id") == event_id:
            return event
    return None


def get_normal_comparison_period(event: dict[str, Any]) -> dict[str, Any]:
    """Return region bounds and full-year date range for an event's control year."""
    normal = event.get("normal_comparison")
    if not isinstance(normal, dict) or "year" not in normal:
        raise ValueError("Event is missing normal_comparison.year.")

    region = event.get("region")
    if not isinstance(region, dict):
        raise ValueError("Event is missing region bounds.")

    year = int(normal["year"])
    return {
        "event_id": event.get("id"),
        "year": year,
        "start_date": date(year, 1, 1).isoformat(),
        "end_date": date(year, 12, 31).isoformat(),
        "region": {
            "lat_min": float(region["lat_min"]),
            "lat_max": float(region["lat_max"]),
            "lon_min": float(region["lon_min"]),
            "lon_max": float(region["lon_max"]),
        },
        "justification": normal.get("justification", ""),
    }
