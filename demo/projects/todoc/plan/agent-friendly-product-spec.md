---
id: "doc:projects/todoc/plan/agent-friendly-product-spec.md"
title: "Агентно-дружественная спецификация продукта: слои знаний, формат спеки v3, реестр связей v2, покрытие и навигация"
doc_type: plan
lang: ru
created: 2026-12-07
updated: 2026-12-07
status: "active"
status_basis: "Создан по запросу владельца (2026-12-07): «сделаем полноценный ресёрч… и подготовим план по новым форматам файлов и связей», выбран вариант «сначала план-документ на согласование»; исполнение — после ответов на П1–П7. Удаление exports/ решено владельцем («Удалить файлы и тип»)"
tags: ["plan", "sdd", "spec", "openspec", "traceability", "relations", "agent-docs", "navigation"]
related: ["[[agent-friendly-product-spec-formats]]", "[[code-documentation-sdd]]", "[[agent-contract]]", "[[constitution]]"]
---

# Агентно-дружественная спецификация продукта — план

> **Исполнителю (агенту):** план самодостаточен. Основание и обзор практик —
> [ресёрч](../.research/agent-friendly-product-spec-formats.md). Задачи идут сверху вниз; шаг
> отмечается чекбоксом в том же коммите, который его делает.
> **Статус — черновик на согласование.** Задача 0 (удаление `exports/`) решена владельцем и может
> идти сразу. Задачи 1–8 стартуют только после ответов на П1–П7.

## Цель

Любой агент без истории сессии за **3 шага и ≤6K токенов** должен отвечать на вопросы о продукте:
- что todoc умеет и где об этом написано;
- что система ДОЛЖНА делать в области X;
- какой код это реализует и какой тест это проверяет;
- почему так решено;
- как это сделать руками.

Ответ должен идти из одного канонического места, а не из 2–3 расходящихся.

## Решения до старта

| # | Вопрос | Варианты | Рекомендация |
|---|---|---|---|
| П1 | Что делать со `state/` (19 документов, второй канон рядом со `specs/`) | **A.** Разложить по слоям (норма → `specs/`, «почему» → `explanation`/ADR, «как устроено» → `architecture/`, справка → генерируемые `references/`), а на месте оставить генерируемый обзор. **B.** Оставить `state/` как «описание реализации», но запретить нормативные фразы и связать со спеками рёбрами | **A**: один факт — один дом |
| П2 | Откуда берутся записи `requirement` | **A.** Источник — Markdown спеки: генератор извлекает записи, а ручные поля (`priority`, `status`, `needs`) хранит в спеке. **B.** Источник — записи, из них рендерится секция спеки | **A**: спеку читают и правят люди, запись нужна графу |
| П3 | Идентификатор и ревизия требования | **A.** `requirement:<cap>-<nnn>` + поле `rev`; рост `rev` инвалидирует рёбра `implements`/`verifies` (как в OpenFastTrace). **B.** Без ревизии, дрейф ловит только `stale` | **A** |
| П4 | Как тесты и код ссылаются на требования | **A.** Маркер теста `@pytest.mark.req("requirement:…")` + `targets:` (владение файлами) у capability; рёбра выводит генератор. **B.** Только ручные рёбра в записях | **A**: метка лежит рядом с проверкой и не устаревает молча |
| П5 | Строгость покрытия | **A.** Профиль проекта `coverage` (`off` / `warn` / `error` на каждое правило); todoc — `error` для `active` требований. **B.** Одинаково для всех проектов | **A**: «максимально гибко» |
| П6 | Точки входа агента | **A.** Генерируемый `INDEX.md` на проект (≤100 строк, формат llms.txt) + сокращённый AGENTS.md (≤150 строк); HOME остаётся полным оглавлением для людей. **B.** Только сократить HOME | **A** |
| П7 | Обязательность дельт `change` для изменений поведения | **A.** Обязательны, когда меняется `active`-требование; мелкие правки идут быстрым путём без `change`. **B.** Всегда. **C.** Никогда (правка спеки напрямую) | **A** |

## 1. Критерии успеха

1. **Один дом для факта.** На каждый из 19 документов `state/` есть строка таблицы переноса.
   Нормативных фраз (SHALL/MUST/ДОЛЖЕН) вне `specs/` нет: это проверяет `validate`.
2. **Спеки v3.** Все спеки проекта todoc проходят валидатор формата v3:
   - у каждого требования есть id, `rev`, SHALL/MUST и минимум один сценарий WHEN/THEN;
   - описание требования — не длиннее 500 символов.
3. **Покрытие графа.** Для 100% `active`-требований todoc есть рёбра `verifies` (тест) и
   `implements` (модуль или команда). Каждая из 108 команд CLI todoc принадлежит capability. Каждый
   код диагностики связан с местом выдачи и с troubleshooting или справочником.
4. **Markdown в графе.** fm `relations:` и `covers:` дают типизированные рёбра. В индексе больше
   0 рёбер с `source_path *.md`.
5. **Навигация.** `INDEX.md` каждого проекта занимает ≤100 строк и генерируется. AGENTS.md —
   ≤150 строк. Бенчмарк ориентации (задача 8) проходит 10/10 вопросов за ≤3 вызова и ≤6K
   токенов на вопрос.
6. **Экспорты.** Ни одного каталога `exports/`, тип `export` удалён, `interop export` по
   умолчанию пишет в stdout.
7. **Гейт зелёный:**
   - `validate` 0, linkcheck 0, `stale` 0 ×5;
   - `gen … --check` чисто;
   - pytest зелёный.

## 2. Вне скоупа

- spec-as-source (генерация кода из спек) — сознательно не делаем (ресёрч §1.4, §1.10).
- Формальные DSL (SDoc, Structurizr DSL, ReqIF). Диаграммы остаются Mermaid в Markdown.
- Веб-панель (отдельный план `web-panel-php-js-over-cli.md`); план даёт ей данные, но не UI.
- Перевод `core`-скилов на новый формат, кроме навигационного скила (задача 7).
- Демо-проект shop-demo получает только лёгкий профиль покрытия и удаление `exports/`.

## 3. Глобальные ограничения

- Файлы — истина, индекс — производная (ADR-0001). Все новые поля и рёбра пишутся в файлы и
  проверяются `validate`.
- Запись — только review-first (предпросмотр → `--apply --if-hash`) или прямая правка + `sync`.
- Генерируемые блоки отмечаются маркерами и проверяются `gen … --check`; руками не правятся.
- Нет новых зависимостей; офлайн и детерминизм (ADR-0005).
- Обратная совместимость чтения: старые `spec_doc` v2 читаются, а валидатор v3 включается
  профилем по проекту.
- Архивация и терминальные статусы — только по фразе владельца (скил `todoc-transitions`).

## 4. Архитектура и файловая карта

### 4.1. Слои знаний: вопрос → тип → место

| Вопрос агента | Слой | Тип | Источник | Где |
|---|---|---|---|---|
| Где что лежит? | индекс | `moc` (генерируемый) | генератор | `projects/<slug>/INDEX.md` |
| Какие принципы нельзя нарушать? | конституция | `constitution` | люди | `harness/constitution.md` |
| Что система ДОЛЖНА делать в X? | спека | `spec_doc` v3 + записи `requirement`, `capability` | люди → генератор записей | `specs/<capability>/spec.md` |
| Как это устроено? | архитектура | `architecture_doc` (arc42/C4), `module_doc` | люди + факты генератора | `architecture/`, `code/` |
| Почему так решено? | решения и объяснения | `adr` (MADR), `explanation` (**новый**) | люди | `adr/`, `user/explanation/` |
| Какие у команды флаги, коды, настройки? | справочник | `reference` (генерируемый) + записи `cli_command`, `diagnostic_code`, `config_option` | генератор | `references/`, `records/` |
| Как сделать Y? | инструкции | `tutorial`, `howto`, `troubleshooting` | люди | `user/` |
| Что меняем сейчас? | процесс | `plan`, `change`, `task`, `idea` | люди | `plan/`, `ideas/`, `records/changes/` |
| Что известно снаружи? | исследования | `research_report`, `competitor_card` | люди | `.research/`, `competitors/` |
| Что сломано? | дефекты | `bug_report` | люди + пробы | `bugs/` |

Правило: нормативная фраза бывает только в `specs/`. Остальные слои **ссылаются** на требование
по id: ребро `explains`, `decided_by` или упоминание `requirement:…`.

### 4.2. Формат `spec_doc` v3

```markdown
---
id: doc:projects/todoc/specs/write-sync/spec.md
doc_type: spec_doc
status: active                     # draft | active | deprecated
capability: capability:todoc-write-sync
targets: ["src/todoc/application/write_plan.py", "src/todoc/cli.py#sync"]   # владение кодом (П4)
needs: [scenario, implements, verifies]                                     # требуемое покрытие по умолчанию (П5)
---
# Write & sync

## Purpose
Одна-две фразы (≥50 символов): зачем эта возможность.

## Requirements

### Requirement: write-sync-001 — предпросмотр по умолчанию
<!-- req: rev=2 priority=P1 status=active needs=scenario,verifies -->
Пишущие команды SHALL без `--apply` возвращать предпросмотр с хешем плана и ничего не менять.

#### Scenario: предпросмотр не пишет
- **WHEN** агент вызывает `docs new` без `--apply`
- **THEN** ответ содержит `plan_hash`, а файлы датасета не меняются

## Interfaces
<!-- generated: cli_command, diagnostic_code этой capability -->

## Non-goals
## Open questions
```

- Заголовок требования начинается с id `<cap>-<nnn>`. Если заголовок переименовать, id не
  меняется.
- Однострочный комментарий `<!-- req: … -->` хранит ручные поля. Генератор переносит их в запись
  `requirement`, где `statement` — производная.
- Сценарии лежат **внутри** требования, отдельной секции «Сценарии» больше нет.
- EARS включается линтером по профилю: `ears: warn`.
- `## Interfaces` — генерируемый блок: команды и коды диагностик этой capability из записей.

### 4.3. Реестр связей v2

Каждый `relation_type/type.json` получает поля:
- `inverse` — имя обратного ребра;
- `source_types` и `target_types` — допустимые типы концов;
- `target_condition` — условие валидности, например `status != deprecated`;
- `severity` — строгость нарушения.

Индекс сшивает обратные рёбра, а `relations tree` показывает обе стороны.

| Ребро | Обратное | Источник → цель | Откуда берётся |
|---|---|---|---|
| `belongs_to` | `has_part` | requirement, cli_command, diagnostic_code, code_module → capability | спека, генератор |
| `refines` | `refined_by` | requirement → requirement | спека |
| `implements` | `implemented_by` | code_module, cli_command → requirement | `targets`, генератор |
| `verifies` | `verified_by` | test_suite (тест) → requirement (`rev` совпадает) | маркер `req`, генератор |
| `emits` | `emitted_by` | cli_command, code_module → diagnostic_code | генератор (`emitted_in`) |
| `configures` | `configured_by` | config_option → code_module, capability | генератор (`read_in`) |
| `covers` | `covered_by` | plan, change, task → requirement, capability, idea | fm `covers:` |
| `explains` | `explained_by` | explanation, architecture_doc, module_doc → requirement, capability, code_module | fm `relations:` |
| `decided_by` | `decides` | requirement, capability → decision, adr | fm `relations:` |
| `documents` | `documented_by` | howto, troubleshooting, reference → cli_command, diagnostic_code | fm `relations:` |
| `supersedes`, `depends_on`, `derived_from`, `fixes` | как сейчас + обратные | без изменений | — |

Ребро в Markdown задаётся блоком fm:

```yaml
relations:
  - {type: explains, target: "requirement:todoc-write-sync-001"}
```

Индексатор кладёт эти рёбра в `relations.json` с `source_path *.md`. `related:` остаётся
нетипизированной навигацией.

### 4.4. Покрытие и профиль проекта

Файл `projects/<slug>/.todoc/coverage.json` задаёт правила и их строгость (`off|warn|error`):
- `requirement.needs` — требуемые виды покрытия;
- `cli_command.belongs_to`;
- `diagnostic_code.documented_by`;
- `code_module.implements`;
- `plan.covers`;
- `normative_outside_specs`;
- `ears`.

Эти правила проверяет `validate`. Отчёт `gen_code_docs.py coverage` строит матрицу в обе стороны:
- требование без кода или теста;
- модуль или команда без требования;
- тест без требования.

Рост `rev` требования делает рёбра со старой ревизией недействительными и даёт диагностику
`coverage.revision_mismatch`.

### 4.5. Навигация агента

1. `INDEX.md` (генерируемый, ≤100 строк):
   - H1 и абзац о продукте;
   - разделы «Возможности» (capability → спека, одна строка «на какой вопрос отвечает»),
     «Как устроено», «Справочники», «Инструкции», «Процесс»;
   - раздел `## Optional` для архива и исследований.
2. `spec show <capability> [--no-scenarios] --output json` — назначение, требования, статусы и
   покрытие одной командой. Альтернатива — `docs read --section Requirements --columns`, если новая
   команда не нужна (решается в задаче 6).
3. `relations tree requirement:<id> --depth 2` — путь «требование → код → тесты → решения».
4. AGENTS.md ≤150 строк:
   - команды гейта;
   - границы;
   - три шага навигации;
   - ссылки на `INDEX.md` проектов.

Подробности уходят в скилы.

### 4.6. Файловая карта

| Файл | Изменение |
|---|---|
| `src/todoc/cli.py` (`interop export`) | `--write` без ограничения `exports/`, по умолчанию stdout (задача 0) |
| `demo/.todoc/doc_types/export/` | удалить (задача 0) |
| `demo/.todoc/doc_types/explanation/` | новый тип (задача 1) |
| `demo/.todoc/relation_types/*/type.json` | поля `inverse`, `source_types`, `target_types`, `target_condition`, `severity`; новые `refines`, `explains`, `decided_by`, `covers` (задача 1) |
| индексатор связей (`src/todoc/…/relations*`) | рёбра из fm `relations:`/`covers:`, сшивание обратных (задача 2) |
| `demo/.todoc/doc_types/spec_doc/` | v3: секции, промпты, шаблон (задача 3) |
| валидатор `spec_doc` | id, `rev`, сценарий внутри требования, ≤500 символов, EARS-линт (задача 3) |
| `tools/gen_code_docs.py` | извлечение `requirement` из спек; маркеры `req` в тестах; `targets` → `implements`; `emits`, `configures`; `INDEX.md`; матрица покрытия (задачи 3–6) |
| `tests/conftest.py`, `pyproject.toml` | регистрация маркера `req` (задача 4) |
| `projects/*/.todoc/coverage.json` | профили (задача 5) |
| `projects/todoc/state/*` → слои | перенос по таблице (задача 6) |
| `projects/*/INDEX.md`, `AGENTS.md` | генерация и сокращение (задача 7) |
| `projects/core/harness/skills/…/todoc-navigate/SKILL.md` | навигационный скил (задача 7) |

## 5. Задачи

### Задача 0. Удалить `exports/` и тип `export` (решено владельцем)

- [ ] Тест-контракт: `interop export` без `--write` возвращает текст в stdout (`data.result.text`).
      `--write` с путём внутри датасета, но вне `projects/<slug>/` отклоняется с
      `interop.write_outside`. Путь вне датасета пишется без fm `derived_from`.
- [ ] `src/todoc/cli.py`:
  - убрать ограничение `exports/…` и `_export_target` (BUG-105-логика);
  - обновить help;
  - обновить диагностики в `references/diagnostics.md` через генератор.
- [ ] Удалить файлы:
  - `projects/todoc/exports/rasa-glossary.md`;
  - `projects/shop-demo/exports/*.md` (4 файла);
  - тип `doc_types/export/`.
- [ ] Переписать ссылки и тексты:
  - todoc и shop-demo HOME и README;
  - `state/13`, `state/19`;
  - `user/howto/interop-export.md`, `specs/interop-trace/spec.md`;
  - `references/cli/interop.md`, `notes/agent-contract.md`;
  - планы `code-documentation-sdd.md` и `web-panel-php-js-over-cli.md` (только упоминания).

  Примеры вывода вставить фрагментами в howto.
- [ ] Гейт пакета, коммит.

### Задача 1. Реестры: тип `explanation`, связи v2

- [ ] `doc_types/explanation/`:
  - секции `## Вопрос`, `## Короткий ответ`, `## Объяснение`, `## Связанные требования`;
  - промпты create и edit;
  - перевести 6 документов `user/explanation/*` со `state_doc` на `explanation`.
- [ ] Поля связей v2 во всех 21 `relation_type`. Новые `refines`, `explains`, `decided_by`, `covers`.
- [ ] Тесты загрузки реестра; `types list --kind relation_type` показывает `inverse`.

### Задача 2. Рёбра из Markdown и сшивание обратных

- [ ] Тест-контракт: fm `relations:` и `covers:` дают рёбра в `relations.json` с `source_path *.md`.
      Нарушение `source_types`, `target_types` или `target_condition` даёт диагностику
      `relation.endpoint_invalid` или `relation.condition_failed`.
- [ ] Индексатор пишет рёбра. `relations tree` показывает обратные под их именами.
- [ ] Перевести `covers:` в 15 планах. Добавить `covers` планам и изменениям без него (сейчас 18).

### Задача 3. Формат спеки v3 и извлечение требований

- [ ] Валидатор v3 (§4.2) — диагностики:
  - `spec.requirement_id_missing`;
  - `spec.requirement_no_normative`;
  - `spec.requirement_no_scenario`;
  - `spec.requirement_too_long`;
  - `spec.ears_pattern` (warn).
- [ ] Генератор извлекает `requirement` из спек (П2). Ручные поля берутся из `<!-- req: … -->`.
      `statement` — производная.
- [ ] Миграционный скрипт v2 → v3:
  - id в заголовке;
  - сценарии внутрь требований;
  - `rev=1`.
- [ ] Прогнать на 14 спеках todoc. Недостающие сценарии дописать вручную, по одному на требование.

### Задача 4. Тесты и код → требования

- [ ] Маркер `req` в pytest и `targets:` в спеках.
- [ ] Генератор выводит рёбра:
  - `verifies` на уровне теста (поле `facts.tests[].reqs`);
  - `implements` по `targets`;
  - `emits` по `emitted_in`;
  - `configures` по `read_in`.
- [ ] Расставить маркеры по 114 существующим связям `acceptance` и удалить текстовые
      `acceptance`.

### Задача 5. Профиль покрытия и проверка в `validate`

- [ ] `coverage.json` (§4.4) для 5 проектов: todoc — строгий, core/skill-manager/session-mining —
      `warn`, shop-demo — `off`, кроме `normative_outside_specs`.
- [ ] `validate` и отчёт `coverage` в обе стороны. Проверка `rev` и диагностика
      `coverage.revision_mismatch`.

### Задача 6. Перенос контента todoc по слоям

- [ ] Таблица переноса 19 документов `state/` (§4.1): что уходит в спеку, `explanation`,
      архитектуру или справочник, а что остаётся генерируемым обзором. Таблицу утверждает владелец.
- [ ] Перенос по таблице, удаление дублей, ссылки на требования вместо пересказа.
- [ ] Все 108 команд и 387 кодов диагностик todoc привязаны к capability. Недостающие требования
      заводятся в спеках. Все требования, у которых есть код и тест, переводятся в `active`.
- [ ] Решение по `spec show` (§4.5 п. 2): команда или существующий `docs read`.

### Задача 7. Точки входа и навигационный скил

- [ ] Генератор `INDEX.md` для 5 проектов; `--check` в гейте.
- [ ] Сократить AGENTS.md до ≤150 строк, детали перенести в скилы.
- [ ] Скил `todoc-navigate` описывает три шага навигации и бюджет. Ссылку на него получают
      AGENTS.md и HOME.

### Задача 8. Бенчмарк ориентации

- [ ] 10 вопросов, например:
  - «какой тест проверяет CAS-запись»;
  - «почему нет LSP»;
  - «что делает `docs move` с якорями».

  Метрики: число вызовов, токены, правильность ответа. Записать результат в `state/15-benchmark.md`
  или в его преемника после задачи 6.
- [ ] Цель — 10/10 за ≤3 вызова и ≤6K токенов. Промахи разобрать, исправить индекс или скил.

## 6. Definition of Done

- Критерии успеха 1–7 выполнены и подтверждены выводом гейта в разделе 8.
- Ресёрч и план связаны рёбрами (`derived_from`/`covers`), а HOME и INDEX ссылаются на оба.
- Скилы `todoc-transitions`, `todoc-navigate` и AGENTS.md описывают новый порядок.
- Полный pytest зелёный; `bug_acceptance --gate` без новых `open`.

## 7. Риски и митигации

| Риск | Митигация |
|---|---|
| Многословие и дубли в спеках (критика Böckeler) | лимит 500 символов на описание; одно поведение на требование; справка генерируется; `normative_outside_specs` |
| Ложное чувство контроля: метки есть, проверки нет | `verifies` только у теста с маркером; `rev` инвалидирует покрытие; бенчмарк задачи 8 |
| Большой разовый перенос `state/` | таблица переноса утверждается владельцем; перенос по одному документу с гейтом |
| Строгий профиль блокирует мелкие правки | быстрый путь П7; строгость — в профиле, `warn` по умолчанию для новых правил |
| Ломается чтение старых спек | v2 читается; валидатор v3 включается профилем |
| Конфликт с веб-панелью | панель читает только CLI JSON; новые поля аддитивны |

## 8. Прогресс и отклонения

- `2026-12-07` — план создан по ресёрчу
  [agent-friendly-product-spec-formats](../.research/agent-friendly-product-spec-formats.md);
  ждёт ответов на П1–П7. Задача 0 решена владельцем: «Удалить файлы и тип».
