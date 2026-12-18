---
id: doc:projects/todoc/bugs/archive/bug-doc-skills-outside-vault-invisible.md
title: "Скилы профиля документирования софта лежат в legacy harness/skill и не видны skills tree и skills read"
doc_type: bug_report
lang: ru
created: 2026-12-12
updated: 2026-12-12
status: fixed
severity: minor
agent_impact: friction
component: demo
found: "2026-12-12"
tokens_extra_est: 3000
tags: [bugs, bug-report, skills, vault, layout]
---

# Скилы профиля документирования софта лежат в legacy harness/skill и не видны skills tree и skills read

| Поле | Значение |
|---|---|
| Bug ID | bug-doc-skills-outside-vault-invisible |
| Компонент | demo: `demo/projects/core/harness/skill/doc-*` |
| Обнаружено | 2026-12-12 — [аудит лимитов процесса софта](../../audits/process-skills-limits.md), находка 7 |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena); копия `demo` в раскладке projects, проект `shop-demo` |

## Сводка

Пять скилов профиля документирования софта (`doc-flow-capture`, `doc-rule-capture`, `doc-spec-write`, `doc-release-notes`, `doc-task-report`) лежат в legacy-хранилище `harness/skill/`. Основная навигация (`skills tree`, `skills read` без `--vault`) их не видит — это возврат дефекта архивного [[bug-two-skill-stores-no-unified-listing]].

## Шаги воспроизведения

1. `todoc skills tree --query флоу` → ни одного `doc-*`.
2. `todoc skills read --path doc-flow-capture/SKILL.md` → `skills.not_found`.

## Ожидаемое поведение

Скилы лежат в основном хранилище в своём разделе и находятся `skills tree`/`skills read`.

## Фактическое поведение

Скилы доступны только с явным `--vault projects/core/harness/skill`, о котором агент не знает.

## Доказательства

```
$ todoc skills read --path doc-flow-capture/SKILL.md
ok=False exit=4 skills.not_found
```
Проба `probe_doc_skills_in_vault`: на базе 5 скилов в `skill/`, 0/5 читаются из хранилища.

## Воздействие

Агент не находит скил записи флоу/правила и пишет записи по памяти — без лимитов схем; это причина части находок аудита.

## Предложение по исправлению

`git mv` в `harness/skills/docs/software/` (раздел «Документирование софта»), обновить `HOME.md`, маршрутизацию входного скила и ссылки.

## Заметки

- Поиск перед созданием (2026-12-12): `docs search --doc-type bug_report --scope all` по ключевым словам сводки — совпадений по сути нет.
- Проба `tools/bug_acceptance.py --only bug-doc-skills-outside-vault-invisible`: на базе `7cdcd8b` — `open`, после исправления — `fixed`.
- Порядок по правилу владельца «сначала баг-репорты»: репорт заведён до исправления, исправление — в том же PR по команде владельца «Чини».
- 2026-12-12 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-doc-skills-outside-vault-invisible) → `fixed` (left_in_legacy_skill=[] readable_in_vault=5/5); перенесён в `bugs/archive/` (`--close-fixed --apply`).
