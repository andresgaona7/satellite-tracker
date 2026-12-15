namespace SatelliteTracker;

/// <summary>Set the satellite, set the ground station, ask for position and look angles.</summary>
public sealed class Tracker(IPropagator propagator, GroundStation station)
{
    public Tracker() : this(new SgpNetPropagator(), GroundStation.Default) { }

    public IPropagator Propagator { get; } = propagator;
    public GroundStation Station { get; set; } = station;
    public string Name { get; private set; } = "";

    public void SetSatellite(string line1, string line2, string name = "")
    {
        Propagator.SetTle(line1, line2, name);
        Name = name;
    }

    public Observation Observe(DateTime timeUtc)
    {
        var s = Propagator.Propagate(timeUtc);
        var (az, el, range) = LookAngles.Compute(
            Station.LatitudeDeg, Station.LongitudeDeg, Station.HeightKm,
            s.LatitudeDeg, s.LongitudeDeg, s.AltitudeKm);
        return new Observation(timeUtc, s.LatitudeDeg, s.LongitudeDeg, s.AltitudeKm, az, el, range);
    }

    public IEnumerable<Observation> Track(DateTime startUtc, TimeSpan step, int count)
    {
        for (int i = 0; i < count; i++) yield return Observe(startUtc + i * step);
    }
}
