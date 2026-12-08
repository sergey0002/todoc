---
created: 2026-11-24
updated: 2026-12-08
id: doc:state-testing
title: "Состояние: тесты и качество"
doc_type: state_doc
status: active
lang: ru
repo_source: "docs/state/10-testing-and-quality.md"
tags: [state, as-is, состояние, качество]
---

# 10. Тестирование и приёмка

**Текущее состояние (ветка очередей T1–T12, 2026-11-29):**
**2713 тестов**, покрытие **100 %** строк и ветвей (14505 stmts / 5446 branches),
`validate --root demo --all` — 0 диагностик, `linkcheck` — 1729 ссылок / 0 broken,
`render_cli_reference --check` и `refresh_demo_state --check` — ok (оба инструмента удалены 2026-12-06 по Р2 плана документации кода; их место занял `gen_code_docs.py all --check`).
Прежний срез (merge PR #102/#103: 2369 тестов, 12346 stmts / 4626 branches) — в
[базовом результате рефакторинга](../archive/refactoring-cli/baseline-results.md).

На объединённом дереве `2c0085a` прошли 1699 тестов. Покрытие составило 8724 строки и 3242 ветви без пропусков. Проверка выполнена в WSL на Python 3.14.4. Обзор команд и токенизация проверены отдельными сценариями. [Выпуск и приёмка](../reports/unified-cli-release.md)

Набор включает проверки read-only preview, полного read-set, URI-encoding, неподтверждённых span, метаданных, stale/ack, отказов записи/истории/индекса/rollback, безопасного whole-event revert и операционного JSONL-лога `action_log`/`trace`. Полевой сценарий на копии demo сравнивает byte-manifest до move и после revert.


При интеграции очередей T1–T4 с актуальным master (2026-11-28): **2113 теста**, полный branch coverage **11331 statements / 4348 branches / 100%**. Сохранены .todocignore, state/archive taxonomy, совместимый docs move и операционная трассировка CLI; добавлен регрессионный тест привязки queue installer preview к ignore rules. Тогда очереди ещё не были приняты целиком; T5–T12 (переходы, CLI, скил, сквозные тесты, финальный аудит) выполнены позже.

## Проверки перед коммитом

```bash
PYTHONPATH=src .venv/bin/python -m coverage run --branch --source=src/todoc -m pytest -q
.venv/bin/python -m coverage report --fail-under=100
PYTHONPATH=src .venv/bin/python -m todoc --root demo validate --all
PYTHONPATH=src:packages/skill-manager/src:packages/session-mining/src .venv/bin/python tools/gen_code_docs.py all --check
PYTHONPATH=src:packages/skill-manager/src:packages/session-mining/src .venv/bin/python tools/gen_code_docs.py counters --check
.venv/bin/python tools/linkcheck.py
git diff --check
```

Для изменённых исходников обязателен полный pytest с покрытием 100% строк и ветвей. Валидация демо должна вернуть ноль диагностик. В выводе linkcheck нужна строка `broken 0`. Актуальность генерируемого справочника и записей фактов кода проверяет `all --check`, блоков счётчиков в `HOME.md` и `README.md` — `counters --check` (при расхождении запустить без `--check`).

## Что проверяют тесты

- `tests/cli/test_cli_contract.py` — дерево Click, конверт и справка, ошибки и форматы.
- `test_unified_docs.py`, `test_unified_lists.py`, `test_unified_relations.py`, `test_unified_e2e.py`, `test_cli_action_log_intercept.py` и `test_cli_trace.py` в `tests/cli/` — метаданные, страницы, чтение, фильтрация, связи, preview, история и операционный лог `trace`.
- `tests/unit/test_storage_contracts.py` и `tests/unit/test_action_log_*.py` — встроенные и in-memory реализации, ротация и `fail-open` операционного журнала, отказ записи и чтения, смена источника и конкурентная публикация.
- `tests/integration/test_queue_lifecycle.py` — сквозной жизненный цикл очереди: каждый шаг `test_queue_lifecycle_new_session` идёт отдельным процессом `python -m todoc` без общего состояния (install → create без flow → ошибка от CLI → обработчик → явный retry → вопрос и выбор ветки → append `repeat_of` → подтверждённое закрытие) с проверкой actors, времени, ревизий, событий, квитанций и ограниченного вывода; отдельно `based_on`-дрейф, обязательная непроверенная conformance, отмена с поздним отчётом, объяснение пустого `next`, read-through task и replay после отказа индекса.
- `tests/cli/test_cli_queues.py`, `tests/unit/test_queue_*.py` — контракт команд `queues`, guard generic-записи, модель, переходы, привязки и fault matrix записи.
- Сценарии используют изолированные каталоги. Бенчмарк копирует демо перед проверками.

[Воспроизводимый бенчмарк](../audits/benchmark.md) · [Точный синтаксис команд](../references/cli/README.md)
