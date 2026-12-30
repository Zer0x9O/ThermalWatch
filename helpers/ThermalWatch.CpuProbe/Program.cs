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

    private static int Probe(bool series, bool administrator)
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
            scans = Collect(series ? 6 : 1, () =>
            {
                var frame = new List<Processor>();
                times.Add(DateTimeOffset.UtcNow);
                foreach (IHardware hardware in opened.Hardware)
                {
                    if (hardware.HardwareType == HardwareType.Cpu)
                        frame.Add(ReadCpu(hardware));
                }
                return frame;
            }, () => Thread.Sleep(1000));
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

    // Accept only bounded CPU diagnostics with an optional final consent flag.
    internal static bool Allowed(string[] args, bool administrator) =>
        administrator
            ? args is ["--once" or "--series" or "--discover", "--allow-elevated"]
            : args is ["--once" or "--series" or "--discover"];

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
        if (!Allowed(args, administrator))
        {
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
        return Probe(args[0] == "--series", administrator);
    }
}
