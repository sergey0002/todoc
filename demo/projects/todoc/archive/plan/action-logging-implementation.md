---
id: "doc:projects/todoc/archive/plan/action-logging-implementation.md"
title: "Настраиваемое логирование действий и вызовов CLI вне данных: action_log и todoc trace (план реализации)"
doc_type: plan
lang: ru
status: done
status_basis: "Подтверждено пользователем до введения поля status_basis (2026-12-03); основание — в истории PR и сессий"
created: 2026-11-28
updated: 2026-12-08
covers: ["doc:projects/todoc/archive/ideas/action-logging.md"]
derived_from: ["projects/todoc/archive/ideas/action-logging.md#section:Суть@sha256:3b4bffc0e8041ac61dfaefead52c3874bc935ef89c17556f0364fbb341e7aa02", "projects/todoc/archive/ideas/action-logging.md#section:Предложение@sha256:b67ccfbcb5aa736c6d40bc24024b9e0f979df37d3cbbbe9afd8ceb56e1567196", "projects/todoc/archive/ideas/action-logging.md#section:Решённые вопросы (закрыты при переходе в план)@sha256:73e8c36981a568aa23f62e22efda6a68a5e8ef13a64ce72b142fa70794bde926"]
tags: [plan, logging, trace, cli, observability, session, state, debug]
related: ["[[action-logging]]", "[[doc:agent-state-idea]]", "[[constitution.md]]", "[[agent-contract]]", "[[unified-cli-release]]", "[[bug-012-history-revizii-mutiruyuschih-komand-zagryaznyayut-git-status]]"]
---

# Настраиваемое логирование действий и вызовов CLI вне данных: `action_log` и `todoc trace` — план реализации

> **Резюме для занятого человека (без погружения в контекст):**
> - **Суть простыми словами:** добавляем в `todoc` «чёрный ящик» вызовов CLI с уровнями `off / error / warning / notice / all`, который пишет компактный JSONL с ротацией в `~/.local/state/todoc/logs/` (вне `DATA_ROOT` и вне Git), а также CLI-группу `todoc trace` (`tail`, `stats`, `clear`) для разбора агентских сессий, поиска тупиков, ошибок и переполнений бюджета (`truncated: true`).
> - **Зачем делаем сейчас:** контентный журнал `history/journal.jsonl` видит только успешные записи файлов; чтения, `--preview`, промахи `docs.not_found`, `usage.error`, холостые пересборки индекса и срезанные по лимиту ответы исчезают бесследно.
> - **Что получим на выходе:** 1) дефолтный уровень `notice` в реальном CLI (`main()`) и нулевой след `off` при прямых in-process вызовах `CliRunner` без флага; 2) сквозную корреляцию вызовов по `TODOC_SESSION_ID` / `--session-id` и связку мутаций с `rev`/`change_id` из журнала истории; 3) `todoc trace tail/stats/clear` в едином конверте `schema_version: 2` и подсказки `guidance` (`P15`).
> - **Чего в этом плане ТОЧНО НЕ делаем:** не пишем операционные логи внутрь `DATA_ROOT/.todoc/`, не меняем формат `stdout`-конверта существующих команд, не строим парсер транскриптов сторонних IDE/харнесов (`session-mining`) и не вводим сетевой экспорт телеметрии (OpenTelemetry/HTTP).

> **Исполнителю (агенту):** план самодостаточен — читай его, а не историю сессии.
> Работай по задачам сверху вниз; шаги отмечаются чекбоксами (`- [ ]`) в том же
> коммите, который делает шаг. Начинай всегда с первого неотмеченного.

**Цель:** реализовать прикладной модуль `src/todoc/application/action_log.py`, сквозной перехват вызовов и метрик CLI с уровнями `off | error | warning | notice | all` и корреляцией `session_id` в JSONL-файлы вне данных (`{XDG_STATE_HOME|~/.local/state}/todoc/logs/`), а также группу команд `todoc trace` (`tail`, `stats`, `clear`).
**Спека:** [Идея: настраиваемое логирование всех действий и вызовов CLI вне данных](../ideas/action-logging.md) (`doc:ideas/action-logging.md`), [Идея: агентский стейт — `state.json` вне данных](../ideas/agent-state.md) (`doc:agent-state-idea`), [Конституция `todoc` (`P1`, `P8`, `P11`, `P15`)](../../constitution/constitution.md) (`doc:constitution`), [Контракт CLI для агента](../../references/agent-contract.md) (`doc:note-agent-contract`), [Единый CLI: выпуск и результаты приёмки](../../reports/unified-cli-release.md) (`doc:notes/unified-cli-release.md`), [BUG-012](../../bugs/archive/bug-012-history-revizii-mutiruyuschih-komand-zagryaznyayut-git-status.md).
**Стек:** Python 3.11+ (`logging.handlers.RotatingFileHandler`, `contextvars`, `time.perf_counter`), `click`, `jsonschema`, `markdown-it-py` — ноль новых runtime-зависимостей; `pytest` + `coverage` со `100%` branch coverage на всех новых и затронутых модулях `src/todoc/`.

## 1. Критерии успеха

1. **Пятиуровневая шкала и 5-ступенчатый приоритет настройки:** уровни `off < error < warning < notice < all` резолвятся строго в порядке `--log-level` → `TODOC_LOG_LEVEL` → `state.json:vars["log.level"]` (`todoc state set log.level <level> --apply`) → `.todoc/dataset.json:logging.level` → встроенный дефолт (`notice` в `main()`, `off` в прямом `cli()` без флагов). Невалидные значения в `dataset.json` и CLI/ENV отклоняются с кодом `config.invalid_logging` и заполненным `guidance`.
2. **Чистота `DATA_ROOT`, `stdout` и `fail-open`:** логи пишутся исключительно вне `DATA_ROOT` (`{XDG_STATE_HOME|~/.local/state}/todoc/logs/<dataset_id>.jsonl`, а до резолва датасета — в `global.jsonl`) с ротацией по умолчанию `max_bytes = 10485760` (`10 МБ`), `backup_count = 3`. Попытка передать `--log-file` внутрь `DATA_ROOT` отклоняется с `AccessError` (`trace.log_inside_data_root`, exit `4`). В `stdout` всегда выдаётся только штатный конверт ответа; при `--log-stderr` однострочный JSON дублируется строго в `stderr`; при недоступной/read-only файловой системе логов (`chmod 0555`) запись молча деградирует (`fail-open`) без изменения кода выхода и ответа команды.
3. **Полнота телеметрии, гигиена аргументов и связка с историей/сессией:** при `TODOC_LOG_LEVEL=all` и `TODOC_SESSION_ID=sess-42` любой вызов CLI (`docs search`, `docs read --budget`, `sync --apply`, `UsageError`, `TodocError`) оставляет валидную JSONL-запись (`schema_version: 1`) с `call_id`, `session_id`, `level`, `dataset_id`, `command`, усечённым `argv` (`<= 256` символов на аргумент; для `--patch-file`/`--input-file`/`--query-file`/`--attributes-file`/`--filter-file` фиксируются только путь, размер и `sha256` в `input_files`, без тела файла), `ok`, `exit_code`, `duration_ms`, метриками (`scan_ms`, `files_scanned`, `hash_cache_hits`, `index_reused`, `bytes_out`, `truncated`, `history_degraded`), компактными `diagnostics` и полями `rev`/`change_id` из `history/journal.jsonl` для мутирующих команд (включая `sync --apply`, `history adopt`, `revert` и все команды на `HistoryRecorder`).
4. **CLI-группа `todoc trace` (`tail`, `stats`, `clear`) и невмешательство наблюдателя:**
   - `todoc trace tail` поддерживает `--root` / `--global`, `--level`, `--command` (включая `a|b`), `--session` (включая `a|b`), `--since`, `--until` (ISO-8601 дата или момент с сохранением долей секунды), `--fields`/`--exclude-fields`/`--fields-help`, `--limit`, `--cursor`, `--output json|table|markdown`, устойчиво пропускает оборванные строки (`corrupted_lines`) и не дописывает собственный успешный вызов в читаемый лог, сохраняя стабильность `--cursor` между страницами даже при `--log-level all`.
   - `todoc trace stats` возвращает сводку по вызовам, ошибкам, `truncated_count`, `bytes_out_total`, топ команд по частоте и длительности, топ кодов ошибок и группировку по `sessions[]`, также не загрязняя читаемый файл собственным успешным вызовом.
   - `todoc trace clear` работает в режиме review-first (`--preview` по умолчанию, `--apply` + `--if-plan-hash`) и подавляет самозапись собственного вызова в очищаемый файл (`tail` сразу после `clear --apply` возвращает `total: 0`).
5. **Гейты качества и документации:** `pytest` зелёный, `coverage report --fail-under=100` (`branch = true` по всему `src/todoc`) даёт `TOTAL 100%`, `bench/run_benchmark.py` — `30.0/30`, `todoc check-config --root demo` и `todoc validate --root demo --all` — `0` диагностик, `todoc stale --root demo --path plan/action-logging-implementation.md` — `0`, `tools/linkcheck.py` — `0` битых ссылок, счётчики в `README.md` и карта `demo/HOME.md` синхронизированы с фактическим выводом CLI.

## 2. Вне скоупа

- **Запись операционных логов внутрь `<DATA_ROOT>/.todoc/`** — запрещена архитектурно (`P1`, `BUG-012`); внутри датасета живёт только контентная история мутаций `.todoc/history/`.
- **Парсинг транскриптов IDE/харнесов и текстовые маркеры `#session-…#` / `#skill-…#` в ответах модели** — предмет отдельной идеи [`context-marking-and-session-mining.md`](../../../session-mining/ideas/context-marking-and-session-mining/context-marking-and-session-mining.md).
- **Хранение операционного лога в SQLite (`trace.sqlite`)** — не входит в этот план; ротируемый JSONL достаточен при потолке `4 × 10 МБ` на датасет (возможный SQLite-драйвер относится к идее [`sqlite-storage-drivers.md`](../../ideas/sqlite-storage-drivers.md)).
- **Сетевая отправка логов / OpenTelemetry / фоновые демоны-коллекторы** — запрещено границей проекта (локальный детерминированный CLI без скрытой сети и фоновых процессов).
- **Изменение схемы `history/journal.jsonl` или команды верхнего уровня `todoc log`** — `todoc log` остаётся командой контентной истории файлов, операционный лог изолирован в группе `todoc trace`.

## 3. Глобальные ограничения

- Python `3.11+`; разрешены только стандартная библиотека Python и текущие зависимости из `pyproject.toml` (`click`, `jsonschema`, `markdown-it-py`) — ноль новых пакетов.
- Обязательный гейт покрытия кода: `100%` инструкций и ветвей (`coverage run --branch --source=src/todoc -m pytest` + `coverage report -m --fail-under=100`).
- Тонкий CLI-слой (Конституция `§8`): `src/todoc/application/action_log.py` не импортирует `click` и не пишет в `sys.stdout`.
- Контракт вывода CLI (`schema_version: 2`): в `stdout` при `--output json` выдаётся ровно один валидный JSON-конверт с полем `guidance`; дублирование операционного лога при `--log-stderr` идёт строго в `sys.stderr`.
- Инвариант `fail-open`: любая ошибка файловой системы (`PermissionError`, `ReadOnlyFileSystem`, `OSError`) при создании каталога логов, ротации или записи JSONL поглощается без падения и без изменения `exit_code` основной команды.
- Совместимость с in-process контрактными тестами (`tests/cli/test_cli_contract.py`, `tests/cli/test_unified_e2e.py`): дефолт `notice` активируется только в точке входа `main()`; прямой вызов `cli()` без явных источников конфигурации использует `default_level="off"`, а тестовое окружение изолирует `XDG_STATE_HOME` через `tmp_path_factory` в `tests/conftest.py` (не трогая `tmp_path` конкретного теста).
- Прямые правки любых файлов демо-датасета (`demo/**`) выполняются без ручного редактирования `created`/`updated` и сразу финализируются командой `todoc sync --apply --root demo <path>`.
- Новые диагностические коды (`config.invalid_logging`, `trace.log_inside_data_root`, `trace.invalid_filter`) регистрируются только кодами в Python-слое, а русские подсказки и ссылки на скилы/доки хранятся в `src/todoc/data/guidance/ru.json` (`P15`).

## 4. Архитектура и файловая карта

Вся доменная и прикладная механика операционного логирования сосредоточена в одном новом модуле `src/todoc/application/action_log.py`, не зависящем от `click`. Между точкой входа `cli.py`, рендерером конверта `output/envelope.py`, сканером `scanner.py` и оркестратором `service.py` передаётся легковесный контекст вызова `CallTrace` через `contextvars.ContextVar` (`_CURRENT_CALL`): если трассировка вызова не активна или уровень равен `off`, все хуки сводятся к одной проверке `if trace is None: return` без аллокаций и без касания диска. В точке входа `main()` вызов оборачивается в `try / finally`, перехватывая `TodocError`, `ClickException` и `SystemExit`, вычисляя итоговый уровень события (`classify_event_level`) и атомарно записывая одну JSONL-строку через `RotatingFileHandler(..., delay=True)` с немедленным закрытием дескриптора.

| Файл | Действие | Ответственность |
|---|---|---|
| `src/todoc/application/action_log.py` | Create | Шкала уровней, валидация `logging`-секции, резолвер приоритетов `LoggingConfig`, санитизация `argv` и метаданные `input_files`, контекст вызова `CallTrace` (`contextvars`), JSONL-писатель с ротацией и `fail-open`, чтение/фильтрация `read_trace_entries`, агрегация `summarize_trace` и review-first очистка `plan_trace_clear`/`apply_trace_clear`. |
| `src/todoc/application/state.py` | Modify (`:25-106`) | Добавление `"log.level"` в `ALLOWED_KEYS_V1` и доменная проверка значения `log.level` по шкале `LOG_LEVELS` в `set_var` (`state.invalid_value`). |
| `src/todoc/config.py` | Modify (`:218-232`) | Валидация опционального блока `"logging"` в `load_dataset()` через `validate_logging_section` (`config.invalid_logging`). |
| `src/todoc/data/guidance/ru.json` | Modify (`:1-168`) | Подсказки `P15` для кодов `config.invalid_logging`, `trace.log_inside_data_root`, `trace.invalid_filter`. |
| `src/todoc/adapters/filesystem/scanner.py` | Modify (`:91-162`) | Опциональный аккумулятор `stats_out: dict[str, int] | None = None` в `scan_dataset()` для точного подсчёта `hash_cache_hits` без изменения возвращаемого кортежа `(folders, files)`. |
| `src/todoc/application/history.py` | Modify (`:79-120`, `:235-260`, `:500-610`) | Отметка `record_history_event(degraded=degraded)` в `open_backend()` и передача `rev`/`change_id` в `record_write()`, `adopt()` и `revert` (исключая фоновые события `kind == "external.change"`), чтобы `todoc sync --apply`, `history adopt`, `revert` и все команды на `HistoryRecorder` единообразно заполняли `rev` в JSONL. |
| `src/todoc/service.py` | Modify (`:26-48`, `:176-300`) | Регистрация открытого `dataset_id`/`root`/`dataset.get("logging")`, замер `scan_ms`/`files_scanned`/`hash_cache_hits` в `DatasetContext.scan()`, отметка `index_reused` в `ensure_index()`/`rebuild_index()`/`read_index()` и возврат `rev` из `HistoryRecorder.record()`. |
| `src/todoc/output/envelope.py` | Modify (`:114-121`) | Уведомление `record_emitted_envelope()` в `emit()` с фактическим размером `bytes_out`, флагом `ok`, `executed`, `diagnostics` и признаком `truncated`. |
| `src/todoc/output/capabilities.py` | Modify (`:62-119`) | Автоматическая регистрация `--log-level`, `--log-file`, `--log-stderr`, `--session-id` в `UnifiedCommand.__init__`, извлечение их в `UnifiedCommand.invoke` (`ctx.params.pop`) без раздувания сигнатур 50+ листовых функций, передача в `update_call_options` и ранняя проверка `--log-file` против `active_roots`. |
| `src/todoc/cli.py` | Modify (`:184-245`, `:4085-4123`) | Глобальные опции `--log-level` (`type=str` для единого кода `config.invalid_logging`), `--log-file`, `--log-stderr`, `--session-id` в `DiscoverableGroup` и `cli`, перехват полного `argv` в `DiscoverableGroup.main()` (`default_level="off"`) и `main()` (`default_level="notice"`), группа `todoc trace` (`tail`, `stats`, `clear`). |
| `tests/conftest.py` | Modify (`:1-20`) | Autouse-фикстура `_isolate_xdg_state_home` через `tmp_path_factory.mktemp("xdg-state")`, защищающая домашний каталог разработчика и не трогающая `tmp_path` конкретного теста. |
| `tests/unit/test_state.py` | Modify (`:50-54`) | Синхронизация проверки белого списка `ALLOWED_KEYS_V1 == ("context.current_project", "log.level")`. |
| `tests/unit/test_action_log_config.py` | Create | Модульные тесты шкалы уровней, 5-ступенчатого приоритета конфигурации, `state.py` (`log.level`), `dataset.json` (`logging`), запрета `DATA_ROOT` и кодов `guidance`. |
| `tests/unit/test_action_log_writer.py` | Create | Модульные тесты `sanitize_argv`/`input_files`, матрицы `classify_event_level` (включая `records edit` и `executed: false`), ротации `RotatingFileHandler`, `--log-stderr` и `fail-open`. |
| `tests/unit/test_action_log_metrics.py` | Create | Модульные тесты `CallTrace` (`contextvars`), метрик сканера/индекса/конверта и связки `rev`/`change_id` с `history.py` и `sync.py`. |
| `tests/cli/test_cli_action_log_intercept.py` | Create | Интеграционные тесты перехвата в `main()` (`notice`) vs `CliRunner` (`off`), хвостовых флагов на листьях, `config.invalid_logging`, `trace.log_inside_data_root` (в т.ч. на `init`) и `global.jsonl`. |
| `tests/cli/test_cli_trace.py`, `tests/cli/test_cli_contract.py`, `tests/cli/test_unified_lists.py` | Create / Modify | E2E-тесты `todoc trace tail|stats|clear` (включая пагинацию `--cursor` при `--log-level all`, фильтры `--since`/`--until`/`--session`/`--global` и подавление самозаписи), регистрация `trace clear` и `trace tail` в общих контрактных наборах CLI. |
| `README.md`, `AGENTS.md`, `SKILL.md`, `src/todoc/data/agent-skill/todoc/SKILL.md`, `demo/skill/SKILL.md`, `demo/notes/agent-contract.md`, `docs/state/03-cli-reference.md`, `demo/references/state/03-cli-reference.md`, `demo/HOME.md` | Modify | Документация группы `todoc trace` и настройки `log.level`, обновление диспетчер-скила и синхронизация фактических счётчиков CLI и демо-датасета. |

## 5. Задачи

### Задача 1: Конфигурация уровней `LoggingConfig`, ключ `log.level` в `state.py`, блок `logging` в `dataset.json` и коды `guidance`

**Файлы:**
- Create: `src/todoc/application/action_log.py`
- Modify: `src/todoc/application/state.py:25-106`
- Modify: `src/todoc/config.py:218-232`
- Modify: `src/todoc/data/guidance/ru.json:1-168`
- Modify: `tests/unit/test_state.py:50-54`
- Test: `tests/unit/test_action_log_config.py`

**Интерфейсы:**
- Consumes: `todoc.application.state.{load_state, set_var, get_var}`, `todoc.errors.{AccessError, ValidationError}`, `todoc.adapters.filesystem.scanner.is_within_root`, `todoc.output.guidance.guidance_for`.
- Produces:
  - `LOG_LEVELS: tuple[str, ...] = ("off", "error", "warning", "notice", "all")`
  - `LEVEL_ORDER: dict[str, int] = {"off": 0, "error": 10, "warning": 20, "notice": 30, "all": 40}`
  - `DEFAULT_MAX_BYTES: int = 10_485_760`, `DEFAULT_BACKUP_COUNT: int = 3`
  - `@dataclass(frozen=True) class LoggingConfig`: поля `level: str`, `log_file: Path | None`, `log_stderr: bool`, `session_id: str | None`, `max_bytes: int = DEFAULT_MAX_BYTES`, `backup_count: int = DEFAULT_BACKUP_COUNT`, `source: str = "default"`
  - `logs_dir() -> Path`
  - `log_file_for(dataset_id: str | None, explicit_file: Path | None = None) -> Path`
  - `validate_logging_section(raw: Any, source_label: str = "dataset.json") -> dict[str, Any]`
  - `resolve_logging_config(*, cli_level: str | None = None, cli_file: str | None = None, log_stderr: bool = False, cli_session_id: str | None = None, dataset_id: str | None = None, dataset_logging: dict[str, Any] | None = None, default_level: str = "off", active_roots: Sequence[Path] = ()) -> LoggingConfig`

- [x] **Шаг 1: написать падающий тест в `tests/unit/test_action_log_config.py`**

```python
from __future__ import annotations

import json
from pathlib import Path

import pytest

from todoc.application.action_log import (
    DEFAULT_BACKUP_COUNT,
    DEFAULT_MAX_BYTES,
    LEVEL_ORDER,
    LOG_LEVELS,
    log_file_for,
    logs_dir,
    resolve_logging_config,
    validate_logging_section,
)
from todoc.application.state import get_var, set_var, state_path
from todoc.config import load_dataset
from todoc.errors import AccessError, ValidationError
from todoc.output.guidance import guidance_for


def test_level_order_and_state_whitelist(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "xdg"))
    assert LOG_LEVELS == ("off", "error", "warning", "notice", "all")
    assert [LEVEL_ORDER[k] for k in LOG_LEVELS] == [0, 10, 20, 30, 40]

    set_var("dataset-demo", "log.level", "all")
    assert get_var("dataset-demo", "log.level") == "all"

    with pytest.raises(ValidationError) as exc:
        set_var("dataset-demo", "log.level", "verbose")
    assert exc.value.code == "state.invalid_value"


def test_precedence_chain_and_corrupt_state_fail_open(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    xdg = tmp_path / "xdg"
    monkeypatch.setenv("XDG_STATE_HOME", str(xdg))
    monkeypatch.delenv("TODOC_LOG_LEVEL", raising=False)
    monkeypatch.delenv("TODOC_LOG_FILE", raising=False)
    monkeypatch.delenv("TODOC_SESSION_ID", raising=False)

    # 5. default
    cfg = resolve_logging_config(dataset_id="dataset-1", default_level="notice")
    assert (cfg.level, cfg.source, cfg.max_bytes, cfg.backup_count) == (
        "notice", "default", DEFAULT_MAX_BYTES, DEFAULT_BACKUP_COUNT,
    )
    assert cfg.log_file == logs_dir() / "dataset-1.jsonl"
    assert log_file_for(None) == logs_dir() / "global.jsonl"

    # 4. dataset.json
    ds_cfg = validate_logging_section({"level": "warning", "max_bytes": 4096, "backup_count": 2})
    cfg = resolve_logging_config(dataset_id="dataset-1", dataset_logging=ds_cfg, default_level="notice")
    assert (cfg.level, cfg.source, cfg.max_bytes, cfg.backup_count) == ("warning", "dataset", 4096, 2)

    # 3. state.json overrides dataset.json
    set_var("dataset-1", "log.level", "all")
    cfg = resolve_logging_config(dataset_id="dataset-1", dataset_logging=ds_cfg, default_level="notice")
    assert (cfg.level, cfg.source) == ("all", "state")

    # Corrupt state.json degrades fail-open to dataset.json
    state_path("dataset-1").write_text("{broken", encoding="utf-8")
    cfg = resolve_logging_config(dataset_id="dataset-1", dataset_logging=ds_cfg, default_level="notice")
    assert (cfg.level, cfg.source) == ("warning", "dataset")

    # 2. ENV overrides state/dataset
    monkeypatch.setenv("TODOC_LOG_LEVEL", "error")
    monkeypatch.setenv("TODOC_SESSION_ID", "  sess-env-01  ")
    cfg = resolve_logging_config(dataset_id="dataset-1", dataset_logging=ds_cfg, default_level="notice")
    assert (cfg.level, cfg.source, cfg.session_id) == ("error", "env", "sess-env-01")

    # 1. CLI overrides ENV
    custom_log = tmp_path / "custom.jsonl"
    cfg = resolve_logging_config(
        cli_level="off",
        cli_file=str(custom_log),
        log_stderr=True,
        cli_session_id="sess-cli",
        dataset_id="dataset-1",
        dataset_logging=ds_cfg,
        default_level="notice",
    )
    assert (cfg.level, cfg.source, cfg.log_file, cfg.log_stderr, cfg.session_id) == (
        "off", "cli", custom_log.resolve(), True, "sess-cli",
    )


def test_invalid_logging_config_and_data_root_guard(root: Path) -> None:
    ds_path = root / ".todoc" / "dataset.json"
    payload = json.loads(ds_path.read_text(encoding="utf-8"))
    payload["logging"] = {"level": "debug"}
    ds_path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValidationError) as exc:
        load_dataset(root)
    assert exc.value.code == "config.invalid_logging"

    with pytest.raises(AccessError) as acc:
        resolve_logging_config(cli_file=str(root / "inside.jsonl"), active_roots=[root])
    assert acc.value.code == "trace.log_inside_data_root"

    for code in ("config.invalid_logging", "trace.log_inside_data_root", "trace.invalid_filter"):
        g = guidance_for([{"code": code, "severity": "error"}])
        assert g["mode"] == "on_error" and g["items"][0]["code"] == code
```

- [x] **Шаг 2: убедиться, что тест падает**

Run: `.venv/bin/pytest tests/unit/test_action_log_config.py -v`
Expected: `FAIL` (`ModuleNotFoundError: No module named 'todoc.application.action_log'`).

- [x] **Шаг 3: реализовать конфигурационный слой в `action_log.py`, `state.py`, `config.py` и `ru.json`**

- В `src/todoc/application/state.py`: расширить `ALLOWED_KEYS_V1 = ("context.current_project", "log.level")`; в `set_var` при `key == "log.level"` проверять `value in ("off", "error", "warning", "notice", "all")`, иначе бросать `ValidationError("log.level должен быть одним из: off, error, warning, notice, all", "state.invalid_value")`. В `tests/unit/test_state.py:53` обновить ассерт белого списка на `ALLOWED_KEYS_V1 == ("context.current_project", "log.level")`.
- В `src/todoc/application/action_log.py`: реализовать `LOG_LEVELS`, `LEVEL_ORDER`, `LoggingConfig`, `logs_dir()`, `log_file_for()`, `validate_logging_section()` (разрешены только ключи `level`, `max_bytes` (`int >= 1024`, не `bool`), `backup_count` (`int` в `0..100`, не `bool`); любое нарушение — `ValidationError(..., "config.invalid_logging")`) и `resolve_logging_config()` (проверка `cli_level` и `TODOC_LOG_LEVEL` с кодом `config.invalid_logging`, fail-open чтение `state.json` с игнорированием `ValidationError` и невалидного значения в файле, запрет `log_file` внутри `active_roots` через `is_within_root` → `AccessError(..., "trace.log_inside_data_root")`, нормализация `session_id` с усечением до `128` символов и превращением пустой строки в `None`).
- В `src/todoc/config.py` (`load_dataset`): если `"logging" in dataset and dataset["logging"] is not None`, пропускать значение через `validate_logging_section(dataset["logging"], str(dataset_file))`.
- В `src/todoc/data/guidance/ru.json`: добавить записи для `"config.invalid_logging"`, `"trace.log_inside_data_root"`, `"trace.invalid_filter"`.

- [x] **Шаг 4: убедиться, что тест проходит со 100% покрытием**

Run: `.venv/bin/pytest tests/unit/test_action_log_config.py tests/unit/test_state.py tests/cli/test_cli_state.py -v`
Expected: `PASS` (все тесты зелёные, старые тесты `state` не сломаны).

- [x] **Шаг 5: коммит**

```bash
git add src/todoc/application/action_log.py src/todoc/application/state.py src/todoc/config.py src/todoc/data/guidance/ru.json tests/unit/test_state.py tests/unit/test_action_log_config.py
git commit -m "feat(action-log): add LoggingConfig precedence, state log.level, and dataset logging validation"
```

---

### Задача 2: Санитизация аргументов, классификатор уровней событий, ротируемый JSONL-писатель (`fail-open`) и изоляция `XDG_STATE_HOME` в тестах

**Файлы:**
- Modify: `src/todoc/application/action_log.py`
- Modify: `tests/conftest.py:1-25`
- Test: `tests/unit/test_action_log_writer.py`

**Интерфейсы:**
- Consumes: `LoggingConfig`, `LEVEL_ORDER`, `todoc.adapters.filesystem.scanner.file_hash`.
- Produces:
  - `MAX_ARG_CHARS: int = 256`, `MAX_LOGGED_DIAGNOSTICS: int = 20`
  - `FILE_PAYLOAD_FLAGS: frozenset[str] = frozenset({"--patch-file", "--input-file", "--query-file", "--attributes-file", "--filter-file"})`
  - `sanitize_argv(argv: Sequence[str]) -> tuple[list[str], list[dict[str, Any]]]`
  - `classify_event_level(command: str, argv: Sequence[str], ok: bool, exit_code: int, diagnostics: Sequence[dict[str, Any]], metrics: dict[str, Any]) -> str`
  - `should_emit_log(event_level: str, configured_level: str) -> bool`
  - `compact_diagnostics(diagnostics: Sequence[dict[str, Any]]) -> list[dict[str, str]]`
  - `write_log_entry(entry: dict[str, Any], config: LoggingConfig, *, suppress_file: bool = False, stderr_stream: Any = None) -> bool`

- [x] **Шаг 1: написать падающий тест в `tests/unit/test_action_log_writer.py`**

```python
from __future__ import annotations

import io
import json
from pathlib import Path

from todoc.application.action_log import (
    LoggingConfig,
    classify_event_level,
    compact_diagnostics,
    sanitize_argv,
    should_emit_log,
    write_log_entry,
)


def test_sanitize_argv_truncates_and_hashes_payload_files(tmp_path: Path) -> None:
    payload = tmp_path / "draft.json"
    payload.write_text('{"secret":"body-not-in-log"}', encoding="utf-8")
    long_query = "x" * 400
    argv, files = sanitize_argv([
        "--root", "demo", "records", "create",
        "--input-file", str(payload),
        f"--patch-file={tmp_path / 'missing.json'}",
        "--query", long_query,
    ])
    assert len(argv[-1]) == 256 and argv[-1].endswith("...")
    assert len(files) == 2
    assert files[0]["flag"] == "--input-file" and files[0]["exists"] is True
    assert files[0]["sha256"].startswith("sha256:") and "body-not-in-log" not in json.dumps(files)
    assert files[1] == {"flag": "--patch-file", "path": str(tmp_path / "missing.json"), "exists": False}


def test_classify_event_level_and_inclusion_matrix() -> None:
    assert classify_event_level("docs search", [], False, 2, [], {}) == "error"
    assert classify_event_level("validate", [], True, 0, [{"severity": "error", "code": "x"}], {}) == "error"
    assert classify_event_level("docs read", [], True, 0, [], {"truncated": True}) == "warning"
    assert classify_event_level("sync", ["--apply"], True, 0, [], {"history_degraded": True}) == "warning"
    assert classify_event_level("docs new", ["--preview"], True, 0, [], {}) == "notice"
    assert classify_event_level("records edit", ["--preview"], True, 0, [], {}) == "notice"
    assert classify_event_level("init", [], True, 0, [], {"executed": False}) == "all"
    assert classify_event_level("docs status", ["--id", "doc:a", "--set", "done"], True, 0, [], {}) == "notice"
    assert classify_event_level("docs status", ["--id", "doc:a"], True, 0, [], {}) == "all"
    assert classify_event_level("docs search", ["--query", "q"], True, 0, [], {}) == "all"

    assert not should_emit_log("error", "off")
    assert should_emit_log("error", "error") and not should_emit_log("warning", "error")
    assert should_emit_log("warning", "notice") and should_emit_log("notice", "notice")
    assert not should_emit_log("all", "notice") and should_emit_log("all", "all")
    assert len(compact_diagnostics([{"code": f"c{i}", "severity": "warning", "path": "p"} for i in range(30)])) == 20


def test_rotating_jsonl_writer_stderr_and_fail_open(tmp_path: Path) -> None:
    log_path = tmp_path / "logs" / "dataset-1.jsonl"
    stderr_buf = io.StringIO()
    cfg = LoggingConfig(
        level="all", log_file=log_path, log_stderr=True, session_id="s1",
        max_bytes=1024, backup_count=2, source="cli",
    )
    for idx in range(25):
        ok = write_log_entry({"schema_version": 1, "seq": idx, "pad": "a" * 80}, cfg, stderr_stream=stderr_buf)
        assert ok is True

    assert log_path.is_file()
    assert (tmp_path / "logs" / "dataset-1.jsonl.1").is_file()
    assert (tmp_path / "logs" / "dataset-1.jsonl.2").is_file()
    assert not (tmp_path / "logs" / "dataset-1.jsonl.3").exists()
    assert len(stderr_buf.getvalue().strip().splitlines()) == 25

    # Read-only directory: fail-open returns False without raising
    ro_dir = tmp_path / "readonly"
    ro_dir.mkdir()
    ro_dir.chmod(0o555)
    try:
        ro_cfg = LoggingConfig(level="all", log_file=ro_dir / "sub" / "log.jsonl", log_stderr=False, session_id=None)
        assert write_log_entry({"schema_version": 1}, ro_cfg) is False
    finally:
        ro_dir.chmod(0o755)
```

- [x] **Шаг 2: убедиться, что тест падает**

Run: `.venv/bin/pytest tests/unit/test_action_log_writer.py -v`
Expected: `FAIL` (`ImportError: cannot import name 'sanitize_argv'`).

- [x] **Шаг 3: реализовать `sanitize_argv`, `classify_event_level`, `write_log_entry` и фикстуру изоляции `XDG_STATE_HOME`**

- В `src/todoc/application/action_log.py`:
  - `sanitize_argv(argv)`: обходит токены `argv` (поддерживая и `--patch-file path`, и `--patch-file=path`); значения длиннее `256` символов обрезает как `token[:253] + "..."`; для флагов из `FILE_PAYLOAD_FLAGS` снимает `stat().st_size` и `file_hash(Path(val))` (при `OSError` пишет `{"flag": flag, "path": truncated_val, "exists": False}`).
  - `classify_event_level(...)`:
    - `error`: `not ok or exit_code != 0 or any(d.get("severity") == "error" for d in diagnostics)`;
    - если `metrics.get("executed") is False` (справочное меню группы или discovery при пропуске обязательного флага с `ok=True`, `exit_code == 0`): уровень `"all"`;
    - `warning`: `command not in ("trace tail", "trace stats") and (any(d.get("severity") == "warning" for d in diagnostics) or bool(metrics.get("truncated")) or bool(metrics.get("history_degraded")))`;
    - `notice`: безусловно мутирующие команды (`init`, `sync`, `fix`, `revert`, `tag`, `index rebuild`, `docs new`, `docs edit`, `docs move`, `docs mv`, `folderize`, `records create`, `records edit`, `records undo-relation`, `skills attach`, `skills import`, `state set`, `state unset`, `change open`, `change apply`, `change archive`, `change revert`, `history gc`, `history adopt`, `history export`, `trace clear`) ИЛИ гибридные команды при наличии мутирующего флага в `argv` (`docs status` с `--set`, `records status` с `--set`, `stale` с `--ack`, `interop export` с `--write`, `docs flow render` с `--write`, `types guide` с `--out`, `doctor` с `--fix`);
    - `all`: все остальные вызовы.
  - `write_log_entry(...)`: сериализует `json.dumps(entry, ensure_ascii=False, separators=(",", ":"))`; если `config.log_stderr`, пишет строку + `"\n"` в `stderr_stream or sys.stderr` (в `try/except OSError`); если `not suppress_file and config.log_file is not None`, создаёт родительский каталог и пишет через `RotatingFileHandler(config.log_file, maxBytes=config.max_bytes, backupCount=config.backup_count, encoding="utf-8", delay=True)` с обязательным `handler.close()` в `finally`, перехватывая любые `OSError` (`return False`).
- В `tests/conftest.py`: добавить `@pytest.fixture(autouse=True) def _isolate_xdg_state_home(tmp_path_factory, monkeypatch): monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path_factory.mktemp("xdg-state")))` — используется `tmp_path_factory`, чтобы `tmp_path` конкретного теста оставался пустым (`test_cli_contract.py:183`), а тесты с собственным `monkeypatch.setenv("XDG_STATE_HOME", ...)` свободно переопределяли его поверх.

- [x] **Шаг 4: убедиться, что тесты проходят**

Run: `.venv/bin/pytest tests/unit/test_action_log_writer.py tests/cli/test_cli_contract.py -v`
Expected: `PASS`.

- [x] **Шаг 5: коммит**

```bash
git add src/todoc/application/action_log.py tests/conftest.py tests/unit/test_action_log_writer.py
git commit -m "feat(action-log): add argv sanitizer, level classifier, and fail-open rotating JSONL writer"
```

---

### Задача 3: Контекст вызова `CallTrace` (`contextvars`) и сбор метрик в `scanner.py`, `history.py`, `service.py` и `output/envelope.py`

**Файлы:**
- Modify: `src/todoc/application/action_log.py`
- Modify: `src/todoc/adapters/filesystem/scanner.py:91-162`
- Modify: `src/todoc/application/history.py:79-120`, `src/todoc/application/history.py:235-260`, `src/todoc/application/history.py:500-610`
- Modify: `src/todoc/service.py:26-48` и `src/todoc/service.py:176-300`
- Modify: `src/todoc/output/envelope.py:114-121`
- Test: `tests/unit/test_action_log_metrics.py`

**Интерфейсы:**
- Consumes: `LoggingConfig`, `resolve_logging_config`, `sanitize_argv`, `classify_event_level`, `should_emit_log`, `compact_diagnostics`, `write_log_entry`.
- Produces:
  - `@dataclass class CallTrace`
  - `begin_call(argv: Sequence[str], *, default_level: str = "off", cli_level: str | None = None, cli_file: str | None = None, log_stderr: bool = False, cli_session_id: str | None = None) -> tuple[CallTrace, contextvars.Token[CallTrace | None]]`
  - `current_call() -> CallTrace | None`
  - `update_call_options(*, cli_level: str | None = None, cli_file: str | None = None, log_stderr: bool | None = None, cli_session_id: str | None = None, command: str | None = None) -> None`
  - `record_dataset_opened(dataset_id: str, root: Path, dataset_logging: dict[str, Any] | None = None) -> None`
  - `record_scan_metrics(scan_ms: float, files_scanned: int, hash_cache_hits: int) -> None`
  - `record_index_usage(*, reused: bool) -> None`
  - `record_history_event(*, rev: str | None = None, change_id: str | None = None, degraded: bool = False) -> None`
  - `record_emitted_envelope(envelope_dict: dict[str, Any], bytes_out: int) -> None`
  - `suppress_current_file_log() -> None`
  - `finalize_call(trace: CallTrace, token: contextvars.Token[CallTrace | None], *, exit_code: int = 0) -> dict[str, Any] | None`

- [x] **Шаг 1: написать падающий тест в `tests/unit/test_action_log_metrics.py`**

```python
from __future__ import annotations

import json
from pathlib import Path

from todoc.application.action_log import begin_call, finalize_call, logs_dir
from todoc.output.envelope import Envelope, emit
from todoc.service import DatasetContext


def test_call_trace_collects_scan_index_history_and_envelope_metrics(
    root: Path, sample_md: Path, capsys
) -> None:
    ctx_init = DatasetContext(root)
    ctx_init.rebuild_index(force=True)

    trace, token = begin_call(
        ["--root", str(root), "docs", "read", "--id", "doc:notes/design.md"],
        default_level="all",
        cli_session_id="sess-metrics",
    )
    ctx = DatasetContext(root)
    ctx.ensure_index()
    recorder = ctx.history_recorder(change_id="chg-01")
    rev = recorder.record("notes/design.md", b"before\n", b"after\n", kind="edit")
    env = Envelope.result(
        {"command": "docs read", "scope": {"dataset_id": ctx.dataset_id}, "truncated": True},
        {"text": "snippet"},
    )
    emit(env, "json")
    capsys.readouterr()
    entry = finalize_call(trace, token, exit_code=0)

    assert entry is not None
    assert entry["dataset_id"] == ctx.dataset_id
    assert entry["session_id"] == "sess-metrics"
    assert entry["command"] == "docs read"
    assert entry["level"] == "warning"  # truncated=True promotes read to warning
    assert entry["rev"] == rev and entry["change_id"] == "chg-01"
    metrics = entry["metrics"]
    assert metrics["files_scanned"] >= 2
    assert metrics["hash_cache_hits"] >= 2
    assert metrics["index_reused"] is True
    assert metrics["bytes_out"] > 50
    assert metrics["truncated"] is True

    written = [
        json.loads(line)
        for line in (logs_dir() / f"{ctx.dataset_id}.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert len(written) == 1 and written[0]["call_id"] == entry["call_id"]
```

- [x] **Шаг 2: убедиться, что тест падает**

Run: `.venv/bin/pytest tests/unit/test_action_log_metrics.py -v`
Expected: `FAIL` (`ImportError: cannot import name 'begin_call'`).

- [x] **Шаг 3: подключить `CallTrace` и точки снятия метрик**

- В `src/todoc/adapters/filesystem/scanner.py`: добавить в `scan_dataset(..., stats_out: dict[str, int] | None = None)` инкремент счётчика `cache_hits` при срабатывании ветки `cached.get("mtime") == mtime and cached.get("size") == size and digest.startswith("sha256:")`, записывая `stats_out["hash_cache_hits"] = cache_hits` перед `return folders, files`.
- В `src/todoc/application/history.py`:
  - В `open_backend(root, dataset)`: вызывать `record_history_event(degraded=degraded)` перед возвратом `(backend, degraded)` (покрывает и `DatasetContext.history_recorder`, и `sync_files`).
  - В `record_write(...)`, `adopt(...)` и ветке записи журнала в `revert`: сохранять возвращённый `rev` и вызывать `record_history_event(rev=rev, change_id=change_id)` (пропуская фоновые события `kind == "external.change"`), чтобы `todoc sync --apply`, `history adopt`, `revert` и все команды на `HistoryRecorder` единообразно фиксировали `rev` и `change_id`.
- В `src/todoc/service.py`:
  - В `DatasetContext.__init__`: вызывать `record_dataset_opened(self.dataset_id, self.root, self.dataset.get("logging"))`.
  - В `DatasetContext.scan`: замерять `t0 = time.perf_counter()`, вызывать `scan_dataset(..., stats_out=stats)`, вызывать `record_scan_metrics((time.perf_counter() - t0) * 1000.0, len(files), stats.get("hash_cache_hits", 0))`.
  - В `DatasetContext.ensure_index`, `rebuild_index`, `read_index`: отмечать `record_index_usage(reused=True/False)` по факту попадания в опубликованный снимок или пересборки.
  - В `HistoryRecorder.record(...) -> str | None`: возвращать `rev = record_write(...)` (сам вызов `record_history_event` уже выполняется внутри `record_write`).
- В `src/todoc/output/envelope.py` (`emit`): вычислять `rendered = render(envelope, output)`, `write(rendered, out_path)` и вызывать `record_emitted_envelope(envelope.to_dict(), len(rendered.encode("utf-8")))` (где `truncated` извлекается из `data.meta.truncated` или `data.result.truncated`, а `executed` — из `data.get("executed", True)`).
- В `src/todoc/application/action_log.py`: реализовать `CallTrace`, `begin_call`, `finalize_call` (`call_id = f"call_{uuid.uuid4().hex[:8]}"`, `duration_ms = round((perf_counter() - trace.started_perf) * 1000.0, 2)`, сборка JSONL-записи `schema_version: 1`, проверка `should_emit_log` и вызов `write_log_entry`). Если во время `resolve_logging_config` в `finalize_call` возникает `TodocError` (например при фатальном сбое парсера до проверки опций), резолвить конфиг в защищённом `fail-open` режиме, тогда как штатная валидация CLI/ENV опций логгера выполняется внутри `DiscoverableGroup.invoke` / `UnifiedCommand.invoke`.

- [x] **Шаг 4: убедиться, что тесты проходят**

Run: `.venv/bin/pytest tests/unit/test_action_log_metrics.py tests/unit/test_history.py tests/unit/test_storage_contracts.py -v`
Expected: `PASS`.

- [x] **Шаг 5: коммит**

```bash
git add src/todoc/application/action_log.py src/todoc/adapters/filesystem/scanner.py src/todoc/application/history.py src/todoc/service.py src/todoc/output/envelope.py tests/unit/test_action_log_metrics.py
git commit -m "feat(action-log): wire CallTrace contextvars across scanner, history, service, and envelope"
```

---

### Задача 4: Сквозной перехват в `cli.py` и `capabilities.py` (глобальные флаги, `main()` = `notice`, прямой `cli()` = `off`)

**Файлы:**
- Modify: `src/todoc/output/capabilities.py:62-119`
- Modify: `src/todoc/cli.py:184-248` и `src/todoc/cli.py:4085-4123`
- Test: `tests/cli/test_cli_action_log_intercept.py`

**Интерфейсы:**
- Consumes: `LOG_LEVELS`, `begin_call`, `current_call`, `finalize_call`, `resolve_logging_config`, `update_call_options` из `todoc.application.action_log`.
- Produces:
  - Глобальные опции на корневой группе `cli`, `DiscoverableGroup` и всех листьях `UnifiedCommand`: `--log-level` (`type=str`, `metavar="off|error|warning|notice|all"` — валидируется через `resolve_logging_config` для единого кода `config.invalid_logging`), `--log-file`, `--log-stderr` (`is_flag=True`), `--session-id`.
  - Вспомогательный ранний разбор `_preparse_log_flags(argv: Sequence[str]) -> dict[str, Any]` в `cli.py`, чтобы даже синтаксическая ошибка Click (`todoc --log-stderr --bogus`) до входа в тело команды получала корректные `--log-level`, `--log-file`, `--log-stderr`, `--session-id`.

- [x] **Шаг 1: написать падающий тест в `tests/cli/test_cli_action_log_intercept.py`**

```python
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from click.testing import CliRunner

import todoc.cli as entry
from todoc.cli import cli


def test_main_defaults_to_notice_while_clirunner_defaults_to_off(
    root: Path, sample_md: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    xdg = tmp_path / "state"
    monkeypatch.setenv("XDG_STATE_HOME", str(xdg))

    # 1. Direct CliRunner without log flags leaves zero files in XDG_STATE_HOME
    res = CliRunner().invoke(cli, ["--root", str(root), "docs", "new", "--title", "PreviewDoc", "--preview"])
    assert res.exit_code == 0
    assert not xdg.exists()

    # 2. Direct CliRunner WITH explicit --log-level all (both root and trailing leaf positions) writes the trace
    res = CliRunner().invoke(cli, ["--root", str(root), "docs", "list", "--log-level", "all"])
    assert res.exit_code == 0
    log_files = list((xdg / "todoc" / "logs").glob("dataset-*.jsonl"))
    assert len(log_files) == 1
    first = json.loads(log_files[0].read_text(encoding="utf-8").splitlines()[0])
    assert first["command"] == "docs list" and first["level"] == "all" and first["exit_code"] == 0
    assert "--log-level" in first["argv"] and "docs" in first["argv"]

    # 2b. Invalid --log-level and --log-file inside DATA_ROOT return canonical codes + guidance
    bad_lvl = CliRunner().invoke(cli, ["--log-level", "bogus", "--root", str(root), "status"])
    assert getattr(bad_lvl.exception, "code", None) == "config.invalid_logging"
    bad_file = CliRunner().invoke(
        cli, ["init", "--root", str(tmp_path / "kb"), "--log-file", str(tmp_path / "kb" / "x.jsonl"), "--preview"]
    )
    assert getattr(bad_file.exception, "code", None) == "trace.log_inside_data_root"

    # 3. Real main() without flags defaults to notice: read-only call is NOT logged,
    #    but preview/mutation and errors ARE logged; stdout stays a pure JSON envelope.
    monkeypatch.setattr(sys, "argv", ["todoc", "--root", str(root), "status"])
    entry.main()
    assert json.loads(capsys.readouterr().out)["ok"] is True
    assert len(log_files[0].read_text(encoding="utf-8").splitlines()) == 1  # unchanged

    monkeypatch.setattr(
        sys, "argv",
        ["todoc", "--session-id", "sess-main", "--log-stderr", "--root", str(root),
         "docs", "new", "--title", "FromMain", "--preview"],
    )
    entry.main()
    captured = capsys.readouterr()
    assert json.loads(captured.out)["ok"] is True
    stderr_entry = json.loads(captured.err.strip())
    assert stderr_entry["level"] == "notice" and stderr_entry["session_id"] == "sess-main"
    assert len(log_files[0].read_text(encoding="utf-8").splitlines()) == 2

    # 4. Early usage error before --root goes to global.jsonl with exit_code == 2
    monkeypatch.setattr(sys, "argv", ["todoc", "--bogus-flag"])
    with pytest.raises(SystemExit) as exc:
        entry.main()
    assert exc.value.code == 2
    capsys.readouterr()
    global_entries = [
        json.loads(line)
        for line in (xdg / "todoc" / "logs" / "global.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert len(global_entries) == 1
    assert global_entries[0]["level"] == "error" and global_entries[0]["exit_code"] == 2
```

- [x] **Шаг 2: убедиться, что тест падает**

Run: `.venv/bin/pytest tests/cli/test_cli_action_log_intercept.py -v`
Expected: `FAIL` (`No such option: --log-level`).

- [x] **Шаг 3: реализовать глобальные опции и обёртку в `capabilities.py` и `cli.py`**

- В `src/todoc/output/capabilities.py`:
  - В `UnifiedCommand.__init__`: автоматически добавлять опции `--log-level` (`type=str`), `--log-file`, `--log-stderr` (`is_flag=True`), `--session-id` (если ещё не объявлены в `self.params`), чтобы все 50+ листовых команд принимали хвостовые флаги логирования без изменения сигнатур Python-колбэков.
  - В `UnifiedCommand.invoke`: извлекать `("log_level", "log_file", "log_stderr", "session_id")` через `ctx.params.pop(...)`, объединять с унаследованными `command_preferences(ctx)`, вызывать `update_call_options(command=command_name(ctx), ...)` и валидировать `resolve_logging_config(..., active_roots=...)` (собирая активные корни из `roots`/`root` параметра и `TODOC_ROOT`, чтобы даже команды без `DatasetContext` вроде `init` отклоняли `--log-file` внутри `DATA_ROOT` с кодом `trace.log_inside_data_root`, а невалидный `--log-level` отклонялся с кодом `config.invalid_logging` и `exc.cli_context = ctx`).
- В `src/todoc/cli.py`:
  - Расширить `DiscoverableGroup.__init__`, `DiscoverableGroup.invoke` и `@click.group(...) def cli(...)` опциями `--log-level` (`type=str`), `--log-file`, `--log-stderr` (`is_flag=True`), `--session-id`, провалидировав их через `resolve_logging_config` на входе группы.
  - Переопределить `DiscoverableGroup.main(self, args=None, ...)` для корневого вызова: если `current_call() is None` (т.е. вызван `CliRunner().invoke(cli, args)` мимо `main()`), захватывать полный нетронутый список `raw_argv = list(sys.argv[1:] if args is None else args)` до разбора `parse_args`, запускать `begin_call(raw_argv, default_level="off", **_preparse_log_flags(raw_argv))` и в `finally` вызывать `finalize_call(trace, token, exit_code=...)` (при `default_level="off"` и отсутствии явных настроек `finalize_call` не создаёт ни одного файла в `XDG_STATE_HOME`).
  - В `main()`: вызывать `_preparse_log_flags(sys.argv[1:])`, стартовать `begin_call(sys.argv[1:], default_level="notice", ...)`, отслеживать `exit_code` при `SystemExit` / `TodocError` / `ClickException` и гарантированно вызывать `finalize_call(trace, token, exit_code=exit_code)` в `finally`.

- [x] **Шаг 4: убедиться, что тесты проходят**

Run: `.venv/bin/pytest tests/cli/test_cli_action_log_intercept.py tests/cli/test_cli_contract.py tests/cli/test_unified_e2e.py -v`
Expected: `PASS`.

- [x] **Шаг 5: коммит**

```bash
git add src/todoc/cli.py src/todoc/output/capabilities.py tests/cli/test_cli_action_log_intercept.py
git commit -m "feat(cli): intercept all CLI invocations with notice default in main() and global log flags"
```

---

### Задача 5: Группа команд `todoc trace` (`tail`, `stats`, `clear`)

**Файлы:**
- Modify: `src/todoc/application/action_log.py`
- Modify: `src/todoc/cli.py` (добавление группы `@cli.group("trace", cls=DiscoverableGroup)` рядом со `state`)
- Modify: `tests/cli/test_cli_contract.py` и `tests/cli/test_unified_lists.py`
- Test: `tests/cli/test_cli_trace.py`

**Интерфейсы:**
- Consumes: `log_file_for`, `LEVEL_ORDER`, `suppress_current_file_log`, `selection_key`, `selected_fields`, `_emit_flat_page`, `_emit_command_result`, `_check_action_flags`, `split_values`.
- Produces:
  - `TRACE_ENTRY_FIELDS: tuple[str, ...] = ("ts", "call_id", "session_id", "level", "dataset_id", "command", "ok", "exit_code", "duration_ms", "rev", "change_id", "argv", "metrics", "diagnostics", "input_files")`
  - `parse_trace_bound(raw: str, *, is_upper: bool) -> datetime`
  - `read_trace_entries(log_path: Path, *, level: str | None = None, commands: Sequence[str] = (), sessions: Sequence[str] = (), since: str | None = None, until: str | None = None) -> tuple[list[dict[str, Any]], int]`
  - `summarize_trace(entries: Sequence[dict[str, Any]], *, top_n: int = 10, corrupted_lines: int = 0) -> dict[str, Any]`
  - `plan_trace_clear(log_path: Path) -> dict[str, Any]`
  - `apply_trace_clear(log_path: Path) -> dict[str, Any]`
  - CLI-команды: `todoc trace`, `todoc trace tail`, `todoc trace stats`, `todoc trace clear`.

- [x] **Шаг 1: написать падающий тест в `tests/cli/test_cli_trace.py`**

```python
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

import todoc.cli as entry


def _invoke_main(monkeypatch: pytest.MonkeyPatch, capsys, argv: list[str]) -> tuple[int, dict]:
    monkeypatch.setattr(sys, "argv", ["todoc", *argv])
    code = 0
    try:
        entry.main()
    except SystemExit as exc:
        code = int(exc.code or 0)
    out = capsys.readouterr().out
    return code, json.loads(out)


def test_trace_tail_stats_and_clear_end_to_end(
    root: Path, sample_md: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))

    # Populate trace across two sessions: read (all), truncated read (warning), error, and sync (notice)
    _invoke_main(monkeypatch, capsys, [
        "--log-level", "all", "--session-id", "s-alpha", "--root", str(root),
        "docs", "search", "--query", "refresh",
    ])
    _invoke_main(monkeypatch, capsys, [
        "--log-level", "all", "--session-id", "s-alpha", "--root", str(root),
        "docs", "read", "--id", "doc:notes/design.md", "--section", "Decision", "--budget", "12",
    ])
    code, _ = _invoke_main(monkeypatch, capsys, [
        "--session-id", "s-beta", "--root", str(root),
        "docs", "read", "--id", "doc:missing",
    ])
    assert code == 3

    # 1. trace tail with filters
    code, tail_all = _invoke_main(monkeypatch, capsys, ["--root", str(root), "trace", "tail", "--limit", "10"])
    assert code == 0 and tail_all["data"]["meta"]["total"] == 3

    code, tail_warn = _invoke_main(monkeypatch, capsys, [
        "--root", str(root), "trace", "tail", "--level", "warning", "--fields", "call_id,level,command,session_id",
    ])
    assert code == 0 and tail_warn["data"]["meta"]["total"] == 2
    assert {item["level"] for item in tail_warn["data"]["result"]["items"]} == {"error", "warning"}

    code, tail_sess = _invoke_main(monkeypatch, capsys, [
        "--root", str(root), "trace", "tail", "--session", "s-alpha", "--command", "docs search",
    ])
    assert code == 0 and tail_sess["data"]["meta"]["total"] == 1

    # 1b. Cursor pagination stays valid even under --log-level all (observer non-interference)
    code, page1 = _invoke_main(monkeypatch, capsys, [
        "--log-level", "all", "--root", str(root), "trace", "tail", "--limit", "1",
    ])
    assert code == 0 and page1["data"]["meta"]["next_cursor"]
    code, page2 = _invoke_main(monkeypatch, capsys, [
        "--log-level", "all", "--root", str(root), "trace", "tail", "--limit", "1",
        "--cursor", page1["data"]["meta"]["next_cursor"],
    ])
    assert code == 0 and page2["data"]["result"]["items"][0]["call_id"] != page1["data"]["result"]["items"][0]["call_id"]

    # 1c. Date-only --since/--until include today's sub-second UTC entries; bad --since -> trace.invalid_filter
    today = page1["data"]["result"]["items"][0]["ts"][:10]
    code, by_day = _invoke_main(monkeypatch, capsys, [
        "--root", str(root), "trace", "tail", "--since", today, "--until", today,
    ])
    assert code == 0 and by_day["data"]["meta"]["total"] == 3
    bad_code, bad_since = _invoke_main(monkeypatch, capsys, [
        "--root", str(root), "trace", "tail", "--since", "not-a-date",
    ])
    assert bad_code == 3 and bad_since["diagnostics"][0]["code"] == "trace.invalid_filter"

    # 2. trace stats aggregates sessions, errors, and truncated calls
    code, stats = _invoke_main(monkeypatch, capsys, ["--root", str(root), "trace", "stats"])
    res = stats["data"]["result"]
    assert code == 0
    assert res["calls_total"] == 4  # 3 initial calls + 1 failed trace tail (error); successful tail/stats suppressed
    assert res["errors_count"] == 2 and res["truncated_count"] == 1
    assert {s["session_id"]: s["calls"] for s in res["sessions"] if s["session_id"]} == {"s-alpha": 2, "s-beta": 1}
    assert res["top_error_codes"][0]["code"] in {"docs.not_found", "trace.invalid_filter"}

    # 3. trace clear is review-first and suppresses self-logging on --apply
    code, preview = _invoke_main(monkeypatch, capsys, ["--root", str(root), "trace", "clear", "--preview"])
    assert code == 0 and preview["data"]["result"]["applied"] is False
    plan_hash = preview["data"]["result"]["plan_hash"]

    code, cleared = _invoke_main(monkeypatch, capsys, [
        "--log-level", "all", "--root", str(root), "trace", "clear", "--apply", "--if-plan-hash", plan_hash,
    ])
    assert code == 0 and cleared["data"]["result"]["applied"] is True and cleared["data"]["result"]["files_removed"] >= 1

    code, after_clear = _invoke_main(monkeypatch, capsys, ["--root", str(root), "trace", "tail"])
    assert code == 0 and after_clear["data"]["meta"]["total"] == 0
```

- [x] **Шаг 2: убедиться, что тест падает**

Run: `.venv/bin/pytest tests/cli/test_cli_trace.py -v`
Expected: `FAIL` (`No such command 'trace'`).

- [x] **Шаг 3: реализовать `read_trace_entries`, `summarize_trace`, `plan/apply_trace_clear` и CLI-группу `trace`**

- В `src/todoc/application/action_log.py`:
  - `parse_trace_bound(raw, *, is_upper)`: разбирает ISO-8601 дату (`YYYY-MM-DD` → `00:00:00+00:00` при `is_upper=False` и `23:59:59.999999+00:00` при `is_upper=True`) или момент с часовым поясом и долями секунды через `datetime.fromisoformat`, нормализуя к `timezone.utc`; при невалидной строке бросает `ValidationError(..., "trace.invalid_filter")`.
  - `read_trace_entries(...)`: находит все существующие ротированные файлы по числовому суффиксу `log_path.parent.glob(f"{log_path.name}.*")` (`suffix.isdigit() and int(suffix) >= 1`), сортируя их от старых к новым + `log_path`, построчно парсит JSON (битые строки увеличивают `corrupted_lines`, не роняя чтение), валидирует `--since`/`--until` через `parse_trace_bound` (`ValidationError(..., "trace.invalid_filter")` при `since_dt > until_dt`), фильтрует по `level` (`LEVEL_ORDER[entry["level"]] <= LEVEL_ORDER[level]`), `commands` и `sessions`, разворачивает список от новых к старым (`list(reversed(matched))`).
  - `summarize_trace(...)`: считает `calls_total`, `corrupted_lines`, `by_level`, `errors_count`, `truncated_count`, `index_reused_count`, `index_rebuilt_count`, `bytes_out_total`, `duration_ms_total`, `duration_ms_max`, `top_commands_by_count`, `top_commands_by_duration`, `top_error_codes`, `sessions` (отсортировано детерминированно).
  - `plan_trace_clear(log_path)` / `apply_trace_clear(log_path)`: собирает существующие файлы `[log_path, *numeric_backups]`, их относительные имена и суммарный `bytes_total`; при `apply` удаляет их (`unlink(missing_ok=True)`).
- В `src/todoc/cli.py`:
  - Зарегистрировать `@cli.group("trace", cls=DiscoverableGroup)` и листовые команды `tail`, `stats`, `clear` (`cls=UnifiedCommand`), поддерживающие либо `--root` (по умолчанию), либо `--global` (чтение/очистка `global.jsonl` без датасета; одновременная передача `--root` и `--global` даёт `ValidationError(..., "trace.invalid_filter")`).
  - В `trace tail` использовать `_emit_flat_page` со структурным полем `("call_id",)` и поддержкой `--fields-help` (`--fields`, `--exclude-fields`, `--limit`, `--cursor`, `--view`, `--output`).
  - Принцип невмешательства наблюдателя: в конце успешного выполнения `trace tail`, `trace stats` и `trace clear --apply` (после всех проверок фильтров и хеша плана) вызывать `suppress_current_file_log()`, чтобы чтение и очистка лога не дописывали собственный успешный вызов в читаемый/удаляемый `.jsonl` и не сбивали snapshot-курсор пагинации `paging.py` (при этом ошибочные вызовы `trace` с `exit_code != 0` падают раньше и штатно пишутся как `error`, а `--log-stderr` остаётся рабочим).
- В `tests/cli/test_cli_contract.py` и `tests/cli/test_unified_lists.py`: добавить `("trace", "clear")` в списки review-first команд (`test_actions_reject_conflicting_modes_before_opening_a_dataset`, `test_stale_plan_hashes_never_write`) и `("trace", "tail")` в параметризацию плоских списков `test_unified_lists.py`.

- [x] **Шаг 4: убедиться, что тесты и контрактные проверки всех листовых команд проходят**

Run: `.venv/bin/pytest tests/cli/test_cli_trace.py tests/cli/test_cli_contract.py tests/cli/test_unified_lists.py -v`
Expected: `PASS`.

- [x] **Шаг 5: коммит**

```bash
git add src/todoc/application/action_log.py src/todoc/cli.py tests/cli/test_cli_trace.py tests/cli/test_cli_contract.py tests/cli/test_unified_lists.py
git commit -m "feat(trace): add todoc trace tail, stats, and review-first clear commands"
```

---

### Задача 6: Синхронизация документации, диспетчер-скила, счётчиков `README.md`/`HOME.md` и финальные гейты (`100%` coverage + бенчмарк `30/30`)

**Файлы:**
- Modify: `README.md`
- Modify: `AGENTS.md`
- Modify: `SKILL.md`
- Modify: `src/todoc/data/agent-skill/todoc/SKILL.md`
- Modify: `demo/skill/SKILL.md`
- Modify: `demo/notes/agent-contract.md`
- Modify: `docs/state/03-cli-reference.md` и `demo/references/state/03-cli-reference.md`
- Modify: `demo/HOME.md`
- Test: `tests/unit/test_release_contracts.py`

**Интерфейсы:**
- Consumes: публичное дерево команд `command_inventory(cli)`, `todoc skills attach --apply`, `todoc sync --apply --root demo`, `tools/linkcheck.py`, `bench/run_benchmark.py`.
- Produces: обновлённые справочники, смонтированный диспетчер `.kilo/skills/todoc/SKILL.md`, `100%` branch coverage и `0` диагностик на `demo/`.

- [x] **Шаг 1: обновить документацию, скилы и фактические счётчики**

- Описать глобальные флаги `--log-level`, `--log-file`, `--log-stderr`, `--session-id`, переменную `TODOC_SESSION_ID`, ключ стейта `log.level` и команды `todoc trace tail | stats | clear` в `docs/state/03-cli-reference.md`, `demo/references/state/03-cli-reference.md`, `demo/notes/agent-contract.md`, `AGENTS.md`, `SKILL.md`, `src/todoc/data/agent-skill/todoc/SKILL.md`, `demo/skill/SKILL.md`.
- Выполнить `todoc sync --apply --root demo` для всех изменённых файлов внутри `demo/` (`notes/agent-contract.md`, `references/state/03-cli-reference.md`, `skill/SKILL.md`, `HOME.md`) и обновить смонтированный диспетчер `todoc skills attach --apply --to .kilo/skills --root demo`.
- Сверить точные числа листовых/верхнеуровневых команд и групп (`command_inventory(cli)`), тестов, инструкций/ветвей покрытия и документов демо-датасета, обновив таблицу в `README.md`.

- [x] **Шаг 2: прогнать полный набор гейтов качества**

Run:
```bash
.venv/bin/python -m coverage run --branch --source=src/todoc -m pytest -q
.venv/bin/python -m coverage report -m --fail-under=100
.venv/bin/todoc check-config --root demo
.venv/bin/todoc validate --root demo --all
.venv/bin/todoc stale --root demo --path plan/action-logging-implementation.md
.venv/bin/python tools/linkcheck.py
.venv/bin/python bench/run_benchmark.py
```
Expected:
- `pytest`: все тесты `passed`, `0 failed`;
- `coverage report --fail-under=100`: `TOTAL ... 100%` (`0` пропущенных строк и ветвей);
- `check-config` и `validate --all`: `ok: true`, `diagnostic_count: 0`;
- `stale --path plan/action-logging-implementation.md`: `stale: 0`;
- `linkcheck.py`: пустой вывод (`0` битых ссылок), exit `0`;
- `run_benchmark.py`: `30.0 / 30`.

- [x] **Шаг 3: коммит**

```bash
git add README.md AGENTS.md SKILL.md .kilo/skills/todoc/SKILL.md src/todoc/data/agent-skill/todoc/SKILL.md docs/state/03-cli-reference.md demo/
git commit -m "docs(trace): document operational logging, todoc trace CLI, and sync dataset counters"
```

## 6. Definition of Done

- [x] Реализован модуль `src/todoc/application/action_log.py` без импорта `click` и без внешних зависимостей сверх `pyproject.toml`.
- [x] Поддержаны все 5 уровней (`off`, `error`, `warning`, `notice`, `all`) и все 5 ступеней приоритета (`CLI → ENV → state.json:log.level → dataset.json:logging → default`), где дефолт в `main()` равен `notice`, а в прямом `cli()` без флагов — `off`.
- [x] Поддержана сквозная корреляция сессий (`TODOC_SESSION_ID` / `--session-id`) с записью `session_id` в JSONL и фильтрацией/агрегацией в `todoc trace tail` и `todoc trace stats`.
- [x] Гарантированы чистота `DATA_ROOT` (запрет `--log-file` внутри корня с кодом `trace.log_inside_data_root`), чистота `stdout` (`--log-stderr` пишет только в `stderr`) и `fail-open` на read-only ФС.
- [x] Реализованы команды `todoc trace tail`, `todoc trace stats`, `todoc trace clear` (review-first + подавление самозаписи при `--apply`), покрытые unit-, CLI- и subprocess-тестами.
- [x] Зарегистрированы коды `guidance` (`config.invalid_logging`, `trace.log_inside_data_root`, `trace.invalid_filter`) в `src/todoc/data/guidance/ru.json`.
- [x] Гейт покрытия `coverage report --fail-under=100` (`--branch`) даёт `100%`, `todoc validate --root demo --all` = `0` диагностик, `tools/linkcheck.py` = `0` битых ссылок, `bench/run_benchmark.py` = `30.0/30`.
- [x] Статус `done` на плане и идее выставляется только отдельным переходом по явному подтверждению пользователя (правило `todoc-transitions`).

## 7. Риски и митигации

| Риск | Вероятность | Влияние | Митигация | Владелец |
|---|---|---|---|---|
| Дефолтный уровень `notice` создаёт файлы в `XDG_STATE_HOME` во время старых контрактных `CliRunner`-тестов (`test_cli_contract.py:206`) или загрязняет домашний каталог разработчика при `entry.main()`. | В | В | Разделение дефолта по точке входа (`notice` только в `main()`, `off` при прямом `cli()` без флагов) + autouse-фикстура `_isolate_xdg_state_home` на `tmp_path_factory` в `tests/conftest.py`. | Исполнитель Задач 2, 4 |
| Незакрытый файловый дескриптор `RotatingFileHandler` блокирует удаление или ротацию `.jsonl` на Windows/WSL. | С | В | Создание `RotatingFileHandler(..., delay=True)` только на момент записи одной строки с гарантированным `handler.close()` в блоке `finally`. | Исполнитель Задачи 2 |
| Вызов `todoc trace clear --apply` или пагинированное чтение `todoc trace tail --limit N` само дописывает запись в активный `.jsonl`, воссоздавая удалённый файл или ломая snapshot-курсор `cursor.invalid` на второй странице. | В | В | Вызов `suppress_current_file_log()` в конце успешных `trace tail`, `trace stats` и `trace clear --apply` (невмешательство наблюдателя); проверка пагинации `--cursor` при `--log-level all` и `total == 0` после `clear --apply` в `test_cli_trace.py`. | Исполнитель Задачи 5 |
| Передача секретов или гигабайтного патча в `--patch-file`/`--input-file`/`--filter-file` раздувает операционный лог. | С | В | `sanitize_argv` усекает все аргументы до `256` символов, никогда не читает текст входного файла в лог (только размер и `sha256`), а `diagnostics` ограничиваются 20 записями. | Исполнитель Задачи 2 |
| Недоступный для записи `~/.local/state` в изолированной песочнице ломает read-only команды CLI. | С | В | Полный перехват `OSError` вокруг `mkdir`, ротации и записи в `write_log_entry` (`fail-open`); проверка тестом с `chmod(0o555)`. | Исполнитель Задачи 2 |

## 8. Прогресс и отклонения

- `2026-11-28`: план создан из идеи `doc:ideas/action-logging.md`; оба открытых вопроса идеи закрыты решением пользователя (дефолт `notice` в `main()` при сохранении `off` для прямых вызовов `cli()` в `CliRunner`; включение `TODOC_SESSION_ID` / `--session-id` и фильтра `--session` сразу в v1).
- `2026-11-28` (предреализационный аудит кода и контрактов): устранены 6 блокеров и 5 замечаний до старта Задачи 1 — (1) добавлена правка `tests/unit/test_state.py:53` для белого списка `ALLOWED_KEYS_V1`; (2) несуществующий `temporal.parse_instant` заменён точным `parse_trace_bound(raw, is_upper)` с сохранением долей секунды и поддержкой дат `YYYY-MM-DD` в `--until`; (3) хук `rev`/`change_id`/`degraded` перенесён в `src/todoc/application/history.py` (`open_backend`, `record_write`, `adopt`, `revert`), чтобы `todoc sync --apply` тоже получал `rev`; (4) закреплено подавление самозаписи успешных `trace tail`/`stats`/`clear --apply` для сохранности snapshot-курсора `paging.py`; (5) `--log-level` переведён с `click.Choice` (`usage.error`) на единую валидацию `config.invalid_logging` с `guidance`, а перехват `CliRunner` перенесён в `DiscoverableGroup.main()` + `UnifiedCommand.__init__` (поддержка хвостовых флагов на всех листьях и ранний запрет `DATA_ROOT` даже на `init`); (6) в классификатор и санитайзер добавлены `records edit`, `executed: false` и `--filter-file`, синхронизирована файловая карта раздела 4 и контрактные сьюты `test_cli_contract.py` / `test_unified_lists.py`. Задачи 1–6 полностью готовы к исполнению.
- `2026-11-28` (исполнение Задач 1–6 по TDD): реализованы `src/todoc/application/action_log.py`, интеграция `CallTrace` в `scanner.py`/`history.py`/`service.py`/`output/envelope.py`, сквозной перехват `cli.py` + `output/capabilities.py` и группа команд `todoc trace` (`tail`, `stats`, `clear`). Три технических уточнения по ходу реализации: (а) ротация в `write_log_entry` выполнена через `_SilentRotatingFileHandler` с явным `shouldRollover`/`doRollover` под `try ... except OSError`, так как стандартный `logging.FileHandler.emit()` перехватывает `OSError` через `handleError()` и печатает traceback в `stderr`; (б) фоновый `_append_observed` (`external.change`) исключён из записи `rev` в `CallTrace`, чтобы read-only команды не получали посторонний `rev`; (в) подавление самозаписи распространено и на `trace clear --preview`, чтобы предпросмотр не менял размер активного `.jsonl` и не сбивал собственный `plan_hash` перед `--apply`. Итог верификации: `70` листовых команд (`30` верхнего уровня, `11` групп), `1851` тест, покрытие `100%` (`9660` инструкций, `3586` ветвей, `0` пропусков), `0` диагностик `validate --all`, `0` битых ссылок, бенчмарк `30/30` критериев `pass` (`29.9 / 30`). Переведён в терминальный статус `done` вместе с `doc:ideas/action-logging.md` по команде пользователя.
