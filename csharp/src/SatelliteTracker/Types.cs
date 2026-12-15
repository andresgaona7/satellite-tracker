namespace SatelliteTracker;

/// <summary>Where the satellite is over the Earth at one moment.</summary>
public readonly record struct SatelliteState(DateTime Time, double LatitudeDeg, double LongitudeDeg, double AltitudeKm);

public readonly record struct GroundStation(double LatitudeDeg, double LongitudeDeg, double HeightKm = 0)
{
    /// <summary>Taipei city centre. Any station works.</summary>
    public static readonly GroundStation Default = new(25.03, 121.56, 0.212);
}

public readonly record struct Observation(
    DateTime Time, double LatitudeDeg, double LongitudeDeg, double AltitudeKm,
    double AzimuthDeg, double ElevationDeg, double RangeKm)
{
    public bool Visible => ElevationDeg > 0;

    public override string ToString() =>
        $"{Time:yyyy-MM-dd HH:mm:ss}  lat {LatitudeDeg,8:F3}  lon {LongitudeDeg,9:F3}  " +
        $"alt {AltitudeKm,7:F2} km  az {AzimuthDeg,7:F2}  el {ElevationDeg,7:F2}";
}

/// <summary>Carries a two-line element set (TLE) forward in time.</summary>
public interface IPropagator
{
    void SetTle(string line1, string line2, string name = "");
    SatelliteState Propagate(DateTime timeUtc);
}

public class PropagationException(string message, Exception? inner = null) : Exception(message, inner);

public static class SampleTles
{
    // FORMOSAT-5, epoch 2024-08-29 20:19 UTC.
    public const string Formosat5Name = "FORMOSAT-5";
    public const string Formosat5Line1 = "1 42920U 17049A   24242.84665571  .00000801  00000-0  21496-3 0  9998";
    public const string Formosat5Line2 = "2 42920  98.2871 319.4904 0011040 302.6616  57.3513 14.50678577371504";
}
