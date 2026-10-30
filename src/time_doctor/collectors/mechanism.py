"""Требование 2: определение механизма синхронизации (chrony / systemd-timesyncd / ntpd / none)."""
from pathlib import Path

# (бинарь(и) для поиска в PATH, служба(ы) systemd для проверки активности)
_CANDIDATES = {
    "chrony": (["chronyc"], ["chrony", "chronyd"]),
    "systemd-timesyncd": (["systemd-timesyncd"], ["systemd-timesyncd"]),
    "ntpd": (["ntpd"], ["ntp", "ntpd"]),
}


def collect_mechanism(sysm):
    """Какие механизмы установлены и какой реально активен сейчас.

    Отказной случай (A3): ни один механизм не найден — вернётся
    mechanism="none" без исключения, вызывающий код решает, что с этим делать.
    """

    def active(svc):
        return sysm.run(["systemctl", "is-active", svc])[1].strip() == "active"

    installed, running = [], []
    for name, (bins, svcs) in _CANDIDATES.items():
        if any(sysm.which(b) for b in bins) or (
            name == "systemd-timesyncd" and Path("/lib/systemd/systemd-timesyncd").exists()
        ):
            installed.append(name)
        if any(active(s) for s in svcs):
            running.append(name)
    return {
        "mechanism": running[0] if running else "none",
        "installed": installed,
        "running": running,
        "chrony_installed": "chrony" in installed,
    }
