"""Comparison tester: log the tracker's predictions next to an independent
reference, one row per moment, and summarise the largest differences.

In the original project the references were public satellite-tracking
websites, read with Selenium (see ``references/``). Any object with a
``sample()`` method that returns a ``ReferenceSample`` works, so the same
code can compare against a file, another library or a test double.
"""

from __future__ import annotations

import csv
import time as _time
from dataclasses import dataclass
from datetime import datetime
from typing import Callable, Iterable, Optional, Protocol

from .tracker import Tracker

QUANTITIES = ("Lon", "Lat", "Alt", "Az", "El")
COLUMNS = ["Time"] + [f"{q}{side}" for q in QUANTITIES for side in ("Ref", "Pred")]


@dataclass(frozen=True)
class ReferenceSample:
    time: datetime  # UTC
    longitude_deg: float
    latitude_deg: float
    altitude_km: float
    azimuth_deg: float
    elevation_deg: float


class ReferenceSource(Protocol):
    def sample(self) -> ReferenceSample:
        ...


@dataclass(frozen=True)
class ComparisonRow:
    time: datetime
    ref: tuple[float, float, float, float, float]  # lon, lat, alt, az, el
    pred: tuple[float, float, float, float, float]

    def as_csv(self) -> list:
        values = [f"{self.time:%Y-%m-%d %H:%M:%S}"]
        for r, p in zip(self.ref, self.pred):
            values += [round(r, 3), round(p, 3)]
        return values


def compare_once(tracker: Tracker, source: ReferenceSource) -> ComparisonRow:
    s = source.sample()
    o = tracker.observe(s.time)
    return ComparisonRow(
        s.time,
        (s.longitude_deg, s.latitude_deg, s.altitude_km, s.azimuth_deg, s.elevation_deg),
        (o.longitude_deg, o.latitude_deg, o.altitude_km, o.azimuth_deg, o.elevation_deg),
    )


def run_comparison(tracker: Tracker, source: ReferenceSource, duration_s: float,
                   interval_s: float = 5.0,
                   clock: Callable[[], float] = _time.monotonic,
                   sleep: Callable[[float], None] = _time.sleep,
                   on_row: Optional[Callable[[ComparisonRow], None]] = None) -> list[ComparisonRow]:
    rows: list[ComparisonRow] = []
    start = clock()
    while True:
        row = compare_once(tracker, source)
        rows.append(row)
        if on_row:
            on_row(row)
        if clock() - start >= duration_s:
            return rows
        sleep(interval_s)


def write_csv(path: str, rows: Iterable[ComparisonRow]) -> None:
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLUMNS)
        for row in rows:
            w.writerow(row.as_csv())


def read_csv(path: str) -> list[ComparisonRow]:
    rows = []
    with open(path, newline="") as f:
        for rec in csv.DictReader(f):
            t = datetime.strptime(rec["Time"], "%Y-%m-%d %H:%M:%S")
            ref = tuple(float(rec[f"{q}Ref"]) for q in QUANTITIES)
            pred = tuple(float(rec[f"{q}Pred"]) for q in QUANTITIES)
            rows.append(ComparisonRow(t, ref, pred))
    return rows


def angle_difference(a: float, b: float) -> float:
    """Smallest absolute difference between two angles in degrees."""
    d = abs(a - b) % 360
    return min(d, 360 - d)


def summarize(rows: Iterable[ComparisonRow]) -> dict[str, float]:
    """Largest absolute difference per quantity. Longitude and azimuth wrap."""
    worst = dict.fromkeys(QUANTITIES, 0.0)
    for row in rows:
        for q, r, p in zip(QUANTITIES, row.ref, row.pred):
            d = angle_difference(r, p) if q in ("Lon", "Az") else abs(r - p)
            worst[q] = max(worst[q], d)
    return worst
