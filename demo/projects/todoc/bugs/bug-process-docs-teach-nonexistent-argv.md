---
id: doc:projects/todoc/bugs/bug-process-docs-teach-nonexistent-argv.md
title: "Промпты типов и документация учат несуществующим командам: relations graph --id в 57 промптах, change show --id, skills install"
doc_type: bug_report
lang: ru
created: 2026-12-12
updated: 2026-12-12
status: triaged
severity: minor
agent_impact: [friction, token_overrun]
component: engine
found: "2026-12-12"
tokens_extra_est: 500
tags: [bugs, bug-report, process-audit, prompts, argv, cli]
---

# Промпты типов и документация учат несуществующим командам: relations graph --id в 57 промптах, change show --id, skills install

| Поле | Значение |
|---|---|
| Bug ID | bug-process-docs-teach-nonexistent-argv |
| Компонент | engine: генератор промптов `src/todoc/typing_system/prompts.py`; данные `.todoc/*/*/prompts/*.md`, `state/17-skills-and-vault.md` |
| Обнаружено | 2026-12-12 — [аудит процессов](../audits/process-registry-audit.md), находка P1; план [[process-registry-and-audit]] |
| Окружение | todoc 0.1.0, master `bc33157`, Linux (песочница Arena), демо в раскладке projects |

## Сводка

Процессы «прочитать / изменить / удалить запись» описаны в промптах типов, которые собирает `prompts.py`. Там шаг «посмотреть связи» — `todoc relations graph --id <record_id>`, но у команды нет `--id` (обязателен `--from`). Ошибка повторена в 57 промптах (read/edit/delete у 19 entity-типов). Ещё: промпт `change/create` — `change show --root KB --id` (id позиционный), `state/17` — несуществующая `todoc skills install`. Тест argv проверяет только хранилище скилов `core`, поэтому промпты и `state/` не охвачены.

## Шаги воспроизведения

1. `todoc types prompt capability --op read --root demo` → шаг 3 `todoc relations graph --id <record_id>`.
2. `todoc relations graph --root demo --id capability:todoc-skills` → exit 2, `usage.error`.
3. `grep -rl --include=*.md "relations graph --id" demo/.todoc | wc -l` → 57.

## Ожидаемое поведение

Промпты и документы процессов учат только реальным командам; тест argv охватывает промпты типов, `state/`, `user/`, все хранилища скилов и входной `SKILL.md`.

## Фактическое поведение

Каждый агент, идущий по промпту чтения/правки/удаления записи, получает `usage.error` и тратит вызов на `--help`.

## Доказательства

```
$ todoc relations graph --root demo --id capability:todoc-skills
Error: No such option: --id
$ todoc relations graph --help | grep -- --from
  --from TEXT  [required]
```
Механическая сверка `.cache/procaudit.py` (аудит): 57 промптов с `--id`, 1 — `change show`, 1 — `skills install`.

## Воздействие

19 типов × 3 операции: на каждую — лишний вызов и ~500 токенов на разбор ошибки.

## Предложение по исправлению

1. `prompts.py`: `relations graph --from <record_id>`; пересобрать промпты (`build_prompts`).
2. `change/prompts/create.md`: `todoc change show <id> --root KB`.
3. `state/17`: убрать `todoc skills install` (команда пакета `skill-manager`).
4. Расширить `test_every_core_vault_skill_uses_real_argv` на промпты типов, `state/`, `user/`, хранилище проекта `todoc` и `SKILL.md` входа.

## Заметки

- Поиск перед созданием (2026-12-12): `docs search --doc-type bug_report --scope all` по симптому — дубля нет.
- Проба `tools/bug_acceptance.py --only bug-process-docs-teach-nonexistent-argv`: `open`. Исправление — по команде владельца (правило «сначала баг-репорты»).
