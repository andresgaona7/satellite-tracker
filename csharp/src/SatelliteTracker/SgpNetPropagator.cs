using SGPdotNET.Observation;

namespace SatelliteTracker;

/// <summary>Propagator backed by the open-source SGP.NET package.</summary>
public sealed class SgpNetPropagator : IPropagator
{
    private Satellite? _satellite;

    public void SetTle(string line1, string line2, string name = "")
    {
        try
        {
            _satellite = new Satellite(string.IsNullOrEmpty(name) ? "UNKNOWN" : name, line1.Trim(), line2.Trim());
        }
        catch (Exception ex)
        {
            throw new PropagationException($"invalid TLE: {ex.Message}", ex);
        }
    }

    public SatelliteState Propagate(DateTime timeUtc)
    {
        if (_satellite is null) throw new PropagationException("call SetTle() before Propagate()");
        var utc = DateTime.SpecifyKind(timeUtc, DateTimeKind.Utc);
        try
        {
            var geo = _satellite.Predict(utc).ToGeodetic();
            return new SatelliteState(utc, geo.Latitude.Degrees, LookAngles.WrapLongitude(geo.Longitude.Degrees), geo.Altitude);
        }
        catch (Exception ex) when (ex is not PropagationException)
        {
            throw new PropagationException($"propagation failed: {ex.Message}", ex);
        }
    }
}
