---
id: "doc:projects/todoc/archive/plan/typed-tree-implementation.md"
title: "Дерево по типам todoc tree: схлопывание промежуточных папок и цепочка предков"
doc_type: plan
lang: ru
created: 2026-12-02
updated: 2026-12-07
status: done
status_basis: "Подтверждено пользователем до введения поля status_basis (2026-12-03); основание — в истории PR и сессий"
tags: ["plan", "tree", "hierarchy", "dir-type", "cli", "navigation", "records"]
related: ["[[typed-tree-projection]]", "[[doc:folder-config-idea]]", "[[todocignore-state-and-archive-taxonomy]]", "[[agent-contract]]"]
covers: ["doc:projects/todoc/archive/ideas/typed-tree-projection.md"]
derived_from: ["projects/todoc/archive/ideas/typed-tree-projection.md#section:Предложение@sha256:72733176cea5a8f72cb557bdf9e6ed69d16cbc5476d1036918cf875ce7ccd485"]
---

# Дерево по типам `todoc tree`: схлопывание промежуточных папок и цепочка предков — план реализации

> **Исполнителю (агенту):** план самодостаточен — читай его, а не историю сессии.
> Работай по задачам сверху вниз; шаги отмечаются чекбоксами (`- [ ]`) в том же
> коммите, который делает шаг. Начинай всегда с первого неотмеченного.
> Каждая задача — отдельный PR в `master` после полного гейта. Закрытие плана и идеи — только по явной фразе пользователя.

**Суть простыми словами:** одна команда показывает дерево только из папок и файлов нужных типов: промежуточные папки других типов не печатаются, но вложенность сохраняется, а у поднятой папки виден её настоящий путь и сколько уровней пропущено.
**Зачем сейчас:** обычное дерево (`docs tree`) печатает все промежуточные папки и режется по физической глубине, поэтому вложенные папки нужного типа часто не видны; JSON-записи в нём вообще не участвуют.
**Что получим на выходе:** команду `todoc tree` с фильтрами типов папок, документов, записей, форматов и тегов, режимами «поддерево» (`--within`) и «цепочка предков» (`--lineage-for`), ограниченным ответом и наглядным текстовым деревом.
**Чего ТОЧНО НЕ делаем:** не переписываем `docs tree` (у него свой контракт, курсор и golden-тесты), не вводим новые типы папок и правила, не трогаем `skills tree` и `relations tree`.

**Цель:** чистая функция проекции дерева со схлопыванием (Tree Contraction) поверх снимка индекса и команда верхнего уровня `todoc tree`.
**Спека:** [идея typed-tree-projection](../ideas/typed-tree-projection.md); опоры — [идея .config.json](../ideas/folder-config.md), [план таксономии и архива](todocignore-state-and-archive-taxonomy.md), [контракт агента](../../references/agent-contract.md).
**Стек:** Python 3.11+, click; без новых runtime-зависимостей. Coverage — 100 % веток всего `src/todoc`.

## 1. Критерии успеха

1. `todoc tree --within platform --dir-type project --doc-type state_doc` на цепочке `project → notes → notes → research → project` возвращает узел `platform` с дочерним узлом `…/billing` (`skipped_dirs: 3`, настоящий путь), документ из промежуточной папки `notes` не попадает, пустая папка типа `project` скрыта; с `--keep-empty` — видна.
2. `--lineage-for <папка>` возвращает упорядоченную цепочку подходящих папок от корня до указанной, с документами/записями, лежащими прямо в этих папках, и `skipped_dirs` между ними.
3. `--doc-type`, `--entity-type` (объединение), `--format`, `--tag-in`/`--tag-all` работают через `|`; неизвестное значение — `usage.unknown_value`; каждый JSON-файл с записью — один элемент `kind: record`.
4. `--max-depth` считается по сжатому дереву; срезанные ветки помечены `children_truncated`; `--limit` ограничивает число элементов, обрезка честно видна (`truncated`, `returned_items`, `total_items`).
5. Архив скрыт по умолчанию (`--scope active|archive|all`), окно проектов и `--within` в датасете с проектами — как у `docs tree`.
6. `--output table|markdown` печатает дерево с отступами и пометкой о пропущенных папках; полный гейт зелёный, полевой прогон на демо записан в §8.

## 2. Вне скоупа

- Переписывание `docs tree` в обёртку над новым движком (идея, Фаза 2): у `docs tree` курсорная пагинация, поля, `--match`, golden-тесты — риск сломать контракт без выигрыша.
- Курсор по дереву: ответ ограничивается `--limit`; при обрезке подсказка сузить `--within`/фильтры.
- Правила типов для папок скилов (в демо папки скилов имеют `dir_type: unknown`, иерархию скилов показывает `skills tree`).
- Несколько `--root`.

## 3. Глобальные ограничения

- Только чтение: команда ничего не пишет ни в данные, ни в `.todoc/`.
- Тип папки — **эффективный** `dir_type` (ближайший типизированный предок), как во всех остальных фильтрах `--dir-type`; `archive` совпадает и по признаку «внутри архива» (`matches_dir_types`).
- Архитектурный тест: `cli.py` и `application/*` не импортируют `todoc.adapters.history.*` и `todoc.application.registry`.
- Новые коды диагностики — с подсказкой в `guidance/ru.json`; счётчики команд в README, `docs/state/02`, `docs/state/cli.md`, тесте реестра.

## 4. Архитектура и файловая карта

Подход: модуль `application/tree_projection.py` получает уже отобранные папки (путь, эффективный тип, признак архива, заголовок из `.config.json`) и элементы (документы и записи с полями фильтров) и строит сжатое дерево или цепочку. CLI отвечает за чтение индекса, окно проектов, `--within`, архив и разбор фильтров — тем же кодом, что `docs tree`.

### 4.1. Контракт команды

```bash
todoc tree --root KB [--within <dir>[|<dir>] | --lineage-for <dir>] \
  [--dir-type "t1|t2"] [--doc-type "d1|d2"] [--entity-type "e1|e2"] [--format "markdown|json|csv"] \
  [--tag-in "a|b"] [--tag-all "a|b"] [--keep-empty] [--max-depth N] [--limit N] \
  [--scope active|archive|all] [--output json|table|markdown]
```

Ответ (`data.result`): `mode` (`subtree|lineage`), `filters` (`dir_type`, `doc_type`, `entity_type`, `format`, `tag_in`, `tag_all`), `nodes`, `total_folders`, `total_items`, `returned_items`. Узел: `path`, `dir_type`, `title`, `description`, `skipped_dirs`, `items`, `children` (в режиме `lineage` — пустой список: цепочка плоская и упорядочена от корня), необязательно `children_truncated`. Элемент: `kind` (`document|record`), `id` (`record_id` у записи, иначе `document_id`), `document_id`, `path`, `doc_type`, `entity_type` (только у записи), `format`, `title`. `meta`: `scope` (`dataset_id`, `within` или `lineage_for`, поля окна проектов), `complete`, `truncated`, `max_depth`, `limit`. Для `table|markdown` — `tree_outline` (текст с отступами) вместо дампа узлов.

Отказы: `usage.error` (`--within` вместе с `--lineage-for`; `--max-depth` с `--lineage-for`), `usage.unknown_value`, `usage.empty_filter`, `usage.path_not_found` (папки `--within`/`--lineage-for` нет), `project.out_of_scope`, `usage.scope_conflict` (папка в архиве без явного `--scope`, как у остальных выборок).

### 4.2. Алгоритм

1. Папки поддерева `W` (включая `W`), видимые по архивному скоупу. Папка **подходит**, если `--dir-type` не задан или её эффективный тип совпадает.
2. Элементы — строки `documents` индекса; JSON-файл, у которого есть строка в `records` (в демо так у всех 216 JSON-файлов), становится `kind: record` с `record_id` и `entity_type`, остальные — `kind: document`. Элемент выбирается, если его родительская папка в наборе и подходит, и он проходит фильтры: (`doc_type ∈ D` или `entity_type ∈ E`, если задан хотя бы один из них — объединение), `format ∈ F`, теги (`--tag-in` — хотя бы один, `--tag-all` — все).
3. Родитель подходящей папки в сжатом дереве — ближайший подходящий предок внутри `W`; `skipped_dirs` — число неподходящих папок между ними. Корни — подходящие папки без подходящего предка в `W` (у `DATA_ROOT` без своего типа корнем становятся верхние подходящие папки).
4. Обрезка снизу вверх: узел без элементов и без оставшихся детей удаляется (кроме `--keep-empty`).
5. `--max-depth N`: корень — глубина 0; дети узла глубины `N` срезаются, их число — в `children_truncated`.
6. `--limit`: обход в прямом порядке, элементы берутся до лимита; после исчерпания новые узлы не добавляются, у узла со срезанными детьми — `children_truncated`.
7. `--lineage-for P`: цепочка `.` → … → `P`; узлы — подходящие папки цепочки с их непосредственными элементами; пустые скрыты, кроме `--keep-empty`; `skipped_dirs` — неподходящие папки цепочки между узлами.
8. Порядок: дети — по `order` из `.config.json`, затем по пути; элементы — по пути.

### 4.3. Карта файлов

- Create: `src/todoc/application/tree_projection.py` — `TreeFolder`, `TreeItem`, `project_subtree(...)`, `project_lineage(...)`, `apply_limit(...)`, `render_outline(...)`.
- Modify: `src/todoc/cli.py` — команда `tree`; `src/todoc/output/envelope.py` — вывод `tree_outline` в `table|markdown`; `src/todoc/output/capabilities.py` — без изменений (чтение).
- Modify: `src/todoc/data/guidance/ru.json` — только если появятся новые коды.
- Modify: `docs/state/03-cli-reference.md`, `docs/state/07-search-and-read.md`, `docs/state/02-cli-architecture.md`, `docs/state/cli.md` (генерируется), `README.md`, копии `demo/state/`, `demo/skills/docs/todoc-docs/SKILL.md`, `demo/notes/agent-contract.md`.
- Test: `tests/unit/test_tree_projection.py`, `tests/cli/test_tree_cli.py`, `tests/unit/test_capability_registry.py` (счётчики).

## 5. Задачи

### Задача 1: ядро проекции `tree_projection.py`

**Файлы:** Create `src/todoc/application/tree_projection.py`; Test `tests/unit/test_tree_projection.py`.

- [x] **Шаг 1: падающие тесты**: цепочка `project → notes → notes → research → project` (§1.1) с `skipped_dirs: 3`; документ в промежуточной папке отброшен; пустая папка скрыта и видна с `keep_empty`; без `dir_types` — все папки подходят, пустые скрыты; несколько корней, когда `W` не подходит; `max_depth` по сжатой глубине и `children_truncated`; `limit` и честные счётчики; цепочка предков с пропусками; порядок по `order`; текстовое дерево.
- [x] **Шаг 2: реализация** по §4.2 (чистые функции, без чтения файлов).
- [x] **Шаг 3:** гейт модуля (100 % веток); PR вместе с задачей 2.

### Задача 2: команда `todoc tree`

**Файлы:** Modify `src/todoc/cli.py`, `src/todoc/output/envelope.py`; Test `tests/cli/test_tree_cli.py`, `tests/unit/test_capability_registry.py`.

- [x] **Шаг 1: падающие тесты** CLI: поля §4.1; `--doc-type`+`--entity-type` — объединение, JSON-запись один раз как `record`; `--format`; теги; неизвестный тип — `usage.unknown_value`; `--within` вместе с `--lineage-for` и `--max-depth` с `--lineage-for` — `usage.error`; нет папки — `usage.path_not_found`; архив скрыт и виден по `--scope all`, папка архива без `--scope` — `usage.scope_conflict`; датасет с проектами: закрытый проект не виден, `--within plan` раскрывается по проектам; `table|markdown` печатают `tree_outline`.
- [x] **Шаг 2: реализация**: чтение индекса и окна проектов как в `_tree_items`, элементы из `documents` и `records` (файл с записью — `record`), заголовки папок из `load_folder_configs`.
- [x] **Шаг 3:** `render_cli_reference.py`; счётчики (листовых 102 → 103, верхнего уровня 36 → 37); полный гейт; PR.

### Задача 3: документация, скилы, полевой прогон

**Файлы:** `docs/state/03`, `07`, `02` и копии; `demo/skills/docs/todoc-docs/SKILL.md`; `demo/notes/agent-contract.md`.

- [x] **Шаг 1:** раздел про `todoc tree` в `docs/state/03` и `07`; шаг в `todoc-docs` (когда `todoc tree`, а когда `docs tree`); абзац в контракте агента; `refresh_demo_state.py`; `sync`.
- [x] **Шаг 2: полевой прогон на демо** (только чтение): `tree --dir-type 'plan|idea'`, `tree --within skills --dir-type references --keep-empty`, `tree --lineage-for skills/process/bmad/bmad-wave-plan/references`, `tree --entity-type competitor --format json`; результаты — в §8.
- [x] **Шаг 3:** полный гейт; PR; отчёт пользователю с предложением закрыть план и идею.

## 6. Definition of Done

- [x] `todoc tree` в режимах поддерева и цепочки предков со схлопыванием, `skipped_dirs`, обрезкой пустых веток и `--keep-empty`.
- [x] Фильтры `--dir-type`, `--doc-type`, `--entity-type`, `--format`, теги; архив и окно проектов как у других выборок.
- [x] Ограниченный ответ (`--limit`, `--max-depth`) с честными признаками обрезки; текстовое дерево в `table|markdown`.
- [x] Документация и скил описывают команду; счётчики команд актуальны.
- [x] Полный pytest, 100 % веток, `validate --all` 0, `stale` 0, `linkcheck` 0/0, cliref и demo_state актуальны, полевой прогон в §8.

## 7. Риски и митигации

| Риск | В × В | Митигация | Владелец |
|---|---|---|---|
| Четвёртая команда «дерева» путает агента | С × С | Шаг в `todoc-docs`: `docs tree` — физическое дерево с курсором, `todoc tree` — типизированная проекция; в справке — одна строка различия | Задача 3 |
| Большой ответ на корне датасета | С × С | `--limit` (по умолчанию 200, максимум 1000), `truncated`, подсказка сузить | Задача 2 |
| Неочевидный тип папки (в демо 64 из 94 папок без своего типа) | В × С | Эффективный тип, как во всех фильтрах; описано в справке; поле `dir_type` у узла | Задача 1 |
| Расхождение с архивом и проектами | Н × В | Те же функции, что у `docs tree` (`resolve_archive_scope`, `_scoped_within`, `_in_scope`) | Задача 2 |

## 8. Прогресс и отклонения

### 8.0. Ход работ

- **Задачи 1–2 (PR #156):** ядро `application/tree_projection.py` (14 юнит-тестов) и команда `todoc tree` (20 CLI-тестов); полный прогон 2967 тестов, 100 % веток.
- **Отклонение 1:** `--limit` считает строки ответа (папки + элементы), а не только элементы: иначе с `--keep-empty` ответ не ограничен. Добавлены поля `returned_folders` и `items_truncated` (у узла с обрезанными элементами).
- **Отклонение 2 (попутный баг ядра):** в `folder_config._diag` подсказки по исправлению передавались позиционно и попадали в поле `severity` (список вместо `"error"`) у кодов `folder.config.invalid_json` и `folder.config.unknown_field`. Из-за этого битый `.config.json` не считался ошибкой ни в `validate`, ни в `docs tree`. Исправлено, регрессионный тест в `tests/unit/test_folder_config.py`; на демо `validate --all` по-прежнему 0.
- **Уточнение семантики:** папка без своего типа получает эффективный тип ближайшего типизированного предка (как во всех фильтрах `--dir-type`), поэтому схлопываются только папки с явно другим типом; без `--dir-type` подходят все папки и дерево равно физическому без пустых веток.

- **Задача 3 (PR #157):** раздел «Дерево по типам» в `docs/state/03`, `todoc tree` в списке выборок с `--scope active` (`docs/state/07`), шаг 9 скила `todoc-docs` и две строки шпаргалки, упоминание в контракте агента.
- **Полевой прогон на демо (только чтение, 2026-12-02):**

| Сценарий | Итог |
|---|---|
| `tree --dir-type 'plan\|idea'` | 3 папки (`ideas`, `plan`, вложенная `plan/after` по эффективному типу), 59 элементов |
| `tree --within skills --dir-type references` | 8 папок-корней `…/references`, 10 элементов, `skipped_dirs` 2–3 |
| `tree --lineage-for skills/process/bmad/bmad-wave-plan/references` | 3 узла (`.`, папка скила, `references`), с `--keep-empty` — 6 |
| `tree --entity-type competitor --format json` | 30 записей `kind: record` в `records/competitors` |
| `tree --dir-type competitors --doc-type competitor_card` | 1 папка, 30 карточек |
| `tree --dir-type archive` | пусто: папка `archive` в демо без файлов (видна с `--keep-empty`) |
| `tree --limit 1000` (весь датасет) | 93 папки, 514 элементов, без обрезки |

### 8.1. Аудит идеи (2026-12-02)

| # | Утверждение идеи | Факт в коде и демо | Решение в плане |
|---|---|---|---|
| A1 | «`docs tree` отдаёт плоские срезы `folders[:50]`» | Устарело: `docs tree` уже строит дерево (`folder_tree`, предки `context_only`), есть `--within`, `--dir-type` (по эффективному типу), теги, `--match`, `--max-depth`, `--limit/--cursor`, `--view tree\|flat` | Проблема остаётся только в части схлопывания, записей и цепочки предков; `docs tree` не трогаем (§2) |
| A2 | Пример `--within skills --dir-type skill` | В демо 64 из 94 папок без своего типа (`unknown`), включая корень и папки скилов; тип `skill` у папок не встречается, `references` — у 9 папок | Эффективный тип (§3); полевые примеры переписаны на реальные типы (задача 3) |
| A3 | Фильтр `--entity-type` для записей | Каждый JSON-файл есть и в `documents` (со своим `doc_type`), и в `records` (с `entity_type`) | Один элемент `kind: record` на файл; `--doc-type` и `--entity-type` объединяются (§4.2 п. 2) |
| A4 | `--max-depth` по сжатому дереву | В `docs tree` глубина физическая | Реализуем по идее (§4.2 п. 5) |
| A5 | Открытый вопрос про корень `.` | Корень демо — `unknown` | Корень становится узлом только если подходит по типу; иначе корнями выступают верхние подходящие папки (§4.2 п. 3) |
| A6 | Фаза 2: `docs tree` как обёртка | Риск сломать курсор, `--fields`, `--match`, golden-тесты | Вне скоупа (§2); возможна отдельной идеей |
| A7 | Вывод `markdown` | `docs tree --output markdown` печатает сырой словарь | Новое поле `tree_outline` и его печать в `envelope.render` (задача 2) |

### 8.2. Аудит плана

| Проверка | Итог |
|---|---|
| Каждый критерий §1 покрыт задачей | §1.1–1.4 — задача 1+2, §1.5 — задача 2, §1.6 — задачи 2–3 |
| Коды отказов существуют | `usage.unknown_value`, `usage.empty_filter`, `usage.path_not_found`, `usage.scope_conflict`, `project.out_of_scope` — уже есть с подсказками; новых кодов нет |
| Типы из примеров существуют в демо | `project`, `notes`, `research`, `references`, `plan`, `idea`, `competitors` (папки); `state_doc` (документ); `competitor` (запись) — да |
| Только чтение | Да: команда не пишет, в `_WRITE_COMMANDS` не добавляется |
| Архитектурный тест | Ядро — чистые функции без импорта адаптеров истории и реестра |
| Счётчики | 102 → 103 листовых, 36 → 37 команд верхнего уровня (проверить в задаче 2) |

