"""Shared entity and device information."""

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import ATTRIBUTION, DOMAIN, NAME


class PointEntity(CoordinatorEntity):
    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION

    def __init__(self, coordinator, key, kind):
        super().__init__(coordinator)
        self.key = key
        self._attr_unique_id = f"{key}_{kind}"
        point = coordinator.selected[key]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, key)},
            name=f"{point['address']} · {point['original_uid'] or point['evse_id']}",
            manufacturer=point["operator"] or NAME,
            model="Öffentlicher Ladepunkt (OCPDB)",
            configuration_url=point.get("source_url") or "https://api.mobidata-bw.de/",
        )

    @property
    def point_data(self):
        if self.coordinator.data:
            return self.coordinator.data["points"].get(self.key)
        return None

    @property
    def point(self):
        return self.point_data["point"] if self.point_data else self.coordinator.selected[self.key]

    @property
    def available(self):
        return bool(super().available and self.point_data and self.point_data["available"])


class EntryEntity(CoordinatorEntity):
    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION

    def __init__(self, coordinator, entry, kind):
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_{kind}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name=entry.title,
            manufacturer="MobiData BW / NVBW", model="Ladepunkt-Auswahl",
            configuration_url="https://api.mobidata-bw.de/",
        )
