"""The interface handed to the antenna side: set the satellite, set the
ground station, ask for position and look angles at any moment."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Iterator, Optional

from .look_angles import look_angles
from .propagator import Propagator, default_propagator


@dataclass(frozen=True)
class GroundStation:
    latitude_deg: float
    longitude_deg: float
    height_km: float = 0.0

    def llh(self) -> tuple[float, float, float]:
        return self.latitude_deg, self.longitude_deg, self.height_km


# Taipei city centre. Any station works; pass your own to Tracker.
DEFAULT_STATION = GroundStation(25.03, 121.56, 0.212)


@dataclass(frozen=True)
class Observation:
    time: datetime
    latitude_deg: float
    longitude_deg: float
    altitude_km: float
    azimuth_deg: float
    elevation_deg: float
    range_km: float

    @property
    def visible(self) -> bool:
        return self.elevation_deg > 0


class Tracker:
    def __init__(self, propagator: Optional[Propagator] = None,
                 station: GroundStation = DEFAULT_STATION) -> None:
        self.propagator = propagator if propagator is not None else default_propagator()
        self.station = station
        self.name = ""

    def set_satellite(self, line1: str, line2: str, name: str = "") -> None:
        self.propagator.set_tle(line1, line2, name)
        self.name = name

    def set_ground_station(self, station: GroundStation) -> None:
        self.station = station

    def observe(self, time: Optional[datetime] = None) -> Observation:
        if time is None:
            time = datetime.now(timezone.utc)
        state = self.propagator.propagate(time)
        sat_llh = (state.latitude_deg, state.longitude_deg, state.altitude_km)
        az, el, rng = look_angles(self.station.llh(), sat_llh)
        return Observation(time, state.latitude_deg, state.longitude_deg,
                           state.altitude_km, az, el, rng)

    def track(self, start: datetime, step: timedelta, count: int) -> Iterator[Observation]:
        for i in range(count):
            yield self.observe(start + i * step)

    def next_pass(self, start: datetime, horizon: timedelta = timedelta(days=1),
                  step: timedelta = timedelta(seconds=30)) -> Optional[tuple[Observation, Observation, Observation]]:
        """First pass above the horizon after ``start``: (rise, peak, set),
        each to within ``step``. None if there is no pass inside ``horizon``."""
        t, end = start, start + horizon
        prev = self.observe(t)
        rise = prev if prev.visible else None
        peak = prev
        while t < end:
            t += step
            obs = self.observe(t)
            if rise is None and obs.visible:
                rise, peak = obs, obs
            elif rise is not None:
                if obs.elevation_deg > peak.elevation_deg:
                    peak = obs
                if not obs.visible:
                    return rise, peak, obs
        return None


def format_observation(obs: Observation) -> str:
    return (f"{obs.time:%Y-%m-%d %H:%M:%S}  lat {obs.latitude_deg:8.3f}  lon {obs.longitude_deg:9.3f}  "
            f"alt {obs.altitude_km:7.2f} km  az {obs.azimuth_deg:7.2f}  el {obs.elevation_deg:7.2f}")
