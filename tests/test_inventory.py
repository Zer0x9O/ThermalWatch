"""Exercise device discovery without requiring a particular PC or operating system."""
import json
import subprocess
import unittest
from unittest.mock import patch

from thermalwatch import inventory


def response(rows):
    # Emulate PowerShell stdout while still exercising the actual JSON decoder.
    return subprocess.CompletedProcess([], 0, stdout=json.dumps(rows))


CPU = {'Name': 'Example CPU', 'Manufacturer': 'Example', 'NumberOfCores': 8,
       'NumberOfLogicalProcessors': 16, 'DeviceID': 'CPU0'}


class InventoryTests(unittest.TestCase):
    def scan(self, cpu, graphics):
        # Each query gets its own result or exception in the same order as discovery.
        with patch.object(inventory.sys, 'platform', 'win32'), patch.object(
                inventory.subprocess, 'run', side_effect=[cpu, graphics]):
            return inventory.discover()

    def test_multiple_devices(self):
        devices, warnings = self.scan(response([CPU]), response([
            {'Name': 'Integrated'}, {'Name': 'Discrete'}]))
        self.assertEqual([d.model for d in devices], ['Example CPU', 'Integrated', 'Discrete'])
        self.assertEqual((devices[0].manufacturer, devices[0].cores, devices[0].logical),
                         ('Example', 8, 16))
        self.assertFalse(warnings)

    # The model string alone cannot distinguish two identical graphics cards.
    def test_identical_adapter_names(self):
        devices, _ = self.scan(response([]), response([{'Name': 'A'}, {'Name': 'A'}]))
        self.assertNotEqual(devices[0].key, devices[1].key)

    def test_unavailable_fields(self):
        devices, _ = self.scan(response([{'NumberOfCores': 0}]), response([]))
        self.assertEqual(inventory.describe(devices[0]).count('Unavailable'), 4)

    def test_empty_results(self):
        devices, warnings = self.scan(response([]), response([]))
        self.assertFalse(devices)
        self.assertEqual(len(warnings), 2)

    # A slow display query must leave an earlier CPU result intact.
    def test_timeout_keeps_processor(self):
        devices, warnings = self.scan(response([CPU]), subprocess.TimeoutExpired('ps', 20))
        self.assertEqual(devices[0].model, CPU['Name'])
        self.assertIn('Display adapter query timed out', warnings[0])

    def test_failed_processor_keeps_adapter(self):
        devices, warnings = self.scan(subprocess.CalledProcessError(1, 'ps'),
                                      response([{'Name': 'Example GPU'}]))
        self.assertEqual(devices[0].model, 'Example GPU')
        self.assertIn('CPU query failed', warnings[0])

    def test_unexpected_data_shape(self):
        # A single JSON object would otherwise be iterated as a list of field names.
        devices, warnings = self.scan(response(CPU), response([]))
        self.assertFalse(devices)
        self.assertIn('unreadable', warnings[0])

    @patch.object(inventory.sys, 'platform', 'linux')
    def test_platform_message(self):
        with self.assertRaisesRegex(OSError, 'Windows'):
            inventory.discover()
