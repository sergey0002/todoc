# Документация `todoc` — карта

Документация `todoc` живёт **в демо-датасете** и ведётся самим `todoc`: каждый документ имеет
тип, front matter и проверяется `validate`. Здесь, в `docs/`, только эта карта (решение Р2 плана
[документации кода](../demo/projects/todoc/archive/plan/code-documentation-sdd.md)). Прежние файлы
`docs/` перенесены в демо 2026-12-06; у импортированных документов поле `repo_source`
хранит старый путь.

Читать через CLI (из корня репозитория):

```bash
tools/todoc docs list --root demo --project todoc --doc-type state_doc
tools/todoc docs read --root demo --project todoc --id doc:state-readme
tools/todoc relations graph --root demo --project todoc --from capability:todoc-search-read --depth 2
```

## С чего начать

| Что нужно | Где |
|---|---|
| Установка и первый запуск | [user/tutorials/installation.md](../demo/projects/todoc/user/tutorials/installation.md) |
| Главная страница проекта todoc в демо | [projects/todoc/HOME.md](../demo/projects/todoc/HOME.md) |
| Текущее состояние системы (state 01–19) | [projects/todoc/state/README.md](../demo/projects/todoc/state/README.md) |
| Контракт CLI для агента | [state/03-cli-reference.md](../demo/projects/todoc/state/03-cli-reference.md) |
| Справочник команд (генерируется из кода) | [references/cli/](../demo/projects/todoc/references/cli/README.md) — оглавление групп (например, [docs](../demo/projects/todoc/references/cli/docs.md)) |
| Справочник диагностик и настроек (генерируется) | [references/diagnostics.md](../demo/projects/todoc/references/diagnostics.md), [references/config.md](../demo/projects/todoc/references/config.md) |
| Спеки способностей (SHALL-требования, трассировка до тестов) | [projects/todoc/specs/](../demo/projects/todoc/HOME.md#спеки-способностей-specs-doc-type-spec-doc) |
| Как агенту работать безопасно | [state/12-agent-operations.md](../demo/projects/todoc/state/12-agent-operations.md) |
| Известные проблемы и баг-репорты | [state/11-known-issues.md](../demo/projects/todoc/state/11-known-issues.md) |

## Разделы

| Раздел | Где в демо | Тип документов |
|---|---|---|
| Состояние (`state/`) | [projects/todoc/state/](../demo/projects/todoc/state/README.md) | `state_doc` |
| Аудиты | [projects/todoc/audits/](../demo/projects/todoc/audits/docs-intake-2026-12-09-docs.md) (журнал приёма `docs/`); завершённые аудиты — исходники здесь: [cliaudit.md](cliaudit.md), [state/audit-implementation-2026-11-24.md](state/audit-implementation-2026-11-24.md) | `audit_report`, `research_report` |
| Норматив и планы | [constitution](../demo/projects/todoc/constitution/constitution.md), [implementation-plan](https://github.com/sergey0002/todoc/blob/master/docs/plan/implementation-plan.md), [competitive-analysis](../demo/projects/todoc/.research/competitive-analysis.md), [plan/](../demo/projects/todoc/HOME.md#планы-и-выпуски) | `constitution`, `implementation_plan`, `plan` |
| Пост-MVP направления | [plan/after/](../demo/projects/todoc/HOME.md#пост-mvp-направления-plan-after) | `after_plan` |
| Архив планов; рефакторинг CLI | решения — [ADR-0017…0019](../demo/projects/todoc/adr/adr-python-sdk-plane.md), исходник — [refactoring-cli/](refactoring-cli/README.md); [archive/plan/](https://github.com/sergey0002/todoc/blob/master/docs/plan/history-and-changes.md) | `plan`, `roadmap`, `research_report`, `audit_report` (`--scope archive`) |
| Исследования | [projects/todoc/.research/](../demo/projects/todoc/HOME.md#исследования-и-срезы-research) | `research_report` |
| Гайды для агентов | [projects/core/guides/](../demo/projects/core/guides/cli-for-agents.md) | `guide` |
| Пакет skill-manager | [projects/skill-manager/HOME.md](../demo/projects/skill-manager/HOME.md) | `moc` |
| Пакет session-mining | [projects/session-mining/HOME.md](../demo/projects/session-mining/HOME.md) | `moc` |
| Общий проект core (скил `todoc`, vault скилов, глоссарий) | [projects/core/HOME.md](../demo/projects/core/HOME.md) | `moc` |
| Учебный пример shop-demo | [projects/shop-demo/HOME.md](../demo/projects/shop-demo/HOME.md) | `moc` |

## Что осталось в `docs/`

- `research/skills-audit/` — снимки сторонних репозиториев (материал аудита скилов); не
  документация проекта, в демо не импортируются, `linkcheck` их пропускает.
- **Снимок `docs/` до переноса** (восстановлен 2026-12-08 из коммита `1a2d5bc`, состояние перед
  переносом `adea4ea`) — материал для аудита переноса: 64 файла на прежних путях (`guides/`, `plan/`,
  `refactoring-cli/`, `state/`, четыре файла в `research/`, `cliaudit.md`, `installation.md`) и прежняя
  карта [README.before-migration.md](README.before-migration.md). Тексты не правятся и не ведутся:
  ссылки в них ведут на прежнюю плоскую раскладку демо, поэтому файлы перечислены в
  `docs/.todocignore` и `linkcheck` их пропускает. Действующие версии — в демо; связь — поле
  `repo_source` импортированного документа (`grep -rl 'repo_source: "docs/<путь>"' demo/projects`).
  Сверка 2026-12-08: у 62 из 64 файлов есть документ демо с таким `repo_source`; без пары —
  `state/02-cli-architecture.md` и `state/cli.md`; два документа демо ссылаются на пути, которых в
  снимке нет, — `docs/plan/audit-implementation.md` и `docs/state/02-architecture.md`.

## Правила ведения

Документы создаются и правятся по правилам [AGENTS.md](../AGENTS.md): навигация и шаблоны —
через CLI (`docs new`, `records create`), прямая правка — с `todoc sync --apply`, после правки —
`validate --root demo --all` = 0 и `tools/linkcheck.py` = 0 битых ссылок.
