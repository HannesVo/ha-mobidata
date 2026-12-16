"""Public charging points from MobiData BW / OCPDB."""

from .const import PLATFORMS


async def async_setup_entry(hass, entry):
    from .coordinator import MobiDataCoordinator

    coordinator = MobiDataCoordinator(hass, entry)
    await coordinator.async_load()
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    # Remove entities for explicitly deselected points. Retained point unique IDs
    # (and therefore their Recorder history) do not change on options updates.
    from homeassistant.helpers import entity_registry as er
    registry = er.async_get(hass)
    for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
        if entity.unique_id.startswith(f"{entry.entry_id}_"):
            continue
        if not any(entity.unique_id.startswith(f"{key}_") for key in coordinator.selected):
            registry.async_remove(entity.entity_id)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_options_updated))
    return True


async def async_options_updated(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass, entry):
    from homeassistant.helpers.storage import Store
    from .const import DOMAIN
    await Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.totals").async_remove()
