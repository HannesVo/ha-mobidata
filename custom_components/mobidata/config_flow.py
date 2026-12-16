"""Map-based discovery and editable selection of nearby public charge points."""

from __future__ import annotations

try:
    import probatio as vol
except ImportError:  # Home Assistant versions before the schema-library rename.
    import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers import selector

from .api import ApiError, MobiDataApi
from .const import DEFAULT_INTERVAL, DEFAULT_RADIUS, DEFAULT_SOURCE_AGE, DOMAIN, NAME
from .models import distance


class SearchFlow:
    """Shared setup/options wizard; persist only explicitly selected points."""

    _settings: dict
    _points: dict

    async def show_search(self, step: str, user_input: dict | None = None):
        errors = {}
        if user_input is not None:
            self._settings.update(user_input)
            try:
                api = MobiDataApi(async_get_clientsession(self.hass))
                self._points, _ = await api.search(self._settings)
                minimum = float(self._settings.get("min_power", 0))
                self._points = {
                    key: point for key, point in self._points.items()
                    if (point.get("max_power_kw") or 0) >= minimum
                    and point.get("status") not in {"static", "removed", "planned"}
                }
                # The same point must not have competing recorders/coordinators.
                existing = set()
                for entry in self.hass.config_entries.async_entries(DOMAIN):
                    if isinstance(self, MobiDataOptionsFlow) and entry.entry_id == self.config_entry.entry_id:
                        continue
                    existing.update(p["key"] for p in (entry.options or entry.data).get("points", []))
                self._points = {key: p for key, p in self._points.items() if key not in existing}
                # Preserve selections outside the new radius until explicitly deselected.
                if isinstance(self, MobiDataOptionsFlow):
                    current = self.config_entry.options or self.config_entry.data
                    for point in current.get("points", []):
                        self._points.setdefault(point["key"], point)
                if self._points:
                    return await self.async_step_select()
                errors["base"] = "no_results"
            except ApiError:
                errors["base"] = "cannot_connect"
            except (KeyError, TypeError, ValueError):
                errors["base"] = "invalid_response"
        schema = vol.Schema({
            vol.Required("name", default=self._settings.get("name", NAME)): str,
            vol.Required("location", default=self._settings.get("location", {
                "latitude": self.hass.config.latitude,
                "longitude": self.hass.config.longitude,
            })): selector.LocationSelector(selector.LocationSelectorConfig(radius=False)),
            vol.Required("radius", default=self._settings.get("radius", DEFAULT_RADIUS)):
                selector.NumberSelector(selector.NumberSelectorConfig(
                    min=100, max=20000, step=100, unit_of_measurement="m", mode="box")),
            vol.Optional("operator", default=self._settings.get("operator", "")): str,
            vol.Required("min_power", default=self._settings.get("min_power", 0)):
                selector.NumberSelector(selector.NumberSelectorConfig(
                    min=0, max=1000, step=1, unit_of_measurement="kW", mode="box")),
            vol.Required("interval", default=self._settings.get("interval", DEFAULT_INTERVAL)):
                selector.NumberSelector(selector.NumberSelectorConfig(
                    min=60, max=3600, step=60, unit_of_measurement="s", mode="box")),
            vol.Required("source_max_age", default=self._settings.get("source_max_age", DEFAULT_SOURCE_AGE)):
                selector.NumberSelector(selector.NumberSelectorConfig(
                    min=0, max=1440, step=5, unit_of_measurement="min", mode="box")),
        })
        return self.async_show_form(step_id=step, data_schema=schema, errors=errors)

    async def async_step_select(self, user_input=None):
        errors = {}
        if user_input is not None:
            if user_input.get("new_search"):
                return await self.show_search("init" if isinstance(self, MobiDataOptionsFlow) else "user")
            keys = user_input.get("selected", [])
            if not keys:
                errors["base"] = "select_one"
            elif len(keys) > 50:
                errors["base"] = "too_many_selected"
            elif not all(key in self._points for key in keys):
                errors["base"] = "invalid_selection"
            else:
                settings = dict(self._settings)
                settings["points"] = [self._points[key] for key in keys]
                if isinstance(self, MobiDataOptionsFlow):
                    self.hass.config_entries.async_update_entry(self.config_entry, title=settings["name"])
                    return self.async_create_entry(title="", data=settings)
                await self.async_set_unique_id("|".join(sorted(keys)))
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=settings["name"], data=settings)
        center = self._settings["location"]
        options = []
        for key, point in self._points.items():
            meters = None
            if point.get("latitude") is not None and point.get("longitude") is not None:
                meters = distance(center["latitude"], center["longitude"], float(point["latitude"]), float(point["longitude"]))
            label = (
                f"{point['address']}, {point['city']} · {point['operator']} · "
                f"{point['evse_id'] or point['original_uid']} · "
                f"{point['max_power_kw'] or '?'} kW · {point['status']}"
            )
            if meters is not None:
                label += f" · {meters:.0f} m"
            options.append((meters if meters is not None else float("inf"), {"value": key, "label": label}))
        options.sort(key=lambda item: (item[0], item[1]["label"]))
        defaults = []
        if isinstance(self, MobiDataOptionsFlow):
            current = self.config_entry.options or self.config_entry.data
            defaults = [p["key"] for p in current.get("points", []) if p["key"] in self._points]
        return self.async_show_form(
            step_id="select",
            data_schema=vol.Schema({vol.Required("selected", default=defaults):
                selector.SelectSelector(selector.SelectSelectorConfig(
                    options=[item[1] for item in options], multiple=True, mode="dropdown")),
                vol.Optional("new_search", default=False): bool}),
            errors=errors,
            description_placeholders={"count": str(len(options))},
        )


class MobiDataConfigFlow(SearchFlow, config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if not hasattr(self, "_settings"):
            self._settings = {}
        return await self.show_search("user", user_input)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return MobiDataOptionsFlow()


class MobiDataOptionsFlow(SearchFlow, config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        if not hasattr(self, "_settings"):
            current = self.config_entry.options or self.config_entry.data
            self._settings = {k: v for k, v in current.items() if k != "points"}
        return await self.show_search("init", user_input)
