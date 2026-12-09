---
id: "doc:projects/skill-manager/bugs/archive/bug-skill-manager-plan-stale-vs-cli-architecture.md"
title: "план skill-manager расходится с CLI-архитектурой после рефакторинга (контракт, слои, стандарт имён)"
doc_type: bug_report
lang: ru
created: 2026-11-30
updated: 2026-12-09
status: fixed
severity: docs
agent_impact: friction
tags: [bug, plan, skills, audit, architecture]
related: ["[[projects/skill-manager/archive/plan/skill-manager]]", "[[context-marking-and-session-mining]]"]
legacy_id: "BUG-082"
---

# план skill-manager расходится с CLI-архитектурой после рефакторинга (контракт, слои, стандарт имён)

| Поле | Значение |
|---|---|
| Bug ID | bug-skill-manager-plan-stale-vs-cli-architecture |
| Компонент | docs (план) |
| Обнаружено | 2026-11-29 — аудит `plan/skill-manager.md` по запросу пользователя |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux |

## Сводка

План написан без учёта CLI-архитектуры после Этапов 1–17. Исполнитель не
смог бы выполнить Задачу 8 («тонкие обёртки») без проектных решений по ходу:
в плане нет контракта CLI, который надо сохранить, и нет слоя, к которому
подключать пакет. Кроме того, план противоречит стандарту имён Agent Skills
и модели `attach`. Это дефект плана; о сломанном runtime репорт не говорит.

## Шаги воспроизведения

1. `tools/todoc docs read --root demo --id doc:plan/skill-manager.md --section '3. Глобальные ограничения'` (редакция 1).
2. Сопоставить с `src/todoc/application/skills.py`, `src/todoc/cli.py:534–935`, `src/todoc/output/capabilities.py`, `src/todoc/data/guidance/ru.json`, `docs/refactoring-cli/final-report.md`.

## Ожидаемое поведение

Правила типа `plan` (`todoc types prompt plan --op create`): точные файлы,
сигнатуры Consumes/Produces, глобальные ограничения дословно из
конституции/спеки, верификация каждой задачи командой. План должен опираться
на действующий контракт: 69 листовых команд, envelope v2, коды выхода 0–6,
P11 (один application-слой), P15 (коды в коде, подсказки в каталоге),
`--preview/--apply` + `--if-hash`.

## Фактическое поведение

Редакция 1:

1. Имя скила — «lower-snake_case»; стандарт и `application/skills.py:25` требуют kebab-case `^[a-z0-9]+(-[a-z0-9]+)*$`, ≤64 символов.
2. `attach(skill, to)` копирует произвольный скил в каталог платформы, хотя `skills attach` ставит только пакетный диспетчер (`data/agent-skill/todoc`), а витрина в платформу не монтируется.
3. Команда названа `install` без связи с действующим `skills import` (`--src/--skill/--into/--vault/--dry-run|--preview/--adopt/--apply/--if-hash`); не сказано, что CLI-контракт todoc не меняется.
4. Нет фазы выноса логики из `cli.py` ([[bug-skills-handlers-not-extracted-from-cli]]): «тонкую обёртку» не над чем строить.
5. Не учтены plan/apply и CAS (`plan_hash` = `selection_key(...)`), коды диагностик, exit-коды, guidance-каталог ([[bug-skills-error-codes-missing-guidance]]), политика путей, YAML-lite front matter, `.todocignore`, `.config.json` разделов, Tier D SDK.
6. `index`/`reindex` подразумевает постоянное оглавление, а это противоречит P1 todoc (live-scan, без постоянного индекса скилов).
7. Задача 8 смешивает два репозитория (todoc и session-mining) — нарушение правила «один план = одна подсистема».
8. Опечатка «разддел»; связанные планы без ссылок; нет `status`/`tags`.

## Доказательства

- `src/todoc/application/skills.py:23-27` — `NAME_RE`, `NAME_MAX = 64`, `DESC_MAX = 1024`.
- `src/todoc/cli.py:787` — `pkg = resources.files("todoc") / "data" / "agent_skill" / "todoc"` (attach ставит только диспетчер).
- `src/todoc/cli.py:827-841` — опции `skills import`.
- `src/todoc/output/capabilities.py:35-41` — `skills attach`, `skills import` в `_WRITE_COMMANDS`.
- `docs/refactoring-cli/17-python-agent-api-ptc.md:121-126` — `skills import/attach` вне SDK (Tier D).
- `src/todoc/adapters/formats/markdown.py:88-96` — YAML-lite без многострочных блоков; в `demo/skill/*/SKILL.md` 5 файлов используют `description: >`.

## Воздействие

Исполнитель «без контекста» принял бы неверные решения (snake_case-имена,
копирование витрины в платформу, смена CLI-контракта) или остановился бы на
Задаче 8. Friction: аудит потребовал чтения ~10 файлов кода и документов
рефакторинга.

## Предложение по исправлению

Ревизия 2 плана: фазы A (вынос в todoc), B (пакет) и C (миграция todoc);
контракт CLI зафиксирован характеризационными тестами; адаптер в
`application/skills.py`; порты для front matter, ignore и метаданных
разделов; `plan_hash` остаётся формулой todoc; session-mining вынесен в
отдельный план.

## Заметки

- Поиск перед созданием (2026-11-29): `docs search --type bug_report --query "skill-manager план"` и `--query "skills cli.py вынос логики application"` — совпадений нет.
- fixed 2026-11-29: план переписан (ревизия 2, раздел 8 плана). Связанные дефекты кода: [[bug-skills-error-codes-missing-guidance]], [[bug-skills-handlers-not-extracted-from-cli]], оба остаются open до исполнения Задач 1–3.
