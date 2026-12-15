"""Log the tracker next to a public tracking website for a few minutes.

    python examples/compare_live.py --site orbtrack --minutes 1 --out results.csv

Needs selenium and Chrome. The site readers match the 2024 page layouts and
may need updating; see satellite_tracker/references/websites.py.
"""

import argparse

from common import add_common_args, make_tracker

from satellite_tracker import GroundStation
from satellite_tracker.compare import run_comparison, summarize, write_csv
from satellite_tracker.references.websites import N2yoReference, OrbtrackReference
from satellite_tracker.tle import FORMOSAT5_NORAD_ID


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_common_args(parser)
    parser.add_argument("--site", choices=["n2yo", "orbtrack"], default="orbtrack")
    parser.add_argument("--norad-id", type=int, default=FORMOSAT5_NORAD_ID)
    parser.add_argument("--minutes", type=float, default=1)
    parser.add_argument("--interval", type=float, default=5)
    parser.add_argument("--out", default="results.csv")
    args = parser.parse_args()

    tracker = make_tracker(args)
    if args.site == "n2yo":
        print("Make sure the observer on n2yo matches --station.")
        source = N2yoReference(args.norad_id)
    else:
        source = OrbtrackReference(args.name)
        lat, lon = source.wait_for_observer()
        tracker.set_ground_station(GroundStation(lat, lon, args.station[2]))

    rows = run_comparison(tracker, source, args.minutes * 60, args.interval,
                          on_row=lambda r: print(r.as_csv()))
    write_csv(args.out, rows)
    print("Largest differences:", {k: round(v, 3) for k, v in summarize(rows).items()})


if __name__ == "__main__":
    main()
