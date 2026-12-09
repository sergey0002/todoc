---
id: "doc:projects/todoc/bugs/archive/bug-demo-skill-copy-drift.md"
title: "копия demo/skill/SKILL.md разошлась с корневым SKILL.md — команды записи без --apply"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-09
legacy_id: "BUG-092"
status: fixed
severity: "major"
agent_impact: ["friction"]
component: "demo"
found: "2026-12-06"
tags: ["bugs", "bug-report", "skill", "copy-drift", "apply"]
---

# копия demo/skill/SKILL.md разошлась с корневым SKILL.md — команды записи без --apply

| Поле | Значение |
|---|---|
| Bug ID | bug-demo-skill-copy-drift |
| Компонент | demo (`demo/skill/SKILL.md`, fm `copied: true`, `source: SKILL.md`) |
| Обнаружено | 2026-12-06 — правка инструкций `todoc sync` по [[bug-sync-preview-default-agents-md]] |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux; чекаут `arena/cb2cea85-todoc` |

## Сводка

`demo/skill/SKILL.md` объявлен копией корневого `SKILL.md` (`copied: true`), но
разошёлся с ним в обе стороны. В копии команды записи даны без `--apply`
(`todoc init --root`, `docs new --type`, `todoc sync --root`, `skills attach --to`) —
все они по умолчанию предпросмотр, т. е. агент, работающий внутри демо, ничего не
запишет. В копии нет абзаца про обзор `docs list` и про `--scope archive`, а в корне
нет раздела «When to use the Python Agent API (`todoc.sdk`)», который есть только в
копии. Механизма синхронизации (как `tools/refresh_demo_state.py` для `state/`,
[[bug-refresh-demo-state-broken]]) у этой копии нет.

## Шаги воспроизведения

1. `diff <(sed -n '/^# /,$p' SKILL.md) <(sed -n '/^# /,$p' demo/skill/SKILL.md)`

## Ожидаемое поведение

Тело копии совпадает с телом источника с точностью до перепривязки ссылок
`references/…` → `../references/…`; расхождение ловит тест.

## Фактическое поведение

8 блоков различий: строки про `init`, обзор `docs list`, поиск с `--scope`, раздел SDK,
`skills attach`, очереди `queues`, `docs new --apply`, `sync --apply`, ссылки references.

## Доказательства

- Вывод шага 1 (сессия 2026-12-06).
- `demo/skill/SKILL.md` fm: `source: SKILL.md`, `copied: true`.
- Корневой `SKILL.md:6,45,51` — `init --apply`, `docs new --apply`, `sync --apply`; копия — без `--apply`.

## Воздействие

Агент, читающий точку входа внутри DATA_ROOT демо, получает команды, которые молча
не записывают (предпросмотр), и не знает про обзор по метаданным. Лишние вызовы и
риск «тихо не сохранено». `agent_impact: friction`.

## Предложение по исправлению

- Внести раздел SDK в корневой `SKILL.md` (утверждения сверены с `src/todoc/sdk/__init__.pyi`:
  `open_session`, `resolve`, `batch_plan`, `apply_plan`).
- Пересобрать тело копии из корня с перепривязкой ссылок; fm копии сохранить.
- Тест `tests/unit/test_demo_skill_copy.py`: тело копии == тело корня после перепривязки.

## Заметки

- 2026-12-06 — найден при исправлении [[bug-sync-preview-default-agents-md]]; связан с [[bug-refresh-demo-state-broken]] (зеркала `state/`).
- 2026-12-06, исправление: раздел «Python Agent API (`todoc.sdk`)» перенесён в корневой `SKILL.md` (сверено с `src/todoc/sdk/__init__.pyi`), тело `demo/skill/SKILL.md` пересобрано из корня с перепривязкой ссылок `../references/`. Тест `tests/unit/test_agent_entry_consistency.py::test_demo_skill_copy_matches_root_skill`. Проверка: полный `pytest` 3118 passed, покрытие 100%; `validate --all` 0; linkcheck 0 broken; проба `tools/bug_acceptance.py --only 092` → `fixed` (на HEAD `1a2d5bc` → `open`). Не закоммичено (ветка `arena/cb2cea85-todoc`). Статус остаётся `open` до решения пользователя о закрытии.
- 2026-12-06 — исправление в коммите `54fedac`; после переноса демо в `projects/` проба `tools/bug_acceptance.py` → `fixed`, полный pytest 3125 passed, покрытие 100%. Статус `open` до подтверждения закрытия пользователем.
- 2026-12-07 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-demo-skill-copy-drift) → `fixed` (demo/projects/core/harness/skill/SKILL.md body == SKILL.md body: True); перенесён в `bugs/archive/` (`--close-fixed --apply`).
