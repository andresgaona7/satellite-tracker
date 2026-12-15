"""Greenwich and local sidereal time, low-precision method.

Sidereal time is the angle the Earth has turned relative to the stars. It is
what links an orbit (fixed to the stars) to a ground station (turning with
the Earth). This module uses the textbook formula from "Practical Astronomy
with your Calculator" (Duffett-Smith), which is good to a fraction of a
second and easy to check by hand. ``geodesy.gmst_rad`` gives the IAU-82
version used for the frame conversion; the tests check that they agree.
"""

from __future__ import annotations

import math
from datetime import datetime


def julian_date_0h(date: datetime) -> float:
    """Julian date at 0 h UT of ``date``'s calendar day (Gregorian calendar)."""
    y, m, d = date.year, date.month, date.day
    if m <= 2:
        y -= 1
        m += 12
    a = math.floor(y / 100)
    b = 2 - a + math.floor(a / 4)
    c = math.floor(365.25 * y)
    e = math.floor(30.6001 * (m + 1))
    return b + c + e + d + 1720994.5


def decimal_hours(date: datetime) -> float:
    return date.hour + (date.minute + (date.second + date.microsecond / 1e6) / 60) / 60


def gst_hours(date: datetime) -> float:
    """Greenwich sidereal time in hours (0 to 24) for a UT ``date``."""
    t = (julian_date_0h(date) - 2451545.0) / 36525
    t0 = 6.697374558 + 2400.051336 * t + 0.000025862 * t * t
    t0 %= 24
    return (t0 + decimal_hours(date) * 1.002737909) % 24


def lst_hours(date: datetime, longitude_deg: float) -> float:
    """Local sidereal time in hours (0 to 24) at an east-positive longitude."""
    return (gst_hours(date) + longitude_deg / 15) % 24


def hours_to_hms(hours: float) -> tuple[int, int, float]:
    h = math.floor(hours)
    minutes = (hours - h) * 60
    m = math.floor(minutes)
    return h, m, (minutes - m) * 60
