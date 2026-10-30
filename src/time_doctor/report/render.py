"""Требование 6: экспорт отчёта (text/json/md) из единой модели данных, без обращения к сети/CDN.

Формат выводится из одного и того же dict (pipeline.collect_all), поэтому
text/json/md никогда не расходятся между собой; json — с sort_keys, то есть
детерминирован побайтово при одинаковых входных данных.
"""

SECTIONS = {
    "status": ("clock", "mechanism"),
    "sources": ("sources",),
    "check": ("probes",),
    "doctor": ("clock", "mechanism", "sources", "probes", "findings"),
    "report": ("clock", "mechanism", "sources", "probes", "findings"),
}


def _ms(v):
    return "н/д" if v is None else f"{v * 1000:+.3f} мс"


def _yn(v):
    return "н/д" if v is None else "да" if v else "нет"


def render_text(r, sections):
    lines = []
    if "clock" in sections:
        c = r["clock"]
        lines += [
            "== Часы ==", f"Часовой пояс : {c['timezone']} (UTC{c['utc_offset']})",
            f"Локальное время: {c['local_time']}", f"RTC в локальном времени: {'да' if c['rtc_local'] else 'нет'}",
            f"NTP включён  : {c['ntp_enabled'] or 'н/д'}",
            f"Синхронизировано: {_yn(r['sync']['synced'])}  (состояние: {r['sync_state']})",
            f"(источник данных: {c['source']})", "",
        ]
    if "mechanism" in sections:
        m = r["mechanism"]
        lines += [
            "== Механизм синхронизации ==", f"Активный   : {m['mechanism']}",
            f"Установлены: {', '.join(m['installed']) or 'нет'}",
            f"chrony     : {'установлен' if m['chrony_installed'] else 'не установлен'}", "",
        ]
    if "sources" in sections:
        s = r["sync"]
        lines += [
            "== Источники ==", f"Выбранный: {s['selected'] or 'нет'}",
            f"Stratum: {s['stratum'] if s['stratum'] is not None else 'н/д'}   Offset: {_ms(s['offset_s'])}",
        ]
        lines += [f"  {'*' if x['selected'] else ' '} {x['name']}  stratum={x.get('stratum', '?')}" for x in s["sources"]]
        lines.append("")
    if "probes" in sections:
        lines.append("== Доступность серверов ==")
        if not r["probes"]:
            lines.append("Серверов для проверки нет (задайте --server или [probe] servers в конфигурации).")
        for p in r["probes"]:
            lines.append(
                f"  OK   {p['server']}  stratum={p['stratum']} offset={_ms(p['offset_s'])} delay={_ms(p['delay_s'])}"
                if p["reachable"] else f"  FAIL {p['server']}  {p['error']}"
            )
        lines.append("")
    if "findings" in sections:
        lines.append("== Заключение ==")
        lines += [f"  [{f['level']}] {f['code']}: {f['message']}" for f in r["findings"]]
        lines.append(f"ИТОГ: {r['status']}")
    return "\n".join(lines).rstrip() + "\n"


def render_md(r):
    out = ["# Time Doctor — отчёт", f"Сформирован: {r['generated_at']}", ""]
    for line in render_text(r, SECTIONS["report"]).splitlines():
        out.append(f"## {line[3:-3]}" if line.startswith("== ") else line)
    return "\n".join(out) + "\n"
