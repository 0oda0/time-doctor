"""Конфигурация и валидация входных данных — слой CLI.

Намеренно отдельно от коллекторов: сюда стекаются и аргументы командной
строки, и файл /etc/time-doctor/time-doctor.conf, и оба проходят одну и ту
же проверку (parse_server), прежде чем попасть в diagnostics.network.
"""
import configparser
import re

from .collectors.system import System

DEFAULT_CONFIG = "/etc/time-doctor/time-doctor.conf"
HOST_RE = re.compile(r"^[A-Za-z0-9]([A-Za-z0-9.\-]*[A-Za-z0-9])?$|^[0-9A-Fa-f:.]+$")


class ConfigError(Exception):
    pass


def parse_server(s):
    """'host' или 'host:port' -> (host, port). Иначе ConfigError (нештатный ввод)."""
    s = s.strip()
    host, port = s, 123
    if s.count(":") == 1:
        host, p = s.split(":")
        if not p.isdigit() or not 0 < int(p) < 65536:
            raise ConfigError(f"некорректный порт в '{s}'")
        port = int(p)
    if not host or len(host) > 253 or not HOST_RE.match(host):
        raise ConfigError(f"некорректное имя сервера '{s}'")
    return host, port


def load_config(path=None, sysm=None, extra_servers=(), timeout=None):
    """Загрузить и провалидировать конфигурацию; никогда не бросает что-то кроме ConfigError."""
    sysm = sysm or System()
    cfg = {"servers": [], "timeout": 2.0, "max_offset_ms": 100.0}
    text = sysm.read(path or DEFAULT_CONFIG)
    if text is None and path:
        raise ConfigError(f"не удалось прочитать конфигурацию {path}")
    if text is not None:
        cp = configparser.ConfigParser()
        try:
            cp.read_string(text)
            cfg["servers"] = cp.get("probe", "servers", fallback="").replace(",", " ").split()
            cfg["timeout"] = cp.getfloat("probe", "timeout", fallback=cfg["timeout"])
            cfg["max_offset_ms"] = cp.getfloat("thresholds", "max_offset_ms", fallback=cfg["max_offset_ms"])
        except (configparser.Error, ValueError) as e:
            raise ConfigError(f"ошибка в конфигурации: {e}")
    cfg["servers"] += list(extra_servers)
    if timeout is not None:
        cfg["timeout"] = timeout
    if not 0 < cfg["timeout"] <= 30:
        raise ConfigError("timeout должен быть в диапазоне (0, 30] секунд")
    if cfg["max_offset_ms"] <= 0:
        raise ConfigError("max_offset_ms должен быть > 0")
    for s in cfg["servers"]:
        parse_server(s)
    return cfg
