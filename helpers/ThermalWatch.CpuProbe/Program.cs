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

    private static int Probe()
    {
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
            foreach (IHardware hardware in computer.Hardware)
            {
                if (hardware.HardwareType == HardwareType.Cpu)
                    devices.Add(ReadCpu(hardware));
            }
            if (devices.Count == 0)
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

        bool candidate = Found(devices);
        int code = error != null || cleanup != null ? 3 : candidate ? 0 : 2;
        Console.WriteLine(JsonSerializer.Serialize(new
        {
            Source = "LibreHardwareMonitorLib", StartedUtc = started,
            FinishedUtc = DateTimeOffset.UtcNow, Devices = devices,
            PackageCandidateFound = candidate, Error = error, CleanupError = cleanup,
            ExitCode = code
        }, new JsonSerializerOptions { WriteIndented = true }));
        return code;
    }

    public static int Main(string[] args)
    {
        // No arguments means no sensor access. Self-tests never open hardware.
        if (args is ["--self-test"])
            return ProbeTests.Run();
        if (args is not ["--once"])
        {
            Console.Error.WriteLine("Choose --self-test or --once.");
            return 1;
        }
        if (!OperatingSystem.IsWindows())
        {
            Console.Error.WriteLine("The physical probe requires Windows.");
            return 1;
        }
        try
        {
            // Refuse an administrator token. This phase has no elevated mode.
            using var identity = WindowsIdentity.GetCurrent();
            if (new WindowsPrincipal(identity).IsInRole(WindowsBuiltInRole.Administrator))
            {
                Console.Error.WriteLine("Use a standard, non-elevated terminal.");
                return 1;
            }
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine("Cannot verify standard permissions: " + Reason(ex));
            return 1;
        }
        return Probe();
    }
}
