# API, data licences and attribution

The MIT licence in `LICENSE` covers this repository's software, documentation and original integration artwork. It does **not** relicense data fetched from external providers. No official Home Assistant, MobiData BW, NVBW or operator logos are used; the integration icon is original artwork.

## MobiData BW / Open ChargePoint DataBase

- Provider/platform: MobiData BW / NVBW, Open ChargePoint DataBase (OCPDB).
- Base URL: https://api.mobidata-bw.de/ocpdb
- Documentation: https://api.mobidata-bw.de/ocpdb/documentation/public.html
- Source metadata, including licences: https://api.mobidata-bw.de/ocpdb/api/public/v1/sources
- Usage and recommended endpoints: https://api.mobidata-bw.de/
- Access strategies: https://github.com/binary-butterfly/ocpdb/blob/main/docs/access_strategies.md

Public access needs no API key. Applications should identify themselves using a User-Agent; the platform also recommends reverse DNS for the requesting IP. This integration supplies `HomeAssistant-MobiData/<version>` and uses bounded OCPI 3.0 requests with sequential pagination. It polls only the explicitly selected locations/EVSEs, refreshes static data daily, observes HTTP 429/Retry-After, and does not promise service availability or operator data accuracy.

MobiData's public charging-data factsheet describes open data licences including Datenlizenz Deutschland – Namensnennung 2.0 and CC BY 4.0:
https://mobidata-bw.de/data/MobiData-BW-Factsheet-Ladesaeulendaten.pdf

For **each actual source**, retain and inspect `attribution_license`, `attribution_contributor`, `attribution_url` and `public_url` from the sources endpoint. These are exposed on status entities as `license`, `contributor`, `license_url` and `source_url`. A missing source licence field is not a blanket grant of CC0 rights.

## Examples of applicable source licences

| Source | Published source metadata | Obligations |
| --- | --- | --- |
| e-clearing.net (`datex2_e_clearing_net`, including the Schöttlstraße fixture data) | CC0 1.0 (`cc-zero`) | Reuse, transformation, storage and redistribution allowed under CC0; no provider endorsement implied |
| EnBW / Eco-Movement / Bundesnetzagentur | CC BY 4.0 in the source metadata | Credit the named provider, link licence and source, and indicate modifications |
| MobiData bundled data under DL-DE-BY-2.0, where applicable | Datenlizenz Deutschland – Namensnennung 2.0 | Name provider, link licence and dataset, indicate modifications |

Always check current source metadata before republishing data; this table records the licences consulted during development and is not a substitution for the particular dataset's terms.

- CC0: https://creativecommons.org/publicdomain/zero/1.0/
- CC BY 4.0: https://creativecommons.org/licenses/by/4.0/
- DL-DE-BY-2.0: https://www.govdata.de/dl-de/by-2-0

Suggested attribution: **Data: MobiData BW / NVBW, Open ChargePoint DataBase, api.mobidata-bw.de; original provider and source licence as identified in the entity's source attributes. Processed and translated by this integration.**

Local observed occupancy counters are derived from polling results. They are estimates with gaps and sampling limits, not operator billing or session records. Licence/source notices still belong with any redistributed underlying data or derivative datasets.

## Maps

The configuration GUI uses Home Assistant's built-in location selector; the integration does not operate a tile server or geocoder. Preserve the map providers' attribution as displayed by HA. Public charge-point coordinates are attached to status entities for HA's built-in map card. Configured search coordinates and filters are sent to MobiData BW; no vehicle telemetry is sent.
