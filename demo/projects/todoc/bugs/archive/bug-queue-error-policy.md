---
id: "doc:projects/todoc/bugs/archive/bug-queue-error-policy.md"
title: "В плане очереди отсутствует политика маршрутизации ошибок"
doc_type: bug_report
lang: ru
created: 2026-11-28
updated: 2026-12-09
status: fixed
severity: docs
agent_impact: friction
tags: [bug, queue, plan, audit]
related: ["[[agent-flow-queue-implementation]]", "[[agent-flow-queue]]"]
legacy_id: "BUG-075"
---

# В плане очереди отсутствует политика маршрутизации ошибок

## Сводка

План перечислял failed/retry, но не описывал запрошенные пользователем ветки по типу ошибки и шаг вопроса человеку. Это дефект плана, не заявление о баге ещё не существующего runtime очередей.

## Шаги воспроизведения

1. `.venv/bin/todoc docs read --root demo --id doc:plan/agent-flow-queue-implementation.md --fields text --budget 100000` — в доаудитной редакции найти описанные ниже требования.
2. Сопоставить §4 с API текущих source-файлов и последовательностью T1–T12. Для истории: `.venv/bin/python -c "import inspect; from todoc.application.history import record_event; print(inspect.signature(record_event))"`.
3. Попытаться построить перечисленные ниже acceptance-сценарии без выбора недостающих правил: редакция до аудита оставляет неоднозначность, поэтому разные исполнители получают разное поведение.

## Ожидаемое поведение

План до кода задаёт однозначный контракт, совпадающий с пользовательским требованием и реальными точками интеграции. Дефект закреплён regression-тестами, а не снят одной отметкой «аудит пройден».

## Фактическое поведение

План перечислял failed/retry, но не описывал запрошенные пользователем ветки по типу ошибки и шаг вопроса человеку.

## Доказательства

В §4.3 предыдущей редакции: «failed/cancelled → pending только через retry». В §4.6 нет команды решения по ошибке. Пользователь уточнил: ошибка CLI может направить в отдельную ветку или к вопросу пользователю.

Цитаты относятся к редакции до аудита 2026-11-28; после исправления текста плана не трактовать их как текущие обещания. Снимок был снят через CLI, не по памяти переписки.

## Воздействие

Исполнителю пришлось бы принимать проектное решение во время кодирования или повторно спрашивать пользователя. Влияние friction: чтение неоднозначного плана и повторный аудит вместо прямого исполнения. Новых runtime-падений этим репортом не утверждается.

## Предложение по исправлению

Добавить ordered on_error rules, incident/activation, route/ask_user/stop/retry, явный decision и границу: отказ самой queues-команды не создаёт попытку автоматически.

Проверки при реализации: `test_cli_error_routes_to_recovery; test_error_falls_back_to_user; test_repeated_handler_has_distinct_activation; test_invalid_queue_mutation_does_not_route`. Задачи исправленного плана: 5.

## Заметки

- Поиск перед созданием 2026-11-28: `docs search --type bug_report --query очередь` и `--query work_queue`, затем полный CLI inventory 75 существующих репортов. Совпадений по корневой причине и компоненту не найдено.
- 2026-11-28: найдено при аудите плана, статус open сохранён. Исправление спецификации не является реализацией и не закрывает regression-обязательства.

- 2026-11-30, сверка обязательств: проверка `test_repeated_handler_has_distinct_activation`
  из «Предложения» не совпадает с выбранным контрактом плана очереди — отработавший
  обработчик повторно не используется (§1, §4.4 плана), ему соответствует
  `test_used_handler_falls_back_without_losing_error` в T5. Закрытие репорта —
  по таблице D12 [сводного плана](../../archive/plan/overview-tags-reanchor.md) (фаза D):
  сейчас 0 из 4 тестов, все в T5/T9. Статус `open`.
- 2026-11-29, финальный аудит T12 плана очереди (ветка `arena/a2e79220-todoc`, `3ca3a88`,
  в `master` ещё не слито): runtime-обязательства реализованы в задачах T5, T9; все
  4 теста из «Предложения» (с переименованиями из заметок выше) существуют и проходят:
  `tests/unit/test_queue_execution.py::test_cli_error_routes_to_recovery`; `tests/unit/test_queue_execution.py::test_error_falls_back_to_user`; `tests/unit/test_queue_execution.py::test_used_handler_falls_back_without_losing_error`; `tests/cli/test_cli_queues.py::test_invalid_queue_mutation_does_not_route`. Сквозная проверка: `tests/integration/test_queue_lifecycle.py::test_queue_no_available_step_explains_block` (unmatched → `awaiting_user`, отработавший обработчик → новый узел `repeat_of`). Проба `tools/bug_acceptance.py --only bug-queue-error-policy` → `fixed`
  (4/4, pytest exit 0); полный прогон — 2713 passed, покрытие 100% строк и ветвей.
  Статус `open` сохранён: `fixed` — только после явного подтверждения пользователя.
- 2026-11-29: после слияния в `master` (PR #119, `2877fc1`) проба `bug_acceptance.py --only bug-queue-error-policy` → `fixed`; статус `fixed` установлен по явному подтверждению пользователя («Да, закрыть всё»).
