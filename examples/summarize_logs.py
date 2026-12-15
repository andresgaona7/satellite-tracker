"""Largest differences between the tracker and each public tracker, from the
logs in data/comparisons/. Needs only the standard library."""

import glob
import os

from common import sys  # noqa: F401  (puts the package on the path)

from satellite_tracker.compare import QUANTITIES, read_csv, summarize

UNITS = {"Lon": "deg", "Lat": "deg", "Alt": "km", "Az": "deg", "El": "deg"}


def main() -> None:
    root = os.path.join(os.path.dirname(__file__), "..", "data", "comparisons")
    print(f"{'log':28}{'rows':>6}" + "".join(f"{q + ' (' + UNITS[q] + ')':>12}" for q in QUANTITIES))
    for path in sorted(glob.glob(os.path.join(root, "*.csv"))):
        rows = read_csv(path)
        worst = summarize(rows)
        print(f"{os.path.basename(path):28}{len(rows):>6}" + "".join(f"{worst[q]:>12.2f}" for q in QUANTITIES))


if __name__ == "__main__":
    main()
