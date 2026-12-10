---
id: doc:projects/todoc/bugs/bug-move-rejects-dot-directories.md
title: "docs move отказывает в путях с точкой (.research/) — move.path_invalid, хотя документы индексируются"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-09
legacy_id: "BUG-095"
status: "open"
severity: "minor"
agent_impact: ["friction"]
component: "engine"
found: "2026-12-06"
tags: ["bugs", "bug-report", "move", "paths"]
---

# docs move отказывает в путях с точкой (.research/) — move.path_invalid, хотя документы индексируются

| Поле | Значение |
|---|---|
| Bug ID | bug-move-rejects-dot-directories |
| Компонент | engine: `docs move` (валидация пути) |
| Обнаружено | 2026-12-06 — перенос исследований в проекты skill-manager и session-mining |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux; демо в раскладке projects (5 проектов, ~560 документов); ветка `arena/cb2cea85-todoc` |

## Сводка

`docs move --from projects/todoc/.research/x.md --to projects/skill-manager/.research/x.md`
отвечает `move.path_invalid`. При этом валидатор индексирует `.research/*.md` и проверяет
ссылки в них и на них. Пришлось переносить `mv` и чинить 10 ссылок скриптом.

## Шаги воспроизведения

1. `todoc docs move --root demo --projects 'todoc|skill-manager' --from projects/todoc/.research/skill-management-validation-testing-landscape.md --to projects/skill-manager/.research/skill-management-validation-testing-landscape.md`

## Ожидаемое поведение

Если документ индексируется, его можно перенести командой с переписыванием ссылок.

## Фактическое поведение

`move.path_invalid`; после ручного `mv` — 10 `markdown.link.target_missing` в `validate --all`.

## Доказательства

- Лог переноса 2026-12-06: два `PREVIEW ERR:['move.path_invalid']`, остальные 7 файлов — ok.
- `validate --all` после `mv`: 10 диагностик в перенесённых и ссылающихся файлах.

## Воздействие

Обход вручную: перенос + расчёт относительных ссылок. `agent_impact: friction`.

## Предложение по исправлению

Согласовать правило пути `docs move` с правилом индексации (те же исключения: `.todoc/`,
`.todocignore`), тест с папкой `.research/`.

## Заметки

- 2026-12-06 — найден; обход: `mv` + скрипт пересчёта ссылок.
- 2026-12-07 — добавлена проба `probe_bug_095` в `tools/bug_acceptance.py` (временный датасет): статус `open` — `move.path_invalid` для `.research/` → `.archive/`.
