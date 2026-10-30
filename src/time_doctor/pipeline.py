"""Оркестрация: один проход «сбор -> анализ -> единая модель отчёта».

Единая точка, где коллекторы (роль 2) и диагностика (роль 3) сходятся вместе;
интерфейсный слой (cli.py, роль 1) не знает, как именно получены данные.
"""
import datetime as dt

from .collectors.clock import collect_clock
from .collectors.mechanism import collect_mechanism
from .collectors.sources import collect_configured, collect_sync
from .collectors.system import System
from .diagnostics.analyze import analyze, classify_sync_state
from .diagnostics.network import probe_servers


def collect_all(cfg, sysm=None):
    sysm = sysm or System()
    clock, mech = collect_clock(sysm), collect_mechanism(sysm)
    sync = collect_sync(sysm, mech)
    configured = collect_configured(sysm)
    targets = list(dict.fromkeys(cfg["servers"] + configured))
    probes = probe_servers(targets, cfg["timeout"])
    findings = analyze(clock, mech, sync, probes, cfg["max_offset_ms"])
    status = "FAIL" if any(f["level"] == "FAIL" for f in findings) else \
        "WARN" if any(f["level"] == "WARN" for f in findings) else "OK"
    return {
        "generated_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "clock": clock, "mechanism": mech, "sync": sync,
        "sync_state": classify_sync_state(sync, findings),
        "configured_servers": configured, "probes": probes,
        "findings": findings, "status": status,
    }
