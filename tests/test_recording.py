import csv
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from thermalwatch import demo, inventory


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
            with self.assertRaises(FileExistsError):
                demo.run(Path(folder))


class InventoryTests(unittest.TestCase):
    # Simulate Windows and replace the PowerShell call so this test runs on any build machine.
    @patch.object(inventory.sys, 'platform', 'win32')
    @patch.object(inventory.subprocess, 'run')
    def test_multiple_devices(self, mock_run):
        # Keep both graphics adapters in the result, as on a laptop with switchable graphics.
        devices = [{'kind': 'Display adapter', 'model': name} for name in ['Integrated', 'Discrete']]
        mock_run.return_value.stdout = json.dumps(devices)
        self.assertEqual(inventory.discover(), devices)

    @patch.object(inventory.sys, 'platform', 'linux')
    def test_platform_message(self):
        with self.assertRaisesRegex(OSError, 'Windows'):
            inventory.discover()
