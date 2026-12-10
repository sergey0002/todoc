---
id: "doc:projects/todoc/bugs/archive/bug-skills-handlers-not-extracted-from-cli.md"
title: "логика skills tree/read/attach/import осталась в cli.py — Этап 10 рефакторинга заявлял вынос skills tree"
doc_type: bug_report
lang: ru
created: 2026-11-30
updated: 2026-12-09
status: fixed
severity: docs
agent_impact: friction
tags: [bug, skills, cli, refactoring, architecture]
related: ["[[projects/skill-manager/archive/plan/skill-manager]]", "[[plan-skills-vault]]"]
legacy_id: "BUG-081"
---

# логика skills tree/read/attach/import осталась в cli.py — Этап 10 рефакторинга заявлял вынос skills tree

| Поле | Значение |
|---|---|
| Bug ID | bug-skills-handlers-not-extracted-from-cli |
| Компонент | cli / docs |
| Обнаружено | 2026-11-29 — аудит плана `plan/skill-manager.md` против CLI-архитектуры |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux |

## Сводка

После рефакторинга CLI (Этапы 9–12: «CLI-обработчики тонкие — разбор
аргументов + вызов use-case + вывод») четыре обработчика группы `skills`
по-прежнему несут всю бизнес-логику в `src/todoc/cli.py` (строки 534–935,
~400 строк): фильтрацию, пагинацию, построение плана, CAS, копирование
файлов. В `application/skills.py` вынесены только сканер и проверка
дубликатов. План Этапа 10 явно перечислял use-case `skills_tree`, а чек-лист
закрыт без него.

## Шаги воспроизведения

1. `grep -n '^@skills.command\|^def _skills_tree_text' src/todoc/cli.py` — 534, 643, 691, 757, 827.
2. `grep -n 'skills_tree' docs/refactoring-cli/10-logic-out-of-cli-read.md` — строка 13 (задача этапа).
3. `sed -n 58p docs/refactoring-cli/10-logic-out-of-cli-read.md` — пункт чек-листа «cli.py read-handlers тонкие» без skills tree.

## Ожидаемое поведение

`docs/refactoring-cli/README.md`, цель 3, и `final-report.md`: «use-cases
читаются и записываются через слой приложения, CLI-обработчики остались
тонкими». Для skills это означает use-cases в `application/` и обработчики
вида «разбор → вызов → emit».

## Фактическое поведение

- `skills tree` (cli.py:534–640): query по `.config.json`, фильтр мьюта и глубины, пагинация, сборка дерева и диагностик — в обработчике.
- `skills read` (691–754): нормализация пути, проверенное чтение, line-range и бюджет — в обработчике.
- `skills attach` (757–824) и `skills import` (827–935): манифест, `plan_hash`, CAS и запись — в обработчике.
- В отчёте об Этапе 10 расхождение не отмечено.

## Доказательства

```
$ grep -n '^@skills.command\|^def _skills_tree_text\|^@cli.command("sync"' src/todoc/cli.py
534:@skills.command("tree", cls=UnifiedCommand)
643:def _skills_tree_text(...)
691:@skills.command("read", cls=UnifiedCommand)
757:@skills.command("attach", cls=UnifiedCommand)
827:@skills.command("import", cls=UnifiedCommand)
936:@cli.command("sync", cls=UnifiedCommand)
```

`src/todoc/application/skills.py` (177 строк): `scan_skills`, `validate_skills`, `effective_name`.

## Воздействие

Блокирует план выноса скил-механики в отдельный пакет: тонкую обёртку нельзя
сделать, пока логика сидит в транспортном слое. Агенту, читающему документы
рефакторинга, приходится проверять код, чтобы узнать реальное состояние
(friction). Сам runtime не сломан, поэтому severity docs.

## Предложение по исправлению

Вынести use-cases в `application/skills.py` (`build_skills_tree`,
`read_skill`, `plan_attach`/`apply_attach`, `plan_import`/`apply_import`) под
защитой характеризационных тестов, не меняя ответы и коды выхода.
Запланировано: `plan/skill-manager.md`, Задачи 1 и 3.

## Заметки

- Поиск перед созданием (2026-11-29): `docs search --type bug_report --query "skills cli.py вынос логики application"` — совпадений по компоненту и причине нет.
- fixed 2026-11-29, коммит `refactor(skills): move skills use-cases out of cli.py (bug-skills-handlers-not-extracted-from-cli)` (skill-manager, Задача 3): use-cases `build_skills_tree`/`render_tree_text`/`read_skill`/`plan_attach`/`apply_attach`/`plan_import`/`apply_import`/`vault_diagnostics` в `src/todoc/application/skills.py`; обработчики `skills tree/read/attach/import` в `cli.py` — только опции, CAS, envelope, `next_actions`. Эталоны `tests/cli/golden/skills/` не перегенерировались; полный pytest 2717 passed, покрытие 100 %. Проба `bug_acceptance.py --only bug-skills-handlers-not-extracted-from-cli` → `fixed`.
