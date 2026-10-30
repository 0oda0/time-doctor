# Test plan

## Среда (фактически выполнено)
- Windows 11 / Python 3.14 и Docker `debian:bookworm` / Python 3.11: lint, 24 unit/integration-теста, сборка .deb, `apt install`, `scripts/smoke.sh`, `apt remove` / `purge`.
- version: 0.1.0, commit/tag: _указать при релизе_
- **Не выполнено:** прогон на чистой Astra Linux SE 1.8, реальный chrony, обновление с предыдущей версии, зелёный GitHub Actions pipeline.

## Acceptance
| ID | Сценарий | Проверка | Debian-контейнер | Astra ВМ |
|---|---|---|---|---|
| A1 | sync/unsync различаются | `unit.test_diagnostics.SyncStateClassification.test_A1_sync_vs_unsync` | PASS | TODO |
| A2 | недоступный сервер виден | `unit.test_diagnostics.NetworkProbe.test_A2_unreachable_server_has_reason`, `integration.test_cli.FailureScenarios.test_A2_unreachable_server_exit_1`, smoke | PASS | TODO |
| A3 | нет chrony | `unit.test_diagnostics.SyncStateClassification.test_A3_no_chrony_handled` | PASS | TODO |
| A4 | отчёт с ключевыми показателями | `integration.test_cli.Smoke.test_A4_report_contains_key_metrics` | PASS | TODO |
| A5 | локальный NTP-стенд без Интернета | `unit.test_diagnostics.NetworkProbe.test_A5_local_stand_without_internet` (фейковый NTP на 127.0.0.1); реальный: `SERVER=<ip> scripts/smoke.sh` | PASS (фейк) | TODO |

## Тесты (`./scripts/test.sh`)
- Unit-парсинг (роль 2, `tests/unit/test_collectors.py`): chrony tracking/sources, timesync-status, настроенные серверы, нештатные данные.
- Валидация конфигурации (роль 1, `tests/unit/test_config.py`): плохой хост/порт/timeout/секция, отсутствующий файл.
- Диагностика (роль 3, `tests/unit/test_diagnostics.py`): классификация synced/unsynced/unknown/degraded, chronyc без прав, DNS-отказ.
- Integration/smoke + отказные (роль 3, `tests/integration/test_cli.py`): `--help`/`--version`, A4-отчёт, коды возврата 1/2/3 без traceback.
- Smoke на установленном пакете: `scripts/smoke.sh` (6/6 PASS в контейнере).
