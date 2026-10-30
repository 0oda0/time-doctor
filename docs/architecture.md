# Architecture

## Контекст
Администратор Astra Linux выясняет, почему часы неверны. Приложение **только читает** состояние и опрашивает
NTP-серверы; ничего в системе не меняет (dry-run/rollback не нужны — откатывать нечего).

## Компоненты (`src/time_doctor/`)
| Модуль | Роль | Ответственный |
|---|---|---|
| `cli.py`, `config.py` | аргументы, команды, валидация конфигурации, коды возврата | роль 1 |
| `collectors/system.py` | `System` — единственная точка доступа к командам/файлам (подменяется в тестах) | роль 2 |
| `collectors/clock.py` | timezone и состояние часов (требование 1) | роль 2 |
| `collectors/mechanism.py` | механизм синхронизации: chrony/timesyncd/ntpd/none (требование 2) | роль 2 |
| `collectors/sources.py` | sources/selected, offset/stratum (требования 3–4) | роль 2 |
| `diagnostics/network.py` | SNTP-проба доступности серверов (требование 5) | роль 3 |
| `diagnostics/analyze.py` | вердикт synced/unsynced/unknown/degraded + заключения | роль 3 |
| `report/render.py` | экспорт text/json/md из единой модели (требование 6) | роль 3 |
| `pipeline.py` | сбор → анализ → единый dict-отчёт (сшивает роли 2 и 3) | — |

Внешние команды (все read-only): `timedatectl show|timesync-status`, `systemctl is-active`, `chronyc -c tracking|sources`.
Читаемые файлы: `/etc/timezone`, `/etc/chrony/chrony.conf`, `/etc/systemd/timesyncd.conf`, `/etc/ntp.conf`, `/etc/time-doctor/time-doctor.conf`.

## Поток данных
args → `config.load_config` (валидация) → `pipeline.collect_all`:
`collectors.clock` / `collectors.mechanism` → `collectors.sources.collect_sync` (chrony или timesyncd) →
`diagnostics.network.probe_servers` (серверы из `--server`/конфига + настроенные в демоне) →
`diagnostics.analyze` → единый dict-отчёт → `report.render` → text|json|md.
Формат выводится из одной модели детерминированно (JSON: `sort_keys`), без сети и CDN.

## Права
Всё работает от обычного пользователя. Если `chronyc` без прав недоступен — `NO_DATA` с подсказкой (sudo / группа `_chrony`), а не «неизвестная ошибка».

## Ошибки
Нет утилиты (rc 127) → пустые данные + findings `NO_MECHANISM`, `CHRONY_MISSING`, `SYNC_UNKNOWN`; нет DNS/ответа → `SERVER_UNREACHABLE`;
плохая конфигурация → код 2; traceback пользователю не показывается.
`FAIL` (`UNSYNCHRONIZED`, все серверы недоступны) → код 1; `WARN` (часть серверов, большой offset, RTC local, нет данных); `INFO`.
`sync_state` в отчёте — один из `synced`/`unsynced`/`unknown`/`degraded` (degraded = синхронизировано, но есть WARN).

## Ограничения
ntpd: механизм определяется, но offset/stratum не разбираются (`ntpq` не поддержан). SNTP-проба — одиночный запрос, не замена `chronyc`.

## Packaging
`/usr/bin/time-doctor` (sh-обёртка), `/usr/lib/time-doctor/time_doctor/`, `/etc/time-doctor/time-doctor.conf` (conffile).
`/var/lib` и systemd unit/timer не нужны: состояния нет, запуск по требованию.
