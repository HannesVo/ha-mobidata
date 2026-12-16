# MobiData Charge Points

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=HannesVo&repository=ha-mobidata&category=integration)
[![Set up integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=mobidata)

Install through **HACS** first, then use **Set up integration** to open the GUI. Restart HA first if prompted.

Independent, read-only Home Assistant custom integration for public charging infrastructure from MobiData BW / OCPDB. It is not affiliated with Home Assistant, MobiData BW, NVBW or charging operators. Source code, docs and original icon are MIT licensed; API datasets retain their own licences. See [DATA_LICENSES.md](DATA_LICENSES.md).

## Install with HACS

1. In HACS, add `https://github.com/HannesVo/ha-mobidata` as a custom repository, category **Integration**.
2. Download it and restart Home Assistant.
3. Open **Settings → Devices & services → Add integration → MobiData Ladepunkte**.
4. Choose the search centre on the map (defaults to your HA home), radius, optional operator and minimum connector power.
5. Select up to 50 EVSEs from the distance-sorted results. Change the search/selection later through **Options**.

Manual installation: copy `custom_components/mobidata` into your HA configuration's `custom_components` directory and restart. This is a custom repository, not a claim of inclusion in the HACS default catalog or HA Core.

## Entities and maps

Each selected EVSE becomes a device with status, source status timestamp, nominal connector power, available binary sensor, occupancy and persistent observed free/occupied-time counters. Each selection also provides free/known-point counts, last fetch and data-health diagnostics. Status entities have numeric latitude/longitude attributes and work in HA's built-in Map card. Markers at the same physical station can overlap.

Polling defaults to five minutes. Shared OCPI 3.0 requests are limited to selected locations, pagination is sequential, static metadata refreshes daily and HTTP 429 backs off. Unknown/missing/stale data is not treated as free. A source's last refresh is checked separately from its status-change time, because an unchanged status can legitimately be old.

The counters measure observed intervals, not billable charging sessions. Downtime, restarts and unknown states break continuity; no time is backfilled. Use HA Recorder, History Stats or Utility Meter for charts and daily/monthly analysis. Five-minute polling can miss short transitions. No live kW, vehicle SoC or departure prediction is implied by nominal connector power.

## Privacy and removal

Search coordinates and filters are sent to MobiData BW; no API key or vehicle telemetry is required. The location selector/map uses HA's configured map services. Using its optional address search sends the query directly to OpenStreetMap, as indicated in the dialog. Public EVSE IDs can reveal monitored locations: inspect diagnostics before sharing.

Remove an entry in Settings → Devices & services to remove its local observation totals, then uninstall with HACS and restart if desired. HA Recorder retention is managed separately. [Issues](https://github.com/HannesVo/ha-mobidata/issues) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Detailed German documentation](README.md).
