"""The small interface every orbit propagator in this repo implements."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True)
class SatelliteState:
    """Where the satellite is over the Earth at one moment."""

    time: datetime
    latitude_deg: float
    longitude_deg: float
    altitude_km: float


class Propagator(Protocol):
    """Carries a two-line element set (TLE) forward in time."""

    def set_tle(self, line1: str, line2: str, name: str = "") -> None:
        ...

    def propagate(self, time: datetime) -> SatelliteState:
        ...


class PropagationError(RuntimeError):
    pass


def default_propagator() -> Propagator:
    """The open-source SGP4 propagator (needs the ``sgp4`` package)."""
    from .open_sgp4 import OpenSgp4Propagator

    return OpenSgp4Propagator()
