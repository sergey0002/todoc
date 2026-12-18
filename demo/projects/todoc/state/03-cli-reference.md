---
created: 2026-11-24
updated: 2026-12-17
id: doc:state-cli
title: "Состояние: справочник CLI, 27 команд"
doc_type: state_doc
status: active
lang: ru
repo_source: "docs/state/03-cli-reference.md"
tags: [state, as-is, справочник, состояние]
---

# 03. Контракт CLI и примеры

Полный справочник генерируется из Click (`tools/gen_code_docs.py commands` + `render`) в [`references/cli/`](../HOME.md#документация-кода-generated): все листовые команды, опции, позиционные аргументы и значения по умолчанию. Число команд — в [счётчиках HOME](../HOME.md#раскладка-датасета-projects-slug).

## Вызов и ответ

`--root`, `--output`, `--no-input`, `--log-level`, `--log-file`, `--log-stderr` и `--session-id` поддерживаются на уровнях корня и групп и во всех листовых командах. Для корня, формата и параметров операционного логирования наследуется ближайшее явное значение. Повторяемые корни сохраняются на выбранном уровне. `TODOC_ROOT` используется при отсутствии `--root`. Корень и группы показывают discovery, а листовые команды с недостающими обязательными аргументами могут возвращать описание входа и `data.executed=false`. `--help` и `--version` выводят справочный текст.

JSON-ответы команд используют `schema_version: 2`, `ok`, `data`, `diagnostics`, `next_actions` и `guidance`. У результатов есть `data.meta` и `data.result`. У страниц в `meta` указаны полнота, счётчики, обрезка и курсор. `next_actions` содержит argv для следующего шага. HTTP-сервиса CLI не запускает. Ошибки тоже приходят конвертом с `ok: false` и диагностикой в `diagnostics`, а человеку дублируются в stderr: потребитель обязан проверять `ok`, иначе `2>/dev/null` превращает ошибку в похожий на пустой успех ответ. `docs new --apply` возвращает `id` созданного документа и `record_id` его JSON-зеркала (`null`, если зеркала нет); `docs read --id` принимает и id записи, разрешая его через `source_path` (поле `resolved_from`).

| Код | Значение |
|---|---|
| 0 | Успех или discovery |
| 1 | Ошибка операции |
| 2 | Ошибка синтаксиса или параметров |
| 3 | Ошибка валидации |
| 4 | Доступ за пределы разрешённой области |
| 5 | Конфликт записи или предусловия |
| 6 | Неполные данные или частично завершённая операция |

## Фильтры и выбор ответа

```bash
todoc --root demo docs list --doc-type 'idea|plan|bug_report' --attr-lang ru --fields id,path,title,status
todoc --root demo docs list --doc-type idea --status 'captured|planned' --status-missing
todoc --root demo docs list --doc-type bug_report --status open --origin document
todoc --root demo docs list --doc-type idea --filter-fields
todoc --root demo docs list --doc-type 'plan|idea|after_plan' --status-not 'done|superseded|rejected' --origin document
todoc --root demo plan portfolio --phase 'open|deferred'
todoc --root demo plan report --all-projects --output markdown
todoc --root demo plan audit --id doc:projects/todoc/plan/plan-report-command.md --scope all
todoc --root demo plan bind --plan doc:plan/wave-01.md --idea doc:ideas/a.md --section Предложение --set-status planned
todoc --root demo docs status --id doc:ideas/a.md --id doc:ideas/b.md --set planned
todoc --root demo docs status --id doc:plan/wave-01.md --set done --basis "да, закрывай"   # основание в status_basis
todoc --root demo docs search --query 'единый cli' --tag-in 'cli|metadata' --limit 5
todoc --root demo docs read --id doc:home --fields text --budget 500
todoc --root demo skills --output markdown tree --view flat --fields name,path --limit 10
```

`--output json|table|markdown` выбирает сериализацию. `table` и `markdown` печатают таблицу для коллекций (`data.result.items` и строки дерева скилов), а для остальных результатов — пары `key: value`; у `flow render` и графов есть отдельный Mermaid-вывод. Это гибрид, а не единый формат. `--view` выбирает доступное для команды представление. Например, `skills tree` и `docs tree` поддерживают `tree/flat`, а `relations graph` поддерживает `graph/flat`. Для неизвестного вида использующие этот контракт команды возвращают `view.fallback` и фактический вид. `--fields` и `--exclude-fields` взаимоисключающие, структурные ключи сохраняются. Курсор получайте из ответа и используйте с теми же фильтрами и состоянием источников.

Выключенное в выборках: `docs search`, `docs list`, `docs tree`, `tree`, `skills tree`, `records list`, `records query` и `flows tree` по умолчанию скрывают выключенные элементы. Признаки: путь с сегментом `!имя` (мьют) на любой глубине; `"enabled": false` в `.config.json` папки (включая раздел хранилища и паспорт проекта `projects/<slug>/.config.json`); глобальная запись `disabled` профиля `skill-manager` (`kind: "skill"`, без `role`/`target`) в `.skill-manager/profile.json` своего vault; поле, названное в `toggle_field` типа записи, равное `false` (у `agent_flow` — `enabled: false`). `--include-disabled` показывает их с пометкой `"disabled": true` и `disabled_by` (`mute`, `folder`, `profile`, `field`), `--disabled-only` — только их; оба флага вместе дают `usage.error`. В `data.meta` приходят `disabled_mode` (`hide`, `include`, `only`) и `hidden_disabled` — сколько подходящих под запрос элементов скрыто. У включённых элементов ключа `disabled` нет. В `table`/`markdown` выключенное помечено `[disabled]`. Прямое чтение (`docs read`, `records read`, `skills read`) не фильтрует, а добавляет `disabled` и `disabled_by`; `flows step` выключенный флоу не проходит (`flows.disabled`), в том числе из выключенной папки. Битый профиль не роняет выборку: предупреждение `skills.profile_invalid` в `diagnostics`. Папка `.skill-manager/` — служебная и в индекс документов не попадает. Режим входит в курсор: курсор одного режима к другому не подходит. В графе связей выключенное не скрывается: `relations search` помечает вершины в `result.nodes[]`, а `relations graph|tree` отдают аддитивный `result.disabled_nodes` (только при наличии выключенных вершин; `nodes`, рёбра и дерево не меняются).

Перегруженные по смыслу флаги: `validate --all` сохранён для совместимости и не расширяет объём проверки (эквивалент `validate` без флага), а `skills tree --all` — сохранённый алиас `--include-disabled` (вместе с `--disabled-only` даёт `usage.error`); старые поля `muted`/маркер `[!]` сохранены. `--path`/`--section`/`--type` означают разное в разных командах — сверяйтесь со справкой конкретной команды.

## Аудит плана (`todoc plan audit`)

`plan audit --root KB --id 'doc:plan/<slug>.md' [--depth N] [--scope all] [--limit N] [--cursor C]`

Read-only: связанные планы, идеи и задачи по фазам (`related.by_phase`), роли связей (`source`, `dependent`, `covered_idea`, `implementer`, `sibling`, `mention`, `reference`), участки для чтения (`sections`), коллизии файлов с открытыми и реализованными планами (`collisions.open|done`), бизнес-слой и его история (`business.by_group|history`), битые ссылки (`unresolved`) и дрейф якорей (`stale`). Команда не пишет файлы и индекс; по умолчанию видит shipped/архивные планы (`--scope all`).

## Подтверждение записи

```bash
todoc --root demo docs edit --id doc:home --patch-file edit.json --preview
todoc --root demo docs edit --id doc:home --patch-file edit.json --if-hash "$hash" --apply
todoc --root demo index rebuild --preview
todoc --root demo index rebuild --apply
todoc --root demo validate --all
```

**Сохранённый предпросмотр ([[design-q-review-first-cost]], вариант «б»).** У каждой пишущей команды с `--apply` и `--if-hash` есть `--save-plan FILE`: предпросмотр сохраняется в файл — командная строка без `--preview`/`--save-plan`, рабочий каталог, хэш (`plan_hash`, а если его нет — `expected_hash`) и сам ответ предпросмотра. Ответ получает `saved_plan` (абсолютный путь), а первая `next_actions` — `todoc plan apply --plan-file FILE`. Эта команда повторяет сохранённую строку с `--apply --if-hash <хэш>`: применяется ровно показанное, а если данные изменились — отказ с exit 5 и прежним кодом (`write.hash_mismatch` и т. п.) и советом сделать предпросмотр заново. Ответом служит ответ самой команды. Файл внутри датасета, ответ без хэша (например, у `sync` или чтения статуса без `--set`) и уже применённый ответ не сохраняются — предупреждение `plan.not_saved`. `--save-plan` вместе с `--apply` или `--if-hash` — `usage.error`. `plan apply --root` сверяет датасет (`plan.dataset_mismatch`), испорченный файл даёт `plan.invalid_shape`, а `--expected-digest`/`--idempotency-key` относятся только к пакетам SDK.

```bash
todoc --root demo docs status --id doc:ideas/a.md --set planned --save-plan /tmp/plan.json
todoc plan apply --plan-file /tmp/plan.json
```

Хэш предпросмотра (`plan_hash` или `expected_hash`) передаётся в единый `--if-hash`; прежние `--if-plan-hash` и `--expected-hash` принимаются с пометкой `DEPRECATED` ([adr-deprecated-synonyms](../adr/adr-deprecated-synonyms.md)). Исключение — `trace clear`: принимает только `--if-plan-hash` ([bug-cas-token-differs-docs-status-tags-set](../bugs/bug-cas-token-differs-docs-status-tags-set.md)). Для структурированной правки метаданных `--if-hash` обязателен при применении. `docs edit --preview` возвращает `numbered` — итоговые строки с номерами после всех операций, `result_lines` и diff; `op` с полем `expect` отклоняет замену при несовпадении строки (`edit.expect_mismatch`, файл не меняется). Кроме строковых `op` (замена, `insert_after`, `delete`) патч `{"ops": [...]}` принимает секционные: `{"op": "replace_section", "heading": "## Заголовок", "text": [...]}` заменяет тело раздела (заголовок остаётся, подразделы входят в тело), `{"op": "append_section", ...}` дописывает строки в конец раздела перед хвостом пустых строк. Раздел ищется как в `docs read --section` (уровень и текст или только текст) и заканчивается перед следующим заголовком того же или более высокого уровня; не найден — `edit.section_not_found`. `--budget` текстовых проекций считает символы Unicode полезного содержимого. У `docs read` явный бюджет включает компактное умолчание: `headings`, `tags`, `related` выдаются только по явному `--fields`, координаты и ограниченные `lines` сохраняются. `data.meta.budget` содержит `limit`, `unit: unicode_characters`, `text_used`, `text_truncated`, `omitted_fields`; при автоматическом пропуске метаданных `guidance` и `next_actions` подсказывают их явную проекцию. Без явного бюджета прежние поля не меняются. Общий JSON может превышать N байт: конверт, координаты и явно запрошенные метаданные не ограничены текстовым бюджетом. У `docs search --budget N` единица другая — UTF-8 байты сериализованных элементов `data.result.items` без конверта; `data.meta.budget` содержит `limit`, `used_bytes` и `exhausted`.

Перепривязка зависимостей (`derived_from`) без ручного sha256: `todoc stale --anchor <путь[#фрагмент]>` печатает текущий якорь (только чтение), `todoc stale --reanchor <владелец.md>` показывает `changes` и `expected_hash`, а `--apply --if-hash <expected_hash>` переписывает дрейфнувшие якоря. После `docs status --apply` и `docs edit --apply` результат перечисляет дрейфующих владельцев в `dependents_drifted`, а `next_actions` предлагает `stale --reanchor` для каждого (до 5). `todoc stale --git-range <база>..HEAD [--path state]` находит документы, которые называют изменённые в диапазоне файлы кода, а сами не менялись (`staleness.code_changed`). Подробности — [09. Хранилище и индекс](09-storage-and-index.md#устаревание-зависимостей).

## Очереди работ (`todoc queues`)

Живая очередь (`work_queue`, JSON в `queues/<slug>.json`) хранит дерево этапов, все попытки (кто, когда, статус, результат, ошибка), incidents, решения, квитанции запросов и привязки к методикам. Существующий датасет получает тип явно: `queues types install` (preview, затем `--apply`); новый `init` ставит пакет сам. Очередь не требует `agent_flow`.

| Группа | Команды | Что делает |
|---|---|---|
| Чтение | `list`, `read`, `status` (без `--set`), `next`, `history`, `validate`, `steps list`, `steps read` | Сводки без попыток и квитанций; полные попытки — `steps read --fields attempts --budget N`. `next` — готовые этапы в порядке дерева, при пустом ответе `meta.empty_reason` объясняет блокировку |
| Переходы | `create`, `edit`, `status --set`, `steps status --set`, `steps retry`, `steps decide`, `steps report` | Вход — `--input-file` с `{request_id, actor{kind,id}, expected_revision, payload}`; без `--apply` только preview |

```bash
todoc --root demo queues types install --apply --if-hash "$plan_hash"
todoc --root demo queues create --input-file draft.json                 # preview: plan_hash, diagnostics, next_actions
todoc --root demo queues create --input-file draft.json --apply --if-hash "$plan_hash"
todoc --root demo queues next --id work_queue:release
todoc --root demo queues steps status --queue work_queue:release --id build --set failed --input-file fail.json
todoc --root demo queues steps decide --queue work_queue:release --id build --input-file retry.json
todoc --root demo queues history --id work_queue:release --limit 20
```

- **Preview и CAS.** Preview возвращает `plan_hash`, `proposed_revision` и готовый `next_actions[0].argv` для применения. `expected_revision` и хеш ловят параллельную правку (`queue.plan_stale`, exit 5). Повтор того же запроса с тем же `request_id` — replay: файл не меняется, ответ `replayed=true` с исходным `change_id`; другой запрос с тем же `request_id` — `queue.request_conflict`.
- **Ошибки этапа.** `failed` с `error{source,code,message,effect_state}` сверяется с `on_error`: совпавшее правило активирует обработчик (ветку исправления), несовпавшее или уже отработавший обработчик — incident `awaiting_user`. Решение — `steps decide` (`route|retry|stop`); повтор неуспешного этапа сохраняет прошлые попытки, при `effect_state: unknown` нужен `effect_resolution`. Возврат к успешной работе — только новыми узлами `repeat_of` через `edit`.
- **Закрытие.** `status --set done|cancelled` требует подтверждения человека (`confirmation{actor,reason}`; без него `queue.confirmation_required`, exit 4), а `done` — ещё и пустых `finish_blockers`: незавершённых обязательных этапов и обязательной непроверенной `conforms_to` (`queue.conformance_unverified`; проверяющего модуля в этой поставке нет). `based_on` — только источник: дрейф виден в `bindings`, но не блокирует. `task_ref` читается насквозь и никогда не меняется очередью.
- **Пауза и отмена.** Отмена сохраняет завершённые попытки; факт по попытке, начатой до отмены, приходит через `steps report` как поздний отчёт.
- **Отказы.** Exit 6 `queue.index_failed` означает: файл и событие истории уже записаны, нужен `index rebuild --apply` (в `next_action`), сам переход не повторяется. Generic `records edit|status|create`, `docs edit`, `revert`, `fix` и `change apply` очередь не меняют (`queue.semantic_write_required`, exit 4) и подсказывают команду `queues`.

Очередь — данные, а не исполнитель: CLI не запускает этапы и обработчики сам, не обещает exactly-once для внешних эффектов. Порядок работы агента — скил `skills/process/queue-builder`.

## Агентные флоу (`todoc flows`)

Агентный флоу (`agent_flow`, JSON по умолчанию в `records/agent_flows/<slug>.json`, но может лежать в любой папке) — граф шагов работы самого агента: узлы `action | question | subflow | terminal`, у узла `props.mode` (`auto | ask-user`), `default_branch`, `skill`, `check`, `flow_id`; у ребра — `when`, `priority`, `hint`. Бизнес-процессы внешних систем остаются в записях `flow`. Движок выдаёт шаг, но не исполняет его; порядок работы агента — скил `skills/process/flow-runner`.

| Команда | Что делает |
|---|---|
| `flows types install` | Ставит пакет типа в существующий датасет (preview, затем `--apply --if-hash`); новый `init` ставит его сам. Изменённый локальный пакет — `flows.bundle_conflict` |
| `flows tree [--within P] [--query Q] [--for-type T] [--include-disabled\|--disabled-only]` | Оглавление флоу: `id`, `title`, `description`, `path`, `nodes`, `for_types` (типы, у которых флоу в поле `flows`). Выключенные (`enabled: false` или путь с `!`) скрыты по умолчанию |
| `flows step [--id F] [--at N] [--save-cursor]` | Один шаг: `node` (с `skill` и `check`), `options` из рёбер, `quiz` для `ask-user` (2–4 варианта, рекомендованный первым), `subflow` (`id`, `start`), `return_to` на терминале вложенного флоу, `stack` и `cursor`. Без `--id` продолжает сохранённый курсор; `--save-cursor` пишет `flow.active` в стейт сессии (`agent_flow:a@sub > agent_flow:b@q1`) |
| `flows clone --from flow:X\|agent_flow:X --to agent_flow:Y [--path P]` | Копия записи как нового `agent_flow` (`actor: agent`, `enabled: true`, без `relations` и `origin`); preview, затем `--apply --if-hash` |

```bash
todoc --root demo flows tree --for-type idea
todoc --root demo flows step --id agent_flow:idea-prep --save-cursor
todoc --root demo flows step --id agent_flow:idea-prep --at q-shape --save-cursor
todoc --root demo flows step --save-cursor                     # продолжить с сохранённого места
todoc --root demo docs flow render --id agent_flow:triz        # витрина с Mermaid
todoc --root demo docs flow render --id agent_flow:triz --write flows/agent/triz.md   # preview, затем --apply --if-hash
```

- **Витрина.** `docs flow render` для агентного флоу добавляет раздел «Шаги» (тип, режим, скил, проверка, вложенный флоу) и таблицу всех развилок с пометкой «[Рекомендуется]»; `--section steps` отдаёт только шаги. `--write` пишет полную шапку (`id`, `title`, `lang`, `created` — сохраняется при пересборке, `updated`, `derived_from`), а витрине агентного флоу — ещё `doc_type: agentflow_doc`, если такой тип есть в датасете; бизнес-витрины остаются `flow_doc`. Подписи Mermaid экранируются, узел `end` переименовывается в `end_`.

- **Привязка к типам.** Поле `flows` в `type.json` (`doc_type`, `entity_type`, `dir_type`) перечисляет флоу типа. `docs read`, `records read` и `types prompt <тип> --op read` добавляют в `guidance` элемент `flows.available` со списком включённых флоу (`id`, `title`, `description`) и `next_actions` `flows step --id …`; несуществующий флоу в поле — ошибка `agent_flow.type_flow_unknown` в `validate`.
- **Проверка графа** в `validate`: ошибки `agent_flow.node_duplicate`, `edge_dangling`, `dead_end`, `no_terminal`, `default_branch_invalid`, `subflow_target`; предупреждения `agent_flow.quiz_options`, `skill_missing`. Коды `agent_flow.quiz_options` и `agent_flow.skill_missing` пока не попадают в справочник диагностик — [bug-gen-code-docs-misses-wrapped-codes](../bugs/archive/bug-gen-code-docs-misses-wrapped-codes.md).
- **Очереди.** Ссылка `kind: agent_flow` в очереди (`procedure`, `based_on`, `conforms_to`, `origin`) разрешается как запись `agent_flow` с проверкой хеша (`resolved | changed | missing`).
- **Отказы:** `flows.not_found`, `flows.node_not_found`, `flows.disabled`, `flows.no_cursor`, `flows.plan_stale` (exit 5), `flows.bundle_conflict`, `project.out_of_scope`.

## Операционный лог вызовов (`todoc trace`)

При запуске через точку входа CLI вызовы с уровнем не ниже `notice` (ошибки, предупреждения, урезанная выдача `truncated`, предпросмотры и мутации) автоматически записываются по одной строке JSONL в `$XDG_STATE_HOME/todoc/logs/<dataset_id>.jsonl` (или `global.jsonl` до открытия датасета) с авторотацией и режимом `fail-open` на read-only файловых системах. В `stdout` логгер никогда не пишет; `--log-stderr` дублирует JSONL-строку в `stderr`. Приоритет настройки уровня (`off|error|warning|notice|all`): `--log-level` → `TODOC_LOG_LEVEL` → `state.json:log.level` → `.todoc/dataset.json:logging` → `notice`. Сквозной идентификатор сессии передаётся через `--session-id` или `TODOC_SESSION_ID`. Путь `--log-file` внутри `DATA_ROOT` отклоняется с кодом `trace.log_inside_data_root`.

```bash
todoc --root demo trace tail --level warning --limit 20
todoc --root demo trace stats --session "$TODOC_SESSION_ID"
todoc --root demo trace clear --preview
todoc --root demo trace clear --apply --if-plan-hash "$plan_hash"
```

[Формы документов](05-formats.md) · [Поиск](07-search-and-read.md) · [Рабочий цикл агента](12-agent-operations.md)

## Перенос и обратный перенос документа

`docs move --from old.md --to notes/new.md` (или `--id ID`) возвращает read-only preview и `plan_hash`; применить можно только с `--apply --if-plan-hash H`. Опции `--keep-id`, `--pin-type`, `--if-hash`, `--verbose`. Проверяется весь DATA_ROOT, а не только поисковая видимость. Первые 20 file-summary ограничены честным `files_truncated`; полный diff доступен явно по `--verbose`.

`revert --change move:ID` показывает отдельный план; его hash нужен для `--apply`. Последующие изменения затронутых файлов или новые битые ссылки при обратном переносе блокируют откат. Старый `revert REV --path P [--expected-hash H]` сохранён.

Точка коммита — одно multi-path событие истории. Exit 6 с `applied=true, committed=true, index_published=false` означает, что данные сохранены, а индекс нужно пересобрать (`index rebuild --apply` с тем же `--root`). `recovery_required=true` перечисляет пути незавершённого rollback. До коммита обрабатываемая ошибка восстанавливает байты. Это не crash-atomic гарантия при отключении питания и не блокировка внешних редакторов.

v1: один Markdown в существующую папку, без case-only rename; error-free baseline; затронутые reference/autolinks и неподтверждённые span, SKILL.md и change-дельты отклоняются. Угловые скобки и обратная косая черта внутри инлайн-кода (`<slug>`) правку ссылок в строке не блокируют; вне кода и внутри самой ссылки — блокируют, как раньше. Старый drift не подтверждается автоматически, вторичный новый stale возвращается отдельно. `related`, `covers`, record source paths и `derived_from` обновляются по семантике, не произвольной заменой текста.

## Документ или запись → папка (`todoc folderize`)

`folderize --path ideas/x.md` (или `--id doc_id|record_id`) — частный случай `docs move` в `ideas/x/x.md`: одна новая папка с именем сущности, сама сущность в её корне и самоописание `ideas/x/.config.json` в том же наборе изменений. Без `--apply` — read-only предпросмотр с `plan_hash`, `config` (объект будущего `.config.json`), `old_id`/`new_id`, `old_type`/`new_type`, `type_pinned`, `rewrites`, `files`, `new_stale`; запись — `--apply --if-hash H`, одно событие `doc.folderize`; откат — `revert --change folderize:ID`: файлы возвращаются побайтно, папка удаляется, только если в ней ничего не осталось (`folder_removed`).

- Описание папки: `title` из `--title` / `title` / `name` / первого H1 / имени файла (до 80 симв., обрезка по слову с `…`), `description` из `--description` / `description` / `summary` / первого абзаца «Суть» / первого абзаца тела (до 500), валидные `lang` и `tags`; `--aliases "a|b"` и `--order N` — только явно. Итог проверяется тем же кодом, что `validate` (`folder.config.*`); явные значения не обрезаются, а отклоняются.
- Ссылки, `covers`, `source_path`, `derived_from` и wikilinks пересчитываются ядром `docs move`; тип, выведенный по правилу пути, закрепляется в front matter (`type_pinned: true`), иначе отказ `folderize.type_changed`. JSON-запись переносится байт в байт (`record_id` прежний, `--keep-id` для неё — `usage.error`).
- Отказы: `folderize.already_folderized`, `folderize.target_exists` (exit 5), `folderize.source_unsupported` (SKILL.md, CSV, JSON без записи), `folderize.source_not_found`, `folderize.source_ambiguous` (документ объявляет id, равный чьему-то `record_id`, — выберите файл через `--path`), `folderize.config_invalid`, `folderize.alias_collision`, `folderize.type_changed`, `folderize.target_ignored` (папка, файл или `.config.json` под `.todocignore`), `folderize.plan_stale`; плюс общие `move.*` ядра и `queue.semantic_write_required`.
- Пустые дочерние папки команда не создаёт: `docs new --path ideas/x/plan/<slug>.md` создаёт их сама. Поиск внутри домена — `--within ideas/x` у `docs search|list|tree` и `records list|query`.

## Дерево по типам (`todoc tree`)

`tree [--within 'a|b' | --lineage-for <папка>] [--dir-type 't1|t2'] [--doc-type …] [--entity-type …] [--format markdown|json|csv] [--tag-in …] [--tag-all …] [--keep-empty] [--max-depth N] [--limit N] [--scope active|archive|all]` — только чтение. Строит дерево только из папок нужного **эффективного** `dir_type` (папка без своего типа наследует тип ближайшего типизированного предка). Папки других типов между ними схлопываются: подходящая папка висит под ближайшим подходящим предком, поле `skipped_dirs` считает пропущенные уровни, `path` всегда настоящий.

- Элементы — документы и JSON-записи, лежащие прямо в подходящих папках. Файлы из схлопнутых папок в выборку не попадают. JSON-файл с записью — один элемент `kind: record` (`id` = `record_id`, плюс `entity_type`). `--doc-type` и `--entity-type` вместе объединяются.
- Папка без подходящих элементов и без непустых детей скрыта; `--keep-empty` показывает каркас папок. Без `--dir-type` подходят все папки: получается физическое дерево без пустых веток.
- `--lineage-for <папка>` — плоская цепочка подходящих предков от корня до папки включительно, каждая со своими элементами.
- `--max-depth` считается по сжатому дереву (корень — 0); срезанные дети видны как `children_truncated`. `--limit` (по умолчанию 200, максимум 1000) ограничивает число строк ответа (папки + элементы); обрезка — `meta.truncated`, `children_truncated` и `items_truncated`.
- Ответ: `data.result.{mode, filters, nodes, total_folders, total_items, returned_folders, returned_items}`; узел `{path, dir_type, title, description, skipped_dirs, items, children}`. `--output table|markdown` печатает текстовое дерево (`tree_outline`) вместо узлов.
- Отказы: `usage.error` (`--within` вместе с `--lineage-for`, `--max-depth` с `--lineage-for`, несколько папок в `--lineage-for`), `usage.path_not_found`, `usage.unknown_value`, `usage.empty_filter`, `usage.scope_conflict` (папка архива без `--scope`), `project.out_of_scope`.
- Отличие от `docs tree`: тот печатает физическое дерево с курсорной пагинацией, `--fields` и `--match`; `todoc tree` — проекция по типам со схлопыванием, записями и цепочкой предков.

## Поиск связанных (`todoc relations search`)

`relations search [--from 'id|путь' | --doc-type … --entity-type … --status … --tag-in … --within … --query …] [--relation-type 'mention|related|covers|…'] [--related-type 'idea|task'] [--detail minimal|brief|full] [--depth N] [--view graph|tree] [--limit N] [--cursor C] [--scope …]` — только чтение: набор документов или записей и всё, что с ними связано, за один вызов. Рёбра: связи записей, упоминания, `related`, `covers`. Отказы: `usage.error` (`--from` вместе с фильтрами набора), `relations.unknown_node`, `usage.unknown_value`, `usage.empty_filter`, `usage.path_not_found`, `usage.scope_conflict`, `project.out_of_scope`. Подробности — в [08. Записи и связи](08-records-and-relations.md).
