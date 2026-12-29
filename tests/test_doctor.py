"""Exercise the diagnostic paths without a driver, SDK or hardware."""
import io
import json
import subprocess
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import Mock, patch

from thermalwatch import doctor as d


def reply(code, text=""):
    # Test the return code independently of localized Windows messages.
    return subprocess.CompletedProcess([], code, stdout=text, stderr="")


class DoctorTests(unittest.TestCase):
    def test_registration(self):
        # A missing service, a stopped service and an inaccessible service differ.
        with patch.dict(d.os.environ, SystemRoot="C:/Windows"), patch.object(d, "run_child") as run:
            for code, text, expected in [(1060, "", "not registered"), (5, "", "access denied"),
                                         (1, "", "unknown"), (0, "STATE : 1", "stopped"),
                                         (0, "STATE : 4", "running"), (0, "ETAT : 4", "unconfirmed")]:
                with self.subTest(code=code, text=text):
                    run.return_value = reply(code, text)
                    self.assertIn(expected, d.pawnio())
                    self.assertEqual(run.call_args.args[0][1:], ["query", "PawnIO"])

    def test_versions_hide_paths(self):
        # A runtime is insufficient evidence of an installed SDK.
        with patch.object(d, "run_child", return_value=reply(0, "Microsoft.NETCore.App 10.0.16 [private]")):
            self.assertEqual(d.versions("dotnet", False), "10.0.16")
            self.assertEqual(d.versions("dotnet", True), "none reported")

    def test_laptop(self):
        # Reproduce the laptop's missing package and 18 other unavailable channels.
        rows = [{"Label": "CPU Package", "Value": None}] + [{"Label": "core", "Value": None}]*18
        data = {"ExitCode": 2, "Devices": [{"Temperatures": rows}]}
        result = d.cpu_summary(reply(2, json.dumps(data)))
        self.assertIn("0/19 finite", result)
        self.assertIn("candidate unavailable", result)

    def test_zero(self):
        # Valid zero and signed headroom must survive classification.
        rows = [{"Label": label, "Value": value, "Unit": "°C"} for label, value in
                [("CPU Package", 0), ("Distance", -2), ("Other", True), ("Bad", float("nan"))]]
        data = {"ExitCode": 0, "Devices": [{"Temperatures": rows}]}
        result = d.cpu_summary(reply(0, json.dumps(data)))
        self.assertIn("2/4 finite", result)
        self.assertIn("candidate 0 C", result)

    def test_malformed_helper(self):
        # A contradictory process exit and payload cannot certify success.
        with self.assertRaises(ValueError):
            d.cpu_summary(reply(2, '{"ExitCode": 0, "Devices": []}'))

    def test_gpu_shutdown(self):
        # A provider failure must still release an initialized library.
        api = Mock()
        with patch.dict(d.sys.modules, pynvml=api), patch("thermalwatch.sensors.nvidia.Nvidia") as provider:
            provider.return_value.sample.side_effect = RuntimeError()
            with self.assertRaises(RuntimeError):
                d.gpu_report()
            api.nvmlShutdown.assert_called_once()

    def test_passive(self):
        # Default mode must not call either sampling worker.
        with patch.object(d.sys, "platform", "linux"), patch.object(d.shutil, "which", return_value=None), \
             patch.object(d, "run_child") as run, redirect_stdout(io.StringIO()):
            self.assertEqual(d.main(), 0)
            run.assert_not_called()

    def test_guide(self):
        # The guide only prints instructions, even on a system without .NET.
        with patch.object(d, "run_child") as run, redirect_stdout(io.StringIO()) as output:
            d.main(guide=True)
            run.assert_not_called()
            self.assertIn("https://pawnio.eu/", output.getvalue())

    def test_timeout_keeps_gpu(self):
        # Exercise Windows behavior on CI runners with all external calls replaced.
        shell = SimpleNamespace(shell32=SimpleNamespace(IsUserAnAdmin=lambda: False))
        with patch.object(d.sys, "platform", "win32"), patch.object(d.ctypes, "windll", shell, create=True), \
             patch.object(d.shutil, "which", return_value=None), patch.object(d, "devices", return_value="CPU"), \
             patch.object(d, "pawnio", return_value="not registered"), patch.object(d, "gpu_check", return_value="GPU OK"), \
             patch.object(d, "cpu_check", side_effect=subprocess.TimeoutExpired("probe", 20)), \
             redirect_stdout(io.StringIO()) as output:
            self.assertEqual(d.main(sensors=True), 0)
            self.assertIn("CPU: timed out", output.getvalue())
            self.assertIn("NVIDIA: GPU OK", output.getvalue())

    def test_guide_is_exclusive(self):
        # Never combine a request for instructions with live sensor access.
        from thermalwatch import __main__ as cli
        from contextlib import redirect_stderr
        args = ["thermalwatch", "doctor", "--driver-guide", "--sensors"]
        with patch.object(d.sys, "argv", args), redirect_stderr(io.StringIO()), \
             patch.object(d, "main") as start, self.assertRaises(SystemExit) as error:
            cli.main()
        self.assertEqual(error.exception.code, 2)
        start.assert_not_called()

    def test_elevated_sensor_check(self):
        # Standard-user checks should stop before either hardware worker starts.
        shell = SimpleNamespace(shell32=SimpleNamespace(IsUserAnAdmin=lambda: True))
        with patch.object(d.sys, "platform", "win32"), patch.object(d.ctypes, "windll", shell, create=True), \
             patch.object(d, "check") as report, redirect_stdout(io.StringIO()):
            self.assertEqual(d.main(sensors=True), 1)
            labels = [call.args[0] for call in report.call_args_list]
            self.assertNotIn("CPU", labels)
            self.assertNotIn("NVIDIA", labels)
