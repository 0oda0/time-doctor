"""Unit-тесты диагностики и сети (роль 3): классификация вердикта, A1/A2/A3, нештатные данные."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fixtures import TRACK_OK, chrony_sys, fake_ntp_server  # noqa: E402
from time_doctor.diagnostics.network import sntp_query  # noqa: E402
from time_doctor.pipeline import collect_all  # noqa: E402


class SyncStateClassification(unittest.TestCase):
    cfg = {"servers": [], "timeout": 0.3, "max_offset_ms": 100.0}

    def test_A1_sync_vs_unsync(self):  # sync и unsync различаются
        ok = collect_all(self.cfg, chrony_sys(TRACK_OK))
        bad = collect_all(self.cfg, chrony_sys(TRACK_OK.replace("Normal", "Not synchronised").replace(",3,", ",0,")))
        self.assertEqual(ok["sync_state"], "synced")
        self.assertEqual(ok["sync"]["selected"], "192.168.0.1")
        self.assertEqual(bad["sync_state"], "unsynced")
        self.assertEqual((ok["status"], bad["status"]), ("OK", "FAIL"))

    def test_A3_no_chrony_handled(self):  # chrony отсутствует — заключение, не исключение
        r = collect_all(self.cfg, _NoCommands())
        self.assertEqual(r["mechanism"]["mechanism"], "none")
        self.assertEqual(r["sync_state"], "unknown")
        codes = {f["code"] for f in r["findings"]}
        self.assertLessEqual({"CHRONY_MISSING", "NO_MECHANISM", "SYNC_UNKNOWN"}, codes)

    def test_chronyc_permission_denied_explained(self):  # «нет прав» — не «неизвестная ошибка»
        s = chrony_sys(TRACK_OK)
        s.cmds[("chronyc", "-c", "tracking")] = (1, "", "501 Not authorised: Permission denied")
        r = collect_all(self.cfg, s)
        self.assertTrue(any("права" in f["message"] for f in r["findings"]))
        self.assertEqual(r["sync_state"], "unknown")

    def test_offset_high_is_degraded(self):
        s = chrony_sys(TRACK_OK.replace("0.000012,0.000010", "0.5,0.5", 1))
        r = collect_all(self.cfg, s)
        self.assertIn("OFFSET_HIGH", {f["code"] for f in r["findings"]})
        self.assertEqual(r["sync_state"], "degraded")


class _NoCommands:
    """Пустая система: ни одна команда не найдена (используется только в этом файле)."""

    def run(self, argv, timeout=5):
        return 127, "", f"{argv[0]}: команда не найдена"

    def read(self, path):
        return None

    def which(self, name):
        return None


class NetworkProbe(unittest.TestCase):
    def test_A5_local_stand_without_internet(self):  # фиктивный NTP на 127.0.0.1
        p = sntp_query("127.0.0.1", fake_ntp_server(2), 2)
        self.assertTrue(p["reachable"])
        self.assertEqual(p["stratum"], 2)
        self.assertLess(abs(p["offset_s"]), 0.5)

    def test_A2_unreachable_server_has_reason(self):
        import socket

        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind(("127.0.0.1", 0))  # порт занят, но никто не отвечает
        p = sntp_query("127.0.0.1", s.getsockname()[1], 0.3)
        s.close()
        self.assertFalse(p["reachable"])
        self.assertIn("error", p)

    def test_dns_failure(self):  # нештатный ввод — несуществующее имя
        self.assertFalse(sntp_query("no-such-host.invalid", 123, 0.3)["reachable"])


if __name__ == "__main__":
    unittest.main()
