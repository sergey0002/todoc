---
id: "doc:projects/todoc/bugs/bug-fields-vocabulary-list-vs-read.md"
title: "словари полей docs list и docs read расходятся — status валиден в list и отклонён в read (fields.unknown); --fields-help есть только у list, валидный набор для read недоступен через CLI"
doc_type: bug_report
lang: ru
created: 2026-12-07
updated: 2026-12-09
status: open
severity: docs
agent_impact: friction
tokens_extra_est: 400
tags: [bugs, bug-report, fields, docs-read, docs-list, discoverability]
legacy_id: "BUG-131"
---

# словари полей docs list и docs read расходятся — status валиден в list и отклонён в read (fields.unknown); --fields-help есть только у list, валидный набор для read недоступен через CLI

| Поле | Значение |
|---|---|
| Bug ID | bug-fields-vocabulary-list-vs-read |
| Компонент | docs |
| Обнаружено | 2026-12-07 — добор доказательств к [[bug-docs-tree-error-result-shape-items-empty]]..130 (проверка словарей полей на одной сущности) |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

Одна и та же сущность (документ) имеет разные словари полей в двух
командах: `docs list` показывает в items поле `status` (а также
parse_status, origin, project, archived, dir_type), и `docs list --fields
status` валидно; `docs read --fields status` отклоняется ошибкой
`fields.unknown` («Unknown fields: status») — read возвращает сохранённые
поля документа, list — проекцию с производными полями. Само по себе это
допустимый дизайн, но: (1) help `--fields TEXT` у read не перечисляет
валидный набор; (2) самопроверка набора через CLI недоступна —
`--fields-help` реализован только у docs list, у docs read такой опции нет
(usage.error «No such option '--fields-help'»); (3) guidance
`fields.unknown` отсылает к «docs list --fields-help» — к другой команде,
которая не перечисляет поля read. Естественный сценарий «увидел поле в
list → запросил его же в read» гарантированно даёт ошибку; валидный набор
для read восстанавливается только пробами или чтением исходников.
Категория: discoverability / расхождение словарей.

## Шаги воспроизведения

1. `todoc docs list --doc-type agent_skill --fields status,doc_type --limit 2 --root demo`
   → `ok: true`, items с ключами `{id, path, status, doc_type}`.
2. `todoc docs list --doc-type agent_skill --limit 2 --root demo` → items
   содержат `status`, `parse_status`, `origin`, `project`, `archived`,
   `dir_type`.
3. `todoc docs read --id doc:skill-todoc-docs --fields status --root demo`
   → `ok: false`, `fields.unknown`, «Unknown fields: status»,
   result = `{items: []}` (см. [[bug-docs-tree-error-result-shape-items-empty]]), guidance: «Проверь поля выбранной
   команды. Для списка документов доступен docs list --fields-help».
4. `todoc docs read --id doc:skill-todoc-docs --fields-help --root demo`
   → usage.error «No such option '--fields-help'».
5. `todoc docs read --id doc:skill-todoc-docs --fields id,title,doc_type --root demo`
   → `ok: true` (проверка вслепую: перебор имён).

## Ожидаемое поведение

Валидный набор полей каждой fielded-команды доступен через сам CLI
(`--fields-help` у docs read и остальных read-команд) и/или описан в
`docs/state/cli.md`; guidance `fields.unknown` либо перечисляет валидные
поля прямо в hint, либо ссылается на `--fields-help` ТОЙ ЖЕ команды;
расхождение словарей list/read (проекция vs сохранённые поля)
задокументировано явно.

## Фактическое поведение

- `--fields-help` есть только у docs list; у docs read — usage.error.
- guidance fields.unknown ссылается на поля ДРУГОЙ команды.
- Поле, видимое в выдаче list, невалидно для read — без указания, что
  словари разные.

## Доказательства

```
$ todoc docs list --doc-type agent_skill --fields status,doc_type --limit 2
ok=true | keys: [id, path, status, doc_type]
$ todoc docs read --id doc:skill-todoc-docs --fields status
ok=false | fields.unknown | "Unknown fields: status" | result={items: []}
$ todoc docs read --id doc:skill-todoc-docs --fields-help
usage.error | "No such option '--fields-help'. (Did you mean one of: '--fields', '--help'?)"
```

## Воздействие

- Сценарий list→read с одинаковым именем поля даёт ошибку; восстановление
  валидного набора — перебор (~400–800 токенов на эпизод) или исходники.
  Ошибка честная (diagnostics + guidance), но guidance уводит к другой
  команде, не решая задачу.
- severity docs: механика фильтрации корректна, отказ ожидаем; проблема в
  доступности справочника полей и несогласованности подсказки.

## Предложение по исправлению

1. Минимально: guidance `fields.unknown` для read-команд перечисляет
   валидные поля команды в hint (или код ошибки выдаёт подсказку «доступные
   поля: …» в message).
2. Чище: `--fields-help` у docs read (и всех fielded read-команд) —
   возвращает словарь полей с пометкой «поля проекции list ≠ поля read».
3. Документация: в `docs/state/cli.md` таблица «поля list (проекция) vs
   поля read (сохранённые)» для документов.

## Заметки

- Тот же паттерн чтения, что в [[bug-docs-tree-error-result-shape-items-empty]]: error-path result = `{items: []}`
  для single-document read — потребитель, не проверивший `ok`, читает
  ошибку как пустую выборку.
- Смежные: [[bug-docs-tree-dir-type-unknown-intermediate-folders]] (правила dir_type в docs tree — родственная тема
  «несогласованные производные поля между узлами/командами»), [[bug-unknown-search-filter-silent-empty]]
  (тихие фильтры), [[bug-docs-tree-view-fallback-info-only]] (уровни сигналов).
- Проверка после фикса: `docs read --fields-help` работает; guidance
  fields.unknown указывает на поля той же команды; cli.md описывает
  расхождение словарей.
