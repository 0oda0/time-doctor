"""«Мозг» утилиты: превращает сырые данные коллекторов в человекочитаемый вердикт.

classify_sync_state даёт один из четырёх статусов (synced/unsynced/unknown/degraded —
degraded = синхронизировано, но есть предупреждения: большой offset, RTC в
локальном времени, часть серверов недоступна). analyze — более подробный
список заключений с уровнями FAIL/WARN/INFO, из которого считается код возврата.
"""


def classify_sync_state(sync, findings):
    if sync["synced"] is None:
        return "unknown"
    if not sync["synced"]:
        return "unsynced"
    if any(f["level"] == "WARN" for f in findings):
        return "degraded"
    return "synced"


def analyze(clock, mech, sync, probes, max_offset_ms):
    """Отказные случаи превращаются в заключения, а не в traceback:
    нет механизма (A3), chronyc недоступен/без прав, недоступный сервер (A2),
    большой offset, RTC в локальном времени.
    """
    findings = []

    def add(level, code, message):
        findings.append({"level": level, "code": code, "message": message})

    if mech["mechanism"] == "none":
        add("WARN", "NO_MECHANISM", "Служба синхронизации не запущена (chrony/timesyncd/ntpd).")
    if not mech["chrony_installed"]:
        add("INFO", "CHRONY_MISSING", f"chrony не установлен; используется: {mech['mechanism']}.")
    if sync["synced"] is False:
        add("FAIL", "UNSYNCHRONIZED", "Часы не синхронизированы.")
    elif sync["synced"] is None:
        add("WARN", "SYNC_UNKNOWN", "Состояние синхронизации определить не удалось.")
    for note in sync["notes"]:
        add("WARN", "NO_DATA", note)
    if sync["offset_s"] is not None and abs(sync["offset_s"]) * 1000 > max_offset_ms:
        add("WARN", "OFFSET_HIGH", f"Смещение {sync['offset_s'] * 1000:.1f} мс превышает порог {max_offset_ms:g} мс.")
    if clock["rtc_local"]:
        add("WARN", "RTC_LOCAL", "RTC хранит локальное время (рекомендуется UTC).")
    unreachable = [p for p in probes if not p["reachable"]]
    for p in unreachable:
        level = "FAIL" if len(unreachable) == len(probes) and probes else "WARN"
        add(level, "SERVER_UNREACHABLE", f"Сервер {p['server']} недоступен: {p['error']}.")
    for p in probes:
        if p["reachable"] and abs(p["offset_s"]) * 1000 > max_offset_ms:
            add("WARN", "SERVER_OFFSET", f"Сервер {p['server']}: смещение {p['offset_s'] * 1000:.1f} мс.")
    return findings
