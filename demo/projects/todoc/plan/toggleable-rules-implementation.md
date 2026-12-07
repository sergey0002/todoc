---
id: "doc:projects/todoc/plan/toggleable-rules-implementation.md"
title: "Единое скрытие выключенного: флоу, скилы и записи в выборках todoc"
doc_type: plan
lang: ru
created: 2026-12-03
updated: 2026-12-07
status: in_progress
tags: ["plan", "rules", "harness", "skills", "flows", "cli", "disabled"]
related: ["[[toggleable-rules]]", "[[skill-manager]]", "[[agent-flows-implementation]]", "[[agent-contract]]"]
covers: ["doc:projects/todoc/ideas/toggleable-rules.md"]
derived_from: ["projects/todoc/ideas/toggleable-rules.md#section:Переформулировка (решение 4 плана skill-manager, 2026-12-01)@sha256:8c6ddc4e584f4371bbc0cac0854b7db25a456ca0774a5c3e697702effc20b98a"]
---

# Единое скрытие выключенного: флоу, скилы и записи в выборках todoc — план реализации

> **Исполнителю (агенту):** план самодостаточен — читай его, а не историю сессии.
> Работай по задачам сверху вниз; шаги отмечаются чекбоксами (`- [ ]`) в том же
> коммите, который делает шаг. Начинай всегда с первого неотмеченного.
> Каждая задача — отдельный PR в `master` после полного гейта. Закрытие плана и идеи — только по явной фразе пользователя (`--basis`).

**Суть простыми словами:** если флоу, скил или папку выключили, агент не должен натыкаться на них в поиске, списках и деревьях todoc; увидеть выключенное можно одним и тем же флагом во всех командах — `--include-disabled` (всё) или `--disabled-only` (только выключенное, для ревизии).
**Зачем сейчас:** сейчас каждая команда ведёт себя по-своему: поиск по тексту прячет приглушённые скилы, а поиск по фильтрам, список и деревья показывают их как обычные; выключенный флоу виден в списке записей; скил, выключенный в skill-manager, todoc вообще считает включённым. Агент тратит токены на выключенное и может его применить.
**Что получим на выходе:** один модуль правила видимости, два одинаковых флага в восьми командах выборки, пометку выключенного в графе связей, поле `toggle_field` в описании типа записи (для флоу — `enabled`), учёт выключения скилов из профиля skill-manager и выключение целой папки через `.config.json` без переименования.
**Чего ТОЧНО НЕ делаем:** не вводим свой тип документа `rules` и команды `todoc rules …` — правила, их включение и доставку в харнесы уже делает skill-manager (решение 4 его плана); не делаем команды `enable`/`disable` в todoc; не меняем индекс.

**Цель:** единый контракт «выключенное скрыто по умолчанию» для собственных выборок todoc поверх существующих признаков выключения, без новых хранилищ.
**Спека:** [идея toggleable-rules](../ideas/toggleable-rules.md), раздел «Переформулировка»; опоры — [план skill-manager](../../skill-manager/archive/plan/skill-manager.md) (задачи 16–17, решение 4), [план agent-flows](../archive/plan/agent-flows-implementation.md), [контракт агента](../references/agent-contract.md).
**Стек:** Python 3.11+, click; пакет `skill-manager` (уже зависимость todoc) для чтения профиля. Без новых runtime-зависимостей. Coverage — 100 % веток всего `src/todoc`.

## 1. Критерии успеха

1. На демо `docs list`, `docs tree`, `tree`, `docs search` по `--within skills/coding/git` не показывают приглушённый скил `!legacy-deploy`; с `--include-disabled` показывают его с пометкой `disabled: true` (в `table`/`markdown` — префикс `[disabled]`); с `--disabled-only` — только его.
2. Запись `agent_flow` с `enabled: false` скрыта в `records list|query` и `flows tree` без флага и видна с ним; прямое чтение (`records read`, `docs read`, `skills read`) работает всегда и отдаёт признак выключения.
3. Скил, выключенный командой `skill-manager disable skill NAME` (без сужения по роли или цели), скрыт в выборках todoc так же, как приглушённый `!`-папкой; `.config.json` папки с `"enabled": false` скрывает всё её содержимое.
4. `--include-disabled` и `--disabled-only` вместе — отказ `usage.error`; в `meta` ответа — `disabled_mode` и число скрытых `hidden_disabled`, чтобы агент знал о скрытом.
5. `relations graph|tree|search` возвращают те же рёбра, что и раньше; вершины выключенных элементов помечены `disabled: true`.

## 2. Вне скоупа

- Тип `doc_type: rules`, папка `rules/` датасета, `todoc rules list|enable|disable` — заменены skill-manager (`rules/<name>/RULE.md`, `skill-manager rule list --role`, `skill-manager disable rule`).
- Команды включения и выключения в todoc (`docs disable`, `records disable`): флоу выключается правкой поля `enabled` (`records edit`), скил — `skill-manager disable`, папка — правкой `.config.json` + `sync`.
- Колонка `enabled` в индексе и драйвер SQLite (идея `sqlite-storage-drivers`): видимость считается при выборке из уже загруженного снимка.
- Чтение правил хранилища (`RULE.md`) в todoc: агенту сейчас хватает `skill-manager rule list --role R`; адаптер — отдельной задачей, когда появится потребитель в todoc.
- Выключение с сужением по роли или цели (`--role`, `--target` в профиле skill-manager): у todoc нет роли запроса, такие записи не учитываются.
- `context`, `docs links`, `validate`, `stale`: работают по всему датасету как раньше.
- Скрытие вершин в `relations graph|tree|search`: по решению пользователя граф выключенное не прячет, а только помечает (задача 5).

## 3. Глобальные ограничения

- Правила `AGENTS.md` репозитория: навигация через CLI, прямая правка + `todoc sync --apply`, имена файлов — английский kebab-case.
- Конвенция фильтров: не указано = всё включённое; значения через `|`; `all` не допускается.
- Модуль skill-manager автономен (`packages/skill-manager/`): todoc читает его профиль через публичный API (`load_profile`, `Profile.is_disabled`), пакет не меняется.
- Архитектурный тест: `cli.py` и `application/*` не импортируют `todoc.adapters.history.*` и `todoc.application.registry`.
- Эталонные ответы (golden) перегенерировать только осознанно (`TODOC_UPDATE_GOLDEN=1`) и показать разницу в PR.
- Без CI в репозитории; все гейты — локально до коммита.

## 4. Архитектура и файловая карта

Один чистый модуль решает «выключен ли элемент» по уже известным признакам и фильтрует выборку по режиму. Команды получают режим из общего декоратора опций и зовут один фильтр. Источники признака не меняются: путь, поле записи, профиль skill-manager, паспорт папки.

### 4.1. Контракт

| Признак выключения | Где задаётся | Что выключает |
|---|---|---|
| Сегмент пути `!<имя>` | переименование папки (существующий мьют) | всё внутри |
| `"enabled": false` в `.config.json` папки | паспорт папки | всё внутри папки и подпапок |
| Поле, названное в `toggle_field` типа записи, равно `false` | дескриптор `entity_type` (`agent_flow` → `enabled`) | одну запись |
| Скил в `disabled` профиля skill-manager без `role`/`target` | `skill-manager disable skill NAME` | папку скила целиком |
| Паспорт проекта `disabled_harness` | уже работает в мультипроекте | без изменений, остаётся отдельным механизмом |

| Режим | Флаг | Выдача |
|---|---|---|
| `hide` | — (по умолчанию) | только включённое; `meta.hidden_disabled` — сколько скрыто |
| `include` | `--include-disabled` (в `skills tree` и старый `--all`) | всё; у выключенного `"disabled": true` и `disabled_by` (`mute`, `folder`, `field`, `profile`) |
| `only` | `--disabled-only` | только выключенное |

- Команды с флагами: `docs search`, `docs list`, `docs tree`, `tree`, `records list`, `records query`, `flows tree` (уже есть `--include-disabled`, добавляется `--disabled-only`), `skills tree`.
- Прямое чтение по id или пути не фильтруется: `docs read`, `records read`, `skills read` добавляют `disabled: true` и `disabled_by`, если элемент выключен.
- `flows step` по-прежнему отказывает выключенному флоу (`flows.disabled`); теперь он учитывает и выключенную папку.
- Ключ `disabled` появляется только у выключенных элементов — у включённых ответ не меняется (меньше правок эталонов).
- Граф связей (`relations graph|tree|search`) ничего не прячет и флагов не получает: вершина выключенного элемента приходит с `disabled: true` и `disabled_by` (решение пользователя 2026-12-03).

### 4.2. Модуль `application/visibility.py`

- `DISABLED_MODES = ("hide", "include", "only")`.
- `disabled_reason_for_path(rel_path, *, disabled_folders, disabled_skill_dirs) -> str | None` — `mute`, `folder`, `profile` или `None`.
- `disabled_reason_for_record(record, descriptor, **path_args) -> str | None` — сначала путь, затем `toggle_field`.
- `select(items, mode, reason_of) -> tuple[list, int]` — отфильтрованные элементы (с пометкой в режимах `include`/`only`) и число скрытых.
- `disabled_folders(folder_configs) -> set[str]` — папки с `enabled: false`.
- Декоратор `disabled_options` в `cli.py` рядом со `scope_options`: два флага, взаимоисключение → `usage.error`, отдаёт `mode`.
- Профиль: `profile_disabled_skill_dirs(vault_root, skills) -> set[str]` в `application/skills.py` — имена из `Profile.disabled` с `kind == "skill"`, `role is None`, `target is None` → папки скилов; битый профиль — предупреждение `skills.profile_invalid`, выборка не падает.

### 4.3. Карта файлов

- Create: `src/todoc/application/visibility.py`.
- Modify: `src/todoc/application/search.py:181-184` (жёсткое скрытие `!` → режим), `src/todoc/application/related_search.py:208` (`project_node`: пометка выключенного), `src/todoc/cli.py` (декоратор и восемь команд, `docs read`, `records read`, `skills read`, `flows step`), `src/todoc/application/tree_projection.py`, `src/todoc/application/skills.py` (профиль), `src/todoc/application/folder_config.py` (`enabled` в `_KNOWN_FIELDS`, проверка типа), `src/todoc/typing_system/descriptors.py` (ключ `toggle_field` у `entity_type`, проверка: поле есть в схеме и булево), `src/todoc/data/agent_flow/type.json` и `demo/.todoc/entity_types/agent_flow/type.json` (`"toggle_field": "enabled"`).
- Modify: `docs/state/03-cli-reference.md`, `docs/state/04-config-and-types.md` (`toggle_field`, `enabled` в `.config.json`), `docs/state/cli.md` (генерируется), копии `demo/state/`, `demo/references/agent-contract.md`, `demo/skills/docs/todoc-docs/SKILL.md` и шпаргалка, `demo/skills/process/flow-runner/SKILL.md`, раздел «Связь с выпущенным CLI» идеи.
- Test: `tests/unit/test_visibility.py`, `tests/cli/test_disabled_selection.py`, эталоны `tests/cli/test_skills_characterization.py` (если затронуты), `tests/unit/test_agent_flows.py` (дескриптор `toggle_field`), `tests/unit/test_folder_config.py`, `tests/unit/test_validator_folder_config.py`.

## 5. Задачи

### Задача 1: правило видимости и общие флаги

**Файлы:** Create `src/todoc/application/visibility.py`; Modify `src/todoc/cli.py` (декоратор); Test `tests/unit/test_visibility.py`.

**Интерфейсы:** Produces функции §4.2 и декоратор `disabled_options`.

- [x] **Шаг 1: падающие тесты:** причины `mute` (сегмент `!` на любой глубине), `folder` (папка и подпапки, соседняя папка с тем же префиксом не задета), `profile`, `field` (`toggle_field` есть/нет у типа, значение `false`/`true`/отсутствует); `select` во всех трёх режимах с подсчётом скрытых и пометками; взаимоисключение флагов.
- [x] **Шаг 2:** реализация §4.2.
- [x] **Шаг 3:** гейт модуля (100 % веток); PR вместе с задачей 2.

### Задача 2: документы — `docs search|list|tree`, `tree`, `docs read`

**Файлы:** Modify `src/todoc/application/search.py`, `src/todoc/application/tree_projection.py`, `src/todoc/cli.py`; Test `tests/cli/test_disabled_selection.py`.

- [x] **Шаг 1: падающие тесты** на копии демо: три режима для каждой команды на `skills/coding/git/!legacy-deploy`; `meta.disabled_mode` и `hidden_disabled`; `table`/`markdown` с `[disabled]`; `docs read` выключенного отдаёт `disabled: true`; `--disabled-only` вместе с `--within` и `--doc-type`.
- [x] **Шаг 2:** реализация; прежнее жёсткое скрытие в `search.py` становится режимом `hide`.
- [x] **Шаг 3:** эталоны: прогон, разбор разницы, перегенерация только ожидаемых; полный гейт; PR.

### Задача 3: записи и флоу — `toggle_field`, `records list|query|read`, `flows tree|step`

**Файлы:** Modify `src/todoc/typing_system/descriptors.py`, `agent_flow/type.json` (пакет и демо), `src/todoc/cli.py`; Test `tests/cli/test_disabled_selection.py`, `tests/unit/test_agent_flows.py`.

- [x] **Шаг 1: падающие тесты:** `toggle_field` принимается у `entity_type`, отвергается у `doc_type`; поле не из схемы или не булево — диагностика `check-config`; выключенный флоу скрыт в `records list --entity-type agent_flow` и `records query`, виден с флагом; `flows tree --disabled-only`; `records read` отдаёт `disabled_by: field`; флоу в выключенной папке — `flows.disabled` в `flows step`.
- [x] **Шаг 2:** реализация.
- [x] **Шаг 3:** полный гейт; PR.

### Задача 4: скилы и папки — профиль skill-manager и `.config.json`

**Файлы:** Modify `src/todoc/application/skills.py`, `src/todoc/application/folder_config.py`, `src/todoc/cli.py` (`skills tree|read`); Test `tests/cli/test_disabled_selection.py`, `tests/unit/test_folder_config.py`, `tests/unit/test_validator_folder_config.py`.

- [ ] **Шаг 1: падающие тесты:** профиль с `disabled: [{kind: skill, name: X}]` скрывает скил X в `skills tree` и во всех выборках задачи 2; запись с `role` или `target` не скрывает; битый профиль — предупреждение, выборка работает; `skills tree --all` = `--include-disabled`; `.config.json` с `"enabled": false` скрывает содержимое; `"enabled": "no"` — диагностика паспорта.
- [ ] **Шаг 2:** реализация.
- [ ] **Шаг 3:** полный гейт; PR.

### Задача 5: пометка выключенного в графе связей

**Файлы:** Modify `src/todoc/application/related_search.py` (`project_node`), `src/todoc/cli.py` (`relations graph|tree`); Test `tests/cli/test_disabled_selection.py`, `tests/unit/test_related_search.py`.

- [ ] **Шаг 1: падающие тесты:** на копии демо с выключенным флоу и приглушённым скилом `relations search --from <флоу>` и `relations graph|tree` дают прежние рёбра; у вершины выключенного — `disabled: true`, `disabled_by`; у включённых вершин ключа нет; число рёбер не изменилось.
- [ ] **Шаг 2:** реализация через `visibility.disabled_reason_for_path|record` (задача 1).
- [ ] **Шаг 3:** полный гейт; PR.

### Задача 6: документация, скилы и полевой прогон

- [ ] **Шаг 1:** разделы в `docs/state/03` и `04`, контракт агента («выключенное скрыто; ревизия — `--disabled-only`»), скил `todoc-docs` и шпаргалка, `flow-runner` (отказ `flows.disabled` и флаг), раздел «Связь с выпущенным CLI» идеи; `render_cli_reference.py`, `refresh_demo_state.py`, `sync --apply`.
- [ ] **Шаг 2:** полевой прогон на копии демо: выключить флоу (`records edit`), скил (`skill-manager disable skill`), папку (`.config.json`) → выборки без флага пусты, с флагом видны → включить обратно; вывод — в §8.
- [ ] **Шаг 3:** полный гейт; PR; отчёт пользователю с предложением закрыть план и идею.

## 6. Definition of Done

- [ ] Критерии §1.1–1.4 подтверждены командами, вывод — в §8.
- [ ] Полный гейт: pytest, 100 % веток, `check-config`, `validate --all` = 0, `linkcheck` (демо и репозиторий) = 0, `stale` = 0, `render_cli_reference --check`, `refresh_demo_state --check`, `bug_acceptance --gate`, `git diff --check`.
- [ ] Счётчики команд README и `docs/state/02` не меняются (новых команд нет — только опции).
- [ ] Пакет `skill-manager` не изменён; его тесты зелёные.

## 7. Риски и митигации

| Риск | В × В | Митигация |
|---|---|---|
| Смена поведения по умолчанию: `docs list|tree` и `tree` перестают показывать приглушённые скилы | В × С | Это и есть цель идеи; `meta.hidden_disabled` показывает, что скрыто; запись в контракте агента и в отчёте пользователю |
| Массовая перегенерация эталонов скрывает настоящую регрессию | С × В | Разбор разницы по каждому эталону; ключ `disabled` только у выключенных — у включённых ответ прежний |
| Чтение профиля skill-manager на каждую выборку замедляет команды | Н × С | Профиль — один маленький JSON; читается только когда в датасете есть хранилище скилов |
| Выключенная папка прячет документ, на который ведут ссылки | С × С | `validate`, `linkcheck`, `stale`, `relations` работают по всему датасету; прямое чтение не фильтруется |
| Расхождение с `disabled_harness` паспорта проекта | Н × С | Механизмы не смешиваются: паспорт проекта — окно мультипроекта, новое правило — видимость в выборках; оба описаны в `docs/state/04` |

## 8. Прогресс и отклонения

### 8.0. Ход работ

План создан 2026-12-03 по просьбе пользователя «далее … Отключаемые правила (`toggleable-rules`) создай планы подготовь их аудит подготовь их к реализации».

- 2026-12-03 — задачи 1–2 одним PR. `application/visibility.py` (функции §4.2 и `disabled_mode`), декоратор `disabled_options` и помощник `_disabled_reason` в `cli.py`; `docs search|list|tree`, `tree` получили три режима, `meta.disabled_mode` и `hidden_disabled`; `docs read` помечает выключенное; `table`/`markdown` печатают `[disabled]`; режим входит в курсор (`["disabled", mode]` добавляется только вне `hide`, курсоры `hide` не меняются). Тесты: `tests/unit/test_visibility.py` (23), `tests/cli/test_disabled_selection.py` (18). Отклонения: (1) тесты задачи 2 идут на маленьком наборе с `skills/coding/git/!legacy-deploy`, а не на копии демо — копия демо долго индексируется, а признак тот же; (2) жёсткое скрытие в `search.py` стало параметром `disabled_mode` у `search_documents` (по умолчанию `hide`, SDK не меняется); (3) в `FolderConfig` добавлено поле `enabled` (по умолчанию `true`), чтение из `.config.json` — в задаче 4; (4) `hidden_disabled` в `docs tree` и `tree` считает и папки, и файлы; (5) эталоны `skills tree` не затронуты — команда меняется в задаче 4.
- 2026-12-03 — задача 3 (полевой прогон флоу `agent_flow:dev-lifecycle`, выбор пользователя «Следующая задача выключаемых правил»; запись `task:toggleable-rules-t3-records-flows`, `stage: verified`). `toggle_field` у `entity_type` (проверка `check-config`: булево поле схемы, иначе `config.invalid_schema`; у `doc_type` — `config.unknown_field`), `"toggle_field": "enabled"` у `agent_flow` в пакете и демо; `records list|query` и `flows tree` получили три режима (`flows tree` — общий декоратор вместо своего `--include-disabled`, `meta.scope.include_disabled` сохранён); `records read` помечает; `flows step` отказывает и по `!`-пути; подсказка `flows.available` пропускает выключенные по любому признаку. Тесты: `tests/unit/test_agent_flows.py` (+2), `tests/cli/test_disabled_selection.py` (+5). Отклонения: (1) «флоу в выключенной папке» проверен на `!`-папке — чтение `enabled` из `.config.json` в задаче 4; (2) исправлена описка §2: пометка в графе — задача 5, не 6; (3) плану поставлен статус `in_progress` (шаг `make-tasks` флоу).

### 8.1. Аудит идеи против кода (2026-12-03)

| # | Утверждение идеи | Факт в коде и демо | Решение в плане |
|---|---|---|---|
| B1 | Нет типа `rules`, класть правила некуда | Правила уже есть в skill-manager: `rules/<name>/RULE.md`, `skill-manager rule list --role`, `disable|enable rule`, проекция в харнесы (задачи 16–17 плана skill-manager закрыты) | Тип `rules` и `todoc rules` не делаем (§2) |
| B2 | У флоу нет переключателя | У `agent_flow` есть поле `enabled`; `flows tree` скрывает выключенные и знает `--include-disabled`; `flows step` отказывает (`flows.disabled`); подсказка `flows.available` их пропускает | Обобщаем через `toggle_field`, добавляем `--disabled-only` |
| B3 | Выключенное видно в `records list|query` | Подтверждено по коду: `query_records` (`application/query.py`) поле `enabled` не смотрит, выключенный флоу попадёт в `records list --entity-type agent_flow` | Задача 3 |
| B4 | Мьют `!` работает в `skills tree` (`--all`) и `docs search` | `docs search` с `--query` прячет `!` всегда и без флага показа, а `docs search` только по фильтрам (`--within skills/coding/git`) его показывает; `docs list`, `docs tree` и `tree` показывают `skills/coding/git/!legacy-deploy` как обычный (проверено на демо) | Задача 2: единый режим во всех четырёх |
| B5 | Мьют меняет путь и ломает ссылки | Верно для `!`; у паспорта папки поля `enabled` нет (`_KNOWN_FIELDS`) | `"enabled": false` в `.config.json` — выключение без переименования (ответ «да» из открытого вопроса идеи), задача 4 |
| B6 | (не в идее) | todoc учитывает `!` и паспорт проекта `disabled_harness`, но не профиль skill-manager: скил, выключенный `skill-manager disable skill`, в todoc виден | Задача 4: читать профиль через публичный API пакета |
| B7 | Колонка `enabled` в индексе SQLite | Драйвера SQLite нет (открытая идея); выборки идут по снимку в памяти | Видимость считается при выборке (§2) |
| B8 | `docs read`/`records read` читают всегда, но с признаком | Признака нет | Задачи 2–4: `disabled`, `disabled_by` в ответе чтения |
| B9 | Скрывать выключенное в графе связей | Скрытие меняет контракт и эталоны `relations graph|tree|search` | Решение пользователя: не скрывать, помечать (задача 5) |

### 8.2. Аудит плана

| Проверка | Итог |
|---|---|
| Каждый критерий §1 покрыт задачей | §1.1 — задача 2; §1.2 — задача 3; §1.3 — задача 4; §1.4 — задачи 1–2; §1.5 — задача 5; полевой прогон — задача 6 |
| Новые коды | `skills.profile_invalid` (предупреждение) — подсказка в `guidance/ru.json`; остальное — существующие `usage.error`, `flows.disabled` |
| Счётчики команд | Не меняются (108/38/21) |
| Владение правилами | Соответствует решению 4 плана skill-manager; пакет не меняется |
| Граф связей | Решение пользователя 2026-12-03: «Показывать, но помечать „выключено“» — задача 5 |
| Готовность к реализации | Задачи 1–6 исполнимы сразу, открытых вопросов нет |
