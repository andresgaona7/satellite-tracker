"""Propagator backed by the open-source ``sgp4`` package (pip install sgp4).

This is the default. It runs on any platform. The original project used the
U.S. Space Force's Standardized Astrodynamic Algorithms library instead; see
``saa.py`` for an optional adapter to it.
"""

from __future__ import annotations

from datetime import datetime, timezone

from .geodesy import ecef_to_geodetic, julian_date, teme_to_ecef, wrap_longitude
from .propagator import PropagationError, SatelliteState, validate_tle

try:
    from sgp4.api import SGP4_ERRORS, Satrec
except ImportError:  # pragma: no cover - exercised only without the package
    Satrec = None
    SGP4_ERRORS = {}


class OpenSgp4Propagator:
    def __init__(self) -> None:
        if Satrec is None:
            raise ImportError("OpenSgp4Propagator needs the 'sgp4' package: pip install sgp4")
        self._sat = None
        self.name = ""

    def set_tle(self, line1: str, line2: str, name: str = "") -> None:
        validate_tle(line1, line2)
        try:
            self._sat = Satrec.twoline2rv(line1.strip(), line2.strip())
        except Exception as exc:  # malformed lines raise ValueError and friends
            raise PropagationError(f"invalid TLE: {exc}") from exc
        self.name = name

    def teme_position(self, time: datetime) -> tuple[float, float, float]:
        """Satellite position in the TEME frame (km)."""
        if self._sat is None:
            raise PropagationError("call set_tle() before propagate()")
        jd = julian_date(time)
        whole = float(int(jd))
        error, r, _ = self._sat.sgp4(whole, jd - whole)
        if error:
            raise PropagationError(SGP4_ERRORS.get(error, f"SGP4 error {error}"))
        return tuple(r)

    def propagate(self, time: datetime) -> SatelliteState:
        if time.tzinfo is None:
            time = time.replace(tzinfo=timezone.utc)
        r_ecef = teme_to_ecef(self.teme_position(time), julian_date(time))
        lat, lon, alt = ecef_to_geodetic(*r_ecef)
        return SatelliteState(time, lat, wrap_longitude(lon), alt)
