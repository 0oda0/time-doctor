"""Тесты валидации конфигурации (роль 1 — CLI/config)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fixtures import FakeSystem  # noqa: E402
from time_doctor.config import ConfigError, load_config  # noqa: E402


class ServerValidation(unittest.TestCase):
    def test_bad_server_rejected(self):  # нештатный ввод, в т.ч. попытка инъекции
        for bad in ("bad host", "host:99999", "host:x", "", "a;rm -rf"):
            with self.assertRaises(ConfigError, msg=bad):
                load_config(None, FakeSystem(), [bad])


class ConfigFile(unittest.TestCase):
    def test_bad_values_rejected(self):
        for txt in ("[probe]\ntimeout=0\n", "[probe]\ntimeout=abc\n", "[thresholds]\nmax_offset_ms=-1\n", "[probe\n"):
            with self.assertRaises(ConfigError, msg=txt):
                load_config("x", FakeSystem(files={"x": txt}))

    def test_missing_explicit_file(self):  # явно указанный, но отсутствующий файл — не 500, а ConfigError
        with self.assertRaises(ConfigError):
            load_config("/nonexistent", FakeSystem())

    def test_valid_config_parsed(self):
        c = load_config("x", FakeSystem(files={"x": "[probe]\nservers=a.b, 127.0.0.1:1234\ntimeout=1\n"}))
        self.assertEqual((c["servers"], c["timeout"]), (["a.b", "127.0.0.1:1234"], 1.0))


if __name__ == "__main__":
    unittest.main()
