---
id: doc:projects/todoc/code/application/interop.md
title: "Модуль todoc.application.interop"
doc_type: module_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "application"]
derived_from: ["projects/todoc/records/code_modules/application-interop.json#/facts@sha256:6dd1bdd547e9273922d8b4239515fa7b855022d0bb3ea53b69a0bf8d8a5e8548"]
---

# Модуль `todoc.application.interop`

## Ответственность

Экспорт записей во внешние форматы: AWS Step Functions (ASL), DMN 1.3 и Rasa NLU YAML.

Файл `src/todoc/application/interop.py` (строк кода: 322), слой `application`.

## Устройство

Публичные символы (первая строка докстроки):

- `find_error_code` — Первый ALLCAPS-токен statement (≥3 знаков, [A-Z0-9_]) — код отказа правила.
- `related_flow_id` — Id флоу правила: единственная связь belongs_to на запись flow:*.
- `terminal_for_code` — Узел дерева с props.error_code == code — исход отказа правила.
- `question_before` — Узел-вопрос перед терминалом: ребро с when=«нет», иначе любое входящее.
- `yes_outcome` — Метка успешного исхода: терминал по цепочке рёбер when=«да» от вопроса.
- `first_node` — Id стартового узла ASL: без входящих рёбер; при циклах — первый узел дерева.
- `ordered_branches` — Исходящие рёбра узла, упорядоченные по priority (устойчиво).
- `intent_name` — Имя интента Rasa: локальная часть record_id с ``:`` → ``_``.
- `definition_examples` — Предложения definition — examples интента Rasa (пустые фрагменты отбрасываются).
- `flow_to_asl` — Дерево решений flow → структура ASL (States, ветви по when/priority).
- `rule_to_dmn` — Правило + дерево флоу → DMN 1.3 XML: decision table «Ситуация/Условие/Режим» → «Исход».
- `terms_to_rasa` — Термины глоссария → Rasa NLU YML (интенты по терминам, examples из определений).
- `anchor_for` — Компактный якорь ``path#/pointer@sha256:…`` на фрагмент JSON-записи.
- `build_export_doc` — Markdown-документ экспорта: fm (doc_type export, derived_from-якоря) + артефакт в fenced-блоке.

Импортирует модули todoc: [`todoc.application.staleness`](../../code/application/staleness.md), [`todoc.errors`](../../code/root/errors.md).

## Инварианты

- Запись — единственная истина; конвертеры чистые и только читают.
- Контракт маппинга закреплён в докстроках и в `tests/unit/test_interop.py`.

## Подводные камни

- Правило без кода отказа в тексте — `interop.no_error_code`; флоу без нужного терминала — `interop.no_terminal_for_code`.
- Результат экспорта — производный файл с `derived_from`: правка записи делает его stale.

Коды отказа, которые испускает модуль (причина и исправление — в записях диагностик):

[`interop.anchor_failed`](../../records/diagnostics/interop-anchor-failed.json), [`interop.flow_missing`](../../records/diagnostics/interop-flow-missing.json), [`interop.no_error_code`](../../records/diagnostics/interop-no-error-code.json), [`interop.no_node`](../../records/diagnostics/interop-no-node.json), [`interop.no_question`](../../records/diagnostics/interop-no-question.json), [`interop.no_terminal_for_code`](../../records/diagnostics/interop-no-terminal-for-code.json), [`interop.yes_branch_missing`](../../records/diagnostics/interop-yes-branch-missing.json).

## Связи

- Запись: [`code_module:todoc-application-interop`](../../records/code_modules/application-interop.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-interop-trace`](../../records/capabilities/todoc-interop-trace.json), спека — [interop-trace](../../specs/interop-trace/spec.md).
- Используется в: [`todoc.cli`](../../code/root/cli.md).
- Тесты: `tests/unit/test_interop.py`.
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
