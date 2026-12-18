---
id: "doc:projects/todoc/archive/plan/plan-audit-implementation.md"
title: "Аудит плана против связанных и реализованных планов: derived_from в графе, коллизии и команда todoc plan audit"
doc_type: plan
lang: ru
created: 2026-12-05
updated: 2026-12-17
status: done
status_basis: "делай — закрыть план plan-audit-implementation и перенести в архив (2026-12-17)"
tags: [plan, audit, relations, graph, derived-from, collisions, cli]
related: ["[[related-search-implementation]]", "[[bmad-wave-planning-skills]]", "[[overview-tags-reanchor]]", "[[agent-contract]]"]
covers: ["doc:projects/todoc/archive/ideas/plan-audit-consistency.md"]
derived_from: ["projects/todoc/archive/ideas/plan-audit-consistency.md#section:Предложение@sha256:e45acc26935ba8a75a31cf610fb245866b63a3c9ca53b9a5b859dba1d3d18dba"]
---

# Аудит плана против связанных и реализованных планов: derived_from в графе, коллизии и команда todoc plan audit — план реализации

> **Исполнителю (агенту):** план самодостаточен — читай его, а не историю сессии.
> Работай по задачам сверху вниз; шаги отмечаются чекбоксами (`- [ ]`) в том же
> коммите, который делает шаг. Начинай всегда с первого неотмеченного.
> Каждая задача — отдельный PR в `master` после полного гейта.

**Цель:** один read-only вызов `todoc plan audit` собирает связанные открытые,
завершённые и архивные планы и идеи, участки для чтения, коллизии файлов с
реализованными планами, дрейф якорей и битые ссылки, чтобы сверка нового плана
не требовала полного перечитывания корпуса.
**Спека:** [идея plan-audit-consistency](../ideas/plan-audit-consistency.md);
опоры — [план related-search](related-search-implementation.md),
[BMAD-план](bmad-wave-planning-skills.md), [контракт агента](../../references/agent-contract.md).
**Стек:** Python 3.11+, click; без новых runtime-зависимостей. Coverage — 100 % веток всего `src/todoc`.

## 1. Критерии успеха

1. `relations search --from doc:<план>` в выдаче содержит рёбра `derived_from`
   на источник и `implements` от задач; JSON-зеркало плана не образует отдельную
   вершину (`graph.canonical("records/documents/<slug>.json") == document_id`).
2. `plan portfolio` возвращает `done_collisions`: пересечения файлов открытого
   плана с файлами планов в фазе `done`; существующий `file_collisions`
   (open ↔ open) не меняется.
3. `todoc plan audit --root demo --id doc:<план>` возвращает `plan`, `related`
   (с `role`, `phase`, `relation_types`, `distance`), `sections`, `collisions`,
   `unresolved` и `stale`; ответ не пишет и не публикует индекс.
4. Неизвестный id — `plan.audit_unknown`, не-план — `plan.audit_not_plan`
   (exit 2); `--limit/--cursor` работают по `related.items`.
5. `plan audit` группирует бизнес-слой (`term`, `rule`, `decision`, `change`,
   `flow`, `bounded_context`, `domain_event`, `api_endpoint`, `slo`, `dependency`,
   `spec_doc`, `state_doc`, `adr`, `glossary_entry`) в `business.by_group`; для
   каждого элемента — статус, фаза и `stale`; ссылка плана на `superseded`,
   `rejected`, `archived`, `reverted` или `deprecated` версию даёт
   `plan.audit_superseded_dependency`; `sections` указывает JSON Pointer на
   `statement` правила, `decision` решения, `definition` термина и
   `requirements_delta` изменения, а `business.history` показывает цепочки
   `supersedes` между связанными версиями.
6. `validate --root demo --all` = 0; `docs links --root demo` = 0; полный
   `pytest` и покрытие 100 %; полевой прогон на демо записан в §8.

## 2. Вне скоупа

- Новые front matter поля (`invariants:`) и машинная проверка «план не
  противоречит ADR/state»: в этой версии аудит собирает факты, а семантику
  сверяет модель по `sections`.
- Массовое исправление существующих 17 битых `related` в демо: аудит их
  показывает, миграция — отдельное решение пользователя.
- Ранжирование кандидатов по релевантности и полнотекстовый поиск: порядок —
  фаза, затем путь.
- Изменение поведения `relations graph|tree` (они по-прежнему не показывают
  `derived_from`; новое ребро живёт в `relations search` и `plan audit`).
- Автоматическое чтение `sections` тел: команда отдаёт заголовки и строки,
  читает агент через `docs read --section`.

## 3. Глобальные ограничения

- `plan audit` — только чтение: не пишет в данные, `.todoc/index`, `.todoc/history`.
- Конвенция фильтров: не указано = всё; pipe-список; `all` не допускается.
- Архитектурный тест: `cli.py` и `application/*` не импортируют
  `todoc.adapters.history.*` и `todoc.application.registry`.
- Архив: `plan audit` по умолчанию `--scope all` (аудит обязан видеть
  реализованное и архивное); `plan portfolio` и `relations search` сохраняют
  свои дефолты.
- Счётчик листовых команд: 108 → 109; эталон `docs/state/cli.md` перегенерировать.
- Эталонные ответы (golden) не меняются без осознанного обновления.

## 4. Архитектура и файловая карта

### 4.1. Контракт `plan audit`

```bash
todoc plan audit --root KB --id 'doc:plan/<slug>.md' \
  [--depth 0-10] [--scope active|archive|all] \
  [--limit 1-500] [--cursor C] [--output json|table|markdown]
```

Ответ:

```json
{
  "plan": {"id": "doc:plan/x.md", "path": "plan/x.md", "doc_type": "plan", "status": "active", "phase": "open"},
  "related": {
    "by_phase": {"open": 1, "deferred": 0, "done": 2, "dropped": 0, "unknown": 1},
    "items": [
      {"id": "doc:ideas/i.md", "path": "ideas/i.md", "doc_type": "idea", "status": "done",
       "phase": "done", "role": ["covered_idea", "source"], "relation_types": ["covers", "derived_from"],
       "distance": 1}
    ]
  },
  "sections": [{"doc": "doc:plan/x.md", "heading": "1. Критерии успеха", "line": 20}],
  "collisions": {"open": [], "done": [{"file": "src/todoc/x.py", "open": ["doc:plan/x.md"], "done": ["doc:plan/old.md"]}]},
  "business": {
    "by_group": {"rule": 2, "decision": 1, "term": 3, "change": 0, "flow": 1, "domain": 0, "spec": 1},
    "items": [
      {"id": "rule:no-funds-v1", "group": "rule", "status": "superseded", "phase": "dropped",
       "role": ["reference"], "distance": 1, "stale": false, "pointer": "/statement"}
    ],
    "history": [{"from": "rule:no-funds-v2", "to": "rule:no-funds-v1"}],
    "warnings": [{"code": "plan.audit_superseded_dependency", "id": "rule:no-funds-v1",
                  "status": "superseded"}]
  },
  "unresolved": [{"source": "doc:plan/x.md", "field": "related", "value": "[[dup]]", "candidates": ["a/dup.md", "b/dup.md"]}],
  "stale": []
}
```

- `role` — `source` (исходящий `derived_from`), `dependent` (входящий),
  `covered_idea` (исходящий `covers`), `implementer` (входящий `implements`),
  `sibling` (`related`), `mention`, `reference`; прочие типы — как есть.
- Порядок `related.items` — фаза (`open`, `deferred`, `done`, `dropped`,
  `unknown`), затем путь, затем id.
- `sections` — заголовки и строки участков плана и связанных markdown-документов:
  «Критерии успеха», «Вне скоупа», «Глобальные ограничения», «Definition of Done»,
  «Прогресс и отклонения», «Суть», «Проблема», «Предложение»; для бизнес-записей —
  JSON Pointer на `statement`/`decision`/`definition`/`requirements_delta`.
- `business.items` — те же связанные узлы, отфильтрованные до бизнес-групп
  §4.4; `pointer` — поле записи или `null`; `stale` — есть ли у узла дрейф
  `derived_from`; `business.warnings` — устаревшие зависимости плана.

### 4.2. Граф: зеркало и `derived_from`

1. Зеркало `records/documents/<slug>.json` (`entity_type: document`,
   `data.source_path` на существующий md) не создаёт вершину: его `record_id`
   и путь становятся алиасами md-документа `doc:<path>`.
2. Ребро `derived_from`: владелец → источник. Источник — строка
   `path[#section:…|#/pointer]@sha256:…` front matter или объект `{path: …}` в
   `data.derived_from` записи; путь резолвится через `graph.aliases` (id, путь,
   путь без расширения, имя/стем). Нерезолвимый — в `unresolved`.
3. `derived_from` добавляется в `DERIVED_TYPES` (`mention`, `related`, `covers`,
   `derived_from`) — CLI принимает его в `--relation-type`.

### 4.3. Коллизии с реализованными планами

`wave_candidates(..., phases=("open",))` сохраняет текущее поведение.
`wave_report` дополнительно строит `done_owners` по планам в фазе `done` и отдаёт
`done_collisions` — только файлы, встречающиеся и у открытого, и у завершённого
плана; каждый элемент `{file, open: [...], done: [...]}`. `file_collisions`
(open ↔ open) остаётся неизменным.

### 4.4. Бизнес-слой и его история

Аудит не вводит новых хранилищ: он читает уже существующие типы и показывает,
на какой именно элемент словаря или бизнес-логики опирается план.

| Группа | Типы узлов | Что проверяется |
|---|---|---|
| `term` | `term`, `glossary_entry` | определение и `source_path` статьи глоссария |
| `rule` | `rule` | `statement`, `examples`, `status`; версии через `supersedes` |
| `decision` | `decision` | `decision`, `rationale`, `status` |
| `change` | `change` | `status`, `requirements_delta`, `applied_at` |
| `flow` | `flow`, `flow_doc` | запись флоу и её витрина |
| `domain` | `bounded_context`, `domain_event`, `api_endpoint`, `slo`, `dependency` | принадлежность и контракт |
| `spec` | `spec_doc`, `state_doc`, `adr` | секции требований/состояния/решения |

- Группа вычисляется по `node["type"]` записи, а не по `doc_type` зеркала:
  у JSON-записи `doc_type` равен `record`, поэтому `rule` иначе потеряется.
- Фаза записи не выводится из `status_phases` документа: для записей
  действует собственный словарь `RECORD_PHASES` (`active|accepted|proposed|
  in_progress|blocked|draft` → `open`; `applied|archived` → `done`;
  `superseded|rejected|reverted|deprecated` → `dropped`).
- `business.history` — только рёбра `supersedes` между узлами окрестности:
  `{"from": "rule:x-v2", "to": "rule:x-v1"}`. Старая версия не удаляется,
  поэтому история остаётся проверяемой и после реализации задач.
- Ссылка плана на устаревшую версию — предупреждение, не ошибка: план может
  осознанно описывать миграцию. Код `plan.audit_superseded_dependency` попадает
  в `diagnostics` и `business.warnings`.
- `sections` для записей — указатели на поля: правило → `/statement`, решение →
  `/decision`, термин → `/definition`, изменение → `/requirements_delta`.
  Для markdown-документов — заголовки секций, как в §4.1.

### 4.5. Карта файлов

- Create: `src/todoc/application/plan_audit.py` — `build_plan_audit(...)`,
  `_role`, `_sections`, `_business_group`, `RECORD_PHASES`, константы
  `AUDIT_UNKNOWN`, `AUDIT_NOT_PLAN`, `BUSINESS_GROUPS`, `STALE_BUSINESS_STATUSES`.
- Modify: `src/todoc/application/related_search.py` — `DERIVED_TYPES`,
  `build_graph` (зеркало, `derived_from`), docstring модуля.
- Modify: `src/todoc/application/portfolio.py` — `wave_candidates(phases=…)`,
  `touched_files`, `done_collisions` в `wave_report`.
- Modify: `src/todoc/cli.py` — команда `plan audit`; чтение текстов планов и идей
  для `plan portfolio` расширяется до фаз `open|done`.
- Test: `tests/unit/test_related_search.py`, `tests/unit/test_wave_cli_helpers.py`,
  `tests/unit/test_plan_audit.py`, `tests/cli/test_plan_audit_cli.py`,
  `tests/unit/test_capability_registry.py`.
- Docs/flow: `docs/state/03-cli-reference.md`, `docs/state/08-records-and-relations.md`,
  `docs/state/cli.md` (генерируется), копии `demo/state/`,
  `demo/notes/agent-contract.md`, `demo/skills/process/todoc-plan/SKILL.md`,
  `demo/records/agent_flows/plan-audit.json` (+ витрина `demo/flows/agent/plan-audit.md`), `demo/HOME.md`.

## 5. Задачи

### Задача 1: зеркало документа — та же вершина, что md

**Файлы:**
- Modify: `src/todoc/application/related_search.py:77-110`
- Test: `tests/unit/test_related_search.py`

**Интерфейсы:**
- Consumes: `build_graph(documents, records, relations, mentions) -> Graph`.
- Produces: та же сигнатура; `graph.canonical(record_id)` и
  `graph.canonical(mirror_path)` указывают на `document_id` md-документа.

- [x] **Шаг 1: падающий тест**

```python
def test_document_mirror_merges_with_its_markdown_source():
    plan = doc("plan/p.md", "plan", status="active")
    mirror = doc("records/documents/plan-p.json", "plan", status="active")
    records = [{"record_id": "document:plan-p", "entity_type": "document",
                "path": "records/documents/plan-p.json",
                "data": {"source_path": "plan/p.md", "doc_type": "plan"}}]
    relations = [{"type_id": "implements", "source_id": "task:t",
                  "target_id": "document:plan-p", "source_path": "tasks/t.json",
                  "source_pointer": "/relations/0"}]
    graph = build_graph([plan, mirror, doc("tasks/t.json", "record")], records, relations, [])
    assert "doc:records/documents/plan-p.json" not in graph.nodes
    assert graph.canonical("document:plan-p") == "doc:plan/p.md"
    assert graph.canonical("records/documents/plan-p.json") == "doc:plan/p.md"
    assert ("implements", "task:t", "doc:plan/p.md") in edge_set(graph.edges)
```

- [x] **Шаг 2: убедиться, что тест падает**

Run: `pytest tests/unit/test_related_search.py::test_document_mirror_merges_with_its_markdown_source -v`
Expected: FAIL — `doc:records/documents/plan-p.json` присутствует, ребро ведёт в `document:plan-p`.

- [x] **Шаг 3: реализовать слияние**

Перед циклом документов в `build_graph`:

```python
doc_by_path = {doc["path"]: doc for doc in documents}
mirror_targets: dict[str, str] = {}
for record in records:
    source = (record.get("data") or {}).get("source_path")
    if record.get("entity_type") == "document" and isinstance(source, str) and source in doc_by_path:
        mirror_targets[record["path"]] = source
```

В цикле документов первым делом:

```python
if doc["path"] in mirror_targets:
    by_path.pop(doc["path"], None)
    continue
```

После цикла документов и защитного цикла записей:

```python
for record in records:
    source = mirror_targets.get(record["path"])
    target = graph.aliases.get(source) if source else None
    if target is not None:
        graph.aliases[record["record_id"]] = target
        graph.aliases[record["path"]] = target
```

- [x] **Шаг 4: тест проходит**

Run: `pytest tests/unit/test_related_search.py -v`
Expected: PASS, прежние тесты зеркал и карточек конкурентов зелёные.

- [ ] **Шаг 5: коммит**

```bash
git add src/todoc/application/related_search.py tests/unit/test_related_search.py
git commit -m "feat(relations): merge document mirrors with their markdown source"
```

### Задача 2: `derived_from` как ребро графа

**Файлы:**
- Modify: `src/todoc/application/related_search.py:24`, `:130-145`
- Test: `tests/unit/test_related_search.py`

**Интерфейсы:**
- Consumes: `Graph.add(type_id, source, target, via, provenance)`.
- Produces: ребро `derived_from` (владелец → источник); `DERIVED_TYPES`
  содержит `"derived_from"`.

- [x] **Шаг 1: падающие тесты**

```python
def test_derived_from_edges_from_front_matter_and_records():
    docs = [doc("plan/p.md", "plan", derived_from=["ideas/i.md#section:Предложение@sha256:abc"]),
            doc("ideas/i.md", "idea"), doc("plan/r.md", "plan"),
            doc("records/documents/plan-r.json", "plan")]
    records = [{"record_id": "document:plan-r", "entity_type": "document",
                "path": "records/documents/plan-r.json",
                "data": {"source_path": "plan/r.md", "derived_from": [{"path": "ideas/i.md"}]}}]
    graph = build_graph(docs, records, [], [])
    assert ("derived_from", "doc:plan/p.md", "doc:ideas/i.md") in edge_set(graph.edges)
    assert ("derived_from", "doc:plan/r.md", "doc:ideas/i.md") in edge_set(graph.edges)

def test_derived_from_unresolved_target_is_reported():
    graph = build_graph([doc("plan/p.md", "plan",
                             derived_from=["ideas/gone.md#section:X@sha256:abc"])], [], [], [])
    assert graph.unresolved == [{"source": "doc:plan/p.md", "field": "derived_from",
                                 "value": "ideas/gone.md#section:X@sha256:abc", "candidates": []}]
```

- [x] **Шаг 2: убедиться, что тесты падают**

Run: `pytest tests/unit/test_related_search.py -k derived_from -v`
Expected: FAIL — рёбер `derived_from` нет.

- [x] **Шаг 3: реализовать**

Расширить `DERIVED_TYPES`:

```python
DERIVED_TYPES = ("mention", "related", "covers", "derived_from")
```

Добавить helper рядом с `_as_list`:

```python
def _anchor_path(value: Any) -> str | None:
    """``path#section:H@sha256:…`` or ``{path: …}`` → path; anything else → None."""
    if isinstance(value, dict):
        path = value.get("path")
        return str(path) if isinstance(path, str) and path else None
    if not isinstance(value, str):
        return None
    head = value.rpartition("@")[0] if value.rpartition("@")[2].startswith("sha256:") else value
    return head.partition("#")[0] or None
```

В цикле front matter документов после `covers`:

```python
for value in _as_list(attributes.get("derived_from")):
    target_path = _anchor_path(value)
    target = graph.aliases.get(target_path) if target_path else None
    if target is None:
        graph.unresolved.append({"source": graph.canonical(doc["path"]), "field": "derived_from",
                                 "value": str(value), "candidates": []})
    else:
        add("derived_from", doc["path"], target, "front_matter",
            {"path": doc["path"], "field": "derived_from"})
```

После цикла документов — для записей:

```python
for record in records:
    for value in _as_list((record.get("data") or {}).get("derived_from")):
        target_path = _anchor_path(value)
        target = graph.aliases.get(target_path) if target_path else None
        if target is None:
            graph.unresolved.append({"source": record["record_id"], "field": "derived_from",
                                     "value": str(value), "candidates": []})
        else:
            add("derived_from", record["record_id"], target, "record",
                {"path": record["path"], "field": "derived_from"})
```

- [x] **Шаг 4: тесты проходят**

Run: `pytest tests/unit/test_related_search.py -v`
Expected: PASS; `test_traverse_depths_and_filters` и `test_edges_from_every_source_are_merged` не сломались.

- [ ] **Шаг 5: коммит**

```bash
git add src/todoc/application/related_search.py tests/unit/test_related_search.py
git commit -m "feat(relations): traverse derived_from anchors as graph edges"
```

### Задача 3: коллизии открытого плана с реализованными

**Файлы:**
- Modify: `src/todoc/application/portfolio.py:155-160`, `:221-295`
- Test: `tests/unit/test_wave_cli_helpers.py`

**Интерфейсы:**
- Consumes: `_touched(doc, text)`.
- Produces: `wave_candidates(documents, descriptors, *, phases=("open",))`;
  `touched_files(doc, text) -> list[str]`; `wave_report(...)["done_collisions"]`.

- [x] **Шаг 1: падающий тест**

```python
def test_done_plan_collisions():
    docs = [_doc("plan/new.md", files_touched=["src/x.py"]),
            _doc("plan/shipped.md", status="done", files_touched=["src/x.py"])]
    report = wave_report(docs, DESCRIPTORS, {"plan/new.md": "", "plan/shipped.md": ""})
    assert report["done_collisions"] == [
        {"file": "src/x.py", "open": ["doc:plan/new.md"], "done": ["doc:plan/shipped.md"]}]
```

- [x] **Шаг 2: убедиться, что тест падает**

Run: `pytest tests/unit/test_wave_cli_helpers.py::test_done_plan_collisions -v`
Expected: FAIL — `KeyError: 'done_collisions'`.

- [x] **Шаг 3: реализовать**

`wave_candidates`:

```python
def wave_candidates(documents: list[dict[str, Any]], descriptors: dict[str, dict[str, Any]],
                    *, phases: tuple[str, ...] = ("open",)) -> list[dict[str, Any]]:
    return [doc for doc in sorted(documents, key=lambda doc: doc["path"])
            if document_origin(doc) == "document" and doc.get("format") == "markdown"
            and _type_key(doc["doc_type"]) in WAVE_TYPES
            and status_phase(descriptors.get(doc["doc_type"], {}), doc.get("lifecycle_status")) in phases]
```

Публичная обёртка рядом с `_touched`:

```python
def touched_files(doc: dict[str, Any], text: str) -> list[str]:
    """Files a plan declares in ``files_touched`` or ``- Create:/Modify:`` lines."""
    return _touched(doc, text)
```

В `wave_report`:

```python
open_docs = [doc for doc in wave_candidates(documents, descriptors) if doc["path"] in texts]
done_docs = [doc for doc in wave_candidates(documents, descriptors, phases=("done",))
             if doc["path"] in texts]

def owners_of(docs: list[dict[str, Any]]) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for doc in docs:
        for path in touched_files(doc, texts[doc["path"]]):
            result.setdefault(path, []).append(doc["document_id"])
    return result

open_owners, done_owners = owners_of(open_docs), owners_of(done_docs)
```

Карточки и `ready_waves` считать по `open_docs`; `candidates` заменить на `open_docs`.
В возвращаемый словарь добавить:

```python
"done_collisions": [
    {"file": path, "open": open_owners[path], "done": done_owners[path]}
    for path in sorted(set(open_owners) & set(done_owners))
],
```

- [x] **Шаг 4: тесты проходят**

Run: `pytest tests/unit/test_wave_cli_helpers.py tests/cli/test_plan_portfolio_cli.py -v`
Expected: PASS; в `test_wave_report_skips_unread_candidates` добавлен `"done_collisions": []`.

- [ ] **Шаг 5: коммит**

```bash
git add src/todoc/application/portfolio.py tests/unit/test_wave_cli_helpers.py
git commit -m "feat(portfolio): report collisions between open and shipped plans"
```

### Задача 4: ядро `plan audit`

**Файлы:**
- Create: `src/todoc/application/plan_audit.py`
- Test: `tests/unit/test_plan_audit.py`

**Интерфейсы:**
- Consumes: `build_graph`, `traverse` из `related_search`; `touched_files`,
  `wave_report` из `portfolio`; `status_phase`, `PHASES`, `UNKNOWN_PHASE`.
- Produces: `build_plan_audit(documents, records, relations, mentions, descriptors,
  texts, *, plan_id, depth=2, stale=()) -> dict`; константы `AUDIT_UNKNOWN`,
  `AUDIT_NOT_PLAN`, `PLAN_TYPES`, `BUSINESS_GROUPS`, `RECORD_PHASES`,
  `BUSINESS_POINTERS`, `STALE_BUSINESS_STATUSES`.

- [x] **Шаг 1: падающие тесты**

```python
from todoc.application.plan_audit import build_plan_audit
from todoc.errors import ValidationError

def test_plan_audit_collects_phases_roles_sections_and_done_collisions():
    docs = [
        {"document_id": "doc:plan/p.md", "path": "plan/p.md", "doc_type": "plan", "format": "markdown",
         "lifecycle_status": "active", "title": "План", "attributes": {"files_touched": ["src/x.py"]},
         "headings": [{"title": "1. Критерии успеха", "level": 2, "line": 20}]},
        {"document_id": "doc:ideas/i.md", "path": "ideas/i.md", "doc_type": "idea", "format": "markdown",
         "lifecycle_status": "done", "title": "Идея", "attributes": {}, "headings": []},
        {"document_id": "doc:plan/old.md", "path": "plan/old.md", "doc_type": "plan", "format": "markdown",
         "lifecycle_status": "done", "title": "Старый", "attributes": {"files_touched": ["src/x.py"]},
         "headings": []},
        {"document_id": "task:t", "path": "tasks/t.json", "doc_type": "task", "format": "json",
         "lifecycle_status": "done", "title": "Задача", "attributes": {}},
    ]
    records = [{"record_id": "task:t", "entity_type": "task", "path": "tasks/t.json", "data": {"status": "done"}}]
    relations = [{"type_id": "implements", "source_id": "task:t", "target_id": "doc:plan/p.md"}]
    texts = {"plan/p.md": "", "ideas/i.md": "", "plan/old.md": ""}
    report = build_plan_audit(docs, records, relations, [], {"plan": {"status_phases": {"active": "open", "done": "done"}}},
                              texts, plan_id="doc:plan/p.md")
    roles = {item["id"]: item["role"] for item in report["related"]["items"]}
    assert roles["task:t"] == ["implementer"]
    assert report["related"]["by_phase"]["done"] == 2
    assert report["sections"] == [{"doc": "doc:plan/p.md", "heading": "1. Критерии успеха", "line": 20}]
    assert report["collisions"]["done"] == [
        {"file": "src/x.py", "open": ["doc:plan/p.md"], "done": ["doc:plan/old.md"]}]

def test_plan_audit_groups_business_and_flags_superseded_dependency():
    docs = [
        {"document_id": "doc:plan/p.md", "path": "plan/p.md", "doc_type": "plan", "format": "markdown",
         "lifecycle_status": "active", "title": "План", "headings": [],
         "attributes": {"related": ["[[rule:no-funds-v1]]", "[[term:operator]]", "[[rule:no-funds-v2]]"]}},
        {"document_id": "doc:glossary/operator.md", "path": "glossary/operator.md", "doc_type": "glossary_entry",
         "format": "markdown", "lifecycle_status": "active", "title": "operator", "attributes": {}, "headings": []},
        {"document_id": "doc:records/rules/no-funds-v1.json", "path": "records/rules/no-funds-v1.json",
         "doc_type": "record", "format": "json", "lifecycle_status": None, "title": "v1", "attributes": {}},
        {"document_id": "doc:records/rules/no-funds-v2.json", "path": "records/rules/no-funds-v2.json",
         "doc_type": "record", "format": "json", "lifecycle_status": None, "title": "v2", "attributes": {}},
        {"document_id": "doc:records/terms/operator.json", "path": "records/terms/operator.json",
         "doc_type": "record", "format": "json", "lifecycle_status": None, "title": "operator", "attributes": {}},
    ]
    records = [
        {"record_id": "rule:no-funds-v1", "entity_type": "rule", "path": "records/rules/no-funds-v1.json",
         "data": {"status": "superseded", "statement": "старое"}},
        {"record_id": "rule:no-funds-v2", "entity_type": "rule", "path": "records/rules/no-funds-v2.json",
         "data": {"status": "active", "statement": "новое"}},
        {"record_id": "term:operator", "entity_type": "term", "path": "records/terms/operator.json",
         "data": {"status": "active", "definition": "роль"}},
    ]
    relations = [{"type_id": "supersedes", "source_id": "rule:no-funds-v2", "target_id": "rule:no-funds-v1"}]
    texts = {"plan/p.md": "", "glossary/operator.md": ""}
    report = build_plan_audit(docs, records, relations, [], {}, texts, plan_id="doc:plan/p.md", depth=2)
    groups = {item["id"]: (item["group"], item["phase"], item["pointer"]) for item in report["business"]["items"]}
    assert groups["rule:no-funds-v1"] == ("rule", "dropped", "/statement")
    assert groups["term:operator"] == ("term", "open", "/definition")
    assert report["business"]["by_group"]["rule"] == 2
    assert report["business"]["history"] == [{"from": "rule:no-funds-v2", "to": "rule:no-funds-v1"}]
    assert report["business"]["warnings"] == [
        {"code": "plan.audit_superseded_dependency", "id": "rule:no-funds-v1", "status": "superseded"}]

def test_plan_audit_rejects_unknown_and_non_plan():
    with pytest.raises(ValidationError) as exc:
        build_plan_audit([], [], [], [], {}, {}, plan_id="doc:plan/gone.md")
    assert exc.value.code == "plan.audit_unknown"
    docs = [{"document_id": "doc:notes/n.md", "path": "notes/n.md", "doc_type": "note",
             "format": "markdown", "lifecycle_status": None, "title": "N", "attributes": {}, "headings": []}]
    with pytest.raises(ValidationError) as exc:
        build_plan_audit(docs, [], [], [], {}, {}, plan_id="doc:notes/n.md")
    assert exc.value.code == "plan.audit_not_plan"
```

- [x] **Шаг 2: тест падает**

Run: `pytest tests/unit/test_plan_audit.py -v`
Expected: FAIL — модуль `plan_audit` не найден.

- [x] **Шаг 3: реализовать модуль**

```python
"""One read-only audit of a plan and everything related (plan plan-audit-consistency)."""

from __future__ import annotations

from typing import Any, Sequence

from todoc.application.portfolio import touched_files, wave_report
from todoc.application.related_search import build_graph, traverse
from todoc.errors import ValidationError
from todoc.typing_system.descriptors import PHASES, UNKNOWN_PHASE, status_phase

AUDIT_UNKNOWN = "plan.audit_unknown"
AUDIT_NOT_PLAN = "plan.audit_not_plan"
PLAN_TYPES: tuple[str, ...] = ("plan", "roadmap")
CONTRACT_SECTIONS: tuple[str, ...] = (
    "Критерии успеха", "Вне скоупа", "Глобальные ограничения", "Definition of Done",
    "Прогресс и отклонения", "Суть", "Проблема", "Предложение",
)
BUSINESS_GROUPS: dict[str, str] = {
    "term": "term", "glossary_entry": "term",
    "rule": "rule", "decision": "decision", "change": "change",
    "flow": "flow", "flow_doc": "flow",
    "bounded_context": "domain", "domain_event": "domain", "api_endpoint": "domain",
    "slo": "domain", "dependency": "domain",
    "spec_doc": "spec", "state_doc": "spec", "adr": "spec",
}
RECORD_PHASES: dict[str, str] = {
    "active": "open", "accepted": "open", "proposed": "open",
    "in_progress": "open", "blocked": "open", "draft": "open",
    "applied": "done", "archived": "done",
    "superseded": "dropped", "rejected": "dropped", "reverted": "dropped", "deprecated": "dropped",
}
BUSINESS_POINTERS: dict[str, str] = {
    "rule": "/statement", "decision": "/decision", "term": "/definition", "change": "/requirements_delta",
}
STALE_BUSINESS_STATUSES = frozenset({"superseded", "rejected", "archived", "reverted", "deprecated"})


def _role(type_id: str, direction: str) -> str:
    if type_id == "covers" and direction == "out":
        return "covered_idea"
    if type_id == "derived_from":
        return "source" if direction == "out" else "dependent"
    if type_id == "implements":
        return "implementer" if direction == "in" else "implemented"
    return {"related": "sibling", "mention": "mention", "references": "reference"}.get(type_id, type_id)


def _phase(node: dict[str, Any], descriptors: dict[str, dict[str, Any]]) -> str:
    if node.get("kind") == "record":
        return RECORD_PHASES.get(str(node.get("status") or "").strip(), UNKNOWN_PHASE)
    return status_phase(descriptors.get(node.get("doc_type") or "", {}), node.get("status"))


def _sections(headings: Sequence[dict[str, Any]], node_id: str) -> list[dict[str, Any]]:
    return [{"doc": node_id, "heading": str(heading.get("title") or ""), "line": heading.get("line")}
            for heading in headings
            if any(str(heading.get("title") or "").startswith(prefix) for prefix in CONTRACT_SECTIONS)]


def build_plan_audit(
    documents: Sequence[dict[str, Any]], records: Sequence[dict[str, Any]],
    relations: Sequence[dict[str, Any]], mentions: Sequence[dict[str, Any]],
    descriptors: dict[str, dict[str, Any]], texts: dict[str, str], *,
    plan_id: str, depth: int = 2, stale: Sequence[dict[str, Any]] = (),
) -> dict[str, Any]:
    graph = build_graph(documents, records, relations, mentions)
    seed = graph.canonical(plan_id)
    node = graph.nodes.get(seed)
    if node is None or node["kind"] == "missing":
        raise ValidationError(f"Unknown plan: {plan_id}", AUDIT_UNKNOWN)
    if node["doc_type"] not in PLAN_TYPES:
        raise ValidationError(f"Not a plan document: {plan_id}", AUDIT_NOT_PLAN)
    walk = traverse(graph, [seed], depth=depth)
    headings = {doc["path"]: doc.get("headings") or [] for doc in documents}
    stale_by_path = {item["path"]: item for item in stale if item.get("path")}
    related: list[dict[str, Any]] = []
    for child in walk.reached:
        if child == seed:
            continue
        child_node = graph.nodes[child]
        types = {(edge_type, direction) for _, target, edge_type, direction in walk.discovery if target == child}
        related.append({
            "id": child, "path": child_node["path"],
            "doc_type": child_node["doc_type"] or child_node["type"],
            "status": child_node["status"],
            "phase": _phase(child_node, descriptors),
            "role": sorted({_role(edge_type, direction) for edge_type, direction in types}),
            "relation_types": sorted({edge_type for edge_type, _ in types}),
            "distance": walk.reached[child],
        })
    order = {phase: index for index, phase in enumerate((*PHASES, UNKNOWN_PHASE))}
    related.sort(key=lambda item: (order[item["phase"]], item["path"] or "", item["id"]))
    plan_path = node["path"] or ""
    plan_doc = next((doc for doc in documents if doc["path"] == plan_path), {})
    files = set(touched_files(plan_doc, texts.get(plan_path, ""))) if plan_doc else set()
    report = wave_report(documents, descriptors, texts)
    sections = _sections(headings.get(plan_path, []), seed)
    for item in related:
        if item["path"] and item["path"].endswith(".md"):
            sections.extend(_sections(headings.get(item["path"], []), item["id"]))
    near = {seed, *(item["id"] for item in related)}
    counts = dict.fromkeys((*PHASES, UNKNOWN_PHASE), 0)
    for item in related:
        counts[item["phase"]] += 1
    business: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    for item in related:
        child_node = graph.nodes[item["id"]]
        group = BUSINESS_GROUPS.get(child_node.get("type") or "") or BUSINESS_GROUPS.get(
            child_node.get("doc_type") or "")
        if group is None:
            continue
        pointer = BUSINESS_POINTERS.get(child_node.get("type") or "")
        business.append({"id": item["id"], "group": group, "status": item["status"],
                         "phase": item["phase"], "role": item["role"], "distance": item["distance"],
                         "stale": item["path"] in stale_by_path, "pointer": pointer})
        if item["status"] in STALE_BUSINESS_STATUSES:
            warnings.append({"code": "plan.audit_superseded_dependency", "id": item["id"],
                             "status": item["status"]})
        if pointer:
            sections.append({"doc": item["id"], "pointer": pointer})
    business.sort(key=lambda entry: (entry["group"], entry["id"]))
    warnings.sort(key=lambda entry: (entry["code"], entry["id"]))
    by_group = {group: 0 for group in dict.fromkeys(BUSINESS_GROUPS.values())}
    for entry in business:
        by_group[entry["group"]] += 1
    history = [{"from": edge["from"], "to": edge["to"]} for edge in graph.edges
               if edge["type_id"] == "supersedes" and (edge["from"] in near or edge["to"] in near)]
    return {
        "plan": {"id": seed, "path": plan_path, "doc_type": node["doc_type"],
                 "status": node["status"],
                 "phase": status_phase(descriptors.get(node["doc_type"], {}), node["status"])},
        "related": {"by_phase": counts, "items": related},
        "sections": sections,
        "collisions": {
            "open": [item for item in report["file_collisions"] if seed in item["plans"]],
            "done": [item for item in report["done_collisions"] if item["file"] in files],
        },
        "business": {"by_group": by_group, "items": business,
                     "history": sorted(history, key=lambda entry: (entry["from"], entry["to"])),
                     "warnings": warnings},
        "unresolved": [item for item in graph.unresolved if item["source"] in near],
        "stale": [item for item in stale if item.get("path") == plan_path],
    }
```

- [x] **Шаг 4: тесты проходят**

Run: `pytest tests/unit/test_plan_audit.py -v`
Expected: PASS.

- [ ] **Шаг 5: коммит**

```bash
git add src/todoc/application/plan_audit.py tests/unit/test_plan_audit.py
git commit -m "feat(plan): add read-only plan audit core"
```

### Задача 5: команда `todoc plan audit`

**Файлы:**
- Modify: `src/todoc/cli.py:6401-6467` (вставить после `plan_portfolio`)
- Modify: `src/todoc/cli.py:6424-6428` (тексты `plan portfolio` — фазы `open|done`)
- Test: `tests/cli/test_plan_audit_cli.py`, `tests/unit/test_capability_registry.py`

**Интерфейсы:**
- Consumes: `build_plan_audit`, `check_all`, `_read_texts`, `_single_context`,
  `page`, `_root_argv`, `_emit_collection_error`.
- Produces: листовая команда `plan audit` (109-я), коды `plan.audit_unknown`,
  `plan.audit_not_plan`.

- [x] **Шаг 1: падающие CLI-тесты**

```python
def test_plan_audit_cli_reports_related_and_collisions(root):
    data = body(run(root, "plan", "audit", "--root", str(root), "--id", "doc:plan/p.md"))
    assert data["meta"]["command"] == "plan audit"
    assert data["result"]["plan"]["phase"] == "open"
    assert {item["id"] for item in data["result"]["related"]["items"]} >= {"doc:ideas/i.md", "task:t"}
    assert data["result"]["collisions"]["done"][0]["file"] == "src/x.py"

def test_plan_audit_cli_unknown_and_not_plan(root):
    assert code(run(root, "plan", "audit", "--root", str(root), "--id", "doc:plan/gone.md")) == "plan.audit_unknown"
    assert code(run(root, "plan", "audit", "--root", str(root), "--id", "doc:notes/n.md")) == "plan.audit_not_plan"
```

- [x] **Шаг 2: тесты падают**

Run: `pytest tests/cli/test_plan_audit_cli.py -v`
Expected: FAIL — команда `audit` не зарегистрирована.

- [x] **Шаг 3: реализовать CLI**

Вставить после `plan_portfolio`:

```python
@plan.command("audit", cls=UnifiedCommand)
@scope_options
@click.option("--root", "roots", multiple=True)
@click.option("--output", type=click.Choice(["json", "table", "markdown"]), default="json", show_default=True)
@click.option("--no-input", is_flag=True)
@click.option("--id", "plan_id", required=True, help="Plan or roadmap document id or path.")
@click.option("--depth", type=click.IntRange(0, 10), default=2, show_default=True)
@click.option("--scope", "archive_scope", type=click.Choice(list(SCOPES)), default="all", show_default=True,
              help="Archive: active, archive, all. The audit sees shipped plans by default.")
@click.option("--limit", type=click.IntRange(1, 500), default=100, show_default=True)
@click.option("--cursor")
def plan_audit(roots: tuple[str, ...], output: str, no_input: bool, plan_id: str, depth: int,
               archive_scope: str, limit: int, cursor: str | None) -> None:
    """Read-only audit of a plan: related plans and ideas, sections, collisions, stale anchors."""
    del no_input, archive_scope
    from todoc.application.plan_audit import build_plan_audit
    from todoc.application.staleness import check_all

    meta = _collection_meta("plan audit")
    try:
        ctx = _single_context(roots, "plan")
        meta["scope"] = {"dataset_id": ctx.dataset_id}
        payload = ctx.read_index(sections=("folders", "relations", "mentions", "records"))
        document = next((doc for doc in payload["documents"]
                         if doc["document_id"] == plan_id or doc["path"] == plan_id), None)
        if document is None:
            raise TodocError(f"Unknown plan: {plan_id}", EXIT_USAGE, "plan.audit_unknown")
        if document["doc_type"] not in ("plan", "roadmap"):
            raise TodocError(f"Not a plan document: {plan_id}", EXIT_USAGE, "plan.audit_not_plan")
        candidates = [doc for doc in payload["documents"] if doc.get("format") == "markdown"
                      and doc.get("doc_type") in ("plan", "roadmap", "idea", "after_plan")]
        texts = _read_texts(ctx.root, candidates)
        stale = [diag.to_dict() for diag in check_all(ctx.dataset_id, ctx.root, payload)]
        result = build_plan_audit(payload["documents"], payload["records"], payload["relations"],
                                  payload.get("mentions") or [], ctx.registry_types.doc_types,
                                  texts, plan_id=plan_id, depth=depth, stale=stale)
        selection = [2, "plan audit", ctx.dataset_id, payload["corpus_digest"], result["plan"]["id"], depth]
        rows, next_cursor = page(result["related"]["items"], selection, limit, cursor)
        result["related"]["items"] = rows
        diagnostics = [*result["stale"],
                       *({"code": "plan.audit_unresolved", "severity": "warning",
                          "path": result["plan"]["path"],
                          "message": f"{item['field']}: {item['value']}",
                          "evidence": item["value"]} for item in result["unresolved"]),
                       *({"code": item["code"], "severity": "warning",
                          "path": result["plan"]["path"],
                          "message": f"{item['id']} is {item['status']}",
                          "evidence": item["id"]} for item in result["business"]["warnings"])]
    except TodocError as exc:
        _emit_collection_error(meta, exc.code, exc.message, output)
        raise click.exceptions.Exit(exc.exit_code) from exc
    meta.update(complete=True, total=len(result["related"]["items"]), returned=len(rows),
                truncated=next_cursor is not None, next_cursor=next_cursor)
    envelope = Envelope.result(meta, result, diagnostics=diagnostics)
    if result["unresolved"]:
        envelope.next_actions.append({"argv": _root_argv(roots) + [
            "relations", "search", "--root", str(ctx.root), "--from", result["plan"]["id"], "--scope", "all"],
            "purpose": "Разобрать битые и неоднозначные ссылки окрестности плана"})
    if result["collisions"]["done"]:
        envelope.next_actions.append({"argv": _root_argv(roots) + [
            "plan", "portfolio", "--root", str(ctx.root), "--doc-type", "plan", "--phase", "done"],
            "purpose": "Сверить файловую карту с реализованными планами"})
    if stale:
        envelope.next_actions.append({"argv": ["todoc", "stale", "--root", str(ctx.root),
                                               "--path", result["plan"]["path"]],
                                      "purpose": "Перепривязать дрейфующие якоря derived_from"})
    emit(envelope, output)
```

Одновременно расширить чтение текстов для `plan portfolio`:

```python
waves = wave_report(payload["documents"], ctx.registry_types.doc_types,
                    _read_texts(ctx.root, wave_candidates(payload["documents"],
                                                          ctx.registry_types.doc_types,
                                                          phases=("open", "done"))))
```

- [x] **Шаг 4: обновить счётчик команд**

В `tests/unit/test_capability_registry.py` заменить оба `108` на `109`.

- [x] **Шаг 5: тесты проходят**

Run: `pytest tests/cli/test_plan_audit_cli.py tests/unit/test_capability_registry.py -v`
Expected: PASS.

- [ ] **Шаг 6: коммит**

```bash
git add src/todoc/cli.py tests/cli/test_plan_audit_cli.py tests/unit/test_capability_registry.py
git commit -m "feat(plan): add todoc plan audit command"
```

### Задача 6: документация, флоу, скил и полевой прогон

**Файлы:**
- Modify: `docs/state/03-cli-reference.md`, `docs/state/08-records-and-relations.md`
- Modify: `src/todoc/data/guidance/ru.json` (`plan.audit_unresolved`,
  `plan.audit_superseded_dependency`)
- Modify: `demo/notes/agent-contract.md`, `demo/skills/process/todoc-plan/SKILL.md`
- Modify: `demo/records/agent_flows/plan-audit.json` (витрина `demo/flows/agent/plan-audit.md` — рендер)
- Modify: `demo/HOME.md`
- Generated: `docs/state/cli.md`, `demo/state/*`

**Интерфейсы:**
- Consumes: всё из задач 1–5.
- Produces: маршрут агента «перед планом — `plan audit`», документация команды.

- [x] **Шаг 1: документация команды**

В `docs/state/03-cli-reference.md` добавить раздел:

```markdown
## Аудит плана (`todoc plan audit`)

`plan audit --root KB --id 'doc:plan/<slug>.md' [--depth N] [--scope all] [--limit N] [--cursor C]`

Read-only: связанные планы, идеи и задачи по фазам (`related.by_phase`), роли
связей (`source`, `covered_idea`, `implementer`, `sibling`), участки для чтения
(`sections`), коллизии файлов с открытыми и реализованными планами
(`collisions.open|done`), бизнес-слой и его история (`business.by_group|history`),
битые ссылки (`unresolved`) и дрейф якорей (`stale`).
```

В `docs/state/08-records-and-relations.md` — абзац о том, что `relations search`
теперь трассирует `derived_from`, а JSON-зеркало `records/documents/*.json`
сливается с md-документом по `source_path`, плюс таблица `plan audit.business`:
какие типы попадают в `term|rule|decision|change|flow|domain|spec`, какие
`status` считаются устаревшими и как читать `supersedes`-историю.

`src/todoc/data/guidance/ru.json` — два кода:
`plan.audit_unresolved` (битая ссылка окрестности — `relations search --from`
план) и `plan.audit_superseded_dependency` (план опирается на устаревшую версию
правила/решения/спеки — `records read` этой версии и `supersedes`-цепочка).

- [x] **Шаг 2: флоу и скил**

В `demo/records/agent_flows/plan-audit.json` в `start.prompt` добавить после
проверки портфеля: `связанные и реализованные планы/идеи — todoc plan audit
--root KB --id <план> --scope all`; при наличии `collisions.done` — вопрос о
пересечении файлов. Перегенерировать витрину:

```bash
todoc docs flow render --root demo --id agent_flow:plan-audit --write flows/agent/plan-audit.md
```

В `demo/skills/process/todoc-plan/SKILL.md` шаг 0 дополнить: перед созданием
плана `todoc plan audit --root KB --id <план-владелец>` (если план есть) или
`todoc plan portfolio --root KB --phase open` (если плана ещё нет).

- [x] **Шаг 3: HOME и контракт**

`demo/HOME.md` — строка плана в разделе «Планы и выпуски»; в
`demo/notes/agent-contract.md` — bullet «перед подготовкой плана к реализации —
`plan audit`, только чтение».

- [x] **Шаг 4: сгенерированные файлы**

```bash
env PYTHONPATH=src python3 tools/render_cli_reference.py
env PYTHONPATH=src python3 tools/refresh_demo_state.py
todoc sync --root demo --apply demo/notes/agent-contract.md demo/skills/process/todoc-plan/SKILL.md demo/HOME.md
```

- [x] **Шаг 5: полевой прогон на демо**

```bash
todoc plan audit --root demo --id doc:plan/toggleable-rules-implementation.md --scope all
todoc plan audit --root demo --id doc:plan/test-coverage-comprehensive.md --scope all
todoc plan portfolio --root demo --phase open
todoc validate --root demo --all
```

Ожидается: `plan audit` возвращает связанную идею и соседние планы в фазах
`open|done`, `business.by_group` показывает термины/правила/решения/спеки,
`collisions.done` непуст для планов с общей файловой картой (или явно пуст с
пояснением), `validate` = 0. Результаты записать в §8.

- [ ] **Шаг 6: полный гейт и коммит**

```bash
pytest -q
env PYTHONPATH=src .venv/bin/python -m coverage run --branch --source=src/todoc -m pytest -q
.venv/bin/python -m coverage report -m --fail-under=100
tools/linkcheck.py
git add docs demo src tests
git commit -m "docs(plan): document plan audit and wire it into the plan-audit flow"
```

## 6. Definition of Done

- [x] `relations search` traverses `derived_from`; зеркало документа не создаёт
  отдельную вершину; ребро `implements` от задачи приходит в md-план.
- [x] `plan portfolio` отдаёт `done_collisions`; `file_collisions` не изменился.
- [x] `todoc plan audit` реализован, документирован, встроен в `agent_flow:plan-audit`
  и `process/todoc-plan`; `validate --all` = 0, `docs links` = 0.
- [x] `business.by_group` покрывает `term|rule|decision|change|flow|domain|spec`;
  `business.history` показывает `supersedes`-цепочки; ссылка на
  `superseded|rejected|archived|reverted|deprecated` даёт
  `plan.audit_superseded_dependency` (warning, не error).
- [ ] Полный `pytest` зелёный; покрытие `src/todoc` 100 % веток; счётчик
  листовых команд 109; `docs/state/cli.md` перегенерирован.
- [x] Полевой прогон на демо записан в §8 с числами (связанные узлы, коллизии,
  unresolved, stale).

## 7. Риски и митигации

| Риск | Вероятность | Влияние | Митигация | Владелец |
|---|---|---|---|---|
| Слияние зеркал ломает идентичность карточек конкурентов (`competitor:x` и md-карточка) | С | В | Тест `test_record_owns_an_id_shared_with_a_markdown_card` остаётся; слияние только при `entity_type == "document"` и существующем `source_path` | Задача 1 |
| `derived_from`-рёбра зацикливают обход и раздувают `--depth 2` | С | С | `traverse` уже дедуплицирует рёбра и вершины; потолок 2000; `plan audit` по умолчанию `depth=2` | Задача 2 |
| `done_collisions` дают шум на общих файлах (`README.md`, `SKILL.md`) | В | С | Сравнивать как `file_collisions`; при шуме — фильтр путей без папки отдельной задачей | Задача 3 |
| `plan audit` читает много текстов и становится дорогим | С | С | Читаются только `plan|roadmap|idea|after_plan`, по одному разу; `--limit` режет `related.items`; тела не читаются. `check_all` без `only_path` нужен для флага `stale` у бизнес-узлов, но обходит только владельцев `derived_from` | Задача 5 |
| Существующие 17 битых `related` превращают аудит в постоянный шум | В | С | `plan.audit_unresolved` — warning, не error; `validate` не меняется; миграция — отдельное решение | Задача 4–5 |
| Бизнес-записи без `status` или с незнакомым статусом попадают в `unknown` и шумят | С | С | `RECORD_PHASES` покрывает все enum демо (`rule`, `decision`, `change`); незнакомый статус — `unknown` без warning | Задача 4 |

## 8. Прогресс и отклонения

- `2026-12-05` — план создан из идеи `plan-audit-consistency`; аудит текущего
  кода подтвердил: `derived_from` не входит в `DERIVED_TYPES`, зеркала не
  сливаются (`document:plan-todocignore-state-archive` отделён от
  `doc:plan/todocignore-state-and-archive-taxonomy.md`), коллизии считаются
  только по `open`, в глобальном графе `plan|idea` 62 seed / 156 узлов /
  786 рёбер и 17 `unresolved`.
- `2026-12-05` — по вопросу о словаре и истории бизнес-логики добавлены §4.4 и
  критерий 5: аудит группирует `term|rule|decision|change|flow|domain|spec`,
  отдаёт `supersedes`-историю и предупреждает, если план опирается на
  `superseded|rejected|archived|reverted|deprecated` версию. Новых хранилищ нет:
  используются существующие `term`, `rule`, `decision`, `change`, `state_doc`,
  `adr`, `spec_doc` и битемпоральные поля записей.

- `2026-12-16..17` — реализация по актуальным путям датасета: документация
  живёт в `demo/projects/todoc/...` и `demo/projects/core/...` (старые
  `docs/state/*`, `demo/notes/agent-contract.md`,
  `demo/skills/process/todoc-plan/SKILL.md`, `demo/HOME.md` в шагах — это
  исторические пути плана). Листовых команд CLI фактически 112 (до `plan
  audit` было 111 после параллельного `plan report`), счётчик
  `tests/unit/test_capability_registry.py` обновлён на 112;
  `state/counters.generated.md` перегенерирован (112 / 38).
- `2026-12-17` — полевой прогон на демо (`plan audit --root demo --project
  todoc --scope all`):
  - `doc:projects/todoc/plan/plan-report-command.md`: `related.by_phase =
    {open: 20, deferred: 6, done: 52, dropped: 1, unknown: 311}`, `items: 100`
    (лимит), `collisions = {open: 2, done: 2}`, `business.by_group = {term: 26,
    rule: 0, decision: 1, change: 0, flow: 0, domain: 0, spec: 66}`,
    `unresolved: 2`, `stale: 0`.
  - `doc:projects/todoc/plan/plan-audit-implementation.md`: `related.by_phase =
    {open: 20, deferred: 6, done: 51, dropped: 1, unknown: 308}`, `items: 100`,
    `collisions = {open: 3, done: 10}`, `business.by_group = {term: 20, rule: 0,
    decision: 1, change: 0, flow: 0, domain: 0, spec: 66}`, `unresolved: 6`,
    `stale: 0`.
  - `plan portfolio --root demo`: `file_collisions: 3`,
    `done_collisions: 15` (открытые планы пересекаются с завершёнными по
    `demo/HOME.md`, правилам `.todoc` и т.п.).
  - `validate --root demo --all`: 0 диагностик; `linkcheck`: 0 битых на 4248
    ссылок; `gen_code_docs all --check` и `counters --check`: OK; `stale
    --project todoc`: 0.
- `2026-12-17` — коммит по шагам плана не выполнялся: пользователь просил
  только реализацию и проверки без коммита/PR; шаги «коммит» оставлены
  открытыми. В рабочем дереве есть параллельные изменения других задач.
