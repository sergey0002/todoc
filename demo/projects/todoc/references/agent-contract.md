---
id: doc:note-agent-contract
title: Контракт CLI для агента
doc_type: reference
lang: ru
created: 2026-11-26
updated: 2026-12-17
tags: [references, reference, контракт, агента]
---

# Контракт CLI для агента

## Что агент может считать стабильным

- Форма конверта: `schema_version`, `ok`, `data`, `diagnostics`, `next_actions`, `guidance` (принцип `P15`: стандартный информационный блок для модели во всех форматах `json/table/markdown` — и в успешных, и в ошибочных ответах).
- Коды выхода: 0 успех, 1 операция, 2 использование, 3 валидация, 4 доступ, 5 конфликт, 6 неполнота.
- В stdout при `--output json` — ровно один JSON-текст.
- `next_actions[].argv` — готовые массивы аргументов для следующего шага.
- `guidance` — прогрессивная опора для модели из переключаемого `i18n`-каталога по кодам ситуаций (`code`): при `ok: true` минимален/пуст, а при ошибке валидации/теста выдаёт рекомендацию и ссылки на подробные скилы (`skills`, в т.ч. `--mode guided`) и документы (`docs`).

## Редактирование файлов данных: прямая правка + `todoc sync`

Чтобы не тратить токены на построчные патчи и пересчёт номеров строк, действует единое правило:
1. **Поиск, чтение секций и создание каркасов (`docs new`, `records create`)** выполняются через CLI.
2. **Любые правки содержимого `.md`, `.json`, `.csv`** выполняются **напрямую в файле** штатным инструментом редактирования агента или IDE.
3. **Сразу после прямой правки** запускается короткая команда финализации:
   ```bash
   todoc sync --apply --root demo <path> [<path2> ...]
   ```
   Команда принимает пути как от `DATA_ROOT`, так и от текущей рабочей директории, автоматически бампит `updated:`, пишет дифф в историю, сбрасывает `parse_cache`, обновляет индекс и проверяет валидность (`ok: true`, `diagnostics: []`).
4. **Короткое подтверждение пишущей команды.** Вместо повтора длинной команды с хэшем:
   предпросмотр с `--save-plan /tmp/<имя>.json` (вне датасета), показать пользователю,
   затем `todoc plan apply --plan-file /tmp/<имя>.json` — применится ровно показанное
   или отказ, если данные изменились ([[design-q-review-first-cost]]).
5. **Три жёсткие границы прямой правки:** не редактировать руками поля `created`/`updated` во front matter; не редактировать вручную автособираемые витрины (`"generated": true`, например справочники `references/` и рендеры `docs flow render --write` — `todoc sync` остановит такую правку с ошибкой `docs.derived_edited_directly` и подскажет оригинал в `guidance`); не переносить файлы простым `mv` в обход ссылочного контроля.

## Что считать нестабильным

- `diag_*` идентификаторы: стабильны внутри одного запуска, не между процессами.
- Состав `data` у новых команд: читать через ключи, а не по позиции.

## Старт сессии и раскладка датасета (проекты)

Датасет бывает плоским (`legacy_flat`: разделы прямо в корне, как `demo/`) или в раскладке
`projects/<slug>/` (каждый файл принадлежит проекту, `core` — разделяемый проект).
Первая команда сессии — **`todoc project show --root <ROOT>`**: раскладка, фокус, активные
проекты и источник окна (`flag | env | state | default`). На плоском датасете выдача всех
команд прежняя, `result.groups` отсутствует — остальной раздел можно не читать.

- **Окно чтения.** `todoc project use <slug> [<slug2> ...] --apply` — первый проект становится
  фокусом, `core` подключается сам; `project add|remove|focus` меняют окно точечно (все — preview,
  затем `--apply`). Разово: `--project <slug>`, `--projects "a|b"`, `--all-projects` (только чтение),
  `--no-core`; переменные `TODOC_PROJECT`/`TODOC_PROJECTS` сильнее `state.json`. Путь вне окна →
  `project.out_of_scope` (exit 4) с подсказкой подключить проект.
- **Группировка выдачи.** В раскладке projects ответы списков (`docs search|list`, `records list`, …)
  кроме плоского `result.items` содержат **`result.groups`** = `[{project, total, items}]` в порядке
  фокус → прочие активные → `core`. Отвечая человеку, группируй по `result.groups`; `items` остаётся
  для совместимости.
- **Запись.** Новые файлы (`docs new`, `records create`, `change open`) идут в проект-фокус; без фокуса —
  `project.not_selected`. `record_id` получает префикс проекта (`note:billing-0001`,
  `change:billing-<slug>`). `--all-projects` запись запрещает (`project.all_projects_readonly`).
- **Защита `core`.** Неявно подключённый `core` открыт только для чтения (`project.core_readonly`);
  править его можно, только выбрав явно (`--project core`). Убрать `core` из окна нельзя
  (`project.core_protected`). Конвенция: в `projects/core/` лежат только разделяемые `harness/`,
  `guides/`, `glossary/`, `constitution/` — их видят все проекты; разработка самого движка и любая
  прикладная работа ведутся в отдельном проекте (например, `projects/todoc/`).
- **Короткие ссылки** (`[[name]]`, basename) резолвятся в свой проект → `core` → все; скилы ищутся
  каскадом фокус → прочие активные → `core` (`shadowed_by` показывает перекрытие).
- **Миграция плоского датасета:** `todoc project migrate-flat --root <ROOT> --into <slug>
  [--extract-core]` — превью с картой переносов, переписанными ссылками и `plan_hash`; применение
  только `--apply --if-hash <plan_hash>` (одна транзакция, одно событие истории). С
  `--extract-core` разделяемые разделы уходят в `core`. Конфликт пути → `migration.target_exists` до
  любой записи; после применения — `project use <slug> --apply` и `validate --all`.

## Именование документов: русский заголовок — в метаданных, файл — на английском

Конвенция для любого документа датасета — и markdown, и JSON-записи:

1. **Заголовок — на русском, в стандартном поле метаданных.** Для md это поле
   `title` во front matter, для JSON-записи — поле `title` (обязательное во всех
   схемах сущностей). Отдельное поле `name` для заголовка **не вводится**:
   дублировать `title` — значит создать два источника истины для одного поля.
   Латинское машинное имя в системе уже есть — это слаг/`record_id`/имя файла
   (в формате Agent Skills ту же роль играет поле `name` = имени папки, а
   человекочитаемый текст живёт в `description`).
2. **Имя файла — на английском** (латиница, kebab-case, без кириллицы). Заголовок
   и имя файла независимы: русский заголовок не «переводится» в имя файла.
3. **Механика**: при кириллическом заголовке создавай документ с явным путём —
   `todoc docs new --apply --path <dir>/<english-slug>.md` (слаг из заголовка сейчас
   наследует кириллицу — [[bug-cyrillic-slug-docs-new]]; транслитерация уже реализована для изменений,
   `changes.py` `slugify`). JSON-записи именуются `record_id` латиницей — это
   enforce схемами (`^type:[a-z0-9-]+$`).
4. **Существующие кириллические имена** (4 плана в `plan/`, 6 баг-репортов в
   `bugs/` — 001–006; новые [[bug-linkcheck-command-missing]]+ именуются латинским kebab по конвенции
   ниже) — legacy: работают, но новые документы так не называть; переименование
   — отдельная миграция (ломает ссылки и `source_path` записей, делается скриптом
   с обновлением всех ссылок).

Все стартовые промпты типов (`todoc types prompt <тип> --op create`) несут
раздел «Именование файла» с этой конвенцией.

## Скилы: хранилище, диспетчер, мьют, импорт

Хранилище скилов — `demo/projects/core/harness/skills/` (проект `core`; открытый стандарт Agent Skills: папка со
SKILL.md = скил; опционально `references/` и `scripts/`). Подключение движка
к любому агенту — двумя взаимодополняющими способами: (а) нативно —
диспетчер-скил `todoc` одной папкой: `todoc skills attach --to <каталог скилов
платформы> --root demo`; для платформ с нативной поддержкой скилов больше
ничего не нужно; (б) строкой-правилом ниже в AGENTS.md — для платформ без
нативной поддержки. Витрина целиком в платформы НЕ монтируется — в контексте
платформы ровно один скил `todoc` (~100 токенов L1; описания под-скилов
тратят 0 токенов до выбора).

Правило (императив, с готовым argv):

```markdown
Перед любой нетривиальной задачей выполни:
  todoc skills tree --root demo
Выбери скилл по описанию (раздел = домен). Прочитай тело:
  todoc skills read --root demo --path <путь из дерева>
Действуй по инструкциям SKILL.md; references/ и scripts/ — по ходу.
Подходящего нет — работай без него; чужие скилы не модифицируй.
```

- **Выключенное скрыто по умолчанию:** `docs search|list|tree`, `tree`, `skills tree`, `records list|query`,
  `flows tree` не показывают элементы, выключенные любым признаком: сегмент `!имя` (мьют),
  `"enabled": false` в `.config.json` папки (включая паспорт проекта), глобальная запись
  `disabled` (`kind: skill`, без `role`/`target`) в `.skill-manager/profile.json` vault,
  поле `toggle_field` записи равно `false` (у `agent_flow` — `enabled: false`).
  `--include-disabled` показывает выключенное с `"disabled": true` и `disabled_by`
  (`mute|folder|profile|field`), `--disabled-only` — только его; вместе — `usage.error`;
  `data.meta` несёт `disabled_mode` и `hidden_disabled`. В `skills tree` старый `--all` —
  алиас `--include-disabled` (muted сохраняют `[!]`). Прямое чтение (`docs read`,
  `records read`, `skills read`) не фильтрует, а помечает `disabled`/`disabled_by`.
  Битый профиль даёт предупреждение `skills.profile_invalid` и не ломает выборку.
  В `relations search` выключенные вершины в `nodes[]` помечены `disabled`/`disabled_by`,
  в `relations graph|tree` при наличии выключенных добавлен `disabled_nodes`; рёбра не
  скрываются и не меняются. Содержимое выключенного не меняется.
- **Два хранилища:** `skills/` — основное, `skill/` — legacy. Единого обзора нет:
  выполняй `todoc skills tree --vault skills` и `todoc skills tree --vault skill`
  по отдельности; `--vault all` не поддерживается.
- **Конфиги разделов:** папка (в т.ч. раздел vault) может описать себя файлом
  `.config.json` — русский `title`, `aliases` (через `|`), `description`,
  `order`; конфиг — не документ: вне индекса, поиска и счётчиков. Дерево
  малопонятно — прочитай `.config.json` раздела как обычный файл (отдельной
  команды нет), заголовки уже видны в `todoc skills tree`, `todoc docs tree` и `todoc tree`;
  «куда положить/где искать» — `todoc docs suggest --query "…"`.
- **Чужой скил — «просто закинул папку»:** скопируй папку скила в vault →
  одна команда `todoc validate --root demo --all` (live-скан подхватит сразу;
  целые пакеты — только папки со SKILL.md, обвязка hooks//manifests не
  переносится) — или одной командой:
  `todoc skills import --root demo --src <локальная папка или репо> --into <раздел>`.
  Перед использованием аудируй чужой скил (scripts/ — это код; скил
  `coding/review/security-review` — чеклист аудита).
- **После мьюта/импорта:** `todoc index rebuild --root demo`.

## Очереди работ (`todoc queues`): только семантические переходы

Исключение из правила прямой правки: файл живой очереди (`queues/*.json`, тип `work_queue`) **не правится руками и generic-командами**. `records edit|status|create`, `docs edit`, `fix`, `revert` и `change apply` его отклоняют (`queue.semantic_write_required`, exit 4) и подсказывают команду `queues`. Ручная правка + `sync` технически проходит, но не создаёт попыток и не доказывает подлинность прошлых переходов — используйте её только для явного исправления невалидного снимка по согласию человека.

- **Составление:** скил `skills/process/queue-builder` (`todoc skills read --root demo --path process/queue-builder`). Черновик → `queues create --input-file F` (preview) → разбор `diagnostics` → `--apply --if-hash H` только с согласия человека. Существующий датасет без типа — сначала `queues types install`.
- **Продолжение в новой сессии:** `queues list` → `queues next --id ID`. Пустой `next` объясняет причину в `meta.empty_reason`; детали — `queues read`, `queues steps read --queue ID --id STEP`.
- **Каждый факт — переход с новым `request_id`:** `steps status --set in_progress|waiting|blocked|done|failed|cancelled`, `steps retry`, `steps decide` (route|retry|stop), `steps report` (поздний отчёт после паузы/отмены), `edit` (новые этапы, в т.ч. `repeat_of` для возврата к успешной работе). Повтор того же запроса — replay, а не второй переход.
- **Ошибка этапа:** передавайте `error{source,code,message,effect_state}`; совпавшее правило `on_error` запускает обработчик, иначе incident ждёт решения человека. При `effect_state: unknown` перед повтором нужен `effect_resolution`.
- **Не делать:** закрывать очередь (`status --set done|cancelled`) без явной фразы человека в `confirmation`; выдавать `based_on` за выполненную `conforms_to`; менять отдельную task из очереди (`task_ref` — только чтение).
- **Exit 6 `queue.index_failed`:** переход уже записан; выполните `next_action` (`index rebuild --apply`), а не повтор перехода.

## Баг-репорты: поиск перед записью (анти-дубликат)

Каждый раз, наткнувшись на дефект, агент СНАЧАЛА ищет его в базе и только если
не находит — пишет новый репорт. Канон — шаг 1 create-промпта
(`todoc types prompt bug_report --op create`): два поиска (`--doc-type bug_report`
по симптому и по компоненту, `--limit 10`); тот же дефект — не создавать,
сослаться на `BUG-NNN` и дополнить существующий репорт уточнением с датой;
созданный до проверки дубль — `status: duplicate` со ссылкой на основной
(репорты не удаляются); в новом репорте — строка-след поиска в «Заметки».
Пример связи-не-дубля: [[bug-fm-doc-type-unknown]] (явный doc_type без fm-правила) и [[bug-change-open-note-unknown]]
(change open ставит doc_type note без правила) — один симптом, разные
механизмы и фиксы, перекрёстные ссылки в «Заметках».

## Баг-репорты: автозакрытие и архив

Решение владельца (2026-12-07): исправленный баг закрывается **автоматически**, без
подтверждения пользователя, а любой закрытый репорт хранится в архиве.

1. Фикс сопровождается пробой в реестре `probe_registry()` (`tools/bug_acceptance.py`);
   без пробы гейт `--gate` падает на незакрытом репорте.
2. Проба дала `fixed` (с доказательством) → `tools/bug_acceptance.py --root demo --close-fixed`
   (предпросмотр: что закрыть и что перенести) → `--close-fixed --apply`. Инструмент ставит
   `status: fixed` и строку-основание в «Заметках» (ключ пробы и её доказательство), переносит
   репорт в `bugs/archive/` той же папки проекта, переписывает относительные ссылки, пути-id и
   пути реестра проб, затем `todoc sync --apply`. После — `validate --all` и `tools/linkcheck.py`.
3. `bugs/archive/` — папка типа `archive`: её содержимое скрыто из дефолтных выборок и поиска
   (`--scope active`), видно с `--scope archive|all`, через `docs read --id`, `validate --all`,
   `docs links`. Тот же прогон переносит в архив все терминальные репорты (`fixed | wontfix |
   duplicate`), которые ещё лежат в `bugs/`. Пробы закрытых остаются регрессионными.
4. Поиск дубликата перед созданием и выбор следующего номера — с `--scope all`.
   Рецидив закрытого бага — не новый репорт: вернуть файл в `bugs/` (`docs move`),
   `status: open`, строка «рецидив YYYY-MM-DD» с доказательством.
5. `wontfix` и `duplicate` по-прежнему ставятся решением (пользователя или по найденному
   дублю, со ссылкой на основной) — автоматически закрывается только `fixed` по пробе.

## Неподтверждённое — в заметки (`notes/`, тип `note`)

Решение владельца (2026-12-07): утверждение о продукте или коде, которое агент не может
сейчас доказать кодом или тестом, не попадает ни в `state`, ни в спеки, ни в идеи — оно
становится заметкой в `projects/<slug>/notes/` (одна заметка = одно утверждение).

1. Перед созданием — поиск дубля `docs search --query "<суть>" --within projects/<slug>/notes`
   (и `--scope all`); быстрая проверка (`docs read`, `rg`, тест) — вместо заметки.
2. Создание: `docs new --doc-type note --path projects/<slug>/notes/<slug>.md --attributes-file note.json`
   с `claim`, `source`, `verify_by` (без них — `document.schema_violation`); статус `open`.
3. Закрытие: поле `evidence` (или `promoted_to`) и раздел «Итог» прямой правкой → `docs status
   --set verified|refuted|promoted --basis "…"` → факт в `state` / исправленный источник / новая
   идея с `derived_from` на заметку → заметка в `archive/`. Заметку не удаляют.
4. Открытую заметку не цитируют как факт. Канон — промпты типа (`todoc types prompt note --op create|edit`).

## Операционное логирование вызовов (`todoc trace`)

Все вызовы штатного CLI сопровождаются операционной телеметрией строго **вне `DATA_ROOT`** (`$XDG_STATE_HOME/todoc/logs/<dataset_id>.jsonl`, либо `global.jsonl` до открытия корня) с авторотацией и режимом `fail-open` на read-only окружениях:

- **Приоритет уровня** (`off | error | warning | notice | all`): `--log-level` → `TODOC_LOG_LEVEL` → `state.json:log.level` (`todoc state set log.level all --apply`) → `.todoc/dataset.json:logging` → дефолт `notice` (пишутся сбои, предупреждения, урезанная выдача `truncated`, предпросмотры и мутации).
- **Корреляция сессии и вывод:** задайте `export TODOC_SESSION_ID=<id>` (или `--session-id <id>`), чтобы связать серию вызовов агента. В `stdout` логгер не пишет никогда; `--log-stderr` (или `TODOC_LOG_STDERR=1`) дублирует JSONL-строку в `stderr`. Передача `--log-file` внутри `DATA_ROOT` запрещена (`trace.log_inside_data_root`).
- **Анализ и очистка:** `todoc trace tail --root demo [--level warning] [--session ID] [--since D] [--until D]`, `todoc trace stats --root demo [--session ID]` и review-first очистка `todoc trace clear --root demo --preview` → `--apply --if-plan-hash <hash>`.

## Аудит плана (`plan audit`)

- Перед подготовкой плана к реализации — один read-only вызов `todoc plan audit --root demo --id <план> --scope all` (если план уже есть): он отдаёт связанные планы/идеи/задачи по фазам и ролям, участки для чтения, `collisions.open|done` с открытыми и реализованными планами, `business.by_group|history`, `unresolved` и `stale`. При наличии `collisions.done` спросите о пересечении файлов; сам план по `plan audit` не правится.

## Отчёт по планам и идеям (`plan report`)

- «Что по планам», прогресс и следующий шаг — одна команда: `todoc plan report --root demo --all-projects --output markdown` (машиночитаемо — `--output json`). Группы по проектам, `updated`, `steps_done/steps_total`, `progress_percent` и `next_step` уже внутри; не читай тела планов циклами и не считай чекбоксы скриптом. Покрытие, волновые карточки и коллизии — `plan portfolio`; рецепт — скил `process/todoc-backlog`.

## Поиск связанных документов (`relations search`)

- «Что связано с этими документами» — один вызов `todoc relations search` (набор по `--from` или фильтрам), а не `docs list` плюс `relations graph` на каждый документ. Учитываются связи записей, упоминания, `related` и `covers`.
- Неразрешённые ссылки `related`/`covers` приходят в `unresolved` с кандидатами — это повод поправить ссылку, а не ошибка команды.

## Агентные флоу (`todoc flows`)

- Многошаговый процесс самого агента (ТРИЗ, подготовка идеи, ресёрч) — запись `agent_flow`; проходите его по одному шагу, не загружая граф и все скилы разом. Протокол — скил `skills/process/flow-runner` (`todoc skills read --root demo --path process/flow-runner/SKILL.md`).
- Выбор: `todoc flows tree --root demo [--for-type <тип>]`; при чтении документа или записи `guidance` с кодом `flows.available` называет флоу его типа — предложите пользователю, но не запускайте без его согласия.
- Шаг: `todoc flows step --root demo --id agent_flow:<slug> --save-cursor`, дальше `--at <вариант>`; без `--id` — продолжение с сохранённого курсора `flow.active`. На `auto` решайте сами, на `ask-user` задавайте квиз из `quiz.options` с пометкой «[Рекомендуется]»; `check` терминала не пропускается.
- Сквозной флоу разработки `agent_flow:dev-lifecycle` (у типа `idea`) ведёт фичу от идеи до закрытия через подфлоу `agent_flow:plan-audit` и `agent_flow:task-exec` (у типов `plan` и `task`). Задачи плана живут в папке плана (`todoc records create … --path <папка плана>/tasks/<задача>.json`); внутри цикла задача получает только `stage: verified`, а `done` задачам, плану и идее ставится один раз после фразы пользователя.
- Бизнес-процесс внешней системы остаётся записью `flow`; свой агентный флоу на его основе — `todoc flows clone` (preview → `--apply --if-hash`).

## Документация кода

Документация кода todoc живёт в проекте `todoc` и делится на факты и прозу:

- **Факты** пишет только генератор `tools/gen_code_docs.py`: объект `facts` записей
  `cli_command`, `diagnostic_code`, `code_module`, `config_option`, `test_suite` и витрины
  `references/cli/*.md`, `references/diagnostics.md` (`generated: true`). Руками их не правят.
- **Проза** — человеческие поля записей (`purpose`, `cause`/`fix`, `responsibility`,
  `invariants`, `gotchas`) и документы: `module_doc` в `code/<слой>/<модуль>.md`, `spec_doc`,
  `architecture/arc42.md`, ADR в `adr/`, рецепты и учебники в `user/`. Документ зависит от
  фактов через `derived_from` с якорем на фрагмент (`…/code_modules/<slug>.json#/facts@sha256:…`).
- **После любого изменения `src/`** — скил `docs/code-docs-maintainer`
  (`todoc skills read --root demo --project todoc --path docs/code-docs-maintainer/SKILL.md`)
  или пошагово флоу `agent_flow:todoc-doc-sync` (подфлоу `dev-lifecycle` перед закрытием):
  `gen_code_docs.py all` → `coverage --project todoc` → `todoc stale --project todoc` → правка
  прозы и `stale --reanchor` либо `stale --ack --reason` → `counters` → гейты.
- **Гейт перед коммитом:** `gen_code_docs.py all --check` и `counters --check` — exit 0;
  `todoc stale --root demo --project todoc` = 0; `validate --root demo --all` = 0; linkcheck 0.
- Новый код ошибки сразу получает `cause`/`fix` в записи и подсказку в
  `src/todoc/data/guidance/ru.json`; новый модуль — `responsibility` и `module_doc`.
- Витрины флоу (`docs flow render`) видят только окно проектов; флагов окна у команды нет
  ([[bug-scope-flags-inconsistent]]) — запускайте её с `TODOC_PROJECT=todoc`.

- **Веб-панель** (`packages/panel/`) — человеческая витрина датасета: агентам
  продолжать работать CLI (`tools/todoc`); панель — локальный клиент CLI
  (localhost-only), не API для агентов, внешних контрактов не вводит.

## Скрипты на Python SDK (`todoc.sdk`)

Многошаговую задачу (пачка записей, сбор по нескольким выборкам) агент может решить одним
скриптом вместо цепочки команд — решение [adr-python-sdk-plane](../adr/adr-python-sdk-plane.md). Правила:

- **Сессия.** `from todoc.sdk import open_session`; `open_session(root, mode="readonly")` для
  чтения — такая сессия не пишет ни байта, любая запись — `TodocSDKError` с кодом
  `session.readonly`. Писать — только `mode="readwrite"`.
- **Чтение — плоскими методами:** `docs_list`, `docs_search`, `docs_get`, `records_query`,
  `records_get`, `relations_list`, `staleness_list`, `staleness_inspect`, `types_list`,
  `resolve`. Списки — `Page` (`items`, `total`, `truncated`, `next_cursor`); `truncated` —
  сигнал дочитать, а не «всё». Сбор всех страниц — `docs_collect_all(query, max_items=500)`.
- **Запись — только планом:** `plan = ds.batch_plan().create_document(…).create_record(…).build()`,
  показать `plan.digest` и операции, затем `ds.apply_plan(plan, expected_digest=plan.digest,
  idempotency_key="<устойчивый ключ задачи>")`. Применение идёт под `.todoc/write.lock`, CAS
  проверяется для каждого файла, сбой посреди пачки откатывает уже записанное.
- **Повторный прогон скрипта** с тем же `idempotency_key` не пишет второй раз — возвращает итог
  прошлого применения.
- **Поддержаны только операции создания.** Правка, перенос, статусы — через CLI; другая
  операция в плане — `plan.unsupported_op`.
- **Ошибки** — `TodocSDKError` с `code`, `exit_code` (как у CLI), `path` и `fix_hint`; при
  `plan.digest_mismatch` — пересобрать план и показать заново.
- **Деструктивное и инфраструктурное** (`revert`, `change apply`, `history gc`, `init`) в SDK нет —
  только CLI с предпросмотром.

## Связи

- [Гайд: CLI для агентов](../../core/guides/cli-for-agents.md).
- [Гайд: MCP для агентов](../../core/guides/mcp-for-agents.md).

## Перенос документов

Перенос/переименование Markdown выполняй через `todoc docs move --root demo --from old.md --to references/new.md`: preview → `--apply --if-hash H`. Ручной rename + sync не переписывает связи. Сам move финализирует свои файлы; дополнительный sync не нужен. Обратный ход: `todoc revert --root demo --change move:ID`, затем `--apply --if-hash H` из этого preview. Последующие чужие правки не затираются. Exit 6 требует прочитать `committed`/`recovery_required`: committed=true означает сохранённые данные и необходимость восстановления индекса, а не разрешение повторить перенос. Скоуп v1 и отказ на недоказуемых span — в справке CLI.

Развернуть документ или запись в одноимённую папку (чтобы класть рядом план, исследования, задачи) — `todoc folderize --root demo --path ideas/x.md`: preview → `--apply --if-hash H`. Команда сама пишет `ideas/x/.config.json` с заголовком и описанием и пересчитывает ссылки; руками папку не создавать и файл не переносить. Обратный ход — `todoc revert --root demo --change folderize:ID` (папка удаляется, только если пуста). `new_stale` в preview — планы, чьи опоры изменятся от правки ссылок: их re-anchor/ack решает человек.
