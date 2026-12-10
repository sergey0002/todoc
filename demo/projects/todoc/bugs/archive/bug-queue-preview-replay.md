---
id: "doc:projects/todoc/bugs/archive/bug-queue-preview-replay.md"
title: "Preview и replay очереди имеют противоречивые предусловия"
doc_type: bug_report
lang: ru
created: 2026-11-28
updated: 2026-12-09
status: fixed
severity: docs
agent_impact: friction
tags: [bug, queue, plan, audit]
related: ["[[agent-flow-queue-implementation]]", "[[agent-flow-queue]]"]
legacy_id: "BUG-077"
---

# Preview и replay очереди имеют противоречивые предусловия

## Сводка

План требует обязательный hash на apply и одновременно replay до устаревших предусловий, но не задаёт проверяемую форму этого исключения и байтовый результат preview. Это дефект плана, не заявление о баге ещё не существующего runtime очередей.

## Шаги воспроизведения

1. `.venv/bin/todoc docs read --root demo --id doc:plan/agent-flow-queue-implementation.md --fields text --budget 100000` — в доаудитной редакции найти описанные ниже требования.
2. Сопоставить §4 с API текущих source-файлов и последовательностью T1–T12. Для истории: `.venv/bin/python -c "import inspect; from todoc.application.history import record_event; print(inspect.signature(record_event))"`.
3. Попытаться построить перечисленные ниже acceptance-сценарии без выбора недостающих правил: редакция до аудита оставляет неоднозначность, поэтому разные исполнители получают разное поведение.

## Ожидаемое поведение

План до кода задаёт однозначный контракт, совпадающий с пользовательским требованием и реальными точками интеграции. Дефект закреплён regression-тестами, а не снят одной отметкой «аудит пройден».

## Фактическое поведение

План требует обязательный hash на apply и одновременно replay до устаревших предусловий, но не задаёт проверяемую форму этого исключения и байтовый результат preview.

## Доказательства

§4.4 предыдущей редакции определял semantic_after с placeholders, но не их адреса. §4.6 требовал if-plan-hash для всех apply; T9: «Replay не требует переприменения старого hash». Receipts по записи не должны зависеть от журналов, которые могут обслуживаться отдельно.

Цитаты относятся к редакции до аудита 2026-11-28; после исправления текста плана не трактовать их как текущие обещания. Снимок был снят через CLI, не по памяти переписки.

## Воздействие

Исполнителю пришлось бы принимать проектное решение во время кодирования или повторно спрашивать пользователя. Влияние friction: чтение неоднозначного плана и повторный аудит вместо прямого исполнения. Новых runtime-падений этим репортом не утверждается.

## Предложение по исправлению

Отделить transport flags от canonical request, определить защищённые apply-time JSON Pointers, receipt result/plan_hash и exact replay; тот же payload+original hash без новых событий, другой payload/key конфликт. Зафиксировать effect_state и предел гарантии external effects.

Проверки при реализации: `test_replay_uses_original_hash; test_changed_payload_conflicts_before_replay; test_apply_clock_only_allowed_pointers; test_history_gc_does_not_repeat_operation`. Задачи исправленного плана: 7–8.

## Заметки

- Поиск перед созданием 2026-11-28: `docs search --type bug_report --query очередь` и `--query work_queue`, затем полный CLI inventory 75 существующих репортов. Совпадений по корневой причине и компоненту не найдено.
- 2026-11-28: найдено при аудите плана, статус open сохранён. Исправление спецификации не является реализацией и не закрывает regression-обязательства.
- 2026-11-29, финальный аудит T12 плана очереди (ветка `arena/a2e79220-todoc`, `3ca3a88`,
  в `master` ещё не слито): runtime-обязательства реализованы в задачах T7, T8; все
  4 теста из «Предложения» существуют и проходят:
  `tests/unit/test_queue_write.py::test_replay_uses_original_hash`; `tests/unit/test_queue_write.py::test_changed_payload_conflicts_before_replay`; `tests/unit/test_queue_write.py::test_apply_clock_only_allowed_pointers`; `tests/unit/test_queue_write.py::test_history_gc_does_not_repeat_operation`. Сквозная проверка: `tests/integration/test_queue_lifecycle.py::test_queue_index_failure_replay` (тот же argv после отказа индекса → replay). Проба `tools/bug_acceptance.py --only bug-queue-preview-replay` → `fixed`
  (4/4, pytest exit 0); полный прогон — 2713 passed, покрытие 100% строк и ветвей.
  Статус `open` сохранён: `fixed` — только после явного подтверждения пользователя.
- 2026-11-29: после слияния в `master` (PR #119, `2877fc1`) проба `bug_acceptance.py --only bug-queue-preview-replay` → `fixed`; статус `fixed` установлен по явному подтверждению пользователя («Да, закрыть всё»).
