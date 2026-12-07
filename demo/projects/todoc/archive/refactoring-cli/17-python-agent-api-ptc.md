---
id: doc:projects/todoc/archive/refactoring-cli/17-python-agent-api-ptc.md
title: "Этап 17: P2/P3 — Публичный Python Agent API (todoc.sdk) по стандарту PTC"
doc_type: research_report
lang: ru
created: 2026-12-07
updated: 2026-12-07
repo_source: "docs/refactoring-cli/17-python-agent-api-ptc.md"
status: "done"
tags: ["imported", "research-report", "refactoring-cli"]
---

# Этап 17: P2/P3 — Публичный Python Agent API (`todoc.sdk`) по стандарту PTC

**Цель:** открыть публичный типизированный Python-API (`todoc.sdk` /
`DatasetSession`) по стандарту Programmatic Tool Calling (PTC / Code Mode), чтобы
агент мог решать многошаговые задачи чтения, поиска, графа, аналитики и
пакетной подготовки записей **за один ход** — без цепочки subprocess-команд,
временных файлов и переполнения контекста. Поверх того же application-слоя, что
и CLI (`P11`): один смысл, разные транспорты.

**Входные условия:** Этап 9–13 (логика вынесена из `cli.py` в `application/`),
Этап 5 (capability-registry), Этап 7 (конструктор ответа/exit-codes), Этап 8
(guidance-каталог), Этап 4 (контрактные тесты), Этап 13 (фильтры/поиск/ранжирование).

**Источник:** [`docs/research/programmatic-tool-calling-and-python-api.md`](../../.research/programmatic-tool-calling-and-python-api.md)
(§0–§8, 2026-11-28); координация с [`docs/plan/mcp-adapter.after.md`](../../plan/after/mcp-adapter.after.md)
§6.3 (MCP Code Mode).

## Зачем (концепция одной плоскости)

CLI идеален для **одиночных** вызовов (`N = 1..2`), CI-гейтов и деструктивных
операций. Но для **многошаговых** агентских сессий каждый subprocess
пересобирает контекст, десериализует индекс и сбрасывает в промпт сырые
JSON-конверты. Живой замер по корпусу `demo/` (8-шаговый триаж):

| Метрика | 8 вызовов CLI (subprocess) | 1 ход через `todoc.sdk` |
|---|---|---|
| Ходов LLM | 8 | **1** |
| Локальное время | 3 747,6 мс | **1 191,5 мс** |
| Токенов в контекст | ~11 000 | **~420** (−96,1 %) |
| Временные файлы | нужны | **0** |

`todoc.sdk` — это **третья плоскость** (после прямой правки файлов и простого
CLI), но не вторая истина: он обязан вызывать те же функции `application/`,
что и CLI (`P11`). Поэтому этот этап **возможен только после Этапов 9–13** —
без выноса логики из `cli.py` SDK пришлось бы дублировать семантику.

## Задачи

### 1. Устранить предпосылку: чистое чтение без записи на диск

- Разделить `ensure_index()` на чистую загрузку/in-memory сборку
  (`mode="readonly"`) и явную публикацию (`mode="readwrite"`).
- В `mode="readonly"` (по умолчанию!) при актуальном `CURRENT.json` снимок
  читается с диска; при грязном корпусе/отсутствии индекса — **эфемерный
  снимок в памяти**, без единой записи в `.todoc/index/` и `.todoc/history/`.
- Внедрить сессионный in-memory кэш разобранных документов и токенов по ключу
  `(rel_path, content_hash)` с подхватом `.todoc/cache/parse/` — чтобы повторный
  `search` внутри одной сессии укладывался в `< 10 мс`.
- **Гейт:** никакие вызовы в `mode="readonly"` не пишут в `.todoc/index/` и
  `.todoc/history/` (тест «чтение не пишет» — усиленный, на сессиях).

### 2. Создать публичный пакет `src/todoc/sdk/`

- Весь фасад: `session.py`, `types.py`, `__init__.py`, **`__init__.pyi`**
  (эталонный контракт), маркер `py.typed`.
- `open_session(root=".", mode="readonly") -> DatasetSession` с поддержкой
  контекстного менеджера (`with open_session(...) as ds:`).
- Пространства имён: `ds.docs`, `ds.records`, `ds.relations`, `ds.staleness`,
  `ds.types` — читающие методы (Tier A, ~35 команд CLI, консолидировано в
  **~18 методов**).
- `ds.resolve(ref)` — единый кросс-резолвер `rel_path` ↔ `document_id` ↔
  `record_id` (закрывает ручной `grep` по BUG-013).
- `Page[T]` как единый контейнер списка: `items`, `total`, `truncated`,
  `next_cursor` (`P7`) — переиспользует envelope-механику Этапа 7.
- `detail="concise" | "detailed"` + `fields=` — управление плотностью выдачи.

### 3. Реализовать `TodocSDKError` по смыслу `P15`

- `TodocSDKError(code, exit_code, path, fix_hint, suggested_fixes)`.
- `exit_code` (2..6) совпадает с таблицей exit-codes Этапа 7 — один контракт.
- `fix_hint`/`suggested_fixes` — из guidance-каталога Этапа 8 (enum-значения,
  неизвестное поле, конфликт CAS). `__str__()` даёт краткую подсказку, не
  многостраничный стек-трейс.

### 4. Добавить безопасную пагинацию и защиту от усечения

- Каждый списочный метод возвращает `Page[T]` с честным `truncated: bool`
  и `total: int`.
- Хелпер `ds.collect_all(..., max_items=500)` — жёсткий предохранитель, чтобы
  скрипт агента не принял первую страницу за весь датасет.
- Повторный вызов с тем же `cursor` — детерминированный.

### 5. Реализовать plan-first мутации (Tier B, Волна 3)

- `ds.batch_plan()` → `BatchPlanBuilder`: принимает словари записей и
  структурные правки **в памяти**, без `/tmp/*.json` (смягчает `P1-9`).
- Валидация JSON Schema и графа отношений **с учётом всех новых `record_id`
  в этом же батче**.
- `preview()` — детерминированный `BatchWritePlanDict` с `plan_digest`
  (`sha256:...`) для review-first.
- `ds.apply_plan(plan, expected_digest=..., idempotency_key=...)`:
  - применяет пачку **атомарно** (с откатом при конфликте CAS);
  - пишет одно групповое событие истории с `idempotency_key` (повтор с
    тем же ключом идемпотентный, без дублей);
  - пересобирает индекс **ровно один раз** (закрывает `DESIGN-Q02`).
- Файловый лок `.todoc/write.lock` (`fcntl.flock` / `msvcrt`) вокруг
  `apply_plan`/`sync_files`/`rebuild_index`; читающие сессии лок не берут
  (смягчает `P2`).
- В CLI добавить совместимый флаг `--plan-file` (опция из `DESIGN-Q02`).

### 6. Закрыть `BUG-011` / `BUG-016` на SDK-уровне

- `ds.staleness.inspect()` сразу отдаёт и старый, и вычисленный актуальный якорь
  (`path#frag@sha256:...`) — устраняет внешний подсчёт хешей (BUG-011).
- Операторы фильтрации (`$in`, `$gte`, ...) — явный контракт в `.pyi`
  (FilterOps) — закрывает непрозрачность `records query` (BUG-016).

### 7. Обновить `SKILL.md` и бенчмарк (Волна 4)

- Добавить правило маршрутизации на 8 строк (без раздувания входного скила):
  проза `.md` → `Write`/`Edit` + `todoc sync`; одиночная команда/гейт/деструктивные
  → простой CLI; сложная выборка (3+ шагов), кросс-резолв, граф, кастомный
  расчёт, пачка записей → `todoc.sdk`.
- Добавить в `bench/` сравнительный замер `CLI-цепочка vs PTC-SDK` по токена
  и времени.

## Обратная совместимость

- **CLI не меняется.** Все 69 leaf-команд, опции, атрибуты, exit-codes 0–6
  и envelope — без изменений. `todoc.sdk` — **аддитивная** плоскость, не
  замена CLI.
- **Деструктивные/транзакционные операции (Tier D:** `revert`,
  `change apply/revert/archive`, `history gc/adopt`, `init`, `tag`,
  `skills import/attach`) — **не включаются в SDK**; остаются только прямые
  CLI-команды. Исключение их из песочницы исключает дублирование побочного
  эффекта при ретрае упавшего скрипта (Rerun Write Duplication Hazard).
- **Прямая правка Markdown остаётся в файловых инструментах** (`Write`/`Edit`
  + `todoc sync`) — `todoc.sdk` не превращается в текстовый процессор для
  прозы.
- **Один источник правил (`P11`):** SDK обязан вызывать те же `application/`-
  функции (`validator.py`, `write.py`), что и CLI — запрещено дублировать
  валидацию.
- **Нет выполнения кода из `DATA_ROOT` (`P3`, `P10`):** скрипт вызывает
  установленный пакет `todoc.sdk`; в `DATA_ROOT` лежат только декларативные
  `.md`/`.json`/`.csv` и схемы `.todoc/`.

## Проверки (гейт этапа)

- `mypy --strict src/todoc/sdk` — 0 ошибок.
- Размер `__init__.pyi` ≤ ~1 300 токенов (compact PTC-контракт).
- **Паритет ответов SDK и CLI** на контрактных (golden) тестах Этапа 4.
- Покрытие `src/todoc` = **100 %** (гейт `AGENTS.md`).
- Тест «чтение не пишет» (readonly-сессия) — нулевая мутация `.todoc/`.
- Повторный `search` внутри сессии — `< 10 мс` на `demo/`.
- Пакет 10 связанных записей: `preview()` за 1 вызов, `apply_plan()` за 1,
  1 пересборка индекса; повтор с тем же `idempotency_key` идемпотентен.
- `todoc validate --root demo --all` = 0 диагностик; linkcheck = 0 broken.
- Бенчмарк: снижение расхода токенов на многошаговых сценариях ≥ **70 %**.

## Чек-лист завершения

Состояние: **реализовано** (Stage 17, все гейты зелёные).

- [x] `ensure_index()` разделён на readonly/readwrite; readonly не пишет.
- [x] Сессионный in-memory кэш парсинга + кэш результатов поиска; повторный search < 10 мс (0.003 мс на demo).
- [x] `src/todoc/sdk/` создан (`session.py`, `types.py`, `__init__.py`, `__init__.pyi` 540 сл., `py.typed`); `open_session()` + `DatasetSession` + пространства имён docs/records/relations/staleness/types.
- [x] `ds.resolve()` — кросс-резолв path/document_id/record_id/relation/folder (BUG-013).
- [x] `Page[T]` + `truncated`/`total`/`cursor`; `docs_collect_all` с предохранителем `max_items=500`.
- [x] `TodocSDKError` с `code`/`exit_code`/`path`/`fix_hint`/`suggested_fixes` (exit-code совпадает с CLI).
- [x] `batch_plan()` → `BatchPlanBuilder` (preview = `build()` + `to_dict()` с `plan_digest`) / `apply_plan()` с CAS, идемпотентностью по `idempotency_key`, откатом при сбое.
- [x] `.todoc/write.lock` (flock) вокруг apply_plan; CLI-команда `plan apply --plan-file`.
- [x] `BUG-011` (`staleness_inspect` — старый и актуальный якорь) и `BUG-016` (FilterOps-контракт в `.pyi`) закрыты на SDK.
- [x] `SKILL.md` правило маршрутизации; бенчмарк `bench/bench_cli_vs_sdk.py`: −93.8 % токенов, −88.5 % времени (gate ≥ 70 %).
- [x] Паритет SDK↔CLI (применяем те же `application/`-функции, P11); coverage 100 % (на момент этапа: 10384 стм. / 3842 ветв.; финальная сверка — 10607 стм. / 3914 ветв. в `baseline-results.md`); `mypy --strict src/todoc/sdk` = 0 ошибок; validate/linkcheck/render — green.

## Что не делать

- Не выносить в SDK деструктивные/транзакционные команды (Tier D) — они
  остаются в прямом CLI.
- Не дублировать валидацию/запись в SDK в обход `application/` (`P11`).
- Не делать SDK текстовым процессором для правки прозы `.md`.
- Не открывать `apply_plan` без `expected_digest` + `idempotency_key` и без
  явного `mode="readwrite"`.
- Не ставить в SDK «на всякий случай» сырые внутренние объекты — только
  JSON-сериализуемые `TypedDict` (совместимость с CPython и изолированными
  рантаймами).
- Не переносить «всё подряд» в SDK — для `N = 1..2` простые CLI-вызовы
  оптимальнее (антипаттерн PTC-оберты).

## Связь с остальными этапами и с MCP

- **Этап 17 опирается на 9–13** (вынос логики) — без этого SDK невозможен без
  дублирования.
- **Этап 5 (registry)** — источник истины и для CLI, и для SDK, и для будущего
  MCP-адаптера.
- **`docs/plan/mcp-adapter.after.md` §6.3:** после появления `todoc.sdk` MCP
  Code Mode сводится к **3 компактных инструментам** (`todoc_api_stub`,
  `todoc_run_readonly`, `todoc_apply_batch_plan`) вместо десятков схем — SDK
  делает MCP-поверхность компактной и безопасной.
