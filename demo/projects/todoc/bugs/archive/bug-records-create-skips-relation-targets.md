---
id: doc:projects/todoc/bugs/archive/bug-records-create-skips-relation-targets.md
title: "records create пропускает висячие relations, хотя план заявляет проверку relations"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-09
legacy_id: "BUG-102"
status: fixed
severity: "minor"
agent_impact: ["friction"]
component: "engine"
found: "2026-12-06"
tags: ["bugs", "bug-report", "records-create", "relations", "validation"]
---

# records create пропускает висячие relations, хотя план заявляет проверку relations

| Поле | Значение |
|---|---|
| Bug ID | bug-records-create-skips-relation-targets |
| Компонент | engine: `records create` (`application/write.py::create_record_plan`) |
| Обнаружено | 2026-12-06 — волна 3 плана code-documentation-sdd, запись `capability:todoc-projects` |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux; демо в раскладке projects; ветка `arena/cb2cea85-todoc` |

## Сводка

`records create --preview` возвращает план с `validations: ["schema", "relations", "no-overwrite"]`,
но цели отношений не проверяет: запись с `{"type_id": "describes", "target": {"kind": "document",
"id": "doc:…/spec.md"}}` проходит preview и apply, а следующий `validate --all` сообщает
`relation.dangling_target`. Целью отношения может быть только `record_id`; документ — нет.

## Шаги воспроизведения

1. Файл записи `capability` с `relations: [{"type_id":"describes","target":{"kind":"document","id":"doc:projects/todoc/specs/projects/spec.md"}}]`.
2. `todoc records create --root demo --project todoc --entity-type capability --input-file cap.json --preview` → `diagnostics: []`.
3. `--apply --if-hash …` → `ok: true`.
4. `todoc validate --root demo --all` → `relation.dangling_target`.

## Ожидаемое поведение

Preview отказывает `relation.dangling_target` (или `relation.unknown_type`) с указателем
`/relations/N/target/id` — так же, как `validate`; либо план не заявляет проверку `relations`.

## Фактическое поведение

Невалидная запись записана; ошибка видна только на следующем `validate`.

## Доказательства

- `src/todoc/application/write.py:247` — `create_record_plan` проверяет схему и обязательные поля, `validations` содержит `relations`, проверки нет.
- `src/todoc/application/validator.py:1148` — та же цель даёт `relation.dangling_target`.

## Воздействие

Лишний круг: правка записи + `sync --apply`. `agent_impact: friction`.

## Предложение по исправлению

В `create_record_plan` принять множество известных id и прогнать relation-проверку из
валидатора (типы и цели) до записи; цели — также записи, создаваемые в том же вызове.

## Заметки

- 2026-12-06 — найден; обход: отношение `describes` удалено, связь спеки — через поле `spec_path`.
- 2026-12-06 — исправлено в `464f469` (ветка `arena/cb2cea85-todoc`), проба `tools/bug_acceptance.py` — `fixed`; статус `open` до приёмки владельцем.
- 2026-12-07 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-records-create-skips-relation-targets) → `fixed` (records create --preview dangling target exit=3 refused=True); перенесён в `bugs/archive/` (`--close-fixed --apply`).
