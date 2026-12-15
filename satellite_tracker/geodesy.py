"""Time and frame conversions used by the open-source propagator.

SGP4 returns positions in TEME, a frame fixed to the stars (roughly). To get
latitude, longitude and height, the position is rotated by Greenwich mean
sidereal time into the Earth-fixed frame and then converted to geodetic
coordinates on the WGS-84 ellipsoid. Polar motion and the UT1-UTC offset are
ignored: both are well under the 0.1 deg level this tracker works at.
"""

from __future__ import annotations

import math
from datetime import datetime, timezone

WGS84_A_KM = 6378.137
WGS84_F = 1 / 298.257223563
WGS84_E2 = WGS84_F * (2 - WGS84_F)


def julian_date(t: datetime) -> float:
    """Julian date of a datetime (naive values are taken as UTC)."""
    if t.tzinfo is not None:
        t = t.astimezone(timezone.utc).replace(tzinfo=None)
    y, m = t.year, t.month
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 2 - a + a // 4
    day = t.day + (t.hour + (t.minute + (t.second + t.microsecond / 1e6) / 60) / 60) / 24
    return math.floor(365.25 * (y + 4716)) + math.floor(30.6001 * (m + 1)) + day + b - 1524.5


def gmst_rad(jd_ut1: float) -> float:
    """Greenwich mean sidereal time (IAU-82), radians in [0, 2*pi)."""
    t = (jd_ut1 - 2451545.0) / 36525
    seconds = (67310.54841 + (876600 * 3600 + 8640184.812866) * t
               + 0.093104 * t * t - 6.2e-6 * t ** 3)
    return math.radians((seconds % 86400) / 240) % (2 * math.pi)


def teme_to_ecef(r_teme: tuple[float, float, float], jd_ut1: float) -> tuple[float, float, float]:
    """Rotate a TEME position (km) about the z axis into the Earth-fixed frame."""
    theta = gmst_rad(jd_ut1)
    c, s = math.cos(theta), math.sin(theta)
    x, y, z = r_teme
    return c * x + s * y, -s * x + c * y, z


def geodetic_to_ecef(lat_deg: float, lon_deg: float, height_km: float) -> tuple[float, float, float]:
    lat, lon = math.radians(lat_deg), math.radians(lon_deg)
    n = WGS84_A_KM / math.sqrt(1 - WGS84_E2 * math.sin(lat) ** 2)
    return ((n + height_km) * math.cos(lat) * math.cos(lon),
            (n + height_km) * math.cos(lat) * math.sin(lon),
            (n * (1 - WGS84_E2) + height_km) * math.sin(lat))


def ecef_to_geodetic(x: float, y: float, z: float) -> tuple[float, float, float]:
    """Earth-fixed position (km) to (latitude_deg, longitude_deg, height_km)."""
    lon = math.atan2(y, x)
    p = math.hypot(x, y)
    lat = math.atan2(z, p * (1 - WGS84_E2))
    for _ in range(10):
        n = WGS84_A_KM / math.sqrt(1 - WGS84_E2 * math.sin(lat) ** 2)
        new_lat = math.atan2(z + WGS84_E2 * n * math.sin(lat), p)
        if abs(new_lat - lat) < 1e-13:
            lat = new_lat
            break
        lat = new_lat
    n = WGS84_A_KM / math.sqrt(1 - WGS84_E2 * math.sin(lat) ** 2)
    if abs(math.cos(lat)) > 1e-9:
        height = p / math.cos(lat) - n
    else:
        height = abs(z) - n * (1 - WGS84_E2)
    return math.degrees(lat), math.degrees(lon), height


def wrap_longitude(lon_deg: float) -> float:
    """Longitude in [-180, 180)."""
    return (lon_deg % 360 + 540) % 360 - 180
