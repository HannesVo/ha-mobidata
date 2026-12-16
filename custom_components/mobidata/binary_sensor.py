"""Availability and connection diagnostics."""

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.const import EntityCategory

from .const import KNOWN_STATUSES
from .entity import EntryEntity, PointEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    async_add_entities([FreeSensor(coordinator, key, "free") for key in coordinator.selected]
                       + [DataHealthSensor(coordinator, entry, "data_healthy")])


class FreeSensor(PointEntity, BinarySensorEntity):
    _attr_translation_key = "free"
    _attr_icon = "mdi:ev-station"

    @property
    def available(self):
        return super().available and self.point["status"] in KNOWN_STATUSES

    @property
    def is_on(self):
        return self.point["status"] == "available"


class DataHealthSensor(EntryEntity, BinarySensorEntity):
    _attr_translation_key = "data_healthy"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def available(self):
        return self.coordinator.data is not None

    @property
    def is_on(self):
        return bool(self.coordinator.last_update_success and all(
            d["available"] and d["point"]["status"] in KNOWN_STATUSES
            for d in self.coordinator.data["points"].values()
        ))

    @property
    def extra_state_attributes(self):
        if not self.coordinator.data:
            return None
        return {"missing_points": [key for key, d in self.coordinator.data["points"].items() if not d["present"]],
                "unhealthy_sources": sorted({d["point"]["source"] for d in self.coordinator.data["points"].values()
                                             if not d["source_healthy"]})}
