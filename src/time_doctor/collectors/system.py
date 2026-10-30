"""Единственная точка доступа к системе: внешние команды и файлы.

Все вызовы — с таймаутом и понятной причиной отказа («команда не найдена»,
«нет прав», «таймаут»), а не необработанным traceback. Подменяется в тестах
(см. tests/fixtures.py: FakeSystem), поэтому коллекторы и диагностика не
зависят от реального chrony/systemd.
"""
import shutil
import subprocess
from pathlib import Path


class System:
    def run(self, argv, timeout=5):
        """Запустить внешнюю команду. Возвращает (код, stdout, stderr) — никогда не бросает исключение."""
        try:
            p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
            return p.returncode, p.stdout, p.stderr.strip()
        except FileNotFoundError:
            return 127, "", f"{argv[0]}: команда не найдена"
        except PermissionError:
            return 126, "", f"{argv[0]}: нет прав на запуск"
        except subprocess.TimeoutExpired:
            return 124, "", f"{argv[0]}: таймаут {timeout} с"

    def read(self, path):
        """Текст файла или None (нет файла / нет прав на чтение)."""
        try:
            return Path(path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None

    def which(self, name):
        return shutil.which(name)
