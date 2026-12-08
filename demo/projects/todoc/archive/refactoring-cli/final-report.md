---
id: doc:projects/todoc/archive/refactoring-cli/final-report.md
title: "Финальный отчёт: рефакторинг CLI (Этапы 1–17)"
doc_type: research_report
lang: ru
created: 2026-12-07
updated: 2026-12-07
repo_source: "docs/refactoring-cli/final-report.md"
status: "done"
tags: ["imported", "research-report", "refactoring-cli"]
---

# Финальный отчёт: рефакторинг CLI (Этапы 1–17)

**Дата:** 2026-11-28/29. **Статус:** этапы 1–17 реализованы, гейты зелёные.
**Финальная сверка:** 2026-11-28 — каждый план сверен с кодом (детали в
чек-листах планов и `docs/refactoring-cli/baseline-results.md`).

## Что сделано

Рефакторинг перенёс логику приложения из транспортного слоя (`cli.py`) в
слой приложения, сохранив контракт CLI без изменений: все 69 листовых
команд (после Этапа 16 alias `docs mv` удалён, Этап 17 добавил `plan apply`),
ключи, атрибуты и коды выхода 0–6 остались теми же.

### Реализованные этапы

| Этап | Тема | Результат |
|---|---|---|
| 1 | Baseline | Зафиксирован гейт: 100 % покрытие, validate, linkcheck, сверка справочника |
| 2 | UTF-8-транспорт + launcher | `_configure_utf8_stdio()` в начале `main()`; launchers `tools/bootstrap.sh`, `tools/todoc`, `tools/todoc.ps1`; 7 тестов UTF-8-транспорта |
| 3 | Единая политика путей | `application/policy.py`: `within_root`, `normalize_within`, `assert_within_root`, `check_scope`, `relative_within`, `resolve_output_within`; все границы writes проходят через неё; 16 тестов |
| 4 | Contract/golden-тесты | Подтверждено наличие в репозитории и прохождение |
| 5 | Capability-registry | `output/capabilities.py`: registry metadata (effect/scope/formats/guidance), canonical launch-keys и aliases; `--attribute` явный; 10 тестов |
| 6 | Storage seams | `src/todoc/testing/fakes.py` (FakeIndexStore/FakeParseCache/FakeHistoryStore) + 7 паритетных тестов |
| 7 | Единый вывод/коды выхода | Подтверждено (`output/envelope.py`) |
| 8 | Guidance/i18n-каталог | Подтверждено (`output/guidance.py` + `data/guidance/ru.json`) |
| 9 | Вынос admin-логики | `project_document`, `parse_line_range`/`check_line_start` (documents.py), `resolve_output_within` (policy.py); 21 call-site containment перенесён |
| 10 | Вынос read-логики | `application/read.py`: `build_tree_items`, `explain_path_info`, `ancestor_fields`, `audit_links`, `document_read_failures`, `fit_search_items` (+budget-логіка), `relations_tree_text`, `Retriever`-порт; 24 теста |
| 11 | Вынос write-логики | `application/write.py`: `plan_document_creation`, `execute_metadata_patch`, `load_patch_file`, `slugify`/`utc_date`/`resolve_document_template`/`rel_todoc`; 35 тестов |
| 12 | Вынос history-логики | `revert_warnings`, `history_unavailable_error` в `application/history.py`; history-handlers тонкие |
| 13 | Filters/search/ranking | `application/ranker.py`: Ranker-Protocol, LexicalRanker, TagBoostRanker, FolderConfigBoostRanker, RankerRegistry; **operator-tree (AND/OR/NOT) в `filters.py`**; `Retriever`-порт + `LexicalRetriever` в `application/read.py` (search и SDK через порт); историческое ранжирование сохранено; 21+ тестов |
| 14 | Module config system | `application/modules.py`: ModuleRegistry, declarative `.todoc/config.json`, resolve/validate; **composition root `build_service` в `composition.py`**; unknown-module/disabled-dependency — явные ошибки; 18+ тестов |
| 15 | Финальные гейты, документация, бенчмарк | Сверка capability-registry vs Click-дерево (69 листьев), тест «чтение не пишет» (16 команд), бенчмарк K1–K30 проходит |
| 16 | Удаление кровососа и оставшейся шелухи | Alias `docs mv` удалён (69→68→69 с `plan apply`), `TODOC_ROOT` депретирован с warn-проверкой в doctor, docs пересобраны |
| 17 | Python Agent API `todoc.sdk` (PTC) | `src/todoc/sdk/` (session.py, types.py, `__init__.pyi`, `py.typed`), CLI `plan apply --plan-file`, BUG-011/BUG-016, бенчмарк CLI-цепочка vs PTC-SDK (−93.8 % токенов), mypy --strict 0 ошибок |
| 16 | Удаление кровососа и оставшейся шелухи | Alias `docs mv` удалён (69→68 листьев), `TODOC_ROOT` депретирован с warn-проверкой в doctor, docs пересобраны |
| 17 | Python Agent API `todoc.sdk` (PTC) | `src/todoc/sdk/` (readonly/readwrite сессии, `open_session`, namespaces docs/records/relations/staleness/types, `resolve()`, `Page[T]`, `BatchPlanBuilder` + `apply_plan` с CAS/idempotency/rollback, `.todoc/write.lock`), CLI `plan apply --plan-file`, BUG-011 (`staleness_inspect`) и BUG-016 (FilterOps-контракт), SKILL.md-маршрутизация, бенчмарк CLI-цепочка vs PTC-SDK (−93.8 % токенов), mypy --strict 0 ошибок |

### Изменение размера `cli.py`

- Начать: ~4259 строк.
- После Этапов 9–12: 3837 строк (−422 строк).
- После Этапов 13–17 (operator-tree, composition, decorators для депреций
  и `plan apply`, подключение Retriever-порта) и финальной сверки:
  **4014 строк** (−245 строк от старта; прирост после 9–12 — аддитивная
  грамматика фильтров и transport-декораторы, логика всё равно в `application/`).
- Основная логика перенесена в `application/` (documents.py, read.py, write.py,
  history.py, ranker.py, modules.py, policy.py, filters.py) и `output/` (capabilities.py,
  envelope.py, guidance.py).

## Закрытые проблемы (по cliaudit.md)

- **P0-риски (UTF-8-транспорт):** закрыты Этапом 2 — UTF-8-safe stdio на
  входе, launcher с явной конфигурацией.
- **Централизованная политика путей:** закрыта Этапом 3 — одна функция
  `within_root` для всех границ writes (вместо разрозненных проверок).
- **Логика приложения в транспортном слое:** закрыта Этапами 9–12 —
  use-cases читаются и записываются через слой приложения, CLI-обработчики
  остались тонкими (разбор аргументов + вызов use-case + вывод).
- **Фрагментированный вывод/коды выхода:** закрыт Этапом 7 — единый
  конструктор конверта.
- **Расширяемость (F-8):** capability-registry (Этап 5) и module-registry
  (Этап 14) делают добавление команд и компонент декларативным.

## Гейты (все зелёные)

1. `pytest` — **2189 тестов**, все проходят.
2. `coverage run --branch --source=src/todoc -m pytest -q` +
   `coverage report -m --fail-under=100` — **100 %** (10607 stmts / 3914 branches).
3. `todoc validate --root demo --all` — **0** диагностик ошибок.
4. `tools/linkcheck.py` — **0** broken (1557 ссылок).
5. `tools/render_cli_reference.py --check` — справочник в sync с кодом.
6. `bench/run_benchmark.py --quick` — **K1–K30 все pass** (покрытие 100 %,
   латентность в бюджете, контракты соблюдены).
7. `mypy --strict src/todoc/sdk` — **0** ошибок.

## Финальный аудит (2026-11-28)

- Каждый план (01–17) сверен по коду; все чек-листы в планах отмечены
  (детализация — в планах; факты — в `baseline-results.md`).
- Ненайденные на этапе недочёты исправлены в финальной проверке:
  **operator-tree (AND/OR/NOT)** для фильтров (`filters.py`, добавлен
  фильтр-формат `expression`); **composition root** `build_service`
  (`composition.py`); search-команда и SDK-поиск подключены к `Retriever`-порту.
- Аудит реализации (2026-11-24) — завершённый снимок, перенесён в
  `docs/state/audit-implementation-2026-11-24.md` (открытые дефекты живут в
  `docs/state/11-known-issues.md` — информация в одном месте).

## Оставшиеся задачи

Нет — этапы 1–17 закрыты. Открытые баг-репорты и будущие направления:
`docs/state/11-known-issues.md` и `docs/state/16-leftovers-report.md`.
