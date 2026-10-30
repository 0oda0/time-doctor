"""Требование 1: timezone и текущее состояние часов."""


def parse_kv(text):
    """Разбор `KEY=value` построчно (вывод `timedatectl show`)."""
    return dict(line.split("=", 1) for line in text.splitlines() if "=" in line)


def collect_clock(sysm):
    """Timezone, локальное время, режим RTC и флаги NTP.

    Отказной случай: `timedatectl` недоступен (контейнер/урезанная система) —
    тогда timezone берётся из /etc/timezone, а не падает с ошибкой.
    """
    import datetime as dt

    rc, out, _ = sysm.run(["timedatectl", "show"])
    kv = parse_kv(out) if rc == 0 else {}
    now = dt.datetime.now().astimezone()
    tz = kv.get("Timezone")
    if not tz:
        t = sysm.read("/etc/timezone")
        tz = t.strip() if t else str(now.tzinfo)
    return {
        "timezone": tz,
        "utc_offset": now.strftime("%z"),
        "local_time": now.isoformat(timespec="seconds"),
        "rtc_local": kv.get("LocalRTC") == "yes",
        "ntp_enabled": kv.get("NTP"),
        "ntp_synchronized": {"yes": True, "no": False}.get(kv.get("NTPSynchronized")),
        "source": "timedatectl" if kv else "fallback (timedatectl недоступен)",
    }
