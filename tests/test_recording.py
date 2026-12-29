import csv
import sqlite3
import tempfile
import unittest
from pathlib import Path

from thermalwatch import demo


class RecordingTests(unittest.TestCase):
    def setUp(self):
        # Start every test with a fresh in-memory database so test order cannot affect results.
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        demo.record(self.db)

    def test_gap(self):
        # COUNT(*) includes all 24 missing rows. COUNT(value) skips their NULL values.
        row = self.db.execute("""SELECT count(*),count(value),max(elapsed_ms)
                                 FROM readings WHERE quality='missing'""").fetchone()
        self.assertEqual(row, (24, 0, 120000))
        self.assertEqual(self.db.execute('SELECT state FROM sessions').fetchone(), ('interrupted',))

    # Use the same reference second as the browser replay to catch drift in the demo curves.
    def test_cursor(self):
        self.assertEqual(demo.samples(98), (72, 65, 350))
        # Check both sides of the boundary to catch a gap that starts one second too early or late.
        self.assertIsNotNone(demo.samples(112)[0])
        self.assertIsNone(demo.samples(113)[0])

    def test_bad_sample(self):
        # A measured zero is a number. Missing readings must use NULL.
        for value, state in [(0, 'missing'), (None, 'valid')]:
            with self.assertRaises(sqlite3.IntegrityError):
                self.db.execute('INSERT INTO readings VALUES(1,121000,?,?)', (value, state))

    def test_export(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'samples.csv'
            demo.export(self.db, path)
            with path.open(encoding='utf-8', newline='') as stream:
                rows = list(csv.DictReader(stream))
            # The CSV keeps a row for every channel even when a reading is unavailable.
            self.assertEqual(len(rows), 363)
            self.assertTrue(all(r['value'] == '' for r in rows[-24:]))
            # A second export to this path must leave the first recording untouched.
            with self.assertRaises(FileExistsError):
                demo.run(Path(folder))
