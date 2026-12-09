---
id: "doc:projects/todoc/bugs/archive/bug-queue-install-and-generic-bypass.md"
title: "Установка типа и generic writers не имеют полного безопасного маршрута"
doc_type: bug_report
lang: ru
created: 2026-11-28
updated: 2026-12-09
status: fixed
severity: docs
agent_impact: friction
tags: [bug, queue, plan, audit]
related: ["[[agent-flow-queue-implementation]]", "[[agent-flow-queue]]"]
legacy_id: "BUG-078"
---

# Установка типа и generic writers не имеют полного безопасного маршрута

## Сводка

T2 требует транзакционную установку до появления commit helper T8; путь установленного типа ошибочно предполагается стандартным, а generic обходы названы не полностью. Это дефект плана, не заявление о баге ещё не существующего runtime очередей.

## Шаги воспроизведения

1. `.venv/bin/todoc docs read --root demo --id doc:plan/agent-flow-queue-implementation.md --fields text --budget 100000` — в доаудитной редакции найти описанные ниже требования.
2. Сопоставить §4 с API текущих source-файлов и последовательностью T1–T12. Для истории: `.venv/bin/python -c "import inspect; from todoc.application.history import record_event; print(inspect.signature(record_event))"`.
3. Попытаться построить перечисленные ниже acceptance-сценарии без выбора недостающих правил: редакция до аудита оставляет неоднозначность, поэтому разные исполнители получают разное поведение.

## Ожидаемое поведение

План до кода задаёт однозначный контракт, совпадающий с пользовательским требованием и реальными точками интеграции. Дефект закреплён regression-тестами, а не снят одной отметкой «аудит пройден».

## Фактическое поведение

T2 требует транзакционную установку до появления commit helper T8; путь установленного типа ошибочно предполагается стандартным, а generic обходы названы не полностью.

## Доказательства

config.py:202–212 устанавливает assets через init, не готовый installer. DatasetContext читает dataset.entity_types; это не всегда entity_types. apply_write_plan в write.py:112–165 пишет источники до истории; docs edit JSON и records edit/status используют его. В sync.py история фиксируется уже после прямой правки, поэтому sync не может обещать rollback действий редактора.

Цитаты относятся к редакции до аудита 2026-11-28; после исправления текста плана не трактовать их как текущие обещания. Снимок был снят через CLI, не по памяти переписки.

## Воздействие

Исполнителю пришлось бы принимать проектное решение во время кодирования или повторно спрашивать пользователя. Влияние friction: чтение неоднозначного плана и повторный аудит вместо прямого исполнения. Новых runtime-падений этим репортом не утверждается.

## Предложение по исправлению

Поднять общий commit до installer; учитывать configured type directory, не перезаписывать частичный/чужой bundle. Guard по before И after entity_type в низком generic write path, включая docs edit; direct sync отдельно как проверка уже записанных файлов.

Проверки при реализации: `test_custom_entity_type_directory_install; test_partial_bundle_refused; test_docs_json_edit_cannot_bypass; test_entity_type_change_cannot_bypass; test_sync_reports_invalid_external_state`. Задачи исправленного плана: 2–3,8–9.

## Заметки

- Поиск перед созданием 2026-11-28: `docs search --type bug_report --query очередь` и `--query work_queue`, затем полный CLI inventory 75 существующих репортов. Совпадений по корневой причине и компоненту не найдено.
- 2026-11-28: найдено при аудите плана, статус open сохранён. Исправление спецификации не является реализацией и не закрывает regression-обязательства.

- Исполнение T3: дополнительно проверен существующий type_id work_queue в пользовательской папке вместо canonical work_queue/. Установщик перечитывает registry и отклоняет создание дубликата до записи (`test_existing_type_under_other_folder_never_creates_duplicate`); отсутствие файла по стандартному пути само по себе не означает отсутствия установленного типа. Generic writer guards остаются будущей T9, репорт не закрывается.

- Интеграция актуального master: установленный там ignore matcher добавляет .todocignore в read-set. Queue type installer теперь включает ignore_files в fingerprint даже при неизменном списке видимых файлов. Regression test_install_preview_binds_ignore_rules_even_when_visible_files_match: RED до адаптации, GREEN после. Обходы generic writers по-прежнему относятся к будущей T9; репорт не закрыт.

- 2026-11-30, сверка обязательств: `test_partial_bundle_refused` реализован в T3
  как параметризованный `test_modified_or_partial_bundle_refused`
  (`tests/unit/test_queue_assets.py`), проходит; `test_custom_entity_type_directory_install`
  проходит. Остались три теста generic-обходов T9. Закрытие — по таблице D12
  [сводного плана](../../archive/plan/overview-tags-reanchor.md) (фаза D). Статус `open`.
- 2026-11-29, финальный аудит T12 плана очереди (ветка `arena/a2e79220-todoc`, `3ca3a88`,
  в `master` ещё не слито): runtime-обязательства реализованы в задачах T2, T3, T8, T9; все
  5 тестов из «Предложения» (с переименованиями из заметок выше) существуют и проходят:
  `tests/unit/test_queue_assets.py::test_custom_entity_type_directory_install`; `tests/unit/test_queue_assets.py::test_modified_or_partial_bundle_refused`; `tests/cli/test_cli_queues.py::test_docs_json_edit_cannot_bypass`; `tests/cli/test_cli_queues.py::test_entity_type_change_cannot_bypass`; `tests/cli/test_cli_queues.py::test_sync_reports_invalid_external_state`. Проба `tools/bug_acceptance.py --only bug-queue-install-and-generic-bypass` → `fixed`
  (5/5, pytest exit 0); полный прогон — 2713 passed, покрытие 100% строк и ветвей.
  Статус `open` сохранён: `fixed` — только после явного подтверждения пользователя.
- 2026-11-29: после слияния в `master` (PR #119, `2877fc1`) проба `bug_acceptance.py --only bug-queue-install-and-generic-bypass` → `fixed`; статус `fixed` установлен по явному подтверждению пользователя («Да, закрыть всё»).
