"""Integration/smoke-тесты CLI (роль 3): запускают настоящий `python -m time_doctor` подпроцессом."""
import json
import os
import socket
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tests"))

from fixtures import fake_ntp_server  # noqa: E402


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "time_doctor", *args], capture_output=True, text=True, encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONPATH": os.path.join(ROOT, "src")},
    )


class Smoke(unittest.TestCase):
    def test_version_and_help(self):
        self.assertIn("time-doctor", run_cli("--version").stdout)
        self.assertEqual(run_cli("--help").returncode, 0)

    def test_A4_report_contains_key_metrics(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "r.json")
            port = fake_ntp_server()
            r = run_cli("--format", "json", "--server", f"127.0.0.1:{port}", "report", "-o", out)
            self.assertIn(r.returncode, (0, 1), r.stderr)
            with open(out, encoding="utf-8") as f:
                data = json.load(f)
            for k in ("clock", "mechanism", "sync", "sync_state", "probes", "findings", "status"):
                self.assertIn(k, data)
            self.assertTrue(data["probes"][0]["reachable"])
            self.assertIn("timezone", data["clock"])


class FailureScenarios(unittest.TestCase):
    """Минимум один отказной сценарий на каждый класс ошибок, никаких traceback наружу."""

    def test_bad_config_exit_2(self):
        r = run_cli("--server", "bad host", "check")
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("Traceback", r.stderr)

    def test_unwritable_report_exit_3(self):
        r = run_cli("report", "-o", "/nonexistent-dir/x.txt")
        self.assertEqual(r.returncode, 3)
        self.assertNotIn("Traceback", r.stderr)

    def test_A2_unreachable_server_exit_1(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind(("127.0.0.1", 0))
        r = run_cli("--timeout", "0.3", "--server", f"127.0.0.1:{s.getsockname()[1]}", "check")
        s.close()
        self.assertIn("FAIL", r.stdout)
        self.assertEqual(r.returncode, 1)


if __name__ == "__main__":
    unittest.main()
