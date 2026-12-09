---
id: doc:projects/core/glossary/glossary.md
title: "Глоссарий ядра todoc"
doc_type: moc
lang: ru
created: 2026-12-09
updated: 2026-12-09
tags: [glossary, moc]
---

# Глоссарий ядра todoc

Понятия самой программы todoc, общие для всех проектов. У каждого понятия одна запись `term`
(`projects/todoc/records/terms/`) и одна страница в этой папке; новое понятие добавляет флоу
`agent_flow:glossary-term`. Найти термин: `todoc docs search --query <слово> --doc-type glossary_entry`.

| Термин | Коротко |
|---|---|
| [ADR](adr.md) | Запись архитектурного решения (тип `adr`, формат MADR) в папке `adr/` проекта — единственное место решения и его причин. |
| [AFTER-план](after-plan.md) | План направления после MVP в файле `*.after.md` (тип `after_plan`); лежит в `plan/after/` проекта. |
| [agent_impact](agent-impact.md) | Поле баг-репорта о влиянии дефекта на агента: `none`, `friction` (понадобились повторные вызовы или обходной путь), `token_overrun` (лишний расход токенов). |
| [allowed_statuses](allowed-statuses.md) | Закрытый список статусов вида документа в его `type.json`; статус вне списка — диагностика валидатора. |
| [atomic_write](atomic-write.md) | Запись файла без полусостояний: временный файл, `fsync`, затем замена; при `exclusive=True` — создание через жёсткую ссылку, которое падает, если файл уже есть. |
| [CAS (проверка хэша перед записью)](cas.md) | Запись применяется, только если хэш плана или цели совпал с показанным в предпросмотре (`--apply --if-hash <hash>`); иначе `write.hash_mismatch` и ничего не меняется. |
| [DATA_ROOT](data-root.md) | Корень переносимой папки данных: ordinary files + `.todoc/`. |
| [dataset_id](dataset-id.md) | Идентификатор датасета вида `dataset-<8 hex>` в `.todoc/dataset.json`; создаётся при `todoc init` и попадает в `data.meta.scope` каждого ответа и в `CURRENT.json` индекса. |
| [DESIGN-Q](design-q.md) | Дизайн-вопрос, а не дефект: решается на уровне конституции или ADR. |
| [dir_type](dir-type.md) | Тип папки. |
| [doc_type](doc-type.md) | Тип документа. |
| [document_id](document-id.md) | Адрес документа для `docs read --id`: значение `id` из front matter, а без него — `doc:<путь от корня>`. |
| [entity_type](entity-type.md) | Тип записи (сущности) JSON: описатель с `required_fields`, `path_template`, `views`, единицами измерения. |
| [Front matter](front-matter.md) | Блок метаданных между `---` в начале Markdown: подмножество YAML (`key: value`, булевы, числа, инлайновые списки). |
| [JSON Pointer](json-pointer.md) | Адрес внутри JSON по RFC 6901: `""` — весь документ, `/a/0` — элемент, `~0` и `~1` экранируют `~` и `/`. |
| [MOC](moc.md) | Map of Content — страница-оглавление раздела (тип `moc`). |
| [MVP](mvp.md) | Минимальный жизнеспособный продукт todoc: валидатор, записи, поиск и чтение. |
| [QuerySpec](query-spec.md) | Декларативный запрос к записям в JSON-файле: `entity_type`, условия, `limit`, `scope`; выполняется `records query --query-file`. |
| [record_id](record-id.md) | Идентификатор JSON-записи вида `<entity_type>:<slug>`, например `decision:no-lsp`; уникален в датасете и служит целью связей. |
| [relation_type](relation-type.md) | Тип направленного ребра графа между записями. |
| [relevance_method](relevance-method.md) | Метод ранжирования результата поиска; сейчас `lexical` — лексическое совпадение токенов запроса. |
| [rule_source](rule-source.md) | Откуда у файла или папки тип: `rule:<id>` (сработало правило), `reserved` (зарезервированное имя), `default` (ничего не сработало), `ambiguous` (равные правила спорят). |
| [status_phases](status-phases.md) | Отображение статусов вида документа на общие фазы `open`, `deferred`, `done`, `dropped`; статус без отображения — фаза `unknown`. |
| [WritePlan](write-plan.md) | План записи до применения: `target_path`, `new_content`, `expected_hash`, `new_hash`, `conflict`. |
| [Бюджет ответа](budget.md) | Предел числа символов Unicode полезного текста в ответе чтения или поиска (`--budget`), а не байт JSON; при обрезке ответ сообщает `truncated`. |
| [Вики-ссылка](wikilink.md) | Ссылка `[[Имя]]` или `[[тип:slug]]`: резолвится по имени файла без расширения или по `record_id` в окне проектов; неоднозначность — диагностика валидатора. |
| [Входной скил](entry-skill.md) | Скил `todoc` с путём к базе, который `skills attach` ставит в каталог скилов агентской платформы (например, `.claude/skills/todoc/`); остальные скилы агент находит через `skills tree`. |
| [Диагностика](diagnostic.md) | Найденная проблема: `code`, `severity`, `path`, `location`, `evidence`, `suggested_fixes`. |
| [Доверенный процесс](trusted-workflow.md) | Установленный навык или процесс, на который тип может сослаться по `workflow_id`; не код и не подсказка из базы. |
| [Жёсткие исключения обхода](hard-excludes.md) | Папки, которые обход датасета пропускает всегда, независимо от `.todocignore`: `.todoc`, `.git`, `__pycache__`, `node_modules`, `.obsidian`, `.venv`, `venv`, `tmp_kb_skills_audit`. |
| [Запись](record.md) | Один JSON-файл с полями `record_id` и `entity_type`, проверяемый JSON Schema своего типа. |
| [Зарезервированное имя](reserved-basename.md) | Имя папки с закреплённым `dir_type`: `.research`, `architecture`, `constitution`, `harness`, `glossary`, `plan`. |
| [Конверт ответа](envelope.md) | Единая форма вывода: `schema_version`, `ok`, `data`, `diagnostics`, `next_actions`, `guidance`. |
| [Курсор страницы](cursor.md) | Непрозрачный токен следующей страницы списка (`next_cursor`), привязанный к запросу и снимку источников: после изменения датасета старый курсор отклоняется. |
| [Кэш парсинга](parse-cache.md) | Разобранные документы в `.todoc/cache/parse/<key>.json`; запись читается, только если совпали хэш содержимого и версия парсера. |
| [Маска (glob v1)](glob-mask.md) | Шаблон пути в правилах типов: `*` и `?` не пересекают `/`, `**/` — ноль или более сегментов, ведущий `/` привязывает маску к корню. |
| [Ограниченная проекция](bounded-projection.md) | Выдача части документа вместо целого: раздел `--section`, якорь `--anchor`, строки `--line-range`, JSON Pointer `--pointer`, колонки и строки CSV `--columns`/`--rows`/`--where`, с лимитом `--budget`. |
| [Перепривязка якоря](re-anchor.md) | Обновление хэша в якоре `derived_from` на текущее содержимое источника после сверки текста: `stale --reanchor <путь>` (предпросмотр → `--apply --if-hash`). |
| [Поколение индекса](generation.md) | Атомарно публикуемый снимок индекса в `.todoc/index/current/`: коллекции folders, documents, records, relations, diagnostics, mentions. |
| [Порт хранения](storage-port.md) | Контракт хранилища (индекс, кэш, история) с подставляемым адаптером; например, `HistoryBackend` для журнала истории. |
| [Приоритет дефекта P0–P2](bug-priority.md) | Приоритет баг-репорта: P0 — критичный, P1 — важный, P2 — незначительный. |
| [Проверка области (containment)](containment.md) | Проверка, что путь файловой операции лежит внутри DATA_ROOT (или явно разрешённой внешней цели); выход за пределы отклоняется до записи. |
| [Производный документ](derived-artifact.md) | Документ, собранный из источника и держащий в шапке `derived_from` с хэшем фрагмента источника (например, витрина `docs flow render --write`); при изменении источника `stale` показывает его устаревшим. |
| [Скил](skill.md) | Каталог навыка агента: `SKILL.md` (шапка `name`, `description`) и необязательные `references/`, `scripts/`, `assets/`. |
| [Специфичность правила](specificity.md) | Вес совпавшего правила типа: число литеральных сегментов маски; точное имя файла (`basename`) — 100, главный файл папки (`main_doc_type`) — 150, `doc_type` из front matter — 200. |
| [Ссылка на объект](object-ref.md) | Устойчивая ссылка вида `{kind, id}` — например, `{"kind": "record", "id": "capability:todoc-formats"}`. |
| [Стейт агента](agent-state.md) | Файл `.todoc/state.json` вне данных: переменные сессии агента, в том числе проект-фокус `context.current_project`; меняется `state set` и `project use`. |
| [Терминальный статус](terminal-status.md) | Статус, закрывающий план, задачу или идею (`done`, `rejected`, `superseded`); ставится только по явной фразе пользователя, записанной в `status_basis`. |
| [Фильтр метаданных](metadata-filter.md) | Условие по полю документа или записи (`--attr-<поле>`, `--status`, `--filter-file`), которое вычисляется до пагинации, поэтому страницы и `total` честные. |
| [Формат файла](format.md) | Физический синтаксис файла: `markdown`, `csv` или `json`. |
| [Форматы интеропа](interop-formats.md) | Внешние форматы `interop export`: ASL (машина состояний из флоу), DMN 1.3 (таблица решений из правила), Rasa NLU (интенты из глоссария); артефакт печатается в ответ или пишется вне базы. |
| [Хранилище скилов](vault.md) | Папка `harness/skills/` ядра или проекта: разделы — подпапки с `.config.json`, скил — папка с `SKILL.md`; скил отключается префиксом `!` в имени папки. |
| [Якорь заголовка](anchor.md) | Slug заголовка для `docs read --section` и ссылок `#…`; повторяющиеся заголовки получают суффиксы `-1`, `-2`. |
