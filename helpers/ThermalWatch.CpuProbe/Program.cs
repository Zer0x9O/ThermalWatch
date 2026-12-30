using System.Security.Principal;
using System.Text.Json;
using LibreHardwareMonitor.Hardware;

namespace ThermalWatch.CpuProbe;

// Preserve the source label even when the library cannot return a value.
internal sealed record Reading(string Id, string Label, double? Value, string? Error)
{
    public string Unit => "°C";

    // Keep CPU Package distinct from core maxima, averages and thermal headroom.
    public bool PackageCandidate => string.Equals(Label.Trim(), "CPU Package",
        StringComparison.OrdinalIgnoreCase);

    public static Reading From(string id, string label, double? value) =>
        value is double n && double.IsFinite(n)
            ? new Reading(id, label, n, null)
            : new Reading(id, label, null, "No finite temperature returned");
}

// Group readings by processor rather than by the displayed model name.
internal sealed record Processor(string Id, string Name, List<Reading> Temperatures, string? Error);

internal static class Program
{
    // Keep raw exception messages, file paths and account names out of the report.
    private static string Reason(Exception ex) => ex is UnauthorizedAccessException
        ? "Access denied" : ex.GetType().Name;

    private static Processor ReadCpu(IHardware cpu)
    {
        var values = new List<Reading>();
        string? error = null;
        try
        {
            // Request one refresh. Never reuse an older poll after a failed update.
            cpu.Update();
            foreach (ISensor sensor in cpu.Sensors)
            {
                if (sensor.SensorType != SensorType.Temperature)
                    continue;
                string id = sensor.Identifier.ToString();
                string label = sensor.Name;
                try
                {
                    values.Add(Reading.From(id, label, sensor.Value));
                }
                catch (Exception ex)
                {
                    // A single unreadable sensor must not erase its siblings.
                    values.Add(new Reading(id, label, null, Reason(ex)));
                }
            }
            if (values.Count == 0)
                error = "No CPU temperature sensors exposed";
        }
        catch (Exception ex)
        {
            error = Reason(ex);
        }
        return new Processor(cpu.Identifier.ToString(), cpu.Name, values, error);
    }

    // A matching label identifies a candidate for comparison, never proof of accuracy.
    internal static bool Found(IEnumerable<Processor> devices) =>
        devices.Any(cpu => cpu.Temperatures.Any(r => r.PackageCandidate && r.Value.HasValue));

    // LibreHardwareMonitorLib owns CPU reads and any underlying PawnIO access.
    // HWiNFO is an optional external reference. The validator aligns saved scan starts.
    // Keep one library session open. Repeated process starts would reset initialization.
    internal static List<List<Processor>> Collect(int count, Func<List<Processor>> sample, Action wait)
    {
        var scans = new List<List<Processor>>();
        for (int i = 0; i < count; i++)
        {
            if (i > 0)
                wait();
            scans.Add(sample());
        }
        return scans;
    }

    private static int Probe(bool series, bool administrator, int seconds, int interval)
    {
        var scans = new List<List<Processor>>();
        var times = new List<DateTimeOffset>();
        var devices = new List<Processor>();
        string? error = null;
        string? cleanup = null;
        var started = DateTimeOffset.UtcNow;
        Computer? computer = null;
        try
        {
            // ADR 0002 isolates the CPU experiment from NVIDIA and the browser.
            computer = new Computer { IsCpuEnabled = true };
            computer.Open();
            // Capture independent processor records for every refresh, including empty scans.
            var opened = computer;
            List<Processor> Sample()
            {
                var frame = new List<Processor>();
                // This timestamp precedes the sensor refresh. A reference logger may
                // observe a different instant even when both use one-second intervals.
                times.Add(DateTimeOffset.UtcNow);
                foreach (IHardware hardware in opened.Hardware)
                {
                    if (hardware.HardwareType == HardwareType.Cpu)
                        frame.Add(ReadCpu(hardware));
                }
                return frame;
            }

            // Preserve the original one-shot and six-scan behavior by default.
            if (seconds == 0)
                scans = Collect(series ? 6 : 1, Sample, () => Thread.Sleep(1000));
            else
            {
                var clock = System.Diagnostics.Stopwatch.StartNew();
                scans = Timed(seconds, interval, Sample, () => clock.ElapsedMilliseconds, Thread.Sleep);
            }
            if (scans.Count == 0)
                error = "No scans in the requested window";
            else
                devices = scans[^1];
            if (scans.Any(frame => frame.Count == 0))
                error = "No CPU device returned by the library";
        }
        catch (Exception ex)
        {
            error = Reason(ex);
        }
        finally
        {
            // Release library resources even after partial initialization.
            try { computer?.Close(); }
            catch (Exception ex) { cleanup = Reason(ex); }
        }

        // A series is a diagnostic history. An earlier value must never replace a later gap.
        if (series)
        {
            bool any = scans.Any(frame => Found(frame));
            bool failed = error != null || cleanup != null ||
                scans.Any(frame => frame.Any(cpu => cpu.Error != null));
            int status = failed ? 3 : any ? 0 : 2;
            var frames = scans.Select((frame, i) => new
            {
                Scan = i + 1, StartedUtc = times[i],
                CPUs = frame.Select(cpu => new
                {
                    cpu.Id, Total = cpu.Temperatures.Count,
                    Finite = cpu.Temperatures.Count(r => r.Value.HasValue),
                    // Report actual package observations only, with their original identifiers.
                    Packages = cpu.Temperatures.Where(r => r.PackageCandidate)
                        .Select(r => new { r.Id, r.Value, r.Unit, r.Error }),
                    cpu.Error
                })
            });
            Console.WriteLine(JsonSerializer.Serialize(new
            {
                Source = "LibreHardwareMonitorLib", Administrator = administrator, Scans = frames,
                // The window includes time zero and excludes its end.
                DurationSeconds = seconds == 0 ? (int?)null : seconds,
                IntervalMs = seconds == 0 ? (int?)null : interval,
                PlannedScans = seconds == 0 ? 6 : (seconds * 1000 + interval - 1) / interval,
                // Count snapshots here. Only offline alignment can count reference matches.
                ActualScans = scans.Count,
                AnyPackageCandidate = any, Error = error, CleanupError = cleanup, ExitCode = status
            }));
            return status;
        }

        // Preserve the original one-shot JSON contract used by doctor.
        bool candidate = Found(devices);
        int code = error != null || cleanup != null ? 3 : candidate ? 0 : 2;
        Console.WriteLine(JsonSerializer.Serialize(new
        {
            Source = "LibreHardwareMonitorLib", Administrator = administrator, StartedUtc = started,
            FinishedUtc = DateTimeOffset.UtcNow, Devices = devices,
            PackageCandidateFound = candidate, Error = error, CleanupError = cleanup,
            ExitCode = code
        }, new JsonSerializerOptions { WriteIndented = true }));
        return code;
    }

    // Preserve provider labels and identifiers. A thermal margin is a difference,
    // so it must never enter an average of absolute temperature readings.
    internal static string Category(string type, string label) =>
        type == "Temperature" && label.Trim().EndsWith("Distance to TjMax",
            StringComparison.OrdinalIgnoreCase) ? "ThermalHeadroom" : type;

    // Keep unknown sensor types visible without guessing their units.
    internal static string? UnitFor(string type) => type switch
    {
        "Temperature" or "ThermalHeadroom" => "°C",
        "Clock" => "MHz", "Load" => "%", "Power" => "W",
        "Voltage" => "V", "Current" => "A", _ => null
    };

    // Discover only CPU channels. Two refreshes allow rate counters to initialize.
    private static int Discover(bool administrator)
    {
        var devices = new List<object>();
        string? error = null, cleanup = null;
        int finite = 0;
        bool failed = false;
        var started = DateTimeOffset.UtcNow;
        Computer? computer = null;
        try
        {
            computer = new Computer { IsCpuEnabled = true };
            computer.Open();
            foreach (IHardware cpu in computer.Hardware)
            {
                if (cpu.HardwareType != HardwareType.Cpu)
                    continue;
                var sensors = new List<object>();
                string? deviceError = null;
                try
                {
                    cpu.Update();
                    Thread.Sleep(1000);
                    cpu.Update();
                    foreach (ISensor sensor in cpu.Sensors)
                    {
                        // A missing or non-finite reading remains null. Zero is valid.
                        var type = sensor.SensorType.ToString();
                        var category = Category(type, sensor.Name);
                        double? value = null;
                        string? reason = null;
                        try
                        {
                            if (sensor.Value is float number && float.IsFinite(number))
                            {
                                value = number;
                                finite++;
                            }
                            else
                                reason = "No finite value returned";
                        }
                        catch (Exception ex) { reason = Reason(ex); }
                        sensors.Add(new {
                            Id = sensor.Identifier.ToString(), Label = sensor.Name,
                            ProviderType = type, Category = category, Unit = UnitFor(category),
                            Value = value, Error = reason
                        });
                    }
                }
                catch (Exception ex)
                {
                    // Keep other processors and any completed channels in the report.
                    deviceError = Reason(ex);
                    failed = true;
                }
                devices.Add(new { Id = cpu.Identifier.ToString(), cpu.Name,
                    Sensors = sensors, Error = deviceError });
            }
            if (devices.Count == 0)
                error = "No CPU device returned by the library";
        }
        catch (Exception ex) { error = Reason(ex); }
        finally
        {
            // Match the original helper's cleanup behavior after partial initialization.
            try { computer?.Close(); }
            catch (Exception ex) { cleanup = Reason(ex); }
        }

        // Discovery success indicates some readable data, independent of CPU Package.
        int code = failed || error != null || cleanup != null ? 3 : finite == 0 ? 2 : 0;
        Console.WriteLine(JsonSerializer.Serialize(new {
            Source = "LibreHardwareMonitorLib", Administrator = administrator,
            StartedUtc = started, FinishedUtc = DateTimeOffset.UtcNow,
            Devices = devices, Finite = finite, Error = error, CleanupError = cleanup,
            ExitCode = code
        }, new JsonSerializerOptions { WriteIndented = true }));
        return code;
    }

    // Keep the same consent boundary for every physical command.
    internal static bool Allowed(string[] args, bool administrator) =>
        TryPlan(args, administrator, out _, out _);

    internal static bool TryPlan(string[] args, bool administrator, out int seconds, out int interval)
    {
        seconds = 0;
        interval = 1000;
        // A final flag is mandatory only for a token that is already elevated.
        bool consent = args.Length > 0 && args[^1] == "--allow-elevated";
        if (consent != administrator)
            return false;
        var request = consent ? args[..^1] : args;
        if (request is ["--once" or "--series" or "--discover"])
            return true;

        // Require both numeric arguments in a fixed order. No indefinite collection.
        if (request is not ["--series", "--duration", _, "--interval-ms", _])
            return false;
        return int.TryParse(request[2], System.Globalization.NumberStyles.None,
                   System.Globalization.CultureInfo.InvariantCulture, out seconds)
            && int.TryParse(request[4], System.Globalization.NumberStyles.None,
                   System.Globalization.CultureInfo.InvariantCulture, out interval)
            && seconds is >= 1 and <= 300
            && interval is >= 500 and <= 5000 && interval <= seconds * 1000;
    }

    // Schedule against elapsed time so refresh latency does not accumulate.
    // Tests supply a virtual clock. UTC timestamps still come from the actual scan.
    internal static List<List<Processor>> Timed(int seconds, int interval,
        Func<List<Processor>> sample, Func<long> elapsed, Action<int> sleep)
    {
        var scans = new List<List<Processor>>();
        long limit = seconds * 1000L;
        for (long due = 0; due < limit; due += interval)
        {
            long now = elapsed();
            while (now < due)
            {
                sleep((int)(due - now));
                now = elapsed();
            }
            if (now >= limit)
                break;
            // Skip elapsed slots after a delay instead of replaying missed reads.
            due = now / interval * interval;
            scans.Add(sample());
            long next = elapsed();
            if (next > due + interval)
                due = ((next - 1) / interval) * interval;
        }
        return scans;
    }

    public static int Main(string[] args)
    {
        // Self-tests exercise both token states without opening hardware.
        if (args is ["--self-test"])
            return ProbeTests.Run();
        if (!OperatingSystem.IsWindows())
        {
            Console.Error.WriteLine("The physical probe requires Windows.");
            return 1;
        }

        // Check the current token only. Never request elevation or retry automatically.
        bool administrator;
        try
        {
            using var identity = WindowsIdentity.GetCurrent();
            administrator = new WindowsPrincipal(identity)
                .IsInRole(WindowsBuiltInRole.Administrator);
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine("Cannot verify permissions: " + Reason(ex));
            return 1;
        }

        // Fail closed for mismatched tokens, extra options and empty arguments.
        if (!TryPlan(args, administrator, out int seconds, out int interval))
        {
            Console.Error.WriteLine("Timed syntax: --series --duration 1..300 --interval-ms 500..5000");
            Console.Error.WriteLine(administrator
                ? "Refused. Elevated diagnostics require --once, --series or --discover followed by --allow-elevated."
                : "Use --once, --series or --discover. The elevated flag requires an administrator terminal.");
            return 1;
        }

        // Keep the warning separate from the JSON report on standard output.
        if (administrator)
            Console.Error.WriteLine("WARNING: CPU diagnostics have administrator rights and may access a kernel driver. Only run trusted builds.");
        // Dispatch only after the same consent check used for temperatures.
        if (args[0] == "--discover")
            return Discover(administrator);
        return Probe(args[0] == "--series", administrator, seconds, interval);
    }
}
