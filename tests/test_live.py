"""Exercise the provider and local dashboard without a driver or physical GPU."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from thermalwatch.live import dashboard, interval, main, stream
from thermalwatch.sensors.nvidia import Nvidia


class Fake:
    # Deliberately omit most counters to exercise per-reading failures.
    NVMLError = RuntimeError
    NVMLError_FunctionNotFound = NotImplementedError

    def __getattr__(self, name):
        if name.startswith("NVML_") or name.startswith("nvmlClocks"):
            return name
        def unsupported(*args):
            raise RuntimeError("Not supported")
        return unsupported

    def nvmlDeviceGetCount(self):
        return 2

    def nvmlDeviceGetHandleByIndex(self, index):
        return index

    def nvmlDeviceGetName(self, handle):
        return "Test <GPU>"

    def nvmlDeviceGetTemperatureV(self, handle, sensor):
        if sensor == self.NVML_TEMPERATURE_GPU_MAX:
            raise RuntimeError("Not supported")
        return 30 + handle

    def nvmlDeviceGetMarginTemperature(self, handle):
        return -2

    def nvmlDeviceGetPowerUsage(self, handle):
        return 15960

    def nvmlDeviceGetUtilizationRates(self, handle):
        return SimpleNamespace(gpu=0, memory=2)


class LiveTests(unittest.TestCase):
    # Verify unit conversion without losing valid zero or negative readings.
    def test_units_and_missing(self):
        sample = Nvidia(Fake()).sample()
        rows = {r.label: r for r in sample.devices[0].readings}
        self.assertEqual(rows["Power draw"].value, 15.96)
        self.assertEqual(rows["Thermal margin"].value, -2)
        self.assertEqual(rows["GPU utilization"].value, 0)
        self.assertIsNone(rows["Memory temperature"].value)
        self.assertTrue(rows["Memory temperature"].error)

    def test_identical_models(self):
        first, second = Nvidia(Fake()).sample().devices
        self.assertNotEqual(first.label, second.label)
        self.assertEqual(second.readings[0].value, 31)

    # A failed lookup for the first GPU must not suppress the second GPU.
    def test_lost_device(self):
        fake = Fake()
        def lookup(index):
            if not index:
                raise RuntimeError("Lost GPU")
            return index
        fake.nvmlDeviceGetHandleByIndex = lookup
        first, second = Nvidia(fake).sample().devices
        self.assertEqual(first.error, "Lost GPU")
        self.assertEqual(second.readings[0].value, 31)

    def test_no_gpu(self):
        fake = Fake()
        fake.nvmlDeviceGetCount = lambda: 0
        with redirect_stdout(io.StringIO()):
            self.assertEqual(stream(Nvidia(fake), 2, False, None), 1)

    def test_config(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "live.json"
            path.write_text('{"interval_seconds": 2}', encoding="utf-8")
            self.assertEqual(interval(path, None), 2)
            self.assertEqual(interval(path, 0.5), 0.5)
            for bad in [0, True, float("nan"), 100, "1"]:
                with self.assertRaises(ValueError):
                    interval(path, bad)

    # Trace initialization and shutdown without loading a real driver.
    def test_shutdown(self):
        fake = Fake()
        calls = []
        fake.nvmlInit = lambda: calls.append("start")
        fake.nvmlShutdown = lambda: calls.append("end")
        with patch.dict("sys.modules", pynvml=fake), patch("sys.argv", ["live"]):
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(), 0)
        self.assertEqual(calls, ["start", "end"])

    def test_local_endpoint(self):
        # Never open a real browser during the automated suite.
        with patch("webbrowser.open") as launch, redirect_stdout(io.StringIO()), dashboard(2) as publish:
            publish(Nvidia(Fake()).sample())
            url = launch.call_args.args[0].rsplit("/", 1)[0] + "/sample"
            with urlopen(url, timeout=3) as response:
                self.assertEqual(len(json.load(response)["devices"]), 2)
            # Exercise the origin, host and path checks independently.
            for request in [Request(url, headers={"Origin":"https://example.org"}),
                            Request(url, headers={"Host":"example.org"}),
                            Request(url.replace("/sample", "/other"))]:
                with self.assertRaises(HTTPError) as error:
                    urlopen(request, timeout=3)
                self.assertIn(error.exception.code, (403, 404))
                error.exception.close()
