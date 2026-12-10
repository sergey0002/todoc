---
id: doc:projects/todoc/bugs/archive/bug-if-hash-token-differs-per-command.md
title: "DUPLICATE of bug-cas-token-differs-docs-status-tags-set: токен --if-hash называется по-разному в разных командах"
doc_type: bug_report
lang: ru
created: 2026-12-07
updated: 2026-12-09
legacy_id: "BUG-107"
status: "duplicate"
severity: "minor"
agent_impact: ["friction"]
component: "cli"
found: "2026-12-07"
tags: ["bugs", "bug-report", "cas", "if-hash", "review-first", "contract", "duplicate"]
duplicate_of: "bug-cas-token-differs-docs-status-tags-set"
---

# DUPLICATE of bug-cas-token-differs-docs-status-tags-set: токен --if-hash называется по-разному в разных командах

| Поле | Значение |
|---|---|
| Bug ID | bug-if-hash-token-differs-per-command |
| Компонент | cli: контракт review-first (предпросмотр → `--apply --if-hash`) |
| Обнаружено | 2026-12-07 — волна 5 плана code-documentation-sdd, исполняемые how-to |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux; ветка `arena/cb2cea85-todoc` |

## Сводка

Все пишущие команды принимают `--if-hash`, но значение для него предпросмотр отдаёт под
разными именами, а подставить «похожее» поле нельзя — запись отказывает. Агенту приходится
помнить таблицу соответствий или искать `next_actions`.

| Команда | Поле предпросмотра для `--if-hash` | `plan_hash` в ответе |
|---|---|---|
| `docs move`, `folderize`, `interop export`, `records undo-relation`, `change archive`, `state set` | `plan_hash` | есть |
| `records status` | `plan_hash` (`expected_hash` отвергается: «status plan is stale») | есть |
| `tags set`, `records edit`, `stale --ack`, `stale --reanchor` | `expected_hash` | нет |
| `revert` | `current_hash` | нет |
| `change apply` | `PATH=sha256:…` на каждый файл | нет |

## Шаги воспроизведения

1. `todoc tags set --root demo --project todoc --id doc:projects/todoc/HOME.md --tags x --mode add` — в ответе нет `plan_hash`.
2. `todoc records status --root kb --id workout:2026-12-01 --set done` → `--apply --if-hash <expected_hash>` — `write.hash_mismatch`.

## Ожидаемое поведение

Единый токен: каждый предпросмотр отдаёт `plan_hash`, и `--apply --if-hash <plan_hash>`
принимается любой пишущей командой (`state/03-cli-reference.md`: «canonical CAS precondition
hash»). Прежние поля можно оставить для совместимости.

## Фактическое поведение

См. таблицу: четыре разных соглашения; ошибка выбора поля — `write.hash_mismatch`
без подсказки, какое поле нужно.

## Доказательства

- Исполняемые how-to `user/howto/{tags,history-and-revert,query-and-edit-records,stale-and-reanchor}.md`
  — в каждом своё поле в `--if-hash`.
- Проба `tools/bug_acceptance.py` bug-if-hash-token-differs-per-command: `previews without plan_hash: ['tags set', 'stale --reanchor']`.

## Воздействие

Каждая новая команда стоит агенту лишнего цикла «предпросмотр → отказ → чтение справки»
(friction, ~1000 токенов на эпизод). Обходится через `next_actions`, где готовая команда есть
не у всех.

## Предложение по исправлению

Добавить `plan_hash` в предпросмотры `tags set`, `records edit`, `stale --ack/--reanchor`,
`revert`, `change apply` и принимать его в `--if-hash` наравне с нынешним полем; в
`write.hash_mismatch` называть ожидаемое поле. Отдельный план: затрагивает контракт ~10 команд
и golden-тесты.

## Заметки

- 2026-12-07: не исправлено; how-to документируют текущие поля.
- 2026-12-07 — **дубликат [bug-cas-token-differs-docs-status-tags-set](../bug-cas-token-differs-docs-status-tags-set.md)** (тот же
  разнобой CAS-токена; [[bug-cas-token-differs-docs-status-tags-set]] заведён раньше — 2026-12-06 — в параллельной ветке аудита CLI и
  пришёл в `master` под номером BUG-090, при слиянии перенумерован). Таблица соответствий
  команд и полей из этого репорта перенесена в «Заметки» [[bug-cas-token-differs-docs-status-tags-set]]; проба
  `tools/bug_acceptance.py` переведена на [[bug-cas-token-differs-docs-status-tags-set]]. Номер bug-if-hash-token-differs-per-command не переиспользуется.
