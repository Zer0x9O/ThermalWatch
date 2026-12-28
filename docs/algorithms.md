# Recording lab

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
