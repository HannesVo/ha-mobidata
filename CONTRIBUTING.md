# Contributing

Issues and pull requests are welcome. Use English or German. Include the integration version, HA version and a minimal reproduction. Do not post passwords, access tokens, entire HA configurations or private search locations.

Develop with Python matching your target Home Assistant release. Install Home Assistant, pytest, pytest-asyncio and ruff in a virtual environment. Run `python scripts/build_translations.py`, `python -m pytest -q` and `ruff check .`. CI also runs hassfest and HACS validation.

Use the shared coordinator and aiohttp session. Keep requests bounded and sequential, honour rate limits and do not download all of Germany for a local search. Test unknown status values, API errors, changed identifiers, and observation gaps. Keep translation keys and stable entity IDs backwards compatible. Document data sources separately from the MIT software licence.

This is an independent custom integration. Acceptance into this repository is not acceptance into Home Assistant Core or the HACS default catalog.
