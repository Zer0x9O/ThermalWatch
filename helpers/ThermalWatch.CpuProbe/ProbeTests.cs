namespace ThermalWatch.CpuProbe;

// These checks use synthetic inputs only. No fixture enters a physical report.
internal static class ProbeTests
{
    internal static int Run()
    {
        var checks = new List<(string Name, bool Passed)>();
        // Simulate each token state without requesting privileges or sampling hardware.
        // Test permission matching and numeric limits without opening the CPU.
        {
            string[] timedArgs = ["--series", "--duration", "60", "--interval-ms", "1000"];
            string[] elevatedArgs = [.. timedArgs, "--allow-elevated"];
            checks.Add(("standard timed", Program.Allowed(timedArgs, false)));
            checks.Add(("elevated timed", Program.Allowed(elevatedArgs, true)));
            checks.Add(("timed consent required", !Program.Allowed(timedArgs, true)));
            checks.Add(("timed flag refused", !Program.Allowed(elevatedArgs, false)));
            checks.Add(("duration limit", !Program.Allowed(["--series", "--duration", "301", "--interval-ms", "1000"], false)));
            checks.Add(("interval limit", !Program.Allowed(["--series", "--duration", "60", "--interval-ms", "0"], false)));
            checks.Add(("incomplete plan", !Program.Allowed(["--series", "--duration", "60"], false)));
            checks.Add(("single mode unchanged", !Program.Allowed(["--once", "--duration", "60", "--interval-ms", "1000"], false)));

            // A 135 ms refresh must not turn a 1 s cadence into 1.135 s.
            // Virtual time is in milliseconds. These checks exercise scheduling only,
            // independently of the CPU sensors and the external reference logger.
            long virtualTick = 0;
            var timedStarts = new List<long>();
            var regularSeries = Program.Timed(60, 1000, () =>
            {
                timedStarts.Add(virtualTick);
                virtualTick += 135;
                return new List<Processor>();
            }, () => virtualTick, ms => virtualTick += ms);
            checks.Add(("sixty starts", regularSeries.Count == 60 && timedStarts[^1] == 59000));

            // A slow read skips the missed slot. It cannot produce a burst.
            virtualTick = 0;
            timedStarts.Clear();
            Program.Timed(4, 1000, () =>
            {
                timedStarts.Add(virtualTick);
                virtualTick += 1300;
                return new List<Processor>();
            }, () => virtualTick, ms => virtualTick += ms);
            checks.Add(("missed slot", timedStarts.SequenceEqual(new long[] { 0, 2000 })));
        }

        // Verify channel classification without loading hardware or changing privileges.
        checks.Add(("headroom", Program.Category("Temperature", "CPU Core #1 Distance to TjMax") == "ThermalHeadroom"));
        checks.Add(("case and trim", Program.Category("Temperature", "distance to TJMAX ") == "ThermalHeadroom"));
        checks.Add(("package temperature", Program.Category("Temperature", "CPU Package") == "Temperature"));
        checks.Add(("preserve provider type", Program.Category("Load", "Distance to TjMax") == "Load"));
        checks.Add(("power unit", Program.UnitFor("Power") == "W"));
        checks.Add(("unknown unit", Program.UnitFor("Other") == null));

        foreach (string mode in new[] { "--once", "--series", "--discover" })
        {
            checks.Add((mode + " standard", Program.Allowed([mode], false)));
            checks.Add((mode + " administrator default refused", !Program.Allowed([mode], true)));
            checks.Add((mode + " explicit administrator", Program.Allowed([mode, "--allow-elevated"], true)));
            checks.Add((mode + " standard flag refused", !Program.Allowed([mode, "--allow-elevated"], false)));
        }
        // Invalid requests must never reach the library.
        checks.Add(("no mode", !Program.Allowed([], true)));
        checks.Add(("flag alone", !Program.Allowed(["--allow-elevated"], true)));
        checks.Add(("unknown mode", !Program.Allowed(["--other", "--allow-elevated"], true)));
        checks.Add(("extra flag", !Program.Allowed(["--once", "--allow-elevated", "--allow-elevated"], true)));
        checks.Add(("self-test flag", !Program.Allowed(["--self-test", "--allow-elevated"], true)));

        var package = Reading.From("p", "CPU Package", 42.5);
        var core = Reading.From("c", "CPU Core #1", 48);
        var missing = Reading.From("m", "CPU Package", null);
        var first = new Processor("cpu-0", "Example", [core, missing], null);
        var second = new Processor("cpu-1", "Example", [package], null);

        // Preserve valid numeric observations while rejecting JSON-incompatible values.
        checks.Add(("fractional degrees", package.Value == 42.5 && package.Unit == "°C"));
        checks.Add(("zero", Reading.From("z", "CPU Package", 0).Value == 0));
        checks.Add(("missing value", missing.Error != null && missing.Value == null));
        checks.Add(("NaN", Reading.From("x", "CPU Package", double.NaN).Value == null));
        checks.Add(("infinity", Reading.From("x", "CPU Package", double.PositiveInfinity).Value == null));

        // Label comparison must not mix distinct sensors or identical model names.
        checks.Add(("empty scan", !Program.Found([])));
        checks.Add(("case and whitespace", Reading.From("x", " cpu package ", 28).PackageCandidate));
        checks.Add(("core only or missing package", !Program.Found([first])));
        checks.Add(("maximum", !Reading.From("x", "CPU Package Max", 45).PackageCandidate));
        checks.Add(("same model", Program.Found([first, second])));
        // A delayed value followed by loss must remain three distinct observations.
        int calls = 0, pauses = 0;
        var frames = Program.Collect(3, () => new List<Processor> { ++calls == 2 ? second : first },
            () => pauses++);
        checks.Add(("three polls and two waits", calls == 3 && pauses == 2));
        checks.Add(("delayed package", !Program.Found(frames[0]) && Program.Found(frames[1])));
        checks.Add(("no stale reuse", !Program.Found(frames[2])));
        var one = Program.Collect(1, () => new List<Processor> { first }, () => pauses++);
        checks.Add(("one shot never waits", one.Count == 1 && pauses == 2));

        foreach (var check in checks)
            Console.WriteLine($"{(check.Passed ? "PASS" : "FAIL")} {check.Name}");
        return checks.All(check => check.Passed) ? 0 : 1;
    }
}
