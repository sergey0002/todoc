---
id: "doc:projects/todoc/archive/plan/agent-flow-queue-implementation.md"
title: "Живая очередь работ: формат, попытки выполнения, привязки к флоу, скил и CLI — план реализации"
doc_type: plan
lang: ru
created: 2026-11-28
updated: 2026-12-09
status: done
status_basis: "Подтверждено пользователем до введения поля status_basis (2026-12-03); основание — в истории PR и сессий"
derived_from: ["projects/todoc/archive/ideas/agent-flow-queue.md@sha256:8ebdcbf491f97dd337f34315d5679723de159980c17bc73894218e74c2e1d274"]
covers: ["doc:projects/todoc/archive/ideas/agent-flow-queue.md"]
tags: [plan, queue, workflow, tasks, agent-flow, cli]
related: ["[[agent-flow-queue]]", "[[projects/todoc/archive/ideas/agent-flows]]", "[[dev-lifecycle-flow]]", "[[agent-contract]]"]
---

# Живая очередь работ — проверенный план реализации

> **Состояние:** реализация разрешена пользователем и начата. Выполнены T1–T4, проверены полным pytest/100% coverage. Следующая задача — T5 (переходы, error policy, incidents и edits). CLI очередей пока отсутствует; feature не готова к использованию. `status: active`, идея `planned`; терминальные статусы не меняются.

**Цель:** переносимая изменяемая очередь конкретной работы со статусами, исполнителями, попытками, результатами, ошибками и привязками к методикам. Очередь может не иметь agent_flow. CLI хранит и проверяет решения, но не исполняет shell/API/скилы.
**Источник требований:** [идея](../ideas/agent-flow-queue.md), в первую очередь её раздел «Уточнения для реализации после аудита 2026-11-28».
**Стек:** Python 3.11+, Click, jsonschema; существующие DatasetContext, IndexStore, ParseCache, HistoryStore; JSON, без новых runtime-зависимостей.

## 1. Критерии успеха

### Принятый профиль

- **Решение пользователя:** task_ref только read-through. Очередь не меняет отдельную task, не дублирует её execution/attempts и не отменяет её каскадом.
- **Решение пользователя:** без проверяющего модуля conformance честно `unverified`. Обязательное непроверенное соответствие блокирует done. Реализация checker для agent_flow не входит в эту поставку.
- **Решение пользователя:** обработка зависит от ошибки; нужны политика, ветка исправления и вопрос человеку, а не только безусловный retry.
- **Решение пользователя после дополнительного вопроса аудита:** возврат к уже успешной работе — добавлением новых этапов со ссылкой на прежние. Повтор неуспешного этапа сохраняет его прошлые попытки. Не нужны автоматические обратные рёбра в первой реализации.
- **Инженерные решения этого плана:** `work_queue`, JSON, `queues`, явная установка типа в существующий root; основной DAG и отдельные DAG обработчиков; отказ от неявного повторного использования отработавшего обработчика; явные команды решения по incident. Это выбранный контракт реализации, не выданные за дословный выбор пользователя enum/argv.

### Матрица требований

| Требование | Контракт | Реализация / доказательство |
|---|---|---|
| Самостоятельная очередь, скил с/без flow | §4.1, §4.9 | T3/T10/T11; `test_builder_has_no_flow_requirement` |
| Кто/когда/статус/результат/ошибка/все попытки | §4.1–4.4 | T4/T5; `test_attempt_lifecycle_preserves_actor_time_error` |
| Error policy, CLI error, recovery branch, вопрос | §4.4 | T5/T9/T11; `test_cli_error_routes_to_recovery`, `test_error_falls_back_to_user` |
| Готовность, ветки, joins, явные повторы | §4.2–4.3 | T4/T5; `test_unresolved_branch_is_not_inactive`, `test_retry_does_not_reopen_success` |
| Прогрессивное изменение без стирания истории | §4.5 | T5/T7; `test_edit_preserves_attempts_receipts_and_gates` |
| Источник/обязательство/процедура/origin раздельны | §4.6 | T6; `test_based_on_never_implies_conformance` |
| Честная conformance и read-through task | §4.1/4.6 | T4/T6; `test_unverified_required_blocks_done`, `test_cancel_never_changes_task` |
| CLI read/list/status/edit/cancel с данными | §4.9 | T9; `test_queue_argv_roundtrip` |
| Preview/CAS/replay/rollback/recovery | §4.7–4.8 | T2/T7/T8; fault matrix §4.8 |
| Общие маршруты не обходят semantic CLI | §4.10 | T9; `test_docs_json_edit_cannot_bypass` |
| Переносимость, продолжение в новой сессии | §4.7–4.9 | T11; `test_queue_lifecycle_new_session` |
| Все тесты/100% branch coverage/датасет/документация | §6 | T12 |

Сквозная приёмка: install → create без flow → start → failed от CLI → route/ask_user → работа обработчика → явный retry исходного этапа → start новой попытки → done с evidence → question/выбор ветки → append новых этапов → новый процесс CLI → подтверждённое закрытие. Отдельно paused/cancelled, неизвестный внешний эффект, task_ref и обязательная unverified conformance.

## 2. Вне скоупа

Не реализуем сам agent_flow, бизнес-flow runner, scheduler, worker daemon, распределённые lease, автоматическое исполнение procedure, shell/API и принудительную остановку внешнего агента. Error policy изменяет данные и доступность шагов, **не запускает команды**. Exactly-once — только о локально сохранённом переходе, не о внешнем действии.

Нет SQLite, нового журнала, второго редактируемого Markdown-источника или обязательной generated-витрины. Нет каскада task-изменений. Нет неявной перезаписи успешных попыток, автоматических циклов или импорта циклического flow как будто это DAG. Скил разворачивает возврат в новые этапы с `repeat_of`, как выбрал пользователь. Checker conformance — будущая отдельная capability; в этой поставке никакого «проверено» без него.

Аудит завершён; новое поручение пользователя разрешает реализацию runtime и тестов по этому плану. По-прежнему не создавать task-записи, не коммитить/push/merge, не закрывать plan/idea без отдельного подтверждения.

## 3. Глобальные ограничения

- Файлы — источник истины. Индекс/кэш производные; история — не кэш. Read/preview не пишут source, index, cache, journal или state и не создают каталоги locks.
- Для датасета: навигация/шаблоны через CLI; прямая правка → немедленный sync → обратное CLI-чтение. created/updated вручную не менять. Shared validator проверяет **текущую** структуру прямой правки, но не доказывает подлинность прошлых actor/attempts.
- Один выбранный DATA_ROOT. Безопасные relative paths с containment, отказ от symlink/drive/UNC/backslash/dot-segments/hard-exclude на входе и перед каждой записью. Actor и refs — данные, не механизм авторизации.
- Application не импортирует Click, не печатает и не пишет journal.jsonl в обход HistoryStore. Guidance/next_actions — через существующий i18n-каталог и общий envelope v2.
- Пользовательские terminal-переходы queue done/cancelled требуют explicit confirmation в запросе; скил не подделывает её. Закрытие записей plan/idea/bug — отдельно и только по явному поручению пользователя. Поле human actor — зафиксированное заявление о решении, не криптографическое удостоверение человека.
- Реализация задачи и её тесты → целевой PASS → следующая задача. Историческая инструкция другой завершённой работы не вводит здесь запрета на тестирование. Финально — полный pytest и 100% строк/ветвей всей кодовой базы.
- При изменениях источника идеи пересматривать derived_from, а не слепо ACK stale. Старые unrelated stale сохранять.

## 4. Архитектура и файловая карта

### 4.0. Проверенные точки интеграции

Пути/символы важнее номеров строк; перед реализацией сверить их с checkout.

- `config.py:init_dataset` и `_write_type_assets` пишут исходные type assets при init; это **не** готовый транзакционный installer для существующего root. Каталог типов задаётся `dataset.entity_types`, не всегда `.todoc/entity_types`.
- `application/validator.py:validate_dataset` принимает `overlay`/`deleted`, передаёт parsed_record в `_validate_records`; semantic queue validator вызывать на этом parsed объекте, не перечитывать файл с диска. `service.py:DatasetContext.scan_and_validate` уже проводит overlay/cache flags.
- `application/write.py:apply_write_plan` сначала пишет source, затем history; при history failure не откатывает файл. Не использовать его как реализацию обещанного queue rollback.
- *(Снимок до T2; после T2 общий commit — `source_commit.py`, move — совместимый wrapper, history принимает metadata. См. §4.12.)*
- `application/move.py:commit_files` уже содержит CAS, историю как commit point, rollback и postcommit index failure. Он привязан к MoveFile/MoveFailure/move.*. Вынести общий helper, сохранить совместимый move-wrapper и его fault-injection tests.
- `application/history.py:record_event` / `_record_event_locked` пока **не принимают metadata**. Event actor сейчас `cli`. Аддитивно добавить metadata; attempt actor хранить отдельно, не переопределять schema старого event.
- `application/sync.py:sync_files` работает **после внешнего редактирования**. Не может отменить правку редактора или восстановить достоверную последовательность попыток. JSON updated сам сейчас не назначает.
- `application/paging.py:page` включает в cursor только переданный selection. Для snapshot binding нужно самим добавить digest источников, фильтры/проекцию/сортировку.
- `application/fingerprint.py` учитывает corpus/config, но не все control Markdown (например prompts). Их bytes явно включить в read-set, когда от них зависит операция.
- Skills resolving находится в `application/skills.py` и CLI skills_read: vault, containment, metadata, verified hash. Вынести/переиспользовать общий resolver без импорта CLI в application.
- `directory_lock` не имеет lease/автоудаления stale lock; не придумывать небезопасный recovery по PID. `agent_flow` отсутствует как реализованный тип/runner.

### 4.1. Данные и собственность

Канонический файл UTF-8 JSON, default `queues/{slug}.json`, id `work_queue:<kebab-slug>`. Тип `work_queue`. Пользователь может разместить файл в другой разрешённой папке root; record id глобально уникален. Все управляющие структуры строгие, расширения — только `props.extensions`; diagnostics с JSON Pointer.

**Корень:** `schema_version=1`, `record_id`, `entity_type`, `title`, `goal`, `status`, `revision>=1`, `created`, `updated` (UTC ISO 8601), `created_by` (actor), `tree:{nodes:[],edges:[]}`, `receipts:[]`, `incidents:[]`; optional `based_on:[]`, `conforms_to:[]`, `on_error:{rules:[],default:{...}}`, `status_reason`, `confirmation`. Статусы: `open|in_progress|paused|done|cancelled`. JSON timestamps при semantic CLI задаёт движок.

**Узел:** `id`, `type=action|question|terminal`, `prompt`, `props:{required:true,acceptance:nonempty_string,extensions?:{}}`; optional `input_refs:[]`, `procedure`, `origin`, `repeat_of` (id существующего узла), `on_error`; `entry=normal|on_error` только для узлов без входящих рёбер. Для других entry отсутствует. Для question — `mode=auto|ask_user`, и outgoing branch, если это развилка. Terminal — обычный явный итоговый шаг с результатом, не авто-команда завершить очередь.

Ровно один вариант владения:

1. **Встроенный:** `execution:{status,attempts:[],reason?:{code,message,details_ref?}}`. Status `pending|in_progress|waiting|blocked|done|failed|cancelled`.
2. **Ссылка:** `task_ref:{record_id,hash?}`; execution/attempts запрещены. Только type=action без outgoing branch и on_error. Resolver читает отдельную task: open→pending, in_progress→in_progress, done→done, cancelled→cancelled; missing/unknown status→blocked diagnostic. Read возвращает computed effective_status/actor/time/result при наличии в источнике, не выдумывает их. Это условие готовности/закрытия, а не собственная попытка queue. Команды изменения этапа с task_ref отвечают `queue.task_readonly` с действующим CLI next_action на отдельную task. Ни одна queue-операция не пишет task.

**Actor:** `{kind:agent|human|service,id:nonempty_string,session_id?:string}`. **Attempt:** `attempt_id`, `actor` (кто начал), `started_at`, `outcome=in_progress|done|failed|cancelled`, optional `finished_at`, `finished_by` (кто закрыл), `result`, `error`, `late_reports:[]` (§4.3). Закрытая попытка обязательно содержит finished_at и finished_by; исходный actor сохраняется. Только одна незавершённая attempt; она есть ровно при execution.status in_progress/waiting/blocked. Pending не содержит открытой attempt. Failed/done требуют последней соответствующей закрытой attempt; cancelled допускает отсутствие attempt, если этап ещё не стартовал.

**Result:** `{summary,evidence_refs:[],answer?,selected_edge_id?}`. Action/terminal done требуют summary и >=1 доступного локального evidence; question done требует непустой answer, summary и selected_edge_id при наличии branch. Для человеческого ответа не требовать фиктивный файл: answer+human actor является typed decision evidence. `mode=ask_user` требует human finished_by (стартовый actor может быть агентом); auto — явное решение указанного actor, не eval выражения. Evidence refs — типизированные локальные file/record refs (§4.6); существование/хеш проверяются, истинность содержания не доказывается CLI.

**Error:** `{source:cli|external|human,code,message,effect_state:not_applied|applied|unknown,exit_code?:integer,details_ref?:ref}`. Source=cli означает наблюдавшуюся ошибку внешнего для данной мутации вызова CLI; code из его envelope и exit_code передаёт агент. Отсутствующий effect_state запрещён: timeout не означает not_applied. Полный stdout/секреты в JSON не копировать; details_ref указывает на безопасный очищенный артефакт.

Attempt ids определяются движком детерминированно от request_id операции start и id узла; incident_id — от failed request_id, change_id — от dataset/id/request_id. Устойчивые id не зависят от позиции в массиве. Повторы id, пустые actor/summary/reason, неверные часы или finished<started отклоняются. Время тестируется через инъекцию clock.

### 4.2. Готовность и ветвления

`tree.edges`: `{id,from,to,kind:requires|branch,label?:string}`. Branch только из question с >=2 outgoing branch; выбирается ровно один edge. label — текст, **не программа**. Requires — успешная зависимость. DAG проверяется по всем этим рёбрам; ошибки cycle/dangling/duplicate конкретны, без неопределённого «ambiguous join».

Разделить граф на компоненты по связности requires/branch без направления. Компонента имеет либо все корни `entry=normal`, либо ровно один корень `entry=on_error`. Смешение normal/on_error и нескольких error-корней в одной компоненте запрещено. Политика ссылается только на корень error-компоненты. Основные компоненты не зависят рёбрами от обработчиков; возврат из обработчика — решение incident, не requires-ребро назад.

Чистый топологический расчёт возвращает activation `active|inactive|unresolved` и readiness с перечнем причин:

1. Normal-корни active. Error-корень inactive до route соответствующего incident, после — active. Error-компонента используется не более одного раза (§4.4).
2. Для requires: состояние активации ребра равно activation источника. Active-ребро удовлетворено только при effective_status источника done.
3. Для branch: inactive источник → inactive; unresolved источник → unresolved; active источник с неуспешной/ещё не завершённой question → unresolved; успешный ответ → active только выбранное ребро, остальные inactive.
4. Узел с входами active, если хотя бы одно ребро active; inactive, если все inactive; иначе unresolved. Для начала нужны active, pending, **ни одного unresolved-входа** и все active-входы удовлетворены. Inactive-входы исключаются из all-success join.
5. Неразрешённая развилка никогда не считается невыбранной. Failed/cancelled source не делает своих required-потомков «ненужными»: они остаются active/blocked или unresolved. `next` объясняет конкретные source/edge ids.
6. Порядок выдачи ready: по позиции в tree.nodes, затем id как стабильный tie-breaker; это не зависимость. Курсор привязан к snapshot.

Required-узлы учитываются при done, только если active; unresolved required в normal или активированной error-компоненте блокируют done. Неактивированные обработчики и невыбранные ветви не блокируют. Необязательный узел не скрывает активного required-потомка. Все активированные обработчики должны быть завершены/разрешены по incident; их успех не превращает failed исходный этап в done.

### 4.3. Исчерпывающие переходы

| Операция | Разрешённое before | После / обязательные данные |
|---|---|---|
| step status in_progress (start) | pending, ready; queue open/in_progress | Новая attempt, actor; queue open→in_progress |
| step status waiting/blocked | in_progress либо другая waiting/blocked | Та же открытая attempt, новый структурированный reason |
| step status in_progress (resume) | waiting/blocked; queue in_progress | Та же attempt; dependencies перепроверены |
| step status done | in_progress/waiting/blocked | Закрыть attempt с result, finished_at; проверить refs/answer/branch |
| step status failed | in_progress/waiting/blocked | Закрыть attempt с error, finished_at; создать incident и выбрать policy |
| step status cancelled | pending/in_progress/waiting/blocked/failed | reason; открытую attempt закрыть cancelled, закрытые не менять; incident разрешить stop |
| step retry | failed/cancelled; queue open/in_progress | reason, условия безопасности ниже; pending, **без новой attempt до start** |
| queue status paused | open/in_progress | reason; попытки остаются как есть |
| queue status in_progress | paused | Явный resume, reason; open без start не переводить |
| queue status done | open/in_progress/paused | Явная confirmation human+reason, условия закрытия ниже |
| queue status cancelled | open/in_progress/paused | Явная confirmation human+reason; отменить pending и закрыть открытые локальные attempts как cancelled в одном commit |

Остальные переходы запрещены, кроме точного request replay. Done/cancelled queue не переоткрывается. Отменённая queue не меняет уже успешные/failed attempts, отдельные tasks и inactive ветки; активные локальные pending/waiting/blocked/in_progress получают reason отмены. Связанные incidents разрешаются stop с указанием исходной причины. Отмена не означает остановку внешнего процесса.

В paused и cancelled разрешить **только отчёт факта** для attempt, начатой до паузы/отмены: запрос `report` с attempt_id, actor, observed_at и result/error. В paused отчёт закрывает ещё открытую attempt по обычным правилам. В cancelled attempt уже закрыта как cancelled: append-only `late_reports` на ней, без переписывания outcome, без новой attempt/route и без изменения status queue. Done queue допускает только read/replay, не новые отчёты. Unknown effect и late report остаются видимы в статусе.

Retry не изменяет прежнюю попытку: incident хранит решение, новый start создаёт следующую. При `effect_state=unknown|applied` нужна явная `effect_resolution:{decision:not_applied|repeat_authorized,reason,evidence_refs,actor}`; not_applied требует >=1 evidence, repeat_authorized — human actor+reason. При already applied успех не объявлять автоматически: отдельная новая работа по проверке/принятию результата. Retry при unresolved route запрещён до успешного завершения активированных required шагов обработчика и явного incident decision. Нельзя повторять done; добавить узел с repeat_of. Retry cancelled разрешён только пока queue не terminal. Если успешные потомки уже использовали прошлый исход — отказ `queue.replan_required`, добавить новые этапы.

Условия queue done: ни одной открытой attempt; все active required effective_status=done; нет unresolved required ветвей, unresolved refs для этих условий, незавершённых активированных обработчиков/неразрешённых incidents; все mandatory conformance проверены (в этой поставке unverified блокирует). Отсутствие ready само по себе не успех. Активные optional pending можно оставить, но read/status явно показывает omitted; optional failed incident всё равно требует решения stop, а не молчаливого игнорирования.

### 4.4. Политика ошибок и решения incident

`on_error={rules:[{id,match,action}],default:action}`. Node rules проверяются в порядке массива, затем root rules; первый match выигрывает; если нет — node.default, иначе root.default, иначе встроенный безопасный `ask_user`. Если node.default задан, он применяется только после проверки обоих списков rules. Match — AND непустого подмножества полей `source`, `code`, `exit_code`, `effect_state`; значения точные scalar, без regex/шаблонов/eval. Отсутствующее в error поле не совпадает. Не выбирать по message. Никакого автоматического бесконечного retry.

Action:

- `{kind:route,target:<error-entry-id>}`: активировать ещё не использованную error-компоненту; incident `routed`. Следующий `queues next` предлагает её готовые шаги. Не выполнять их внутри операции failed.
- `{kind:ask_user,prompt}`: incident `awaiting_user`, сохраняется вопрос. `next/status` возвращают blocking question и CLI решения, а не пустой успех. Это встроенный вопрос incident, не фиктивная успешная attempt обычного шага.
- `{kind:retry}`: только предложение явного повтора; incident `awaiting_retry`. Нужен отдельный request retry со сверкой внешнего эффекта. Policy сама не создаёт новую attempt.
- `{kind:stop,reason}`: incident `stopped`; источник остаётся failed, required препятствует done. Очередь целиком не отменяется без подтверждения.

Incident immutable basis: `incident_id,node_id,attempt_id,error,matched_rule_id|default,policy_hash,selected_action,created_at`; изменяемое через явные операции состояние `awaiting_user|awaiting_retry|routed|stopped|resolved` (stopped и resolved — разрешённые terminal incident, без исправления failed исхода), append-only `decisions:[{request_id,actor,at,decision,reason,...}]`. Policy на момент ошибки закреплена хешем/выбранным действием; edit не переоценивает старую ошибку задним числом. Receipt сохраняет результат решения.

`steps decide` принимает incident_id, decision `route|retry|stop`, reason; route — target, retry — safety fields §4.3. Из awaiting_user и stopped необходим actor.kind=human (stopped можно пересмотреть только новым явным human decision, старый stop остаётся в decisions); из awaiting_retry допускается actor агента со сверкой эффекта; из routed — после required handler done. Resolved incident повторно не применяется, кроме receipt replay. Команда steps retry вызывает ровно этот же decision-путь и не позволяет обойти вопрос человеку/stop; для cancelled-этапа без incident нужны reason и actor, safety проверяется по последней failed attempt, если она была. Решение retry выполняет тот же переход failed→pending, что `steps retry`, и incident resolved. Stop разрешает incident, но не исправляет required failed. Route из awaiting_user выбирает валидный неиспользованный обработчик. Успех handler сам по себе incident не закрывает: требуется явное решение, чтобы агент не повторил внешний эффект вслепую.

Обработчик и его узлы одноразовые: занятый/отработанный target не сбрасывать и не переиспользовать. Если policy выбрала такой target, записать исходную ошибку и incident `awaiting_user` с причиной `handler_unavailable`; не отклонять сохранение ошибки из-за runtime-недоступности handler. Пользователь/скил добавляет новый handler с repeat_of и явно routes туда. Ссылки на несуществующий/не-error target отклоняются ещё при create/edit. Новый failed внутри handler проходит свою policy; циклические ссылки on_error не запускают цикл — исчерпанный target даст вопрос, все старые данные сохранятся.

Пример policy фрагмента draft (целевой корень error-компоненты `repair` заранее есть в tree):

```json
{
  "on_error": {
    "rules": [{
      "id": "cli-validation",
      "match": {"source": "cli", "code": "record.schema_invalid"},
      "action": {"kind": "route", "target": "repair"}
    }],
    "default": {"kind": "ask_user", "prompt": "Ошибка не классифицирована. Исправлять, повторять или остановить?"}
  }
}
```

Пример request для фиксации ошибки, а не для выполнения упавшей команды:

```json
{
  "request_id": "run-1-failed",
  "actor": {"kind": "agent", "id": "worker-1"},
  "expected_revision": 2,
  "payload": {
    "node_id": "build",
    "expected_status": "in_progress",
    "attempt_id": "<attempt_id из предыдущего start>",
    "error": {
      "source": "cli", "code": "record.schema_invalid", "exit_code": 5,
      "message": "Входная запись не прошла схему", "effect_state": "not_applied"
    }
  }
}
```

Будущий вызов: `todoc queues steps status --root ROOT --queue work_queue:example --id build --set failed --input-file failed.json --preview`; затем тот же payload с `--apply --if-hash HASH`. Коды ошибки в примере — входные наблюдаемые данные, не обещание нового кода самого queue CLI. Литерал attempt_id заменить фактическим id ответа start.

Граница: неуспешная **сама мутация queues** (невалидный request, CAS, I/O) не вызывает policy и не пишет failed attempt. Агент отдельно передаёт наблюдавшуюся ошибку исполняемой работы. Postcommit index failure — уже сохранённый переход, сначала replay/rebuild, не повтор внешнего действия.

### 4.5. Прогрессивное изменение

Edit — массив структурированных операций `add_node`, `edit_pending_node`, `add_edge`, `remove_edge`, `set_policy`, `set_bindings`. Одна revision/receipt/event на весь patch. Id/type/record_id, execution, attempts/late_reports, incidents/decisions, receipts, created/updated защищены от patch. Add_node только pending с пустыми attempts либо task_ref. Edit_pending_node — только не начатый pending; требует summary/reason на уровне запроса. Успешную работу не редактировать: новый узел `repeat_of` с новым id, собственными acceptance и попытками.

Изменять рёбра только если ни один затронутый узел и ни один его транзитивный потомок не начинал работу/не имеет прочитанного успешного task_ref. Не менять выбранную branch, прошлые условия готовности или входы уже использованного handler. Add новых узлов после done-источника разрешён: источник не переписывается. Обязательность не снимать, required-узлы не удалять, mandatory conforms_to не удалять/не понижать; политика удаления/waiver — вне v1. Ошибочно заявленное обязательство требует новой очереди с объяснением, не скрытого обхода. set_policy действует на будущие ошибки; set_bindings не заменяет существующие pinned refs, а добавляет новые. Привязки не использовать для переписывания завершённых результатов.

Edit открыт только в open/in_progress/paused. Обработчик, добавленный в ходе восстановления, активируется отдельным decide route. Все patches проходят schema+semantic+overlay и CAS, не частично по элементам.

### 4.6. Привязки, resolver, conformance

Одна строгая форма local ref:

- file `{kind:file,path:<root-relative>,hash?:sha256:...}`;
- record `{kind:record,record_id,hash?:sha256:...}` (hash bytes source);
- skill `{kind:skill,vault:<configured-name>,path:<vault-relative SKILL.md>,hash:sha256:...}` — разрешение теми же containment/metadata правилами, что skills read;
- agent_flow `{kind:agent_flow,record_id,hash:sha256:...}` — поддержка только ссылки, capability absent.

`based_on:[{ref,hash}]` — происхождение/вдохновение без обязательства. `conforms_to:[{ref,hash,mandatory:true|false}]` — заявленное обязательство. `procedure:{ref,hash}` — skill/agent_flow инструкция этапа, не запуск. `origin:{ref,hash,node_id}` — сопоставление с конкретным узлом источника; не означает выполнение procedure. Не угадывать origin по названию. Pinned hash обязателен у этих четырёх видов привязок, даже если внутри ref он optional; при наличии обоих — равен. Никаких сетевых fetch на read.

Resolver возвращает `resolved|missing|changed|unsupported` с ожидаемым/фактическим hash и причиной. Based_on/procedure/origin missing/changed/unsupported — видимая warning, сама по себе не блокирует работу; required input/evidence/task refs — blocking. Не подставлять заглушку agent_flow ради зелёного результата.

Conformance **в этой поставке** всегда `unverified` с reason `checker_unavailable`, а при проблеме ref — соответствующая причина. Нет поддержки `conforms`/`violates` без checker: schema mismatch или совпадение ids не является проверкой соответствия. Возвращать capability=false, queue/source basis hashes. Структурно неверная декларация — validation error, не мнимый checker-result. Mandatory unverified блокирует done, advisory — warning. В fixtures checker не выдаётся за реально поставленный модуль; будущий adapter требует отдельной спецификации и тестов. При отсутствии conforms_to очереди закрываются обычным образом.

### 4.7. Planner, preview, CAS и replay

Новые application API (исполнитель создаёт их; сейчас их нет):

```python
# queue_model.py: pure; context contains resolved refs/task/evidence, no hidden I/O
validate_queue(value: dict, *, path: str) -> list[dict]
queue_status(value: dict, context: dict) -> dict
ready_steps(value: dict, context: dict) -> list[dict]
# queue_execution.py: pure, deterministic
transition_queue(value: dict, request: dict, *, now: str) -> dict
# queues.py: orchestration
plan_queue_operation(ctx, *, operation: str, queue_id: str,
                     request: dict) -> QueuePlan
apply_queue_operation(ctx, *, operation: str, queue_id: str,
                      request: dict, if_plan_hash: str) -> dict
read_queue(ctx, queue_id: str) -> tuple[dict, dict]
plan_queue_type_install(ctx) -> QueueInstallPlan
apply_queue_type_install(ctx, *, if_plan_hash: str) -> dict
```

Canonical request: `request_id`, `actor`, `expected_revision` (0 для create), `payload`; step-команды включают node_id/expected_status/attempt_id, где attempt существует. request_id nonempty <=128 printable ASCII, уникален в очереди. Operation/id/path из argv нормализуются внутрь request digest; если также заданы в payload — должны совпасть. Digest не включает transport flags preview/apply/output/root path и if-hash; dataset_id включается. В create payload — draft `{record_id,title,goal,tree,based_on?,conforms_to?,on_error?,path?}`; status/open, revision1, timestamps, attempts/receipts задаёт движок. Остальные payload — поля выбранного перехода, не arbitrary object merge. Не принимать клиентские clocks/attempt ids, кроме expected attempt_id и report.observed_at.

QueuePlan: version, dataset_id, operation, canonical request/digest, **before bytes hash**, proposed_revision, semantic_after, apply_time_pointers, readset_digest, diagnostics, plan_hash. Хеш — `selection_key` детерминированного сериализуемого набора этих полей без plan_hash. Read-set: полный source/config fingerprint + sorted exact hashes control assets, реально используемых resolver inputs/prompts и max-file config; history snapshot digest только для history-read команды. Прочитанный evidence за пределами scan тоже включён явно. Прямая смена task, evidence, schema, policy или payload после preview требует нового preview. Полный corpus — консервативный вариант; изменение постороннего source тоже инвалидирует план.

Apply не загружает доверенный готовый plan с диска: получает тот же canonical request, заново строит fresh plan и сравнивает if-hash. semantic_after без final receipt; apply-time slots — JSON null строго по перечисленным JSON Pointers: root.updated, root.created при create, started_at новой attempt, finished_at закрываемой attempt, incident.created_at, decision.at, late_report.recorded_at и cancellation finished_at. Только реально назначаемые поля включены, остальные байты/семантика неизменны. Сам symbolic semantic_after с null не передаётся JSON Schema: preview строит отдельную validation-копию, заполняя slots детерминированным моментом не раньше максимального уже сохранённого timestamp. Эта копия не записывается и не входит в hash. Apply проверяет, что clock не идёт назад относительно сохранённых данных (иначе отказ до записи), присваивает один now UTC всем slots, собирает receipt и финальные bytes, повторно валидирует. Preview явно сообщает «время назначается на apply», не обещает hash ещё не существующих итоговых bytes. plan_hash не зависит от часов процесса, идентификаторы детерминированы.

Durable receipt: `{request_id,request_digest,plan_hash,revision,change_id,result}`. result — минимальный semantic outcome (queue/node/attempt/incident/status, без гигантского дерева). Не сохранять rev истории или publish outcome до commit; они неизвестны/могут меняться. Receipts не очищаются GC истории и не удаляются молча. Достижение max_file_bytes — явный отказ до записи, без eviction.

**Порядок apply под lock:** безопасно прочитать current queue → receipt lookup **до expected_revision/read-set** → если exact digest и original plan_hash, вернуть stored result `replayed=true`, `original_change_id`, `committed=true` без новых writes/timestamps/events; текущее состояние может быть уже дальше. Hash другого плана или другой payload под тем же request_id — `queue.request_conflict`. Для неизвестного request_id — fresh full plan/CAS/overlay → commit. Apply без if-hash — usage error **также при replay**. Preview для уже записанного request возвращает stored original plan_hash и replay info, не предлагает новую мутацию. Тот же ключ в другой queue допустим. Create на существующий id — только exact replay, иначе conflict.

Replayed ответ не утверждает, что индекс сейчас актуален: `index_published:null`, next_action readonly check/rebuild по диагностике. Потерянный после commit ответ или journal GC не ведут к повторной attempt. This is local idempotency, не exactly-once внешних эффектов. Повреждённый/подделанный пользователем receipt не считается защищённым от владельца файлов; validate обнаруживает структурные несоответствия.

### 4.8. Общий commit, установка, ошибки и recovery

Сначала T2, затем installer и queue apply. Никакой зависимости «installer уже транзакционный, helper будет позже».

```python
# application/source_commit.py — new, shared by move/queue/install
@dataclass(frozen=True)
class SourceChange:
    path: str
    before: bytes | None
    after: bytes | None

commit_sources(ctx, changes: tuple[SourceChange, ...], *, kind: str,
               change_id: str, metadata: dict | None = None,
               reverts_rev: str | None = None,
               control_paths: frozenset[str] = frozenset()) -> dict
publish_sources(ctx, changes: tuple[SourceChange, ...]) -> dict
```

control_paths — только вычисленный installer allowlist точных путей bundle, никогда не поле пользовательского payload; queue/move callers передают пустое множество. Обычные source paths используют общий safe-path guard, control allowlist снимает лишь запрет control-каталога, не containment/symlink/lexical проверки. Caller owns operation lock; commit_sources acquires history transaction, validates current bytes and safe paths, writes destinations before deletes, writes exact before snapshots and **один event**. History append is commit point. Helper returns committed outcome, does not rebuild. publish_sources invalidates cache/rebuilds(observe=False), failure does not rollback committed source/history. Shared `SourceCommitFailure` carries phase/result, wrappers map to queue.* / move.*; сохранить прежние classes/codes/shape для move/revert. Move wrapper composition preserves existing monkeypatch fault-injection seams либо тесты переносятся на эквивалентную точку без потери сценариев. Не «чинить» тест удалением старого error contract.

Аддитивно `record_event(...,metadata=None)` и `_record_event_locked(...,metadata=None)` с передачей аргумента по всей цепочке. Для queue metadata `{queue_id,node_id?,attempt_id?,incident_id?,request_id,request_digest,operation}`; installer metadata `{bundle:work_queue,version}`. Legacy events без metadata читаются как раньше, event actor остаётся cli. Strict readers/schema/serialization должны принимать optional metadata; history filtering — по ней, не basis grep. HistoryStore порт расширять только если текущего append_event(dict) недостаточно.

Lock order в новых путях: operation (`queues.lock` для всех queue mutations, `queue-types.lock` для install, существующий move.lock для move) → history.transaction. Не брать два operation locks и не вызывать record_event, который повторно берёт history lock, из commit_sources. Ни один новый путь не берёт operation lock, уже удерживая history. После operation lock перечитать config/registry/source свежим context; не создавать lock в preview. Это сериализует новые queue-writers, но не произвольные редакторы: CAS + осторожный rollback — граница, не OS-wide isolation.

Installer `queues types install`: использовать configured entity_types dir, безопасный allowlist control paths для bundle, не общий запрет любых `.todoc` путей. Полное отсутствие bundle → multi-file commit; все bytes exact match пакетным → no-op без history/write; частично существующий, другая/модифицированная версия → conflict с перечнем различий, ничего не дописывать/не перезаписывать. Init для нового root получает тот же пакетный источник assets. После install committed — **новый context/registry**, затем publish. Чужой dataset id/config/типы не менять. Wheel содержит все assets. Отказавший publish не превращать в «не установлен».

| Точка отказа | Обязательный результат |
|---|---|
| Невалидный input, unsafe path, stale plan, conflict, нет evidence | Без source/cache/index/history/state writes |
| Source write / snapshot / event append до commit | Откатить только собственные записи, если current равен нашим after; не затирать конкурентную правку; committed=false |
| Rollback не удался / конкурентно изменён файл | applied=null, committed=false, recovery_required=true, точные recovery_paths; exit6; не retry вслепую |
| Event append успешен, cache/reload/index publication упал | applied=true, committed=true, index_published=false, change_id; exit6, явный next_action rebuild с root |
| Процесс погиб между source write и history append | Нет обещания crash-atomic; возможны расхождения source/history. Read/validate/recovery manual, не автоматическое «попытка не происходила» |
| Process/transport потерял ответ после event | Повтор original request+hash даёт receipt replay, не вторую попытку |
| Lock остался после аварии | busy с инструкцией проверки владельца; не автоматически удалять lock по возрасту |

Обработанные OSError/TodocError покрываются rollback; не объявлять гарантии для SIGKILL/потери питания. Recovery не удаляет history как кэш. Проверять shared codes exits: usage2, validation3, access4, conflict5, incomplete6; success0. Guidance содержит исполнимые next_actions, не только текст «повторите».

### 4.9. CLI, ограниченность чтения и скил

Все ниже **будущие** команды. Global root/output/no-input наследуются существующим DiscoverableGroup/UnifiedCommand. Не переименовывать остальные команды ради очередей.

```text
todoc queues types install [--preview | --apply --if-hash HASH]
todoc queues list [--status S] [--actor ID] [--within PATH] [--fields F] [--limit N] [--cursor C]
todoc queues read --id Q [--fields F] [--budget N]
todoc queues status --id Q [--set S --input-file JSON]
todoc queues next --id Q [--limit N] [--cursor C]
todoc queues create --input-file JSON
todoc queues edit --id Q --input-file JSON
todoc queues steps list --queue Q [--status S] [--actor ID] [--limit N] [--cursor C]
todoc queues steps read --queue Q --id S [--fields F] [--budget N]
todoc queues steps status --queue Q --id S [--set S --input-file JSON]
todoc queues steps retry --queue Q --id S --input-file JSON
todoc queues steps decide --queue Q --id S --input-file JSON
todoc queues steps report --queue Q --id S --input-file JSON
todoc queues history --id Q [--step S] [--limit N] [--cursor C]
todoc queues validate --id Q
```

Для всех mutators — `--preview` default (явный флаг тоже есть), `--apply` и обязательный `--if-hash`. Status без set — read-only; set без input-file — usage error; cancel = status --set cancelled, reason+confirmation в JSON. Edit ops в payload.ops. decide payload: incident_id/decision/reason и поля §4.4. report payload: expected attempt_id/observed_at/result XOR error. JSON-файл перечитывается при каждом вызове, изменение bytes семантического payload меняет digest. Next_actions передают root/IDs/hash/input-file, но поясняют, что apply требует тот же payload; ссылка на файл сама по себе не гарантирует неизменность.

**Read defaults:** queue summary/status/progress/binding diagnostics, без всех attempts и receipts; steps list — id/type/effective_status/activation/actor последней attempt/счётчики. Steps read включает последнюю attempt; `--fields attempts` раскрывает историю выбранного узла с budget/complete/truncated. Ни receipts, ни полный stdout по умолчанию не печатать. JSON/table/markdown имеют один envelope/guidance и одинаковую семантику success/error/partial. Unknown fields/filters — existing usage diagnostics.

List/steps/next/history bounded. Default limit и budget — существующие глобальные preferences, не отдельные hardcoded значения. Selection для cursor включает dataset, source/readset fingerprint, filters, сортировку, projection; history — digest event selection. Изменение source между страницами отклоняет cursor. Read/status/next/validate не rebuild/observe. Empty next показывает reason: paused/terminal/waiting/blocked/unresolved_branch/awaiting_user, ids зависимостей/incident и действия; не просто `[]`.

Queue-builder skill: выяснить goal/acceptance, выбрать «с нуля / по источникам / по flow», получить актуальные types/prompts, составить draft, preview, разобрать diagnostics, запрашивать нужные решения; только по разрешению apply. Предлагает error policies и безопасный default ask_user; не обещает исполнения policies CLI. При возврате к успешному этапу добавляет repeat_of-узлы, при retry сверяет effect_state. Сохраняет обязательные гейты, попытки, receipts; не меняет отдельные task. Не выдаёт based_on за conforms_to и не включает mandatory conformance без объяснения блокировки checker_unavailable. Не заявлять, что unit-тест доказывает корректность поведения любой модели: нужны два воспроизводимых ручных сценария.

### 4.10. Общий validator и все пути записи

`validate_queue` — один чистый structural/semantic validator в общем `_validate_records` и queue-use-case. Проверяет текущее дерево, ownership, ids, transitions-state consistency, clocks, selected branch, on_error targets, incidents/attempt refs, receipt uniqueness/revision bounds. Для shared validate использовать parsed_record из overlay; test candidate отличается от on-disk, disk намеренно невалиден. Контекстные проверки refs — отдельно `resolve_queue_context`; validate CLI согласован с общим validate, не имитирует проверку истории по одному snapshot.

**Generic create/edit/status:** read routes допустимы. Для work_queue любые generic semantic writes, включая `records create`, отказывают `queue.semantic_write_required` и ведут к queues. Существование schema/type assets не означает разрешение generic обхода. Guard в низком generic `apply_write_plan` проверяет **before и after entity_type**, а не только выбранную CLI-команду: records edit/status/create и docs edit JSON не обходят его, смена entity_type в/из work_queue тоже запрещена. Queue apply идёт через отдельный source_commit, без пользовательского bypass-флага. Дополнительно проверить все альтернативные source writers и зафиксировать их политику: docs/records delete, move, revert, fix, config edits. Смысловые queue-переходы только queues; удаление work_queue generic delete запрещено (использовать cancel), generic revert source queue запрещён с guidance на recovery, перемещение bytes без изменения queue-модели допустимо по существующим move/CAS правилам. Если shared move/revert затрагивает queue bytes/refs, overlay semantic validation обязательна; нельзя незаметно переписать attempts/receipts. Универсальный queue rework/revert вне v1.

**Прямой редактор + sync остаётся разрешён.** Sync проверяет уже записанный snapshot, выдаёт ошибки без обещания откатить редактор, history event остаётся обычным sync, не queue.transition. Не синтезирует actor/attempt/effect resolution из diff и не утверждает, что прошлый переход был авторизован. Semantic CLI отклоняет текущий невалидный snapshot до preview/apply; пользователь исправляет его явно. Shared validator не может доказать неподдельность намеренно согласованной ручной правки владельца файлов — документированная граница доверия. Общий sync не переделываем в новый транзакционный редактор.

### 4.11. Файловая карта

| Создать / изменить | Ответственность |
|---|---|
| `src/todoc/application/source_commit.py`; `move.py`, `history.py` | Shared commit/publish; compatible move-wrapper; optional metadata exact writer |
| `src/todoc/data/queue/{type.json,schema.json,template.json,prompts/{read,create,edit,delete}.md}` | Единственный пакетный bundle; корректные поддержанные descriptor keys, без выдуманного allowed_statuses entity |
| `src/todoc/application/queue_assets.py`, `src/todoc/config.py` | Независимый от service ресурсный reader и bundle fresh init; не изменять существующий root тихо |
| `src/todoc/application/queue_model.py` | Pure validation/readiness/status |
| `src/todoc/application/queue_execution.py` | Transitions, policy, incidents, attempts, edit semantics |
| `src/todoc/application/queue_bindings.py`; `skills.py` | Typed refs/common skill resolver, unverified conformance |
| `src/todoc/application/queues.py` | Reads, planner, install, apply orchestration, receipts |
| `validator.py`, `write.py`, `sync.py`, relevant delete/revert paths | Shared semantic validation, guard и честные границы sync |
| `src/todoc/cli.py`, `src/todoc/data/guidance/ru.json` | CLI/discovery/envelope/guidance; проверить реальный каталог перед правкой |
| `tests/unit/test_source_commit.py`, `test_queue_{assets,model,execution,bindings,write}.py` | Новые unit/fault suites |
| `tests/cli/test_cli_queues.py`, `tests/integration/test_queue_lifecycle.py` | Полный argv и E2E |
| `tests/unit/test_queue_builder_skill.py`, `demo/skills/process/queue-builder/SKILL.md` | Собственный скил, проверка доступности/argv |
| README/SKILL, `docs/state`, demo/HOME, `demo/notes/agent-contract.md` | Эксплуатация и маршрутизация; generated CLI ref/demo-copies только штатными tools |

#### Контекст чистой модели после T4

`context.tasks` — map record_id → данные самостоятельной task с исходным status и optional resolution (`resolved|missing|changed|unsupported`); отсутствующая task блокирует этап. `context.references` — map `reference_key(ref)` → `{status: resolved|missing|changed|unsupported}`; reference_key — canonical JSON (sort_keys, compact separators, Unicode), включает pinned hash внутри ref. В T6 resolver заполняет эти данные; модель не читает диск и ничего не запускает. Без контекста входы и evidence считаются отсутствующими, а conformance не становится verified.

`queue_status` возвращает record_id/revision/status/status_reason, steps с activation/effective_status/ready/blockers/actor/временем/последним результатом и причиной, counts/ready_count/can_finish/finish_blockers. `ready_steps` — только ready rows в порядке tree.nodes. Структурно невалидный snapshot отклоняется, а не приводит к частичному обходу графа. Допустимые ручные snapshot-правки не доказывают историческую подлинность.

### 4.12. Уточнения перед T5–T8 (аудит 2026-11-30)

Сверка §4 с кодом после T4 (`queue_model.py`, `source_commit.py`, `queues.py`, packaged schema,
`cli.py`, guidance). Это инженерные уточнения в рамках принятого профиля §1: ни одно не меняет
пользовательских решений (task read-through, unverified conformance, error policy, append
`repeat_of`). Где §4.1–4.11 и этот раздел расходятся, действует этот раздел.

**A. Порядок задач.** T6 — жёсткий вход T7/T8, не «параллельная» задача: done требует
доступного evidence (§4.1), read-set включает реально прочитанные resolver inputs (§4.7),
а без resolver apply не может заполнить `context.references`/`context.tasks`. Порядок
исполнения: T5 → T6 → T7 → T8. Тесты T5 используют context-fixtures, как и T4.

**B. CAS-флаг.** Единый CLI уже перевёл CAS на `--if-hash`; `--if-plan-hash` — устаревший
алиас (`cli.py:_cas_precondition`, Stage 16). Очереди используют `--if-hash` с тем же
алиасом; §4.4/§4.9 исправлены. Внутренние имена параметров (`if_plan_hash`) не важны.
Формат значения — hex `selection_key` (как у installer и `receipt.plan_hash`).

**C. Чистый API переходов (T5).** Сигнатура §4.7 расширяется:

```python
transition_queue(value: dict, request: dict, *, context: dict,
                 now: str | None) -> Transition
# Transition(after: dict, slots: tuple[str, ...], outcome: dict)
```

`context` — тот же формат, что у `queue_status` (§4.11): done проверяет evidence/answer,
resume перепроверяет зависимости. При `now=None` все apply-time поля пишутся как `null`
и перечисляются в `slots` (JSON Pointers §4.7); при заданном `now` поля заполнены, `slots`
пуст. `outcome` — минимальный semantic result для receipt. Функция не читает диск, часы
и не создаёт uuid. Форма payload каждого перехода (JSON Schema) живёт в T5 рядом с
переходами; T7 добавляет только envelope `request_id/actor/expected_revision/payload`,
digest и planner.

**D. Производные id (T5).** `attempt_id = "att-" + h(queue_id, node_id, request_id)`,
`incident_id = "inc-" + h(queue_id, request_id)`, где `h` — первые 16 hex sha256 от
канонического JSON массива. `change_id = "queue:" + первые 32 hex sha256(dataset_id,
queue_id, request_id, request_digest)` (T8). Позиция в массиве в id не входит.

**E. Политика (T5).** `policy_hash = sha256` канонического JSON
`{"node": node.on_error|null, "queue": root.on_error|null}` на момент ошибки.
`matched_rule_id`: `node:<rule_id>`, `queue:<rule_id>`, `node:default`, `queue:default`,
`builtin:ask_user` — id правил узла и корня не конфликтуют, а слово `default` не
перекрывает правило с таким id. Встроенный `ask_user` пишет фиксированный непустой
`prompt`. Занятый/отработанный target → `selected_action` остаётся выбранным route,
`status=awaiting_user`, `reason={code:"handler_unavailable",...}` (validator T4 уже
исключает такой route из занятых targets). Schema не меняется.

**F. Состояния очереди и разрешённые операции (T5).** Дополняет таблицу §4.3:

| Операция | open / in_progress | paused | done | cancelled |
|---|---|---|---|---|
| start, resume, waiting/blocked, step done/failed | да | нет — только `report` | нет | нет |
| step cancelled | да | да | нет | нет |
| decide route / stop | да | да | нет | нет |
| decide retry, steps retry | да | нет (§4.3) | нет | нет |
| report: открытая attempt | — (использовать status) | закрывает по обычным правилам, failed → incident+policy | нет | — |
| report: attempt с outcome cancelled | append `late_reports` | append `late_reports` | нет | append `late_reports` |
| edit | да | да | нет | нет |
| queue resume (`status --set in_progress`) | — | → `in_progress`, если есть attempts, иначе → `open` | нет | нет |

Late report допустим и для attempt, отменённой отменой этапа (validator T4 это уже
разрешает), не только отменой очереди. `observed_at` не раньше `started_at` attempt.

**G. Retry без incident (T5).** Для cancelled-этапа без incident reason/actor повтора
хранятся в `receipt.result` и history metadata; `execution` получает `pending` без `reason`.
Schema не расширяется. Следствие принятого контракта, не дефект: stop по required
failed-этапу оставляет очередь незакрываемой, пока этап не повторён; остаётся отмена
очереди с подтверждением.

**H. Формы edit-операций (T5).** Каждая операция — объект с `op`; запрос несёт `reason`.

- `add_node {node}` — без `execution` (движок задаёт `pending`/`[]`) либо с `task_ref`.
- `edit_pending_node {id, set}` — `set` ⊆ `prompt`, `props.acceptance`,
  `props.extensions`, `props.required` только `false→true`, `input_refs`, `procedure`,
  `origin`, `on_error`; узел pending без attempts.
- `add_edge {edge}`, `remove_edge {id}` — «затронутые» = `edge.to` и все его потомки:
  ни один не начат и нет прочитанного успешного task_ref. Branch-ребро: источник-question
  ещё не начат. Ребро от done-источника к новому узлу разрешено.
- `set_policy {target: "queue"|<node_id>, on_error: policy|null}` — `null` возвращает
  к следующему уровню, затем `builtin:ask_user`; действует на будущие ошибки.
- `set_bindings {based_on?, conforms_to?}` — только добавление; дубликат по
  `reference_key` отклоняется; mandatory не понижается. `procedure`/`origin` узла —
  через `edit_pending_node`.

**I. Planner (T7).** `request_digest = "sha256:" + sha256` канонического JSON
(`sort_keys`, компактные разделители, UTF-8) массива `[1, dataset_id, operation,
queue_id, node_id|null, request_id, actor, expected_revision, payload]`.
`plan_hash = selection_key([...полей QueuePlan без plan_hash])`. Read-set =
`source_fingerprint` (включает config и сам файл очереди) + отсортированные hashes
assets установленного bundle в настроенной папке типов + bytes evidence/inputs вне scan,
прочитанных resolver. Validation-копия заполняет slots максимальным уже сохранённым
timestamp (для create — `created` равен этому же значению). Формат времени фиксированной
ширины `YYYY-MM-DDTHH:MM:SSZ`; сериализация файла очереди —
`json.dumps(indent=2, ensure_ascii=False) + "\n"`. Поэтому размер итоговых bytes
известен на preview, и проверка `limits.max_file_bytes` (default 10 MiB) — до записи.
Это обязательно: scanner помечает файл больше лимита как `unsupported`, и очередь
исчезла бы из индекса.

**J. Часы (T7/T8).** Apply берёт один `now` (UTC, секунды); `now` меньше максимального
сохранённого timestamp → `queue.precondition_failed` (exit 5) до записи; равенство
допустимо (validator сравнивает нестрого).

**K. Apply (T8).** Lock `.todoc/locks/queues.lock` для всех очередей. History kind —
`queue.<operation>` (`queue.create`, `queue.edit`, `queue.status`, `queue.step.status`,
`queue.step.retry`, `queue.step.decide`, `queue.step.report`); metadata §4.8, причина
edit — в `receipt.result`. Отображение `source.*` → `queue.*`: `hash_mismatch` →
`queue.plan_stale` (5), `target_exists` у create → `queue.request_conflict` (5),
`write_failed`/`history_failed`/`rollback_failed`/`index_failed` → одноимённые `queue.*`
(6). Для `queue.index_failed` next_action — `todoc index rebuild --root <R> --apply`
(тот же путь, что `move.index_failed`).

**L. Коды и guidance.** Новые коды по мере появления получают подсказки в `ru.json`;
сейчас без подсказок уже испускаемые installer `queue.bundle_conflict`,
`queue.bundle_path_invalid`, `queue.install_failed`, `queue.index_failed` — добавить в T8,
не откладывать до `test_guidance_for_every_queue_code` (T9). Ожидаемые новые коды T5–T8:
`transition_invalid`, `precondition_failed`, `effect_unknown`, `replan_required`,
`request_conflict`, `plan_stale`, `request_invalid`, `file_too_large`, `not_found`,
`write_failed`, `history_failed`, `rollback_failed`.

**M. Bundle.** До выхода CLI установки (T9) packaged schema можно менять на месте: ни
один root её ещё не установил (в демо `work_queue` отсутствует). После T9 любое изменение
bytes bundle — новая `version` и отдельная миграция, иначе installer честно вернёт
`queue.bundle_conflict`. Уточнения A–L schema не меняют.

**N. Временная граница.** До T9 generic `records edit/status` и `docs edit` ещё не
защищены guard'ом §4.10; очереди после T8 существуют только в тестах и не публикуются
пользователю.

## 5. Задачи

Порядок зависимостей: T1 → T2 → T3 → T4 → T5; T6 после T4, до T7 (жёсткий вход T7/T8, §4.12 A); T7 → T8 → T9 → T10 → T11 → T12. T5 использует resolver interface §4.6 через fixtures, не собственный filesystem resolver. Для каждой задачи: исходники + tests → целевые проверки → исправления → PASS → evidence в §8. Все новые test names ниже — **планируемые**, не существующие/пройденные сейчас.

### T1. Зафиксировать baseline и трассировку

**Файлы:** этот план/идея, scratch вне Git. **Вход:** §1–4, branch note. **Выход:** baseline runtime/data, отсутствие незаписанных решений.

- [x] Перечитать AGENTS, queue-builder prerequisites и текущие symbols §4.0. Зафиксировать branch/base/status; не переключать ветку.
- [x] Снять `.venv/bin/todoc status --root demo`, types list, validate --all, check-config, docs links, stale. Сохранить идентичности owner/dependency двух исторических stale, не ACK.
- [x] Снять полный baseline pytest/coverage, отделить существующие падения от регрессий. Команды полного гейта T12.
- [x] Сверить матрицу §1 с задачами и подтвердить, что реализация разрешена отдельным поручением. Не повторять уже решённые вопросы task/conformance/cycles. При новом конфликте требований остановить только соответствующее изменение и исправить спецификацию, не угадывать.

**Приёмка:** baseline записан; нет архитектурного TBD и скрытого сужения пользовательского объёма. Никакого нового approval всей архитектуры T1 не требует.

### T2. Общий source commit и metadata без регрессии move

**Файлы:** source_commit.py, move.py, history.py, exact-event reader/schema при необходимости; tests/unit/test_source_commit.py, существующие test_history_move.py/test_history.py.

- [x] Реализовать API §4.8, fixed lock ownership, split commit/publish, strict paths/CAS/snapshots/rollback; move wrapper сохраняет прежний контракт.
- [x] Добавить optional metadata writer/reader; roundtrip queue metadata и legacy без metadata, actor=cli не менять.
- [x] Tests `test_commit_lock_order`, `test_commit_rollback_does_not_clobber_foreign_bytes`, `test_commit_append_is_commit_point`, `test_queue_metadata_roundtrip`, `test_move_error_contract_unchanged`; fault на каждом write/snapshot/append/publish.
- [x] Run `.venv/bin/python -m pytest tests/unit/test_source_commit.py tests/unit/test_history_move.py tests/unit/test_history.py -q` → PASS. Сравнить прежние move/revert codes/results; тесты не ослаблять.

**Выход:** queue/install больше не зависят от слабого apply_write_plan и не импортируют move-use-case как storage.

### T3. Bundle типа и безопасная установка

**Файлы:** data/queue/*, queue_assets.py, config.py, queues.py installer, tests/unit/test_queue_assets.py.

- [x] Создать строгую JSON Schema и валидный template из двух pending action с requires, пустыми incidents/receipts/attempts; CRUD prompts направляют запись через queues.
- [x] Fresh init использует общий пакет. Existing root только `queues types install`, custom configured dir учтён, отсутствие/полный exact match/частичный/чужой bundle различаются.
- [x] Installer plan включает bytes всех control assets, config/readset hash; apply через T2, затем reload context и publish. Preview/no-op без побочных writes/events.
- [x] Tests `test_fresh_init_has_queue_assets`, `test_existing_root_install_is_explicit`, `test_partial_bundle_refused`, `test_modified_user_schema_never_overwritten`, `test_custom_entity_type_directory_install`, `test_control_install_reloads_context`, `test_assets_in_wheel`, `test_template_validates`.
- [x] Run `.venv/bin/python -m pytest tests/unit/test_queue_assets.py tests/unit/test_type_assets.py tests/unit/test_config_envelope.py -q` → PASS; проверить package-data wheel через tmp artifact, не коммитить wheel.

**Выход:** один реальный bundle для fresh/existing datasets, без тихой модификации пользовательских настроек.

### T4. Модель, shared validation, readiness и task read-through

**Файлы:** queue_model.py, validator.py:_validate_records, tests/unit/test_queue_model.py, tests/unit/test_queue_model_invariants.py; data/queue/schema.json и guidance/ru.json.

- [x] Реализовать validate_queue/ready_steps/queue_status §4.1–4.3; pure context, timestamps, ownership XOR, refs/ids, receipt/incident integrity.
- [x] Зафиксировать fixtures: линейный граф, diamond, selected/unselected branches, unresolved upstream branch, failed dependency, dormant и activated handler, unknown task status.
- [x] Единый validator использует overlay parsed_record, не перечитывает disk. Unknown managing fields отклоняются с pointer.
- [x] Tests `test_duplicate_and_dangling_ids_have_pointer`, `test_overlay_queue_validation_uses_candidate`, `test_task_ref_has_no_shadow_status`, `test_unresolved_branch_is_not_inactive`, `test_selected_branch_join`, `test_failed_required_source_blocks_done`, `test_dormant_handlers_do_not_block_done`, `test_common_validate_matches_queue_validate`.
- [x] Run `.venv/bin/python -m pytest tests/unit/test_queue_model.py tests/unit/test_queue_model_invariants.py tests/unit/test_validator.py -q` → PASS.

**Выход:** без неопределённого ambiguous join; `next` объясняет каждый blocker.

### T5. Переходы, policies, incidents и edits

**Уточнения:** §4.12 C–H, L.

**Файлы:** queue_execution.py, tests/unit/test_queue_execution.py; pure model assertions.

- [x] Реализовать всю таблицу §4.3 и отказ для остальных пар, инъекцию clock/id derivation; retry pending без новой attempt до start.
- [x] Ordered matching/default §4.4, snapshot policy_hash, все четыре action, human decision, одноразовый handler и fallback handler_unavailable. Error attempt и incident сохраняются одним результатом transition.
- [x] Safety resolution для unknown/applied; успех handler не закрывает источник; cancellation/paused/report/late_reports без rewrite прошлых outcomes.
- [x] Structured edit §4.5, append repeat_of, запрет снижения required/mandatory, edge changes после использования.
- [x] Tests `test_attempt_lifecycle_preserves_actor_time_error`, `test_cli_error_routes_to_recovery`, `test_error_rule_order_and_exact_match`, `test_error_falls_back_to_user`, `test_used_handler_falls_back_without_losing_error`, `test_human_answer_needs_no_fake_file`, `test_repair_does_not_complete_required_source`, `test_unknown_effect_requires_resolution`, `test_retry_cannot_bypass_awaiting_user_or_stop`, `test_retry_creates_attempt_only_on_start`, `test_retry_does_not_reopen_success`, `test_late_report_preserves_cancelled_outcome`, `test_edit_preserves_attempts_receipts_and_gates`.
- [x] Run `.venv/bin/python -m pytest tests/unit/test_queue_execution.py tests/unit/test_queue_model.py -q` → PASS; parameterized forbidden-transition matrix.

**Выход:** нет неявного runner/loop/внешнего retry и потери истории.

### T6. Resolver и честные привязки

**Файлы:** queue_bindings.py, skills.py/shared resolver seam, tests/unit/test_queue_bindings.py; tests/unit/test_skills_scan.py regression.

- [x] Typed refs §4.6, containment, actual/pinned hash, source changes, отсутствие сети. Повторно использовать skills resolution, не новые path conventions.
- [x] Разделить blocking inputs/evidence/task и advisory provenance/procedure/origin. Conformance checker unavailable, mandatory blocks done, advisory warning; без фальшивого verified/violates.
- [x] Tests `test_based_on_never_implies_conformance`, `test_procedure_does_not_execute`, `test_origin_is_not_name_match`, `test_binding_missing_changed_unsupported`, `test_skill_vault_hash_and_containment`, `test_unverified_required_blocks_done`, `test_no_obligation_queue_can_finish`.
- [x] Run `.venv/bin/python -m pytest tests/unit/test_queue_bindings.py tests/unit/test_skills_scan.py -q` → PASS.

**Выход:** текущий контракт не требует будущего agent_flow adapter.

### T7. Детерминированный planner, receipts и read-set

**Вход:** T6 (§4.12 A). **Уточнения:** §4.12 B, I, J, L.

**Файлы:** queues.py planner/read functions, tests/unit/test_queue_write.py.

- [x] Request schemas по операциям, canonical digest/QueuePlan §4.7, разрешённые apply-time JSON Pointers. Нет случайного now/uuid в preview, no write cache/observe.
- [x] Full source/config+explicit controls read-set, evidence вне scan, source changes invalidate. Shared validator на материализованной validation-копии semantic_after overlay (§4.7).
- [x] Receipt lookup exact replay до старых expected_revision; original hash обязателен; create conflict/replay; size cap без silent eviction.
- [x] Tests `test_preview_has_no_side_effects`, `test_preview_clock_independent`, `test_apply_clock_only_allowed_pointers`, `test_payload_changed_blocks_apply`, `test_task_evidence_control_change_stales_plan`, `test_replay_uses_original_hash`, `test_changed_payload_conflicts_before_replay`, `test_history_gc_does_not_repeat_operation`, `test_receipt_size_limit_is_prewrite_error`.
- [x] Run `.venv/bin/python -m pytest tests/unit/test_queue_write.py -q` → PASS для planner/replay portions.

**Выход:** apply может recompute без доверия к присланному plan, нет противоречия hash/replay.

### T8. Apply и recovery через shared commit

**Уточнения:** §4.12 D, J, K, L.

**Файлы:** queues.py apply/install integration, source_commit.py mapping; test_queue_write.py/test_source_commit.py.

- [x] Operation lock → fresh context → receipt/CAS → validate final candidate → source commit one event → publication. Queue source+receipt+incident — одни bytes, не три независимых записи.
- [x] Сохранить outcomes §4.8; index failure committed=true, replay не делает второй event. Recovery next_action с root/change_id, no blind retry внешнего действия.
- [x] Tests `test_two_writers_one_revision_wins`, `test_history_failure_rolls_back_queue`, `test_queue_postcommit_failure_and_replay`, `test_queue_rollback_failure_reports_paths`, `test_cancel_never_changes_task`, `test_create_replay_after_response_loss`, `test_error_and_incident_commit_together`.
- [x] Run `.venv/bin/python -m pytest tests/unit/test_queue_write.py tests/unit/test_source_commit.py tests/unit/test_history_move.py -q` → PASS; fault matrix §4.8 полностью покрыта.

**Выход:** no crash-atomic/external-exactly-once promises beyond tested guarantees.

### T9. Весь CLI и отсутствие generic обходов

**Файлы:** cli.py, write.py и альтернативные source writers по §4.10, guidance catalog, validator/sync integration; tests/cli/test_cli_queues.py, contract tests.

- [x] Весь argv §4.9, install, decide/report, read-only status без set. Preview/apply, output/no-input, bounded reads/cursors, root propagation, next_actions roundtrip.
- [x] Guard before/after work_queue в низком generic write path; records create/edit/status/docs edit JSON не обходят. Generic deletion/revert, если такие маршруты существуют, явно запрещены для queue; move без semantic rewrite допустим. Inventory всех actual write callsites приложить к evidence; если новый маршрут — добавить regression.
- [x] Direct edit+sync: validate current snapshot/history sync, не фиктивная queue transition. Не обещать rollback уже выполненной внешней правки.
- [x] Tests `test_queue_argv_roundtrip`, `test_json_table_markdown_success_failure_partial`, `test_collection_cursor_binds_source_snapshot`, `test_next_readonly`, `test_invalid_queue_mutation_does_not_route`, `test_generic_record_routes_cannot_bypass_transition`, `test_docs_json_edit_cannot_bypass`, `test_entity_type_change_cannot_bypass`, `test_queue_delete_revert_guidance`, `test_sync_reports_invalid_external_state`, `test_guidance_for_every_queue_code`.
- [x] Run `.venv/bin/python -m pytest tests/cli/test_cli_queues.py tests/cli/test_cli_contract.py tests/cli/test_unified_e2e.py tests/unit/test_sync.py tests/unit/test_sync_foundations.py -q` → PASS.

**Выход:** runtime доступен целиком, не только happy-path команды из примера.

### T10. Скил построения и адаптации

**Файлы:** demo/skills/process/queue-builder/SKILL.md, SKILL.md/routing, tests/unit/test_queue_builder_skill.py.

- [x] Реализовать сценарии §4.9: goal/acceptance, с нуля/по источникам/по flow, error policy, ask user, preview/apply и effect reconciliation.
- [x] Не требует flow, не меняет task, не выдумывает checker, для повторной успешной работы append repeat_of. Использует только реально появившиеся T9 команды.
- [x] Tests `test_builder_skill_is_discoverable`, `test_builder_has_no_flow_requirement`, `test_builder_uses_only_available_cli`, `test_builder_cannot_remove_required_gate_silently`.
- [x] Run `.venv/bin/python -m pytest tests/unit/test_queue_builder_skill.py -q`; CLI skills tree/read без truncated; два ручных сценария на temp dataset с сохранением шагов и ожидаемых результатов.

**Выход:** собственный discoverable skill, сторонние скилы не править.

### T11. Сквозная проверка и эксплуатационная документация

**Файлы:** tests/integration/test_queue_lifecycle.py; README/SKILL, docs/state/03-cli-reference.md, 08-records-and-relations.md, 09-storage-and-index.md, 10-testing-and-quality.md, 12-agent-operations.md; demo/HOME, agent-contract, generated copies штатными tools.

- [x] Полный сценарий §1 в новом процессе, без скрытого state; проверка actors/timestamps/revisions/events/receipts и bounded вывода.
- [x] Сценарии: policy CLI error→handler→retry; unmatched→ask_user; used handler→новый append; based_on drift; mandatory unverified blocking; task read-through; cancel→late report; postcommit index failure→replay.
- [x] Tests `test_queue_lifecycle_new_session`, `test_queue_based_on_not_tied_to_template`, `test_queue_conformance_never_claimed_without_checker`, `test_queue_cancel_preserves_completed_attempts`, `test_queue_no_available_step_explains_block`.
- [x] Run `.venv/bin/python -m pytest tests/integration/test_queue_lifecycle.py tests/cli/test_cli_queues.py -q` → PASS. Штатная регенерация CLI reference и `.venv/bin/python tools/render_cli_reference.py --check`; demo-copies через tools/refresh_demo_state.py + sync/read.
- [x] Счётчики типов/команд/docs/tests от фактического CLI, не арифметика на старых числах. Не закрывать соседние agent_flow/dev-lifecycle идеи.

**Выход:** команда и её реальные ограничения документированы, examples воспроизводимы.

### T12. Финальный аудит, гейты и передача

- [x] Сверить матрицу §1, все контракты §4 и [[bug-queue-error-policy]], [[bug-queue-state-and-branches]], [[bug-queue-preview-replay]], [[bug-queue-install-and-generic-bypass]], [[bug-queue-history-and-commit-contract]] с тестами. Исправление текста этих репортов не закрывает runtime-обязательства.
- [x] Полный гейт покрытия §6 без исключения новых ветвей; при failure остановиться, исправить, повторить.
- [x] Validate/config/links/stale/diff checks §6; сравнить состав старых stale, не ACK ради нуля. Записать фактические команды/результаты в §8.
- [x] Нет scratch/build/cache/fixture-secrets в Git, не удалена история. Plan/idea ещё active/planned до явного подтверждения закрытия. Commit/push/merge только по отдельному поручению, на текущей ветке.

**Выход:** проверенная реализация и честный отчёт, не одна отметка «готово».

## 6. Definition of Done

- [x] Все требования §1 выполнены, T1–T12 имеют evidence; нет откладывания error policy или обходов «на потом».
- [x] Bundle fresh/existing/custom-dir работает без перезаписи чужих assets, wheel полон.
- [x] Status/actor/time/result/error/attempts/incidents/decisions/late reports и append repeat_of проверены, старые данные не стираются.
- [x] Conformance unverified честная; mandatory blocks; task_ref только read-through.
- [x] Preview/replay/CAS/fault matrix/shared move regression и generic writes закрыты тестами.
- [x] Нет скрытого runner/new journal/external-exactly-once claim; ручное редактирование/sync описано честно.
- [x] Полный pytest и TOTAL 100% **строк и ветвей**, zero diagnostics/config issues/broken links, документация и фактические счётчики актуальны. (check-config: `ok=true`, 21 предупреждение `config.legacy_type_id` старых дефисных типов — мягкое правило плана таксономии `.todocignore`/snake_case, к очереди не относится; см. §8 T12.)
- [x] Пользователь отдельно подтвердил terminal statuses; только после этого меняются plan/idea/bug statuses.

Будущие реализационные гейты (на аудите плана не запускались):

```bash
.venv/bin/python -m coverage run --branch --source=src/todoc -m pytest -q
.venv/bin/python -m coverage report -m --fail-under=100
.venv/bin/python tools/render_cli_reference.py --check
```

Data/document gates (исполняются и при этом аудите):

```bash
.venv/bin/todoc validate --root demo --all
.venv/bin/todoc check-config --root demo
.venv/bin/todoc docs links --root demo --limit 1000
.venv/bin/python tools/linkcheck.py demo
.venv/bin/python tools/linkcheck.py
.venv/bin/todoc stale --root demo
git diff --check
```

Проверять envelope ok/diagnostics/issues/broken и complete/truncated/next_cursor, не один exitcode. `docs links` выдаёт unresolved links: ожидается total=0, complete=true, truncated=false. Stale сравнивать по owner+dependency, не числу. Чтение/гейты не служат доказательством ещё отсутствующего runtime.

## 7. Риски и митигации

| Риск | Митигация / владелец |
|---|---|
| Ошибку записали, а handler занятый | Incident fallback ask_user без потери исходной ошибки; append новых этапов; T5 |
| Join скрыл unresolved/failed required | Формальный топологический расчёт §4.2 и diamond fixtures; T4 |
| Retry повторяет внешний эффект | effect_state + explicit resolution + human repeat_authorized; T5/T10 |
| Политика превращена в shell runner | Только transitions/readiness, никакого subprocess/eval; T5/T9 |
| Mandatory unverified неожиданно блокирует всё | Не добавлять без объяснения; checker отсутствует явно; T6/T10 |
| Два автора/прямой редактор | Lock + full readset/CAS; осторожный rollback, не distributed isolation; T7/T8 |
| Общий helper ломает move/revert | Compatible wrapper, unchanged diagnostics и fault matrix, полный coverage; T2 |
| Generic writer или type change обходят переход | before+after guard и inventory writer routes; честная граница direct sync; T9 |
| Receipts/attempts растут | max_file_bytes, bounded read, отказ до записи, no silent eviction; T7/T9 |
| Process crash между source/history | Явная граница гарантии, recovery_paths/validate, никакого blind repeat; T8/T11 |

Открытые репорты, созданные при аудите (дефекты **предыдущего плана**, не заявления о runtime-баге ещё не реализованной очереди):

- [bug-queue-error-policy](../../bugs/archive/bug-queue-error-policy.md): error policy и error branch/ask-user — §4.4, T5/T9.
- [bug-queue-state-and-branches](../../bugs/archive/bug-queue-state-and-branches.md): state machine/joins/typed decision evidence — §4.1–4.3, T4/T5.
- [bug-queue-preview-replay](../../bugs/archive/bug-queue-preview-replay.md): preview slots/original hash/replay — §4.7, T7/T8.
- [bug-queue-install-and-generic-bypass](../../bugs/archive/bug-queue-install-and-generic-bypass.md): ordering install/shared commit/configured dir/generic bypass — §4.8/4.10, T2/T3/T9.
- [bug-queue-history-and-commit-contract](../../bugs/archive/bug-queue-history-and-commit-contract.md): metadata exact writer/shared commit/move compatibility — §4.8, T2/T8.

Предлагаемые семейства diagnostics: queue.schema_invalid, graph_cycle/graph_dangling/graph_component_invalid, transition_invalid, precondition_failed, evidence_missing, effect_unknown, reference_missing/reference_changed/reference_unsupported, conformance_unverified, request_conflict, plan_stale, semantic_write_required, task_readonly, replan_required, handler_unavailable, write_failed/history_failed/rollback_failed/index_failed. Общие usage/access/cursor/size codes переиспользовать; не создавать дубликат с новым именем ради префикса. Для реально испускаемых кодов — i18n/guidance/exit/CLI regression.

## 8. Прогресс и отклонения

- 2026-11-28: исходный план создан по идее; runtime не менялся, реализация не начиналась.
- 2026-11-28: аудит по новому поручению. Полностью прочитаны AGENTS/план/идея; проверены entrypoints §4.0, общий commit move, history writer/lock, overlay validator, sync, paging/fingerprint, config/type assets, skills resolver и тестовые seams.
- Пользователь разрешил read-through-only task, честную unverified conformance без checker, error-specific policy; дополнительным ответом выбрал append новых этапов при возврате к успешной работе. Общий approval-gate старой T1 снят: теперь T1 — baseline, не повторное проектирование.
- Исправлены пять групп дефектов, заведены открытые [[bug-queue-error-policy]], [[bug-queue-state-and-branches]], [[bug-queue-preview-replay]], [[bug-queue-install-and-generic-bypass]], [[bug-queue-history-and-commit-contract]] после поиска дублей; текст исправлен, runtime/test obligations не закрыты. Последовательность изменена: общий commit T2 **до** installer T3; правила branches/policy/replay/generic guards заданы явно.
- Baseline аудита: validate 531 documents / diagnostic_count=0; check-config issues=0; stale=2 (plan/interop-exports-dmn-asl-rasa.md ← ideas/interop-exports.md; plan/metadata-overview-and-harness-efficiency.md ← bugs/bug-no-type-overview-query.md). Не ACK. После добавления пяти репортов счётчики снимаются заново.
- Текущая ветка `arena/618c7963-todoc`, base `8b5d281581bbfdda22c745d12a945754faea4716`. Commit/push/merge не выполнялись. Scratch evidence в ignored tmp_kb_skills_audit/queue-plan-audit, не часть поставки.
- Проверки аудита: validate — 536 документов, 0 диагностик; check-config — 0 issues/warnings; docs links — 0 unresolved, complete=true/truncated=false (949 total links на момент проверки); linkcheck demo — 936 ссылок / 0 broken, repository — 1523 / 0 broken; inventory багов — 80, complete=true/truncated=false; git diff --check — чисто. Состав и evidence обоих baseline stale полностью совпали, новый план fresh. После исправления названий обязательных секций template план повторно sync/read/validate без диагностик.
- Runtime pytest/coverage сознательно не заявляются пройденными этим аудитом: src/tests не изменялись. Все будущие гейты перечислены в T12/§6. Терминальные статусы не менялись; реализационные чекбоксы не отмечены.

### Исполнение: T1

- Пользователь поручил реализацию. Ветка arena/618c7963-todoc; фактический HEAD при старте 61c678ed6c4be0c670d3f7f5b3169da7ae69546f (base из branch note 8b5d281581bbfdda22c745d12a945754faea4716). Ветка не менялась.
- Baseline: полный pytest PASS; coverage TOTAL 9627 statements / 3654 branches / 100%. Validate/config/links без ошибок; две предсуществующие stale сохранены, их path/evidence записаны в ignored evidence.
- Исторические untracked документы аудита и README/HOME сохранены. Отдельных task-records и Git-коммитов не создавалось.

### Исполнение: T2–T3

- T2: `source_commit.py` — SourceChange, безопасные source/control paths, CAS, exact snapshots/одно event, rollback без затирания чужих байтов, явный commit point, отдельный publish. Ошибка освобождения history lock после append сохраняет committed=true. Совместимый move facade сохраняет move.* / MoveFailure и действующие fault-injection seams.
- History exact writer принимает optional JSON-native metadata; legacy events не меняются, actor=cli. Metadata валидируется до публикации source. Общий HistoryStore порт не расширялся: append_event(dict) уже достаточен.
- T3: единый пакет work_queue (descriptor/schema/template/4 CRUD prompts), fresh init, явный application installer с preview/hash. Existing roots не изменяются автоматически. Exact match — no-op; partial/modified/extra bundle — conflict; configured entity_types dir и symlinks проверяются; после commit новый context перед publish. CLI types install появится в T9, сейчас это только application API.
- Ruling: ресурсный reader вынесен в queue_assets.py и импортируется в queues.py — это исключает цикл config → queues/service → config при init; пакетный источник остаётся один. build tooling setuptools>=77/wheel>=0.45 добавлен только в dev extra ради offline wheel regression, runtime dependencies не меняются.
- Исправлен дефект спецификации exit-кодов (см. [[bug-queue-history-and-commit-contract]]): validation3/access4/conflict5 по действующему errors.py. Прогресс идеи перечитан; derived_from обновлён осознанно после review только описания начала исполнения, требования не изменились.
- Целевой набор T2/T3 + type/config/history/move regression PASS; 67 новых проверок относительно baseline, включая отдельные regression для модифицированной schema и alias type_id в пользовательской папке. Полный финальный набор и coverage повторяются после этой фиксации; итог ниже. Прежние move-тесты не ослаблены.
- Оставшиеся T4–T12 не реализованы/не отмечены: validation/readiness/execution/error policies/bindings/planner/queue apply/CLI/скил/E2E. [[bug-queue-error-policy]], [[bug-queue-state-and-branches]], [[bug-queue-preview-replay]], [[bug-queue-install-and-generic-bypass]], [[bug-queue-history-and-commit-contract]] остаются open до проверки всей поставки и отдельного решения о закрытии.

- Итог T1–T3: полный pytest PASS, 1990 тестов (67 новых), coverage TOTAL 9806 statements / 3708 branches / 100%, ноль missing/partial branches. Оба новых unit modules и прежние history/move/config/type tests зелёные. Offline wheel собран и содержит все 7 assets. CLI reference --check — exit0 (CLI не менялся). Data gates: validate/config 0 ошибок; docs links 0 unresolved; linkcheck demo 936 / 0 broken, repository 1524 / 0 broken; две baseline stale без изменений, queue plan fresh; git diff --check чисто. Commit/push/merge/terminal status не выполнялись.

### Исполнение: T4

- Реализован pure queue_model: строгая packaged schema + semantic invariants, DAG/components, all-success joins с inactive/unresolved ветвями, required finish gates, task read-through, честная mandatory unverified conformance. Нет disk reads внутри API, нет запуска procedure/политик.
- Shared validator использует тот же validate_queue на parsed_record, включая overlay. Regression проверяет оба направления: невалидный disk + валидный candidate и наоборот. Unknown fields/ids/refs/time/result/attempt/incident/receipt errors содержат JSON Pointer.
- Добавлены adversarial fixtures: diamond, вложенные ветки, active join с unresolved входом, failed dependencies, dormant/activated handlers, reused handlers, late reports, pending без разрешения incident, terminal snapshot с незакрытой работой, missing task/evidence и unsafe refs.
- Ruling: добавлен finished_by в attempt — actor старта и автор решения различаются (агент начал, человек ответил). Стоимость, если контракт позже изменится: пересмотр schema и T5 writer; existing installer не перезаписывает пользовательские/старые bundles автоматически. Обоснование и регрессии в [[bug-queue-state-and-branches]]; сам репорт не закрыт.
- Проверка календаря UTC не зависит от optional rfc3339 extras jsonschema. Opaque props.extensions и receipt.result не интерпретируются как управляющие поля или refs. Все новые коды текущей модели имеют отдельные i18n hints.
- Целевые тесты PASS; полный pytest — **2034 tests PASS** (44 новых на T4). Coverage — **10172 statements / 3948 branches, TOTAL100%**, missing=0/partial=0. queue_model — 360 statements / 236 branches, 100%. Ни старые tests, ни coverage scope не ослаблены.
- T5–T12 ещё не реализованы. CLI queues по-прежнему отсутствует, готовность feature не объявляется. Commit/push/merge и терминальные статусы не выполнялись. Старые изменения этой ветки сохранены; .venv восстановлена как локальное окружение, не часть Git.

- Data gates T4: validate/check-config без диагностик и issues; docs links unresolved=0, complete=true/truncated=false (949 links). Linkcheck demo: 936/0 broken; repository: 1524/0 broken. CLI reference --check и git diff --check PASS. Состав path/evidence двух baseline stale не изменился; derived_from идеи пересмотрен только после чтения её прогресса, plan fresh.

### Аудит перед T5–T8 (2026-11-30)

- Поручение пользователя: аудит T5, T7, T8 и подготовка к реализации; код не менялся.
  Ветка `arena/a2e79220-todoc`, `master` `f2a6c39`. Целевые тесты T2–T4
  (`test_queue_model*`, `test_queue_assets`, `test_source_commit`) — 112 passed.
- Результат — §4.12 (A–N). Главное: T6 — обязательный вход T7/T8; CAS-флаг очередей —
  `--if-hash` (устаревший алиас `--if-plan-hash`, §4.4/§4.9 исправлены);
  `transition_queue` получает `context` и возвращает slots; заданы формулы id,
  `policy_hash`/`matched_rule_id`, операции в paused/cancelled, формы edit-операций,
  формат времени и сериализации ради проверки размера на preview, отображение кодов
  `source.*` → `queue.*`, недостающие подсказки installer.
- §4.0 помечен как снимок до T2. Новые bug-репорты не заводились: найденные места —
  уточнения спецификации в рамках открытых [[bug-queue-error-policy]], [[bug-queue-state-and-branches]], [[bug-queue-preview-replay]], не дефекты кода.
- Baseline stale изменился не ради нуля: по отдельному решению пользователя (R6 сводного
  плана `overview-tags-reanchor.md`) один исторический дрейф перепривязан, второй
  подтверждён `stale --ack`; `stale` = 0. T12 сравнивает с этим составом.

### Реализация T5–T8 (2026-11-30)

- Поручение пользователя: «делай п 1» — T5 → T6 → T7 → T8 по §4.12. CLI (T9) не
  добавлялся; готовность feature не объявляется. [[bug-queue-error-policy]], [[bug-queue-state-and-branches]], [[bug-queue-preview-replay]], [[bug-queue-install-and-generic-bypass]], [[bug-queue-history-and-commit-contract]] остаются открытыми.
- T5: `application/queue_execution.py` — чистая `transition_queue(value, request, *,
  context, now)` без диска/часов/uuid; slots (JSON Pointers) для apply-time полей,
  производные `attempt_id`/`incident_id`, `policy_hash` и `matched_rule_id` (§4.12 D–E),
  операции paused/cancelled и поздние отчёты (§4.12 F–G), edit-операции §4.12 H.
  `tests/unit/test_queue_execution.py` — 51 тест, все поименованные в T5.
- T6: `application/queue_bindings.py` — `resolve_queue_context` поверх записей
  `scan_and_validate(write_cache=False)`; skills через `scan_skills` (путь обязан
  оканчиваться `SKILL.md`), containment через `checked_source_path`; advisory не
  блокирует, conformance всегда `unverified` (обязательная блокирует finish);
  `readset` — точные hashes всех прочитанных файлов. Без сети и subprocess.
  `tests/unit/test_queue_bindings.py` — 9 тестов.
- T7/T8: в `application/queues.py` — `plan_queue_operation` (envelope-схема, digest
  §4.12 I, receipt lookup до expected_revision, validation-копия + общий валидатор
  через overlay, проверка размера до записи; read-set = `source_fingerprint` + bytes
  bundle + resolver readset — консервативно, посторонняя правка корпуса тоже
  инвалидирует план) и `apply_queue_operation` (lock `.todoc/locks/queues.lock` →
  свежий контекст → повторный план и сравнение `--if-hash` → проверка часов §4.12 J →
  финальная валидация → `commit_sources` одним событием `queue.<op>` → publish).
  Коды `source.*` → `queue.*` по §4.12 K; `index_failed` возвращает
  `next_action` с `--root` и `change_id`. `tests/unit/test_queue_write.py` — 27 тестов,
  включая все поименованные в T7/T8 и проверку, что у каждого кода очередей есть
  подсказка.
- Guidance `ru.json`: +23 кода `queue.*` (переходы, запросы, installer, commit-ошибки,
  advisory-привязки, `path_invalid`, `type_missing`, `file_too_large`).
- Отклонение от §4.11: `source_commit.py` не менялся — отображение кодов сделано в
  `queues.py`. Небезопасный путь создания очереди отдаёт `queue.path_invalid`.
- Gates: полный pytest — 2561 passed, coverage 100%.
- T9 (2026-11-30): группа `todoc queues` — 15 leaf-команд argv §4.9 (`types install`,
  `list`, `read`, `status`, `next`, `create`, `edit`, `steps list|read|status|retry|decide|report`,
  `history`, `validate`); всего leaf-команд 99. Чтение — `application/queue_reads.py`:
  без rebuild/observe/записи кэша, cursor привязан к `source_fingerprint` + фильтрам +
  проекции (history — к digest выборки событий); `next` с пустым результатом отдаёт
  `meta.empty_reason` (terminal/paused/awaiting_user/awaiting_retry/in_progress/waiting/
  blocked/unresolved_branch/can_finish/blocked_by_conditions). History читается и на
  невалидном snapshot (источник восстановления). Мутаторы: preview по умолчанию,
  `--apply` без `--if-hash` — `usage.error` (и для replay); status без `--set` — только
  чтение; `--set` без `--input-file` — `usage.error`; `--set` и `payload.status` должны
  совпадать. Частичный отказ `QueueFailure` — envelope с exit 6 и next_action
  (committed → `index rebuild`, recovery_required → `queues validate`).
- Guard §4.10: `application/write_guard.py` — `guard_source_changes` сравнивает
  entity_type до и после по точным bytes; владелец (`semantic_owner='work_queue'`)
  передаётся только из use-case очередей (install и переходы), не из запроса. Перенос
  тех же bytes на другой путь разрешён. Ранний отказ на preview: `records create/edit/status
  --set` и `revert REV --path` не выдают пригодный plan_hash.
- Инвентарь путей записи исходников (evidence T9):
  | Писатель | Где | Политика |
  |---|---|---|
  | `apply_write_plan` (records create/edit/status, docs edit, tags, ack/reanchor, revert REV, SDK session) | `write.py` | guard до записи |
  | `apply_fix` | `write.py` | guard (`fix`) |
  | `apply_undo_relation` | `write.py` | guard (`undo-relation`) |
  | `apply_change` / `revert_change` | `changes.py` | guard всех файлов до первой записи |
  | `commit_sources` (docs move, `revert --change`, project init, queue install/переходы) | `source_commit.py` | guard; owner только у очередей |
  | `sync` | `sync.py` | пишет только Markdown (bump `updated`); JSON очереди не трогает, невалидный snapshot — диагностика, событие `record.sync` |
  | generic delete | — | команды нет; удаление очереди — `queues status --set cancelled` |
  Не-источники (skills attach, scaffold типов, registry, state, history store, config
  init, change records) guard не касаются.
- Отклонения: глобальной preference для limit/budget в CLI нет — взяты местные
  defaults по образцу `records list` (limit 50, budget без ограничения); `queues status`
  и `queues steps status` в capability-реестре — read (как `records status`).
  Guidance `ru.json`: +`queue.semantic_write_required`. С этого момента bundle
  установлен CLI: любое изменение его bytes — новая `version` (§4.12 M).
- Gates T9: `tests/cli/test_cli_queues.py` — 22 теста (все поименованные в T9);
  полный pytest — 2702 passed, coverage 100%.
- T10 (2026-11-30): скил `demo/skills/process/queue-builder/SKILL.md` (3.6k символов —
  `skills read` без truncated при бюджете по умолчанию 4000) + справочник форматов
  `references/requests.md` (`doc_type: reference`, читается `docs read --budget 8000` без
  truncated). Находится `skills tree --query queue|очередь`; маршрут из корневого
  `SKILL.md`. Сценарии §4.9: goal/acceptance, режимы «с нуля / по источникам / по flow»,
  error policy с default `ask_user`, preview → разрешение → apply, адаптация (`repeat_of`,
  retry с `effect_resolution`, decide, пауза/отмена с confirmation). Flow не требуется,
  task не меняются, checker не выдумывается, обязательный гейт молча не снимается.
  `tests/unit/test_queue_builder_skill.py` — 4 теста T10; argv из скила и справочника
  разбираются по реальному дереву Click (команды, опции, значения Choice); черновик из
  справочника проходит `queues create` preview как есть.
- Найдено ручными сценариями и исправлено: preview `queues create` не показывал
  привязки — контекст строился только для существующей очереди. Теперь для create
  `resolve_queue_context` читает кандидата после перехода: diagnostics preview содержат
  `queue.binding_*`/`queue.conformance_unverified`, readset плана связывает файлы ссылок.
  Ссылка на скил в `procedure` требует `hash` и внутри `ref` — отражено в справочнике.
- Ручной сценарий 1 (temp dataset, «с нуля» + policy route): шаги и ожидаемое = фактическое:
  1) `queues types install` → `already_installed: true`; 2) `types prompt work_queue --kind
  entity_type --op create` → запрет records create; 3) `queues create` preview → diagnostics
  `[]`; 4) apply из next_actions → revision 1; 5) `next` → `[build]`; 6–7) start build, failed
  с CLI-ошибкой `record.schema_invalid` → инцидент `routed`; 8–9) `next` → `[fix-schema]`;
  10–11) fix-schema done с evidence; 12) `steps decide retry` → build pending; 13–16) build #2
  и ship done; 17) закрытие агентом → exit 4 `queue.confirmation_required`; 18) закрытие с
  confirmation человека → `done`, revision 11; 19) `queues validate` → valid; 20) у build 2
  попытки; 21) history — 11 событий `queue.*`; 22) `validate --all` ok.
- Ручной сценарий 2 (temp dataset, «по источникам»): 1) `docs search` находит спеку;
  2) hash из `docs read`/`skills read`; 3) create preview с `based_on`, mandatory
  `conforms_to`, `procedure` и `task_ref` → `queue.conformance_unverified` (`checker_unavailable`);
  4) apply; 5–6) migrate failed, `effect_state: unknown`, без policy → `awaiting_user`;
  7) `next` пуст, `empty_reason: awaiting_user`; 8) decide retry без `effect_resolution` →
  exit 3 `queue.effect_unknown`; 9) с `effect_resolution` (человек) → pending; 10–13)
  migrate и review done; 14) `edit add_node repeat_of: review` → новый этап; 15)
  `required: false` → exit 5 `queue.transition_invalid`; 16) `can_finish: false`, блокеры
  `conformance_unverified` и `required_incomplete`; 17) правка спеки + sync → `based_on:
  changed`; 18) отмена с confirmation → `cancelled`; 19) task-файл не изменён; 20) `records
  edit` → exit 4 `queue.semantic_write_required`; 21) `next` → `terminal`; 22) validate valid
  с предупреждениями; 23) `validate --all` ok.
- T11 (2026-11-29): `tests/integration/test_queue_lifecycle.py` — 7 тестов: пять из плана
  (`test_queue_lifecycle_new_session`, `test_queue_based_on_not_tied_to_template`,
  `test_queue_conformance_never_claimed_without_checker`,
  `test_queue_cancel_preserves_completed_attempts`, `test_queue_no_available_step_explains_block`)
  и два дополнительных (`test_queue_task_read_through`, `test_queue_index_failure_replay`).
  Сквозной сценарий §1 идёт отдельным процессом `python -m todoc` на каждый шаг (тип
  удалён и поставлен заново через `queues types install`): create без flow → failed от CLI →
  обработчик → явный retry → новая попытка → done с evidence → question/выбор ветки → append
  `repeat_of` → подтверждённое закрытие; проверены actors, время, ревизии, события `queue.*`,
  квитанции и bounded-вывод (`--budget`, `--limit`, `next_cursor`). Покрыты сценарии: policy
  CLI error→handler→retry, unmatched→`awaiting_user`, отработавший обработчик → новый узел
  `repeat_of`, дрейф `based_on` (не блокирует, шаг шаблона не импортируется), mandatory
  unverified блокирует закрытие (`queue.conformance_unverified`), advisory — нет, task
  read-through, cancel → поздний отчёт без потери завершённых попыток, отказ индекса после
  commit → тот же argv даёт replay. Найденные расхождения с ожиданием теста (не баги
  продукта): у очереди с `based_on` поле `bindings` содержит строку `based_on/resolved`;
  закрытие с обязательной непроверенной conformance отказывает кодом блокера
  `queue.conformance_unverified`, а не общим `queue.precondition_failed`.
- T11 документация: `docs/state/03` (раздел «Очереди работ»), `08` (записи с семантическим
  владельцем), `09` (события очередей в общем журнале, порядок записи, честная граница
  sync), `10` (счётчики, состав тестов), `12` (рабочий цикл агента), `13` (тип не
  установлен в демо намеренно), `01`/`README` state; корневой README (раздел и метрики);
  `demo/HOME.md` (статус плана, 31 скил с `queue-builder`, срез 496 документов / 85
  баг-репортов); `notes/agent-contract.md` (исключение из прямой правки, порядок работы с
  очередью); диспетчер `todoc` (пакетный и `.kilo`) — раздел «Live work queues». Копии
  `demo/state/*` обновлены `tools/refresh_demo_state.py` и `sync --apply`.
  Счётчики взяты из фактического CLI: 99 листовых команд (registry), 35 команд и групп
  верхнего уровня, 19 групп; `status`: 496 документов, 216 записей, 74 в ignore; `types list`:
  27 dir / 32 doc / 25 entity / 18 relation. Исправлено попутно: в state-доках упоминался
  скрытый alias `docs mv`, которого в дереве Click нет (`docs mv` → ошибка) — упоминания
  убраны. Соседние идеи agent_flow/dev-lifecycle не закрывались.
- T11 гейты: pytest + coverage — 2713 passed, TOTAL 14505 stmts / 5446 branches / 100%;
  `validate --all` 0; linkcheck 1729 / 0 broken; `render_cli_reference --check` и
  `refresh_demo_state --check` — up to date.
- T12 финальный аудит (2026-11-29, ветка `arena/a2e79220-todoc`, база `3ca3a88`):
  - Матрица §1: все 12 названных тестов существуют и проходят
    (`test_builder_has_no_flow_requirement`, `test_attempt_lifecycle_preserves_actor_time_error`,
    `test_cli_error_routes_to_recovery`, `test_error_falls_back_to_user`,
    `test_unresolved_branch_is_not_inactive`, `test_retry_does_not_reopen_success`,
    `test_edit_preserves_attempts_receipts_and_gates`, `test_based_on_never_implies_conformance`,
    `test_unverified_required_blocks_done`, `test_cancel_never_changes_task`,
    `test_queue_argv_roundtrip`, `test_queue_lifecycle_new_session`); fault matrix §4.8 — тесты T8
    в `tests/unit/test_queue_write.py`/`test_source_commit.py`.
  - Все имена тестов из задач T1–T11 найдены в `tests/`; два объединены параметризацией/общим
    тестом: `test_partial_bundle_refused` + `test_modified_user_schema_never_overwritten` →
    `test_modified_or_partial_bundle_refused`; `test_overlay_queue_validation_uses_candidate` +
    `test_common_validate_matches_queue_validate` → `test_common_validate_matches_queue_validate_and_overlay`.
  - [[bug-queue-error-policy]], [[bug-queue-state-and-branches]], [[bug-queue-preview-replay]], [[bug-queue-install-and-generic-bypass]], [[bug-queue-history-and-commit-contract]]: все 22 теста из «Предложений» (с переименованиями из заметок репортов)
    существуют; прогон тестов матрицы и репортов — 34 passed; `tools/bug_acceptance.py --only
    [[bug-queue-error-policy]],…,[[bug-queue-history-and-commit-contract]]` → `fixed` 5/5. В репорты добавлены заметки с доказательствами, статусы
    `open` не менялись. Таблица D12 сводного плана обновлена (шаг 2 Задачи 11 не отмечен —
    условие «после слияния»).
  - §4.12: bundle `src/todoc/data/queue/` не менялся с `4009017` (T1–T4), `version` 1.0
    честна (M); все коды `queue.*`, испускаемые в `src/`, включая динамические
    `queue.binding_{changed,missing,unsupported}` и `queue.reference_{changed,invalid,missing,
    unsupported}`, имеют подсказки в `data/guidance/ru.json` (L).
  - Гейты: `coverage run --branch … pytest -q` → 2713 passed; `coverage report -m
    --fail-under=100` → TOTAL 14505 stmts / 5446 branches / 100%, exit 0. `validate --root demo
    --all` → ok, 0 диагностик; `check-config` → ok, 21 предупреждение `config.legacy_type_id`
    (старые дефисные type_id; мягкое правило пришло с `62d586a` из плана таксономии, к очереди не относится; было и на гейтах T9–T11);
    `docs links --limit 1000` → total 0, complete=true, truncated=false; `linkcheck demo` →
    1078 / 0 broken; `linkcheck` → 1729 / 0 broken; `stale` → 0 (состав: дрейфы сняты ранее
    решением пользователя R6 в сводном плане, `c9d4b57`; в коммитах очереди ACK нет);
    `render_cli_reference --check` ok; `refresh_demo_state --check` 20/20 up to date;
    `bug_acceptance --gate` ok; `git diff --check` чисто.
  - Git: в индексе нет `__pycache__`, `.pyc`, `.coverage`, build/dist, scratch и секретов;
    история не переписывалась. План `active`, идея `planned`, [[bug-queue-error-policy]], [[bug-queue-state-and-branches]], [[bug-queue-preview-replay]], [[bug-queue-install-and-generic-bypass]], [[bug-queue-history-and-commit-contract]] `open` — до явного
    подтверждения пользователя. Слияния в `master` не было (коммиты T5–T12 на ветке).
- 2026-11-29 — закрытие по явному подтверждению пользователя («Да, закрыть всё»): после слияния PR #119/#120 (`master` `2877fc1`) пробы [[bug-queue-error-policy]], [[bug-queue-state-and-branches]], [[bug-queue-preview-replay]], [[bug-queue-install-and-generic-bypass]], [[bug-queue-history-and-commit-contract]] → `fixed` 5/5. Статусы: [[bug-queue-error-policy]], [[bug-queue-state-and-branches]], [[bug-queue-preview-replay]], [[bug-queue-install-and-generic-bypass]], [[bug-queue-history-and-commit-contract]] → `fixed`, этот план → `done`, идея `ideas/agent-flow-queue.md` → `done` (`docs status --apply`). Смена статуса идеи сдвинула якорь `derived_from` плана — перепривязан `stale --reanchor --apply` как часть того же закрытия.
