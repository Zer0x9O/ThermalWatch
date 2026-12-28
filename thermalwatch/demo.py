"""Exercise the storage path with the same synthetic run as the dashboard."""
import csv
import math
import sqlite3
from contextlib import closing
from pathlib import Path
from statistics import median

CHANNELS = [('gpu0', 'core', 'C'), ('cpu0', 'package', 'C'), ('gpu0', 'power', 'W')]


def samples(second):
    if second > 112:
        return None, None, None
    rise = min(14, max(0, (second - 70) * 0.54))
    gpu = 58 + rise + math.sin((second - 98) * 0.31)
    cpu = 65 + 2 * math.sin((second - 98) * 0.23)
    return gpu, cpu, 350


def record(db):
    db.execute('PRAGMA foreign_keys=ON')
    db.execute('PRAGMA journal_mode=WAL')
    db.execute('PRAGMA synchronous=FULL')
    db.executescript(Path(__file__).with_name('schema.sql').read_text(encoding='utf-8'))
    with db:
        db.execute("INSERT INTO sessions(id,source,state) VALUES(1,'demo','recording')")
        db.executemany('INSERT INTO channels(session_id,device_key,sensor,unit) VALUES(1,?,?,?)',
                       CHANNELS)

    # Keep each timestamp atomic. The demo knows the missing interval in advance.
    for second in range(121):
        with db:
            for channel, value in enumerate(samples(second), start=1):
                db.execute('INSERT INTO readings VALUES(?,?,?,?)',
                           (channel, second * 1000, value,
                            'valid' if value is not None else 'missing'))
    with db:
        db.execute("UPDATE sessions SET state='interrupted' WHERE id=1")


def export(db, path):
    query = """SELECT elapsed_ms, device_key, sensor, unit, value, quality
               FROM readings JOIN channels ON channels.id=channel_id
               ORDER BY elapsed_ms, channel_id"""
    with path.open('x', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream)
        result = db.execute(query)
        writer.writerow([field[0] for field in result.description])
        writer.writerows(result)


def run(folder):
    folder.mkdir(parents=True, exist_ok=False)
    with closing(sqlite3.connect(folder / 'session.sqlite')) as db:
        record(db)
        export(db, folder / 'readings.csv')
        for channel, (device, sensor, unit) in enumerate(CHANNELS, start=1):
            rows = db.execute("""SELECT value FROM readings WHERE channel_id=?
                                 AND elapsed_ms < 60000 AND quality='valid'""", (channel,))
            print(f'{device} {sensor} median: {median(row[0] for row in rows):.1f} {unit}')
    print(f'Simulated interruption. Final 8 seconds missing. Files saved in {folder}')
