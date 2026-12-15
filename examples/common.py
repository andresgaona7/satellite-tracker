"""Shared command-line options for the examples."""

import argparse
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from satellite_tracker import GroundStation, Tracker  # noqa: E402
from satellite_tracker import tle  # noqa: E402


def add_common_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--line1", default=tle.FORMOSAT5_LINE1, help="TLE line 1 (default: FORMOSAT-5)")
    parser.add_argument("--line2", default=tle.FORMOSAT5_LINE2, help="TLE line 2")
    parser.add_argument("--name", default=tle.FORMOSAT5_NAME)
    parser.add_argument("--station", nargs=3, type=float, metavar=("LAT", "LON", "HEIGHT_KM"),
                        default=(25.03, 121.56, 0.212), help="ground station (default: Taipei)")
    parser.add_argument("--saa-lib", help="use the SAA library: folder with its DLLs (Windows only)")
    parser.add_argument("--saa-wrappers", help="folder with the SAA Python wrappers")


def parse_time(text: str) -> datetime:
    if text == "now":
        return datetime.now(timezone.utc)
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)


def make_tracker(args: argparse.Namespace) -> Tracker:
    if args.saa_lib:
        from satellite_tracker.saa import SaaPropagator

        propagator = SaaPropagator(args.saa_lib, args.saa_wrappers or args.saa_lib)
    else:
        from satellite_tracker.open_sgp4 import OpenSgp4Propagator

        propagator = OpenSgp4Propagator()
    tracker = Tracker(propagator, GroundStation(*args.station))
    tracker.set_satellite(args.line1, args.line2, args.name)
    return tracker
