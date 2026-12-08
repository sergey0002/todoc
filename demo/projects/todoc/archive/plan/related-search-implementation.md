---
id: "doc:projects/todoc/archive/plan/related-search-implementation.md"
title: "Поиск связанных документов одной командой todoc relations search"
doc_type: plan
lang: ru
created: 2026-12-02
updated: 2026-12-07
status: done
status_basis: "Подтверждено пользователем до введения поля status_basis (2026-12-03); основание — в истории PR и сессий"
tags: ["plan", "relations", "search", "graph", "related", "covers", "cli"]
related: ["[[unified-related-entities-search]]", "[[entity-catalog-implementation]]", "[[agent-contract]]"]
covers: ["doc:projects/todoc/archive/ideas/unified-related-entities-search.md"]
derived_from: ["projects/todoc/archive/ideas/unified-related-entities-search.md#section:Предложение@sha256:325c9a944159b4eb865e9ec8065614e9ca1ae36e48fc53a25d408b3105b6a749"]
---

# Поиск связанных документов одной командой `todoc relations search` — план реализации

> **Исполнителю (агенту):** план самодостаточен — читай его, а не историю сессии.
> Работай по задачам сверху вниз; шаги отмечаются чекбоксами (`- [ ]`) в том же
> коммите, который делает шаг. Начинай всегда с первого неотмеченного.
> Каждая задача — отдельный PR в `master` после полного гейта. Закрытие плана и идеи — только по явной фразе пользователя.

**Суть простыми словами:** один вызов находит набор документов или записей (например, все активные планы) и сразу показывает всё, что с ними связано: идеи, задачи, упоминания в тексте, ссылки из полей `related` и `covers`, — с нужной подробностью и глубиной.
**Зачем сейчас:** сейчас для этого нужен перебор: `docs list`, а потом по одному `relations graph` на каждый документ. При этом связь «идея ↔ план» через поля `related`/`covers` вообще не видна, а `relations graph --from doc:<id>` для документа возвращает пусто.
**Что получим на выходе:** команду `todoc relations search` с выбором набора (`--from` или фильтры), фильтрами типов связей и типов связанных сущностей, подробностью `minimal|brief|full`, глубиной, видами `graph|tree`; исправленный `--from doc:<id>` у `relations graph|tree`.
**Чего ТОЧНО НЕ делаем:** не добавляем рёбра `related`/`covers` в выдачу `relations graph|tree` (меняет их контракт и эталоны — отдельная задача), не храним новые рёбра в индексе, не делаем полнотекстовый поиск (для `--query` — подстрока заголовка, пути и тегов).

**Цель:** единая проекция графа связей поверх снимка индекса (связи записей, упоминания, `related`, `covers`) с канонической идентификацией вершин и команда `todoc relations search`.
**Спека:** [идея unified-related-entities-search](../ideas/unified-related-entities-search.md); опоры — [план entity-catalog](entity-catalog-implementation.md), [контракт агента](../../references/agent-contract.md).
**Стек:** Python 3.11+, click; без новых runtime-зависимостей. Coverage — 100 % веток всего `src/todoc`.

## 1. Критерии успеха

1. `relations search --doc-type plan --status active --related-type idea --detail brief` возвращает активные планы и связанные с ними идеи, в том числе связанные только через `covers` или `related`.
2. Вершины идентифицируются однозначно: документ — `document_id`, JSON-файл с записью — `record_id`, термин — его id; упоминание по пути и ссылка по id указывают на одну вершину.
3. `--relation-type 'mention|covers'` и `--related-type 'idea|task'` — pipe-списки; не указано — всё; неизвестное значение (в том числе `all`) — `usage.unknown_value`.
4. `--detail minimal` — только `id` и `path`; `brief` — плюс `kind`, `type`, `title`, `status`; `full` — плюс `tags`, `dir_type`, `archived`, `updated`, `format`.
5. `--depth 0` — только набор без связей; `--depth N` — до N шагов; обход ограничен (`--limit` на набор с курсором, потолок вершин), обрезка честно видна.
6. `relations graph|tree --from doc:<id>` дают те же упоминания, что `--from <путь>`.
7. Полный гейт зелёный, полевой прогон на демо записан в §8.

## 2. Вне скоупа

- Рёбра `related`/`covers` в `relations graph|tree` и в индексе (идея просит «сквозь»; переносится в отдельную задачу после стабилизации новой команды).
- Ранжированный поиск для `--query` (используй `docs search`, затем `--from`).
- Направление обхода (`--direction`): рёбра обходятся в обе стороны, направление сохраняется в ребре.
- Режимы вывода как `--output graph|tree`: в todoc `--output` — сериализация, форма — `--view` (как у `relations graph`).

## 3. Глобальные ограничения

- Только чтение; ничего не пишет ни в данные, ни в `.todoc/`.
- Конвенция фильтров: не указано = всё; pipe-список; `all` не допускается.
- Архитектурный тест: `cli.py` и `application/*` не импортируют `todoc.adapters.history.*` и `todoc.application.registry`.
- Архив скрыт по умолчанию (`--scope`); в датасете с проектами вершины закрытых проектов — граница (видны, не раскрываются), как в `relations graph`.

## 4. Архитектура и файловая карта

### 4.1. Контракт команды

```bash
todoc relations search --root KB \
  [--from 'id|path|record_id[|…]' | [--doc-type 'plan|idea'] [--entity-type 'task'] [--status 'active|captured'] [--tag-in 'a|b'] [--within dir] [--query текст]] \
  [--relation-type 'mention|related|covers|references|…'] [--related-type 'idea|task|…'] \
  [--detail minimal|brief|full] [--depth 0-100] [--view graph|tree] [--limit N] [--cursor C] [--scope active|archive|all] \
  [--output json|table|markdown]
```

- `--from` и фильтры набора взаимоисключающие (`usage.error`); без того и другого набор — все документы и записи (по страницам).
- `--doc-type`/`--entity-type` набора объединяются; `--status` — `lifecycle_status` документа или `data.status` записи.
- Ответ, вид `graph`: `data.result.{seeds, nodes, edges, unresolved}`; `nodes` — проекция по `--detail`; ребро `{type_id, from, to, via, distance, provenance}`; `unresolved` — ссылки `related`/`covers`, которые не удалось сопоставить (`{source, value, candidates}`). Вид `tree`: `data.result.{trees, nodes, unresolved}`, где `trees` — по одному дереву на вершину набора: `{id, children: [{id, type_id, direction, children}]}`. `--output markdown` для `graph` добавляет `mermaid`.
- `meta`: `total` (вершин набора), `returned`, `next_cursor`, `truncated`, `nodes_truncated`, `depth`, `detail`.
- Отказы: `usage.error`, `usage.unknown_value`, `usage.empty_filter`, `relations.unknown_node` (вершина `--from` не найдена), `usage.path_not_found` (`--within`), `usage.scope_conflict`, `relations.multiple_roots`.

### 4.2. Граф

1. Вершины: каждый документ (`document_id`); JSON-файл с записью — `record_id`; карта «путь → вершина» и «id → вершина».
2. Рёбра: связи записей (`relations`, `type_id` как есть), упоминания (`mention`, источник и цель по пути → вершина; цель-термин — его id), `related` из front matter (`related`), `covers` (`covers`). Дубликаты `(type_id, from, to)` сливаются.
3. Разрешение `related`: `[[цель|подпись#якорь]]` → цель; `doc:…` — по id; точный путь; путь без расширения (`.md`/`.json`); имя или основа файла. Несколько кандидатов — сначала сужение по проекту (`scoped_link_candidates`), затем предпочтение Markdown перед JSON-зеркалом из `records/`; осталось больше одного или ни одного — в `unresolved`.
4. Обход: BFS от каждой вершины набора до `--depth`; ребро проходит фильтр `--relation-type`; соседняя вершина — фильтр `--related-type` (тип документа или записи) и видимость (архив, проект); вершина закрытого проекта не раскрывается. Потолок — 2000 вершин на страницу (`nodes_truncated`).
5. Порядок: набор — по пути; рёбра — по расстоянию, затем `type_id`, `from`, `to`.

### 4.3. Карта файлов

- Create: `src/todoc/application/related_search.py` — `build_graph(...)`, `resolve_wikilink(...)`, `traverse(...)`, `project_node(...)`, `build_trees(...)`.
- Modify: `src/todoc/cli.py` — команда `relations search`; нормализация `--from` в `relations graph|tree`.
- Modify: `docs/state/08-records-and-relations.md`, `docs/state/03-cli-reference.md`, `docs/state/02-cli-architecture.md`, `docs/state/cli.md` (генерируется), `README.md`, копии `demo/state/`, `demo/skills/docs/todoc-docs/SKILL.md` и шпаргалка, `demo/notes/agent-contract.md`.
- Test: `tests/unit/test_related_search.py`, `tests/cli/test_relations_search_cli.py`, `tests/unit/test_capability_registry.py` (счётчики).

## 5. Задачи

### Задача 1: ядро графа `related_search.py`

**Файлы:** Create `src/todoc/application/related_search.py`; Test `tests/unit/test_related_search.py`.

- [x] **Шаг 1: падающие тесты**: канонические вершины (запись по пути и по id — одна вершина); упоминание по пути; `related` всех форм (id, путь, путь без расширения, имя, подпись и якорь, неоднозначность, сужение по проекту, предпочтение Markdown, отсутствует); `covers`; слияние дублей; обход с глубиной 0/1/2, фильтрами типов связей и соседей, границей; потолок вершин; проекции `minimal|brief|full`; деревья.
- [x] **Шаг 2: реализация** по §4.2 (чистые функции над строками индекса).
- [x] **Шаг 3:** гейт модуля (100 % веток); PR вместе с задачей 2.

### Задача 2: команда `todoc relations search`

**Файлы:** Modify `src/todoc/cli.py`; Test `tests/cli/test_relations_search_cli.py`, `tests/unit/test_capability_registry.py`.

- [x] **Шаг 1: падающие тесты** CLI: набор по `--from` (id, путь, `record_id`, несколько через `|`) и по фильтрам (тип, статус, теги, `--within`, `--query`); взаимоисключение; отказы §4.1; архив; окно проектов (граница); `--view tree`; `markdown` с `mermaid`; пагинация набора.
- [x] **Шаг 2: реализация**.
- [x] **Шаг 3:** `render_cli_reference.py`; счётчики (листовых 103 → 104); полный гейт; PR.

### Задача 3: `--from doc:<id>` в `relations graph|tree`, документация, полевой прогон

**Файлы:** Modify `src/todoc/cli.py`; Test `tests/cli/test_relations_search_cli.py`; документы из §4.3.

- [x] **Шаг 1:** падающий тест и исправление: `--from doc:<id>` документа превращается в его путь до обхода (упоминания хранятся по путям), в `meta.scope` — `from_resolved`.
- [x] **Шаг 2:** раздел в `docs/state/08` и `03`, шаг скила `todoc-docs` и строка шпаргалки, абзац в контракте агента; `refresh_demo_state.py`; `sync`; полевой прогон на демо (только чтение) — в §8.
- [x] **Шаг 3:** полный гейт; PR; отчёт пользователю с предложением закрыть план и идею.

## 6. Definition of Done

- [x] `todoc relations search` с набором по `--from` и по фильтрам, рёбрами связей, упоминаний, `related` и `covers`, фильтрами типов связей и соседей.
- [x] Подробность `minimal|brief|full`, глубина, виды `graph|tree`, ограниченный ответ с курсором и честной обрезкой; `unresolved` для неразрешённых ссылок.
- [x] `relations graph|tree --from doc:<id>` находит упоминания.
- [x] Документация и скил описывают команду; счётчики команд актуальны.
- [x] Полный pytest, 100 % веток, `validate --all` 0, `stale` 0, `linkcheck` 0/0, cliref и demo_state актуальны, полевой прогон в §8.

## 7. Риски и митигации

| Риск | В × В | Митигация | Владелец |
|---|---|---|---|
| Взрыв графа на `--depth 100` от всего датасета | В × С | Страница набора (`--limit`, по умолчанию 20), потолок 2000 вершин, `nodes_truncated` | Задача 1 |
| Неоднозначные `related` дают ложные рёбра | С × С | Только однозначное разрешение, остальное — в `unresolved` с кандидатами | Задача 1 |
| Путаница `--entity-type`: в `relations graph` это тип связи (исторически), здесь — тип записи набора | С × С | Тип связи здесь — `--relation-type`, тип соседа — `--related-type`; в справке одна строка различия | Задача 2 |
| Медленная сборка графа на каждом вызове | Н × С | Один проход по индексу, словари по пути и id; 1100 упоминаний демо — миллисекунды | Задача 1 |

## 8. Прогресс и отклонения

### 8.0. Ход работ

- **Задачи 1–2 (PR #159):** ядро `application/related_search.py` (11 юнит-тестов) и команда `relations search` (16 CLI-тестов); полный прогон 2996 тестов, 100 % веток. На демо граф собирается за ~10 мс: 515 вершин, 1355 рёбер (893 упоминания, 267 `related`, 15 `covers`, остальное — связи записей), 15 неразрешённых ссылок.
- **Находка при реализации:** 30 карточек конкурентов (`competitors/*.md`) объявляют в front matter тот же id, что у JSON-записей (`competitor:…`). Правило: id принадлежит записи (она источник связей), Markdown-карточка получает вершину `doc:<путь>`; упоминания по пути карточки ведут к ней.
- **Уточнение:** вид `tree` — остовное дерево: каждая вершина показана один раз, по первому найденному ребру; все рёбра между парой вершин — в виде `graph`.

- **Задача 3 (PR #160):** `relations graph|tree --from doc:<id>` ищет по пути документа (`meta.scope.from_resolved`), связи на этот id переводятся на тот же путь; на демо `relations graph --from doc:plan/folderize-implementation.md` — было 0 рёбер, стало 7. Раздел в `docs/state/08` и `03`, шаг 10 скила `todoc-docs`, строка шпаргалки, раздел в контракте агента.
- **Полевой прогон на демо (только чтение, 2026-12-02):**

| Сценарий | Итог |
|---|---|
| `--doc-type plan --status done --related-type idea --limit 200` | 20 закрытых планов, 47 вершин; рёбра: 113 упоминаний, 80 `related`, 13 `covers`; 11 неразрешённых ссылок |
| `--doc-type idea --related-type plan --relation-type covers --limit 200` | 28 идей, 14 рёбер `covers` к планам |
| `--from doc:plan/related-search-implementation.md --depth 2` | 154 вершины, 195 рёбер |
| `--entity-type competitor --relation-type references --limit 200` | 30 записей, 60 рёбер `references` |
| `--from competitor:anythingllm --detail full` | 4 вершины, 3 ребра; вершина — запись, а не одноимённая карточка |
| `--depth 100 --limit 200` (весь датасет) | страница из 200 вершин набора, 402 вершины в ответе, курсор на следующую страницу |

### 8.1. Аудит идеи (2026-12-02)

| # | Утверждение идеи | Факт в коде и демо | Решение в плане |
|---|---|---|---|
| A1 | «`relations graph --type` — тип отношения» | Флаг переименован: сейчас `--entity-type` у `relations graph|tree` фильтрует **тип связи** (`--type` устарел) | В новой команде тип связи — `--relation-type`, тип соседа — `--related-type`; `--entity-type` — тип записи набора, как в `records list` |
| A2 | Связи читаются через `graph_neighbors` | Связи записей идут по `record_id` (`competitor:…`, `document:…`), упоминания — по **путям** файлов (1095 упоминаний, 1085 на пути, 10 на термины) | Канонические вершины (§4.2 п. 1); попутно найден баг: `relations graph --from doc:plan/folderize-implementation.md` — 0 рёбер, `--from plan/folderize-implementation.md` — 7 (задача 3) |
| A3 | `related` не трассируется | Верно: 65 документов с `related`, в индекс как рёбра не попадают. Из 279 ссылок однозначно разрешаются по имени 235, по id 4, неоднозначны 18, не найдены 22 (часть — пути без расширения, например `plan/skill-manager`) | Разрешение с путём без расширения и предпочтением Markdown, остаток — в `unresolved` (§4.2 п. 3) |
| A4 | Связь идея ↔ план — через `related` | Главная связь — поле `covers` плана (11 документов, 14 ссылок, все по id); идея его не упоминает | Рёбра `covers` добавлены (§4.2 п. 2) |
| A5 | `--output graph|tree|table|json` | В todoc `--output` — только сериализация `json|table|markdown`, форма — `--view` | `--view graph|tree`, `markdown` добавляет `mermaid` (§2) |
| A6 | Пример `--entity-type idea,document` через запятую | Конвенция — `|` | Только `|` |
| A7 | `--status-missing` в примере | Такого флага нет; есть `--status-not` у `docs list` | Не вводим; набор без статуса — без `--status` |
| A8 | «Применить сквозь в `relations graph`/`tree`» | Меняет их контракт и эталоны | Вне скоупа v1 (§2); исправляем только `--from doc:<id>` |

### 8.2. Аудит плана

| Проверка | Итог |
|---|---|
| Каждый критерий §1 покрыт задачей | §1.1–1.5 — задачи 1–2, §1.6 — задача 3, §1.7 — задачи 2–3 |
| Коды отказов | `usage.*`, `relations.multiple_roots` уже есть; новый `relations.unknown_node` — с подсказкой в `guidance/ru.json` |
| Только чтение | Да: в `_WRITE_COMMANDS` не добавляется |
| Счётчики | 103 → 104 листовых, верхний уровень не меняется (37) |
