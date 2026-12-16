"""Exercise the GUI schemas, coordinator, and entity properties with real HA."""

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntries, ConfigEntry
from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.mobidata.config_flow import MobiDataConfigFlow, MobiDataOptionsFlow
from custom_components.mobidata.coordinator import MobiDataCoordinator
from custom_components.mobidata.models import normalize_locations
from custom_components.mobidata.sensor import PointSensor, SelectionSensor
from custom_components.mobidata.binary_sensor import FreeSensor
from test_models import load


@pytest.fixture(autouse=True)
def http_sessions():
    # Unit-level HA tests do not bootstrap HTTP/SSL; no real sockets here.
    with patch("custom_components.mobidata.config_flow.async_get_clientsession", return_value=MagicMock()), \
         patch("custom_components.mobidata.coordinator.async_get_clientsession", return_value=MagicMock()):
        yield


def make_hass(tmp_path):
    hass = HomeAssistant(str(tmp_path))
    hass.config_entries = ConfigEntries(hass, {})
    return hass


def points():
    sources = {s["uid"]: s for s in load("sources")["items"]}
    return normalize_locations(load("locations")["items"], sources)


def settings():
    return {"name": "Test", "location": {"latitude": 48.109, "longitude": 11.537},
            "radius": 100, "interval": 300, "source_max_age": 60,
            "points": list(points().values())}


@pytest.mark.asyncio
async def test_gui_search_select_and_empty_selection(tmp_path):
    hass = make_hass(tmp_path)
    flow = MobiDataConfigFlow()
    flow.hass = hass
    flow.context = {"source": "user"}
    form = await flow.async_step_user()
    assert form["step_id"] == "user"
    assert "location" in [str(key) for key in form["data_schema"].schema]
    with patch("custom_components.mobidata.config_flow.MobiDataApi.search", AsyncMock(return_value=(points(), {}))):
        form = await flow.async_step_user(settings())
    assert form["step_id"] == "select"
    form = await flow.async_step_select({"selected": []})
    assert form["errors"]["base"] == "select_one"
    with patch.object(flow, "async_set_unique_id", AsyncMock()), patch.object(flow, "_abort_if_unique_id_configured"):
        result = await flow.async_step_select({"selected": list(points())[:1]})
    assert result["type"] == "create_entry"
    assert len(result["data"]["points"]) == 1
    await hass.async_stop()


@pytest.mark.asyncio
async def test_gui_network_failure_stays_on_search(tmp_path):
    from custom_components.mobidata.api import ApiError
    hass = make_hass(tmp_path)
    flow = MobiDataConfigFlow()
    flow.hass = hass
    with patch("custom_components.mobidata.config_flow.MobiDataApi.search", AsyncMock(side_effect=ApiError())):
        result = await flow.async_step_user(settings())
    assert result["errors"]["base"] == "cannot_connect"
    await hass.async_stop()


@pytest.mark.asyncio
async def test_coordinator_entities_and_missing_point(tmp_path):
    hass = make_hass(tmp_path)
    entry = SimpleNamespace(entry_id="test", title="Test", options={}, data=settings(), async_on_unload=MagicMock())
    coordinator = MobiDataCoordinator(hass, entry)
    coordinator.store.async_load = AsyncMock(return_value=None)
    coordinator.store.async_save = AsyncMock()
    await coordinator.async_load()
    locations = {str(loc["id"]): loc for loc in load("locations")["items"]}
    sources = {s["uid"]: s for s in load("sources")["items"]}
    now = datetime.now(timezone.utc)
    for source in sources.values():
        source["realtime_data_updated_at"] = now.isoformat()
    coordinator.api.sources = AsyncMock(return_value=sources)
    coordinator.api.location = AsyncMock(side_effect=lambda loc: locations[loc])
    from custom_components.mobidata.models import evses
    coordinator.api.evses = AsyncMock(side_effect=lambda loc: list(evses(locations[loc])))
    coordinator.data = await coordinator._async_update_data()
    coordinator.last_update_success = True
    key = "datex2_e_clearing_net:CO_4896"
    status = PointSensor(coordinator, key, "status")
    assert status.native_value == "charging"
    assert status.available
    assert status.extra_state_attributes["latitude"] == 48.109082
    assert PointSensor(coordinator, key, "max_power").native_value == 22.08
    assert FreeSensor(coordinator, key, "free").is_on is False
    assert SelectionSensor(coordinator, entry, "free_count").native_value == 1
    coordinator.api.evses = AsyncMock(return_value=[])
    coordinator.data = await coordinator._async_update_data()
    assert not status.available
    assert not SelectionSensor(coordinator, entry, "free_count").available
    await hass.async_stop()


@pytest.mark.asyncio
async def test_restart_counters_and_rate_limit_backoff(tmp_path):
    from custom_components.mobidata.api import RateLimited
    hass = make_hass(tmp_path)
    entry = SimpleNamespace(entry_id="test", title="Test", options={}, data=settings(), async_on_unload=MagicMock())
    coordinator = MobiDataCoordinator(hass, entry)
    coordinator.store.async_load = AsyncMock(return_value={"point": {"previous": "charging", "occupied_hours": 2}})
    await coordinator.async_load()
    assert coordinator.totals["point"]["occupied_hours"] == 2
    assert coordinator.totals["point"]["previous"] is None
    coordinator.api.sources = AsyncMock(side_effect=RateLimited(900))
    with pytest.raises(UpdateFailed):
        await coordinator._async_update_data()
    with pytest.raises(UpdateFailed):
        await coordinator._async_update_data()
    coordinator.api.sources.assert_awaited_once()
    await hass.async_stop()


@pytest.mark.asyncio
async def test_options_search_preserves_selection_outside_radius(tmp_path):
    hass = make_hass(tmp_path)
    entry = ConfigEntry(
        version=1, minor_version=1, domain="mobidata", title="Test", data=settings(),
        source="user", unique_id="test", options={}, discovery_keys={}, subentries_data=None,
    )
    flow = MobiDataOptionsFlow()
    flow.hass = hass
    flow.handler = entry.entry_id
    with patch.object(hass.config_entries, "async_get_known_entry", return_value=entry), \
         patch.object(hass.config_entries, "async_entries", return_value=[entry]), \
         patch("custom_components.mobidata.config_flow.MobiDataApi.search", AsyncMock(return_value=({}, {}))):
        form = await flow.async_step_init(settings())
        assert form["step_id"] == "select"
        assert len(flow._points) == 4
        form = await flow.async_step_select({"selected": [], "new_search": True})
        assert form["step_id"] == "init"
        selected = list(points())[:2]
        with patch.object(hass.config_entries, "async_update_entry"):
            result = await flow.async_step_select({"selected": selected})
        assert len(result["data"]["points"]) == 2
    await hass.async_stop()


@pytest.mark.asyncio
async def test_api_error_breaks_observation_continuity(tmp_path):
    from custom_components.mobidata.api import ApiError
    hass = make_hass(tmp_path)
    entry = SimpleNamespace(entry_id="test", title="Test", options={}, data=settings(), async_on_unload=MagicMock())
    coordinator = MobiDataCoordinator(hass, entry)
    coordinator.totals = {"test": {"previous": "available", "free_hours": 2}}
    coordinator.api.sources = AsyncMock(side_effect=ApiError())
    with pytest.raises(UpdateFailed):
        await coordinator._async_update_data()
    assert coordinator.totals["test"]["previous"] is None
    assert coordinator.totals["test"]["free_hours"] == 2
    await hass.async_stop()
