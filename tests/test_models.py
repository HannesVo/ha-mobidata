"""Regression tests against actual OCPI 3.0 data from Schöttlstraße."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import unittest

from custom_components.mobidata.models import (
    account_observation, distance, evses, normalize_locations,
    point_key, source_is_healthy, timestamp,
)

FIXTURES = Path(__file__).parent / "fixtures"


def load(name):
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8-sig"))


class ModelTests(unittest.TestCase):
    def test_real_ocpi_3_data_and_connector_power(self):
        sources = {s["uid"]: s for s in load("sources")["items"]}
        points = normalize_locations(load("locations")["items"], sources)
        self.assertEqual(len(points), 4)
        point = points["datex2_e_clearing_net:CO_4896"]
        self.assertEqual(point["max_power_kw"], 22.08)
        self.assertEqual(point["latitude"], 48.109082)
        self.assertEqual(point["license"], "cc-zero")
        self.assertEqual(point["status"], "charging")

    def test_evse_id_change_does_not_change_entity_identity(self):
        evse = next(evses(load("locations")["items"][0]))
        changed = dict(evse, evse_id="DE*LIS*E*NEW-FORMAT")
        self.assertEqual(point_key("test", evse), point_key("test", changed))
        self.assertNotEqual(point_key("test", evse), point_key("other-source", evse))

    def test_legacy_flat_and_nested_formats(self):
        locations = load("locations")["items"]
        flat = deepcopy(locations)
        for loc in flat:
            loc["evses"] = list(evses(loc))
            del loc["charging_pool"]
        self.assertEqual(normalize_locations(locations, {}), normalize_locations(flat, {}))

    def test_unknown_status_is_never_available(self):
        locations = load("locations")["items"]
        next(evses(locations[0]))["status"] = "NEW_FUTURE_STATUS"
        self.assertIn("unknown", [p["status"] for p in normalize_locations(locations, {}).values()])

    def test_timezone_validation(self):
        self.assertIsNone(timestamp("2026-12-01T10:00:00"))
        self.assertIsNone(timestamp("broken"))
        self.assertEqual(timestamp("2026-12-01T11:00:00+01:00").hour, 10)

    def test_health_uses_source_refresh_not_status_change_age(self):
        now = datetime.now(timezone.utc)
        info = {"realtime_status": "ACTIVE", "realtime_data_updated_at": (now - timedelta(minutes=5)).isoformat()}
        self.assertTrue(source_is_healthy(info, now, 60))
        info["realtime_data_updated_at"] = (now - timedelta(hours=2)).isoformat()
        self.assertFalse(source_is_healthy(info, now, 60))
        self.assertTrue(source_is_healthy(info, now, 0))
        info["realtime_status"] = "FAILED"
        self.assertFalse(source_is_healthy(info, now, 0))

    def test_observed_times_transitions_and_outages(self):
        total = account_observation({}, "available", 1000, 300)
        self.assertEqual(total["sessions"], 0)
        total = account_observation(total, "charging", 1300, 300)
        self.assertEqual(total["sessions"], 1)
        self.assertAlmostEqual(total["free_hours"], 1 / 12)
        total = account_observation(total, "charging", 1600, 300)
        self.assertAlmostEqual(total["occupied_hours"], 1 / 12)
        total = account_observation(total, None, 1900, 300)
        total = account_observation(total, "available", 2200, 300)
        self.assertAlmostEqual(total["observed_hours"], 1 / 6)
        total = account_observation(total, "charging", 10000, 300)
        self.assertEqual(total["sessions"], 1)  # gap is not a new session
        self.assertAlmostEqual(total["observed_hours"], 1 / 6)

    def test_restart_unknown_and_clock_rollback_never_add_time(self):
        total = account_observation({}, "charging", 1000, 300)
        total = account_observation(total, "charging", 900, 300)
        self.assertEqual(total["observed_hours"], 0)
        total["previous"] = None  # same reset applied by coordinator after restore
        total = account_observation(total, "charging", 1200, 300)
        self.assertEqual(total["observed_hours"], 0)
        total = account_observation(total, "unknown", 1500, 300)
        total = account_observation(total, "charging", 1800, 300)
        self.assertEqual(total["observed_hours"], 0)

    def test_distance(self):
        self.assertEqual(distance(48, 11, 48, 11), 0)
        self.assertAlmostEqual(distance(48, 11, 48.001, 11), 111.195, places=2)


if __name__ == "__main__":
    unittest.main()
