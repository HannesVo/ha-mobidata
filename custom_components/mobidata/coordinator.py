"""Shared polling, source health, and persistent observation totals."""

from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import ApiError, MobiDataApi, RateLimited
from .const import DEFAULT_INTERVAL, DEFAULT_SOURCE_AGE, DOMAIN
from .models import account_observation, normalize, point_key, source_is_healthy

LOGGER = logging.getLogger(__name__)


class MobiDataCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        self.settings = entry.options or entry.data
        self.selected = {p["key"]: p for p in self.settings["points"]}
        self.interval = int(self.settings.get("interval", DEFAULT_INTERVAL))
        super().__init__(hass, LOGGER, name=DOMAIN, config_entry=entry,
                         update_interval=timedelta(seconds=self.interval))
        self.api = MobiDataApi(async_get_clientsession(hass))
        self.store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.totals")
        self.totals = {}
        self.metadata = {}
        self.metadata_at = None
        self.retry_at = None

    async def async_load(self):
        self.totals = await self.store.async_load() or {}
        # A restart is a discontinuity, even if it happens between two polls.
        for total in self.totals.values():
            total["previous"] = None
            total["seen"] = None

    async def _async_update_data(self):
        now = dt_util.utcnow()
        if self.retry_at and now < self.retry_at:
            raise UpdateFailed("OCPDB rate-limit cooldown")
        try:
            sources = await self.api.sources()
            location_ids = {p["location_id"] for p in self.selected.values()}
            metadata_due = self.metadata_at is None or now - self.metadata_at > timedelta(hours=24)
            if metadata_due:
                locations = {}
                for location_id in sorted(location_ids):
                    locations[location_id] = await self.api.location(location_id)
                self.metadata = locations
                self.metadata_at = now
            found = {}
            for location_id in sorted(location_ids):
                location = self.metadata[location_id]
                for evse in await self.api.evses(location_id):
                    key = point_key(location["source"], evse)
                    if key in self.selected:
                        point = normalize(location, evse, sources.get(location["source"]))
                        found[key] = point
            result = {}
            max_age = int(self.settings.get("source_max_age", DEFAULT_SOURCE_AGE))
            for key, saved in self.selected.items():
                point = found.get(key)
                source_ok = source_is_healthy(sources.get(saved["source"], {}), now, max_age)
                usable = point is not None and source_ok
                result[key] = {
                    "point": point or saved, "available": usable,
                    "source_healthy": source_ok, "present": point is not None,
                }
                self.totals[key] = account_observation(
                    self.totals.get(key, {}), point["status"] if usable else None,
                    now.timestamp(), self.interval,
                )
            # Persist before publishing monotonic counters; avoids a rollback after restart.
            await self.store.async_save(self.totals)
            return {"points": result, "totals": self.totals, "fetched_at": now,
                    "sources": sources}
        except RateLimited as err:
            self.retry_at = now + timedelta(seconds=err.retry_after)
            self._break_continuity()
            raise UpdateFailed("OCPDB rate limited; retry delayed") from err
        except (ApiError, KeyError, TypeError, ValueError) as err:
            self._break_continuity()
            raise UpdateFailed("OCPDB data unavailable or invalid") from err

    def _break_continuity(self):
        for total in self.totals.values():
            total["previous"] = None
