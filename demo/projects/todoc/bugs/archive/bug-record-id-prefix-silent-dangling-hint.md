---
id: doc:projects/todoc/bugs/archive/bug-record-id-prefix-silent-dangling-hint.md
title: "records create молча добавляет префикс проекта к id, а ссылка на id без префикса — relation.dangling_target без подсказки"
doc_type: bug_report
lang: ru
created: 2026-12-12
updated: 2026-12-12
status: fixed
severity: minor
agent_impact: friction
component: engine
found: "2026-12-12"
tokens_extra_est: 1500
tags: [bugs, bug-report, records, relations, project-scope, guidance]
---

# records create молча добавляет префикс проекта к id, а ссылка на id без префикса — relation.dangling_target без подсказки

| Поле | Значение |
|---|---|
| Bug ID | bug-record-id-prefix-silent-dangling-hint |
| Компонент | engine: `records create` (`src/todoc/cli.py::records_create`, `src/todoc/application/write.py::_check_new_record_relations`) |
| Обнаружено | 2026-12-12 — [аудит лимитов процесса софта](../../audits/process-skills-limits.md), находка 1 |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena); копия `demo` в раскладке projects, проект `shop-demo` |

## Сводка

В проекте движок добавляет к `record_id` новой записи префикс проекта (`flow:refund` → `flow:shop-demo-refund`), но превью `records create` итоговый id не показывает. Следующая запись со ссылкой на id из черновика (`belongs_to flow:refund`) получает `relation.dangling_target` без подсказки, что цель существует под id с префиксом.

## Шаги воспроизведения

1. `TODOC_PROJECT=shop-demo todoc records create --entity-type flow --input-file refund.json` с `"record_id": "flow:refund"` → превью без поля `record_id`; `--apply --if-hash …` создаёт `flow:shop-demo-refund`.
2. `todoc records create --entity-type rule --input-file rule.json` с `relations: [{type_id: belongs_to, target: {id: flow:refund}}]` → exit 3, `relation.dangling_target`.

## Ожидаемое поведение

Превью показывает итоговый `record_id`; отказ по ссылке без префикса называет существующий id: «did you mean `flow:shop-demo-refund`?».

## Фактическое поведение

- Превью: `target_path` есть, `record_id` нет — префикс виден только по имени файла.
- Отказ: «relation target … does not exist; a target must be an existing record_id» — без кандидата.

## Доказательства

```
$ todoc records create --entity-type rule --input-file rule.json
ok=False exit=3
diagnostics: [('relation.dangling_target', "... flow:refund ... a target must be an existing record_id")]
```
Проба `probe_record_id_prefix_hint`: подсказка в `create_record_plan(project='shop')` и `record_id` в превью на живом `demo` (`--project shop-demo`).

## Воздействие

Агент, записывающий флоу и его правила, теряет 2–3 вызова на поиск настоящего id (`records list`, чтение файла) на каждый связанный набор записей.

## Предложение по исправлению

1. `records create` кладёт итоговый `record_id` в результат превью.
2. `_check_new_record_relations`: если цель без префикса не найдена, а `<kind>:<проект>-<slug>` существует — добавить «did you mean …?».
3. Скилы `doc-flow-capture`/`doc-rule-capture`/`doc-event-capture`: брать id из превью.

## Заметки

- Поиск перед созданием (2026-12-12): `docs search --doc-type bug_report --scope all` по ключевым словам сводки — совпадений по сути нет.
- Проба `tools/bug_acceptance.py --only bug-record-id-prefix-silent-dangling-hint`: на базе `7cdcd8b` — `open`, после исправления — `fixed`.
- Порядок по правилу владельца «сначала баг-репорты»: репорт заведён до исправления, исправление — в том же PR по команде владельца «Чини».
- 2026-12-12 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-record-id-prefix-silent-dangling-hint) → `fixed` (prefix_hint=True preview exit=0 record_id=rule:shop-demo-probe-prefix-v1); перенесён в `bugs/archive/` (`--close-fixed --apply`).
