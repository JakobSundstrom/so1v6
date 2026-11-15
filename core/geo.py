"""Geometri på WGS84, lokalt NED-plan (tillräckligt inom några kilometer)."""
from __future__ import annotations

import math


def m_per_deg(lat: float) -> tuple[float, float]:
    m_lat = 111320.0
    m_lon = 111320.0 * math.cos(math.radians(lat))
    return m_lat, m_lon


def wrap_deg(deg: float) -> float:
    return (deg + 360.0) % 360.0


def offset_latlon(lat: float, lon: float, heading_deg: float, dist_m: float) -> tuple[float, float]:
    m_lat, m_lon = m_per_deg(lat)
    east = dist_m * math.sin(math.radians(heading_deg))
    north = dist_m * math.cos(math.radians(heading_deg))
    return lat + north / m_lat, lon + east / m_lon


def ned_from(lat0: float, lon0: float, lat: float, lon: float) -> tuple[float, float]:
    """Öst, norr i meter från (lat0, lon0)."""
    m_lat, m_lon = m_per_deg(lat0)
    return (lon - lon0) * m_lon, (lat - lat0) * m_lat


def distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    east, north = ned_from(lat1, lon1, lat2, lon2)
    return math.hypot(east, north)


def bearing_deg(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    east, north = ned_from(lat1, lon1, lat2, lon2)
    return wrap_deg(math.degrees(math.atan2(east, north)))


def latlon_from_ned(lat0: float, lon0: float, east: float, north: float) -> tuple[float, float]:
    m_lat, m_lon = m_per_deg(lat0)
    return lat0 + north / m_lat, lon0 + east / m_lon
