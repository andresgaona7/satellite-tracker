using System.Globalization;
using SatelliteTracker;

// Usage: dotnet run --project csharp/src/SatelliteTracker.Demo [-- <UTC start, ISO 8601, or "now">]
var start = args.Length > 0 && args[0] != "now"
    ? DateTime.Parse(args[0], CultureInfo.InvariantCulture, DateTimeStyles.AdjustToUniversal | DateTimeStyles.AssumeUniversal)
    : args.Length > 0 ? DateTime.UtcNow : new DateTime(2024, 9, 3, 11, 24, 44, DateTimeKind.Utc);

var tracker = new Tracker();
tracker.SetSatellite(SampleTles.Formosat5Line1, SampleTles.Formosat5Line2, SampleTles.Formosat5Name);
Console.WriteLine($"{tracker.Name} seen from {tracker.Station}");
foreach (var obs in tracker.Track(start, TimeSpan.FromSeconds(5), 10))
    Console.WriteLine(obs);
