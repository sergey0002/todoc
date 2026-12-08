---
id: doc:projects/todoc/flows/agent/doc-sync.md
title: "Синхронизация документации кода"
doc_type: agentflow_doc
lang: ru
created: 2026-12-07
updated: 2026-12-07
derived_from: ["projects/todoc/records/agent_flows/doc-sync.json#/states@sha256:024ce906d6008385aaac97f03a4d0aad3b4c840cdb00e55dbb71359ab31b15e9", "projects/todoc/records/agent_flows/doc-sync.json#/outcomes@sha256:99394b6aa88ac0ad82d0684a17db39ad0f51da42da4666420a42a1ca2fc68a54", "projects/todoc/records/agent_flows/doc-sync.json#/tree@sha256:9afe7906dd5657db2bc62b11f6fc0d83b564bdb5da987e8be4f18a769b08567d"]
---

<!-- СГЕНЕРИРОВАНО: `todoc docs flow render --root . --id agent_flow:todoc-doc-sync --write projects/todoc/flows/agent/doc-sync.md`. НЕ ПРАВИТЬ РУКАМИ — правки затрёт следующий рендер; дрейф после правки записи ловит `todoc stale`. -->

# Синхронизация документации кода

**Запись:** `agent_flow:todoc-doc-sync` · **Актор:** agent

## Жизненный цикл

```mermaid
stateDiagram-v2
[*] --> изменения
изменения --> факты
факты --> проза
проза --> гейты
гейты --> готово
готово --> [*]
```

Исходы: `документация кода актуальна`

## Шаги

| Шаг | Тип | Режим | Что делать | Скил | Проверка / вложенный флоу |
|-----|-----|-------|------------|------|---------------------------|
| `changes` | action | auto | Собери изменения кода: база — коммит начала задачи; git diff --stat <база>..HEAD -- src packages; документы, упоминающие изменённые файлы, — todoc stale --root KB --project todoc --git-range <база>..HEAD --path projects/todoc. | `docs/code-docs-maintainer` | — |
| `regen` | action | auto | Перегенерируй факты: tools/gen_code_docs.py all --check (exit 1 — расхождение), затем tools/gen_code_docs.py all. Генератор пишет только facts записей и витрины references/ и сам вызывает todoc sync --apply. | `docs/code-docs-maintainer` | — |
| `gaps` | action | auto | Закрой пробелы: tools/gen_code_docs.py coverage --project todoc --details. Новый код — cause/fix в записи и подсказка в data/guidance/ru.json; новый модуль — responsibility в записи и module_doc в code/<слой>/ с derived_from на #/facts; новая команда — упоминание в рецепте или учебнике. | `docs/code-docs-maintainer` | — |
| `q-stale` | question | auto | todoc stale --root KB --project todoc показывает устаревшие документы (staleness.dependency_changed)? | — | — |
| `q-prose` | question | ask-user | Документ зависит от изменившихся фактов. Обновить прозу или подтвердить, что изменение её не касается? | — | — |
| `update` | action | auto | Поправь текст документа по диффу кода, затем todoc sync --root KB --apply <путь> и todoc stale --root KB --reanchor <путь> (предпросмотр, затем --apply --if-hash <plan_hash>). | `docs/code-docs-maintainer` | — |
| `ack` | action | auto | Подтверди дрейф: todoc stale --root KB --ack <путь> --reason "<почему изменение не влияет на текст>" (предпросмотр, затем --apply --if-hash <хэш из предпросмотра>). | `docs/code-docs-maintainer` | — |
| `gates` | action | auto | Счётчики и гейты: tools/gen_code_docs.py counters; todoc validate --root KB --all; tools/linkcheck.py; tools/gen_code_docs.py all --check и counters --check; git diff --check. | `docs/code-docs-maintainer` | — |
| `done` | terminal | auto | Документация кода согласована с кодом: факты свежие, устаревшей прозы нет, гейты зелёные. | — | `todoc stale --root KB --project todoc` |

## Таблица решений

| # | Развилка | Вариант (when) | Переход | Режим | Подсказка |
|---|----------|----------------|---------|-------|-----------|
| 1 | todoc stale --root KB --project todoc показывает устаревшие документы (staleness.dependency_changed)? | да | `q-prose` | auto | — |
| 2 | todoc stale --root KB --project todoc показывает устаревшие документы (staleness.dependency_changed)? | нет | `gates` | auto | — |
| 3 | Документ зависит от изменившихся фактов. Обновить прозу или подтвердить, что изменение её не касается? | обновить прозу [Рекомендуется] | `update` | ask-user | смысл кода изменился |
| 4 | Документ зависит от изменившихся фактов. Обновить прозу или подтвердить, что изменение её не касается? | подтвердить дрейф | `ack` | ask-user | косметика: переименование, строки |

## Диаграмма исходов

```mermaid
flowchart TD
    changes["Собери изменения кода: база — коммит начала задачи; git diff --stat #lt;база#gt;..HEAD -- src packages; документы, упоминающие изменённые файлы, — todoc stale --root KB --project todoc --git-range #lt;база#gt;..HEAD --path projects/todoc."]
    regen["Перегенерируй факты: tools/gen_code_docs.py all --check (exit 1 — расхождение), затем tools/gen_code_docs.py all. Генератор пишет только facts записей и витрины references/ и сам вызывает todoc sync --apply."]
    gaps["Закрой пробелы: tools/gen_code_docs.py coverage --project todoc --details. Новый код — cause/fix в записи и подсказка в data/guidance/ru.json; новый модуль — responsibility в записи и module_doc в code/#lt;слой#gt;/ с derived_from на #35;/facts; новая команда — упоминание в рецепте или учебнике."]
    q-stale{{"todoc stale --root KB --project todoc показывает устаревшие документы (staleness.dependency_changed)?"}}
    q-prose{{"Документ зависит от изменившихся фактов. Обновить прозу или подтвердить, что изменение её не касается?"}}
    update["Поправь текст документа по диффу кода, затем todoc sync --root KB --apply #lt;путь#gt; и todoc stale --root KB --reanchor #lt;путь#gt; (предпросмотр, затем --apply --if-hash #lt;plan_hash#gt;)."]
    ack["Подтверди дрейф: todoc stale --root KB --ack #lt;путь#gt; --reason #quot;#lt;почему изменение не влияет на текст#gt;#quot; (предпросмотр, затем --apply --if-hash #lt;хэш из предпросмотра#gt;)."]
    gates["Счётчики и гейты: tools/gen_code_docs.py counters; todoc validate --root KB --all; tools/linkcheck.py; tools/gen_code_docs.py all --check и counters --check; git diff --check."]
    done(["Документация кода согласована с кодом: факты свежие, устаревшей прозы нет, гейты зелёные."])
    ack --> q-stale
    changes --> regen
    gaps --> q-stale
    gates --> done
    q-prose -->|"обновить прозу"| update
    q-prose -->|"подтвердить дрейф"| ack
    q-stale -->|"да"| q-prose
    q-stale -->|"нет"| gates
    regen --> gaps
    update --> q-stale
```
