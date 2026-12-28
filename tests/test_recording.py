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
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        demo.record(self.db)

    def test_gap(self):
        row = self.db.execute("""SELECT count(*),count(value),max(elapsed_ms)
                                 FROM readings WHERE quality='missing'""").fetchone()
        self.assertEqual(row, (24, 0, 120000))
        self.assertEqual(self.db.execute('SELECT state FROM sessions').fetchone(), ('interrupted',))

    def test_cursor(self):
        self.assertEqual(demo.samples(98), (72, 65, 350))
        self.assertIsNotNone(demo.samples(112)[0])
        self.assertIsNone(demo.samples(113)[0])

    def test_bad_sample(self):
        for value, state in [(0, 'missing'), (None, 'valid')]:
            with self.assertRaises(sqlite3.IntegrityError):
                self.db.execute('INSERT INTO readings VALUES(1,121000,?,?)', (value, state))

    def test_export(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'samples.csv'
            demo.export(self.db, path)
            with path.open(encoding='utf-8', newline='') as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 363)
            self.assertTrue(all(r['value'] == '' for r in rows[-24:]))
            with self.assertRaises(FileExistsError):
                demo.run(Path(folder))


class InventoryTests(unittest.TestCase):
    @patch.object(inventory.sys, 'platform', 'win32')
    @patch.object(inventory.subprocess, 'run')
    def test_multiple_devices(self, mock_run):
        devices = [{'kind': 'Display adapter', 'model': name} for name in ['Integrated', 'Discrete']]
        mock_run.return_value.stdout = json.dumps(devices)
        self.assertEqual(inventory.discover(), devices)

    @patch.object(inventory.sys, 'platform', 'linux')
    def test_platform_message(self):
        with self.assertRaisesRegex(OSError, 'Windows'):
            inventory.discover()
