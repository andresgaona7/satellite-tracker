"""Print position and look angles over time, then the next pass.

    python examples/track.py                          # FORMOSAT-5 from Taipei, 2024-09-03
    python examples/track.py --start now --line1 ... --line2 ...   # live, with a fresh TLE
"""

import argparse
from datetime import timedelta

from common import add_common_args, make_tracker, parse_time

from satellite_tracker.tracker import format_observation


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_common_args(parser)
    parser.add_argument("--start", default="2024-09-03T11:24:44", help="UTC ISO time or 'now'")
    parser.add_argument("--steps", type=int, default=10)
    parser.add_argument("--step-seconds", type=float, default=5)
    args = parser.parse_args()

    tracker = make_tracker(args)
    start = parse_time(args.start)
    print(f"{tracker.name} seen from {tracker.station}")
    for obs in tracker.track(start, timedelta(seconds=args.step_seconds), args.steps):
        print(format_observation(obs))

    found = tracker.next_pass(start)
    if found is None:
        print("\nNo pass in the next 24 hours.")
    else:
        rise, peak, set_ = found
        print(f"\nNext pass: rises {rise.time:%H:%M:%S} at az {rise.azimuth_deg:.0f}, "
              f"peaks {peak.time:%H:%M:%S} at el {peak.elevation_deg:.1f}, sets {set_.time:%H:%M:%S} (UTC)")


if __name__ == "__main__":
    main()
