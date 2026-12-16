"""Small asynchronous OCPDB client with safe sequential pagination."""

from __future__ import annotations

import asyncio
from urllib.parse import urljoin, urlsplit

import aiohttp

from .const import BASE_URL, VERSION
from .models import normalize_locations


class ApiError(Exception):
    """Transport, protocol, or schema error."""


class RateLimited(ApiError):
    """Server asked the client to back off."""

    def __init__(self, retry_after: int = 300):
        super().__init__("Rate limited")
        self.retry_after = max(60, min(retry_after, 86400))


class MobiDataApi:
    def __init__(self, session: aiohttp.ClientSession):
        self.session = session

    async def get(self, path: str, params: dict | None = None) -> dict:
        if path.startswith("/ocpdb/"):
            path = "https://api.mobidata-bw.de" + path
        elif path.startswith("/api/"):
            path = BASE_URL + path
        url = urljoin(BASE_URL + "/", path)
        parsed = urlsplit(url)
        if parsed.scheme != "https" or parsed.netloc != "api.mobidata-bw.de" or not parsed.path.startswith("/ocpdb/api/"):
            raise ApiError("Invalid pagination URL")
        try:
            async with self.session.get(
                url, params=params, timeout=aiohttp.ClientTimeout(total=30),
                headers={"User-Agent": f"HomeAssistant-MobiData/{VERSION}", "Accept": "application/json"},
            ) as response:
                if response.status == 429:
                    retry = response.headers.get("Retry-After", "300")
                    raise RateLimited(int(retry) if retry.isdigit() else 300)
                if response.status != 200:
                    raise ApiError(f"HTTP {response.status}")
                data = await response.json()
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
            raise ApiError("OCPDB request failed") from err
        if not isinstance(data, dict):
            raise ApiError("Expected a JSON object")
        return data

    async def items(self, path: str, params: dict | None = None, max_items: int = 1000) -> list[dict]:
        result, visited = [], set()
        for _ in range(50):
            marker = (path, repr(params))
            if marker in visited:
                raise ApiError("Pagination loop")
            visited.add(marker)
            data = await self.get(path, params)
            items = data.get("items")
            if not isinstance(items, list) or any(not isinstance(item, dict) for item in items):
                raise ApiError("Missing items array")
            result.extend(items)
            if len(result) > max_items:
                raise ApiError("Too many results; reduce the search radius")
            path = data.get("next_path")
            if not path:
                if data.get("total_count", len(result)) > len(result):
                    raise ApiError("Incomplete result; reduce the search radius")
                return result
            # next_path is supplied by the API, but must stay on the same origin.
            params = None
        raise ApiError("Too many pages")

    async def sources(self) -> dict[str, dict]:
        return {s["uid"]: s for s in await self.items("api/public/v1/sources")}

    async def search(self, settings: dict) -> tuple[dict[str, dict], dict[str, dict]]:
        params = {
            "lat": settings["location"]["latitude"],
            "lon": settings["location"]["longitude"],
            "radius": int(settings["radius"]), "limit": 100,
            "exclude_source_uid": "bnetza_api",
        }
        if settings.get("operator"):
            params["operator_name"] = settings["operator"]
        sources = await self.sources()
        locations = await self.items("api/public/ocpi/3.0/locations", params)
        points = normalize_locations(locations, sources)
        return points, sources

    async def location(self, location_id: str) -> dict:
        if not location_id.isdigit():
            raise ApiError("Invalid location ID")
        data = await self.get(f"api/public/ocpi/3.0/locations/{location_id}")
        # Detail endpoints return the resource directly (no OCPI envelope).
        if not isinstance(data.get("id"), (str, int)):
            raise ApiError("Missing location ID")
        return data

    async def evses(self, location_id: str) -> list[dict]:
        return await self.items("api/public/ocpi/3.0/evses", {"location_id": location_id, "limit": 100})
