---
id: doc:projects/todoc/archive/refactoring-cli/05-capability-registry.md
title: "Этап 5: P1/P2 — Capability-registry как один источник истины"
doc_type: research_report
lang: ru
created: 2026-12-07
updated: 2026-12-07
repo_source: "docs/refactoring-cli/05-capability-registry.md"
status: "done"
tags: ["imported", "research-report", "refactoring-cli"]
---

# Этап 5: P1/P2 — Capability-registry как один источник истины

**Цель:** сделать capability-registry (метаданные команд) **одной точкой**,
от которой генерируются справка, discovery для агентов и тесты; тогда
добавление команды автоматически приходит в проверку, не вручную.

**Входные условия:** Этап 4 (golden-тесты есть).

## Задачи

1. **Расширить capability-registry метаданными.**
   - В `src/todoc/output/capabilities.py` (или new module): добавить для каждой
     команды metadata:
     - `effect`: `read` | `write` | `preview`;
     - `scope`: `single-root` | `multi-root` | `no-root`;
     - `formats`: [`json`, `table`, `markdown`];
     - `args`: canonical-имена аргументов и aliases;
     - `next_actions`: template подсказок;
     - `guidance_profile`: `compact` | `guided`.
   - Не дублировать `--help` из Click — registry читает из Click-дерева.

2. **Сгенерировать справку и discovery из registry.**
   - Справочник CLI: генерировать из registry (не писать вручную).
   - Command-discovery для агентов (`--discover` и MCP-адаптеры): из registry.

3. **Двухсторонние тесты: registry vs Click-дерево.**
   - Тест: registry-все команды = Click-tree-все команды.
   - Тест: для каждой команды из registry — совпадает `--help`.
   - Тест: capability-metadata (effect/scope) — для каждой команды.

4. **Добавить canonical-реестр ключей запуска (решения квиза по костылям).**
   - Единый registry ключей: `--root`, `--output`, `--no-input` — единые
     и на верхнем уровне (уже есть).
   - **Aliases опций** (`--depth/--max-depth`, `--dry-run/--preview`,
     `--history-tag/--tag`): выбрать каноническое имя, второе — deprecated-
     форма с диагностикой и миграцией.
   - **CAS-ключи**: канонический `--if-hash`; `--if-plan-hash` и
     `--expected-hash` — deprecated-формы с миграцией.
   - **`--type` перегружено**: ввести `--doc-type`/`--entity-type`;
     `--type` — deprecated-форм (alias) с миграцией.
   - **`docs mv`**: проверить использование; если не используется —
     удалить сразу; если используется — депрецировать.
   - **`--attribute`/`--attr-NAME`**: сделать явной (убрать hidden).
   - **`TODOC_ROOT`**: депрецировать с диагностикой «use --root».
   - Все deprecated-формы — с метаданными (`deprecated: true, since,
     removal`) и диагностикой.

5. **Свериться с справочником команд `docs/state/cli.md` (источник истины).**
   - Справочник `docs/state/cli.md` — сгенерированный из Click документ,
     содержащий все 69 листовых команд, группы, опции и значения по
     умолчанию. Он — **публичный контракт команд**, и его нужно
     использовать как источник истины, а не дублировать вручную.
   - Задача: capability-registry (метаданные) — описывает то же, что и
     справочник. Сверить: каждая команда из registry есть в справочнике,
     и наоборот.
   - Задача: `tools/render_cli_reference.py --check` — должен проходить
     (справочник не отстал от кода). Это гейт: если справочник отстал —
     registry/справка расходится с контрактом, фиксировать до гейта.
   - Справочник читается из registry, без ручного дублирования.

## Обратная совместимость

- **Registry не меняет контракт.** Метаданные (effect/scope/formats) —
  чисто дополнительная информация; названия команд, ключи и их aliases
  остаются как есть.
- **`--help` и справочник** — без изменений в semantics: registry только
  документирует то, что уже есть; если registry расходится с Click-деревом
  — это баг, фиксировать до гейта.
- Canonical-реестр ключей — **вводит явные имена и депрецирует старые
  через миграцию**: канонические ключи (`--if-hash`, `--doc-type`/
  `--entity-type`) добавляются аддитивно, старые имена (`--if-plan-hash`,
  `--expected-hash`, `--type`) остаются как deprecated-формы с
  диагностикой до завершения migration-окна. Старые aliases сохраняются
  до миграции — это согласованный путь изменения контракта.

## Проверки (гейт этапа)

- Registry содержит метаданные (effect/scope/formats) для всех 69 команд.
- Справка и discovery генерируются из registry.
- **Сверка capability-registry vs справочник `docs/state/cli.md`** — каждая
  команда в registry есть в справочнике, и наоборот; расхождений нет.
- **`render_cli_reference.py --check`** проходит — справочник не отстал
  от кода.
- Двухсторонние тесты (registry vs Click-tree) проходят.
- Canonical-реестр ключей запуска существует (включая CAS-ключи).
- Гейты (tests, coverage, validate, linkcheck) проходят.

## Чек-лист завершения

- [x] Registry расширен метаданными.
- [x] Справка/discovery генерируются из registry.
- [x] **Сверка capability-registry vs `docs/state/cli.md`** — расхождений нет.
- [x] **`render_cli_reference --check`** проходит.
- [x] Двухсторонние тесты registry vs Click.
- [x] Canonical-реестр ключей запуска.
- [x] Гейты проходят.

**Состояние:** реализовано — metadata (effect/scope/formats/guidance/next_actions) + canonical launch-keys registry; --attribute сделан явным; справочник перегенерирован.

## Что не делать

- Не дублировать справку вручную — registry должен быть единственным
  источником.
- Не обходиться без проверки registry vs Click — расхождения — баг.
