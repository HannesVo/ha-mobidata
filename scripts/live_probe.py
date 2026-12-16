"""Read-only smoke test of actual OCPDB endpoints."""

import asyncio
import json
from pathlib import Path
import sys

import aiohttp

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from custom_components.mobidata.api import MobiDataApi


async def main():
    async with aiohttp.ClientSession() as session:
        api = MobiDataApi(session)
        points, _ = await api.search({"location": {"latitude": 48.109, "longitude": 11.537},
                                     "radius": 100, "operator": "SWM"})
        assert len(points) == 4, f"Expected four points, got {len(points)}"
        for location_id in sorted({p["location_id"] for p in points.values()}):
            location = await api.location(location_id)
            evses = await api.evses(location_id)
            assert str(location["id"]) == location_id
            assert len(evses) == 2
        print(json.dumps({key: {"status": p["status"], "max_power_kw": p["max_power_kw"],
                                "license": p["license"]} for key, p in points.items()}, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
