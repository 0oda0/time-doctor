"""Общие тестовые помощники: поддельная система и фиктивный NTP-сервер (без реального chrony)."""
import os
import socket
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from time_doctor.collectors.system import System  # noqa: E402
from time_doctor.diagnostics.network import NTP_EPOCH  # noqa: E402

TRACK_OK = "C0A80001,192.168.0.1,3,1700000000.0,0.000012,0.000010,0.000020,1.0,0.1,0.05,0.001,0.002,64.0,Normal"
TRACK_BAD = "00000000,,0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,Not synchronised"
SOURCES = "^,*,192.168.0.1,2,6,377,10,0.000012,0.000100\n^,-,10.0.0.9,3,6,0,-,0.0,0.0"


class FakeSystem(System):
    """Подменяет команды/файлы: cmds — {tuple(argv): (rc, out, err)}."""

    def __init__(self, cmds=None, files=None, bins=()):
        self.cmds, self.files, self.bins = cmds or {}, files or {}, bins

    def run(self, argv, timeout=5):
        return self.cmds.get(tuple(argv), (127, "", f"{argv[0]}: команда не найдена"))

    def read(self, path):
        return self.files.get(path)

    def which(self, name):
        return name if name in self.bins else None


def chrony_sys(track):
    return FakeSystem({
        ("timedatectl", "show"): (0, "Timezone=Europe/Moscow\nLocalRTC=no\nNTP=yes\nNTPSynchronized=yes\n", ""),
        ("systemctl", "is-active", "chrony"): (0, "active\n", ""),
        ("chronyc", "-c", "tracking"): (0, track, ""),
        ("chronyc", "-c", "sources"): (0, SOURCES, ""),
    }, bins=("chronyc",))


def fake_ntp_server(stratum=2):
    """Поднимает одноразовый UDP-сервер на 127.0.0.1, отвечающий как NTP (для A5)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))

    def loop():
        data, addr = s.recvfrom(64)
        t = int((time.time() + NTP_EPOCH) * 2**32)
        pkt = bytearray(48)
        pkt[0], pkt[1] = 0x24, stratum
        pkt[32:40] = pkt[40:48] = t.to_bytes(8, "big")
        s.sendto(bytes(pkt), addr)
        s.close()

    threading.Thread(target=loop, daemon=True).start()
    return s.getsockname()[1]
