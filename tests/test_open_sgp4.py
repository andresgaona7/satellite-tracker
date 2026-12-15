"""Tests of the open-source propagator. Skipped when 'sgp4' is not installed."""

import os
import unittest
from datetime import datetime, timedelta, timezone

from satellite_tracker import tle
from satellite_tracker.compare import read_csv
from satellite_tracker.propagator import PropagationError
from satellite_tracker.tracker import GroundStation, Tracker

try:
    from satellite_tracker.open_sgp4 import OpenSgp4Propagator

    OpenSgp4Propagator()
    HAVE_SGP4 = True
except ImportError:
    HAVE_SGP4 = False

DATA = os.path.join(os.path.dirname(__file__), "..", "data", "comparisons")


@unittest.skipUnless(HAVE_SGP4, "pip install sgp4")
class OpenSgp4Test(unittest.TestCase):
    def setUp(self):
        self.tracker = Tracker(OpenSgp4Propagator(), GroundStation(25.03, 121.56, 0.212))
        self.tracker.set_satellite(tle.FORMOSAT5_LINE1, tle.FORMOSAT5_LINE2, tle.FORMOSAT5_NAME)

    def test_altitude_and_inclination_are_plausible(self):
        lats = []
        t0 = datetime(2024, 9, 3, 11, 0, tzinfo=timezone.utc)
        for minute in range(0, 100, 2):  # one orbit is about 99 minutes
            obs = self.tracker.observe(t0 + timedelta(minutes=minute))
            self.assertTrue(700 < obs.altitude_km < 760, obs)
            lats.append(obs.latitude_deg)
        # Sun-synchronous orbit at 98.3 deg inclination reaches about 81.7 deg latitude.
        self.assertAlmostEqual(max(abs(x) for x in lats), 81.7, delta=1.5)

    def test_reproduces_the_logged_saa_predictions(self):
        # The 'Pred' columns of the n2yo log came from the SAA library with
        # the station in Taipei. The open-source propagator should match.
        for row in read_csv(os.path.join(DATA, "2024-09-03_n2yo.csv")):
            obs = self.tracker.observe(row.time.replace(tzinfo=timezone.utc))
            lon, lat, alt, az, el = row.pred
            self.assertAlmostEqual(obs.longitude_deg, lon, delta=0.1)
            self.assertAlmostEqual(obs.latitude_deg, lat, delta=0.1)
            self.assertAlmostEqual(obs.altitude_km, alt, delta=1.0)
            self.assertAlmostEqual(obs.azimuth_deg, az, delta=0.2)
            self.assertAlmostEqual(obs.elevation_deg, el, delta=0.2)

    def test_bad_tle_raises(self):
        with self.assertRaises(PropagationError):
            OpenSgp4Propagator().set_tle("1 bad", "2 bad")

    def test_propagate_before_set_tle_raises(self):
        with self.assertRaises(PropagationError):
            OpenSgp4Propagator().propagate(datetime(2024, 9, 3, tzinfo=timezone.utc))


if __name__ == "__main__":
    unittest.main()
