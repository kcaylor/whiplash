"""Unit tests for event catalog helpers."""

from __future__ import annotations

from src.events import get_event_by_id, get_normal_comparison_period, load_events


def test_load_events_and_lookup(tmp_path) -> None:
    config_file = tmp_path / "events.yaml"
    config_file.write_text(
        """
metadata:
  version: "1.0.0"
events:
  - name: "Test Event"
    id: "test_event"
    region:
      lat_min: -2.0
      lat_max: 6.0
      lon_min: 38.0
      lon_max: 48.0
    drought_period: ["2010-01-01", "2010-03-31"]
    flood_period: ["2010-10-01", "2010-12-31"]
    transition_window: ["2010-04-01", "2010-10-01"]
    peak_drought_date: "2010-02-15"
    peak_flood_date: "2010-11-15"
    climate_drivers: ["ENSO"]
    references:
      - citation: "Ref A"
        type: "peer-reviewed"
      - citation: "Ref B"
        type: "agency-report"
    agricultural_impact:
      narrative: "Impact"
      crops_affected: ["maize"]
    normal_comparison:
      year: 2013
      justification: "Baseline year"
""".strip(),
        encoding="utf-8",
    )

    catalog = load_events(config_file)
    assert len(catalog["events"]) == 1
    event = get_event_by_id("test_event", catalog)
    assert event is not None
    assert event["name"] == "Test Event"


def test_get_normal_comparison_period_returns_full_year() -> None:
    event = {
        "id": "event_a",
        "region": {"lat_min": -1.0, "lat_max": 1.0, "lon_min": 30.0, "lon_max": 32.0},
        "normal_comparison": {"year": 2018, "justification": "Typical year"},
    }

    period = get_normal_comparison_period(event)
    assert period["year"] == 2018
    assert period["start_date"] == "2018-01-01"
    assert period["end_date"] == "2018-12-31"
    assert period["region"]["lon_max"] == 32.0
