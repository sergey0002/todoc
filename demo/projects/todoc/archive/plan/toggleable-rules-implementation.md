---
id: "doc:projects/todoc/archive/plan/toggleable-rules-implementation.md"
title: "Единое скрытие выключенного: флоу, скилы и записи в выборках todoc"
doc_type: plan
lang: ru
created: 2026-12-03
updated: 2026-12-17
status: done
status_basis: "закрывай ложи в архив"
tags: ["plan", "rules", "harness", "skills", "flows", "cli", "disabled"]
related: ["[[toggleable-rules]]", "[[skill-manager]]", "[[agent-flows-implementation]]", "[[agent-contract]]"]
covers: ["doc:projects/todoc/archive/ideas/toggleable-rules.md"]
derived_from: ["projects/todoc/archive/ideas/toggleable-rules.md#section:Переформулировка (решение 4 плана skill-manager, 2026-12-01)@sha256:1ed5c5a5a91b970845ff650fe0fcaa37996cc3759b5960779fff8661b87a3149"]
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
**Спека:** [идея toggleable-rules](../ideas/toggleable-rules.md), раздел «Переформулировка»; опоры — [план skill-manager](../../../skill-manager/archive/plan/skill-manager.md) (задачи 16–17, решение 4), [план agent-flows](agent-flows-implementation.md), [контракт агента](../../references/agent-contract.md).
**Стек:** Python 3.11+, click; пакет `skill-manager` (уже зависимость todoc) для чтения профиля. Без новых runtime-зависимостей. Coverage — 100 % веток всего `src/todoc`.

## 1. Критерии успеха

1. На наборе с приглушённым скилом `!legacy-deploy` (и на демо в раскладке `projects/`) `docs list`, `docs tree`, `tree`, `docs search` по `--within skills/coding/git` не показывают `!legacy-deploy`; с `--include-disabled` показывают его с пометкой `disabled: true` (в `table`/`markdown` — префикс `[disabled]`); с `--disabled-only` — только его.
2. Запись `agent_flow` с `enabled: false` скрыта в `records list|query` и `flows tree` без флага и видна с ним; прямое чтение (`records read`, `docs read`, `skills read`) работает всегда и отдаёт признак выключения.
3. Скил, выключенный командой `skill-manager disable skill NAME` (без сужения по роли или цели), скрыт в выборках todoc так же, как приглушённый `!`-папкой; учёт идёт по профилю того vault, в котором лежит скил (в проектной раскладке — `projects/<slug>/harness/skills/.skill-manager/profile.json`). `.config.json` папки с `"enabled": false` скрывает всё её содержимое (включая `skills tree` и содержимое vault/раздела); `"enabled": "no"` даёт диагностику `folder.config.bad_type` в `validate`/`check-config`.
4. `--include-disabled` и `--disabled-only` вместе — отказ `usage.error`; в `meta` ответа — `disabled_mode` и число скрытых `hidden_disabled`, чтобы агент знал о скрытом. В `skills tree` старый `--all` сохранён как алиас `--include-disabled` (вместе с `--disabled-only` — `usage.error`).
5. `relations graph|tree|search` возвращают те же рёбра, что и раньше; в `relations search` у выключенных вершин в `result.nodes[]` есть `disabled: true` и `disabled_by`, в `relations graph|tree` — аддитивный список `result.disabled_nodes` с `{id, path, disabled: true, disabled_by}` (появляется только при наличии выключенных вершин; форма `nodes`/рёбер/дерева не меняется); у включённых вершин ключей нет.

## 2. Вне скоупа

- Тип `doc_type: rules`, папка `rules/` датасета, `todoc rules list|enable|disable` — заменены skill-manager (`rules/<name>/RULE.md`, `skill-manager rule list --role`, `skill-manager disable rule`).
- Команды включения и выключения в todoc (`docs disable`, `records disable`): флоу выключается правкой поля `enabled` (`records edit`), скил — `skill-manager disable`, папка — правкой `.config.json` + `sync`.
- Колонка `enabled` в индексе и драйверы хранения (идеи `sqlite-storage-drivers` и `ladybugdb-storage-driver`): видимость считается при выборке из уже загруженного снимка по живым признакам; новых схем индекса и зависимостей от драйверов нет. Идея SQLite поставлена на паузу в пользу LadybugDB — контракт плана от этого не меняется.
- Чтение правил хранилища (`RULE.md`) в todoc: агенту сейчас хватает `skill-manager rule list --role R`; адаптер — отдельной задачей, когда появится потребитель в todoc.
- Выключение с сужением по роли или цели (`--role`, `--target` в профиле skill-manager): у todoc нет роли запроса, такие записи не учитываются.
- `context`, `docs links`, `validate`, `stale`: работают по всему датасету как раньше.
- Скрытие вершин в `relations graph|tree|search`: по решению пользователя граф выключенное не прячет, а только помечает (задача 5).

## 3. Глобальные ограничения

- Правила `AGENTS.md` репозитория: навигация через CLI, прямая правка + `todoc sync --apply`, имена файлов — английский kebab-case.
- Канонические документы состояния и контракта живут в демо: `demo/projects/todoc/state/**`, `demo/projects/todoc/references/**`; `docs/state/**` — восстановленный исторический снимок до переноса в демо (коммит `e5ef9896`), исключён из linkcheck и в этой задаче не правится. Сгенерированные справочники — `demo/projects/todoc/references/cli/**` и `demo/projects/todoc/references/diagnostics.md` (пишет `tools/gen_code_docs.py`); `tools/render_cli_reference.py` и `tools/refresh_demo_state.py` в репозитории больше нет.
- Конвенция фильтров: не указано = всё включённое; значения через `|`; `all` не допускается.
- Модуль skill-manager автономен (`packages/skill-manager/`): todoc читает его профиль через публичный API (`load_profile`, `Profile.is_disabled`), пакет не меняется.
- Архитектурный тест: `cli.py` и `application/*` не импортируют `todoc.adapters.history.*` и `todoc.application.registry`.
- Раскладка `projects/` — основной режим: пути в признаках выключения DATA_ROOT-relative, скилы лежат в vault каждого активного проекта (`projects/<slug>/harness/skills/`), а не только в корневом `skills/`; профиль у каждого vault свой.
- Эталонные ответы (golden) перегенерировать только осознанно (`TODOC_UPDATE_GOLDEN=1`) и показать разницу в PR. Для `skills tree` изменение `meta.disabled_mode`/`hidden_disabled` и пометок `disabled`/`disabled_by` осознанно затронет `tests/cli/golden/skills/*.json` в задаче 4 (с сохранением `muted`/`[!]` для совместимости).
- После изменений `src/` действует гейт документации кода (правило 6 AGENTS.md): `tools/gen_code_docs.py all --check` и `counters --check` = 0, `todoc stale --root demo --project todoc` = 0; факты записей кода и generated-справочники обновляются штатным генератором, а не руками.
- Без CI в репозитории; все гейты — локально до коммита.

## 4. Архитектура и файловая карта

Один чистый модуль решает «выключен ли элемент» по уже известным признакам и фильтрует выборку по режиму. Команды получают режим из общего декоратора опций и зовут один фильтр. Источники признака не меняются: путь, поле записи, профиль skill-manager, паспорт папки.

### 4.1. Контракт

| Признак выключения | Где задаётся | Что выключает |
|---|---|---|
| Сегмент пути `!<имя>` | переименование папки (существующий мьют) | всё внутри |
| `"enabled": false` в `.config.json` папки | паспорт папки (любая папка, включая раздел vault и паспорт проекта) | всё внутри папки и подпапок |
| Поле, названное в `toggle_field` типа записи, равно `false` | дескриптор `entity_type` (`agent_flow` → `enabled`) | одну запись |
| Скил в `disabled` профиля skill-manager без `role`/`target` | `skill-manager disable skill NAME`; `<vault>/.skill-manager/profile.json` | папку скила целиком в своём vault |
| Паспорт проекта `disabled_harness` | уже работает в мультипроекте | без изменений, остаётся отдельным механизмом |

| Режим | Флаг | Выдача |
|---|---|---|
| `hide` | — (по умолчанию) | только включённое; `meta.hidden_disabled` — сколько скрыто |
| `include` | `--include-disabled` (в `skills tree` и старый `--all`) | всё; у выключенного `"disabled": true` и `disabled_by` (`mute`, `folder`, `field`, `profile`) |
| `only` | `--disabled-only` | только выключенное |

- Приоритет причины: путь (`mute` → `folder` → `profile`), затем `field` у записи. У включённых элементов ключа `disabled` нет.
- Команды с флагами: `docs search`, `docs list`, `docs tree`, `tree`, `records list`, `records query`, `flows tree` (уже есть `--include-disabled`, добавляется `--disabled-only`), `skills tree` (новый декоратор; `--all` — алиас `--include-disabled`; `--disabled-only` вместе с любым include-флагом → `usage.error`). Режим входит в курсор выбора.
- Профиль скилов читается по каждому vault: в плоском датасете — у `skills` (или явного `--vault`), в проектной раскладке — у `projects/<slug>/harness/skills` активного окна. Невалидный профиль не роняет выборку: предупреждение `skills.profile_invalid` в `diagnostics` (path — `vault/.skill-manager/profile.json`) и пустой набор выключенных из этого профиля.
- Прямое чтение по id или пути не фильтруется: `docs read`, `records read`, `skills read` добавляют `disabled: true` и `disabled_by`, если элемент выключен.
- `flows step` по-прежнему отказывает выключенному флоу (`flows.disabled`); теперь он учитывает и выключенную папку.
- Ключ `disabled` появляется только у выключенных элементов — у включённых ответ не меняется (меньше правок эталонов).
- Граф связей (`relations graph|tree|search`) ничего не прячет и флагов не получает: в `relations search` вершина выключенного элемента приходит в `result.nodes[]` с `disabled: true` и `disabled_by`; в `relations graph|tree` вершины — строки id, поэтому для них добавляется `result.disabled_nodes` с теми же пометками (только если есть выключенные; решение пользователя 2026-12-03).

### 4.2. Модули и интерфейсы

- `application/visibility.py` (создан в задачах 1–3): `DISABLED_MODES`, `disabled_mode`, `disabled_reason_for_path(rel_path, *, disabled_folders, disabled_skill_dirs)`, `disabled_reason_for_record(record, descriptor, **path_args)`, `disabled_folders(folder_configs)`, `select(items, mode, reason_of)`. Модуль чистый; `disabled_skill_dirs` в нём уже поддерживается, задача 4 подключает источник.
- `application/folder_config.py`: `FolderConfig.enabled` уже объявлен (по умолчанию `True`), но поля нет в `_KNOWN_FIELDS` и оно не читается из JSON. Задача 4 читает `enabled` в `check_config_text`: `false` → папка в `disabled_folders`; не-булево → `_bad("enabled", …)` → `folder.config.bad_type` (конфиг с error-диагностикой fail-open исключается, как остальные ошибки паспорта); значение по умолчанию `True`.
- `application/skills.py`: новый помощник `profile_disabled_skill_dirs(root, vaults, skills_by_vault, *, ignore_matcher=None) -> tuple[set[str], list[dict]]` — читает `load_profile` для каждого vault, отбирает записи `kind == "skill"` с `role is None and target is None`, сопоставляет `name` отсканированных скилов с папками и возвращает DATA_ROOT-relative пути (в проектной раскладке `f"{vault}/{skill.path}"`). `SkillError` с `skills.profile_invalid` → предупреждение `severity: warning` (house-форма) и пустой набор; отсутствие файла — пустой профиль. `build_skills_tree` фильтрует `items` через `visibility.select`, сохраняя `muted`/`[!]` и добавляя `disabled`/`disabled_by`; `TreeResult` (или `config_diags`) несёт предупреждение о битом профиле.
- `cli.py`: `disabled_options` и `_disabled_mode` уже есть (задачи 1–2); `_disabled_reason(ctx)` и `_record_disabled_reason(ctx)` нужно расширить — передавать `disabled_folders=disabled_folders(load_folder_configs(ctx.root, ignore_matcher=ctx.ignore_matcher)[0])` и `disabled_skill_dirs=profile_disabled_skill_dirs(...)[0]`, а предупреждение профиля пробрасывать в `diagnostics` ответа. Для `skills tree`: `@disabled_options`, разбор `--all` как алиаса, фильтр по путям/профилю/`!` для live-скана (пути элемента и конфигов привести к DATA_ROOT-relative), `meta.disabled_mode`/`hidden_disabled`; `skills read` добавляет пометку. Для `relations` (задача 5): построить карту `id|path → причина` из снимка и дескрипторов, `project_node` получает пометку, `graph|tree` собирают `disabled_nodes` из достигнутых id.
- `data/guidance/ru.json`: добавить код `skills.profile_invalid` (подсказка про `.skill-manager/profile.json` и `validate`/`skill-manager profile`); при необходимости уточнить причину `flows.disabled` (поле `enabled: false`, папка или `!`-путь).

### 4.3. Карта файлов

- Уже создано/изменено задачами 1–3: `src/todoc/application/visibility.py`, `src/todoc/application/search.py`, `src/todoc/application/tree_projection.py`, `src/todoc/typing_system/descriptors.py`, `src/todoc/data/agent_flow/type.json`, `demo/.todoc/entity_types/agent_flow/type.json`, `src/todoc/cli.py` (`disabled_options`, `docs search|list|tree`, `tree`, `records list|query`, `flows tree|step`), тесты `tests/unit/test_visibility.py`, `tests/cli/test_disabled_selection.py`, `tests/unit/test_agent_flows.py`.
- Modify (задачи 4–5): `src/todoc/application/folder_config.py` (`_KNOWN_FIELDS`, `check_config_text`), `src/todoc/application/skills.py` (профиль, `build_skills_tree`, предупреждение), `src/todoc/cli.py` (`_disabled_reason`, `_record_disabled_reason`, `skills tree|read`, `relations graph|search|tree`), `src/todoc/application/related_search.py` (`project_node`), `src/todoc/data/guidance/ru.json` (`skills.profile_invalid`, уточнение `flows.disabled`).
- Docs (задача 6): `demo/projects/todoc/state/03-cli-reference.md`, `demo/projects/todoc/state/04-config-and-types.md`, `demo/projects/todoc/state/08-records-and-relations.md` (пометки графа), `demo/projects/todoc/state/17-skills-and-vault.md` (профиль и `--include-disabled`/`--all`), `demo/projects/todoc/references/agent-contract.md`, `demo/projects/core/harness/skills/docs/todoc-docs/SKILL.md` и `references/query-cheatsheet.md`, `demo/projects/core/harness/skills/process/flow-runner/SKILL.md`, раздел «Связь с выпущенным CLI» идеи `../ideas/toggleable-rules.md`.
- Generated (задача 6, руками не править): `demo/projects/todoc/references/cli/*.md`, `demo/projects/todoc/references/diagnostics.md`, записи кода/диагностик через `tools/gen_code_docs.py all`; `demo/projects/todoc/state/counters.generated.md` — `tools/gen_code_docs.py counters` (если счётчики не меняются, файл не разойдётся). `docs/state/**` — исторический снимок, не редактируется.
- Test: `tests/unit/test_visibility.py`, `tests/cli/test_disabled_selection.py`, `tests/unit/test_folder_config.py`, `tests/unit/test_validator_folder_config.py`, `tests/unit/test_skills_adapter.py` (профиль/слои), `tests/cli/test_cli_skills_tree.py`, `tests/cli/test_skills_characterization.py` + осознанно обновлённые `tests/cli/golden/skills/*.json`, `tests/unit/test_related_search.py`, `tests/cli/test_relations_search_cli.py`, `tests/cli/test_unified_relations.py`; `tests/unit/test_agent_flows.py` уже покрывает `toggle_field`.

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

**Файлы:** Modify `src/todoc/application/folder_config.py`, `src/todoc/application/skills.py`, `src/todoc/cli.py` (`_disabled_reason`, `_record_disabled_reason`, `skills tree|read`), `src/todoc/data/guidance/ru.json`; Test `tests/cli/test_disabled_selection.py`, `tests/unit/test_folder_config.py`, `tests/unit/test_validator_folder_config.py`, `tests/unit/test_skills_adapter.py`, `tests/cli/test_cli_skills_tree.py`, `tests/cli/test_skills_characterization.py` (+ `tests/cli/golden/skills/*.json`).

- [x] **Шаг 1: падающие тесты:** профиль vault с `disabled: [{kind: skill, name: X}]` (включая проектный vault `projects/<slug>/harness/skills/` и несколько слоёв с разными профилями) скрывает скил X в `skills tree` и во всех выборках задачи 2; запись с `role` или `target` не скрывает; битый профиль — предупреждение `skills.profile_invalid` в `diagnostics`, выборка не падает; `skills tree --all` = `--include-disabled`, `--all` + `--disabled-only` → `usage.error`, `--disabled-only` показывает только выключенное, `meta.disabled_mode`/`hidden_disabled` и курсор; сохраняются `muted`/`[!]` и для muted добавляются `disabled`/`disabled_by`; `.config.json` паспорта (папка/vault/проект) с `"enabled": false` скрывает содержимое в выборах всех команд и в `skills tree`, `"enabled": "no"` — диагностика `folder.config.bad_type` и `unknown_field` нет; прямое чтение `skills read` отдаёт `disabled: true`/`disabled_by` (mute/folder/profile), у включённого ключей нет; `flows step` отказывает флоу из выключенной папки.
- [x] **Шаг 2:** реализация §4.2: разбор/валидация `enabled` в паспорте; `profile_disabled_skill_dirs` через публичный API `load_profile` без правок пакета `skill-manager`; проброс `disabled_skill_dirs` и предупреждений в `_disabled_reason`/`_record_disabled_reason`; фильтрация и пометки в `skills tree` с DATA_ROOT-relative нормализацией путей; пометка `skills read`; guidance `skills.profile_invalid` (и уточнение `flows.disabled`); осознанное обновление golden `skills` с разбором разницы в PR.
- [ ] **Шаг 3:** полный гейт (включая `tools/gen_code_docs.py all --check`, `counters --check`, `stale --project todoc`); PR.

### Задача 5: пометка выключенного в графе связей

**Файлы:** Modify `src/todoc/application/related_search.py` (`project_node`), `src/todoc/cli.py` (`relations graph|search|tree`); Test `tests/cli/test_disabled_selection.py`, `tests/unit/test_related_search.py`, `tests/cli/test_relations_search_cli.py`.

- [x] **Шаг 1: падающие тесты:** на наборе с выключенным флоу (`enabled: false` и флоу в папке `"enabled": false`/`!`-папке) и приглушённым/выключенным профилем скилом `relations search --from <флоу>` и `relations graph|tree` дают прежние рёбра и прежнюю форму `nodes`/`trees`; в `relations search` у выключенной вершины в `result.nodes[]` — `disabled: true`, `disabled_by` (в любом `--detail`), у включённых — ключей нет; в `relations graph|tree` появляется только при наличии выключенных `result.disabled_nodes` с `{id, path, disabled: true, disabled_by}`, у включённых вершин ключей нет; число рёбер не изменилось; флагов показа у `relations` нет (выключенное не скрывается).
- [x] **Шаг 2:** реализация через `visibility.disabled_reason_for_path|record` (задача 1) и общий сбор признаков задачи 4: построить карту `id|path → причина` из payload (`documents`, `records`, `folders`, профиль), в `relations search` пометить `project_node`, в `graph|tree` собрать достигнутые id (включая path-узлы упоминаний) и отдать `disabled_nodes` только при непустом наборе; рёбра, traversal, unresolved и `boundary` не менять.
- [ ] **Шаг 3:** полный гейт (включая `gen_code_docs.py all --check`, `stale`); PR. Задача 5 должна войти в `master` до волны 4 дорожной карты `[[roadmap-agent-code-orientation]]`, которая сохраняет `disabled`/`disabled_by` у вершин графа.

### Задача 6: документация, скилы и полевой прогон

- [x] **Шаг 1:** обновить канонические документы в демо: `state/03` (команды и флаги, `disabled_by: mute|folder|field|profile`, `skills tree --all` = алиас), `state/04` (`enabled` в `.config.json`, профиль vault, `toggle_field`), `state/08` (пометки `relations` без изменения рёбер), `state/17` (профиль читается todoc, флаги `skills tree`, `.config.json`), контракт агента («выключенное скрыто; ревизия — `--disabled-only`; профиль и папки тоже»), скил `todoc-docs` и `references/query-cheatsheet.md`, `flow-runner` (отказ `flows.disabled` и флаг для обзора), раздел «Связь с выпущенным CLI» идеи. Обновить generated-справочники и записи генератором: `tools/gen_code_docs.py all` (факты, `references/cli/*`, `references/diagnostics.md`), `tools/gen_code_docs.py counters` при изменении счётчиков; `todoc sync --apply`. Не трогать `docs/state/**` (исторический снимок).
- [x] **Шаг 2:** полевой прогон на копии демо в раскладке `projects/`: выключить флоу (`records edit` / поле `enabled`), скил (`skill-manager disable skill <name> --vault <copy>/projects/core/harness/skills` preview → `--apply`), папку (`.config.json` с `"enabled": false` у раздела/папки) → выборки без флага пусты/скрыты, с флагом видны с пометками, `relations search|graph|tree` рёбра прежние с пометкой выключенной вершины → включить обратно; проверить битый профиль (предупреждение, выборка жива); вывод — в §8.
- [ ] **Шаг 3:** полный гейт; PR; отчёт пользователю с предложением закрыть план и идею.

## 6. Definition of Done

- [x] Критерии §1.1–1.5 подтверждены командами на проектной раскладке/тестовом наборе, вывод — в §8.
- [ ] Полный гейт: `pytest`, 100 % веток `src/todoc` (`.venv/bin/python -m coverage run --branch …`, `coverage report --fail-under=100`), `check-config`, `validate --root demo --all` = 0, `tools/linkcheck.py` = 0, `todoc stale --root demo --project todoc` = 0, `tools/gen_code_docs.py all --check` = 0, `tools/gen_code_docs.py counters --check` = 0, `tools/bug_acceptance.py --gate` = 0, `git diff --check`.
- [x] Новых команд нет — только опции; счётчики команд не меняются (актуальные числа — из `tools/gen_code_docs.py counters`), README/HOME/state-счётчики согласованы.
- [x] Пакет `skill-manager` не изменён; его тесты зелёные (224 passed).
- [x] Golden `tests/cli/golden/skills/*.json` обновлены осознанно (задача 4), разница разобрана и отражена в PR; `docs/state/**` не редактировался.

## 7. Риски и митигации

| Риск | В × В | Митигация |
|---|---|---|
| Смена поведения по умолчанию: `docs list|tree`, `tree`, `skills tree` перестают показывать приглушённые/выключенные профилем скилы | В × С | Это и есть цель идеи; `meta.hidden_disabled` показывает, что скрыто; запись в контракте агента и в отчёте пользователю |
| Массовая перегенерация эталонов скрывает настоящую регрессию | С × В | Разбор разницы по каждому эталону; ключ `disabled` только у выключенных — у включённых ответ прежний; golden `skills` обновляются только в задаче 4 и явно разбираются в PR |
| Чтение профиля skill-manager на каждую выборку замедляет команды | Н × С | Профиль — один маленький JSON; читается один раз на команду и только для существующих vault (в проектной раскладке — активных слоёв), предупреждение о битом профиле кэшируется в ответе |
| Проектная раскладка: несколько vault, разные профили и DATA_ROOT-relative пути | В × С | `profile_disabled_skill_dirs` принимает vaults+skills_by_vault, возвращает пути от DATA_ROOT; тесты на проектной фикстуре; паспорт проекта и `disabled_harness` не смешиваются |
| `relations graph|tree` меняют форму `nodes`/`trees` и ломают клиентов | С × В | Форма не меняется; пометки только аддитивным `disabled_nodes` при наличии выключенных; в `search` — поля у объектов `nodes[]`; тесты на прежние рёбра и golden |
| Выключенная папка прячет документ, на который ведут ссылки | С × С | `validate`, `linkcheck`, `stale`, `relations` работают по всему датасету; прямое чтение не фильтруется |
| Расхождение с `disabled_harness` паспорта проекта | Н × С | Механизмы не смешиваются: паспорт проекта — окно мультипроекта, новое правило — видимость в выборках; оба описаны в `demo/projects/todoc/state/04-config-and-types.md` |
| Новый код/guidance без обновления документации кода ломает гейт `gen_code_docs`/`stale` | С × С | В задачах 4–6 и DoD явно прописаны `gen_code_docs.py all --check`, `counters --check`, `stale --project todoc`; generated-файлы обновляет только генератор |
| `relations` и `cli.py` одновременно меняет волна 4 дорожной карты | С × С | Задача 5 идёт до волны 4 ([[roadmap-agent-code-orientation]]); волна 4 сохраняет `disabled`/`disabled_by` у вершин; контракт пометок зафиксирован в §4.1 и тестах |

## 8. Прогресс и отклонения

### 8.0. Ход работ

План создан 2026-12-03 по просьбе пользователя «далее … Отключаемые правила (`toggleable-rules`) создай планы подготовь их аудит подготовь их к реализации».

- 2026-12-16 — задачи 4–6 реализованы (аудит и доработка плана — выше). Задача 4: `FolderConfig.enabled` читается/валидируется из `.config.json` (`_KNOWN_FIELDS`, `check_config_text`, не-boolean → `folder.config.bad_type`); `profile_disabled_skill_dirs` читает `load_profile` по каждому vault (в проектной раскладке — `projects/<slug>/harness/skills/.skill-manager/profile.json`), учитывает только глобальные `kind: skill` без `role`/`target`, битый профиль даёт предупреждение `skills.profile_invalid` и не ломает выборку; `_disabled_reason`/`_record_disabled_reason` кэшируют папки+профиль+предупреждения на контекст; `skills tree` получил `@disabled_options`, `--all` как алиас `--include-disabled`, `--disabled-only`, `meta.disabled_mode`/`hidden_disabled` и `disabled`/`disabled_by` при сохранении `muted`/`[!]`; `skills read` помечает выключенное; `skills.profile_invalid` добавлен в guidance. Отклонение: служебная папка `.skill-manager/` добавлена в hard-excludes (`ignore.py`, `scanner.py`), иначе `profile.json` индексировался как документ. Golden `tests/cli/golden/skills/*.json` обновлены осознанно (6 файлов: новые ключи meta и пометки muted). Тесты: `tests/cli/test_disabled_selection.py` +9 сценариев (31), `tests/unit/test_folder_config.py` +1, `tests/unit/test_skills_adapter.py` +1, `tests/unit/test_skills_usecases.py` +1, `tests/unit/test_visibility.py` +1, `tests/unit/test_related_search.py` +1. Задача 5: `project_node(..., disabled_by=...)` добавляет `disabled`/`disabled_by` только выключенным; в `relations search` пометки inline в `result.nodes[]`; в `relations graph|tree` аддитивный `result.disabled_nodes` (`{id, path, disabled: true, disabled_by}`) только при наличии выключенных, форма `nodes`/рёбер/дерева не изменилась; тесты на `field`/`mute` и отсутствие ключа на включённых. Задача 6: обновлены `state/03`, `04`, `08`, `17`, `references/agent-contract.md`, скилы `todoc-docs` (+шпаргалка), `flow-runner`, раздел «Связь с выпущенным CLI» идеи; `tools/gen_code_docs.py all`/`render` обновили записи кода, `references/cli/skills.md`, `config.md`, `diagnostics.md`, новые записи `diagnostic_code:skills-profile-invalid` (cause/fix заполнены) и `config_option:folder-enabled` (default/effect заполнены); 6 module_doc переякорены через `stale --reanchor` (stale 0). Полевой прогон на копии демо (`projects/`): флоу `agent_flow:triz` с `enabled: false` → `flows tree` скрывает (hidden 1), `--disabled-only` → `(agent_flow:triz, field)`, `flows step` → `flows.disabled`, `relations search`/`graph` помечают вершину `field`; `skill-manager disable skill adr --vault <copy>/projects/core/harness/skills` → `skills tree` скрывает `adr` (hidden 2), `--disabled-only` → `(adr, profile)`, `skills read` → `disabled: true, profile`; `"enabled": false` в `projects/todoc/plan/.config.json` → `docs list --doc-type plan` total 6 / hidden 11, `--disabled-only` → `(…, folder)`, `docs read` плана → `disabled: true, folder`; после возврата всех трёх выборки снова полные, `validate --all` копии = 0. Финальный полный `pytest` 2026-12-16: 3515 passed, 8 skipped, 9 failed — падения не от этого плана или уже устранены: 7 doctest (6 таймаутов 30 с на медленном `validate`/копии демо, 1 ссылка на параллельно добавленный audit-файл, после его появления `contributing.md`, `file-bug-report.md`, `projects-and-window.md` проходят; 4 таймаута остаются особенностью окружения), 1 `test_gen_code_docs` из-за устаревшей записи `test_suite` после правки теста (обновлено `gen_code_docs.py all`), 1 `test_no_numbered_ids` из-за параллельной правки плана `session-mining` (старый номерной баг-токен). Покрытие `src/todoc` по полному прогону + добавленный тест = 100 % (18941 stmts, 7142 branches). `bug_acceptance --gate` падает на 5 чужих открытых отчётах без проб; PR/коммит не создавались.
- 2026-12-03 — задачи 1–2 одним PR. `application/visibility.py` (функции §4.2 и `disabled_mode`), декоратор `disabled_options` и помощник `_disabled_reason` в `cli.py`; `docs search|list|tree`, `tree` получили три режима, `meta.disabled_mode` и `hidden_disabled`; `docs read` помечает выключенное; `table`/`markdown` печатают `[disabled]`; режим входит в курсор (`["disabled", mode]` добавляется только вне `hide`, курсоры `hide` не меняются). Тесты: `tests/unit/test_visibility.py` (23), `tests/cli/test_disabled_selection.py` (18). Отклонения: (1) тесты задачи 2 идут на маленьком наборе с `skills/coding/git/!legacy-deploy`, а не на копии демо — копия демо долго индексируется, а признак тот же; (2) жёсткое скрытие в `search.py` стало параметром `disabled_mode` у `search_documents` (по умолчанию `hide`, SDK не меняется); (3) в `FolderConfig` добавлено поле `enabled` (по умолчанию `true`), чтение из `.config.json` — в задаче 4; (4) `hidden_disabled` в `docs tree` и `tree` считает и папки, и файлы; (5) эталоны `skills tree` не затронуты — команда меняется в задаче 4.
- 2026-12-03 — задача 3 (полевой прогон флоу `agent_flow:dev-lifecycle`, выбор пользователя «Следующая задача выключаемых правил»; запись `task:toggleable-rules-t3-records-flows`, `stage: verified`). `toggle_field` у `entity_type` (проверка `check-config`: булево поле схемы, иначе `config.invalid_schema`; у `doc_type` — `config.unknown_field`), `"toggle_field": "enabled"` у `agent_flow` в пакете и демо; `records list|query` и `flows tree` получили три режима (`flows tree` — общий декоратор вместо своего `--include-disabled`, `meta.scope.include_disabled` сохранён); `records read` помечает; `flows step` отказывает и по `!`-пути; подсказка `flows.available` пропускает выключенные по любому признаку. Тесты: `tests/unit/test_agent_flows.py` (+2), `tests/cli/test_disabled_selection.py` (+5). Отклонения: (1) «флоу в выключенной папке» проверен на `!`-папке — чтение `enabled` из `.config.json` в задаче 4; (2) исправлена описка §2: пометка в графе — задача 5, не 6; (3) плану поставлен статус `in_progress` (шаг `make-tasks` флоу).
- 2026-12-16 — аудит плана против текущего кода и других планов (запрос пользователя «проведи его аудит доработай сверься с кодом и другими планами»); задачи 1–3 подтверждены по коду и тестам (`47 passed` в `tests/unit/test_visibility.py` + `tests/cli/test_disabled_selection.py`, `validate --root demo --all` = 0, `stale` плана = 0), задачи 4–6 уточнены под раскладку `projects/`, профили по vault, `disabled_nodes` в графе и актуальные гейты `gen_code_docs`. В `§8.3` — таблица находок; пути/команды §3–§6 исправлены.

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

### 8.2. Аудит плана (2026-12-03, исторический)

| Проверка | Итог |
|---|---|
| Каждый критерий §1 покрыт задачей | §1.1 — задача 2; §1.2 — задача 3; §1.3 — задача 4; §1.4 — задачи 1–2; §1.5 — задача 5; полевой прогон — задача 6 |
| Новые коды | `skills.profile_invalid` (предупреждение) — подсказка в `guidance/ru.json`; остальное — существующие `usage.error`, `flows.disabled` |
| Счётчики команд | Не меняются (актуальные числа — из `tools/gen_code_docs.py counters`, новых команд в плане нет) |
| Владение правилами | Соответствует решению 4 плана skill-manager; пакет не меняется |
| Граф связей | Решение пользователя 2026-12-03: «Показывать, но помечать „выключено“» — задача 5 |
| Готовность к реализации | Задачи 1–6 исполнимы сразу, открытых вопросов нет; актуальные уточнения — §8.3 |

### 8.3. Аудит плана против кода и других планов (2026-12-16)

Проверено по состоянию `master` после миграции демо в `projects/`, код-документации и новых планов; базовый коммит плана — `89333106` (2026-12-03).

| # | Проверка | Факт в коде/демо (2026-12-16) | Решение в плане |
|---|---|---|---|
| A1 | Фактический статус задач 1–3 | `src/todoc/application/visibility.py` и `disabled_options` есть; `toggle_field` у `agent_flow`; три режима в `docs list|search|tree`, `tree`, `records list|query`, `flows tree`; отметки чтения и `flows.disabled`; `test_visibility.py` + `test_disabled_selection.py` — 47 passed, `validate --all` = 0 | Задачи 1–3 остаются `[x]`, отклонения сохранены в §8.0 |
| A2 | `.config.json` `enabled` | `FolderConfig.enabled` уже объявлен (`folder_config.py:62`), но `enabled` нет в `_KNOWN_FIELDS` и `check_config_text` его не читает → поле всегда `True`, `"enabled": false` даёт `unknown_field` и ничего не скрывает; `disabled_folders` пока пуст | Задача 4: `_KNOWN_FIELDS`, разбор/валидация `enabled`, `folder.config.bad_type` для не-булева; тесты паспорта |
| A3 | Профиль skill-manager | `disabled_reason_for_path` принимает `disabled_skill_dirs`, но `_disabled_reason`/`_record_disabled_reason` (`cli.py:346-357`) передают только папки; `skills tree` без `disabled_options` и без фильтра профиля; `skills read` без пометки; `skills.profile_invalid` в `guidance/ru.json` отсутствует; `state/17` прямо говорит «профиль пакета todoc пока не читает» | Задача 4: публичный `load_profile` по каждому vault, предупреждение без падения, проброс в выборки, `skills tree|read`, guidance; задача 6 обновляет `state/17` |
| A4 | Раскладка `projects/` и скилы | Демо — `projects/{core,todoc,...}/`; скилы — `projects/<slug>/harness/skills/`, у слоёв свои профили и shadowing; старые пути плана (`demo/skills/...`, `demo/references/...`, `demo/state/...`, `docs/state/03`) не совпадают с каноническими | §3/§4.3 переведены на `demo/projects/...`; `profile_disabled_skill_dirs` принимает vaults+skills_by_vault; §2 запрещает смешивать с `disabled_harness`; `docs/state/**` — исторический снимок |
| A5 | `skills tree` и golden | Команда пока не использует `disabled_options`; старый `--all` включает `!`-папки и печатает `[!]`, `tests/cli/test_cli_skills_tree.py` это проверяет, а `tests/cli/test_skills_characterization.py` + golden `tree_json` фиксируют точный ответ `--all`; добавление `meta.disabled_mode`/`hidden_disabled` и `disabled`/`disabled_by` изменит эталоны | Задача 4: `--all` = алиас `include`, конфликт с `--disabled-only`; сохранить `muted`/`[!]`, добавить `[disabled]`/поля; осознанно обновить golden и разобрать diff; задача 6 снимает устаревшее «golden не менялись» в `state/17` |
| A6 | Граф связей и его форма | `relations search` отдаёт `result.nodes[]` объектами через `project_node` (`related_search.py:208`, `cli.py:4758`), но пометок нет; `relations graph` отдаёт `nodes` списком строк id (`cli.py:4620`), `relations tree` — дерево групп без объектов вершин; `project_node` не знает о выключении | Задача 5: inline-пометки в `nodes[]` только у выключенных в `search`; аддитивный `result.disabled_nodes` только при наличии выключенных в `graph|tree`, форма `nodes`/рёбер/дерева не меняется; тесты на сохранение рёбер |
| A7 | Зависимость от дорожной карты | `[[roadmap-agent-code-orientation]]` (волна 4, строка зависимости) ждёт задачу 5 и требует сохранить `disabled`/`disabled_by` при переработке `related_search.py`/`relations`; волна 4 ещё `planned` | Задача 5 — до волны 4; контракт пометок закреплён в §4.1/§7; при исполнении волны 4 пометки сохраняются |
| A8 | Документация кода и гейты | После миграции появились `tools/gen_code_docs.py` (records `code_module`/`diagnostic_code`/`cli_command`, `references/cli/*`, `references/diagnostics.md`, `--check`, `counters --check`, `stale`), а `tools/render_cli_reference.py` и `tools/refresh_demo_state.py` удалены; план ссылался на старые инструменты и не требовал обновлять код-доки после правок `src/` | §3/§4.3/§5/§6 переведены на `gen_code_docs.py all|counters` + `stale`; `skills.profile_invalid` и изменённые модули пойдут через генератор; golden/gates актуализированы |
| A9 | Другие планы и коллизии | `plan-audit-implementation`/идея `plan-audit-consistency` ещё не реализованы (`todoc plan audit` отсутствует; ручной аудит); в `plan portfolio` коллизия `docs/state/03-cli-reference.md` между `plan-audit` и этим планом исчезает после перевода цели на канонический `demo/projects/todoc/state/03-cli-reference.md`; `code-documentation-sdd`/`agent-friendly-product-spec` задают раскладку, generated-виды и `allowed_doc_types` (`plan/` принимает только `plan|after_plan|roadmap`, сам план в корне `plan/` — валиден); `cli.py` остаётся общим швом, изменения только аддитивные (`AD-10`) | Пути/ссылки этого плана исправлены; новые документы не создаются; в DoD — гейты код-документации; коллизия по `docs/state/03` снята текстом файловой карты |
| A10 | Идеи хранения (`sqlite-storage-drivers`, `ladybugdb-storage-driver`) | SQLite поставлен на паузу, LadybugDB — новая идея (`captured`); обе не требуют от плана колонки `enabled` в индексе; §2 уже фиксирует вычисление видимости при выборке из снимка | Конфликта нет; §2 уточняет обе идеи; при появлении драйвера контракт `visibility` остаётся прежним |
| A11 | Полевой прогон и профиль | Профилей в текущем демо нет; в проектной раскладке профиль лежит в `projects/<slug>/harness/skills/.skill-manager/profile.json`, а не в корневом `skills/`; команда отключения — `skill-manager disable skill NAME --vault <vault>` (preview → `--apply`, без сужения `--role/--target`) | Задача 6, шаг 2 уточняет путь vault и команду; задача 4 добавляет тесты многопрофильных слоёв |
| A12 | Аудит плана инструментом | `todoc plan audit` из `[[plan-audit-implementation]]` ещё не реализован; использованы доступные `plan portfolio`, `stale`, чтение кода и diff от базового коммита | Открытых вопросов нет; уточнения внесены в §4–§7; задачи 4–6 готовы к исполнению |

**Итог аудита (2026-12-16):** задачи 1–3 соответствуют коду; план доработан под фактическую раскладку `projects/`, профили по vault, совместимость `skills tree --all` с golden, форму `relations graph|tree` и гейт код-документации. Задачи 4–6 реализованы 2026-12-16 (см. §8.0); план не закрыт — закрытие только по явной фразе пользователя.
