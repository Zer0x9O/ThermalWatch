# Recording lab

## Explaining unmatched scans

The [diagnostic pass](measurement-quality.md) indexes all reference times and finite reference times separately. Binary search finds the closest timestamp and checks whether any finite value lies inside the inclusive tolerance. Identical distances prefer the earliest CSV row in file order. The assigned lag can differ from the nearest distance. Count a bracketing interval only once, even when it contains several unmatched scans.

## Offline CPU package comparison

The [validation procedure](cpu-validation.md) compares one package ID with one Celsius reference column at a time. For every finite pair within the tolerance, compute lag as reference time minus scan start. Sort candidates by absolute lag, then scan and row position. Accept a pair only if both positions are unused. This greedy rule avoids reusing a reference row but may leave a valid scan unmatched.

For matched readings let d equal ThermalWatch minus reference temperature in °C. Bias is the mean of d. MAE averages absolute differences. RMSE is the square root of the mean squared difference. The median and maximum use absolute differences. Pearson correlation is undefined if either series is constant. No matches produce an error. Unmatched scans never enter the error statistics.

Differences of +3 and -4 °C give bias -0.5 °C, MAE 3.5 °C and RMSE about 3.536 °C. Report matched counts beside these metrics.

Run the demo once, then look at the final seconds of the GPU trace. In a SQLite viewer, open output/demo/session.sqlite and run this query.

```sql
SELECT elapsed_ms, ROUND(value, 1) AS gpu_c, quality
FROM readings JOIN channels ON channels.id = channel_id
WHERE device_key = 'gpu0' AND sensor = 'core' AND elapsed_ms >= 112000
ORDER BY elapsed_ms;
```

The first row has a temperature. The next eight are missing. Replacing them with zero would create an artificial cooldown. Carrying the last value forward would imply that the sensor kept reporting.

## Implement the median and check it against Python

Save this block as lab.py in the repository root and run `python lab.py`. The application uses the standard library. This exercise shows what happens inside a median calculation.

```python
import sqlite3
from statistics import median
from timeit import repeat


def middle(values):
    ordered = sorted(values)
    if not ordered:
        raise ValueError("No valid observations")
    n = len(ordered)
    if n % 2:
        return ordered[n // 2]
    return (ordered[n // 2 - 1] + ordered[n // 2]) / 2


db = sqlite3.connect("file:output/demo/session.sqlite?mode=ro", uri=True)
try:
    rows = db.execute("""
        SELECT value FROM readings JOIN channels ON channels.id = channel_id
        WHERE device_key='gpu0' AND sensor='core'
          AND elapsed_ms < 60000 AND quality='valid'
    """)
    values = [row[0] for row in rows]
finally:
    db.close()

assert len(values) == 60
for sample in (values, values[:-1], [0], [9, 4, 4, 7]):
    assert middle(sample) == median(sample)
print("GPU median", round(median(values), 1))
for fn in (middle, median):
    timings = repeat(lambda: fn(values), number=1000, repeat=5)
    print(fn.__name__, round(median(timings) * 1000, 2), "microseconds per call")
```

For 60 readings the two middle positions are 29 and 30 when counting from zero. The GPU median rounds to 58.0°C. The timing excludes the database read so each implementation gets the same input.

## Compare workloads using Manhattan distance

Compare two windows using power and utilization. Scale differences by 20 W and 5 percentage points for this exercise. Moving from 350 W and 95% to 360 W and 90% gives a Manhattan distance of 10/20 + 5/5 = 1.5. Keep temperature out of that match because it is the outcome you want to investigate. These example scales need validation before real use.

## Exercise · distinguish temperature from headroom

In the [desktop report](development-guide.md#nvidia-sensor-check-on-windows), the GPU temperature was 29.31°C and its thermal margin was 55°C. A higher temperature and a lower margin can both indicate warming. Give them separate series and exclude unavailable fields from numerical summaries.

```python
# A missing optional reading must not contribute a false zero.
def available(values):
    return [value for value in values if value is not None]

# The margin can reach zero or become negative. Both values carry information.
assert available([55, 0, -2, None]) == [55, 0, -2]
```

The three command-line queries are individual observations. A workload baseline needs a defined sampling interval and comparable operating conditions.

## Sampling live counters

Use a monotonic clock to schedule polls and UTC to display when collection started. Subtract time spent collecting from the requested interval. If a poll overruns, wait a new interval to avoid a burst. Counters in a snapshot are sequential observations. They can have different driver averaging windows.

Power in milliwatts divided by 1,000 gives watts. Bytes divided by 1,048,576 give MiB. Preserve the sign of thermal margin. Keep memory utilization distinct from allocated VRAM. An active slowdown flag describes a driver condition. A single PCIe replay counter has no time baseline and cannot establish a thermal anomaly.

## Memory activity and capacity

The NVIDIA provider reads two independent counters. [NVIDIA defines memory utilization](https://docs.nvidia.com/deploy/nvidia-smi/#utilization) as the share of a sample interval with device-memory reads or writes. Capacity usage compares allocated bytes to total bytes.

```python
# Laptop example. Keep this percentage separate from driver-reported activity.
used_mib, total_mib = 321.5, 8192
allocated_percent = 100 * used_mib / total_mib
print(f"{allocated_percent:.2f}%")  # 3.92%
```

The [laptop run](development-guide.md#laptop-nvml-verification) showed 100% activity and 3.92% capacity usage. Avoid inferring memory exhaustion or peak bandwidth from the activity counter.

## Decisions behind the calculations

[ADR 0003](decisions/0003-provider-contract.md) preserves missing values separately from valid zeroes. [ADR 0004](decisions/0004-demo-storage.md) carries that distinction into SQLite. [ADR 0005](decisions/0005-json-settings.md) explains the sampling interval. When comparing sessions with different intervals, compare elapsed time and coverage before comparing sample counts.

### Package temperature candidates

The [probe](cpu-probe.md) requires a finite value and an exact CPU Package label after trimming whitespace and ignoring case. A core maximum or distance to a limit cannot replace the package measurement. No candidate enters an anomaly calculation during this experiment.
