---
id: doc:projects/todoc/bugs/archive/bug-gen-code-docs-misses-wrapped-codes.md
title: "gen_code_docs не видит коды диагностик из обёрток — 11 кодов без записи и подсказки"
doc_type: bug_report
lang: ru
created: 2026-12-09
updated: 2026-12-17
legacy_id: "BUG-134"
severity: "minor"
agent_impact: ["friction"]
component: "tools"
found: "2026-12-09"
status: fixed
tags: ["bugs", "bug-report", "gen-code-docs", "diagnostics", "docs-intake"]
---

# gen_code_docs не видит коды диагностик из обёрток — 11 кодов без записи и подсказки

> Один документ = один баг. Пиши для исполнителя без контекста сессии: каждый шаг
> с точной командой, каждое утверждение с доказательством. Статус, критичность
> и класс влияния на агента живут во front matter и меняются там же (репорт
> не удаляется никогда):
>
> - `status: open | triaged | in_progress | fixed | wontfix | duplicate`
>   (закрытый репорт переносится в `bugs/archive/`; `fixed` по пробе — автоматически,
>   `tools/bug_acceptance.py --close-fixed --apply`)
> - `severity: critical | major | minor | docs`
> - `agent_impact: none | friction | token_overrun` — можно списком.
>   `friction` = баг потребовал повторных вызовов CLI / обходного пути и
>   доставил агенту неудобство; `token_overrun` = перерасход токенов против
>   прямого взаимодействия с файлами без CLI. Оба — «баг» по определению
>   этого типа: система должна быть дешевле прямого доступа, а не дороже.
> - `tokens_extra_est: <число>` — опционально, приблизительный перерасход
>   в токенах за один эпизод (для последующего анализа экономики).

| Поле | Значение |
|---|---|
| Bug ID | bug-gen-code-docs-misses-wrapped-codes |
| Компонент | tools (`tools/gen_code_docs.py`, функция `code_literals`) |
| Обнаружено | 2026-12-09 — приём `docs/state/03-cli-reference.md` и `09-storage-and-index.md`: коды из документов не нашлись в записях `diagnostic_code` |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

Генератор справочника диагностик собирает коды только из трёх форм: второй аргумент
`*Error(...)` / `diag(...)`, именованный `code=...` и словарь `{"code": ...}`. Коды, которые
код выдаёт через свои обёртки, константы модуля, условные выражения или кортежи, в справочник
не попадают: 11 кодов, которые реально видит пользователь, не имеют записи `diagnostic_code`.

## Шаги воспроизведения

1. `grep -rl '"agent_flow.skill_missing"' demo/projects/todoc/records/diagnostics` → пусто.
2. `grep -n 'agent_flow.skill_missing' src/todoc/application/agent_flows.py` → вызов `_finding(...)`.
3. То же для остальных кодов таблицы ниже.

## Ожидаемое поведение

Каждый код, который может прийти в `diagnostics[].code`, есть в справочнике
(`references/diagnostics`) и в записях `diagnostic_code` — по нему агент находит смысл и подсказку.

## Фактическое поведение

| Код | Где выдаётся | Форма, которую генератор не видит |
|---|---|---|
| `agent_flow.quiz_options`, `agent_flow.skill_missing` | `application/agent_flows.py` | обёртка `_finding(...)` |
| `json.duplicate_key`, `json.invalid_constant`, `json.too_deep` | `adapters/formats/jsonfmt.py` | обёртка `_located(...)` |
| `folder.config.bad_type` | `application/folder_config.py` | условное выражение (`IfExp`) |
| `markdown.created_invalid`, `markdown.updated_invalid` | `application/validator.py` | цикл по кортежу |
| `staleness.dependency_changed`, `staleness.dependency_missing` | `application/staleness.py` | константы модуля |
| `history.backend_unavailable` | `application/history.py`, `adapters/history/backends.py` | константа модуля |

## Доказательства

```
$ grep -rl '"staleness.dependency_changed"' demo/projects/todoc/records/diagnostics | wc -l
0
$ grep -n 'def code_literals' tools/gen_code_docs.py
307:def code_literals(tree: ast.AST) -> set[str]:
```

## Воздействие

Агент, получивший такой код, не находит его в справочнике и ищет смысл в исходниках
(1–3 лишних вызова). Документы `state/03`, `state/09` упоминают коды, которых нет в справочнике.

## Предложение по исправлению

В `code_literals` добавить: строковые константы модуля, совпадающие с `CODE_RE` и используемые
как значение кода; аргументы известных обёрток (`_finding`, `_located`); обе ветки `IfExp`;
элементы кортежей/списков в `for`. Проверка: `gen_code_docs.py all` создаёт 11 записей, `--check`
чист, у каждого кода есть подсказка в `data/guidance/ru.json` или явное «без подсказки».

## Заметки

- Найдено при сверке `intake_check` (команды, опции, символы, пути, коды) документов `state/*`.
- 2026-12-17 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-gen-code-docs-misses-wrapped-codes) → `fixed` (codes=13 missing_literals=[] missing_records=[]); перенесён в `bugs/archive/` (`--close-fixed --apply`).
