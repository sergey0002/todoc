---
id: "doc:projects/todoc/plan/agent-friendly-product-spec.md"
title: "Агентно-дружественная спецификация продукта: слои папок idea → plan → state + research + audit, проверенный state, трассировка и единое полное покрытие"
doc_type: plan
lang: ru
created: 2026-12-07
updated: 2026-12-07
status: "active"
status_basis: "Создан по запросу владельца (2026-12-07): «сделаем полноценный ресёрч… и подготовим план по новым форматам файлов и связей». Редакция 2 — по ответам владельца на П1–П7: «какой к чертям генератор» (П2), П3 и П4 — да, «одинаково для всех, полное покрытие» (П5), «нет, у нас же cli есть» (П6), П7 — решить по документации и целям todoc; state — только реализованное и сверенное с кодом, добавить типы папок research и audit. Удаление exports/ решено владельцем («Удалить файлы и тип»)"
tags: ["plan", "sdd", "spec", "state", "audit", "traceability", "relations", "agent-docs"]
related: ["[[agent-friendly-product-spec-formats]]", "[[code-documentation-sdd]]", "[[agent-contract]]", "[[constitution]]"]
---

# Агентно-дружественная спецификация продукта — план (редакция 2)

> **Исполнителю (агенту):** план самодостаточен. Основание и обзор практик —
> [ресёрч](../.research/agent-friendly-product-spec-formats.md) (§4 и §4.1 «Пересмотр»). Задачи
> идут сверху вниз; шаг отмечается чекбоксом в том же коммите, который его делает.
> **Статус — на согласование.** Задача 0 (удаление `exports/`) решена владельцем и может идти
> сразу. Задачи 1–9 стартуют после ответов на В1–В4 (§ «Решения владельца»).

## Что такое todoc и откуда берётся этот план

Редакция 2 опирается на документы самого датасета, а не на внешние образцы.

- **Продукт** ([конституция](constitution.md) §1–2, [обзор](../state/01-overview.md)): переносимая
  папка типизированных файлов и CLI-контракт для агента. Файлы — истина (P1), индекс — производная.
  Типы, правила и связи — декларативные данные (P3). Измерения `format` / `doc_type` / `dir_type` /
  `entity_type` / `relation_type` не смешиваются (P4). Запись идёт только review-first (P6).
  Ответ CLI ограничен по объёму (P7). Связи явные и проверяемые (P9). CLI — контракт, скил —
  диалог (P11).
- **Триада папок** ([идея type-naming-and-state-dir](../archive/ideas/type-naming-and-state-dir.md),
  задача 6 [плана таксономии](../archive/plan/todocignore-state-and-archive-taxonomy.md)):
  - `idea` — возможное будущее;
  - `plan` — утверждённый переход;
  - `state` — факт AS-IS, «только то, что реально работает сегодня».

  Закрытие плана обязано обновить `state/`. На вопрос «как это работает сейчас» агент отвечает
  через `tree --dir-type state` и `docs search --within …/state`.
- **Жизненный цикл разработки** ([флоу dev-lifecycle](../flows/agent/dev-lifecycle.md)):
  `idea-prep` → `folderize` → план → `plan-audit` (дрейф мира) → задачи → `task-exec` (TDD,
  100% ветвей) → сверка полноты → `doc-sync` → закрытие по фразе владельца → «обнови `state/`, HOME
  и счётчики».
- **Движок изменений** (`change open|validate|apply|verify|archive|revert`,
  `src/todoc/application/changes.py`) уже есть. В папке `changes/<id>/` лежат `proposal.md`,
  `tasks.md` и дельты `doc_type: delta` с операциями `## ADDED|MODIFIED|REMOVED: <якорь>`.
  - `validate` проверяет применимость дельты к живому файлу: цель существует, якорь найден,
    `base_hash` совпал.
  - `apply` выполняет bundle-транзакцию.
  - `verify` детерминированно проверяет три измерения:
    - completeness — задачи закрыты;
    - correctness — якоря дельт есть в цели;
    - coherence — новых диагностик нет.
- **Дрейф** ловит `stale`. Документ с якорем `derived_from` на `#/facts` записи `code_module`
  становится устаревшим, когда `gen_code_docs.py` обновляет факты после изменения кода.
- **Навигация уже есть в CLI:** `tree`, `docs tree|list|search|read --section`, `explain-path`,
  `types prompt`, `relations tree --from requirement:… --depth 2`. Последний вызов уже показывает
  путь «требование → capability → модули `implements` → тесты `verifies`».

**Что не так сейчас** (срез 2026-12-07, проверено по индексу):
1. `state/` содержит непроверенное и чужое:
   - `11-known-issues` — ручная копия реестра багов;
   - `15-benchmark` — результат измерения (это аудит);
   - `16-leftovers-report` — TO-BE (это план или идеи).
   - Есть и прямой дрейф: заголовок `03-cli-reference` говорит «27 команд», а листовых команд 108.
2. Второй канон AS-IS — `specs/`: 14 спек в статусе `draft` и 71 запись `requirement` в статусе
   `proposed`. Их собрали скрипты `mkspec.py`/`importdocs.py`, по коду их никто не сверял.
3. В `plan/` лежат не планы: `constitution`, `competitive_analysis`, `implementation_plan`.
4. Шесть `user/explanation/*` имеют `doc_type: state_doc`, но лежат вне `state/`.
5. Аудиты разбросаны:
   - `archive/audits/` без типа папки;
   - `.research/comparative-audit.md`;
   - `archive/plan/audit-implementation.md` с `doc_type: audit_report` в папке `plan`.

   Типа папки `audit` нет.
6. Тип папки не может ограничить допустимые типы документов: в описателе `dir_type` нет такого
   ключа (`descriptors.py:110`). Поэтому правило «в `state` только `state_doc`» ничем не
   проверяется.

## Решения владельца (редакция 1 → 2)

| # | Вопрос | Решение |
|---|---|---|
| П1 | Что делать со `state/` | Слои папок `idea` → `plan` → `state` + `research` + `audit` (§4.1). В `state` — только реализованное и сверенное с кодом. |
| П2 | Откуда берутся записи `requirement` | **Без генератора.** Агент пишет и проверяет требования руками по коду, CLI и тестам. Результат сверки фиксирует аудит. |
| П3 | Ревизия требования | **Да.** Поле `rev`; рост `rev` инвалидирует рёбра `implemented_by`/`verifies` со старой ревизией. |
| П4 | Ссылки тестов и кода | **Да.** Маркер `@pytest.mark.req("<id>", rev=N)` у теста или модуля тестов, `targets:` у спеки. |
| П5 | Строгость покрытия | **Одинаково для всех проектов, полное покрытие, `error`.** Профилей нет. |
| П6 | Точки входа | **Нет `INDEX.md` и нет перекройки AGENTS.md** — навигация через CLI. Найденные пробелы CLI оформляются баг-репортами. Скил `todoc-navigate` — только последовательность вызовов CLI (В4). |
| П7 | Обязательность `change` | Выведено из документации (§4.6): поведение меняется через план; в `state` оно попадает только дельтой `change`, которая применяется после кода и тестов. |

**Открытые вопросы к владельцу:**

| # | Вопрос | Варианты | Рекомендация |
|---|---|---|---|
| В1 | Где живут спеки возможностей | **A.** Внутри `state`: `state/<capability>/spec.md`; тип папки `specs` выводится из оборота. **B.** `specs/` остаётся отдельной папкой, но подчиняется тем же правилам, что `state` | **A**: один дом для AS-IS. Спека — нормативная часть того же факта |
| В2 | Куда переносить не-планы из `plan/` | `competitive-analysis` → `.research/`; `constitution` → зарезервированная папка `constitution/`; `implementation-plan` (план MVP) → `archive/plan/`, если MVP закрыт | как в варианте; архив — только по фразе владельца |
| В3 | Куда уходят TO-BE-фразы, не подтверждённые кодом при сверке | **A.** Удаляются, а в аудите остаётся строка с основанием. **B.** Уходят в идею или в план (`proposed`-требование в дельте `change`) | **B**, если это ещё нужно продукту; иначе **A** |
| В4 | Скил `todoc-navigate` | **A.** Нужен: 5–7 шагов CLI под типовые вопросы. **B.** Не нужен: хватит раздела в `agent-contract` | **A**, коротко |

## 1. Критерии успеха

1. **Слои папок.** Типы папок `idea`, `plan`, `state`, `research`, `audit` и `archive` имеют
   содержательные описания. Каждый тип объявляет `allowed_doc_types`. `validate` даёт `error`
   `folder.doc_type_not_allowed` на документ чужого типа. В todoc таких нарушений 0.
2. **State = только проверенное.** В папках `state` нет статусов `draft` и `proposed`.
   - У каждого `state_doc` и `spec_doc` в `state` есть блок `verified` (коммит, дата, аудит) и якоря
     `derived_from` на факты модулей, которые он описывает.
   - У каждого `active`-требования есть `verified` с текущим `rev`.
   - `stale` по `state` = 0.
3. **Ручная сверка.** Каждое из 71 требования и каждый документ `state/` сверены руками. Итог лежит
   в аудите `audits/state-verification-2026-12.md`: строка на каждое утверждение (вердикт,
   доказательство «код / тест / проба CLI», действие).
4. **Трассировка (П3, П4).** У 100% `active`-требований есть рёбра `implemented_by` (модуль или
   команда) и `verified_by` (тест с маркером `req` того же `rev`). Рост `rev` без обновления рёбер
   даёт `error` `requirement.revision_mismatch`.
5. **Полное покрытие одинаково для всех (П5).** `validate --all` даёт `error` в каждом проекте:
   - на `active`-требование без реализации или теста;
   - на `code_module` или `cli_command` без `active`-требования;
   - на `test_suite` без маркера `req`.

   В todoc, skill-manager и session-mining нарушений 0. В проектах без кода (core, shop-demo)
   правило выполняется тривиально.
6. **Изменения через `change` (П7).** Флоу `dev-lifecycle` и скилы `todoc-plan`,
   `todoc-transitions` описывают путь из §4.6. Закрытие плана, который меняет поведение, без
   применённой дельты в `state` даёт `error` `plan.state_not_updated`.
7. **Экспорты.** Ни одного каталога `exports/`, тип `export` удалён, `interop export` по
   умолчанию пишет в stdout.
8. **Навигация CLI.** Бенчмарк ориентации (задача 9) — 10/10 вопросов только вызовами CLI, ≤3
   вызова и ≤6K токенов на вопрос.
9. **Гейт зелёный:**
   - `validate` 0, linkcheck 0, `stale` 0 ×5;
   - `gen … --check` чисто;
   - pytest зелёный;
   - `bug_acceptance --gate` без новых `open`.

## 2. Вне скоупа

- Генерация требований или спек из кода и обратно (spec-as-source). Текст требований пишет агент
  руками (П2). `gen_code_docs.py` по-прежнему пишет только факты кода: команды, коды, модули,
  настройки, тесты.
- `INDEX.md`, llms.txt-карты и перекройка AGENTS.md/HOME (П6).
- Профили строгости по проектам (П5).
- Формальные DSL (SDoc, ReqIF, Structurizr DSL). Диаграммы остаются Mermaid.
- Веб-панель — отдельный план `web-panel-php-js-over-cli.md`.

## 3. Глобальные ограничения

- Файлы — истина, индекс — производная (ADR-0001). Новые поля и рёбра живут в файлах и проверяются
  `validate`.
- Запись — review-first (предпросмотр → `--apply --if-hash`) или прямая правка + `sync`.
- **Гейт всегда зелёный, без временных профилей.** Каждая новая проверка входит одним коммитом с
  контентом, уже приведённым к ней. Проверка полного покрытия включается последней (задача 8).
- Нет новых зависимостей; офлайн и детерминизм (ADR-0005).
- Архивация и терминальные статусы — только по фразе владельца (скил `todoc-transitions`).
- Документ в `state` правится только по факту кода. Источник правки — аудит (`derived_from` на
  строку аудита) или применённая дельта `change`.

## 4. Архитектура и файловая карта

### 4.1. Слои папок: вопрос → тип папки → типы документов

| Вопрос агента | Тип папки | Где | `allowed_doc_types` | Допустимые статусы |
|---|---|---|---|---|
| Что можно сделать потом? | `idea` | `ideas/`, `ideas/<slug>/` | `idea` | `captured`, `planned`, `in_progress` (терминальные → `archive/`) |
| Что утверждено к переходу и как его делать? | `plan` | `plan/`, `ideas/<slug>/plan/` | `plan`, `after_plan`, `roadmap` | `active`, `in_progress`, `deferred` (терминальные → `archive/`) |
| Как система работает **сейчас**? | `state` | `state/`, `state/<capability>/` | `state_doc`, `spec_doc` (В1=A) | `active`, `deprecated` |
| Что известно снаружи, какие есть варианты? | `research` | `.research/` | `research_report`, `research_note`, `competitive_analysis` | любые; `done` не архивируется — это справка |
| Совпадает ли факт с кодом, планом, критериями? | `audit` (**новый**) | `audits/`, `<папка-домен>/audits/` | `audit_report` | `active`, `done` |
| Что сделано и закрыто? | `archive` | `archive/` | любые | терминальные |

Остальные типы папок (`specs` — до решения В1, `architecture`, `adr`, `user`, `references`,
`code`, `bugs`, `reports`, `changes`, `flows`, `glossary` …) не меняются. `allowed_doc_types` они
получают тем же механизмом, но только из фактического состава. Это отдельный шаг задачи 1.

**Правило `state`:**
1. Только `active` или `deprecated`. Документ или требование, не сверенное с кодом, в `state` не
   попадает.
2. У каждого документа блок fm `verified`:
   `verified: {commit: <sha>, date: <YYYY-MM-DD>, by: <агент|человек>, audit: "doc:…#строка"}`.
3. У каждого документа якоря `derived_from` на `#/facts` модулей (`code_module`), которые он
   описывает. Когда код меняется, `gen_code_docs.py` обновляет факты, `stale` помечает документ, и
   агент сверяет его заново. Так работает инвалидация без генератора.
4. Секции `state_doc`: `## Назначение`, `## Реализованное поведение`, `## Контракты и инварианты`
   (по идее type-naming). Секции `spec_doc` — §4.2.

**Правило `audit`.** Отчёт аудита — снимок проверки на коммит. Обязательные секции:
- `## Охват и метод` — что сверяли, на каком коммите, какими командами;
- `## Вердикт`;
- `## Находки` — таблица «утверждение | вердикт | доказательство | действие»;
- `## Действия`.

Секции аудита реализации старого формата (P0/P1/P2) остаются допустимыми через
`any_of_sections`. Перенос:
- `archive/audits/*` получает тип папки `audit` внутри архива;
- `.research/comparative-audit.md` уходит в `audits/`;
- `15-benchmark` уходит в `audits/benchmark.md`.

### 4.2. Формат `spec_doc` v3 (руками, без генератора)

```markdown
---
id: doc:projects/todoc/state/write-sync/spec.md
doc_type: spec_doc
status: active                       # в state только active | deprecated
capability: capability:todoc-write-sync
targets: ["src/todoc/application/write_plan.py", "src/todoc/application/sync.py"]  # владение кодом (П4)
verified: {commit: 1a2b3c4, date: 2026-12-10, by: agent, audit: "doc:projects/todoc/audits/state-verification-2026-12.md"}
derived_from: ["code_module:todoc-application-sync#/facts"]
---
# Write & sync

## Назначение
Одна-две фразы: зачем эта возможность.

## Требования

### Requirement: todoc-write-sync-001 — предпросмотр по умолчанию
Пишущие команды SHALL без `--apply` возвращать предпросмотр с хешем плана и ничего не менять.

#### Scenario: предпросмотр не пишет
- **WHEN** агент вызывает `docs new` без `--apply`
- **THEN** ответ содержит `plan_hash`, а файлы датасета не меняются

## Не цели
## Открытые вопросы
```

- Заголовок требования начинается с id записи `requirement:<id>`. При переименовании заголовка id
  не меняется.
- Требование описывает одно поведение. В нём есть SHALL/MUST и минимум один `#### Scenario:`
  WHEN/THEN, описание — не длиннее 500 символов.
- Отдельных секций «Сценарии», «Пользовательские истории» и «Критерии успеха» нет. Истории и
  критерии — материал плана, а не факта.
- Спеку переводит из v2 в v3 агент вручную, во время сверки (задача 4). Скрипта миграции нет.

### 4.3. Запись `requirement` v2 (руками)

Новые поля:
- `rev` — целое число, начальное значение 1;
- `verified` — как в §4.2;
- обязательное поле `statement`.

Ручные рёбра в `relations`:
- `belongs_to` → capability;
- `implemented_by` → `code_module:…` / `cli_command:…` с `rev`;
- `refines` → requirement;
- `decided_by` → `adr`.

Тексты `acceptance` удаляются: тесты указывают на требование маркером (§4.4).

Проверки `validate`:
- `requirement.statement_drift`: `statement` не совпадает с телом секции требования в спеке.
  Правка текста без правки записи невозможна.
- `requirement.revision_mismatch`: ребро `implemented_by` или маркер теста с другим `rev`.
- `requirement.state_mismatch`:
  - `active` разрешён только при `source_path` в папке `state`;
  - `proposed` — только в дельте `change`, идее или плане.

### 4.4. Тесты и код → требования (П4)

- Маркер теста: `@pytest.mark.req("todoc-write-sync-001", rev=1)` у функции или
  `pytestmark = pytest.mark.req(...)` у модуля тестов. Маркер регистрируется в `pyproject.toml`.
- Существующий `gen_code_docs.py tests` уже собирает факты о тестах. Он дополнительно пишет
  литералы маркеров в `facts.tests[].reqs` записи `test_suite`. Это факт кода, а не генерация
  требований.
- `validate` строит из этих фактов рёбра `verified_by` и проверяет:
  - id существует;
  - `rev` совпадает;
  - требование `active`.
- `targets:` у спеки — ручное владение файлами. `validate` проверяет, что файлы существуют и каждый
  `code_module` из `targets` есть в `implemented_by` хотя бы одного требования capability.

### 4.5. Реестр связей v2 и рёбра из Markdown

Каждый `relation_type/type.json` получает поля:
- `inverse` — имя обратного ребра;
- `source_types` и `target_types` — допустимые типы концов;
- `target_condition` — условие валидности, например `status != deprecated`.

Индекс сшивает обратные рёбра; `relations tree` показывает обе стороны под их именами. Новые
типы связей:
- `refines`;
- `explains`;
- `decided_by`;
- `covers`;
- `implemented_by` — обратное к `implements`;
- `verified_by` — обратное к `verifies`.

Блок fm `relations:` в Markdown даёт типизированные рёбра с `source_path *.md`:

```yaml
relations:
  - {type: explains, target: "requirement:todoc-write-sync-001"}
```

Поле fm `covers:` у плана и `change` превращается в рёбра `covers`. Поле `related:` остаётся
нетипизированной навигацией.

### 4.6. Изменение поведения (П7), выведено из флоу и движка `change`

| Ситуация | Путь | Что попадает в `state` |
|---|---|---|
| Новая или изменённая функция | `dev-lifecycle` «фича»: идея → план (`covers:` — затронутые требования и capability) → `change open` в папке плана → TO-BE-требования пишутся **дельтами** `## ADDED/MODIFIED/REMOVED: Requirement: <id>` на `state/<cap>/spec.md` со статусом `proposed` → `task-exec` (код, тесты с маркером нового `rev`) → `change validate` → `change apply` → записи `requirement`: `rev+1`, `active`, `verified` → `change verify` (+ `validate` с полным покрытием) → закрытие по фразе → `change archive` | только применённая после кода дельта |
| Баг: код разошёлся со `state` | баг-репорт → фикс кода и теста → `state` не меняется (он уже прав) → авто-закрытие репорта | ничего |
| Аудит: `state` разошёлся с кодом | `audit_report` с находкой → прямая правка `state` + `sync`, `verified.audit` указывает на строку аудита; смысл требования изменился → `rev+1` и маркеры тестов | исправленный факт |
| Микро-правка без изменения поведения (рефакторинг, текст) | `dev-lifecycle` «микро»: `task-exec` без `change`; `stale` и `doc-sync` обновляют якоря | ничего или переякорение |

Шаг `close` флоу `dev-lifecycle` получает проверку: план со ссылкой `covers:` на требования
закрывается в `done` только при применённом `change`, иначе `plan.state_not_updated`. Шаг
`completeness` сверяет дельты с кодом: `change verify` + `relations tree` по каждому
затронутому требованию.

### 4.7. Навигация агента — только CLI (П6)

| Вопрос | Вызовы |
|---|---|
| Что todoc умеет сейчас? | `tree --project P --dir-type state` → `docs read --id <спека> --section Требования` |
| Что ДОЛЖНО происходить в X? | `docs search --within projects/P/state "<X>"` → `docs read --section` |
| Какой код и тест это проверяет? | `relations tree --from requirement:<id> --depth 2` |
| Что меняем и почему? | `docs list --doc-type plan --fields id,title,status` → `relations tree --from <план>` (`covers`) |
| Что проверено и когда? | `docs list --dir-type audit` → `docs read --section Находки` |
| Почему папка или файл такого типа? | `explain-path <путь>` |

Пробелы CLI, найденные при сверке и в бенчмарке, оформляются баг-репортами (следующий номер —
BUG-126). Пример: `status` и `relations tree` не принимают `--project`, работает только
`TODOC_PROJECT`.

### 4.8. Файловая карта

| Файл | Изменение | Задача |
|---|---|---|
| `src/todoc/cli.py` (`interop export`) | stdout по умолчанию, `--write` только явный путь | 0 |
| `demo/.todoc/doc_types/export/`, `projects/*/exports/` | удалить | 0 |
| `src/todoc/typing_system/descriptors.py` | ключ `allowed_doc_types` в `dir_type` | 1 |
| `src/todoc/application/validator.py` | `folder.doc_type_not_allowed`; проверки `state` и `requirement`; покрытие | 1, 2, 8 |
| `src/todoc/config.py` (правила 64–74, `DIR_TYPE_DESCRIPTIONS`, `init_dataset`) | зарезервированные `ideas` и `audits`, описания, `audit` | 1 |
| `demo/.todoc/dir_types/{idea,plan,state,research,audit}/type.json`, `rules/*.json` | описания, `allowed_doc_types`, правило `**/audits/*.md` → `audit_report` | 1 |
| `demo/.todoc/doc_types/{state_doc,spec_doc,audit_report}/` | секции, `verified`, промпты | 2 |
| `demo/.todoc/entity_types/requirement/schema.json` | `rev`, `verified`, `implemented_by` | 2 |
| `demo/.todoc/relation_types/*/type.json`, индексатор связей | связи v2, рёбра из fm | 3 |
| `projects/todoc/specs/*` → `projects/todoc/state/<cap>/spec.md` (В1=A) | перенос | 4 |
| `projects/todoc/state/*.md`, `user/explanation/*` | сверка, раскладка, новый тип `explanation` | 4 |
| `projects/todoc/audits/state-verification-2026-12.md` | аудит сверки | 4 |
| `pyproject.toml`, `tests/**` | маркер `req` | 5 |
| `tools/gen_code_docs.py` (`tests`) | `facts.tests[].reqs` | 5 |
| `projects/{skill-manager,session-mining}/state/` | новые `state` и спеки по их коду | 7 |
| `projects/todoc/flows/agent/dev-lifecycle.md`, `records/agent_flows/dev-lifecycle.json`, скилы `todoc-plan`, `todoc-transitions`, `todoc-navigate` | путь §4.6 и навигация §4.7 | 6 |

## 5. Задачи

### Задача 0. Удалить `exports/` и тип `export` (решено владельцем)

- [ ] Тест-контракт:
  - `interop export` без `--write` возвращает текст в `data.result.text`;
  - `--write` внутри датасета отклоняется с `interop.write_inside_dataset`;
  - явный путь вне датасета пишется.
- [ ] `src/todoc/cli.py`: убрать `_export_target` и ограничение `exports/`; обновить help и
      диагностики (справочник — генератором фактов).
- [ ] Удалить файлы:
  - `projects/todoc/exports/rasa-glossary.md`;
  - `projects/shop-demo/exports/*.md` (4 файла);
  - тип `doc_types/export/`.
- [ ] Переписать ссылки и тексты:
  - HOME и README todoc и shop-demo;
  - `state/13`, `state/19`;
  - `user/howto/interop-export.md`, `specs/interop-trace/spec.md`;
  - `references/cli/interop.md`, `notes/agent-contract.md`;
  - упоминания в планах `code-documentation-sdd` и `web-panel-php-js-over-cli`.

  Примеры вывода вставить фрагментами в howto.
- [ ] Гейт, коммит.

### Задача 1. Типы папок: `audit`, описания, `allowed_doc_types`

- [ ] Тест-контракт:
  - `explain-path projects/x/audits` → `dir_type: audit` (на любой глубине, в том числе в архиве);
  - документ `plan` в папке `state` → `error` `folder.doc_type_not_allowed`;
  - тип папки без `allowed_doc_types` ничего не ограничивает (обратная совместимость).
  - JSON-записи (`entity_type`, например задачи в `ideas/<slug>/tasks/`) этим ключом не
    ограничиваются.
- [ ] `descriptors.py`: допустимый ключ `allowed_doc_types` (список; `*` — любые). Проверка в
      валидаторе.
- [ ] `config.py`:
  - зарезервированные правила `ideas` → `idea` и `audits` → `audit`;
  - `DIR_TYPE_DESCRIPTIONS` для `idea`, `plan`, `state`, `research`, `audit`, `archive` по §4.1;
  - `init_dataset` создаёт описатель `audit`.
- [ ] Демо:
  - `dir_types/{idea,plan,state,research,audit}/type.json` с описаниями и `allowed_doc_types`;
  - правило документов `**/audits/*.md` → `audit_report`;
  - секции `audit_report` по §4.1 с `any_of_sections` для старого формата.
- [ ] Разложить нарушителей:
  - не-планы из `plan/` — по В2;
  - `.research/comparative-audit.md` и `archive/plan/audit-implementation.md` — в `audits/` и
    `archive/audits/`;
  - `state/15-benchmark` → `audits/benchmark.md`;
  - `user/explanation/*` → новый `doc_type: explanation` (секции `## Вопрос`, `## Короткий
    ответ`, `## Объяснение`).
- [ ] `allowed_doc_types` для остальных типов папок — по фактическому составу индекса. Нарушений 0.
- [ ] Гейт, коммит.

### Задача 2. Контракт `state` и записи `requirement` v2 (схемы и проверки)

- [ ] Тест-контракт (на временном датасете):
  - `draft` в `state` → `state.unverified_status`;
  - документ `state` без `verified` или без якоря `derived_from` → `state.unverified`;
  - `requirement.statement_drift`, `requirement.revision_mismatch`, `requirement.state_mismatch`.
- [ ] Схемы и шаблоны:
  - `state_doc`: секции §4.1, блок `verified`;
  - `spec_doc` v3 (§4.2);
  - `requirement` v2 (§4.3).
  - Промпты create/edit типов описывают ручную сверку: «прочитай код, найди тест, выполни пробу
    CLI, запиши строку аудита».
- [ ] Проверки включаются в валидатор, но срабатывают только на папки `state` и записи
      `requirement`. До задачи 4 текущий контент todoc живёт в `specs/` и `state/`, и он
      **переводится в задаче 4 до включения**. Поэтому задачи 2 и 4 коммитятся одним пакетом:
      код проверок + перенесённый контент.

### Задача 3. Реестр связей v2 и рёбра из Markdown

- [ ] Тест-контракт:
  - fm `relations:` и `covers:` дают рёбра с `source_path *.md`;
  - нарушение `source_types`, `target_types` или `target_condition` →
    `relation.endpoint_invalid` или `relation.condition_failed`;
  - `relations tree` показывает обратные рёбра под их именами.
- [ ] Поля v2 во всех `relation_type`; новые `refines`, `explains`, `decided_by`, `covers`,
      `implemented_by`, `verified_by`.
- [ ] `covers:` планов и изменений становится рёбрами; планам без `covers` дописать поле.
- [ ] Гейт, коммит.

### Задача 4. Ручная сверка todoc: `specs/` + `state/` → проверенный `state` (П2)

- [ ] Открыть аудит `audits/state-verification-2026-12.md` (коммит базы в `## Охват и метод`).
- [ ] По каждой из 14 спек (по одной capability за коммит):
  1. Прочитать модули из `targets` и связанные команды.
  2. Для каждого требования выполнить пробу CLI на демо или временном датасете и найти тест.
  3. Записать строку аудита: подтверждено, исправлено или не реализовано; доказательство — путь и
     строка кода, имя теста, команда пробы.
  4. Переписать спеку в v3 руками и перенести её в `state/<cap>/spec.md` (В1=A).
  5. Записи `requirement`: `rev: 1`, `active`, `verified`, `implemented_by`, `statement` = текст.
     Неподтверждённое — по В3.
- [ ] По каждому из 19 документов `state/` — та же сверка. Затем раскладка (утверждает владелец
      строкой в аудите):

  | Документ | Действие |
  |---|---|
  | `01-overview`, `README` | слить в `state/README.md` (обзор и оглавление возможностей) |
  | `02-cli-architecture`, `09-storage-and-index` | остаются сквозными `state_doc` после сверки (или `architecture/`, если там дубль) |
  | `03-cli-reference` | сократить до сверенного контракта конверта и кодов выхода; справка остаётся в генерируемых `references/` |
  | `04`–`08`, `10`, `12`, `17`, `18` | сверенное поведение уходит в спеки своих capability, сквозное остаётся `state_doc` |
  | `11-known-issues` | удалить: реестр отдаёт `docs list --doc-type bug_report` (П6) |
  | `13-demo-dataset`, `14-glossary` | оставить после сверки (глоссарий — термины реализованной системы) |
  | `15-benchmark` | → `audits/benchmark.md` (задача 1) |
  | `16-leftovers-report` | TO-BE → строки в идеях или планах (В3), документ удалить |
  | `19-interop-exports` | переписать после задачи 0, затем сверить |

- [ ] Якоря `derived_from` на факты модулей у каждого документа `state`; `stale` = 0.
- [ ] Гейт (с проверками задачи 2), коммит пакета.

### Задача 5. Маркеры тестов и `targets` (П4)

- [ ] Регистрация маркера `req` (`pyproject.toml`, `tests/conftest.py`): неизвестный id в маркере
      роняет сбор тестов.
- [ ] `gen_code_docs.py tests` пишет `facts.tests[].reqs`. `validate` строит рёбра `verified_by` и
      проверяет `rev`.
- [ ] Расставить маркеры руками по итогам сверки задачи 4: тест, указанный доказательством в
      аудите, получает маркер. Старые рёбра `verifies` на уровне файла и тексты `acceptance`
      удалить.
- [ ] Гейт, коммит.

### Задача 6. Путь изменения (П7) во флоу и скилах

- [ ] Флоу `dev-lifecycle`:
  - шаг `change-open` после `make-tasks`, если `covers:` указывает на требования;
  - шаг `state-apply` (`change validate` → `apply` → обновление записей `requirement` →
    `change verify`) перед `doc-sync`;
  - проверка `plan.state_not_updated` в `close`;
  - запись `agent_flow`, `flows check`, `docs flow render`.
- [ ] Скилы:
  - `todoc-plan` — дельты требований в `change`;
  - `todoc-transitions` — закрытие только после `state-apply`;
  - `todoc-navigate` — таблица §4.7 (по В4).
- [ ] Валидатор: `plan.state_not_updated` (план `done` с `covers` на требования без применённого
      `change` или прямой правки по аудиту).
- [ ] Пилот: провести одну реальную мелкую фичу todoc по новому пути (кандидат — задача 0 задним
      числом или первая фича после плана).
- [ ] Гейт, коммит.

### Задача 7. `state` для skill-manager и session-mining

- [ ] Тем же методом, что в задаче 4 (ручная сверка, аудит на проект):
  - capability и спеки по 30 модулям / 23 командам skill-manager и 21 / 13 session-mining;
  - маркеры в их тестах (20 и 9 файлов).
- [ ] Гейт, коммит по проекту.

### Задача 8. Единое полное покрытие (П5) — включение

- [ ] Тест-контракт: в каждом проекте `error` на:
  - `active`-требование без `implemented_by` или `verified_by` текущего `rev`;
  - `code_module` или `cli_command` без требования;
  - `test_suite` без маркера.

  Проектов-исключений и переключателей нет.
- [ ] `gen_code_docs.py coverage` показывает матрицу в обе стороны как отчёт; проверку делает
      `validate`.
- [ ] Включение одним коммитом при 0 нарушений во всех проектах. Гейт, коммит.

### Задача 9. Бенчмарк ориентации через CLI

- [ ] 10 вопросов, отвечать только вызовами CLI по таблице §4.7. Например:
  - «какой тест проверяет CAS-запись»;
  - «почему нет LSP»;
  - «что делает `docs move` с якорями»;
  - «что проверено в последнем аудите».

  Метрики: число вызовов, токены, правильность. Результат записать в `audits/benchmark.md`.
- [ ] Цель — 10/10 за ≤3 вызова и ≤6K токенов. Промахи → баг-репорты CLI или правка скила
      `todoc-navigate`.

## 6. Definition of Done

- Критерии успеха 1–9 выполнены и подтверждены выводом гейта в разделе 8.
- Аудит сверки todoc, skill-manager и session-mining лежит в `audits/` и закрыт (`done`) по фразе
  владельца.
- Флоу `dev-lifecycle`, скилы `todoc-plan`, `todoc-transitions`, `todoc-navigate` и
  `notes/agent-contract.md` описывают слои §4.1 и путь §4.6.
- Ресёрч и план связаны рёбрами (`derived_from` / `covers`).
- Полный pytest зелёный; `bug_acceptance --gate` без новых `open`.

## 7. Риски и митигации

| Риск | Митигация |
|---|---|
| Ручная сверка большая: 71 требование, 19 документов, затем ~51 модуль двух пакетов | одна capability за коммит; аудит — журнал прогресса; задачи 4 и 7 можно продолжать между сессиями через `work_queue` |
| Полное покрытие `error` блокирует работу до конца сверки | проверка включается последней (задача 8), одним коммитом при 0 нарушений; до этого матрица — отчёт `coverage` |
| Маркеры на 3191 тест — тяжело | маркер на модуль тестов (`pytestmark`) достаточен; на функцию — только там, где модуль покрывает разные требования |
| Ложное чувство контроля: метка есть, проверки нет | маркер ставится только на тест, названный доказательством в аудите; `rev` инвалидирует; бенчмарк задачи 9 |
| `state` снова дрейфует | якоря `derived_from` на факты модулей + `stale` в гейте; правка `state` только из аудита или `change` |
| Многословие спек (критика Böckeler) | одно поведение на требование, ≤500 символов; истории и критерии — в плане, а не в `state` |
| Ломается чтение старых спек и ссылки | перенос `docs move` (якоря и ссылки переписываются), linkcheck в гейте |
| Конфликт с веб-панелью | панель читает только CLI JSON; новые поля аддитивны |

## 8. Прогресс и отклонения

- `2026-12-07` — план создан по ресёрчу
  [agent-friendly-product-spec-formats](../.research/agent-friendly-product-spec-formats.md);
  ждёт ответов на П1–П7. Задача 0 решена владельцем: «Удалить файлы и тип».
- `2026-12-07` — **редакция 2** по ответам владельца:
  - П2 — без генератора;
  - П3 и П4 — да;
  - П5 — единое полное покрытие;
  - П6 — без `INDEX.md`, навигация через CLI;
  - П7 — выведено из документации: флоу `dev-lifecycle`, движок `change`, идея
    type-naming-and-state-dir.

  Перед редакцией изучены: конституция; `state/` (01, 11–19); архивные идеи documentation-system,
  type-naming-and-state-dir, dev-lifecycle-flow; планы таксономии, профиля документирования и
  dev-lifecycle; флоу `dev-lifecycle`, `plan-audit`, `doc-sync`; `application/changes.py`; реестры
  типов и правил. Слои переделаны на `idea` → `plan` → `state` + `research` + `audit`. Убраны
  `INDEX.md`, `coverage.json`, генератор требований и скрипт миграции спек. Ждёт ответов на В1–В4.
