"""Live data adapters for later (research/04 §1-2). Free public sources only; none is used by default.

- FAA NAS Status JSON: https://nasstatus.faa.gov/api/airport-events (updates every minute)
- NWS alerts:          https://api.weather.gov/alerts/active?area=MO (User-Agent header required)
- aviationweather.gov: https://aviationweather.gov/api/data/metar?ids=KMCI&format=json (custom User-Agent)
Paid / keyed sources (FlightAware AeroAPI, FAA SWIM) stay as documented stubs until the team approves them.
"""

from __future__ import annotations

import json
import urllib.request

USER_AGENT = "STORMDESK-ID701-class-project (educational prototype)"


def _get_json(url: str, timeout: float = 15.0):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


class NASStatusAdapter:
    URL = "https://nasstatus.faa.gov/api/airport-events"

    def airport(self, iata: str = "MCI") -> dict | None:
        """Current FAA status for one airport (ground stop, GDP, closure, delays), or None if normal."""
        data = _get_json(self.URL)
        for item in data:
            if item.get("airportId") == iata:
                return item
        return None


class NWSAlertsAdapter:
    URL = "https://api.weather.gov/alerts/active?area={area}"

    def active(self, area: str = "MO") -> list[dict]:
        data = _get_json(self.URL.format(area=area))
        return [f["properties"] for f in data.get("features", [])]


class AviationWeatherAdapter:
    URL = "https://aviationweather.gov/api/data/metar?ids={ids}&format=json"

    def metar(self, icao: str = "KMCI") -> list[dict]:
        return _get_json(self.URL.format(ids=icao))


class FlightAwareAdapter:
    """Stub: AeroAPI needs an API key (Personal tier allows academic use, $5/month free). Not enabled."""

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key

    def flights(self, *_args, **_kwargs):
        raise NotImplementedError("FlightAware AeroAPI is not enabled. Ask the team before adding a key.")
