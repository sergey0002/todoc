---
created: 2026-11-24
updated: 2026-12-17
id: doc:state-search-read
title: "Состояние: поиск и чтение"
doc_type: state_doc
status: active
lang: ru
repo_source: "docs/state/07-search-and-read.md"
tags: [state, as-is, состояние, чтение, поиск, ранжирование, portfolio, теги]
---

# 07. Обзор, поиск и чтение

`docs list` возвращает карточки документов. `docs search` ранжирует лексические совпадения и возвращает сниппет с путём и координатами; поиск идёт через **Retriever-порт** (`Retriever` Protocol, `LexicalRetriever` — дефолтная lexical реализация в `application/read.py`), ранжирование — через Ranker-registry (`application/ranker.py`: lexical/tag_boost/folder_config). При наличии фильтров запрос можно опустить. Пустой вызов `docs search` возвращает discovery. Ранжирование учитывает структуру Markdown и теги. `docs suggest` оценивает папки по их `.config.json`. `docs tree` возвращает иерархию или плоскую страницу, `docs links` находит недоступные локальные цели.

Обе выборки отдают `doc_type` и `status` (статус жизненного цикла из front matter; `null`, если его нет). `docs list` дополнительно различает `origin`: `document` — авторский файл, `record` — JSON-зеркало из `records/documents/`. Фильтр `--origin document` оставляет только md; `--status-missing` показывает зеркала без статуса. Неизвестные `--type`/`--status` в `docs list` дают `docs.unknown_type`/`docs.unknown_status` с подсказкой. Отрицательный фильтр `--status-not 'done|superseded|rejected'` отбирает документы со статусом вне набора; документы без статуса в выборку входят. Значения проверяются тем же набором, что у `--status`; сочетание с `--status` или `--status-missing` даёт `usage.error` (exit 2). Фильтр применяется до лимита и входит в ключ курсора. Пример: незакрытые планы и идеи одной командой — `docs list --doc-type 'plan|idea|after_plan' --status-not 'done|superseded|rejected' --origin document`.

`plan portfolio` — обзор планов и идей за один вызов, только чтение. Каждый документ типов `plan|idea|after_plan` (другой набор — `--doc-type`) получает сравнимую фазу `open|deferred|done|dropped|unknown` по `status_phases` своего типа; JSON-зеркала из `records/` не повторяются. `data.result` содержит `types`, `counts.by_phase`, `items` (`id`, `path`, `doc_type`, `status`, `phase`, `covers`, `covered_by`; `title` — только по `--fields`) и `coverage`: `orphan_ideas` (открытые идеи без живого плана), `planned_without_plan` (`planned` без открытого плана), `done_plan_open_ideas`, `duplicate_assignments` (идея в двух открытых планах), `dangling_covers` (цель `covers` не существует). Связь плана с идеей — только явное поле `covers`, `derived_from` покрытием не считается. `coverage` считается по всем авторским документам базы и не зависит от `--doc-type`; `--phase` фильтрует `items`, но не `counts` и `coverage`; `--limit` (200) и `--cursor` листают `items`. Статус без фазы даёт предупреждение `portfolio.unmapped_status`. Непустой `coverage` добавляет в `next_actions` чтение скила `process/todoc-transitions`: команда показывает расхождения, но статусы не меняет.

Волновые ключи того же ответа (план bmad-wave-planning-skills, задача 3) считаются по открытым (`open`) документам типов `plan` и `roadmap` и тоже не зависят от `--doc-type` и `--phase`:
- `wave_cards_lint` — карточки волн: каждый раздел `### Волна N: …` дорожной карты и каждый план с полем `wave` (заголовок `# Волна N: …` или блок «Резюме волны»). Строка карточки — `{id, path, wave, title, missing, jargon}`: в `missing` попадают отсутствующие тезисы «Суть простыми словами», «Зачем делаем сейчас», «Что получим на выходе», «Чего в этой волне ТОЧНО НЕ делаем», а также `heading` (нет говорящего заголовка) или `waves` (в дорожной карте нет ни одной волны); в `jargon` — сырые `*.py`, `doc:…`, `sha256:…` внутри тезисов. Любая непустая находка добавляет в `next_actions` эскалацию `skills read --path process/bmad/bmad-wave-plan --mode guided`;
- `file_collisions` — `{file, plans}` для файлов, которые трогают два и больше открытых плана: поле `files_touched` и первый путь в обратных кавычках строк `- Create:` / `Modify:` / `Delete:` / `Test:`;
- `ready_waves` — id открытых волновых планов (с `wave` или `depends_on_waves`), у которых каждая запись `depends_on_waves` — id или путь плана либо номер волны той же дорожной карты (поле `roadmap`) — указывает на план в фазе `done`. Неразрешимая запись даёт предупреждение `portfolio.unknown_wave_dependency`.

`plan report` — read-only отчёт по планам и идеям за один вызов: стандартное окно проектов (`--project`/`--projects`/`--all-projects`/`--no-core`, в `meta.scope` — `dataset_id` и `_scope_meta`), `--doc-type` (по умолчанию `plan|idea|after_plan`), `--phase` (по умолчанию `open|deferred|unknown`), `--limit` (200) и `--cursor` (курсор включает фильтры и окно). `data.result` содержит `types`, `phases`, `counts` (`total` и `by_phase` по всем пяти фазам), `items` (плоский список строк с `project`) и в раскладке `projects` — `groups` (`[{project, total, items}]` в порядке фокус → прочие активные → `core` → без проекта); на плоском датаскете `groups` отсутствует. Строка `items`: `id`, `path`, `title`, `doc_type`, `status`, `phase`, `project`, `updated` (из индекса), `steps_done`, `steps_total`, `progress_percent`, `next_step`. Прогресс считается по строкам-чекбоксам `- [x]`/`- [X]`/`- [ ]` (маркеры `-`/`*`/`+`) вне fenced-блоков; `percent = round(done * 100 / total)`, `next_step` — первая неотмеченная строка с ближайшим заголовком раздела (`"<заголовок>: <текст>"`). У идеи, плана без чекбоксов или нечитаемого файла поля прогресса `null`. `coverage`, `covers` и волновые ключи остаются за `plan portfolio`; неизвестная фаза — `usage.unknown_value` (exit 2), неизвестный тип — `docs.unknown_type` (exit 2), неизвестный проект — `project.not_found` (exit 3). Предупреждения `portfolio.unmapped_status` передаются как диагностики.

`plan bind --plan <id> --idea <id> [--idea …] [--section Заголовок] [--set-status planned]` — привязка идей к плану волны (тип `plan` или `roadmap`) по контракту review-first. Без `--apply` показывает `covers_added`, `anchors_added`, `anchors_replaced` (якорь того же фрагмента идеи с новым хэшем заменяет старый), `status_changed`, `files` и `plan_hash`; `next_actions` содержит готовую команду `--apply --if-hash <plan_hash>`. С `--apply` (требует `--if-hash`) дописывает id идей в `covers`, текущие якоря (`путь#section:Заголовок@sha256:…` или весь файл) в `derived_from` плана и при `--set-status` ставит идеям статус. Меняются только строки `covers`, `derived_from` и `updated`. Если всё уже привязано, ответ — `applied: false` с подсказкой `plan.bind_nothing`, файлы не трогаются. Ошибки: `plan.bind_not_plan`, `plan.bind_not_idea`, `staleness.anchor_unresolved` (нет раздела), `docs.status_not_allowed`.

`tags list` — каталог тегов за один вызов, только чтение: строки `{tag, count, docs, records, folders, mirrors}`. Единица счёта — сущность: документ, JSON-запись или папка с `tags` в `.config.json`. Документ индекса с путём записи считается записью, а не дважды. Запись, чей `source_path` указывает на существующий документ, — зеркало: она попадает в `mirrors` и не входит в `count`. Теги нормализуются (`strip` + `casefold`), повтор тега в одной сущности считается один раз. `--kind document|record|folder` сужает виды, `--within` — путь, `--match` — подстрока тега, `--sort count|tag` (по умолчанию `count` убыв., затем `tag`), `--limit` (200, максимум 1000) и `--cursor` листают. `next_actions` — `docs list --tag-in` с самым частым тегом.

`tags set --id <цель> --tags 'a|b' [--mode replace|add|remove]` — правка тегов по контракту review-first: без `--apply` показывает `tags_before`, `tags`, `new_tags` и `expected_hash`, с `--apply --if-hash` пишет. Цели: `doc:<id или путь>` (front matter через писатель метаданных: меняются строки `tags` и `updated`, тело байт-в-байт), `record_id` (JSON-запись, меняется только `tags`) и `folder:<путь>` (`tags` в `.config.json`, остальные ключи и порядок сохраняются). Итоговый набор нормализуется, дубли убираются с сохранением порядка, набор проверяется тем же правилом, что и `validate` (`validate_tag_list`: 0–8 тегов, 2–32 символа) — нарушение даёт `tags.invalid` без записи. Зеркало `records/documents` отклоняется с `tags.mirror_record` и `next_actions` на исходный документ; неизвестная цель — `tags.target_not_found`; устаревший хэш — `write.hash_mismatch`. Теги, которых ещё нет в каталоге, перечисляются в `new_tags` с подсказкой `tags.new_tag`.

## Фильтры метаданных и область архива (`--scope`)

- По умолчанию `docs list`, `docs search`, `docs tree`, `todoc tree`, `docs suggest`, `records list`, `records query` и `records aggregate` выполняются со `--scope active` и полностью скрывают любые папки, документы и записи внутри `dir_type: archive` (на любой глубине, включая `changes/archive/` и `records/*/archive/`). Для чтения архива передайте `--scope archive` или `--scope all`; прямое чтение `docs read --id` и `records read --id` работает всегда.
- `--doc-type 'idea|plan'` отбирает вычисленный `doc_type`, `--dir-type 'state|plan'` — эффективный `dir_type` папки-предка (`--dir-type archive` без явного `--scope` автоматически переключает выборку на архив, а `--within archive` без `--scope` возвращает `usage.scope_conflict`). `--within 'state|plan'` и `--tag 'auth|cli'` также поддерживают альтернативы через `|`. `--file-format` отбирает формат.
- `--tag`, `--tag-in` и `--tag-all` задают совпадение тега, хотя бы одного или всех тегов (регистр не важен). В `records list/query` доступны `--tag-in` и `--tag-all`. В `docs tree` те же три флага сначала отбирают документы, затем оставляют только папки над совпадениями (на любой глубине, включая свёрнутые `--depth`) и корень области; собственные теги папок и наследование в фильтре не участвуют. `--limit` считает уже отфильтрованные узлы, теги входят в ключ курсора; без флагов ответ прежний.
- `--attr-status 'captured|planned'` и `--attr-<имя>` отбирают по полям. Внутри одного поля альтернативы объединяются. Условия по разным полям пересекаются. Неизвестный атрибут или неподходящий тип даёт `filter.invalid`.
- `--filter-file` поддерживает JSON с `schema_version: 1` и массивом `conditions`. Условие содержит `field`, `op` и `value`. Для пути подходят точечная запись и JSON Pointer. Операторы: `eq`, `in`, `has_any`, `has_all`, `exists`, `gte`, `lte`.

```json
{"schema_version":1,"conditions":[
  {"field":"created","op":"gte","value":"2026-11-01"},
  {"field":"tags","op":"has_all","value":["cli","metadata"]}
]}
```

Фильтр-файл также принимает явную **operator-tree** (AND/OR/NOT) через ключ
`expression` (аддитивная грамматика; прежний массив `conditions` — implicit
AND):

```json
{"schema_version":1,"expression":{
  "or":[
    {"condition":{"field":"doc_type","op":"eq","value":"idea"}},
    {"and":[
      {"condition":{"field":"doc_type","op":"eq","value":"plan"}},
      {"condition":{"field":"tags","op":"has_all","value":["cli"]}}
    ]}
  ]
}}
```

Условия `--attr` AND-ятся с expression. Недопустимые узлы (не `condition`/
`and`/`or`/`not`) и unknown-operator — `filter.invalid` (exit 2).

## Чтение части источника

`docs read --id ID` разрешает идентификатор из метаданных либо `doc:<path>`. У Markdown можно использовать `--section`, `--anchor` или `--line-range A-B`. Фрагмент в ID служит альтернативой `--section`. У JSON и CSV свои селекторы формата. `--fields text` оставляет текст и обязательные координаты и хеш. Для текстового ответа `--budget N` ограничивает символы Unicode. `truncated` показывает обрезку. У `docs search` `--budget N` считает UTF-8 байты элементов результата без конверта и отдаёт `data.meta.budget` с `limit`, `used_bytes`, `exhausted`; слишком малый лимит даёт пустой список с `exhausted: true`. Неизвестный `--type` даёт `docs.unknown_type`, несуществующая папка в `--within` — `usage.path_not_found` (оба exit 2); существующая папка без совпадений остаётся чистым пустым результатом. Начало `--line-range` за концом файла даёт `usage.invalid_line_range`; конец за концом обрезается. Ответ с `--line-range` содержит `line_total`. `docs flow render` строит текстовую витрину, а `docs flow walk` выдаёт прохождение дерева.

### Компактное чтение с бюджетом

При **явном** `docs read --budget N` объёмные поля `headings`, `tags` и `related` не включаются по умолчанию (в том числе при `--section` и `--line-range`). Текст, идентичность, хеш и координаты сохраняются; `lines` остаётся совместимым представлением того же ограниченного текста, а не отдельной неограниченной копией источника. Без `--budget` прежняя проекция не меняется.

`--fields` имеет приоритет над компактным умолчанием: `--fields text,headings,tags,related` явно запрашивает эти поля целиком. Такой запрос метаданных **не ограничен** текстовым бюджетом. `--exclude-fields` сначала проверяется обычным образом, затем к оставшимся полям применяется компактное умолчание.

`data.meta.budget` описывает именно текстовый бюджет: `limit`, `unit: unicode_characters`, `text_used` (число символов возвращённого `text`, 0 при его отсутствии), `text_truncated` (обрезана ли выбранная текстовая область) и `omitted_fields` (поля, автоматически опущенные компактным умолчанием). `result.truncated` по-прежнему описывает текст, а не метаданные. Конверт, координаты и явно запрошенные метаданные не входят в лимит: весь JSON не обязан укладываться в N байт.

Если поля автоматически опущены, успешный ответ содержит `guidance` с кодом `docs.read.metadata_budget` и исполнимый `next_actions` для их явного чтения. Это подсказка, не диагностическая ошибка; `ok: true`, `diagnostics: []`. Команда из подсказки читает метаданные всего документа без повторной выдачи текста. Все варианты чтения остаются read-only.

```bash
todoc docs read --root demo --project todoc --id doc:projects/todoc/archive/plan/bmad-wave-planning-skills.md --budget 120
todoc docs read --root demo --project todoc --id doc:projects/todoc/archive/plan/bmad-wave-planning-skills.md --budget 120 --fields headings
```

`data.meta.complete` позволяет отличить пустую выборку от неполной. `next_cursor` связан с запросом и отпечатком источников. После изменения корпуса начните с первой страницы.

[Контракт CLI](03-cli-reference.md) · [Форматы](05-formats.md) · [Снимок индекса](09-storage-and-index.md)
