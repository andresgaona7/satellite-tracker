namespace SatelliteTracker;

/// <summary>
/// Azimuth and elevation of a point in space seen from a ground station. Both
/// positions are placed on a sphere of radius <see cref="EarthRadiusKm"/>, the
/// range vector is rotated into the station's south-east-zenith frame, and
/// the angles are read from it.
/// </summary>
public static class LookAngles
{
    /// <summary>Equatorial radius used by the SGP4 (WGS-72) constants.</summary>
    public const double EarthRadiusKm = 6378.135;

    public static (double AzimuthDeg, double ElevationDeg, double RangeKm) Compute(
        double grdLatDeg, double grdLonDeg, double grdHeightKm,
        double satLatDeg, double satLonDeg, double satHeightKm)
    {
        double latG = grdLatDeg * Math.PI / 180, lonG = grdLonDeg * Math.PI / 180;
        var (xg, yg, zg) = ToEcr(grdLatDeg, grdLonDeg, grdHeightKm);
        var (xp, yp, zp) = ToEcr(satLatDeg, satLonDeg, satHeightKm);
        double rx = xp - xg, ry = yp - yg, rz = zp - zg;

        double rotS = Math.Sin(latG) * Math.Cos(lonG) * rx + Math.Sin(latG) * Math.Sin(lonG) * ry - Math.Cos(latG) * rz;
        double rotE = -Math.Sin(lonG) * rx + Math.Cos(lonG) * ry;
        double rotZ = Math.Cos(latG) * Math.Cos(lonG) * rx + Math.Cos(latG) * Math.Sin(lonG) * ry + Math.Sin(latG) * rz;

        double range = Math.Sqrt(rotS * rotS + rotE * rotE + rotZ * rotZ);
        double el = range == 0 ? Math.PI / 2 : Math.Asin(rotZ / range);

        double az;
        if (rotS == 0)
            az = rotE >= 0 ? Math.PI / 2 : 3 * Math.PI / 2;
        else
        {
            az = Math.Atan(-rotE / rotS);
            if (rotS > 0) az += Math.PI;
        }
        if (az < 0) az += 2 * Math.PI;

        return (az * 180 / Math.PI, el * 180 / Math.PI, range);
    }

    private static (double X, double Y, double Z) ToEcr(double latDeg, double lonDeg, double heightKm)
    {
        double r = EarthRadiusKm + heightKm, lat = latDeg * Math.PI / 180, lon = lonDeg * Math.PI / 180;
        return (r * Math.Cos(lat) * Math.Cos(lon), r * Math.Cos(lat) * Math.Sin(lon), r * Math.Sin(lat));
    }

    public static double WrapLongitude(double lonDeg) => ((lonDeg % 360) + 540) % 360 - 180;
}
