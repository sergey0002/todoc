---
id: "doc:projects/core/harness/skills/docs/todoc-docs/references/query-cheatsheet.md"
title: "Шпаргалка: поиск и чтение KB (todoc)"
doc_type: reference
lang: ru
created: 2026-11-26
updated: 2026-12-16
tags: [skill, reference, шпаргалка, чтение, обзор, статус]
---

# Шпаргалка: поиск и чтение KB (todoc)

| Задача | Команда |
|---|---|
| Карта датасета | `todoc docs read --root demo --id doc:home` |
| Обзор по типу и статусу | `todoc docs list --root demo --doc-type bug_report --status open --fields id,path,title,status --limit 1000` |
| Только md, без JSON-зеркал | `todoc docs list --root demo --doc-type bug_report --origin document` |
| Поля типа | `todoc docs list --root demo --doc-type bug_report --filter-fields` |
| Документы без статуса (JSON-зеркала) | `todoc docs list --root demo --doc-type bug_report --status-missing` |
| Поиск | `todoc docs search --root demo --query "термины" --limit 5` |
| Секция документа | `todoc docs read --root demo --id <id> --section "8. Прогресс и отклонения"` |
| Диапазон строк | `todoc docs read --root demo --id <id> --line-range 790-805` (дефис!) |
| Каталог тегов | `todoc tags list --root demo --match sec` (`count` без JSON-зеркал, зеркала — в `mirrors`) |
| Поставить тег | `todoc tags set --root demo --id doc:<путь> --tags a --tags b --mode add` → `--apply --if-hash <expected_hash>` |
| Дерево по тегу | `todoc docs tree --root demo --tag-in security --depth 2` |
| Дерево по типам | `todoc tree --root demo --within skills --dir-type references --output markdown` (схлопывание, `skipped_dirs`) |
| Цепочка предков | `todoc tree --root demo --lineage-for <папка> --keep-empty` |
| Агентные флоу | `todoc flows tree --root demo --for-type idea`; шаг — `todoc flows step --root demo --id agent_flow:triz --save-cursor` |
| Всё связанное с набором | `todoc relations search --root demo --doc-type plan --status active --related-type idea --detail brief` |
| Список записей | `todoc records list --root demo --entity-type task --limit 20` (только `entity_type`, не `doc_type`) |
| Фильтр багов | `todoc records query --root demo --query-file demo/.todoc/queries/bugs-agent-friction.json` |
| Чтение записи | `todoc records read --root demo --id <record_id>` |
| Дерево скилов | `todoc skills tree --root demo` (выключенное скрыто; `--include-disabled`/`--all`, ревизия `--disabled-only`) |
| Ревизия выключенного | `todoc docs list --root demo --disabled-only --fields id,path,disabled_by`; `--include-disabled` показывает вместе с включённым |
| Тело скила | `todoc skills read --root demo --path <путь из дерева>` |
| Дрейф зависимостей | `todoc stale --root demo` → `todoc stale --root demo --reanchor <владелец.md>` (preview) → `--apply --if-hash <expected_hash>` |
| Якорь для derived_from | `todoc stale --root demo --anchor ideas/x.md --section Суть` (без ручного sha256) |
| Финализация правки | `todoc sync --apply --root demo <path>` |
| Валидация всего | `todoc validate --root demo --all` |

Замечания:

- `docs search` отдаёт `status`/`doc_type`, но для полного обзора используй
  `docs list` (пагинация и фильтр по статусу).
- `docs list` без `--origin` включает JSON-зеркала `records/documents/`;
  `--origin document` оставляет только md, `--status-missing` показывает зеркала.
- `records list --entity-type bug_report` даёт `query.namespace_mismatch`: для документов — `docs list`.
- Неизвестные `--doc-type`/`--status` в `docs list` дают `docs.unknown_type`/`docs.unknown_status`.
