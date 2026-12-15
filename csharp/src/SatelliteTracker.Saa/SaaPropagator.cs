using AFSPC.AstroStds.Wrappers;

namespace SatelliteTracker.Saa;

/// <summary>
/// <see cref="IPropagator"/> on the SAA library's .NET wrappers, as in the
/// original project. Keep the native DLLs next to the executable.
/// </summary>
public sealed class SaaPropagator : IPropagator
{
    private long _satKey = -1;

    public void SetTle(string line1, string line2, string name = "")
    {
        if (_satKey >= 0) Remove();
        long key = TleWrapper.TleAddSatFrLines(line1, line2);
        if (key < 0) throw new PropagationException("the SAA library rejected the TLE");
        if (Sgp4PropWrapper.Sgp4InitSat(key) != 0)
            throw new PropagationException("the SAA library could not initialise the satellite");
        _satKey = key;
    }

    public void Remove()
    {
        if (_satKey < 0) return;
        TleWrapper.TleRemoveSat(_satKey);
        Sgp4PropWrapper.Sgp4RemoveSat(_satKey);
        _satKey = -1;
    }

    public SatelliteState Propagate(DateTime timeUtc)
    {
        if (_satKey < 0) throw new PropagationException("call SetTle() before Propagate()");
        double seconds = timeUtc.Second + timeUtc.Millisecond / 1000.0;
        double ds50Utc = TimeFuncWrapper.TimeComps2ToUTC(timeUtc.Year, timeUtc.Month, timeUtc.Day,
                                                         timeUtc.Hour, timeUtc.Minute, seconds);
        var llh = new double[3];
        if (Sgp4PropWrapper.Sgp4PropDs50UtcLLH(_satKey, ds50Utc, llh) != 0)
            throw new PropagationException("SAA propagation failed");
        return new SatelliteState(timeUtc, llh[0], LookAngles.WrapLongitude(llh[1]), llh[2]);
    }
}
