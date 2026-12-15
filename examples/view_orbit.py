"""3D viewer: one orbit of FORMOSAT-5, sped up 400 times.

    pip install vispy PyQt5 numpy
    python examples/view_orbit.py --speed 400 [--texture earth.jpg]
"""

import argparse

from common import add_common_args, make_tracker, parse_time

from satellite_tracker.viewer import run_viewer


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_common_args(parser)
    parser.add_argument("--start", default="2024-09-03T11:00:00", help="UTC ISO time or 'now'")
    parser.add_argument("--speed", type=float, default=400)
    parser.add_argument("--texture", help="equirectangular Earth image (optional)")
    args = parser.parse_args()
    run_viewer(make_tracker(args), parse_time(args.start), args.speed, texture=args.texture)


if __name__ == "__main__":
    main()
