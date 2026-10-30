"""Требования 3 и 4: sources/selected source, offset/stratum.

Парсеры ниже — чистые функции (строка -> dict|None), что позволяет тестировать
их на зафиксированных примерах вывода chronyc/timedatectl без реального chrony
(unit-тесты — tests/unit/test_collectors.py).
"""
import re

_OFFSET_UNIT = {"us": 1e-6, "ms": 1e-3, "s": 1}


def parse_chrony_tracking(csv):
    """`chronyc -c tracking` (CSV) -> dict или None, если формат не похож на ожидаемый."""
    f = csv.strip().split(",")
    if len(f) < 14:
        return None
    try:
        stratum = int(f[2])
        return {
            "ref_id": f[0], "ref_name": f[1], "stratum": stratum,
            "offset_s": float(f[4]), "rms_s": float(f[6]),
            "root_delay_s": float(f[10]), "leap": f[13],
            "synced": f[13] != "Not synchronised" and stratum > 0,
        }
    except ValueError:
        return None


def parse_chrony_sources(csv):
    """`chronyc -c sources` (CSV) -> список источников, выбранный отмечен selected=True."""
    out = []
    for line in csv.splitlines():
        f = line.split(",")
        if len(f) < 8:
            continue
        try:
            out.append({
                "name": f[2], "state": f[1], "stratum": int(f[3]),
                "reach": int(f[5], 8), "offset_s": float(f[7]), "selected": f[1] == "*",
            })
        except ValueError:
            continue
    return out


def parse_timesync_status(text):
    """`timedatectl timesync-status` -> dict или None (нет активного источника)."""
    kv = {}
    for line in text.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            kv[k.strip()] = v.strip()
    if "Server" not in kv:
        return None
    m = re.match(r"([+-]?[\d.]+)\s*(us|ms|s)", kv.get("Offset", ""))
    off = float(m.group(1)) * _OFFSET_UNIT[m.group(2)] if m else None
    st = int(kv["Stratum"]) if kv.get("Stratum", "").isdigit() else None
    return {"server": kv["Server"], "stratum": st, "offset_s": off}


def parse_configured_servers(text):
    """server/pool/peer из chrony.conf/ntp.conf либо NTP= из timesyncd.conf."""
    res = []
    for line in text.splitlines():
        line = line.split("#")[0].strip()
        m = re.match(r"(?:server|pool|peer)\s+(\S+)", line)
        if m:
            res.append(m.group(1))
        elif line.startswith("NTP="):
            res += line[4:].split()
    return res


def collect_sync(sysm, mech):
    """Источники, выбранный источник, offset/stratum, флаг synced (True/False/None).

    Отказной случай: chronyc недоступен или вернул ошибку (нет прав, не запущен) —
    это не исключение, а info["notes"] с понятной причиной; caller (analyze)
    превращает её в заключение, а не в traceback.
    """
    info = {"sources": [], "selected": None, "stratum": None, "offset_s": None, "synced": None, "notes": []}
    if mech["mechanism"] == "chrony":
        rc, out, err = sysm.run(["chronyc", "-c", "tracking"])
        tr = parse_chrony_tracking(out) if rc == 0 else None
        if tr:
            info.update(stratum=tr["stratum"], offset_s=tr["offset_s"], synced=tr["synced"], tracking=tr)
            info["sources"] = parse_chrony_sources(sysm.run(["chronyc", "-c", "sources"])[1])
            sel = [s for s in info["sources"] if s["selected"]]
            info["selected"] = sel[0]["name"] if sel else None
        else:
            hint = " (возможно, нужны права: sudo или группа _chrony)" if re.search("ermission|access", err) else ""
            info["notes"].append(f"chronyc tracking недоступен: {err or 'пустой ответ'}{hint}")
    elif mech["mechanism"] == "systemd-timesyncd":
        rc, out, _ = sysm.run(["timedatectl", "timesync-status"])
        ts = parse_timesync_status(out) if rc == 0 else None
        if ts:
            info.update(
                stratum=ts["stratum"], offset_s=ts["offset_s"], selected=ts["server"],
                sources=[{"name": ts["server"], "selected": True, "stratum": ts["stratum"]}],
            )
    if info["synced"] is None:
        rc, out, _ = sysm.run(["timedatectl", "show", "-p", "NTPSynchronized", "--value"])
        info["synced"] = out.strip() == "yes" if rc == 0 else None
    return info


def collect_configured(sysm):
    """Серверы, настроенные в самой службе синхронизации этой машины (а не произвольный хост)."""
    out = []
    for p in ("/etc/chrony/chrony.conf", "/etc/chrony.conf", "/etc/systemd/timesyncd.conf", "/etc/ntp.conf"):
        t = sysm.read(p)
        if t:
            out += parse_configured_servers(t)
    return list(dict.fromkeys(out))
