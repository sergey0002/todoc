---
id: "doc:projects/todoc/bugs/archive/bug-queue-state-and-branches.md"
title: "В плане очереди недоопределены ветвления и согласованность статусов"
doc_type: bug_report
lang: ru
created: 2026-11-28
updated: 2026-12-09
status: fixed
severity: docs
agent_impact: friction
tags: [bug, queue, plan, audit]
related: ["[[agent-flow-queue-implementation]]", "[[agent-flow-queue]]"]
legacy_id: "BUG-076"
---

# В плане очереди недоопределены ветвления и согласованность статусов

## Сводка

Готовность join, невыбранные ветви и возврат из обработчика не имеют однозначной семантики; статусы очереди допускают противоречивые переходы. Это дефект плана, не заявление о баге ещё не существующего runtime очередей.

## Шаги воспроизведения

1. `.venv/bin/todoc docs read --root demo --id doc:plan/agent-flow-queue-implementation.md --fields text --budget 100000` — в доаудитной редакции найти описанные ниже требования.
2. Сопоставить §4 с API текущих source-файлов и последовательностью T1–T12. Для истории: `.venv/bin/python -c "import inspect; from todoc.application.history import record_event; print(inspect.signature(record_event))"`.
3. Попытаться построить перечисленные ниже acceptance-сценарии без выбора недостающих правил: редакция до аудита оставляет неоднозначность, поэтому разные исполнители получают разное поведение.

## Ожидаемое поведение

План до кода задаёт однозначный контракт, совпадающий с пользовательским требованием и реальными точками интеграции. Дефект закреплён regression-тестами, а не снят одной отметкой «аудит пройден».

## Фактическое поведение

Готовность join, невыбранные ветви и возврат из обработчика не имеют однозначной семантики; статусы очереди допускают противоречивые переходы.

## Доказательства

§4.3 предыдущей редакции: «узел активен по выбранным веткам» и «неоднозначные join-конструкции отклоняются» без критерия неоднозначности. Одновременно done требовал evidence для любого question, даже когда результат — ответ человека, а retry обещал pending и новую attempt без определения момента создания.

Цитаты относятся к редакции до аудита 2026-11-28; после исправления текста плана не трактовать их как текущие обещания. Снимок был снят через CLI, не по памяти переписки.

## Воздействие

Исполнителю пришлось бы принимать проектное решение во время кодирования или повторно спрашивать пользователя. Влияние friction: чтение неоднозначного плана и повторный аудит вместо прямого исполнения. Новых runtime-падений этим репортом не утверждается.

## Предложение по исправлению

Формализовать activation-scoped DAG с root seeds, requires/branch joins, ожидание нерешённых вопросов, immutable attempts, typed decision evidence и исчерпывающие переходы. Failed required-этап не становится выполненным только от успеха обработчика.

Проверки при реализации: `test_unresolved_branch_is_not_inactive; test_selected_branch_join; test_repair_does_not_complete_required_source; test_human_answer_needs_no_fake_file`. Задачи исправленного плана: 4–5.

## Заметки

- Поиск перед созданием 2026-11-28: `docs search --type bug_report --query очередь` и `--query work_queue`, затем полный CLI inventory 75 существующих репортов. Совпадений по корневой причине и компоненту не найдено.
- 2026-11-28: найдено при аудите плана, статус open сохранён. Исправление спецификации не является реализацией и не закрывает regression-обязательства.

- T4: обнаружено, что schema attempt из T3 хранила только стартового actor, а question.mode=ask_user требует зафиксировать человека, закрывшего попытку. Старт агентом и ответ человеком нельзя представить без подмены исходного исполнителя. В attempt добавлено finished_by; для закрытой попытки обязательны finished_at/finished_by, исходный actor не меняется. Regression: test_attempt_invariants_and_decision_evidence, test_action_evidence_result_and_duplicate_attempts. Репорт остаётся open: переходы/decisions будут реализованы в T5.
- 2026-11-29, финальный аудит T12 плана очереди (ветка `arena/a2e79220-todoc`, `3ca3a88`,
  в `master` ещё не слито): runtime-обязательства реализованы в задачах T4, T5; все
  4 теста из «Предложения» существуют и проходят:
  `tests/unit/test_queue_model.py::test_unresolved_branch_is_not_inactive`; `tests/unit/test_queue_model.py::test_selected_branch_join`; `tests/unit/test_queue_execution.py::test_repair_does_not_complete_required_source`; `tests/unit/test_queue_execution.py::test_human_answer_needs_no_fake_file`. Проба `tools/bug_acceptance.py --only bug-queue-state-and-branches` → `fixed`
  (4/4, pytest exit 0); полный прогон — 2713 passed, покрытие 100% строк и ветвей.
  Статус `open` сохранён: `fixed` — только после явного подтверждения пользователя.
- 2026-11-29: после слияния в `master` (PR #119, `2877fc1`) проба `bug_acceptance.py --only bug-queue-state-and-branches` → `fixed`; статус `fixed` установлен по явному подтверждению пользователя («Да, закрыть всё»).
