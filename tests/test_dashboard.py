"""Check the offline dashboard without requiring Windows hardware."""
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from thermalwatch.dashboard import ROOT, build
from thermalwatch.inventory import Device


class DashboardTests(unittest.TestCase):
    def setUp(self):
        # Use the actual template in a disposable project directory.
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        shutil.copytree(ROOT / 'prototype', self.root / 'prototype')

    def test_both_views_keep_all_adapters(self):
        devices = [Device('CPU', 'cpu-1', 'Test CPU'),
                   Device('Display adapter', 'display-1', 'Dedicated graphics'),
                   Device('Display adapter', 'display-2', 'Integrated graphics')]
        page = build(self.root, devices, []).read_text(encoding='utf-8')
        for device in devices:
            # Each discovered device should appear once in Monitor and once in Profiles.
            self.assertEqual(page.count(device.model), 2)
        self.assertIn('SIMULATED TEMPERATURES', page)

    def test_assets_and_template(self):
        # Only the snapshot should contain local hardware details.
        template = self.root / 'prototype/index.html'
        original = template.read_bytes()
        path = build(self.root, [Device('CPU', 'cpu-1', 'Local CPU')], [])
        page = path.read_text(encoding='utf-8')
        self.assertEqual(template.read_bytes(), original)
        for name in ('styles.css', 'script.js'):
            relative = '../prototype/' + name
            self.assertIn(relative, page)
            self.assertTrue((path.parent / relative).is_file())

    def test_partial_inventory(self):
        # Treat model names and error messages as plain text.
        device = Device('CPU', 'cpu-1', '<Example> & Co')
        page = build(self.root, [device], ['Adapter <failed>']).read_text(encoding='utf-8')
        self.assertIn('&lt;Example&gt; &amp; Co', page)
        self.assertIn('Adapter &lt;failed&gt;', page)

    # An empty scan must remove old names even when the output file already exists.
    def test_empty_scan_replaces_previous_snapshot(self):
        build(self.root, [Device('CPU', 'cpu-1', 'Old CPU')], [])
        page = build(self.root, [], []).read_text(encoding='utf-8')
        self.assertNotIn('Old CPU', page)
        self.assertIn('No devices were returned', page)
