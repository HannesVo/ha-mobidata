"""Status, map, technical details, and recorder-compatible observation totals."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import EntityCategory, PERCENTAGE, UnitOfPower, UnitOfTime

from .const import KNOWN_STATUSES, STATUSES
from .entity import EntryEntity, PointEntity
from .models import timestamp

POINT_KINDS = (
    "status", "status_reported", "max_power", "occupancy",
    "observed_hours", "occupied_hours", "free_hours", "sessions",
)
TOTAL_KINDS = {"observed_hours", "occupied_hours", "free_hours", "sessions"}
PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    async_add_entities([
        PointSensor(coordinator, key, kind)
        for key in coordinator.selected for kind in POINT_KINDS
    ] + [SelectionSensor(coordinator, entry, kind) for kind in ("free_count", "known_count", "last_fetch")])


class PointSensor(PointEntity, SensorEntity):
    def __init__(self, coordinator, key, kind):
        super().__init__(coordinator, key, kind)
        self.kind = kind
        self._attr_translation_key = kind
        self._attr_icon = "mdi:ev-station"
        if kind == "status":
            self._attr_device_class = SensorDeviceClass.ENUM
            self._attr_options = STATUSES
        elif kind == "status_reported":
            self._attr_device_class = SensorDeviceClass.TIMESTAMP
            self._attr_icon = "mdi:clock-outline"
        elif kind == "max_power":
            self._attr_device_class = SensorDeviceClass.POWER
            self._attr_native_unit_of_measurement = UnitOfPower.KILO_WATT
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        elif kind == "occupancy":
            self._attr_state_class = SensorStateClass.MEASUREMENT
            self._attr_native_unit_of_measurement = PERCENTAGE
        elif kind in TOTAL_KINDS:
            self._attr_state_class = SensorStateClass.TOTAL_INCREASING
            if kind != "sessions":
                self._attr_device_class = SensorDeviceClass.DURATION
                self._attr_native_unit_of_measurement = UnitOfTime.HOURS

    @property
    def available(self):
        if self.kind in TOTAL_KINDS:
            # Preserve accumulated observations across source outages; no new
            # time is added during the outage. API failure still marks unavailable.
            return bool(self.coordinator.last_update_success and self.coordinator.data)
        if not super().available:
            return False
        if self.kind == "occupancy":
            return self.point["status"] in {"available", "charging", "occupied"}
        return True

    @property
    def native_value(self):
        point = self.point
        if self.kind == "status":
            return point["status"]
        if self.kind == "status_reported":
            return timestamp(point.get("status_last_updated"))
        if self.kind == "max_power":
            return point.get("max_power_kw")
        if self.kind == "occupancy":
            return 0 if point["status"] == "available" else 100 if point["status"] in {"charging", "occupied"} else None
        value = self.coordinator.totals.get(self.key, {}).get(self.kind, 0)
        return value if self.kind == "sessions" else round(value, 6)

    @property
    def extra_state_attributes(self):
        if self.kind != "status":
            return None
        point = self.point
        attrs = {key: point.get(key) for key in (
            "evse_id", "original_uid", "source", "address", "city", "operator",
            "status_last_updated", "max_power_kw", "connectors", "power_types",
            "license", "license_url", "contributor", "source_url",
        )}
        # Native map card accepts numeric coordinates on normal sensors.
        if point.get("latitude") is not None and point.get("longitude") is not None:
            attrs.update(latitude=float(point["latitude"]), longitude=float(point["longitude"]))
        return attrs


class SelectionSensor(EntryEntity, SensorEntity):
    def __init__(self, coordinator, entry, kind):
        super().__init__(coordinator, entry, kind)
        self.kind = kind
        self._attr_translation_key = kind
        if kind == "last_fetch":
            self._attr_device_class = SensorDeviceClass.TIMESTAMP
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        else:
            self._attr_state_class = SensorStateClass.MEASUREMENT
            self._attr_icon = "mdi:ev-station"

    @property
    def available(self):
        if not super().available or not self.coordinator.data:
            return False
        if self.kind == "free_count":
            # Do not report a misleading zero when a selected source/point is missing.
            return all(d["available"] and d["point"]["status"] in KNOWN_STATUSES
                       for d in self.coordinator.data["points"].values())
        return True

    @property
    def native_value(self):
        if self.kind == "last_fetch":
            return self.coordinator.data["fetched_at"]
        return sum(
            d["available"] and (d["point"]["status"] == "available" if self.kind == "free_count"
                                else d["point"]["status"] in KNOWN_STATUSES)
            for d in self.coordinator.data["points"].values()
        )

    @property
    def extra_state_attributes(self):
        return {"selected_points": len(self.coordinator.selected)}
