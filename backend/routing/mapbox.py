"""Thin Mapbox client: geocoding + driving directions with alternatives.

Kept free of Django views/serializers so later phases (checkpoints, weather,
risk) can reuse the parsed route dicts without touching HTTP concerns.
"""
from __future__ import annotations

import requests
from django.conf import settings

GEOCODE_URL = "https://api.mapbox.com/search/geocode/v6/forward"
DIRECTIONS_URL = "https://api.mapbox.com/directions/v5/mapbox/driving/{coords}"
METERS_PER_MILE = 1609.344
TIMEOUT_SECONDS = 10


class ProviderError(Exception):
    """A failure talking to (or configuring) an upstream provider."""

    def __init__(self, message: str, status: int = 502):
        super().__init__(message)
        self.status = status


class LocationNotFound(ProviderError):
    def __init__(self, query: str):
        super().__init__(f"Couldn't find a location matching '{query}'.", status=422)


class RouteNotFound(ProviderError):
    def __init__(self):
        super().__init__("No drivable route exists between those locations.", status=422)


def _token() -> str:
    if not settings.MAPBOX_TOKEN:
        raise ProviderError("MAPBOX_TOKEN is not configured on the server.", status=500)
    return settings.MAPBOX_TOKEN


def _get(url: str, params: dict) -> dict:
    try:
        resp = requests.get(url, params=params, timeout=TIMEOUT_SECONDS)
    except requests.RequestException as exc:
        raise ProviderError("The routing provider could not be reached.") from exc
    if resp.status_code != 200:
        raise ProviderError(f"The routing provider returned HTTP {resp.status_code}.")
    return resp.json()


def geocode(query: str) -> dict:
    """Resolve free text to {"name", "lat", "lng"}."""
    params = {"q": query, "limit": 1, "access_token": _token()}
    if settings.GEOCODE_COUNTRY:
        params["country"] = settings.GEOCODE_COUNTRY
    features = _get(GEOCODE_URL, params).get("features", [])
    if not features:
        raise LocationNotFound(query)
    feature = features[0]
    lng, lat = feature["geometry"]["coordinates"]
    props = feature.get("properties", {})
    return {"name": props.get("full_address") or props.get("name") or query, "lat": lat, "lng": lng}


def get_routes(origin: dict, destination: dict) -> list[dict]:
    """Return up to 3 driving routes (fastest first) with GeoJSON [lng, lat] geometry."""
    coords = f"{origin['lng']},{origin['lat']};{destination['lng']},{destination['lat']}"
    params = {
        "alternatives": "true",
        "geometries": "geojson",
        "overview": "full",
        "access_token": _token(),
    }
    data = _get(DIRECTIONS_URL.format(coords=coords), params)
    if data.get("code") != "Ok" or not data.get("routes"):
        raise RouteNotFound()

    routes = []
    for index, raw in enumerate(data["routes"][:3], start=1):
        legs = raw.get("legs") or [{}]
        routes.append(
            {
                "id": f"route-{index}",
                "summary": legs[0].get("summary", ""),
                "distance_miles": round(raw["distance"] / METERS_PER_MILE, 1),
                "duration_seconds": int(raw["duration"]),
                "geometry": raw["geometry"]["coordinates"],
            }
        )
    return routes
