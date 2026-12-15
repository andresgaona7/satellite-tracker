"""Sample two-line element sets used by the examples and tests.

TLEs go stale: predictions drift by kilometres a day once a TLE is more than
a few days old. For live tracking, fetch a current one, for example from
https://celestrak.org/NORAD/elements/.
"""

# FORMOSAT-5, epoch 2024-08-29 20:19 UTC (the set used for the logged comparisons).
FORMOSAT5_NAME = "FORMOSAT-5"
FORMOSAT5_NORAD_ID = 42920
FORMOSAT5_LINE1 = "1 42920U 17049A   24242.84665571  .00000801  00000-0  21496-3 0  9998"
FORMOSAT5_LINE2 = "2 42920  98.2871 319.4904 0011040 302.6616  57.3513 14.50678577371504"

# ISS (ZARYA), epoch 2024-08-29 17:15 UTC.
ISS_NAME = "ISS (ZARYA)"
ISS_LINE1 = "1 25544U 98067A   24242.71882240  .00086997  00000-0  15586-2 0  9992"
ISS_LINE2 = "2 25544  51.6404 311.0373 0011096 295.4645 147.2725 15.49143276469955"
