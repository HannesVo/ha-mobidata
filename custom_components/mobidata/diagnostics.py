"""Diagnostic export without the user's configured search coordinates."""

async def async_get_config_entry_diagnostics(hass, entry):
    coordinator = entry.runtime_data
    return {
        "interval": coordinator.interval,
        "selected_count": len(coordinator.selected),
        "last_update_success": coordinator.last_update_success,
        "points": {
            key: {"status": data["point"]["status"], "present": data["present"],
                  "source_healthy": data["source_healthy"], "license": data["point"].get("license")}
            for key, data in (coordinator.data or {}).get("points", {}).items()
        },
    }
