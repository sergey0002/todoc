---
id: "doc:projects/todoc/bugs/archive/bug-sync-preview-default-agents-md.md"
title: "AGENTS.md велит todoc sync без --apply, а sync по умолчанию — preview и отвечает status synced"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-09
legacy_id: "BUG-088"
status: fixed
severity: "major"
agent_impact: ["friction", "token_overrun"]
component: "docs"
found: "2026-12-06"
tags: ["bugs", "bug-report", "sync", "preview", "agents-md"]
---

# AGENTS.md велит todoc sync без --apply, а sync по умолчанию — preview и отвечает status synced

| Поле | Значение |
|---|---|
| Bug ID | bug-sync-preview-default-agents-md |
| Компонент | docs (`AGENTS.md:80`, `:125`, `:238`) + cli (`src/todoc/cli.py`, `sync_cmd`) |
| Обнаружено | 2026-12-06 — финализация прямой правки плана `plan/code-documentation-sdd.md` |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux; чекаут `arena/cb2cea85-todoc` |

## Сводка

`AGENTS.md` (правила 1 и 4 и шпаргалка) предписывает финализировать прямую правку
командой `todoc sync --root demo <path>` и обещает, что она «обновит `updated:`,
историю, кэш индекса». На деле без `--apply` команда — предпросмотр: ничего не
пишет, но каждый файл в ответе получает `"status": "synced"`, `ok: true`, без
подсказки и без `next_actions`. Канон (`notes/agent-contract.md:28`) пишет
`todoc sync --apply`, т. е. AGENTS.md разошёлся с каноном.

## Шаги воспроизведения

1. Изменить тело любого документа, например `demo/notes/agent-contract.md` (добавить пробел в конце строки).
2. `tools/todoc sync --root demo demo/notes/agent-contract.md --output json`
3. `tools/todoc log --root demo --path notes/agent-contract.md --limit 1`

## Ожидаемое поведение

Команда из AGENTS.md финализирует правку (с `--apply`). Предпросмотр явно говорит,
что ничего не записано: подсказка в `guidance` и `next_actions` с той же командой
и `--apply`.

## Фактическое поведение

Шаг 2: `ok: true`, `synced: [{"status": "synced", ...}]`, `preview: true`,
`applied: false`, `guidance.items: []`, `next_actions: []`. Шаг 3: нового события
истории нет.

## Доказательства

- `AGENTS.md:80` — «запускай короткую команду финализации `todoc sync --root demo <path>`».
- `notes/agent-contract.md:28` — `todoc sync --apply --root demo <path> [<path2> ...]`.
- `src/todoc/application/sync.py:213-219` — элемент `"status": "synced"` добавляется
  независимо от `apply`.
- Сессия 2026-12-06: первый `sync` плана вернул `"preview": true, "applied": false`;
  понадобился повторный вызов с `--apply`.

## Воздействие

Агент, следующий AGENTS.md, считает правку финализированной: история и `updated`
не обновляются, индекс расходится до следующей пересборки. Один лишний вызов в
лучшем случае (если агент прочитал `applied`), тихая потеря истории — в худшем.
`agent_impact: friction, token_overrun`.

## Предложение по исправлению

- AGENTS.md: везде `todoc sync --apply --root demo <path>`.
- `sync` в режиме предпросмотра при наличии изменяемых файлов добавляет guidance
  `sync.preview_only` (каталог `ru.json`) и `next_actions` с `--apply`.
- CLI-тест на guidance и `next_actions`; 100 % веток.

## Заметки

- 2026-12-06 — заведён задним числом: фрикция встретилась при работе над планом
  документирования кода, но репорт не был создан сразу (нарушение правила 3).
- 2026-12-06, исправление: `sync` без `--apply`, который что-то записал бы, отдаёт guidance `sync.preview_only` и `next_actions` с готовой командой `sync --apply …` (флаги `--dirty/--if-hash/--allow-derived/--no-history` переносятся). Правила `AGENTS.md`, `SKILL.md`, `README.md`, `demo/skill/*` переведены на `todoc sync --apply`. Тесты `tests/cli/test_sync_preview_guidance.py`, `tests/unit/test_agent_entry_consistency.py::test_sync_instructions_always_apply`. Проверка: полный `pytest` 3118 passed, покрытие 100%; `validate --all` 0; linkcheck 0 broken; проба `tools/bug_acceptance.py --only 088` → `fixed` (на HEAD `1a2d5bc` → `open`). Не закоммичено (ветка `arena/cb2cea85-todoc`). Статус остаётся `open` до решения пользователя о закрытии.
- 2026-12-06 — исправление в коммите `54fedac`; после переноса демо в `projects/` проба `tools/bug_acceptance.py` → `fixed`, полный pytest 3125 passed, покрытие 100%. Статус `open` до подтверждения закрытия пользователем.
- 2026-12-07 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-sync-preview-default-agents-md) → `fixed` (sync exit=0 guidance=True next_actions --apply=True AGENTS.md=True); перенесён в `bugs/archive/` (`--close-fixed --apply`).
