"""Azimuth and elevation of a point in space, seen from a ground station.

This is the look-angle calculation the tracker hands to a two-axis antenna
mount. Both positions come in as latitude (deg), longitude (deg) and height
above the surface (km). They are placed on a sphere of radius
``EARTH_RADIUS_KM``, the range vector between them is rotated into the
station's south-east-zenith (topocentric horizon) frame, and the angles are
read from that vector.
"""

from __future__ import annotations

import math
from typing import NamedTuple, Sequence

# Equatorial radius used by the SGP4 (WGS-72) constants.
EARTH_RADIUS_KM = 6378.135


class LookAngles(NamedTuple):
    azimuth_deg: float  # clockwise from north, 0 to 360
    elevation_deg: float  # above the horizon, -90 to 90
    range_km: float  # straight-line distance from the station


def _to_ecr(lat_deg: float, lon_deg: float, height_km: float) -> tuple[float, float, float]:
    """Earth-centred, Earth-fixed (ECR) position on the reference sphere."""
    radius = EARTH_RADIUS_KM + height_km
    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)
    r_xy = radius * math.cos(lat)
    return r_xy * math.cos(lon), r_xy * math.sin(lon), radius * math.sin(lat)


def look_angles(ground_llh: Sequence[float], point_llh: Sequence[float]) -> LookAngles:
    """Look angles from ``ground_llh`` to ``point_llh``.

    Each argument is ``(latitude_deg, longitude_deg, height_km)``.
    """
    lat_g = math.radians(ground_llh[0])
    lon_g = math.radians(ground_llh[1])

    xg, yg, zg = _to_ecr(*ground_llh[:3])
    xp, yp, zp = _to_ecr(*point_llh[:3])
    rx, ry, rz = xp - xg, yp - yg, zp - zg

    # Rotate the range vector into the topocentric horizon frame (S, E, Z).
    rot_s = (math.sin(lat_g) * math.cos(lon_g) * rx
             + math.sin(lat_g) * math.sin(lon_g) * ry
             - math.cos(lat_g) * rz)
    rot_e = -math.sin(lon_g) * rx + math.cos(lon_g) * ry
    rot_z = (math.cos(lat_g) * math.cos(lon_g) * rx
             + math.cos(lat_g) * math.sin(lon_g) * ry
             + math.sin(lat_g) * rz)

    range_km = math.sqrt(rot_s ** 2 + rot_e ** 2 + rot_z ** 2)

    # Point straight up if the two positions coincide.
    el = math.pi / 2 if range_km == 0 else math.asin(rot_z / range_km)

    # Azimuth is measured from north, so south (rot_s > 0) adds half a turn.
    if rot_s == 0:
        az = math.pi / 2 if rot_e >= 0 else 3 * math.pi / 2
    else:
        az = math.atan(-rot_e / rot_s)
        if rot_s > 0:
            az += math.pi
    if az < 0:
        az += 2 * math.pi

    return LookAngles(math.degrees(az), math.degrees(el), range_km)
