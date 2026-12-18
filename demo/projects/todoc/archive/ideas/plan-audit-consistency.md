---
id: "doc:projects/todoc/archive/ideas/plan-audit-consistency.md"
title: "Аудит плана против связанных и реализованных планов: derived_from в графе, здоровье ссылок и команда plan audit"
doc_type: idea
lang: ru
created: 2026-12-05
updated: 2026-12-17
status: done
status_basis: "делай — закрыть план plan-audit-implementation и перенести в архив (2026-12-17)"
tags: [ideas, plan, audit, relations, graph, staleness, cli]
related: ["[[related-search-implementation]]", "[[bmad-wave-planning-skills]]", "[[overview-tags-reanchor]]", "[[agent-contract]]"]
---

# Аудит плана против связанных и реализованных планов: derived_from в графе, здоровье ссылок и команда plan audit

- Тип: `idea`
- Создан: 2026-12-05
- Идентификатор: `doc:ideas/plan-audit-consistency.md`
- Статус: реализована (fm done, 2026-12-17 — [план](../plan/plan-audit-implementation.md) исполнен и закрыт)

## Суть

Один read-only вызов `todoc plan audit --id <план>` собирает всё, с чем план
связан (идеи, планы, задачи, упоминания), в открытых, завершённых и архивных
фазах, и отдаёт готовые факты для сверки: кандидатов по фазам, участки для
чтения, коллизии файлов с уже реализованными планами, дрейф якорей и битые
ссылки. Агент читает не весь корпус, а только перечисленные участки.

## Проблема

Формат плана и идеи уже несёт четыре вида связей (`covers`, `related`,
`derived_from`, типизированные связи записей), но аудит плана сегодня опирается
на них лишь частично:

1. **`derived_from` не является ребром графа.** `relations search` строит граф
   только из `mention | related | covers` (`src/todoc/application/related_search.py:24`),
   а самая сильная связь «план выведен из конкретного раздела идеи» видна только
   в `stale` как якорь. Обход графа её не видит.
2. **JSON-зеркало документа — отдельная вершина.** У `records/documents/*.json`
   `record_id = document:<slug>` и `source_path` указывает на md-файл, но граф
   создаёт из зеркала отдельный узел, а не сливает с `doc:<path>`. Из-за этого
   рёбра `implements` от задач приходят в зеркало и не видны от плана:
   `relations search --from doc:plan/....md` не доходит до задач, а
   `--from document:plan-...` не видит содержимое плана.
3. **Коллизии файлов проверяются только между открытыми планами.**
   `wave_candidates` берёт только `phase == open` (`portfolio.py:155-160`),
   поэтому план, который трогает те же файлы, что уже реализованный, не получает
   предупреждения — ровно та ситуация, когда «запорет работающее».
4. **`related` не проверяется по цели.** Валидатор проверяет только форму
   `[[...]]` (`validator.py:487-508`), поэтому битые и неоднозначные ссылки
   молчат: на демо 17 записей `unresolved`, включая `[[multi-project-workspace]]`
   (совпадает и с идеей, и с планом) и `[[plan-skill-manager]]`.
5. **Нет одной команды аудита.** `plan-audit` flow проверяет только свежесть
   (`demo/records/agent_flows/plan-audit.json`), а обход связанных планов и идей
   каждый раз собирается вручную. Полное чтение 34 планов и 27 идей дорого;
   граф на 62 seed даёт 156 узлов и 786 рёбер, из них 458 — текстовые `mention`,
   то есть «прочитать всё» не масштабируется.

## Предложение

1. **Граф:** добавить `derived_from` в `DERIVED_TYPES` и строить рёбра из
   front matter (строка `path#section:…@sha256:…`) и из `data.derived_from`
   записей. Направление: владелец → источник.
2. **Идентичность:** зеркало `document:<slug>` с `source_path` сливать с
   md-документом `doc:<path>`: одно ребро «задача реализует план» должно
   приходить в план, а не в его JSON-зеркало.
3. **Коллизии:** в `plan portfolio` добавить `done_collisions` — пересечения
   файлов открытого плана с файлами планов в фазе `done` (тексты читаются у
   обоих наборов). Существующий `file_collisions` (open ↔ open) не меняется.
4. **Команда `todoc plan audit --id <план>`** (read-only):
   - `plan` — id, путь, статус, фаза;
   - `related.items` — связанные узлы с `role` (`source`, `covered_idea`,
     `implementer`, `sibling`), `phase`, `relation_types`, `distance`;
   - `related.by_phase` — счётчики open/deferred/done/dropped/unknown;
   - `sections` — точные заголовки и строки участков, которые надо прочитать
     (Критерии, Вне скоупа, Ограничения, DoD, Прогресс; у идей — Суть, Проблема,
     Предложение);
   - `collisions.open` и `collisions.done` — файлы плана, пересекающиеся с
     другими открытыми/реализованными планами;
   - `unresolved` — битые и неоднозначные `related`/`covers`/`derived_from`
     в окрестности плана;
   - `stale` — диагностики дрейфа `derived_from` самого плана.
   Команда ничего не пишет и не публикует индекс.
5. **Маршрут:** `agent_flow:plan-audit` и скил `process/todoc-plan` на шаге
   подготовки плана вызывают `plan audit`, а `relations search`/`plan portfolio`
   остаются для обзорных запросов.
6. **Бизнес-слой и его история.** `plan audit` отдельно группирует элементы
   словаря и бизнес-логики: `term`, `rule`, `decision`, `change`, `flow`,
   `bounded_context`, `domain_event`, `api_endpoint`, `slo`, `dependency`, а также
   `spec_doc`, `state_doc`, `adr` и `glossary_entry`. План связывает их через
   `related` (`[[rule:no-funds-v1]]`, `[[term:operator]]`, `[[decision:…]]`) и
   `derived_from`-якоря на конкретное поле/секцию (`records/rules/…json#/statement`,
   `glossary/term.md#section:…`, `specs/…md#section:…`). Тогда правка правила,
   решения, спеки или словарной статьи поднимает `stale` у плана, а аудит
   предупреждает, если план опирается на `superseded|rejected|archived` версию.
   История уже хранится данными: `rule`-версии через `supersedes`, статусы
   `decision`, жизненный цикл и `requirements_delta` записи `change`,
   `valid_at/known_at` записей. Новых хранилищ не вводим.

## Открытые вопросы

- Нужен ли отдельный front matter `invariants:` со ссылками на ADR/state-секции
  для машинной проверки «не противоречит», или достаточно `derived_from` +
  section-указателей и семантического чтения агентом? Решение — после первой
  версии `plan audit`.
- Делать ли `markdown.related_unresolved` ошибкой `validate` или оставить
  предупреждением только в `plan audit`? Сейчас выбран второй вариант, чтобы не
  ломать `validate --all = 0` на существующих 17 ссылках.
- Чинить ли битые `related` в демо отдельной миграцией или в задаче этого плана?
- Достаточно ли процесса «каждая задача, меняющая поведение, открывает `change`
  с `requirements_delta`, версионирует `rule` через `supersedes` и обновляет
  `state_doc`/термины», или нужен жёсткий гейт на закрытии плана?
