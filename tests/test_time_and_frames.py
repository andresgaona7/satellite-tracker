import math
import unittest
from datetime import datetime, timezone

from satellite_tracker import geodesy, sidereal, tle
from satellite_tracker.propagator import PropagationError, validate_tle


class SiderealTest(unittest.TestCase):
    def test_textbook_example(self):
        # Duffett-Smith, Practical Astronomy with your Calculator: 1980-04-22
        # 14:36:51.67 UT gives GST 4h 40m 5.23s.
        t = datetime(1980, 4, 22, 14, 36, 51, 670000)
        self.assertEqual(sidereal.julian_date_0h(t), 2444351.5)
        h, m, s = sidereal.hours_to_hms(sidereal.gst_hours(t))
        self.assertEqual((h, m), (4, 40))
        self.assertAlmostEqual(s, 5.23, delta=0.02)

    def test_local_sidereal_time_adds_longitude(self):
        t = datetime(2024, 9, 3, 11, 24, 44)
        diff = (sidereal.lst_hours(t, 121.56) - sidereal.gst_hours(t)) % 24
        self.assertAlmostEqual(diff, 121.56 / 15, places=9)

    def test_agrees_with_iau82_gmst(self):
        for t in (datetime(2000, 1, 1, 12), datetime(2024, 9, 3, 11, 24, 44), datetime(2031, 6, 30, 23, 59, 59)):
            low = sidereal.gst_hours(t) * 15
            iau = math.degrees(geodesy.gmst_rad(geodesy.julian_date(t)))
            d = abs(low - iau) % 360
            self.assertLess(min(d, 360 - d), 0.001, t)  # under 0.25 s of time


class GeodesyTest(unittest.TestCase):
    def test_julian_date(self):
        self.assertEqual(geodesy.julian_date(datetime(2000, 1, 1, 12)), 2451545.0)
        aware = datetime(2000, 1, 1, 20, tzinfo=timezone.utc).astimezone()
        self.assertEqual(geodesy.julian_date(aware), 2451545.0 + 8 / 24)

    def test_gmst_vallado_example(self):
        # Vallado, Fundamentals of Astrodynamics, example 3-5:
        # 1992-08-20 12:14 UT1 gives GMST 152.578787886 deg.
        jd = geodesy.julian_date(datetime(1992, 8, 20, 12, 14))
        self.assertAlmostEqual(math.degrees(geodesy.gmst_rad(jd)), 152.578787886, places=5)

    def test_geodetic_round_trip(self):
        for lat, lon, h in ((0, 0, 0), (25.03, 121.56, 0.212), (-89.9, -170, 735), (60, 45, 20000)):
            back = geodesy.ecef_to_geodetic(*geodesy.geodetic_to_ecef(lat, lon, h))
            self.assertAlmostEqual(back[0], lat, places=9)
            self.assertAlmostEqual(back[1], lon, places=9)
            self.assertAlmostEqual(back[2], h, places=6)

    def test_teme_rotation_keeps_length_and_z(self):
        r = (4000.0, -3000.0, 5000.0)
        x, y, z = geodesy.teme_to_ecef(r, 2460556.97)
        self.assertAlmostEqual(math.hypot(x, y), 5000.0, places=9)
        self.assertEqual(z, 5000.0)

    def test_wrap_longitude(self):
        self.assertEqual(geodesy.wrap_longitude(190), -170)
        self.assertEqual(geodesy.wrap_longitude(-190), 170)
        self.assertEqual(geodesy.wrap_longitude(180), -180)


class TleValidationTest(unittest.TestCase):
    def test_sample_tles_are_valid(self):
        validate_tle(tle.FORMOSAT5_LINE1, tle.FORMOSAT5_LINE2)
        validate_tle(tle.ISS_LINE1, tle.ISS_LINE2)

    def test_rejects_bad_lines(self):
        bad_checksum = tle.FORMOSAT5_LINE1[:-1] + "0"
        for l1, l2 in (("1 bad", "2 bad"), (bad_checksum, tle.FORMOSAT5_LINE2),
                       (tle.FORMOSAT5_LINE1, tle.ISS_LINE2)):
            with self.assertRaises(PropagationError):
                validate_tle(l1, l2)


if __name__ == "__main__":
    unittest.main()
