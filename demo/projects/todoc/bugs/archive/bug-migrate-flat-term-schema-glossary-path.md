---
id: "doc:projects/todoc/bugs/archive/bug-migrate-flat-term-schema-glossary-path.md"
title: "project migrate-flat демо падает — схема term жёстко требует source_path ^glossary/"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-17
legacy_id: "BUG-086"
status: fixed
severity: "major"
agent_impact: ["friction"]
component: "demo"
found: "2026-12-06"
tags: ["bugs", "bug-report", "migrate-flat", "projects", "term", "schema"]
---

# project migrate-flat демо падает — схема term жёстко требует source_path ^glossary/

| Поле | Значение |
|---|---|
| Bug ID | bug-migrate-flat-term-schema-glossary-path |
| Компонент | demo (данные типа: `demo/.todoc/entity_types/term/schema.json`, строка 63) |
| Обнаружено | 2026-12-06 — разведка для плана документирования кода: проба переноса демо в раскладку `projects/` |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux; копия датасета `demo` в `/tmp/democopy` |

## Сводка

`todoc project migrate-flat --into todoc --extract-core` на копии демо отказывает
с `migration.validation_failed`: после переноса все 10 записей `term` нарушают
схему. Свойство `source_path` в схеме типа `term` ограничено шаблоном
`^glossary/[a-z0-9][a-z0-9-]*\.md$`, а после переноса путь витрины становится
`projects/core/glossary/<slug>.md`. Перенести демо в раскладку проектов штатной
командой нельзя.

## Шаги воспроизведения

1. `rm -rf /tmp/democopy && cp -r demo /tmp/democopy`
2. `tools/todoc project migrate-flat --root /tmp/democopy --into todoc --extract-core --output json`

## Ожидаемое поведение

Предпросмотр переноса проходит (`ok: true`, `plan_hash`), как на любом датасете,
который до переноса проходит `validate --all` с 0 диагностик. Схемы типов демо не
зашивают раскладку: путь витрины допускает префикс `projects/<slug>/`.

## Фактическое поведение

`ok: false`, единственная диагностика `migration.validation_failed`:
«The migrated corpus would have 10 error(s): record.schema_violation:projects/todoc/records/terms/data-root.json; …/diagnostic.json; …/dir-type.json; …/doc-type.json; …/entity-type.json; …/envelope.json; …/generation.json; …/relation-type.json; …/reserved-basename.json; …/write-plan.json».

## Доказательства

- `demo/.todoc/entity_types/term/schema.json:63` — `"pattern": "^glossary/[a-z0-9][a-z0-9-]*\\.md$"`.
- Проверка исправления на копии: замена шаблона на
  `^(projects/[a-z0-9][a-z0-9-]*/)?glossary/[a-z0-9][a-z0-9-]*\.md$` →
  `validate --all` на плоской копии = 0 диагностик; предпросмотр переноса `ok: true`
  (625 переносов, 55 переписанных ссылок); `--apply` → `validate --all` = 0.
- Прогон полного pytest на копии репозитория с перенесённым демо: 18 failed + 4 errors
  из 3106 в 11 файлах тестов (жёсткие пути `demo/<раздел>/…`) — это отдельная работа
  волны 0 плана документирования кода, не часть этого бага.

## Воздействие

Блокирует создание проекта в демо (`project init` без переноса прячет весь корпус —
[[bug-project-init-flat-layout-hides-corpus]]). Агент получает отказ с перечнем из 10 файлов без подсказки, что виновата
схема типа, а не данные; разбор стоит 3–4 дополнительных вызова. `agent_impact: friction`.

## Предложение по исправлению

- Данные: расширить шаблон `source_path` в `demo/.todoc/entity_types/term/schema.json`
  до `^(projects/[a-z0-9][a-z0-9-]*/)?glossary/[a-z0-9][a-z0-9-]*\.md$`; после правки —
  `todoc check-config --root demo` и `todoc validate --root demo --all` = 0.
- Движок (желательно): в `migration.validation_failed` выводить в `evidence` первую
  нарушенную JSON Pointer-позицию и шаблон схемы, а guidance — подсказку «схема типа
  зашивает плоский путь».
- Тест: интеграционный тест «предпросмотр migrate-flat на копии демо проходит».

## Заметки

- 2026-12-06 — репорт заведён при разведке плана
  [документирования кода](../../archive/plan/code-documentation-sdd.md) (волна 0).
- 2026-12-06, исправление: в `.todoc/entity_types/term/schema.json` шаблон `source_path` принимает и проектный путь — `^(projects/<slug>/)?glossary/<slug>.md$` (правка руками: команды правки схемы типа нет, проверено `check-config` = 0). Тест `tests/integration/test_demo_migrate_flat.py` — превью `migrate-flat --into todoc --extract-core` на копии демо проходит без `migration.validation_failed`. Проверка: полный `pytest` 3118 passed, покрытие 100%; `validate --all` 0; linkcheck 0 broken; проба `tools/bug_acceptance.py --only 086` → `fixed` (на HEAD `1a2d5bc` → `open`). Не закоммичено (ветка `arena/cb2cea85-todoc`). Статус остаётся `open` до решения пользователя о закрытии.
- 2026-12-06 — исправление в коммите `54fedac`; после переноса демо в `projects/` проба `tools/bug_acceptance.py` → `fixed`, полный pytest 3125 passed, покрытие 100%. Статус `open` до подтверждения закрытия пользователем.
- 2026-12-07 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-migrate-flat-term-schema-glossary-path) → `fixed` (validate exit=0 codes=[]; terms=10 projected=True); перенесён в `bugs/archive/` (`--close-fixed --apply`).
