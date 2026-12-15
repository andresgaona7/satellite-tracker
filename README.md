# satellite-tracker

This code works out where a ground-station antenna has to point to follow a
satellite across the sky. It takes the satellite's published orbit (a
two-line element set, or TLE) and moves it forward in time with SGP4. Then it
turns the satellite's position into the two angles a two-axis antenna mount
needs: **azimuth** (the compass direction) and **elevation** (the height above
the horizon).

Project write-up: **[Predicting Where a Satellite Will Be So an Antenna Can Follow It](TODO-WEBSITE-URL/posts/post_07/)**
<!-- TODO: replace TODO-WEBSITE-URL once the portfolio site is live. -->

## What the code shows

- **Look angles** ([`look_angles.py`](satellite_tracker/look_angles.py)): the
  station and the satellite are placed in an Earth-fixed frame. The range
  vector between them is rotated into the station's south-east-zenith frame,
  and the azimuth, elevation and range are read from that vector.
- **A small tracker interface** ([`tracker.py`](satellite_tracker/tracker.py)):
  set the satellite, set the ground station, and ask for the position and look
  angles at any moment. It also finds the next pass (rise, peak, set).
- **Swappable propagators** ([`propagator.py`](satellite_tracker/propagator.py)):
  - [`OpenSgp4Propagator`](satellite_tracker/open_sgp4.py), the default, uses
    the open-source [`sgp4`](https://pypi.org/project/sgp4/) package. Its
    output is in the TEME frame, which is rotated by Greenwich sidereal time
    into an Earth-fixed frame and converted to latitude, longitude and height
    on WGS-84 ([`geodesy.py`](satellite_tracker/geodesy.py)).
  - [`SaaPropagator`](satellite_tracker/saa.py) is an optional adapter for the
    U.S. Space Force's
    [Standardized Astrodynamic Algorithms](https://www.astrodynamicstandards.com/)
    SGP4 library, which the original project used. It runs on Windows only,
    and you download the library yourself (see below).
- **Sidereal time** ([`sidereal.py`](satellite_tracker/sidereal.py)): the
  textbook Greenwich and local sidereal time formula. The tests check it
  against a published worked example and against the IAU-82 formula.
- **The comparison tester** ([`compare.py`](satellite_tracker/compare.py)): it
  logs the tracker's predictions next to an independent reference, one row per
  moment, and reports the largest difference for each quantity. The
  references in the original project were public tracking websites, read
  with Selenium ([`references/websites.py`](satellite_tracker/references/websites.py)).
- **The logged comparisons** ([`data/comparisons/`](data/comparisons/)): the
  three original runs for FORMOSAT-5 from 2024.
- **The 3D viewer** ([`viewer.py`](satellite_tracker/viewer.py)): an OpenGL
  (vispy) window that draws the Earth, the satellite's predicted position and
  its recent track.
- **A C# version** ([`csharp/`](csharp/)): the same interface and look-angle
  calculation on .NET 8. It uses the open-source
  [SGP.NET](https://github.com/parzivail/SGP.NET) package, with an optional
  SAA adapter.

## Results from the logged comparisons

```
$ python examples/summarize_logs.py
log                           rows   Lon (deg)   Lat (deg)    Alt (km)    Az (deg)    El (deg)
2024-08-30_stltracker.csv       14      177.56      145.95        0.57      179.92       25.89
2024-09-03_n2yo.csv             16        0.02        0.07        0.15        0.05        0.04
2024-09-03_orbtrack.csv         16        0.03        0.01        0.09        0.10        0.03
```

Two of the trackers agree with the predictions to 0.1° or better. The third
(stltracker) disagrees by a wide margin, and the problem appeared to be on its
side: it seemed to use outdated orbit data. Each run covers about a minute
for one satellite, so the result is best summarised as "within 1°". The
predictions in these logs were made with the SAA library. The tests check
that the open-source propagator reproduces them.

The original log files had the azimuth and elevation column headers swapped.
The copies here have the headers corrected and the values left unchanged.

## Run it

Python 3.10 or newer:

```sh
python -m venv .venv && source .venv/bin/activate
pip install sgp4                      # core
python examples/track.py              # FORMOSAT-5 from Taipei on 2024-09-03, then its next pass
python examples/summarize_logs.py     # table above (standard library only)

pip install vispy PyQt5 numpy         # viewer
python examples/view_orbit.py --speed 400

pip install selenium                  # live comparison against a website (needs Chrome)
python examples/compare_live.py --site orbtrack --minutes 1
```

To track a satellite live, get a current TLE (for example from
[CelesTrak](https://celestrak.org/NORAD/elements/)) and pass
`--start now --line1 "..." --line2 "..."`. A TLE older than a few days
drifts by kilometres.

The website readers match the page layouts of n2yo.com and orbtrack.org from
2024. Websites change their markup, so expect to update the element ids
before using them.

C# (.NET 8 SDK):

```sh
dotnet test csharp/tests/SatelliteTracker.Tests
dotnet run --project csharp/src/SatelliteTracker.Demo
```

## Test

```sh
pip install pytest numpy sgp4
pytest -v              # or: python -m unittest discover -v
```

The tests cover:

- look angles in known geometries (overhead, the four compass directions,
  below the horizon), checked against an independent ENU formulation;
- sidereal time and GMST against published worked examples;
- geodetic round trips;
- the tracker and the pass finder, with a simulated orbit;
- the comparison tester, with a fake clock and a fake reference;
- the open-source propagator against the logged SAA predictions.

Tests that need `sgp4` or `numpy` are skipped if those packages are missing.
GitHub Actions runs everything, including the C# tests.

## Using the SAA library (optional, Windows)

The SAA library is not included here. It is distributed with its own license.
Download the SGP4 public release from astrodynamicstandards.com, then:

```sh
python examples/track.py --saa-lib C:\path\to\SGP4\Lib --saa-wrappers C:\path\to\SGP4\Driver_Examples\Python
dotnet build csharp/src/SatelliteTracker.Saa -p:SaaDir=C:\path\to\SGP4\Lib
```

## What changed from the original

This is a cleaned-up version of code I wrote at work. The organisation's
details have been left out, and so has the proprietary orbit library: its
DLLs, wrappers and documents are not in this repository. The open-source
`sgp4` package is the default instead. Other changes:

- The default ground station is Taipei city centre.
- The C# version moved from .NET 5 to .NET 8.
- The viewer draws a gridded globe unless you pass a map image.
- Look angles also return the range.
- The case where the satellite is due west no longer reports east.
- The comparison summary handles angles that wrap past 360°.
- The geodesy module, the pass finder and the tests are new.

## License

MIT, see [LICENSE](LICENSE).
