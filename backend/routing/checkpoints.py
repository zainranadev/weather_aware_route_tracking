"""Checkpoint sampling along a route polyline, with an ETA at each checkpoint.

Pure functions (no Django, no HTTP) so they are easy to test and reuse in the
weather and risk phases.

Model: the truck is assumed to move at the route's average speed, i.e. time is
proportional to distance travelled. Mile markers and ETAs are scaled to the
provider's reported distance and duration, so the last checkpoint always lands
exactly on the provider's totals even though we measure the polyline ourselves.
Rest breaks and traffic changes are not modelled.
"""
from __future__ import annotations

import math
from datetime import datetime, timedelta

EARTH_RADIUS_MILES = 3958.8
ALLOWED_INTERVALS = (10, 25, 50)
_EPSILON_MILES = 1e-6


def haversine_miles(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = p2 - p1
    dlmb = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * EARTH_RADIUS_MILES * math.asin(math.sqrt(a))


def build_checkpoints(
    geometry: list[list[float]],
    distance_miles: float,
    duration_seconds: float,
    departure: datetime,
    interval_miles: int,
) -> list[dict]:
    """Return checkpoints at mile 0, every `interval_miles`, and the destination.

    `geometry` is GeoJSON order: [[lng, lat], ...].
    Each checkpoint: {"index", "mile", "lat", "lng", "eta"} with `eta` a datetime.
    """
    if interval_miles <= 0:
        raise ValueError("interval_miles must be positive")
    if not geometry:
        raise ValueError("geometry must contain at least one point")

    # Cumulative measured distance at each vertex.
    cumulative = [0.0]
    for (lng1, lat1), (lng2, lat2) in zip(geometry, geometry[1:]):
        cumulative.append(cumulative[-1] + haversine_miles(lat1, lng1, lat2, lng2))
    measured_total = cumulative[-1]

    def make(index: int, fraction: float, lat: float, lng: float) -> dict:
        return {
            "index": index,
            "mile": round(fraction * distance_miles, 2),
            "lat": lat,
            "lng": lng,
            "eta": departure + timedelta(seconds=fraction * duration_seconds),
        }

    start_lng, start_lat = geometry[0]
    if measured_total <= _EPSILON_MILES:
        return [make(0, 0.0, start_lat, start_lng)]

    checkpoints = [make(0, 0.0, start_lat, start_lng)]
    scale = distance_miles / measured_total  # provider miles per measured mile
    step = interval_miles / scale            # interval expressed in measured miles

    segment = 0
    target = step
    while target < measured_total - _EPSILON_MILES:
        while cumulative[segment + 1] < target:
            segment += 1
        seg_len = cumulative[segment + 1] - cumulative[segment]
        t = (target - cumulative[segment]) / seg_len if seg_len > 0 else 0.0
        (lng1, lat1), (lng2, lat2) = geometry[segment], geometry[segment + 1]
        checkpoints.append(
            make(
                len(checkpoints),
                target / measured_total,
                lat1 + (lat2 - lat1) * t,
                lng1 + (lng2 - lng1) * t,
            )
        )
        target += step

    end_lng, end_lat = geometry[-1]
    checkpoints.append(make(len(checkpoints), 1.0, end_lat, end_lng))
    return checkpoints
