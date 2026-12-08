---
id: doc:projects/todoc/flows/agent/dev-lifecycle.md
title: "Сквозной флоу разработки"
doc_type: agentflow_doc
lang: ru
created: 2026-12-03
updated: 2026-12-07
derived_from: ["projects/todoc/records/agent_flows/dev-lifecycle.json#/states@sha256:0689aa1fa9d9de767d5eeee5e2ea45e8dd95ba0b0d16912b618c062c3e8331c0", "projects/todoc/records/agent_flows/dev-lifecycle.json#/outcomes@sha256:2967bcc2374b45ae3518527b3e52f2a9d58691ff9a2b7d5e80d68830ac752c79", "projects/todoc/records/agent_flows/dev-lifecycle.json#/tree@sha256:c02dc3edcf70889ebc2800d36f3e5bfead98b36fabbf9388188eaaabb2670cab"]
---

<!-- СГЕНЕРИРОВАНО: `todoc docs flow render --root . --id agent_flow:dev-lifecycle --write projects/todoc/flows/agent/dev-lifecycle.md`. НЕ ПРАВИТЬ РУКАМИ — правки затрёт следующий рендер; дрейф после правки записи ловит `todoc stale`. -->

# Сквозной флоу разработки

**Запись:** `agent_flow:dev-lifecycle` · **Актор:** agent

## Жизненный цикл

```mermaid
stateDiagram-v2
[*] --> идея
идея --> план
план --> задачи
задачи --> реализация
реализация --> проверка_полноты
проверка_полноты --> закрытие
закрытие --> [*]
```

Исходы: `фича реализована`, `микро-правка сделана`

## Шаги

| Шаг | Тип | Режим | Что делать | Скил | Проверка / вложенный флоу |
|-----|-----|-------|------------|------|---------------------------|
| `q-scale` | question | ask-user | Какой масштаб работы? | — | — |
| `micro` | subflow | auto | Микро-правка без плана и папок-доменов | — | `agent_flow:task-exec` |
| `micro-done` | terminal | auto | Микро-правка сделана; закрыть её можно по фразе пользователя. | — | `todoc validate --root KB --all` |
| `idea` | subflow | auto | Подготовить или найти идею | — | `agent_flow:idea-prep` |
| `folderize-idea` | action | auto | Если план будет для одной идеи — разверни её в папку-домен: todoc folderize --root KB --id doc:ideas/<slug>.md (предпросмотр, затем --apply --if-hash). Для плана нескольких идей ничего не переносится. | — | — |
| `draft-plan` | action | auto | Напиши план: одна идея — todoc docs new --root KB --doc-type plan --path ideas/<slug>/plan/<slug>-implementation.md; несколько — --path plan/<slug>.md. Заполни covers, якорь derived_from (todoc stale --root KB --anchor <идея> --section Предложение) и зеркало плана document:<slug> для рёбер задач. | `process/todoc-plan` | — |
| `q-approve` | question | ask-user | План готов. Утверждаем? | — | — |
| `mark-planned` | action | auto | Переведи идею в planned: todoc docs status --root KB --id <идея> --set planned --basis "<фраза пользователя>" (предпросмотр, затем --apply --if-hash). | `process/todoc-transitions` | — |
| `audit` | subflow | auto | Проверить свежесть плана | — | `agent_flow:plan-audit` |
| `make-tasks` | action | auto | Задачам нужно зеркало плана в records/documents/: если его нет, создай (todoc records create --root KB --entity-type document --input-file <файл> --path records/documents/<slug>.json, source_path — путь плана). План нескольких идей разверни в папку: todoc folderize --root KB --id <план>. Создай задачи в папке плана: todoc records create --root KB --entity-type task --input-file <файл> --path <папка плана>/tasks/<задача>.json, ребро implements на зеркало плана; у плана вне папки (создан до флоу, folderize сменил бы его id) задачи — в tasks/. Плану поставь in_progress: todoc docs status --root KB --id <план> --set in_progress --apply. | `process/todoc-plan` | — |
| `exec` | subflow | auto | Выполнить следующую задачу | — | `agent_flow:task-exec` |
| `q-open` | question | auto | Остались невыполненные задачи: записи без stage: verified (todoc records list --root KB --within <папка задач> --entity-type task) или задачи раздела «5. Задачи» плана с неотмеченными шагами, для которых записи ещё нет? | — | — |
| `completeness` | action | auto | Сверь построчно «Суть» и «Предложение» идеи, «1. Критерии успеха» и «6. Definition of Done» плана с кодом, тестами и документацией; найди TODO/TBD и забытые счётчики; todoc stale --root KB --path <папка плана>. | — | — |
| `q-gaps` | question | auto | Сверка нашла пропуски или расхождения с идеей? | — | — |
| `add-tasks` | action | auto | Создай задачи на каждый пропуск в той же папке плана (todoc records create … --path <папка плана>/tasks/<задача>.json) и запиши их в план. | `process/todoc-plan` | — |
| `doc-sync` | subflow | auto | Синхронизировать документацию кода, если задачи меняли src/ (факты, устаревшая проза, гейты); без изменений кода шаг проходится сразу. | — | `agent_flow:todoc-doc-sync` |
| `q-close` | question | ask-user | Сводка готовности в 4 пунктах: что сделано, проверки, отклонения, что осталось вне скоупа. Закрываем? | — | — |
| `close` | action | auto | С фразой пользователя: каждой задаче todoc records status --root KB --id <задача> --set done --basis "<фраза>"; плану и идее todoc docs status --root KB --id <план> --id <идея> --set done --basis "<фраза>"; обнови state/, HOME.md и счётчики; todoc sync --root KB --apply <пути>. | `process/todoc-transitions` | — |
| `implemented` | terminal | auto | Фича реализована, план и идея закрыты. | — | `todoc validate --root KB --all` |

## Таблица решений

| # | Развилка | Вариант (when) | Переход | Режим | Подсказка |
|---|----------|----------------|---------|-------|-----------|
| 1 | Какой масштаб работы? | фича [Рекомендуется] | `idea` | ask-user | нужны идея, план и задачи |
| 2 | Какой масштаб работы? | микро-правка в 1–2 файла | `micro` | ask-user | без плана и папок |
| 3 | План готов. Утверждаем? | утвердить [Рекомендуется] | `mark-planned` | ask-user | — |
| 4 | План готов. Утверждаем? | нужны правки | `draft-plan` | ask-user | — |
| 5 | Остались невыполненные задачи: записи без stage: verified (todoc records list --root KB --within <папка задач> --entity-type task) или задачи раздела «5. Задачи» плана с неотмеченными шагами, для которых записи ещё нет? | да | `exec` | auto | — |
| 6 | Остались невыполненные задачи: записи без stage: verified (todoc records list --root KB --within <папка задач> --entity-type task) или задачи раздела «5. Задачи» плана с неотмеченными шагами, для которых записи ещё нет? | нет | `completeness` | auto | — |
| 7 | Сверка нашла пропуски или расхождения с идеей? | да | `add-tasks` | auto | — |
| 8 | Сверка нашла пропуски или расхождения с идеей? | нет | `doc-sync` | auto | — |
| 9 | Сводка готовности в 4 пунктах: что сделано, проверки, отклонения, что осталось вне скоупа. Закрываем? | закрыть план, идею и задачи [Рекомендуется] | `close` | ask-user | — |
| 10 | Сводка готовности в 4 пунктах: что сделано, проверки, отклонения, что осталось вне скоупа. Закрываем? | доработать | `add-tasks` | ask-user | — |

## Диаграмма исходов

```mermaid
flowchart TD
    q-scale{{"Какой масштаб работы?"}}
    micro[["Микро-правка без плана и папок-доменов"]]
    micro-done(["Микро-правка сделана; закрыть её можно по фразе пользователя."])
    idea[["Подготовить или найти идею"]]
    folderize-idea["Если план будет для одной идеи — разверни её в папку-домен: todoc folderize --root KB --id doc:ideas/#lt;slug#gt;.md (предпросмотр, затем --apply --if-hash). Для плана нескольких идей ничего не переносится."]
    draft-plan["Напиши план: одна идея — todoc docs new --root KB --doc-type plan --path ideas/#lt;slug#gt;/plan/#lt;slug#gt;-implementation.md; несколько — --path plan/#lt;slug#gt;.md. Заполни covers, якорь derived_from (todoc stale --root KB --anchor #lt;идея#gt; --section Предложение) и зеркало плана document:#lt;slug#gt; для рёбер задач."]
    q-approve{{"План готов. Утверждаем?"}}
    mark-planned["Переведи идею в planned: todoc docs status --root KB --id #lt;идея#gt; --set planned --basis #quot;#lt;фраза пользователя#gt;#quot; (предпросмотр, затем --apply --if-hash)."]
    audit[["Проверить свежесть плана"]]
    make-tasks["Задачам нужно зеркало плана в records/documents/: если его нет, создай (todoc records create --root KB --entity-type document --input-file #lt;файл#gt; --path records/documents/#lt;slug#gt;.json, source_path — путь плана). План нескольких идей разверни в папку: todoc folderize --root KB --id #lt;план#gt;. Создай задачи в папке плана: todoc records create --root KB --entity-type task --input-file #lt;файл#gt; --path #lt;папка плана#gt;/tasks/#lt;задача#gt;.json, ребро implements на зеркало плана; у плана вне папки (создан до флоу, folderize сменил бы его id) задачи — в tasks/. Плану поставь in_progress: todoc docs status --root KB --id #lt;план#gt; --set in_progress --apply."]
    exec[["Выполнить следующую задачу"]]
    q-open{{"Остались невыполненные задачи: записи без stage: verified (todoc records list --root KB --within #lt;папка задач#gt; --entity-type task) или задачи раздела «5. Задачи» плана с неотмеченными шагами, для которых записи ещё нет?"}}
    completeness["Сверь построчно «Суть» и «Предложение» идеи, «1. Критерии успеха» и «6. Definition of Done» плана с кодом, тестами и документацией; найди TODO/TBD и забытые счётчики; todoc stale --root KB --path #lt;папка плана#gt;."]
    q-gaps{{"Сверка нашла пропуски или расхождения с идеей?"}}
    add-tasks["Создай задачи на каждый пропуск в той же папке плана (todoc records create … --path #lt;папка плана#gt;/tasks/#lt;задача#gt;.json) и запиши их в план."]
    doc-sync[["Синхронизировать документацию кода, если задачи меняли src/ (факты, устаревшая проза, гейты); без изменений кода шаг проходится сразу."]]
    q-close{{"Сводка готовности в 4 пунктах: что сделано, проверки, отклонения, что осталось вне скоупа. Закрываем?"}}
    close["С фразой пользователя: каждой задаче todoc records status --root KB --id #lt;задача#gt; --set done --basis #quot;#lt;фраза#gt;#quot;; плану и идее todoc docs status --root KB --id #lt;план#gt; --id #lt;идея#gt; --set done --basis #quot;#lt;фраза#gt;#quot;; обнови state/, HOME.md и счётчики; todoc sync --root KB --apply #lt;пути#gt;."]
    implemented(["Фича реализована, план и идея закрыты."])
    add-tasks --> exec
    audit -->|"план свежий или дрейф принят"| make-tasks
    audit -->|"пересобрать план"| draft-plan
    close --> implemented
    completeness --> q-gaps
    doc-sync --> q-close
    draft-plan --> q-approve
    exec -->|"задача проверена"| q-open
    exec -->|"нужен аудит плана"| audit
    folderize-idea --> draft-plan
    idea --> folderize-idea
    make-tasks --> exec
    mark-planned --> audit
    micro --> micro-done
    q-approve -->|"утвердить"| mark-planned
    q-approve -->|"нужны правки"| draft-plan
    q-close -->|"закрыть план, идею и задачи"| close
    q-close -->|"доработать"| add-tasks
    q-gaps -->|"да"| add-tasks
    q-gaps -->|"нет"| doc-sync
    q-open -->|"да"| exec
    q-open -->|"нет"| completeness
    q-scale -->|"фича"| idea
    q-scale -->|"микро-правка в 1–2 файла"| micro
```

## Lineage

Вложенные флоу:
- `agent_flow:task-exec`
- `agent_flow:idea-prep`
- `agent_flow:plan-audit`
- `agent_flow:todoc-doc-sync`
