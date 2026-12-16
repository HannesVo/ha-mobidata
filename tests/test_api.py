"""Transport, pagination, and API error handling."""

from unittest.mock import AsyncMock, MagicMock
import unittest

from custom_components.mobidata.api import ApiError, MobiDataApi, RateLimited
from test_models import load


class ApiTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_search_normalization(self):
        api = MobiDataApi(MagicMock())
        api.get = AsyncMock(side_effect=[load("sources"), load("locations")])
        points, sources = await api.search({"location": {"latitude": 48.109, "longitude": 11.537}, "radius": 100})
        self.assertEqual(len(points), 4)
        self.assertIn("datex2_e_clearing_net", sources)
        params = api.get.call_args_list[1].args[1]
        self.assertEqual(params["radius"], 100)

    async def test_pagination_fetches_all_pages(self):
        api = MobiDataApi(MagicMock())
        api.get = AsyncMock(side_effect=[
            {"items": [{"id": 1}], "total_count": 2, "next_path": "/ocpdb/api/public/ocpi/3.0/evses?offset=1"},
            {"items": [{"id": 2}], "total_count": 2},
        ])
        self.assertEqual(await api.items("api/public/ocpi/3.0/evses"), [{"id": 1}, {"id": 2}])

    async def test_incomplete_or_looping_data_fails_closed(self):
        api = MobiDataApi(MagicMock())
        api.get = AsyncMock(return_value={"items": [], "total_count": 1})
        with self.assertRaises(ApiError):
            await api.items("api/public/ocpi/3.0/evses")
        api.get = AsyncMock(return_value={"items": [], "next_path": "same"})
        with self.assertRaises(ApiError):
            await api.items("same")

    async def test_off_origin_pagination_rejected_before_network(self):
        session = MagicMock()
        api = MobiDataApi(session)
        for path in ("https://evil.example/ocpdb/api/x", "https://api.mobidata-bw.de/other"):
            with self.assertRaises(ApiError):
                await api.get(path)
        session.get.assert_not_called()

    async def test_rate_limit_and_retry_after(self):
        session = MagicMock()
        response = MagicMock(status=429, headers={"Retry-After": "900"})
        session.get.return_value.__aenter__.return_value = response
        with self.assertRaises(RateLimited) as caught:
            await MobiDataApi(session).get("api/public/v1/sources")
        self.assertEqual(caught.exception.retry_after, 900)

    async def test_json_content_and_http_errors(self):
        session = MagicMock()
        response = MagicMock(status=200)
        response.json = AsyncMock(return_value=[])
        session.get.return_value.__aenter__.return_value = response
        with self.assertRaises(ApiError):
            await MobiDataApi(session).get("api/public/v1/sources")
        response.status = 503
        with self.assertRaises(ApiError):
            await MobiDataApi(session).get("api/public/v1/sources")

    async def test_url_variants_stay_on_ocpdb(self):
        session = MagicMock()
        response = MagicMock(status=200)
        response.json = AsyncMock(return_value={"items": []})
        session.get.return_value.__aenter__.return_value = response
        for path in ("/ocpdb/api/public/v1/sources", "/api/public/v1/sources", "api/public/v1/sources"):
            await MobiDataApi(session).get(path)
            self.assertEqual(session.get.call_args.args[0], "https://api.mobidata-bw.de/ocpdb/api/public/v1/sources")
