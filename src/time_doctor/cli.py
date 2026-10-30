"""Интерфейс командной строки: аргументы, команды, коды возврата.

Не знает, как получены данные (это pipeline/collectors/diagnostics) — только
вызывает collect_all и рендерит результат. --help/--version обязательны по
заданию кейса.
"""
import argparse
import json
import sys

from . import __version__
from .config import ConfigError, load_config
from .pipeline import collect_all
from .report.render import SECTIONS, render_md, render_text

# коды возврата: 0 — ок/предупреждения, 1 — найдена проблема, 2 — ошибка аргументов/конфигурации, 3 — ошибка записи отчёта


def build_parser():
    p = argparse.ArgumentParser(
        prog="time-doctor", description="Диагностика синхронизации времени (только чтение).",
        epilog="команды: doctor (по умолчанию) — полная диагностика; status — timezone, часы, механизм; "
               "sources — источники, offset/stratum; check — доступность серверов; report — экспорт (-o FILE)")
    p.add_argument("cmd", nargs="?", default="doctor", choices=list(SECTIONS), metavar="КОМАНДА")
    p.add_argument("--version", action="version", version=f"time-doctor {__version__}")
    p.add_argument("--config", help="файл конфигурации (по умолчанию /etc/time-doctor/time-doctor.conf)")
    p.add_argument("--server", action="append", default=[], metavar="HOST[:PORT]",
                   help="дополнительный NTP-сервер для проверки (можно повторять)")
    p.add_argument("--timeout", type=float, help="таймаут проверки сервера, с")
    p.add_argument("--format", choices=["text", "json", "md"], default="text", help="формат вывода")
    p.add_argument("-o", "--output", help="записать отчёт в файл вместо stdout")
    return p


def main(argv=None, sysm=None):
    args = build_parser().parse_args(argv)
    try:
        cfg = load_config(args.config, sysm, args.server, args.timeout)
    except ConfigError as e:
        print(f"time-doctor: ошибка конфигурации: {e}", file=sys.stderr)
        return 2
    r = collect_all(cfg, sysm)
    if args.format == "json":
        out = json.dumps(r, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    elif args.format == "md":
        out = render_md(r)
    else:
        out = render_text(r, SECTIONS[args.cmd])
    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(out)
        except OSError as e:
            print(f"time-doctor: не удалось записать {args.output}: {e.strerror}", file=sys.stderr)
            return 3
        print(f"Отчёт записан: {args.output}")
    else:
        sys.stdout.write(out)
    return 1 if r["status"] == "FAIL" else 0
