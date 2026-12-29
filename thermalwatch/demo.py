"""Exercise the storage path with the same synthetic run as the dashboard."""
import csv
import math
import sqlite3
from contextlib import closing
from pathlib import Path
from statistics import median

# The tuple returned by samples() must follow this order. Each position maps to a database channel.
CHANNELS = [('gpu0', 'core', 'C'), ('cpu0', 'package', 'C'), ('gpu0', 'power', 'W')]


def samples(second):
    # The last good reading is at 01:52. None becomes SQL NULL, leaving a visible gap in replay.
    if second > 112:
        return None, None, None
    # Start warming after 70 seconds at 0.54 degrees per second and cap the rise at 14 degrees.
    rise = min(14, max(0, (second - 70) * 0.54))
    # Both sine waves cross zero at second 98, the reference point used by the replay tests.
    gpu = 58 + rise + math.sin((second - 98) * 0.31)
    cpu = 65 + 2 * math.sin((second - 98) * 0.23)
    return gpu, cpu, 350


# ADR 0004: commit complete timestamps together and keep missing values explicit.
def record(db):
    # Enable relationship checks for this connection so readings cannot reference unknown channels.
    db.execute('PRAGMA foreign_keys=ON')
    # Use a write-ahead log and request a disk sync on each commit to limit loss after interruption.
    db.execute('PRAGMA journal_mode=WAL')
    db.execute('PRAGMA synchronous=FULL')
    # Resolve the schema relative to this module so the working directory can change.
    db.executescript(Path(__file__).with_name('schema.sql').read_text(encoding='utf-8'))
    with db:
        db.execute("INSERT INTO sessions(id,source,state) VALUES(1,'demo','recording')")
        db.executemany('INSERT INTO channels(session_id,device_key,sensor,unit) VALUES(1,?,?,?)',
                       CHANNELS)

    # Keep each timestamp atomic. The demo knows the missing interval in advance.
    # Include both 00:00 and 02:00. Three channels across 121 timestamps produce 363 rows.
    for second in range(121):
        with db:
            # SQLite assigns IDs starting at 1 in this new database. Keep the insert order aligned.
            for channel, value in enumerate(samples(second), start=1):
                # Store elapsed time in milliseconds so shorter sampling intervals will fit the same schema.
                db.execute('INSERT INTO readings VALUES(?,?,?,?)',
                           (channel, second * 1000, value,
                            'valid' if value is not None else 'missing'))
    with db:
        # The demo deliberately marks the session interrupted so the gap can be studied.
        db.execute("UPDATE sessions SET state='interrupted' WHERE id=1")


def export(db, path):
    # Attach device names and units to each reading so the CSV stands on its own.
    query = """SELECT elapsed_ms, device_key, sensor, unit, value, quality
               FROM readings JOIN channels ON channels.id=channel_id
               ORDER BY elapsed_ms, channel_id"""
    # Exclusive creation protects earlier exports. The CSV writer handles line endings.
    with path.open('x', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream)
        result = db.execute(query)
        # Use the query column names as headers so the header order follows the SELECT list.
        writer.writerow([field[0] for field in result.description])
        # Stream the cursor directly so missing values become empty CSV fields.
        writer.writerows(result)


def run(folder):
    # Refuse an existing directory before opening SQLite to protect earlier runs.
    folder.mkdir(parents=True, exist_ok=False)
    # The connection context handles transactions. closing() also releases the database file.
    with closing(sqlite3.connect(folder / 'session.sqlite')) as db:
        record(db)
        export(db, folder / 'readings.csv')
        for channel, (device, sensor, unit) in enumerate(CHANNELS, start=1):
            # Use only valid readings from seconds 0 through 59, before the simulated warming begins.
            rows = db.execute("""SELECT value FROM readings WHERE channel_id=?
                                 AND elapsed_ms < 60000 AND quality='valid'""", (channel,))
            print(f'{device} {sensor} median: {median(row[0] for row in rows):.1f} {unit}')
    print(f'Simulated interruption. Final 8 seconds missing. Files saved in {folder}')
