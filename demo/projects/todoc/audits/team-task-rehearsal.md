---
id: doc:projects/todoc/audits/team-task-rehearsal.md
title: "Репетиция team-task на bug-docs-move-wikilink-ambiguous-record-twin (без Kilo)"
doc_type: audit_report
lang: ru
created: 2026-12-08
updated: 2026-12-09
---

# Репетиция team-task на bug-docs-move-wikilink-ambiguous-record-twin (без Kilo)

- Тип: `audit_report`
- Создан: 2026-12-08
- Идентификатор: `doc:projects/todoc/audits/team-task-rehearsal.md`

> **Репетиция без Kilo.** Все роли флоу `team-task` сыграл один агент в песочнице Arena; это не
> пилот задачи 9 плана [волны 18](../plan/subagent-team-task.md). Пилот ([[bug-docs-move-refuses-dot-folder]], Kilo,
> настоящие субагенты и статистика умной модели) проводит владелец; его отчёт —
> `audits/team-task-pilot.md`. Расход токенов и изоляция контекста субагентов здесь не измеряются.

## Охват и метод

- Флоу: [`team-task`](../flows/agent/team-task.md) (запись `agent_flow:todoc-team-task`), подфлоу
  `implement` — [`task-exec`](../flows/agent/task-exec.md).
- Задача: [bug-docs-move-wikilink-ambiguous-record-twin](../bugs/archive/bug-docs-move-wikilink-ambiguous-record-twin.md) — `docs move`
  отказывает `move.wikilink_ambiguous` из-за записи-двойника `records/documents/<stem>.json`.
- Очередь: `work_queue:todoc-team-task-bug-127` (`projects/todoc/queues/todoc-team-task-bug-127.json`),
  линейная цепочка этапов из флоу; актор этапа — роль: `{kind: agent, id: <роль>, session_id:
  arena-cb2cea85-rehearsal}`; ответ на вопрос `q-audit` — `human:owner` (ответ владельца в чате:
  «Исполнять [Рекомендуется]»).
- Артефакты: [план](../plan/wikilink-record-twin/wikilink-record-twin.md),
  [исследование](../plan/wikilink-record-twin/research/wikilink-resolution.md),
  [контекст](../plan/wikilink-record-twin/context.md), запись задачи
  `task:todoc-wikilink-record-twin-01-markdown-over-twin`,
  [аудит](../plan/wikilink-record-twin/audits/2026-12-08-audit.md).
- Коммиты ветки `arena/cb2cea85-todoc`: `af6468b` (очередь), `2f71b31` (research…audit),
  `d736278` (q-audit, правки по аудиту), `722721c` (implement), `b428b9d`, `773afec`, `499244c`
  (test), `34f3e33` (закрытие [[bug-docs-move-wikilink-ambiguous-record-twin]]).
- Воспроизвести: `todoc queues read --root demo --id work_queue:todoc-team-task-bug-127`,
  `todoc queues history --root demo --id work_queue:todoc-team-task-bug-127`,
  `todoc queues validate --root demo --id work_queue:todoc-team-task-bug-127`.

Этапы очереди (по одной попытке, возвратов на доработку — 0):

| Этап | Роль (актор) | Итог | Доказательства |
|---|---|---|---|
| research | researcher | done | исследование с воспроизведением и кодом |
| context | context-manager | done | `context.md` с якорями `derived_from` |
| plan | planner | done | план, критерии §1 |
| split | planner | done | запись задачи (`task` v0.2) |
| audit | auditor | done, вердикт CONCERNS | 2 замечания: нет команды покрытия в шаге 3; двойник в тесте не той формы |
| q-audit | orchestrator → `human:owner` | ветка `q-audit-implement` | оба замечания учтены planner'ом до исполнения |
| implement | coder | done | красная фаза 3 failed → зелёная 42 passed; отклонение на шаге 3 ([[bug-link-line-drift-after-multiline-code-span]]) |
| review | reviewer | APPROVE | 2 замечания не по существу |
| test | tester | done | полный pytest под coverage, 100 %; 1 падение исправлено |
| accept | orchestrator | done | сверка §1 и DoD; `done` очереди — за человеком |

Время в попытках research…audit — время восстановления артефактов после сброса песочницы, а не
написания; содержательные этапы — `implement` (~16 мин) и `test` (~24 мин, из них 21 мин полный pytest).

## Вердикт

Флоу проходится от начала до конца на настоящей задаче: очередь `validate` без замечаний, `can_finish:
true`, [[bug-docs-move-wikilink-ambiguous-record-twin]] исправлен и закрыт пробой. Движок сам держит два правила человека — ответ на вопрос и
закрытие очереди требуют актора-человека. Главные расхождения — в скилах и данных (заявления
`task-context` про хеши якорей, неполные ветки `q-audit`, промпт типа очереди), а перенос
`agent-contract.md` упёрся в новый дефект парсера [[bug-link-line-drift-after-multiline-code-span]].

## Находки

| Утверждение | Вердикт | Доказательство (код / тест / проба CLI) | Действие |
|---|---|---|---|
| Ответ на вопрос очереди даёт только человек | доказано | `cli:queues steps status q-audit --set done` с актором-агентом → `queue.human_required`; без `result.answer` → `queue.evidence_missing` | нет (правило работает) |
| Закрыть очередь (`done`) может только человек | доказано | `cli:queues status --set done --preview` с актором `agent:orchestrator` → `queue.confirmation_required` «Closing a queue requires explicit human confirmation.» | очередь оставлена `in_progress` до решения владельца |
| Скил `task-context`: `sync` проставляет хеши якорям `derived_from` | опровергнуто | после `sync --apply` якоря без `@sha256`; `cli:stale --anchor "<путь>#section:<H>"` → `data.result.anchors[].anchor` даёт хеш | поправить текст скила (`process/task-context`) |
| `stale` и `stale --reanchor` следят за якорями без хеша | опровергнуто | якорь без хеша не попадает ни в `stale`, ни в `--reanchor` | в скил: хешировать якоря явно; кандидат в заметку |
| Узел `q-audit` очереди несёт все ветки флоу (implement / split / plan / stopped) | опровергнуто | в очереди репетиции 2 ветки (`q-audit-implement`, `q-audit-stopped`) — собрано вручную по образцу | при сборке очереди из флоу переносить все ветки (queue-builder) |
| `evidence_refs` — строки путей | опровергнуто | строка → `queue.request_invalid`; нужны объекты `{kind: file, path}` / `{kind: record, record_id}` | отразить в `queue-builder/references/requests.md` |
| Роль без права правки (reviewer) может сдать этап своими доказательствами | опровергнуто | `cli:queues steps status review --set done` без ссылок → `queue.evidence_missing`; сдан со ссылками на чужие артефакты (план, запись задачи) | решить: файл ревью от orchestrator или допуск сводки как доказательства |
| Исправление [[bug-docs-move-wikilink-ambiguous-record-twin]] снимает отказ переноса в демо | доказано частично | `cli:docs move constitution.md --preview` → `ok: true` (до исправления `move.wikilink_ambiguous`); `agent-contract.md` → `move.link_unsupported` | заведён [bug-link-line-drift-after-multiline-code-span](../bugs/archive/bug-link-line-drift-after-multiline-code-span.md); критерий 3 плана перенесён на `constitution` |
| После код-спана с переносом строки ссылка знает свою строку | опровергнуто | `code:todoc.adapters.formats.markdown::_token_links` — для абзаца из трёх строк (код-спан на строках 1–2, ссылка `[c](d.md)` на строке 3) `parse_markdown(...).links[0].line == 2` | [[bug-link-line-drift-after-multiline-code-span]], проба `tools/bug_acceptance.py --only bug-link-line-drift-after-multiline-code-span` → open |
| `docs move` на демо укладывается в секунды | опровергнуто | cProfile предпросмотра на копии демо: `rewrite_links` пересчитывает `_basename_index` всего корпуса для каждого файла (1936 вызовов, ~135 из 235 с под профайлером); `tests/cli/test_cli_docs_move.py::test_demo_copy_move_apply_revert` — минуты под coverage | кандидат в задачу: считать индекс один раз в `rewrite_corpus` |
| Промпты всех типов демо называют `todoc sync` | опровергнуто | `test:unit-demo-prompts-policy::test_all_56_demo_types_have_edit_prompt_without_mandatory_patch_file` упал на `work_queue/prompts/edit.md` («финализируй sync») | исправлено: пакетный и установленный `edit.md` → `todoc sync --apply`, счётчик типов 77 |
| Сброс песочницы между ходами сохраняет незакоммиченную работу | опровергнуто | после сброса потеряны черновики этапов и `.venv`; восстановлено из сохранённых тел | коммит после каждого этапа очереди (в howto для Kilo) |
| Идентификаторы `records create` / `queues create` — как в черновике | опровергнуто | id получают префикс проекта (`task:todoc-…`, `work_queue:todoc-…`) | учитывать в скилах `team-task` и `queue-builder` |

## Действия

- Исправлен и закрыт [[bug-docs-move-wikilink-ambiguous-record-twin]] (`status: fixed`, `bugs/archive/`, проба `probe_bug_127` в
  `tools/bug_acceptance.py` — `fixed`, на коде до исправления — `open`).
- Заведён [bug-link-line-drift-after-multiline-code-span](../bugs/archive/bug-link-line-drift-after-multiline-code-span.md) с пробой `probe_bug_133` (open).
- План [[bug-docs-move-wikilink-ambiguous-record-twin]]: критерий 3 и шаг 3 перенесены на двойник `constitution`, отклонение записано в §8.
- Тип очереди: `edit.md` (пакет и установленная копия) называет `todoc sync --apply`; тест числа типов — 77.
- Документация модулей `validator` и `move-rewrite` обновлена (`prefer_markdown`, правило двойника, тесты).
- 2026-12-08 — владелец ответил «да»: очередь закрыта (`done`, подтверждение `human:owner`), план [[bug-docs-move-wikilink-ambiguous-record-twin]] — `done`;
  в работу взяты [[bug-link-line-drift-after-multiline-code-span]], правки скилов `task-context` и `queue-builder` по находкам и ускорение `rewrite_links`.
- 2026-12-08 — по решению владельца сделано: [[bug-link-line-drift-after-multiline-code-span]] исправлен и закрыт пробой (`bugs/archive/`), перенос
  `agent-contract.md` в демо проходит; `docs move` на демо ускорен с 76 до 32 с (индексы вики-ссылок один раз
  на перенос, файлы без имени источника не разбираются; планы переноса до и после совпадают побайтно по хэшам);
  скилы `task-context`, `team-task`, `queue-builder` и промпт этапа `test` флоу поправлены по находкам
  (в т. ч. `evidence_refs` в скиле `team-task` были строками и командами — движок принимает только ссылки
  на файлы и записи). Очередь репетиции после правки флоу помечает `queue.binding_changed` — она собрана
  на прежней версии флоу.
