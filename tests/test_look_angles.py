import math
import random
import unittest

from satellite_tracker.look_angles import EARTH_RADIUS_KM, look_angles


def independent_look_angles(g, p):
    """Same geometry written a different way: ENU basis vectors and atan2."""
    def ecr(lat, lon, h):
        r = EARTH_RADIUS_KM + h
        lat, lon = math.radians(lat), math.radians(lon)
        return [r * math.cos(lat) * math.cos(lon), r * math.cos(lat) * math.sin(lon), r * math.sin(lat)]
    lat, lon = math.radians(g[0]), math.radians(g[1])
    d = [a - b for a, b in zip(ecr(*p), ecr(*g))]
    east = [-math.sin(lon), math.cos(lon), 0]
    north = [-math.sin(lat) * math.cos(lon), -math.sin(lat) * math.sin(lon), math.cos(lat)]
    up = [math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)]
    e, n, u = (sum(x * y for x, y in zip(d, axis)) for axis in (east, north, up))
    return math.degrees(math.atan2(e, n)) % 360, math.degrees(math.atan2(u, math.hypot(e, n)))


class LookAnglesTest(unittest.TestCase):
    def test_directly_overhead(self):
        az, el, rng = look_angles((10, 20, 0), (10, 20, 700))
        self.assertAlmostEqual(el, 90, places=6)
        self.assertAlmostEqual(rng, 700, places=6)

    def test_cardinal_directions_from_the_equator(self):
        cases = {(5, 0): 0, (0, 5): 90, (-5, 0): 180, (0, -5): 270}
        for (dlat, dlon), expected in cases.items():
            az, el, _ = look_angles((0, 100, 0), (dlat, 100 + dlon, 800))
            self.assertAlmostEqual(az, expected, places=6, msg=(dlat, dlon))
            self.assertGreater(el, 0)

    def test_far_side_of_the_earth_is_below_the_horizon(self):
        _, el, _ = look_angles((25, 121, 0), (-25, -59, 700))
        self.assertLess(el, -80)

    def test_same_point_points_up(self):
        az, el, rng = look_angles((1, 2, 3), (1, 2, 3))
        self.assertEqual((el, rng), (90, 0))

    def test_matches_an_independent_formulation(self):
        rng = random.Random(7)
        for _ in range(500):
            g = (rng.uniform(-80, 80), rng.uniform(-180, 180), rng.uniform(0, 3))
            p = (rng.uniform(-90, 90), rng.uniform(-180, 180), rng.uniform(200, 36000))
            az, el, _ = look_angles(g, p)
            az2, el2 = independent_look_angles(g, p)
            self.assertAlmostEqual(el, el2, places=6)
            diff = abs(az - az2) % 360
            self.assertLess(min(diff, 360 - diff), 1e-6)

    def test_reproduces_a_logged_prediction(self):
        # First row of data/comparisons/2024-09-03_n2yo.csv, station in Taipei.
        az, el, _ = look_angles((25.03, 121.56, 0.212), (39.52, 162.91, 731.87))
        self.assertAlmostEqual(az, 56.95, delta=0.006)
        self.assertAlmostEqual(el, -9.63, delta=0.006)


if __name__ == "__main__":
    unittest.main()
