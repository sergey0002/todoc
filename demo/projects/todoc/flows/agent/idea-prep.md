---
id: "doc:projects/todoc/flows/agent/idea-prep.md"
title: "Подготовка идеи"
doc_type: agentflow_doc
lang: ru
created: 2026-12-03
updated: 2026-12-06
derived_from: ["projects/todoc/records/agent_flows/idea-prep.json#/states@sha256:afb72e90ce23f615fd4a7008b681fa83547938a950a75c6adf2431a4422cde58", "projects/todoc/records/agent_flows/idea-prep.json#/outcomes@sha256:71df0b9491cc75134c7e553690155862f305f874237a6060642ddaf2f31f3f3a", "projects/todoc/records/agent_flows/idea-prep.json#/tree@sha256:5b1aa85dd68404258ef0548d67a92f61e55eb1203c261734d69845e5febb7b9f"]
---

<!-- СГЕНЕРИРОВАНО: `todoc docs flow render --root . --id agent_flow:idea-prep --write flows/agent/idea-prep.md`. НЕ ПРАВИТЬ РУКАМИ — правки затрёт следующий рендер; дрейф после правки записи ловит `todoc stale`. -->

# Подготовка идеи

**Запись:** `agent_flow:idea-prep` · **Актор:** agent

## Жизненный цикл

```mermaid
stateDiagram-v2
[*] --> контекст
контекст --> форма
форма --> черновик
черновик --> готово
готово --> [*]
```

Исходы: `идея записана`, `существующая идея дополнена`, `отложено`

## Шаги

| Шаг | Тип | Режим | Что делать | Скил | Проверка / вложенный флоу |
|-----|-----|-------|------------|------|---------------------------|
| `start` | action | auto | Собери контекст: суть мысли, откуда она, и найди похожие идеи (todoc docs search --root KB --doc-type idea --query "<тема>"). | `process/todoc-capture` | — |
| `q-duplicate` | question | auto | Нашлась похожая идея? | — | — |
| `q-merge` | question | ask-user | Похожая идея уже есть. Что делаем? | — | — |
| `q-shape` | question | ask-user | Насколько проработана мысль? | — | — |
| `triz` | subflow | auto | Разрешить противоречие по ТРИЗ | — | `agent_flow:triz` |
| `draft` | action | auto | Заполни Суть, Проблему, Принципы и Предложение; создай документ todoc docs new --root KB --doc-type idea (preview, затем apply с разрешения). | `process/todoc-capture` | — |
| `written` | terminal | auto | Идея записана. | — | `todoc validate --root KB --all` |
| `extend` | terminal | auto | Существующая идея дополнена. | — | `todoc validate --root KB --all` |
| `later` | terminal | auto | Мысль отложена: коротко записана в заметку. | — | — |

## Таблица решений

| # | Развилка | Вариант (when) | Переход | Режим | Подсказка |
|---|----------|----------------|---------|-------|-----------|
| 1 | Нашлась похожая идея? | нет | `q-shape` | auto | — |
| 2 | Нашлась похожая идея? | есть | `q-merge` | auto | — |
| 3 | Похожая идея уже есть. Что делаем? | дополнить существующую [Рекомендуется] | `extend` | ask-user | без дубля |
| 4 | Похожая идея уже есть. Что делаем? | завести новую | `q-shape` | ask-user | мысль заметно отличается |
| 5 | Насколько проработана мысль? | понятна — записать [Рекомендуется] | `draft` | ask-user | сразу в идею |
| 6 | Насколько проработана мысль? | есть противоречие — пройти ТРИЗ | `triz` | ask-user | «улучшаем одно — ухудшается другое» |
| 7 | Насколько проработана мысль? | сырая — отложить | `later` | ask-user | не хватает данных |

## Диаграмма исходов

```mermaid
flowchart TD
    start["Собери контекст: суть мысли, откуда она, и найди похожие идеи (todoc docs search --root KB --doc-type idea --query #quot;#lt;тема#gt;#quot;)."]
    q-duplicate{{"Нашлась похожая идея?"}}
    q-merge{{"Похожая идея уже есть. Что делаем?"}}
    q-shape{{"Насколько проработана мысль?"}}
    triz[["Разрешить противоречие по ТРИЗ"]]
    draft["Заполни Суть, Проблему, Принципы и Предложение; создай документ todoc docs new --root KB --doc-type idea (preview, затем apply с разрешения)."]
    written(["Идея записана."])
    extend(["Существующая идея дополнена."])
    later(["Мысль отложена: коротко записана в заметку."])
    draft --> written
    q-duplicate -->|"нет"| q-shape
    q-duplicate -->|"есть"| q-merge
    q-merge -->|"дополнить существующую"| extend
    q-merge -->|"завести новую"| q-shape
    q-shape -->|"понятна — записать"| draft
    q-shape -->|"есть противоречие — пройти ТРИЗ"| triz
    q-shape -->|"сырая — отложить"| later
    start --> q-duplicate
    triz --> draft
```

## Lineage

Вложенные флоу:
- `agent_flow:triz`
