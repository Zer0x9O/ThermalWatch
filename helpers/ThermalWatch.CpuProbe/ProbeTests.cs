namespace ThermalWatch.CpuProbe;

// These checks use synthetic inputs only. No fixture enters a physical report.
internal static class ProbeTests
{
    internal static int Run()
    {
        var checks = new List<(string Name, bool Passed)>();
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
        foreach (var check in checks)
            Console.WriteLine($"{(check.Passed ? "PASS" : "FAIL")} {check.Name}");
        return checks.All(check => check.Passed) ? 0 : 1;
    }
}
