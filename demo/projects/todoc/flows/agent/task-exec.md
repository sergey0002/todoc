---
id: doc:projects/todoc/flows/agent/task-exec.md
title: "Выполнение одной задачи"
doc_type: agentflow_doc
lang: ru
created: 2026-12-03
updated: 2026-12-08
derived_from: ["projects/todoc/records/agent_flows/task-exec.json#/states@sha256:972d42230738ce5057f22990ee431bf18cd52533a9b943aab4251b0b56a5f721", "projects/todoc/records/agent_flows/task-exec.json#/outcomes@sha256:e505959b611049722a7151912710bb7d064328862a180424e0d9a16e3b5163d0", "projects/todoc/records/agent_flows/task-exec.json#/tree@sha256:84f9315e78d9bad3268625f681c55b49eca9311f45fd4e771dc1eae2cd302b79"]
---

<!-- СГЕНЕРИРОВАНО: `todoc docs flow render --root . --id agent_flow:task-exec --write projects/todoc/flows/agent/task-exec.md`. НЕ ПРАВИТЬ РУКАМИ — правки затрёт следующий рендер; дрейф после правки записи ловит `todoc stale`. -->

# Выполнение одной задачи

**Запись:** `agent_flow:task-exec` · **Актор:** agent

## Жизненный цикл

```mermaid
stateDiagram-v2
[*] --> входная_проверка
входная_проверка --> реализация
реализация --> проверка
проверка --> отчёт
отчёт --> [*]
```

Исходы: `задача проверена`, `нужен аудит плана`

## Шаги

| Шаг | Тип | Режим | Что делать | Скил | Проверка / вложенный флоу |
|-----|-----|-------|------------|------|---------------------------|
| `entry-audit` | action | auto | Прочитай задачу и её раздел плана (todoc records read --root KB --id <задача>, todoc docs read --root KB --id <план> --section <задача>). Проверь, не изменились ли целевые файлы и контракты с базы — коммита предыдущей задачи или плана: документы — todoc stale --root KB --path <папка плана> --git-range <база>..HEAD, код — git diff --stat <база>..HEAD -- <файлы задачи>. | — | — |
| `q-entry` | question | auto | Целевые файлы или контракты задачи изменились после плана или предыдущей задачи? | — | — |
| `q-adjust` | question | ask-user | Задача устарела: то, на что она опиралась, уже другое. Что делаем? | — | — |
| `adjust` | action | auto | Поправь задачу и её раздел плана под текущий код, запиши отклонение в «8. Прогресс и отклонения», todoc sync --root KB --apply <план>. | `process/todoc-plan` | — |
| `implement` | action | auto | Сначала падающий тест, потом минимальный код строго в границах задачи. | `process/superpowers/test-driven-development` | — |
| `verify` | action | auto | Прогони гейты проекта из AGENTS.md: тесты с покрытием, todoc validate --root KB --all, проверку ссылок, todoc stale --root KB. | `process/superpowers/verification-before-completion` | — |
| `q-green` | question | auto | Все гейты зелёные? | — | — |
| `fix` | action | auto | Найди причину падения по диагностике и guidance ошибки и почини; не ослабляй проверки. | `process/superpowers/systematic-debugging` | — |
| `report` | action | auto | Обнови затронутую документацию, отметь шаги задачи в плане и допиши строку хода работ в «8. Прогресс и отклонения»; todoc sync --root KB --apply <пути>. Задаче поставь stage: verified: todoc records edit --root KB --id <задача> --patch-file <файл> с {"metadata": [{"op": "set", "field": "stage", "value": "verified"}]} (--preview, затем --apply --if-hash <expected_hash>); статус done не ставь. | `process/todoc-execute` | — |
| `verified` | terminal | auto | Задача проверена и ждёт общего закрытия. | — | `todoc validate --root KB --all` |
| `back-to-plan` | terminal | auto | Задача упирается в устаревший план: нужен аудит плана. | — | — |

## Таблица решений

| # | Развилка | Вариант (when) | Переход | Режим | Подсказка |
|---|----------|----------------|---------|-------|-----------|
| 1 | Целевые файлы или контракты задачи изменились после плана или предыдущей задачи? | нет | `implement` | auto | — |
| 2 | Целевые файлы или контракты задачи изменились после плана или предыдущей задачи? | да | `q-adjust` | auto | — |
| 3 | Задача устарела: то, на что она опиралась, уже другое. Что делаем? | поправить задачу [Рекомендуется] | `adjust` | ask-user | изменения локальные |
| 4 | Задача устарела: то, на что она опиралась, уже другое. Что делаем? | вернуться к аудиту плана | `back-to-plan` | ask-user | задело несколько задач |
| 5 | Все гейты зелёные? | да | `report` | auto | — |
| 6 | Все гейты зелёные? | нет | `fix` | auto | — |

## Диаграмма исходов

```mermaid
flowchart TD
    entry-audit["Прочитай задачу и её раздел плана (todoc records read --root KB --id #lt;задача#gt;, todoc docs read --root KB --id #lt;план#gt; --section #lt;задача#gt;). Проверь, не изменились ли целевые файлы и контракты с базы — коммита предыдущей задачи или плана: документы — todoc stale --root KB --path #lt;папка плана#gt; --git-range #lt;база#gt;..HEAD, код — git diff --stat #lt;база#gt;..HEAD -- #lt;файлы задачи#gt;."]
    q-entry{{"Целевые файлы или контракты задачи изменились после плана или предыдущей задачи?"}}
    q-adjust{{"Задача устарела: то, на что она опиралась, уже другое. Что делаем?"}}
    adjust["Поправь задачу и её раздел плана под текущий код, запиши отклонение в «8. Прогресс и отклонения», todoc sync --root KB --apply #lt;план#gt;."]
    implement["Сначала падающий тест, потом минимальный код строго в границах задачи."]
    verify["Прогони гейты проекта из AGENTS.md: тесты с покрытием, todoc validate --root KB --all, проверку ссылок, todoc stale --root KB."]
    q-green{{"Все гейты зелёные?"}}
    fix["Найди причину падения по диагностике и guidance ошибки и почини; не ослабляй проверки."]
    report["Обнови затронутую документацию, отметь шаги задачи в плане и допиши строку хода работ в «8. Прогресс и отклонения»; todoc sync --root KB --apply #lt;пути#gt;. Задаче поставь stage: verified: todoc records edit --root KB --id #lt;задача#gt; --patch-file #lt;файл#gt; с {#quot;metadata#quot;: [{#quot;op#quot;: #quot;set#quot;, #quot;field#quot;: #quot;stage#quot;, #quot;value#quot;: #quot;verified#quot;}]} (--preview, затем --apply --if-hash #lt;expected_hash#gt;); статус done не ставь."]
    verified(["Задача проверена и ждёт общего закрытия."])
    back-to-plan(["Задача упирается в устаревший план: нужен аудит плана."])
    adjust --> implement
    entry-audit --> q-entry
    fix --> verify
    implement --> verify
    q-adjust -->|"поправить задачу"| adjust
    q-adjust -->|"вернуться к аудиту плана"| back-to-plan
    q-entry -->|"нет"| implement
    q-entry -->|"да"| q-adjust
    q-green -->|"да"| report
    q-green -->|"нет"| fix
    report --> verified
    verify --> q-green
```
