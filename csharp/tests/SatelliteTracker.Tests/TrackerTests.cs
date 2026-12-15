using SatelliteTracker;
using Xunit;

public class LookAnglesTests
{
    private static double AngleDiff(double a, double b) { var d = Math.Abs(a - b) % 360; return Math.Min(d, 360 - d); }

    [Fact]
    public void DirectlyOverheadIsNinetyDegrees()
    {
        var (_, el, range) = LookAngles.Compute(10, 20, 0, 10, 20, 700);
        Assert.Equal(90, el, 6);
        Assert.Equal(700, range, 6);
    }

    [Theory]
    [InlineData(5, 0, 0)]
    [InlineData(0, 5, 90)]
    [InlineData(-5, 0, 180)]
    [InlineData(0, -5, 270)]
    public void CardinalDirectionsFromTheEquator(double dLat, double dLon, double expectedAz)
    {
        var (az, el, _) = LookAngles.Compute(0, 100, 0, dLat, 100 + dLon, 800);
        Assert.True(AngleDiff(az, expectedAz) < 1e-6, $"az {az}");
        Assert.True(el > 0);
    }

    [Fact]
    public void ReproducesALoggedPrediction()
    {
        // First row of data/comparisons/2024-09-03_n2yo.csv, station in Taipei.
        var (az, el, _) = LookAngles.Compute(25.03, 121.56, 0.212, 39.52, 162.91, 731.87);
        Assert.InRange(az, 56.944, 56.956);
        Assert.InRange(el, -9.636, -9.624);
    }

    [Fact]
    public void WrapsLongitude()
    {
        Assert.Equal(-170, LookAngles.WrapLongitude(190), 9);
        Assert.Equal(170, LookAngles.WrapLongitude(-190), 9);
    }
}

public class TrackerTests
{
    private sealed class FixedPropagator(SatelliteState state) : IPropagator
    {
        public (string, string, string)? Tle;
        public void SetTle(string line1, string line2, string name = "") => Tle = (line1, line2, name);
        public SatelliteState Propagate(DateTime timeUtc) => state with { Time = timeUtc };
    }

    [Fact]
    public void ObserveCombinesPropagatorAndLookAngles()
    {
        var prop = new FixedPropagator(new SatelliteState(default, 25.03, 121.56, 700));
        var tracker = new Tracker(prop, new GroundStation(25.03, 121.56, 0));
        tracker.SetSatellite("l1", "l2", "SAT");
        var obs = tracker.Observe(new DateTime(2024, 9, 3, 0, 0, 0, DateTimeKind.Utc));
        Assert.Equal(("l1", "l2", "SAT"), prop.Tle);
        Assert.Equal(90, obs.ElevationDeg, 6);
        Assert.True(obs.Visible);
    }

    [Fact]
    public void TrackSteps()
    {
        var tracker = new Tracker(new FixedPropagator(new SatelliteState(default, 0, 0, 700)), GroundStation.Default);
        var t0 = new DateTime(2024, 9, 3, 0, 0, 0, DateTimeKind.Utc);
        var times = tracker.Track(t0, TimeSpan.FromSeconds(10), 3).Select(o => o.Time).ToArray();
        Assert.Equal(new[] { t0, t0.AddSeconds(10), t0.AddSeconds(20) }, times);
    }
}

public class SgpNetPropagatorTests
{
    // (time, lon, lat, alt, az, el) predicted by the SAA library in the original project.
    public static IEnumerable<object[]> LoggedPredictions() => new[]
    {
        new object[] { "2024-09-03T11:24:44", 162.91, 39.52, 731.87, 56.95, -9.63 },
        new object[] { "2024-09-03T11:24:49", 162.82, 39.82, 731.97, 56.45, -9.61 },
    };

    [Theory]
    [MemberData(nameof(LoggedPredictions))]
    public void MatchesTheLoggedSaaPredictions(string time, double lon, double lat, double alt, double az, double el)
    {
        var tracker = new Tracker(new SgpNetPropagator(), new GroundStation(25.03, 121.56, 0.212));
        tracker.SetSatellite(SampleTles.Formosat5Line1, SampleTles.Formosat5Line2, SampleTles.Formosat5Name);
        var t = DateTime.SpecifyKind(DateTime.Parse(time, System.Globalization.CultureInfo.InvariantCulture), DateTimeKind.Utc);
        var obs = tracker.Observe(t);
        Assert.InRange(obs.LongitudeDeg, lon - 0.1, lon + 0.1);
        Assert.InRange(obs.LatitudeDeg, lat - 0.1, lat + 0.1);
        Assert.InRange(obs.AltitudeKm, alt - 1.0, alt + 1.0);
        Assert.InRange(obs.AzimuthDeg, az - 0.2, az + 0.2);
        Assert.InRange(obs.ElevationDeg, el - 0.2, el + 0.2);
    }

    [Fact]
    public void PropagateBeforeSetTleThrows() =>
        Assert.Throws<PropagationException>(() => new SgpNetPropagator().Propagate(DateTime.UtcNow));
}
