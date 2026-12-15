import os
import tempfile
import unittest
from datetime import datetime

from satellite_tracker.compare import (ReferenceSample, angle_difference, read_csv, run_comparison,
                                       summarize, write_csv)
from satellite_tracker.tracker import GroundStation, Tracker

from .fakes import CircularPropagator, FakeClock, ListReference, seconds

DATA = os.path.join(os.path.dirname(__file__), "..", "data", "comparisons")
T0 = datetime(2024, 9, 3, 11, 0)


class TrackerTest(unittest.TestCase):
    def setUp(self):
        self.prop = CircularPropagator()
        self.tracker = Tracker(self.prop, GroundStation(25.03, 121.56, 0.0))

    def test_set_satellite_reaches_the_propagator(self):
        self.tracker.set_satellite("l1", "l2", "SAT")
        self.assertEqual(self.prop.tle, ("l1", "l2", "SAT"))
        self.assertEqual(self.tracker.name, "SAT")

    def test_satellite_on_the_station_meridian(self):
        # Heading north on the station's meridian: due south before it
        # passes the station's latitude, due north after.
        before = self.tracker.observe(T0 + seconds(1000))  # lat 0
        after = self.tracker.observe(T0 + seconds(1800))  # lat 48
        self.assertAlmostEqual(before.azimuth_deg, 180, places=6)
        self.assertLess(angle_difference(after.azimuth_deg, 0), 1e-6)

    def test_track_steps(self):
        obs = list(self.tracker.track(T0, seconds(10), 4))
        self.assertEqual([o.time for o in obs], [T0 + seconds(10 * i) for i in range(4)])

    def test_next_pass_peaks_overhead(self):
        rise, peak, set_ = self.tracker.next_pass(T0, step=seconds(1))
        self.assertTrue(rise.time < peak.time < set_.time)
        self.assertGreater(peak.elevation_deg, 89)
        # Peak is when the satellite crosses the station latitude.
        self.assertAlmostEqual(peak.latitude_deg, 25.03, delta=0.3)
        self.assertFalse(set_.visible)

    def test_no_pass_when_never_visible(self):
        tracker = Tracker(CircularPropagator(lon=-58.44), GroundStation(25.03, 121.56, 0.0))
        tracker.propagator.rate = 0.0  # parked at latitude -60 on the far side
        self.assertIsNone(tracker.next_pass(T0, step=seconds(600)))


class CompareTest(unittest.TestCase):
    def test_angle_difference_wraps(self):
        self.assertAlmostEqual(angle_difference(359.9, 0.1), 0.2)
        self.assertAlmostEqual(angle_difference(-170, 170), 20)

    def test_run_comparison_against_an_exact_reference(self):
        tracker = Tracker(CircularPropagator(), GroundStation(25.03, 121.56, 0.0))
        samples = []
        for i in range(10):
            o = tracker.observe(T0 + seconds(5 * i))
            samples.append(ReferenceSample(o.time, o.longitude_deg, o.latitude_deg + 0.05,
                                           o.altitude_km, o.azimuth_deg, o.elevation_deg))
        clock = FakeClock()
        rows = run_comparison(tracker, ListReference(samples), duration_s=20, interval_s=5,
                              clock=clock, sleep=clock.sleep)
        self.assertEqual(len(rows), 5)  # t = 0, 5, 10, 15, 20
        worst = summarize(rows)
        self.assertAlmostEqual(worst["Lat"], 0.05, places=9)
        self.assertEqual(worst["Lon"], 0)

        path = os.path.join(tempfile.mkdtemp(), "r.csv")
        write_csv(path, rows)
        back = read_csv(path)
        self.assertEqual(len(back), 5)
        self.assertAlmostEqual(summarize(back)["Lat"], 0.05, places=3)

    def test_logged_comparisons(self):
        # The two trackers that agreed stay well inside 1 deg; the third,
        # which seemed to use old orbit data, does not.
        for name in ("2024-09-03_n2yo.csv", "2024-09-03_orbtrack.csv"):
            worst = summarize(read_csv(os.path.join(DATA, name)))
            for q in ("Lon", "Lat", "Az", "El"):
                self.assertLessEqual(worst[q], 0.1001, (name, q))
            self.assertLessEqual(worst["Alt"], 0.15001)
        worst = summarize(read_csv(os.path.join(DATA, "2024-08-30_stltracker.csv")))
        self.assertGreater(worst["Az"], 1)


if __name__ == "__main__":
    unittest.main()
