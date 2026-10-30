"""Unit-тесты парсинга (роль 2): мок вывода команд, реальный chrony не требуется."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fixtures import SOURCES, TRACK_BAD, TRACK_OK  # noqa: E402
from time_doctor.collectors.sources import (  # noqa: E402
    parse_chrony_sources, parse_chrony_tracking, parse_configured_servers, parse_timesync_status,
)


class ChronyTracking(unittest.TestCase):
    def test_ok(self):
        t = parse_chrony_tracking(TRACK_OK)
        self.assertEqual((t["stratum"], t["synced"]), (3, True))

    def test_unsynchronised(self):
        self.assertFalse(parse_chrony_tracking(TRACK_BAD)["synced"])

    def test_garbage_input(self):  # нештатные данные — не исключение, а None
        self.assertIsNone(parse_chrony_tracking("что-то не то"))
        self.assertIsNone(parse_chrony_tracking("a,b,x," + ",".join("1" * 11)))


class ChronySources(unittest.TestCase):
    def test_selected_source(self):
        s = parse_chrony_sources(SOURCES)
        self.assertEqual([x["name"] for x in s if x["selected"]], ["192.168.0.1"])

    def test_garbage_lines_skipped(self):
        self.assertEqual(parse_chrony_sources("мусор\n,,"), [])


class TimesyncStatus(unittest.TestCase):
    def test_parsed(self):
        r = parse_timesync_status("Server: 10.0.0.1 (ntp)\nStratum: 2\nOffset: +1.5ms\n")
        self.assertEqual((r["server"], r["stratum"], r["offset_s"]), ("10.0.0.1 (ntp)", 2, 0.0015))

    def test_no_server_line(self):
        self.assertIsNone(parse_timesync_status(""))


class ConfiguredServers(unittest.TestCase):
    def test_server_pool_ntp_mix(self):
        txt = "pool ntp.lab iburst\n# server no\nserver 10.0.0.1\nNTP=a b\n"
        self.assertEqual(parse_configured_servers(txt), ["ntp.lab", "10.0.0.1", "a", "b"])


if __name__ == "__main__":
    unittest.main()
