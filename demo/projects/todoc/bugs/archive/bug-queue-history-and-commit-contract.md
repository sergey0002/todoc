---
id: "doc:projects/todoc/bugs/archive/bug-queue-history-and-commit-contract.md"
title: "Общий commit и queue history спланированы без достаточного API контракта"
doc_type: bug_report
lang: ru
created: 2026-11-28
updated: 2026-12-09
status: fixed
severity: docs
agent_impact: friction
tags: [bug, queue, plan, audit]
related: ["[[agent-flow-queue-implementation]]", "[[agent-flow-queue]]"]
legacy_id: "BUG-079"
---

# Общий commit и queue history спланированы без достаточного API контракта

## Сводка

Предложенная новая signature commit_sources принимает metadata, но действующий exact record_event её не принимает; wrapper move и lock order не определены. Это дефект плана, не заявление о баге ещё не существующего runtime очередей.

## Шаги воспроизведения

1. `.venv/bin/todoc docs read --root demo --id doc:plan/agent-flow-queue-implementation.md --fields text --budget 100000` — в доаудитной редакции найти описанные ниже требования.
2. Сопоставить §4 с API текущих source-файлов и последовательностью T1–T12. Для истории: `.venv/bin/python -c "import inspect; from todoc.application.history import record_event; print(inspect.signature(record_event))"`.
3. Попытаться построить перечисленные ниже acceptance-сценарии без выбора недостающих правил: редакция до аудита оставляет неоднозначность, поэтому разные исполнители получают разное поведение.

## Ожидаемое поведение

План до кода задаёт однозначный контракт, совпадающий с пользовательским требованием и реальными точками интеграции. Дефект закреплён regression-тестами, а не снят одной отметкой «аудит пройден».

## Фактическое поведение

Предложенная новая signature commit_sources принимает metadata, но действующий exact record_event её не принимает; wrapper move и lock order не определены.

## Доказательства

Проверка inspect.signature(record_event) не содержит metadata. history.py:_record_event_locked формирует фиксированный event с actor=cli. move.py:commit_files обрабатывает CAS/write/event/rollback/index и испускает move.*; перенос этого кода без wrapper сохранения кодов ломает существующий контракт.

Цитаты относятся к редакции до аудита 2026-11-28; после исправления текста плана не трактовать их как текущие обещания. Снимок был снят через CLI, не по памяти переписки.

## Воздействие

Исполнителю пришлось бы принимать проектное решение во время кодирования или повторно спрашивать пользователя. Влияние friction: чтение неоднозначного плана и повторный аудит вместо прямого исполнения. Новых runtime-падений этим репортом не утверждается.

## Предложение по исправлению

Аддитивная metadata exact event writer без изменения legacy readers; общий commit/publish split, fixed lock order, сохранение move codes/classes и вызовов тестовой fault injection. Source snapshots и recovery flags обязательны.

Проверки при реализации: `test_queue_metadata_roundtrip; test_move_error_contract_unchanged; test_commit_lock_order; test_queue_postcommit_failure_and_replay; test_control_install_reloads_context`. Задачи исправленного плана: 2,8–9.

## Заметки

- Поиск перед созданием 2026-11-28: `docs search --type bug_report --query очередь` и `--query work_queue`, затем полный CLI inventory 75 существующих репортов. Совпадений по корневой причине и компоненту не найдено.
- 2026-11-28: найдено при аудите плана, статус open сохранён. Исправление спецификации не является реализацией и не закрывает regression-обязательства.

- При исполнении T2 обнаружено дополнительное расхождение контракта: §4.8 плана переставлял exit access/conflict/validation. Канон src/todoc/errors.py: validation=3, access=4, conflict=5, usage=2, incomplete=6. Исправлено в плане без изменения действующего CLI API; коды очередей будут использовать существующие классы ошибок.
- 2026-11-29, финальный аудит T12 плана очереди (ветка `arena/a2e79220-todoc`, `3ca3a88`,
  в `master` ещё не слито): runtime-обязательства реализованы в задачах T2, T8, T9; все
  5 тестов из «Предложения» существуют и проходят:
  `tests/unit/test_source_commit.py::test_queue_metadata_roundtrip`; `tests/unit/test_source_commit.py::test_move_error_contract_unchanged`; `tests/unit/test_source_commit.py::test_commit_lock_order`; `tests/unit/test_queue_write.py::test_queue_postcommit_failure_and_replay`; `tests/unit/test_queue_assets.py::test_control_install_reloads_context`. Сквозная проверка: `tests/integration/test_queue_lifecycle.py::test_queue_index_failure_replay`. Проба `tools/bug_acceptance.py --only bug-queue-history-and-commit-contract` → `fixed`
  (5/5, pytest exit 0); полный прогон — 2713 passed, покрытие 100% строк и ветвей.
  Статус `open` сохранён: `fixed` — только после явного подтверждения пользователя.
- 2026-11-29: после слияния в `master` (PR #119, `2877fc1`) проба `bug_acceptance.py --only bug-queue-history-and-commit-contract` → `fixed`; статус `fixed` установлен по явному подтверждению пользователя («Да, закрыть всё»).
