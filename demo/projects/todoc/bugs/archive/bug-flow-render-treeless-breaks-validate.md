---
id: doc:projects/todoc/bugs/archive/bug-flow-render-treeless-breaks-validate.md
title: "flows render --write флоу без tree пишет витрину с ok, а validate находит две пропавшие обязательные секции"
doc_type: bug_report
lang: ru
created: 2026-12-12
updated: 2026-12-12
status: fixed
severity: minor
agent_impact: [friction, token_overrun]
component: engine
found: "2026-12-12"
tokens_extra_est: 2000
tags: [bugs, bug-report, flows, render, flow-doc, validator]
---

# flows render --write флоу без tree пишет витрину с ok, а validate находит две пропавшие обязательные секции

| Поле | Значение |
|---|---|
| Bug ID | bug-flow-render-treeless-breaks-validate |
| Компонент | engine: `flows render --write` (`src/todoc/application/flow_view.py::build_flow_view`) |
| Обнаружено | 2026-12-12 — [аудит лимитов процесса софта](../../audits/process-skills-limits.md), находка 4 |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena); копия `demo` в раскладке projects, проект `shop-demo` |

## Сводка

Витрина бизнес-флоу без `tree` (или без связанных правил) пропускает обязательные секции `flow_doc` «Таблица решений», «Диаграмма исходов», «Lineage». `flows render --write --apply` отвечает `ok: true`, а следующий `validate` находит `markdown.section.missing` в только что записанной витрине.

## Шаги воспроизведения

1. Флоу `flow:bare` без `tree` и без правил (`states`, `outcomes` заполнены).
2. `todoc flows render --id flow:bare --write`, затем `--apply --if-hash …` → `ok: true`.
3. `todoc validate --all` → `markdown.section.missing` на витрине.

## Ожидаемое поведение

Витрина всегда несёт все обязательные секции типа; секция без данных содержит пометку «нет: …» с причиной.

## Фактическое поведение

Секции без данных не выводятся; запись проходит, валидатор её отвергает.

## Доказательства

```
$ todoc validate --all
markdown.section.missing  flows/bare.md  ## Таблица решений
markdown.section.missing  flows/bare.md  ## Диаграмма исходов
```
Проба `probe_flow_render_treeless`: `build_flow_view` флоу без `tree`, на базе нет 3 секций.

## Воздействие

Генератор ломает инвариант «сгенерированное валидно»: агент правит производный файл (запрещено) или ищет, чего не хватает в записи — 3–5 лишних вызовов.

## Предложение по исправлению

`flow_view._missing_sections`: для пустых секций писать заголовок и пометку «нет: <причина>», ключи `sections` оставить пустыми.

## Заметки

- Поиск перед созданием (2026-12-12): `docs search --doc-type bug_report --scope all` по ключевым словам сводки — совпадений по сути нет.
- Проба `tools/bug_acceptance.py --only bug-flow-render-treeless-breaks-validate`: на базе `7cdcd8b` — `open`, после исправления — `fixed`.
- Порядок по правилу владельца «сначала баг-репорты»: репорт заведён до исправления, исправление — в том же PR по команде владельца «Чини».
- 2026-12-12 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-flow-render-treeless-breaks-validate) → `fixed` (missing_sections=[]); перенесён в `bugs/archive/` (`--close-fixed --apply`).
