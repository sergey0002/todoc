---
id: "doc:projects/todoc/bugs/bug-cas-token-differs-docs-status-tags-set.md"
title: "разнобой CAS у пишущих команд — docs status требует plan_hash, tags set ожидает expected_hash"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-10
status: open
severity: minor
agent_impact: friction
tags: [bugs, bug-report, cas, write-plan, cli]
legacy_id: "BUG-112"
---

# разнобой CAS у пишущих команд — docs status требует plan_hash, tags set ожидает expected_hash

| Поле | Значение |
|---|---|
| Bug ID | bug-cas-token-differs-docs-status-tags-set |
| Компонент | cli |
| Обнаружено | 2026-12-06 — полный аудит CLI, проверка CAS-опции `--if-hash` у пишущих команд на копии датасета |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

Пишущие команды принимают `--if-hash` по разным правилам: `tags set` и
`docs edit` ждут хэш содержимого `expected_hash` из превью (как и описано в
AGENTS.md), а `docs status` — только `plan_hash`; передача документированного
`expected_hash` даёт `write.hash_mismatch` «The status plan is stale», хотя
план свежий.

## Шаги воспроизведения

1. `todoc docs status --root R --id doc:bugs/bug-086-… --set triaged --preview` → превью с `expected_hash` и `plan_hash`.
2. `todoc docs status --root R --id … --set triaged --apply --if-hash <expected_hash>` → exit 5, `write.hash_mismatch`, «The status plan is stale.».
3. Тот же вызов с `--if-hash <plan_hash>` → exit 0, статус сменён.
4. Для контраста `todoc tags set … --apply --if-hash <expected_hash>` → exit 0 (флоу из AGENTS.md работает).

## Ожидаемое поведение

Единая семантика `--if-hash` у всех пишущих команд (либо везде хэш содержимого,
либо везде plan_hash), либо явное различие в help/`guidance`; AGENTS.md
документирует: «без `--apply` — preview с expected_hash, затем
`--apply --if-hash <hash>`» — для `docs status` этот флоу сломан.

## Фактическое поведение

`docs status` отвергает `expected_hash` с misleading-сообщением «plan is
stale» (план не устаревал — между превью и применом ничего не менялось), не
подсказывая, что нужен `plan_hash`.

## Доказательства

Полная карта CAS по итогам аудита всех пишущих команд (флаг `--if-hash`, кроме
отмеченного):

| Команда | Что ожидает `--if-hash` | Хэш из превью |
|---|---|---|
| `tags set` | хэш содержимого | `expected_hash` ✅ |
| `docs edit` | хэш содержимого | `expected_hash` ✅ |
| `records edit` | хэш содержимого | `expected_hash` ✅ |
| `docs status` | plan_hash | только `plan_hash`, `expected_hash` → `write.hash_mismatch` ❌ |
| `docs move` | plan_hash (+ опции плана!) | `plan_hash` ✅ |
| `flows clone` | plan_hash | `plan_hash` ✅ |
| `folderize` | plan_hash | `plan_hash` ✅ |
| `interop export` | plan_hash | `plan_hash` ✅ |
| `records create` | plan_hash | `plan_hash` ✅ |
| `change apply` | без CAS / per-file `PATH=sha256:` | — |
| `history export/adopt` | plan_hash | `plan_hash` ✅ |
| `queues *` | plan_hash | `plan_hash` ✅ |
| `types create` | флаг называется `--if-plan-hash` | `plan_hash` ⚠️ |

```
$ tools/todoc docs status --root /tmp/todoc-audit/demo-copy --id doc:bugs/bug-086-… --set triaged --preview
  → expected_hash: sha256:09bbd88a…, plan_hash: d6c1e47f…
$ tools/todoc docs status … --apply --if-hash sha256:09bbd88a… ; echo exit=$?
exit=5   # write.hash_mismatch: The status plan is stale.
$ tools/todoc docs status … --apply --if-hash d6c1e47f… ; echo exit=$?
exit=0   # статус сменён
$ tools/todoc tags set --root … --id doc:home --tags 'аудит' --mode add --apply --if-hash <expected_hash>
exit=0   # работает по AGENTS.md
```

Код: `src/todoc/application/write.py:94` — `if if_hash != plan.expected_hash`
(для плана статуса `plan.expected_hash` — это plan_hash); сравни с
`src/todoc/application/tags.py:188`, где `expected_hash=_digest(raw)` — хэш
содержимого. Превью `docs status` отдаёт ОБА хэша без указания, какой идти в
`--if-hash`. У `docs move` plan_hash включает опции `--keep-id/--pin-type`:
примен с опциями, которых не было в превью, даёт `move.plan_stale` (поведение
корректное, но не подсвечено в сообщении).

## Воздействие

Агент: первый CAS-примен статуса всегда падает (1 лишний вызов + поиск
причины ~1 тыс. токенов); риск, что агент решит «файл изменился подо мной» и
перейдёт к прямой правке в обход CAS. В этом аудите: 3 вызова на установку
причины.

## Предложение по исправлению

Свести оба пути к одной конвенции (например, `--if-hash` везде сравнивает
plan_hash, а в превью `tags set` добавить plan_hash), либо в `docs status`
сравнивать с хэшем содержимого. Сообщение `write.hash_mismatch` дополнить
подсказкой, какой именно хэш ожидается. Контрактный тест на оба флоу.

## Заметки

Проверено в том же аудите: `docs edit --apply --if-hash <expected_hash>`
работает (как `tags set`). Связь: [[bug-change-open-preview-id-unresolvable]] (превью без подсказок),
[[design-q-review-first-cost]] (review-first стоимость).

- 2026-12-07 — при слиянии ветки `arena/cb2cea85-todoc` в `master` репорт перенумерован
  BUG-090 → BUG-112 (номера 086–107 к этому времени заняла параллельная ветка, см.
  [bug-parallel-branches-collide-bug-numbers](archive/bug-parallel-branches-collide-bug-numbers.md)).
- 2026-12-07 — **склеен с дубликатом [bug-if-hash-token-differs-per-command](archive/bug-if-hash-token-differs-per-command.md)**
  (тот же разнобой, найден независимо). Из [[bug-if-hash-token-differs-per-command]] перенесена полная карта полей превью для
  `--if-hash`:

  | Команда | Поле предпросмотра для `--if-hash` | `plan_hash` в ответе |
  |---|---|---|
  | `docs move`, `folderize`, `interop export`, `records undo-relation`, `change archive`, `state set` | `plan_hash` | есть |
  | `records status`, `docs status` | `plan_hash` (`expected_hash` отвергается: «status plan is stale») | есть |
  | `tags set`, `records edit`, `docs edit`, `stale --ack`, `stale --reanchor` | `expected_hash` | нет |
  | `revert` | `current_hash` | нет |
  | `change apply` | `PATH=sha256:…` на каждый файл | нет |
  | `trace clear` | только `--if-plan-hash` (без `--if-hash`) | — |

  Проба `probe_bug_112` в `tools/bug_acceptance.py` (бывшая проба [[bug-if-hash-token-differs-per-command]]): `open`, пока
  предпросмотры `tags set` и `stale --reanchor` не отдают `plan_hash`.
- 2026-12-10 — ещё одна строка карты: `types create` принимает **только** `--if-plan-hash`
  (без канонического `--if-hash`; справка: `--kind --id --description --preview --apply
  --if-plan-hash`), тогда как `--if-plan-hash` у остальных команд — устаревший синоним
  ([bug-prompts-teach-deprecated-options](archive/bug-prompts-teach-deprecated-options.md)).
  Найдено при написании спеки [type-guidance](../specs/type-guidance/spec.md).
  **Решение владельца** (вопрос с вариантами «добавить `--if-hash`, старое оставить / заменить /
  оставить как есть»): **оставить как есть**, задокументировать — в записи команды
  `records/cli_commands/types-create.json` (из неё генерируется `references/cli/types.md`) и в спеке type-guidance (req-004 и открытый
  вопрос) явно указать, что у этой команды токен передаётся `--if-plan-hash`. Правка
  документации — отдельной командой; на пробу `probe_bug_112` решение не влияет.
