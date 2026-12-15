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


def tle_checksum(line: str) -> int:
    """Modulo-10 checksum of the first 68 characters (digits count, '-' is 1)."""
    return sum(int(c) if c.isdigit() else c == "-" for c in line[:68]) % 10


def validate_tle(line1: str, line2: str) -> None:
    """Raise PropagationError unless both lines look like a valid TLE."""
    for number, line in ((1, line1), (2, line2)):
        line = line.rstrip()
        if len(line) != 69 or not line.startswith(f"{number} "):
            raise PropagationError(f"TLE line {number} must be 69 characters starting with '{number} '")
        if not line[68].isdigit() or tle_checksum(line) != int(line[68]):
            raise PropagationError(f"TLE line {number} fails its checksum")
    if line1[2:7] != line2[2:7]:
        raise PropagationError("TLE lines are for different satellites")


def default_propagator() -> Propagator:
    """The open-source SGP4 propagator (needs the ``sgp4`` package)."""
    from .open_sgp4 import OpenSgp4Propagator

    return OpenSgp4Propagator()
