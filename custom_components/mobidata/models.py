"""API normalization and observation accounting, independent of Home Assistant."""

from __future__ import annotations

from datetime import datetime, timezone
import math
from typing import Any

from .const import STATUSES


def timestamp(value: Any) -> datetime | None:
    """Only accept timezone-aware source timestamps."""
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.astimezone(timezone.utc) if parsed.tzinfo else None
    except ValueError:
        return None


def point_key(source: str, evse: dict) -> str:
    """Keep the source's original UID across EVSE-ID formatting changes."""
    identity = evse.get("original_uid") or evse.get("uid") or evse.get("evse_id")
    if not identity or not source:
        raise ValueError("Missing source or EVSE identity")
    return f"{source}:{identity}"


def evses(location: dict):
    """Support OCPI 3.0 charging_pool, older data, and nested stations."""
    yield from location.get("evses", [])
    for field in ("charging_pool", "charging_stations"):
        for station in location.get(field, []):
            yield from evses(station)


def distance(lat: float, lon: float, other_lat: float, other_lon: float) -> float:
    """Distance in metres."""
    a1, a2 = math.radians(lat), math.radians(other_lat)
    dlat, dlon = a2 - a1, math.radians(other_lon - lon)
    a = math.sin(dlat / 2) ** 2 + math.cos(a1) * math.cos(a2) * math.sin(dlon / 2) ** 2
    return 6371000 * 2 * math.asin(min(1.0, math.sqrt(a)))


def normalize(location: dict, evse: dict, source_info: dict | None = None) -> dict:
    """Flatten a single EVSE; nominal connector power is never live power."""
    source = location.get("source", "")
    coordinates = evse.get("coordinates") or location.get("coordinates") or {}
    connectors = evse.get("connectors", [])
    powers = [c.get("max_electric_power") for c in connectors]
    powers = [float(p) for p in powers if isinstance(p, (int, float)) and p >= 0]
    status = str(evse.get("status", "UNKNOWN")).lower()
    info = source_info or {}
    operator = location.get("operator") or {}
    return {
        "key": point_key(source, evse), "source": source,
        "location_id": str(location["id"]),
        "location_original_id": location.get("original_id"),
        "uid": str(evse.get("uid", "")), "evse_id": evse.get("evse_id"),
        "original_uid": evse.get("original_uid"),
        "status": status if status in STATUSES else "unknown",
        "status_last_updated": evse.get("status_last_updated"),
        "last_updated": evse.get("last_updated"),
        "address": location.get("address", ""), "city": location.get("city", ""),
        "name": location.get("name") or location.get("address") or source,
        "operator": operator.get("name", ""),
        "latitude": coordinates.get("latitude", coordinates.get("lat")),
        "longitude": coordinates.get("longitude", coordinates.get("lon")),
        "max_power_kw": max(powers) / 1000 if powers else None,
        "connectors": sorted({c.get("standard", "UNKNOWN") for c in connectors}),
        "power_types": sorted({c.get("power_type", "UNKNOWN") for c in connectors}),
        "license": info.get("attribution_license"),
        "license_url": info.get("attribution_url"),
        "contributor": info.get("attribution_contributor") or info.get("name") or source,
        "source_url": info.get("public_url"),
    }


def normalize_locations(items: list[dict], sources: dict[str, dict]) -> dict[str, dict]:
    result = {}
    for location in items:
        for evse in evses(location):
            point = normalize(location, evse, sources.get(location.get("source", "")))
            result[point["key"]] = point
    return result


def source_is_healthy(info: dict, now: datetime, max_age_minutes: int) -> bool:
    if info.get("realtime_status") != "ACTIVE":
        return False
    updated = timestamp(info.get("realtime_data_updated_at"))
    if updated is None:
        return False
    age = (now - updated).total_seconds()
    return age >= -300 and (max_age_minutes == 0 or age <= max_age_minutes * 60)


def account_observation(total: dict, status: str | None, now: float, interval: int) -> dict:
    """Account observed intervals only, never source history or downtime.

    A transition is detected at the poll time. The preceding interval belongs to
    the previous state. Unknowns/outages and intervals > 2 poll periods break
    continuity. The first state and the first state after a gap are not sessions.
    """
    result = dict(total)
    previous, seen = result.get("previous"), result.get("seen")
    valid = status in {"available", "charging", "occupied"}
    continuous = (
        valid and previous in {"available", "charging", "occupied"}
        and isinstance(seen, (float, int)) and 0 < now - seen <= interval * 2
    )
    for field in ("observed_hours", "occupied_hours", "free_hours", "sessions"):
        result.setdefault(field, 0)
    if continuous:
        hours = (now - seen) / 3600
        result["observed_hours"] += hours
        result["free_hours" if previous == "available" else "occupied_hours"] += hours
        if status in {"charging", "occupied"} and previous == "available":
            result["sessions"] += 1
    result.update(previous=status if valid else None, seen=now)
    return result
