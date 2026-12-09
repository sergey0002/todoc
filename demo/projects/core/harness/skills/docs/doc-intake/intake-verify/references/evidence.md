---
id: doc:skill-intake-verify-evidence
title: "Формы доказательства в журнале разбора"
doc_type: reference
lang: ru
created: 2026-12-09
updated: 2026-12-09
tags: [reference, docs-intake, evidence]
---

# Формы доказательства

| Форма | Пример | Чем разрешается |
|---|---|---|
| `code:<модуль>::<символ>` | `code:todoc-application-move::apply_move` | символ есть в фактах записи модуля `records/code_modules/<модуль>.json` (`facts.public_symbols`) |
| `test:<набор>::<тест>` | `test:todoc-unit-move-guards::test_apply_all_plan_guards` | тест есть в наборе `records/test_suites/`; при перепроверке проходит |
| `cli:<команда> → <код выхода> «<выдержка>»` | `cli:docs move → 0 «plan_hash»` | команда есть в записях `cli_command`; выдержка — подстрока вывода пробы |

Имя модуля — `record_id` записи `code_module` без префикса (`todoc records list --entity-type
code_module --fields record_id,title`). Иное — не доказательство.
