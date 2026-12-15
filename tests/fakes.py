from datetime import datetime, timedelta

from satellite_tracker.propagator import SatelliteState


class CircularPropagator:
    """Satellite moving due north along one meridian at a fixed height."""

    def __init__(self, lon=121.56, alt=700.0, deg_per_s=0.06, t0=datetime(2024, 9, 3, 11, 0)):
        self.lon, self.alt, self.rate, self.t0 = lon, alt, deg_per_s, t0
        self.tle = None

    def set_tle(self, line1, line2, name=""):
        self.tle = (line1, line2, name)

    def propagate(self, time):
        s = (time.replace(tzinfo=None) - self.t0).total_seconds()
        angle = (-60 + self.rate * s) % 360  # angle around the orbit, from the equator
        lat = angle if angle <= 90 else (180 - angle if angle <= 270 else angle - 360)
        lon = self.lon if angle <= 90 or angle > 270 else self.lon + 180
        return SatelliteState(time, lat, (lon + 540) % 360 - 180, self.alt)


class ListReference:
    def __init__(self, samples):
        self.samples = list(samples)

    def sample(self):
        return self.samples.pop(0)


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def seconds(n):
    return timedelta(seconds=n)
