---
id: "doc:projects/todoc/archive/plan/overview-tags-reanchor.md"
title: "План: обзор статусов, каталог тегов, перепривязка якорей и приёмка плана очереди (bug-no-plans-ideas-implementation-overview, bug-routing-docs-gap, bug-no-tag-listing-or-record-filter, bug-derived-from-drift-reanchoring, bug-queue-error-policy, bug-queue-state-and-branches, bug-queue-preview-replay, bug-queue-install-and-generic-bypass, bug-queue-history-and-commit-contract)"
doc_type: plan
lang: ru
created: 2026-11-30
updated: 2026-12-09
status: done
status_basis: "Подтверждено пользователем до введения поля status_basis (2026-12-03); основание — в истории PR и сессий"
tags: [plan, tags, status, overview, staleness, cli, backlog]
covers: ["doc:projects/todoc/archive/ideas/unified-tags-and-tag-graph.md"]
derived_from: ["projects/todoc/archive/ideas/unified-tags-and-tag-graph.md#section:Предложение@sha256:e41b22d714c9d288568b390a068dfab78627e7805ccb099421a0166c3c2812b9"]
related: ["[[agent-flow-queue-implementation]]", "[[bug-no-plans-ideas-implementation-overview]]", "[[bug-routing-docs-gap]]", "[[bug-no-tag-listing-or-record-filter]]", "[[bug-derived-from-drift-reanchoring]]", "[[unified-tags-and-tag-graph]]", "[[open-bug-backlog-closure]]", "[[bmad-wave-planning-skills]]", "[[wave-planning-cli-helpers]]"]
---

# План: обзор статусов, каталог тегов, перепривязка якорей и приёмка плана очереди (bug-no-plans-ideas-implementation-overview, bug-routing-docs-gap, bug-no-tag-listing-or-record-filter, bug-derived-from-drift-reanchoring, bug-queue-error-policy, bug-queue-state-and-branches, bug-queue-preview-replay, bug-queue-install-and-generic-bypass, bug-queue-history-and-commit-contract) — план реализации

> **Исполнителю (агенту):** план самодостаточен — читай его, а не историю сессии.
> Работай по задачам сверху вниз; шаги отмечаются чекбоксами (`- [ ]`) в том же
> коммите, который делает шаг. Начинай всегда с первого неотмеченного.

> **Сводный план (2026-11-30).** Собран по просьбе пользователя «свести в один
> план» четыре открытых репорта одного класса — агенту дорого ответить на вопрос
> «что есть / что не сделано / что изменилось»:
> [bug-no-plans-ideas-implementation-overview](../../bugs/archive/bug-no-plans-ideas-implementation-overview.md) (обзор планов и идей),
> [bug-routing-docs-gap](../../bugs/archive/bug-routing-docs-gap.md) (маршрут к обзору в инструкциях),
> [bug-no-tag-listing-or-record-filter](../../bugs/archive/bug-no-tag-listing-or-record-filter.md) (каталог тегов),
> [bug-derived-from-drift-reanchoring](../../bugs/archive/bug-derived-from-drift-reanchoring.md) (перепривязка `derived_from`).
> До этого плана владельцы были разнесены: [план закрытия бэклога](open-bug-backlog-closure.md)
> (блоки B1, B3, B4) принимал работу, а реализацию `plan portfolio` и `stale reanchor`
> отдавал [BMAD-плану](bmad-wave-planning-skills.md) (Задачи 2 и 3), где они не начаты.
> Теперь владелец этих частей — этот план (решение D1); в двух планах-источниках
> оставлены отсылки сюда.
>
> **Дополнение (2026-11-30): [[bug-queue-error-policy]], [[bug-queue-state-and-branches]], [[bug-queue-preview-replay]], [[bug-queue-install-and-generic-bypass]], [[bug-queue-history-and-commit-contract]].** По просьбе пользователя сюда же
> добавлена фаза D. Эти пять репортов — дефекты текста [план очереди](agent-flow-queue-implementation.md); текст исправлен
> аудитом 2026-11-28, а репорты открыты до регрессионных тестов задач T2–T9 того
> плана (исполнены T1–T4). Реализация остаётся в плане очереди — он активен и
> исполняется (правило `todoc-plan`: не заводить параллельный backlog). Фаза D —
> трассировка «репорт → задача → тест», приёмочные пробы и закрытие (решение D12).

> **Коротко для занятого человека:**
> - **Суть простыми словами:** агент одной командой видит, какие планы и идеи
>   открыты, отложены или сделаны; видит все теги базы и ставит их без ручной
>   правки файлов; после правки документа одной командой обновляет «отпечатки»
>   в зависимых планах.
> - **Зачем сейчас:** эпизоды в репортах стоили 9–120 тыс. токенов на вопрос,
>   который решается одним вызовом; три репорта открыты с 26–28 ноября.
> - **Что получим:** `plan portfolio`, `docs list --status-not`, статусы у
>   `after_plan`, `tags list` / `tags set`, теговый фильтр `docs tree`,
>   `stale --anchor` / `--reanchor`, проверяемые примеры в `AGENTS.md` и скилах.
> - **Чего ТОЧНО НЕ делаем:** граф тегов (`has_tag`, `tag:<name>`), подбор тегов
>   за порогом 200, волновой линт BMAD, `plan bind`, Windows-блок.

**Цель:** закрыть [[bug-no-plans-ideas-implementation-overview]], [[bug-routing-docs-gap]], [[bug-no-tag-listing-or-record-filter]] и [[bug-derived-from-drift-reanchoring]] штатными командами CLI —
обзор статусов по нескольким типам, каталог и запись тегов, перепривязка якорей —
и маршрутом к ним в `AGENTS.md` и скилах, проверенным исполнением примеров.
**Спека:** [идея: сквозная система тегов](../ideas/unified-tags-and-tag-graph.md)
(`doc:ideas/unified-tags-and-tag-graph.md`, фазы 2–3), четыре репорта выше,
[BMAD-план](bmad-wave-planning-skills.md) §4.4 п. 1–2 (исходный контракт
`stale` и `plan portfolio`), [план закрытия бэклога](open-bug-backlog-closure.md)
§3.2, §3.6, §3.8, B1, B3, B4 (критерии приёмки).
**Стек:** Python 3.11, `click`, стандартная библиотека; без новых runtime-зависимостей;
`pytest` + `coverage` (100 % branch по `src/todoc`).

## 1. Критерии успеха

1. **Обзор за один вызов ([[bug-no-plans-ideas-implementation-overview]]).** `todoc plan portfolio --root demo` возвращает
   все документы типов `plan|idea|after_plan` с `doc_type`, `status` и сравнимой
   фазой `phase` (`open|deferred|done|dropped|unknown`) плюс раздел `coverage`
   (идеи без плана, `planned` без открытого плана, сделанные планы с открытыми
   идеями, двойные назначения, битые `covers`). Команда не пишет в исходники и в
   history. Ответ на демо — не больше 16 КБ JSON (замер записать в §8).
2. **Отрицательный фильтр ([[bug-no-plans-ideas-implementation-overview]]).** `docs list --doc-type 'plan|idea|after_plan'
   --status-not 'done|superseded|rejected'` отбирает всё незакрытое за один вызов;
   неизвестное значение даёт `docs.unknown_status`, сочетание с `--status` или
   `--status-missing` даёт `usage.error` (exit 2); фильтр применяется до лимита и курсора.
3. **У `after_plan` есть статус ([[bug-no-plans-ideas-implementation-overview]]).** Тип объявляет `allowed_statuses` и
   `status_phases`; шесть документов демо получили статус по проверке каждого,
   а не массовой заменой; `validate --all` = 0.
4. **Каталог тегов ([[bug-no-tag-listing-or-record-filter]]).** `todoc tags list --root demo` отдаёт словарь тегов:
   `tag`, `count`, `docs`, `records`, `folders`, `mirrors`; JSON-зеркало и его
   md-исходник считаются одной сущностью; до 200 тегов — полный список без усечения.
5. **Запись тегов ([[bug-no-tag-listing-or-record-filter]]).** `todoc tags set --id <doc:…|record_id|folder:…>
   --tags 'a|b' --mode replace|add|remove` — preview по умолчанию, `--apply`,
   `--if-hash`; пишет front matter, JSON-запись или `.config.json` папки через
   существующие писатели (history, бамп `updated`); зеркало отклоняется с
   подсказкой на исходник; неверный тег отклоняется до записи.
6. **Теговый фильтр дерева ([[bug-no-tag-listing-or-record-filter]]).** `docs tree --tag-in/--tag-all` оставляет
   совпавшие документы и их родительские папки; фильтр до пагинации.
7. **Перепривязка без внешнего sha256 ([[bug-derived-from-drift-reanchoring]]).** `stale --anchor <путь|doc-id>
   [--section H]` выдаёт готовый якорь; `stale --reanchor <владелец>` (preview →
   `--apply`) переписывает только дрейфнувшие якоря `derived_from`, сохраняя
   тело, остальные якоря и окончания строк; после apply `stale --path <владелец>` = 0.
   `docs status --apply` и `docs edit --apply` перечисляют дрейфнувших владельцев
   в `next_actions`.
8. **Маршрут проверен исполнением ([[bug-routing-docs-gap]]).** Тест извлекает примеры команд из
   `AGENTS.md`, диспетчера и скилов `todoc-backlog` / `todoc-docs`, исполняет
   read-only примеры на копии демо: все дают exit 0 и не используют устаревшие
   флаги (`--type` у `docs list/search/new`).
9. **Гейты:** полный `pytest`, покрытие 100 % branch, `validate --root demo --all` = 0,
   `tools/linkcheck.py` = 0, `tools/render_cli_reference.py --check` = 0,
   `tools/bug_acceptance.py` показывает `fixed` для [[bug-no-tag-listing-or-record-filter]], [[bug-routing-docs-gap]], [[bug-no-plans-ideas-implementation-overview]], [[bug-derived-from-drift-reanchoring]].
10. Статусы репортов меняются только после явного подтверждения пользователя;
    до этого — заметка с доказательствами.
11. **Очередь ([[bug-queue-error-policy]], [[bug-queue-state-and-branches]], [[bug-queue-preview-replay]], [[bug-queue-install-and-generic-bypass]], [[bug-queue-history-and-commit-contract]]).** `tools/bug_acceptance.py` содержит пробы пяти
    репортов: каждая запускает перечисленные в D12 тесты по node id и даёт `fixed`,
    только когда все существуют и проходят; иначе `open` со списком недостающих.
    Таблица D12 совпадает с задачами плана очереди.

## 2. Вне скоупа

- **Граф тегов** — виртуальные узлы `tag:<name>`, рёбра `has_tag`, `tags related`,
  IDF-ранжирование (фаза 1 идеи) — отдельный план; идея после этого плана
  остаётся незакрытой.
- **Подбор тегов за порогом 200** (`tags suggest`, фаза 4 идеи) — порог только
  фиксируется как лимит по умолчанию `tags list`.
- **Наследование тегов папки** детьми при `--tag-in` (открытый вопрос идеи) —
  в v1 фильтр смотрит только собственные теги объекта (решение D8).
- `--tag-in` в `skills tree` (владелец — [план скил-менеджера](../../../skill-manager/archive/plan/skill-manager.md))
  и в `context`; оператор `$contains` в QuerySpec (`$in` не меняет семантику,
  `records list --tag-in` уже есть).
- Миграция `labels` → `tags` у `task`: в демо 0 записей с `labels`.
- Из BMAD-плана остаются у BMAD: тип `roadmap`, `wave_cards_lint`,
  `file_collisions`, `ready_waves` (дополнительные ключи `plan portfolio`
  поверх контракта D5), `plan bind`, мульти-`--id` в `docs status`,
  `stale --git-range`, секционные операции `docs edit`, 6 скилов `process/bmad`.
- Автоматическая смена статусов по результатам `plan portfolio` — команда только
  показывает расхождения; переходы делает скил `todoc-transitions`.
- Windows/WSL ([[bug-no-runtime-contract-for-windows-wsl-harness]], [[bug-unicode-encode-error-windows-stdout]], [[bug-windows-path-separator-test-failure]], [[bug-cli-returns-windows-paths-with-backslash]], [[bug-history-revert-line-endings-windows]], [[bug-history-tests-windows-chmod-line-endings]]) — отложено пользователем.
- Реализация очереди (T5–T12) и правка её спецификации — владелец план очереди;
  фаза D только отслеживает и принимает.

## 3. Глобальные ограничения

1. Без новых runtime-зависимостей; новые модули — в `src/todoc/application/`,
   обработчики в `src/todoc/cli.py` — тонкие (урок [[bug-skills-handlers-not-extracted-from-cli]]: логика не в `cli.py`).
2. Изменение контракта только аддитивное: новые команды, флаги и ключи; прежние
   ответы без новых флагов байт-в-байт те же. Новый ключ в ответе существующей
   команды добавляется только когда он непуст, чтобы не ломать тесты точного
   сравнения.
3. Запись — review-first: preview по умолчанию, `--apply`, `--if-hash` с
   `write.hash_mismatch`; только через существующие писатели
   (`plan_metadata_patch` / `execute_metadata_patch`, `apply_write_plan`,
   `_write_whole`) — history и бамп `updated` идут из них.
4. Чтение не пишет в исходники и history (`plan portfolio`, `tags list`,
   `stale --anchor`, `docs tree`).
5. Каждый новый код ситуации — запись в `src/todoc/data/guidance/ru.json`
   (`hint` + `docs`); `next_actions` — исполнимые `argv`.
6. Теги нормализуются `strip()` + `casefold()`; правила формата — те же, что у
   валидатора (`src/todoc/application/validator.py:459`: 0–8 тегов, строка 2–32,
   kebab, кириллица допустима) — одна функция для валидатора и `tags set`.
7. Гейты локальные, до коммита (CI в репозитории нет — `AGENTS.md`, правило 6).
8. Файлы датасета правятся напрямую с `todoc sync --root demo <путь>`; новые
   документы — `docs new`; `created`/`updated` руками не трогать.

## 4. Архитектура и файловая карта

### 4.1 Текущее состояние (снимок 2026-11-30, `master` `9674fa0`)

| Область | Есть | Нет |
|---|---|---|
| `docs list` | `--doc-type 'a\|b'`, `--status 'a\|b'`, `--status-missing`, `--tag`/`--tag-in`/`--tag-all` (регистр не важен), `--origin` | отрицания статуса; на `--status '!done'` — `docs.unknown_status` |
| `docs search` | `--tag*` без `--query` работает | — |
| `records list` | `--tag-in`/`--tag-all` | — |
| `docs tree` | `--within`, `--dir-type`, `--depth`, `--match` | теговых фильтров |
| теги | `todoc tag` — метка ревизии истории (не таксономия) | группы `tags`: словаря и записи |
| `plan` | группа с одной командой `plan apply` (BatchPlan) | `plan portfolio` |
| статусы типов | `plan`: `active\|in_progress\|done\|superseded`; `idea`: `captured\|planned\|in_progress\|done\|rejected\|superseded` | `after_plan` без `allowed_statuses`, у 6 документов `status: null`; сравнимой фазы нет |
| дескрипторы | неизвестный ключ → `config.unknown_field` (`src/todoc/typing_system/descriptors.py:113`) | ключа фаз статусов |
| `stale` | отчёт; `evidence` с ожидаемым и фактическим хешем (`staleness.py:217`); `--ack` | выдачи якоря, перепривязки |
| `docs status` | один `--id`, точечная замена строки, history | подсказки о зависимых якорях |
| маршрут | `AGENTS.md:197` и скил `todoc-backlog` учат `docs list --type …` | `--type` устарел (`DeprecationWarning`, «use --doc-type»); примеры не исполняются тестом |

Данные демо: 492 документа, у 389 есть `tags`; теги папок лежат только в
`.config.json` (3 папки: `archive`, `plan`, `state`) и не попадают в секцию
`folders` индекса; 114 JSON-записей с тегами — все в `records/documents/`
и у всех есть `source_path` (зеркала md-документов). Планы ссылаются на идеи
полем `covers` (6 планов). У `bug-069` во front matter два ключа `tags:` —
дефект данных, проверить при Задаче 5 (риск R4).
`todoc stale --root demo` = 2 уже на `master` — живые примеры [[bug-derived-from-drift-reanchoring]]:
`plan/interop-exports-dmn-asl-rasa.md` ← `ideas/interop-exports.md` и
`plan/metadata-overview-and-harness-efficiency.md` ← `bugs/bug-no-type-overview-query.md`.

### 4.2 Решения

- **D1. Владение.** Этот план реализует: B1, B3, B4 [плана закрытия бэклога](open-bug-backlog-closure.md);
  из [BMAD-плана](bmad-wave-planning-skills.md) — `stale --anchor/--reanchor`
  (часть Задачи 2) и ядро `plan portfolio` (часть Задачи 3). Остальное остаётся
  у BMAD (§2). BMAD расширяет ответ `plan portfolio` дополнительными ключами, не
  меняя ключей D5.
- **D2. Фазы статусов.** Новый необязательный ключ дескриптора `status_phases`:
  объект «статус → фаза», фазы — `open`, `deferred`, `done`, `dropped`. Ключи —
  подмножество `allowed_statuses`; без `allowed_statuses` ключ запрещён
  (`config.invalid_schema`). Статус без отображения и отсутствующий статус дают
  фазу `unknown` (не «не реализовано»).

  | Тип | open | deferred | done | dropped |
  |---|---|---|---|---|
  | `plan` | `active`, `in_progress` | — | `done` | `superseded` |
  | `idea` | `captured`, `planned`, `in_progress` | — | `done` | `rejected`, `superseded` |
  | `after_plan` | `active`, `in_progress` | `deferred` | `done` | `superseded` |

- **D3. Статусы `after_plan`.** `allowed_statuses: deferred|active|in_progress|done|superseded`;
  шаблон получает `status: deferred` (тип описывает пост-MVP направление «почему
  НЕ сейчас»). Шесть документов демо мигрируются по одному: для каждого — поиск
  реализации в `src/` и `docs/state/` и запись доказательства в §8; по умолчанию
  `deferred`, иное — только с доказательством.
- **D4. `--status-not`.** Таблица семантики `docs list`:

  | Флаги | Отбор |
  |---|---|
  | `--status 'a\|b'` | `status ∈ {a, b}` (как сейчас) |
  | `--status-missing` | статуса нет (как сейчас; вместе с `--status` — ИЛИ) |
  | `--status-not 'a\|b'` | `status ∉ {a, b}`; документы без статуса **входят** |
  | `--status-not` + `--status` или `--status-missing` | `usage.error`, exit 2 |

  Значения проверяются тем же множеством, что `--status` (`docs.unknown_status`);
  `status_not` входит в ключ выборки курсора.
- **D5. Контракт `plan portfolio`.** Чтение индекса как у `docs list`; флаги
  `--doc-type` (по умолчанию `plan|idea|after_plan`), `--phase 'open|…'`
  (фильтр только `items`; `coverage` считается по всему набору), `--fields`,
  `--limit` (200) / `--cursor` для `items`. Форма ответа (`data.result`; числа
  ниже — пример формы, не замер):

  ```json
  {
    "types": ["plan", "idea", "after_plan"],
    "counts": {"total": 3, "by_phase": {"open": 2, "deferred": 0, "done": 1, "dropped": 0, "unknown": 0}},
    "items": [
      {"id": "doc:plan/a.md", "path": "plan/a.md", "title": "…", "doc_type": "plan",
       "status": "active", "phase": "open", "covers": ["doc:ideas/x.md"]},
      {"id": "doc:ideas/x.md", "path": "ideas/x.md", "title": "…", "doc_type": "idea",
       "status": "planned", "phase": "open", "covered_by": ["doc:plan/a.md"]}
    ],
    "coverage": {
      "orphan_ideas": ["doc:ideas/z.md"],
      "planned_without_plan": ["doc:ideas/w.md"],
      "done_plan_open_ideas": [{"plan": "doc:plan/b.md", "ideas": ["doc:ideas/y.md"]}],
      "duplicate_assignments": [{"idea": "doc:ideas/x.md", "plans": ["doc:plan/a.md", "doc:plan/c.md"]}],
      "dangling_covers": [{"plan": "doc:plan/d.md", "target": "doc:ideas/missing.md"}]
    }
  }
  ```

  Определения: `orphan_ideas` — идеи в фазе `open`, которых не покрывает ни один
  план вне фазы `dropped`; `planned_without_plan` — идеи со статусом `planned`
  без покрытия планом в фазе `open`; `done_plan_open_ideas` — планы в фазе `done`,
  чьи идеи ещё в фазе `open`; `duplicate_assignments` — идея в `covers` двух и
  более планов в фазе `open`; `dangling_covers` — цель `covers`, которой нет среди
  документов. Связь — только поле `covers` (явная); `derived_from` не трактуется
  как покрытие. Статус без отображения → предупреждение `portfolio.unmapped_status`.
  Непустой `coverage` → `next_actions`: чтение скила `process/todoc-transitions`.
- **D6. Семантика каталога тегов.** Единица счёта — сущность: md/иной документ,
  JSON-запись, папка с `.config.json`. Документ индекса, чей путь совпадает с
  путём записи, считается записью (не дважды). Запись с `source_path`, который
  указывает на существующий документ, — **зеркало**: идёт в столбец `mirrors`
  и не входит в `count`. `count = docs + records + folders`. Сортировка —
  `count` по убыванию, затем `tag`; `--sort tag` — по алфавиту. Флаги: `--kind
  'document|record|folder'`, `--within`, `--match <подстрока>` (casefold),
  `--limit` (по умолчанию 200 = порог идеи, максимум 1000), `--cursor`.
- **D7. Цели `tags set`.** `doc:<путь>` → front matter (`plan_metadata_patch`,
  операция `set` поля `tags`); `record_id` → JSON-запись (тот же писатель,
  `record=True`); `folder:<путь>` → `.config.json` (чтение JSON, замена `tags`,
  проверка разбором `folder_config`, запись через `WritePlan` + `apply_write_plan`).
  Зеркало → `tags.mirror_record` с `next_actions` на `tags set --id <исходник>`.
  Цель не найдена → `tags.target_not_found`. Итоговый набор: нормализация,
  удаление дублей с сохранением порядка, проверка правилами валидатора →
  `tags.invalid` до записи. Теги, которых нет в каталоге, перечисляются в
  `new_tags` (подсказка `tags.new_tag`: «проверь `tags list`, не плоди синонимы»).
- **D8. Теговый фильтр `docs tree`.** Фильтр документов до построения дерева и
  пагинации; папка остаётся, если под ней есть совпавший документ; собственные
  теги папки и наследование не учитываются в v1.
- **D9. Интерфейс перепривязки — флаги команды `stale`.** `stale` — команда, а
  не группа; превращение в группу ломает `todoc stale --root …`. Поэтому
  выбрана форма из детальной сигнатуры BMAD Задачи 2 (флаги), а не подкоманды
  из BMAD §4.4: `--anchor TARGET` (повторяемый, `[--section H]`, только чтение) и
  `--reanchor OWNER [--only DEP_PATH]` (preview / `--apply` / `--if-hash`).
  `--ack`, `--anchor`, `--reanchor` взаимоисключающие (`usage.error`). Владелец —
  только md (JSON → `staleness.reanchor_unsupported`, как у `--ack`).
  Переписываются только дрейфнувшие и разрешимые якоря; неразрешимые
  перечисляются в `unresolved` и не трогаются. Замена — точная подстрока
  старого якоря внутри блока front matter (ровно одно вхождение, иначе
  `staleness.reanchor_ambiguous`); тело и окончания строк сохраняются байт-в-байт;
  `updated` бампается; history с основанием `stale --reanchor`. Поля `stale_ack_*`
  не трогаются. Нечего переписывать → `ok: true`, `changes: []` и подсказка
  `staleness.nothing_to_reanchor`.
- **D10. Подсказки после записи.** После `docs status --apply` и `docs edit --apply`
  (обе ветки — строки и метаданные) движок находит владельцев, чьи якоря
  указывают на изменённый путь и теперь дрейфуют; результат получает ключ
  `dependents_drifted` (только если непуст), `next_actions` — до 5 команд
  `stale --reanchor <владелец>` в порядке пути.
- **D12. Трассировка [[bug-queue-error-policy]], [[bug-queue-state-and-branches]], [[bug-queue-preview-replay]], [[bug-queue-install-and-generic-bypass]], [[bug-queue-history-and-commit-contract]].** Репорт закрывается, когда все его тесты
  существуют, проходят и соответствующие задачи плана очереди отмечены. Снимок
  2026-11-30 (`master` `9674fa0`): 8 из 22 тестов есть (один — под другим именем), прогон — 11 passed с параметризацией.
  Обновлено 2026-11-29 по ветке `arena/a2e79220-todoc` (`3ca3a88`, T1–T11 очереди, в `master`
  ещё не слито): 22 из 22 тестов есть, пробы `bug_acceptance.py` дают `fixed` для всех пяти
  репортов; статусы репортов остаются `open` до слияния и явного «да» пользователя (шаг 3).
  После слияния PR #119/#120 (`master` `2877fc1`) пробы повторены: `fixed` 5/5.

  | Репорт | Задачи очереди | Тест | Состояние |
  |---|---|---|---|
  | [[bug-queue-error-policy]] политика ошибок | T5, T9 | `test_cli_error_routes_to_recovery` | есть, `tests/unit/test_queue_execution.py` |
  | | | `test_error_falls_back_to_user` | есть, `tests/unit/test_queue_execution.py` |
  | | | `test_used_handler_falls_back_without_losing_error` ¹ | есть, `tests/unit/test_queue_execution.py` |
  | | | `test_invalid_queue_mutation_does_not_route` | есть, `tests/cli/test_cli_queues.py` |
  | [[bug-queue-state-and-branches]] ветвления и статусы | T4, T5 | `test_unresolved_branch_is_not_inactive` | есть, `tests/unit/test_queue_model.py` |
  | | | `test_selected_branch_join` | есть, `tests/unit/test_queue_model.py` |
  | | | `test_repair_does_not_complete_required_source` | есть, `tests/unit/test_queue_execution.py` |
  | | | `test_human_answer_needs_no_fake_file` | есть, `tests/unit/test_queue_execution.py` |
  | [[bug-queue-preview-replay]] preview и replay | T7 | `test_replay_uses_original_hash` | есть, `tests/unit/test_queue_write.py` |
  | | | `test_changed_payload_conflicts_before_replay` | есть, `tests/unit/test_queue_write.py` |
  | | | `test_apply_clock_only_allowed_pointers` | есть, `tests/unit/test_queue_write.py` |
  | | | `test_history_gc_does_not_repeat_operation` | есть, `tests/unit/test_queue_write.py` |
  | [[bug-queue-install-and-generic-bypass]] установка и generic-обходы | T3, T9 | `test_custom_entity_type_directory_install` | есть, `tests/unit/test_queue_assets.py` |
  | | | `test_modified_or_partial_bundle_refused` ² | есть, `tests/unit/test_queue_assets.py` |
  | | | `test_docs_json_edit_cannot_bypass` | есть, `tests/cli/test_cli_queues.py` |
  | | | `test_entity_type_change_cannot_bypass` | есть, `tests/cli/test_cli_queues.py` |
  | | | `test_sync_reports_invalid_external_state` | есть, `tests/cli/test_cli_queues.py` |
  | [[bug-queue-history-and-commit-contract]] history и commit | T2, T8 | `test_queue_metadata_roundtrip`, `test_move_error_contract_unchanged`, `test_commit_lock_order` | есть, `tests/unit/test_source_commit.py` |
  | | | `test_control_install_reloads_context` | есть, `tests/unit/test_queue_assets.py` |
  | | | `test_queue_postcommit_failure_and_replay` | есть, `tests/unit/test_queue_write.py` |

  ¹ Репорт называет `test_repeated_handler_has_distinct_activation`; план очереди
  выбрал контракт «отработавший обработчик повторно не используется» (§1, §4.4),
  и в T5 ему соответствует этот тест. ² Репорт называет
  `test_partial_bundle_refused`; в T3 реализован параметризованный тест под этим
  именем. Обе замены записаны в заметках репортов.

- **D11. Исполняемые примеры.** Источники: `AGENTS.md` (раздел «Быстрая
  шпаргалка»), `src/todoc/data/agent-skill/todoc/SKILL.md`,
  `demo/skills/process/todoc-backlog/SKILL.md`, `demo/skills/docs/todoc-docs/SKILL.md`.
  Извлекаются строки команд в fenced-блоках (формы `todoc …`, `tools/todoc …`,
  `python3 -m todoc …`, обёртка `wsl … bash -lc "… python3 -m todoc …"`,
  продолжения `\`). `--root demo` / `{ROOT}` заменяются копией демо. Read-only
  команды из белого списка исполняются; примеры с плейсхолдерами `<…>` и
  мутирующие — пропускаются и считаются. В каждом источнике минимум один
  исполненный пример, иначе тест падает.

### 4.3 Файловая карта

| Файл | Действие | Задачи |
|---|---|---|
| `src/todoc/typing_system/descriptors.py` | ключ `status_phases`, проверка | 1 |
| `demo/.todoc/doc_types/{plan,idea,after_plan}/type.json` | `status_phases`; у `after_plan` ещё `allowed_statuses` | 1 |
| `demo/.todoc/doc_types/after-plan/template.md`, `prompts/create.md` | `status: deferred`, правило статуса | 1 |
| `demo/plan/after/*.after.md` (6) | `status` по доказательству | 1 |
| `src/todoc/application/documents.py` | `statuses_not` в `list_documents`; теговый фильтр дерева | 2, 7 |
| `src/todoc/application/portfolio.py` | создать: `build_portfolio` | 3 |
| `src/todoc/application/tags.py` | создать: нормализация, каталог, план изменения | 5, 6 |
| `src/todoc/application/validator.py` | вынести проверку набора тегов в общую функцию | 6 |
| `src/todoc/application/staleness.py` | `anchors_for`, `plan_reanchor`, `drifted_dependents` | 8, 9 |
| `src/todoc/application/write.py` | `next_actions` в `execute_metadata_patch` | 9 |
| `src/todoc/cli.py` | `--status-not`; `plan portfolio`; группа `tags`; теги `docs tree`; флаги `stale`; подсказки `docs status/edit` | 2–9 |
| `src/todoc/data/guidance/ru.json` | коды `portfolio.*`, `tags.*`, `staleness.*` | 3, 5, 6, 8 |
| `AGENTS.md`, `demo/skills/process/todoc-backlog/SKILL.md`, `demo/skills/docs/todoc-docs/SKILL.md` | маршрут, `--doc-type` | 4 |
| `tests/unit/test_status_phases.py` | создать | 1 |
| `tests/cli/test_unified_docs.py` | `--status-not`, теги дерева | 2, 7 |
| `tests/unit/test_portfolio.py`, `tests/cli/test_plan_portfolio_cli.py` | создать | 3 |
| `tests/unit/test_published_examples.py` | создать | 4 |
| `tests/unit/test_tags_catalog.py`, `tests/cli/test_tags_cli.py` | создать | 5, 6 |
| `tests/unit/test_staleness.py`, `tests/cli/test_cli_stale.py` | перепривязка, подсказки | 8, 9 |
| `tools/bug_acceptance.py` | предметные пробы [[bug-no-tag-listing-or-record-filter]], [[bug-routing-docs-gap]], [[bug-no-plans-ideas-implementation-overview]], [[bug-derived-from-drift-reanchoring]]; пробы [[bug-queue-error-policy]], [[bug-queue-state-and-branches]], [[bug-queue-preview-replay]], [[bug-queue-install-and-generic-bypass]], [[bug-queue-history-and-commit-contract]] по node id | 4, 7, 9, 11 |
| `docs/state/04-config-and-types.md`, `07-search-and-read.md`, `03-cli-reference.md`, `11-known-issues.md` (+ demo-копии) | описание | 1–10 |

## 5. Задачи

Порядок: фаза A (Задачи 1–4, [[bug-no-plans-ideas-implementation-overview]] и [[bug-routing-docs-gap]]) → фаза B (5–7, [[bug-no-tag-listing-or-record-filter]]) →
фаза C (8–9, [[bug-derived-from-drift-reanchoring]]) → Задача 10. Каждая фаза сливается отдельным PR и
закрывает свои репорты; фазы B и C не зависят от A и друг от друга.
Фаза D (Задача 11, [[bug-queue-error-policy]], [[bug-queue-state-and-branches]], [[bug-queue-preview-replay]], [[bug-queue-install-and-generic-bypass]], [[bug-queue-history-and-commit-contract]]) не зависит от A–C: шаг 1 делается сразу,
шаги 2–3 — по мере исполнения задач плана очереди.

### Задача 1: фазы статусов в дескрипторе и статусы `after_plan`

**Файлы:** `descriptors.py`; `demo/.todoc/doc_types/{plan,idea,after_plan}/type.json`;
`after-plan/template.md`, `after-plan/prompts/create.md`; 6 файлов `demo/plan/after/*.after.md`;
`tests/unit/test_status_phases.py`; `docs/state/04-config-and-types.md`.

**Интерфейсы:** `PHASES = ("open", "deferred", "done", "dropped")` и
`status_phase(descriptor: dict, status: str | None) -> str` (вернёт `unknown` для
`None` и неотображённого статуса) — в `descriptors.py`; потребители — Задачи 3 и 4.

- [x] **Шаг 1:** падающие тесты: корректное отображение проходит проверку
  дескриптора; фаза вне `PHASES`, статус вне `allowed_statuses`, ключ без
  `allowed_statuses`, не-объект → `config.invalid_schema`; `status_phase` для
  отображённого, неотображённого и `None`.
- [x] **Шаг 2:** реализация: `status_phases` в множестве известных ключей
  (`descriptors.py:113`), проверка рядом с `allowed_statuses` (`:241`).
- [x] **Шаг 3:** `status_phases` в трёх дескрипторах демо по таблице D2;
  `after_plan` — `allowed_statuses` по D3; шаблон и `prompts/create.md` —
  `status: deferred` и правило выбора. `todoc check-config --root demo` = 0.
- [x] **Шаг 4:** миграция шести `after_plan`: по каждому — `docs search` по
  предмету и поиск в `src/` и `docs/state/`; статус с доказательством в таблицу §8;
  прямая правка + `todoc sync --root demo <путь>`. `validate --all` = 0.
- [x] **Шаг 5:** абзац про `status_phases` в `docs/state/04-config-and-types.md`,
  `python3 tools/refresh_demo_state.py`; гейты; коммит
  `feat(types): status_phases and after_plan statuses (bug-no-plans-ideas-implementation-overview)`.

### Задача 2: `docs list --status-not`

**Файлы:** `src/todoc/cli.py` (`docs_list`), `src/todoc/application/documents.py`
(`list_documents`, `:105`–`:130`), `tests/cli/test_unified_docs.py`,
`docs/state/07-search-and-read.md`.

**Интерфейсы:** `list_documents(..., statuses_not: tuple[str, ...] = ())`.

- [x] **Шаг 1:** падающие тесты по таблице D4 (фикстура: три документа со
  статусами `active`, `done` и без статуса):

  ```python
  def test_status_not_keeps_missing_and_filters_before_limit(tmp_path):
      root = _dataset_with_statuses(tmp_path)          # active, done, без статуса
      out = _json(_run(["docs", "list", "--root", str(root), "--status-not", "done",
                        "--fields", "id,status", "--limit", "1"]))
      assert out["data"]["meta"]["total"] == 2         # done исключён, null входит
      assert out["data"]["meta"]["truncated"] is True and out["data"]["meta"]["next_cursor"]

  def test_status_not_conflicts_with_status(tmp_path):
      r = _run(["docs", "list", "--root", str(_dataset_with_statuses(tmp_path)),
                "--status", "active", "--status-not", "done"])
      assert r.exit_code == 2

  def test_status_not_unknown_value(tmp_path):
      r = _run(["docs", "list", "--root", str(_dataset_with_statuses(tmp_path)),
                "--status-not", "nope"])
      assert r.exception.code == "docs.unknown_status"
  ```

- [x] **Шаг 2:** реализация: опция `--status-not` (multiple, `|`), проверка
  конфликта до чтения индекса, общее множество известных статусов, фильтр в
  `list_documents` до среза, `status_not` в ключе курсора.
- [x] **Шаг 3:** справка опции и абзац в `docs/state/07-search-and-read.md`;
  `render_cli_reference.py` (перегенерировать `docs/state/cli.md`); гейты; коммит
  `feat(docs): docs list --status-not (bug-no-plans-ideas-implementation-overview)`.

### Задача 3: `plan portfolio`

**Файлы:** создать `src/todoc/application/portfolio.py`; `src/todoc/cli.py`
(`@plan.command("portfolio")`); создать `tests/unit/test_portfolio.py` и
`tests/cli/test_plan_portfolio_cli.py`; `ru.json` (`portfolio.unmapped_status`).

**Интерфейсы:**
`build_portfolio(documents: list[dict], descriptors: dict[str, dict], *, types: tuple[str, ...]) -> dict`
— чистая функция без ввода-вывода: `items` и `coverage` по D5 (фильтр `--phase`,
проекция и пагинация — в обработчике). `covers` берётся из front matter
документа (через `attributes` индекса или разбор, как в `docs list --fields`).

- [x] **Шаг 1:** падающие юнит-тесты на синтетическом наборе: план A (`active`,
  covers X), план C (`active`, covers X) → `duplicate_assignments`; план B
  (`done`, covers Y; Y `captured`) → `done_plan_open_ideas`; идея Z (`captured`,
  без плана) → `orphan_ideas`; идея W (`planned`, без плана) →
  `planned_without_plan` и `orphan_ideas`; план D covers `doc:ideas/missing.md` →
  `dangling_covers`; `after_plan` `deferred` → фаза `deferred`; статус без
  отображения → `unknown` + предупреждение.
- [x] **Шаг 2:** CLI-тест на временном датасете (`init --apply`, копия трёх
  дескрипторов из `demo/.todoc/doc_types/`, документы из шага 1): точные наборы ID,
  `--phase open` фильтрует `items`, но не `coverage`; `--limit 2` + `--cursor`;
  неизвестный `--doc-type` → `docs.unknown_type`; хеши всех исходников и каталог
  `.todoc/history` после вызова не меняются.
- [x] **Шаг 3:** реализация `portfolio.py` и тонкого обработчика; guidance-код.
- [x] **Шаг 4:** замер на демо (`--output json | wc -c`, ≤ 16 КБ) и итоговые
  `coverage` — в §8; найденные расхождения статусов не исправлять в этой
  задаче, а перечислить в §8 для решения пользователя. Гейты; коммит
  `feat(plan): plan portfolio — cross-type status overview (bug-no-plans-ideas-implementation-overview)`.

### Задача 4: маршрут и исполняемые примеры; закрытие фазы A

**Файлы:** `AGENTS.md`; `demo/skills/process/todoc-backlog/SKILL.md`;
`demo/skills/docs/todoc-docs/SKILL.md`; при необходимости
`src/todoc/data/agent-skill/todoc/SKILL.md` + `skills attach --force`;
создать `tests/unit/test_published_examples.py`; `tools/bug_acceptance.py`.

- [x] **Шаг 1:** падающий тест по D11: извлечение, подстановка корня, белый
  список read-only (`docs list/search/read/tree`, `records list`, `skills tree/read`,
  `types list`, `validate`, `status`, `stale` без `--apply`, `plan portfolio`,
  `tags list`), исполнение через `CliRunner` на копии демо (фикстура уровня
  модуля, `shutil.copytree` во временный каталог). Проверки: exit 0; в выводе и
  stderr нет `deprecated`; в каждом источнике ≥ 1 исполненный пример; список
  пропущенных — в сообщении теста. Сейчас тест падает на `--type` в `AGENTS.md:197`
  и в `todoc-backlog`.
- [x] **Шаг 2:** правка источников: `--type` → `--doc-type`; в шпаргалку
  `AGENTS.md` и в процедуру `todoc-backlog` — две строки обзора:
  `todoc plan portfolio --root demo` («что из планов и идей открыто, отложено,
  сделано; расхождения покрытия») и
  `todoc docs list --root demo --doc-type 'plan|idea|after_plan' --status-not 'done|superseded|rejected' --fields id,doc_type,status`;
  в `description` скила `todoc-backlog` — слова «plans/ideas overview, portfolio».
  Прямая правка + `todoc sync`. Тест зелёный.
- [x] **Шаг 3:** пробы `tools/bug_acceptance.py`: [[bug-no-plans-ideas-implementation-overview]] — `plan portfolio`
  exit 0 + наличие фаз у всех `after_plan` + `--status-not`; [[bug-routing-docs-gap]] — запуск
  `pytest tests/unit/test_published_examples.py` (как проба [[bug-contract-tests-missing-nested-leaves]]).
  Обе дают `fixed`.
- [x] **Шаг 4:** заметки с доказательствами в [[bug-no-plans-ideas-implementation-overview]] и [[bug-routing-docs-gap]]; статус `fixed` —
  только после явного «да» пользователя; `todoc sync`; гейты; коммит
  `docs(agents): executable overview route, --doc-type examples (bug-routing-docs-gap, bug-no-plans-ideas-implementation-overview)`;
  PR фазы A.

### Задача 5: `tags list`

**Файлы:** создать `src/todoc/application/tags.py`; `src/todoc/cli.py` (группа
`tags`, команда `list`); создать `tests/unit/test_tags_catalog.py`,
`tests/cli/test_tags_cli.py`; `ru.json`; `docs/state/07-search-and-read.md`.

**Интерфейсы:**
- `normalize_tag(value: str) -> str` — `strip()` + `casefold()`;
- `tag_catalog(documents: list[dict], records: list[dict], folders: dict[str, FolderConfig], *, kinds: tuple[str, ...], within: str) -> list[dict]`
  — строки `{tag, count, docs, records, folders, mirrors}` по D6, отсортированные;
  папки — из `load_folder_configs(root)` (`folder_config.py:117`).

- [x] **Шаг 1:** падающие юнит-тесты: md-документ и его зеркало с тем же тегом →
  `docs: 1, mirrors: 1, count: 1`; запись с `source_path` на несуществующий файл —
  обычная запись; документ индекса с путём записи не считается дважды; тег папки
  из `.config.json`; `Security` и `security` — один тег; `--kind record`
  исключает документы и папки; `--within` режет по пути; сортировка по `count`,
  затем `tag`.
- [x] **Шаг 2:** падающий CLI-тест: точные строки каталога на фикстуре;
  `--limit 2` → `truncated: true` и курсор; `--match sec`; `--sort tag`;
  пустой датасет → `items: []`, `ok: true`.
- [x] **Шаг 3:** реализация; `next_actions` — пример `tags set` с первым тегом.
- [x] **Шаг 4:** на демо: `tags list --root demo --limit 1000` — записать
  `total_tags`, топ-10 и размер ответа в §8; проверить дубль `tags:` у `bug-069`
  (R4) и, если валидатор его не ловит, завести репорт (поиск дублей заранее).
  Документация, гейты, коммит `feat(tags): tags list catalog (bug-no-tag-listing-or-record-filter)`.

### Задача 6: `tags set`

**Файлы:** `src/todoc/application/tags.py`; `src/todoc/application/validator.py`
(общая проверка набора тегов); `src/todoc/cli.py`; `tests/unit/test_tags_catalog.py`,
`tests/cli/test_tags_cli.py`; `ru.json` (`tags.invalid`, `tags.mirror_record`,
`tags.target_not_found`, `tags.new_tag`).

**Интерфейсы:**
- `validate_tag_list(tags: list[str]) -> str | None` в `validator.py` — текст
  ошибки или `None`; валидатор front matter и `tags set` вызывают её же;
- `plan_tags(current: list[str], given: list[str], mode: str) -> list[str]` —
  `replace|add|remove`, нормализация, удаление дублей с сохранением порядка.

- [x] **Шаг 1:** падающие тесты `plan_tags` (три режима, дубли, регистр) и
  `validate_tag_list` (длина, формат, больше 8); прежние тесты валидатора
  проходят без правок.
- [x] **Шаг 2:** падающие CLI-тесты на каждую цель D7: md — preview не пишет,
  apply меняет только строку `tags` и `updated`, тело байт-в-байт; запись —
  меняется только `tags`; папка — `.config.json` остаётся валидным для
  `folder_config`; зеркало → `tags.mirror_record` + `next_actions` на исходник;
  неизвестная цель → `tags.target_not_found`; `--if-hash` устарел →
  `write.hash_mismatch`; неверный тег → `tags.invalid` без записи; новый тег →
  `new_tags`; после apply `tags list` видит изменение.
- [x] **Шаг 3:** реализация через писатели §3 п. 3.
- [x] **Шаг 4:** документация, гейты, коммит `feat(tags): tags set for documents, records, folders (bug-no-tag-listing-or-record-filter)`.

### Задача 7: теговый фильтр `docs tree`; закрытие фазы B

**Файлы:** `src/todoc/cli.py` (`docs_tree`), `src/todoc/application/documents.py`,
`tests/cli/test_unified_docs.py`, `tools/bug_acceptance.py`.

- [x] **Шаг 1:** падающие тесты по D8: совпавший документ и его родители
  остаются, соседняя папка без совпадений исчезает; `--tag-all` — пересечение;
  регистр не важен; `--limit` считает уже отфильтрованные узлы; без флагов
  ответ прежний (сравнение с выводом до изменения).
- [x] **Шаг 2:** реализация: те же `--tag`/`--tag-in`/`--tag-all` и
  `tag_matches` (`src/todoc/application/filters.py:471`), что у `docs list`;
  теги — в ключе курсора.
- [x] **Шаг 3:** проба [[bug-no-tag-listing-or-record-filter]]: `tags list` exit 0 с `count`/`mirrors`, `tags set`
  preview exit 0, `docs tree --tag-in` exit 0 → `fixed`.
- [x] **Шаг 4:** заметка в [[bug-no-tag-listing-or-record-filter]], статус — после «да» пользователя; в идее
  [сквозной системы тегов](../ideas/unified-tags-and-tag-graph.md) — абзац «фазы
  2–3 выпущены, граф и подбор открыты»; гейты; коммит
  `feat(docs): docs tree tag filters (bug-no-tag-listing-or-record-filter)`; PR фазы B.

### Задача 8: `stale --anchor` и `stale --reanchor`

**Файлы:** `src/todoc/application/staleness.py`; `src/todoc/cli.py` (`stale`,
`:1034`); `tests/unit/test_staleness.py`, `tests/cli/test_cli_stale.py`; `ru.json`
(`staleness.reanchor_unsupported`, `staleness.reanchor_ambiguous`,
`staleness.nothing_to_reanchor`).

**Интерфейсы:**
- `anchors_for(root: Path, target: str, section: str | None = None) -> str` —
  `format_anchor` над `fragment_hash` (`staleness.py:64`, `:131`);
- `plan_reanchor(root: Path, owner: dict, only: str | None = None) -> dict` —
  `{"new_text", "changes": [{"old", "new"}], "unresolved": [anchor]}`.

- [x] **Шаг 1:** падающие юнит-тесты `plan_reanchor`: whole-file, `#section:`,
  JSON pointer; два якоря, дрейфует один → меняется один; `--only` ограничивает;
  неразрешимый якорь → `unresolved`, текст не меняется; CRLF-владелец →
  окончания строк сохранены; повторное вхождение старого якоря →
  `staleness.reanchor_ambiguous`.
- [x] **Шаг 2:** падающие CLI-тесты — сценарий репорта на временном датасете:
  идея → план с `derived_from` → `docs status --set` идеи → `stale` = 1 →
  `stale --reanchor plan/x.md` (preview: `changes`, `plan_hash`, файл не изменён) →
  `--apply --if-hash <plan_hash>` → `stale --path plan/x.md` = 0, исходник не
  изменён, в history одна запись `stale --reanchor`. Плюс: `--anchor` даёт якорь,
  равный записанному после apply; JSON-владелец → `staleness.reanchor_unsupported`;
  `--ack` вместе с `--reanchor` → exit 2; устаревший `--if-hash` → `write.hash_mismatch`.
- [x] **Шаг 3:** реализация по D9; бамп `updated` и history — через `_write_whole`.
- [x] **Шаг 4:** на двух живых дрейфах демо (§4.1) — только `stale --reanchor`
  preview: записать `changes` в §8. Apply или `stale --ack` — решение
  пользователя по содержанию (перепривязка = согласие с новым текстом источника, R6).
- [x] **Шаг 5:** документация (`docs/state/03-cli-reference.md`, `cli.md`), гейты,
  коммит `feat(stale): --anchor and --reanchor without external sha256 (bug-derived-from-drift-reanchoring)`.

### Задача 9: подсказки о дрейфе после записи; закрытие фазы C

**Файлы:** `src/todoc/application/staleness.py` (`drifted_dependents`),
`src/todoc/application/write.py` (`execute_metadata_patch(..., next_actions=None)`),
`src/todoc/cli.py` (`docs_status`, `docs_edit`), `tests/cli/test_cli_stale.py`,
`tools/bug_acceptance.py`.

**Интерфейсы:** `drifted_dependents(root: Path, payload: dict, changed_path: str) -> list[str]`
— пути владельцев (через `collect_owners` + `check_owner`), сортированные.

- [x] **Шаг 1:** падающие тесты: `docs status --set --apply` у идеи с зависимым
  планом → `dependents_drifted: ["plan/x.md"]` и `next_actions[0].argv` =
  `stale --reanchor plan/x.md`, повтор этого argv даёт preview с `changes`; то же
  для `docs edit --apply` (строки и метаданные); без зависимых ключа нет;
  больше 5 владельцев → 5 действий, ключ — полный список.
- [x] **Шаг 2:** реализация по D10.
- [x] **Шаг 3:** проба [[bug-derived-from-drift-reanchoring]] — сценарий шага 2 Задачи 8 во временном датасете →
  `fixed`.
- [x] **Шаг 4:** заметка в [[bug-derived-from-drift-reanchoring]]; статус — после «да» пользователя; гейты;
  коммит `feat(docs): drift hints after status/edit apply (bug-derived-from-drift-reanchoring)`; PR фазы C.

### Задача 10: документация и сверка

- [x] **Шаг 1:** `docs/state/11-known-issues.md` — убрать закрытые репорты;
  `refresh_demo_state.py`; `render_cli_reference.py --check` = 0.
- [x] **Шаг 2:** полный `tools/bug_acceptance.py` — в §8 итоговая строка счётчиков.
- [x] **Шаг 3:** в [плане закрытия бэклога](open-bug-backlog-closure.md) отметить
  B1, B3, B4 выполненными со ссылкой сюда; в [BMAD-плане](bmad-wave-planning-skills.md)
  §8 — какие части Задач 2–3 выпущены и с каким интерфейсом (D9, D5).
- [x] **Шаг 4:** статус этого плана `done` — только после явного подтверждения
  пользователя; `validate --all` = 0, linkcheck = 0.

### Задача 11: сопровождение bug-queue-error-policy, bug-queue-state-and-branches, bug-queue-preview-replay, bug-queue-install-and-generic-bypass, bug-queue-history-and-commit-contract (фаза D)

**Файлы:** `tools/bug_acceptance.py`; `demo/bugs/bug-075…079-*.md` (заметки);
таблица D12 в этом плане. Код очереди и [план очереди](agent-flow-queue-implementation.md) здесь не меняются.

- [x] **Шаг 1:** пять проб в `tools/bug_acceptance.py` по образцу `probe_bug_053`:
  список node id из D12; отсутствующий тест (`pytest --collect-only` по node id
  не находит) → `open` с перечнем недостающих; все есть и `pytest -q` exit 0 →
  `fixed`. Проверка: сейчас все пять дают `open`, а в evidence — ровно
  «нет»-строки таблицы D12. Коммит `chore(bugs): acceptance probes for queue plan
  reports [[bug-queue-error-policy]]..079`.
- [x] **Шаг 2:** после слияния каждой из задач T5, T7, T8, T9 плана очереди —
  прогнать пять проб, обновить столбец «Состояние» D12 и §8. Если исполнитель
  очереди переименовал тест — заменить node id в пробе и таблице и дописать
  заметку в репорт (как сноски ¹ ²).
- [x] **Шаг 3:** проба репорта `fixed` и его задачи очереди отмечены → заметка с
  доказательствами в репорте; статус `fixed` — после явного «да» пользователя.

## 6. Definition of Done

- Все шаги отмечены; три PR фаз A, B, C слиты в `master`.
- Критерии §1 подтверждены командами, результаты — в §8.
- Полный `pytest`, покрытие 100 % branch, `validate --root demo --all` = 0,
  `tools/linkcheck.py` = 0, `render_cli_reference.py --check` = 0,
  `check-config --root demo` = 0.
- Пробы [[bug-no-tag-listing-or-record-filter]], [[bug-routing-docs-gap]], [[bug-no-plans-ideas-implementation-overview]], [[bug-derived-from-drift-reanchoring]] дают `fixed`; статусы репортов изменены с
  подтверждением пользователя.
- Пробы [[bug-queue-error-policy]], [[bug-queue-state-and-branches]], [[bug-queue-preview-replay]], [[bug-queue-install-and-generic-bypass]], [[bug-queue-history-and-commit-contract]] есть в матрице; их закрытие зависит от плана очереди и не
  блокирует статус `done` этого плана после фаз A–C, если пользователь так решит
  (иначе план ждёт фазу D).
- Ответы прежних команд без новых флагов не изменились (существующие тесты,
  эталоны `tests/cli/golden/skills/` — без перегенерации).

## 7. Риски и митигации

| # | Риск | Митигация |
|---|---|---|
| R1 | `plan portfolio` пересекается с будущим волновым ответом BMAD | D1/D5: BMAD только добавляет ключи; ключи D5 закреплены тестами |
| R2 | Фазы статусов спорны для чужих типов | ключ необязательный; без него — `unknown`, а не «не реализовано» |
| R3 | Миграция `after_plan` выдаёт отсутствие статуса за решение | по одному документу с доказательством; по умолчанию `deferred`, иное — только с доказательством |
| R4 | Дубли ключей front matter (`tags:` дважды у `bug-069`) искажают каталог | проверка в Задаче 5; при необходимости — отдельный репорт и правка данных |
| R5 | 18 legacy-записей `records/documents/bug-0xx` ссылаются на старые пути: не зеркала → считаются записями | семантика D6 честно показывает это в столбцах; не скрывать |
| R6 | Перепривязка «соглашается» с изменением источника, которое владелец не читал | только явная команда, preview с `changes`; подсказка D10 — preview, не apply; `stale --ack` остаётся для намеренного дрейфа |
| R7 | Тест примеров хрупок к формату `AGENTS.md` | парсер — только fenced-блоки и перечисленные формы; пропуски видны в сообщении |
| R8 | Теговый фильтр меняет пагинацию `docs tree` | теги в ключе курсора; тест «без флагов ответ прежний» |
| R9 | Конфликт имени `tag` (история) и `tags` (таксономия) | справка обеих групп ссылается друг на друга |
| R10 | Фаза D расходится с планом очереди (переименования, новые тесты) | шаг 2 Задачи 11 после каждой задачи очереди; источник истины — задачи плана очереди, таблица D12 — производная |

## 8. Прогресс и отклонения

- 2026-11-30 — создан сводный план по просьбе пользователя. Источники: B1, B3, B4
  плана закрытия бэклога; часть Задач 2–3 BMAD-плана; фазы 2–3 идеи тегов.
  В планах-источниках оставлены отсылки (D1). Статус идеи тегов не менялся
  (`captured`); перевод в `planned` — после подтверждения пользователя.

- 2026-11-30 — добавлена фаза D ([[bug-queue-error-policy]], [[bug-queue-state-and-branches]], [[bug-queue-preview-replay]], [[bug-queue-install-and-generic-bypass]], [[bug-queue-history-and-commit-contract]]) по просьбе пользователя «туда же».
  Проверено: текст плана очереди исправлен аудитом 2026-11-28, исполнены T1–T4;
  из 22 тестов репортов есть 8, прогон — 11 passed; два теста названы в плане
  очереди иначе, чем в репортах (сноски D12); в матрице приёмки проб этих
  репортов не было.

- 2026-11-30 — Задача 1 исполнена. `status_phases` и `status_phase()` в
  `descriptors.py`, тесты `tests/unit/test_status_phases.py` (16). Фазы заданы у
  `plan`, `idea`, `after_plan` по D2; у `after_plan` — `allowed_statuses` по D3.
  **Отклонение от D3:** шаблоны типов не несут front matter (`docs new` ставит
  его сам и не сливает с шаблоном — проверено: front matter шаблона попадает в
  тело). Поэтому `status: deferred` в шаблон не положить: шаблон получил строку
  «Статус: `deferred`» в теле, а `prompts/create.md` — команду `docs new
  --attributes-file` с `{"status": "deferred"}` и правило выбора статуса
  (проверено на копии демо: статус пишется, чужой — `docs.status_not_allowed`).
  Попутно в `prompts/create.md` устаревший `--type` заменён на `--doc-type`.
  Все шесть `after_plan` — `deferred`: следов реализации ядра направления нет.
  Источники в `docs/plan/*.after.md` без front matter и не размечены — меняются
  только копии демо.

- 2026-11-30 — Задача 2 исполнена. `docs list --status-not` (повторяемый, `|`),
  конфликт с `--status`/`--status-missing` проверяется до чтения индекса. Ключ
  `status_not` добавляется в выборку курсора только когда флаг задан — курсоры
  прежних выборок не меняются (ограничение 2). Тесты в `tests/cli/test_unified_docs.py`
  (4). На демо `--doc-type 'plan|idea|after_plan' --status-not 'done|superseded|rejected'
  --origin document` даёт 26 документов: 14 идей, 6 `after_plan`, 6 планов.

- 2026-11-30 — Задача 3 исполнена. `src/todoc/application/portfolio.py`
  (`build_portfolio`, чистая функция), обработчик `plan portfolio` в `cli.py`,
  подсказка `portfolio.unmapped_status` в `ru.json`. Тесты: `tests/unit/test_portfolio.py` (4),
  `tests/cli/test_plan_portfolio_cli.py` (9): точные наборы `coverage`, `--phase`
  не трогает `coverage` и `counts`, листание курсором, исходники и `.todoc/history`
  после вызова те же.
  **Уточнения контракта D5:**
  1. JSON-зеркала `records/documents/*.json` в обзор не входят: они повторяют свой
     md-исходник и без статуса дали бы 3 лишних `unknown` на демо.
  2. `title` по умолчанию не выводится, только по `--fields`. С заголовками ответ
     на демо — 23 905 байт, без них — **14 965 байт** (критерий 1: ≤ 16 КБ).
  3. `portfolio.unmapped_status` — одно предупреждение на пару «тип, статус» с
     числом документов и до 5 примеров, а не по предупреждению на документ.
  4. `coverage` считается по всем авторским документам базы и не зависит от
     `--doc-type` и `--phase`: иначе `--doc-type idea` объявлял бы сиротой каждую
     идею, чей план не попал в выборку. «План» — любой документ с `covers`.
  **Замер на демо:** 52 документа — `open` 20, `deferred` 6, `done` 25, `dropped` 1,
  `unknown` 0. `coverage`: `orphan_ideas` — 10 открытых идей без плана, 9 `captured` и 1 `planned`
  (agent-flows, bitemporal-clocks, context-marking-and-session-mining,
  dev-lifecycle-flow, entity-to-folder, multi-project-workspace,
  sqlite-storage-drivers, toggleable-rules, typed-tree-projection,
  unified-related-entities-search); `planned_without_plan` — 1;
  `done_plan_open_ideas`, `duplicate_assignments`, `dangling_covers` пусты.
  **Расхождение для решения пользователя (не исправлено):** идея
  `ideas/multi-project-workspace.md` — `planned`, а её план
  `plan/multi-project-workspace.md` (`active`) связан с ней только `derived_from`,
  без `covers`. Исправление — добавить в план `covers: ["doc:ideas/multi-project-workspace.md"]`.

- 2026-11-30 — Задача 4, шаги 1–3 исполнены. `tests/unit/test_published_examples.py`
  (5 тестов): до правки падал на `--type` в `AGENTS.md` (`docs list`, `records list`).
  **Уточнения D11:** (1) кроме fenced-блоков извлекается inline-код, начинающийся
  с формы запуска: в диспетчере и в `todoc-docs` fenced-блоков нет вовсе;
  (2) пример без `--root` (`todoc validate` в диспетчере) исполняется с `--root`
  копии — так его запускает агент внутри датасета; (3) `records list --type`
  тоже устарел — заменён на `--entity-type`. Попутно `--doc-type` — в шпаргалке
  `todoc-docs/references/query-cheatsheet.md` и подсказках `docs.unknown_type` /
  `docs.unknown_status`. Пакетный диспетчер не менялся — `skills attach` не нужен.
  Пробы: [[bug-no-plans-ideas-implementation-overview]] — `plan portfolio` + фазы всех `after_plan` + `--status-not`;
  [[bug-routing-docs-gap]] — маршрут в `AGENTS.md` + прогон теста примеров. Обе → `fixed`.
  Проба [[bug-derived-from-drift-reanchoring]] указывает на фазу C этого плана. Шаг 4: заметки в [[bug-no-plans-ideas-implementation-overview]] и
  [[bug-routing-docs-gap]] записаны; статусы `fixed` — после подтверждения пользователя.

- 2026-11-30 — по решению пользователя: [[bug-no-plans-ideas-implementation-overview]] и [[bug-routing-docs-gap]] закрыты (`fixed`);
  в `plan/multi-project-workspace.md` добавлено `covers: ["doc:ideas/multi-project-workspace.md"]`
  — расхождение `planned_without_plan` из замера Задачи 3 устранено. Фаза A закрыта (PR #112).

- 2026-11-30 — Задачи 5–6 (фаза B): `todoc tags list` и `todoc tags set`
  (`application/tags.py`; общее правило набора `validate_tag_list` в
  `validator.py`, front matter и `tags set` вызывают его же). Отклонения:
  (1) задачи сделаны одним коммитом — обе команды делят модуль, тесты и раздел
  `docs/state/07`; (2) `next_actions` у `tags list` — исполняемый
  `docs list --tag-in <самый частый тег>`, форма `tags set` — в `purpose`
  (без цели пример `tags set` неисполним); (3) leaf-команд стало 77 (+2);
  (4) `--kind` принимает список через `|`; (5) `tags set` без `--tags` в режиме
  `replace` очищает набор, в `add|remove` — `usage.error`; повторный `--apply`
  без изменений ничего не пишет (`applied: false`). Папка пишется через
  `WritePlan` + `apply_write_plan`: ключи и порядок `.config.json` сохраняются,
  отступ — как в исходном файле (одна строка или 2 пробела).
  Замер на демо (`tags list --root demo --limit 1000`): `total` 465 тегов,
  ответ 78 329 байт; по умолчанию (`--limit 200`) — 33 997 байт. Топ-10
  (`count`, в скобках `mirrors`): bugs 77, bug_report 76 (18), cli 51 (3),
  skill 39 (1), plan 36 (2), agent_skill 31, competitor_card 30 (30),
  competitors 30, ideas 27, idea 26. Риск R4 подтвердился шире: повтор ключа
  front matter молча перекрывается (last wins), `validate` молчит; в демо три
  файла — [[bug-docs-read-headings-bypass-budget]] и [[bug-no-plans-ideas-implementation-overview]] (`tags`), `plan/interop-exports-dmn-asl-rasa.md`
  (`derived_from`). Дублей репорта не нашлось — заведён
  [bug-duplicate-front-matter-key-silent](../../bugs/archive/bug-duplicate-front-matter-key-silent.md) (open);
  перекрытые первые строки удалены, итоговые значения не изменились.

- 2026-11-30 — Задача 7: `--tag`/`--tag-in`/`--tag-all` в `docs tree`
  (`tag_filter_terms` и `folders_with_documents` в `application/documents.py`;
  `docs list` и `docs tree` разбирают теги одной функцией). Отклонения от D8:
  (1) папка остаётся, если совпадение лежит глубже `--depth` — иначе свёрнутая
  ветка с совпадением пропала бы; (2) корень области (`.` или `--within`) остаётся
  и без совпадений, как пустой корень обычного дерева. Ключ курсора меняется
  только при заданных тегах — курсоры без флагов прежние. Проба [[bug-no-tag-listing-or-record-filter]] → `fixed`
  (`tags list` 465 тегов, 350 зеркальных вхождений; `tags set` preview,
  `docs tree --tag-in`, `records list --tag-in` — exit 0). Шаг 4: заметки в
  [[bug-no-tag-listing-or-record-filter]] и идее записаны, статус — после «да» пользователя.

- 2026-11-30 — по решению пользователя: [[bug-no-tag-listing-or-record-filter]] закрыт (`fixed`), PR #113 фазы B
  мержится в `master`; [[bug-duplicate-front-matter-key-silent]] чинится сразу, до фазы C.

- 2026-11-30 — [[bug-duplicate-front-matter-key-silent]] исправлен вне задач плана (решение пользователя: до фазы C):
  повтор ключа front matter даёт warning `markdown.front_matter.duplicate_key`;
  проба → `fixed`, статус — после подтверждения.

- 2026-11-30 — Задачи 8–9 (фаза C): `stale --anchor`/`--section`, `stale --reanchor`
  [`--only`] и подсказки `dependents_drifted` после `docs status --apply` и
  `docs edit --apply` (строки и метаданные; `execute_metadata_patch(after_apply=…)`).
  Функции `anchors_for`, `plan_reanchor`, `drifted_dependents` — в `staleness.py`.
  Отклонения: (1) обе задачи одним коммитом — общий модуль и тесты
  (`tests/unit/test_reanchor.py`, `tests/cli/test_cli_reanchor.py`); (2) preview
  отдаёт `expected_hash` (хеш файла владельца, как у `stale --ack`), а не `plan_hash`;
  `--apply` без `--if-hash` — `usage.error` (у `--ack` хеш необязателен — R6);
  (3) добавлен код `staleness.anchor_unresolved` (цель `--anchor` не найдена или не
  разбирается); (4) `--section` — только с одной `--anchor`, фрагмент можно задать и
  в цели (`путь#section:H`, `путь#/pointer`); (5) `dependents_drifted` включает и
  JSON-владельцев, `next_actions` — только markdown (для JSON reanchor не
  поддержан); подтверждённый (`stale_ack_*`) дрейф не подсказывается.
  Шаг 4 Задачи 8 — preview на двух живых дрейфах демо (только чтение):
  `plan/interop-exports-dmn-asl-rasa.md` (`status: done`) — `ideas/interop-exports.md@sha256:8d928c77…`
  → `@sha256:841bcf59…`; `plan/metadata-overview-and-harness-efficiency.md`
  (`status: superseded`) — `bugs/bug-no-type-overview-query.md@sha256:518608bd…`
  → `@sha256:f48cca98…`; `unresolved` пусты. Apply или `stale --ack` — решение
  пользователя (R6). Проба [[bug-derived-from-drift-reanchoring]] → `fixed`.

- 2026-11-30 — Задача 10: (1) `docs/state/11-known-issues.md` оставлен полным реестром
  (так он устроен: статусы всех репортов с датасета), закрытые не удалены — статусы
  сверены с датасетом, добавлены [[bug-docs-read-headings-bypass-budget]], [[bug-no-plans-ideas-implementation-overview]], [[bug-move-link-spans]], [[bug-move-history-transaction-contract]], [[bug-move-provenance-reanchoring]], [[bug-move-review-readset]], [[bug-move-plan-execution-fixtures]], [[bug-queue-error-policy]], [[bug-queue-state-and-branches]], [[bug-queue-preview-replay]], [[bug-queue-install-and-generic-bypass]], [[bug-queue-history-and-commit-contract]], [[bug-skills-error-codes-missing-guidance]], [[bug-skills-handlers-not-extracted-from-cli]], [[bug-skill-manager-plan-stale-vs-cli-architecture]], [[bug-skills-tree-depth-hides-sections]], [[bug-duplicate-front-matter-key-silent]]; `refresh_demo_state.py` и
  `render_cli_reference.py --check` = 0. (2) Полный `tools/bug_acceptance.py`:
  `duplicate=1 fixed=45 manual=2 not_applicable=5 open=1 unverified=1` (open — [[bug-cli-not-reachable-from-harness]],
  unverified — [[bug-no-runtime-contract-for-windows-wsl-harness]], manual — [[design-q-terminal-status-guard]], [[design-q-review-first-cost]]; [[bug-derived-from-drift-reanchoring]] переведён из manual в
  предметную пробу). (3) В [плане закрытия бэклога](open-bug-backlog-closure.md) B1, B3,
  B4 отмечены; в [BMAD-плане](bmad-wave-planning-skills.md) §8 записано, что выпущено из
  Задач 2–3 и с каким интерфейсом. Шаг 4 (статус плана `done`) — после подтверждения
  пользователя; фаза D (Задача 11) не начата.

- 2026-11-30 — Задача 11, шаг 1 (фаза D): пять проб [[bug-queue-error-policy]], [[bug-queue-state-and-branches]], [[bug-queue-preview-replay]], [[bug-queue-install-and-generic-bypass]], [[bug-queue-history-and-commit-contract]] в
  `tools/bug_acceptance.py` (`QUEUE_REPORT_TESTS` + `queue_report_probe`): тест ищется
  по имени функции в `tests/`, найденные запускаются pytest по node id. Отклонение:
  поиск по имени, а не `pytest --collect-only` — быстрее и не зависит от файла, в
  который исполнитель очереди положит тест. Сейчас все пять → `open`, недостающие
  совпадают с «нет»-строками D12: [[bug-queue-error-policy]] 0/4, [[bug-queue-state-and-branches]] 2/4, [[bug-queue-preview-replay]] 0/4, [[bug-queue-install-and-generic-bypass]] 2/5,
  [[bug-queue-history-and-commit-contract]] 4/5. Попутно для [[bug-skills-error-codes-missing-guidance]], [[bug-skills-handlers-not-extracted-from-cli]] добавлены manual-строки (план skill-manager,
  Задачи 2–3): без них `bug_acceptance.py --gate` падал на «non-terminal reports without
  a probe»; теперь `--gate` проходит — `duplicate=1 fixed=45 manual=4 not_applicable=5
  open=6 unverified=1`. Шаги 2–3 ждут задач T5, T7, T8, T9 плана очереди.

- 2026-11-30 — R6, решение пользователя по двум живым дрейфам демо:
  `plan/interop-exports-dmn-asl-rasa.md` перепривязан (`stale --reanchor … --apply`,
  `8d928c77…` → `841bcf59…`; в идее добавлен только раздел-ссылка на выпуск единого CLI);
  `plan/metadata-overview-and-harness-efficiency.md` (`superseded`) получил
  `stale --ack` с причиной «план заменён, источник закрыт; план не сопровождается».
  `todoc stale --root demo` = 0. [[bug-derived-from-drift-reanchoring]] закрыт (`fixed`, PR #116).

Таблица миграции `after_plan` (Задача 1, шаг 4; поиск в `src/`, `docs/state/` и по `plan|idea`):

| Документ | Найденные следы реализации | Статус | Доказательство |
|---|---|---|---|
| `plan/after/mcp-adapter.after.md` | нет: MCP-сервера, tools и resources в `src/` нет; `domain/models.py` только упоминает будущий адаптер | `deferred` | нет MCP-модуля; gate раздела 2 не пройден |
| `plan/after/memory-llm-wiki.after.md` | частично смежное: закрытые статусы `plan`/`idea` (`allowed_statuses`), агентский стейт (идея `agent-state`, `done`); профиля памяти, wiki-синтеза, сроков и приоритетов нет | `deferred` | профиль из раздела 1 не начат; scope gate раздела 2 не пройден |
| `plan/after/plugins-formats-import.after.md` | нет: entry points, YAML/XLSX/PDF-адаптеров, импортёров и watch в `src/` нет | `deferred` | форматы — MD/CSV/JSON; плагинов нет |
| `plan/after/search-embeddings-vector.after.md` | нет: эмбеддингов, векторного поиска и reranking в `src/` нет | `deferred` | поиск — лексический; benchmark-gate раздела 2 не пройден |
| `plan/after/sync-collab-export.after.md` | частично: `validate --strict` есть (шаг 2.1 документа), интероп-экспорт DMN/ASL/Rasa — другой план; SARIF, sync, ACL, HTML-экспорта нет | `deferred` | gate шага 1 не пройден; ядро направления не начато |
| `plan/after/web-ui.after.md` | нет: HTTP-сервера и веб-интерфейса в `src/` нет | `deferred` | входной критерий раздела 2 не подтверждён |

## Связанные планы

- [План закрытия бэклога](open-bug-backlog-closure.md) — B1, B3, B4 переданы сюда.
- [BMAD-план](bmad-wave-planning-skills.md) — Задачи 2–3 частично переданы сюда.
- [План скил-менеджера](../../../skill-manager/archive/plan/skill-manager.md) — `--tag-in` в `skills tree` остаётся там.
- [план очереди](agent-flow-queue-implementation.md) — владелец реализации по [[bug-queue-error-policy]], [[bug-queue-state-and-branches]], [[bug-queue-preview-replay]], [[bug-queue-install-and-generic-bypass]], [[bug-queue-history-and-commit-contract]] (фаза D только принимает).

- 2026-11-29 — Задача 11, сверка D12 на ветке `arena/a2e79220-todoc` (план очереди T1–T11
  выполнены, финальный аудит T12; слияния в `master` пока нет): все 22 теста D12 существуют
  и проходят (34 passed вместе с тестами матрицы §1 плана очереди);
  `tools/bug_acceptance.py --only bug-queue-error-policy,…,bug-queue-history-and-commit-contract` → `fixed` 5/5 (4/4, 4/4, 4/4, 5/5, 5/5,
  pytest exit 0). Столбец «Состояние» D12 обновлён. Шаг 2 не отмечен: его условие —
  слияние задач очереди; после слияния повторить пробы. Шаг 3: в репорты добавлены
  заметки с доказательствами, статусы `open` не менялись — `fixed` только после явного «да».
- 2026-11-29 — Задача 11, шаг 2: задачи очереди T5–T12 слиты в `master` (PR #119), затем
  переименование типов (PR #120). На `master` `2877fc1` пробы `bug_acceptance.py --only
  [[bug-queue-error-policy]],…,[[bug-queue-history-and-commit-contract]]` → `fixed` 5/5 (4/4, 4/4, 4/4, 5/5, 5/5; pytest exit 0). Шаг 2 отмечен.
  Шаг 3 (статусы `fixed`) ждёт явного «да» пользователя.
- 2026-11-29 — Задача 11, шаг 3: по явному подтверждению пользователя [[bug-queue-error-policy]], [[bug-queue-state-and-branches]], [[bug-queue-preview-replay]], [[bug-queue-install-and-generic-bypass]], [[bug-queue-history-and-commit-contract]] переведены в `fixed` (заметки с доказательствами в репортах), план очереди и идея — `done`. Фаза D исполнена; статус этого плана (шаг 4) меняется только по отдельному подтверждению.
- 2026-11-29 — план закрыт как `done` по явному подтверждению пользователя («переноси в дон»). Все шаги отмечены. Шаг 4 Задачи 9 был исполнен раньше (заметка и `fixed` в [[bug-derived-from-drift-reanchoring]], коммит `0430c56`, PR #115), а чекбокс отмечен только сейчас. Фазы A–D слиты в `master` (PR #111–#121). Гейты на `master` `c3f8aac`: validate 0, check-config 0, linkcheck 0, stale 0, pytest 2717 passed, покрытие 100 %.
