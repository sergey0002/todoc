---
id: doc:projects/todoc/bugs/bug-acceptance-recurrence-not-gated.md
title: "Рецидив закрытого бага — только предупреждение bug_acceptance, гейт зелёный; реальный рецидив игнорировался, ложный — от локальной истории"
doc_type: bug_report
lang: ru
created: 2026-12-12
updated: 2026-12-12
status: triaged
severity: major
agent_impact: friction
component: tools
found: "2026-12-12"
tokens_extra_est: 300
tags: [bugs, bug-report, process-audit, bug-acceptance, recurrence, gate]
---

# Рецидив закрытого бага — только предупреждение bug_acceptance, гейт зелёный; реальный рецидив игнорировался, ложный — от локальной истории

| Поле | Значение |
|---|---|
| Bug ID | bug-acceptance-recurrence-not-gated |
| Компонент | tools: `tools/bug_acceptance.py` (`run_gate`, `probe_blame_silent_empty`) |
| Обнаружено | 2026-12-12 — [аудит процессов](../audits/process-registry-audit.md), находка P5; план [[process-registry-and-audit]] |
| Окружение | todoc 0.1.0, master `bc33157`, Linux (песочница Arena), демо в раскладке projects |

## Сводка

Правило 3: «рецидив закрытого — вернуть репорт из архива». `bug_acceptance` печатает `WARNING recurrence?`, но `--gate` его не учитывает. Итог: настоящий рецидив [[bug-refresh-demo-state-broken]] (вторая копия `docs/state/`, 22 файла, расходится с демо: «99 листовых команд» против 110 записей `cli_command`) повторялся в нескольких PR подряд, и репорт никто не вернул. Ложный рецидив тоже есть: проба `bug-blame-silent-empty-for-missing-path` требует событий истории у `projects/todoc/HOME.md`, а история локальна и не в git — в свежем клоне проба всегда `open`.

## Шаги воспроизведения

1. `python3 tools/bug_acceptance.py --root demo --gate` → `WARNING recurrence? bug-refresh-demo-state-broken …`, гейт по рецидиву не падает.
2. `ls docs/state | wc -l` → 22; `diff docs/state/03-cli-reference.md demo/projects/todoc/state/03-cli-reference.md | wc -l` → 39.
3. Свежий клон: `--only bug-blame-silent-empty-for-missing-path` → `blame HOME=0 events []`.

## Ожидаемое поведение

Рецидив валит `--gate` и называет репорт, который надо вернуть из архива; пробы не зависят от локальной истории (временный датасет).

## Фактическое поведение

Предупреждение без последствий; ложное и настоящее неразличимы.

## Доказательства

Проба `probe_recurrence_gated`. Репорт [[bug-refresh-demo-state-broken]] возвращён из архива этим аудитом.

## Воздействие

Повторившийся дефект живёт незамеченным; ложная тревога приучает игнорировать предупреждение.

## Предложение по исправлению

1. `run_gate`: рецидив → проблема гейта.
2. `probe_blame_silent_empty`: событие истории создаёт на `ctx.fresh(...)`, а не читает живую историю.

## Заметки

- Поиск перед созданием (2026-12-12): `docs search --doc-type bug_report --scope all` по симптому — дубля нет.
- Проба `tools/bug_acceptance.py --only bug-acceptance-recurrence-not-gated`: `open`. Исправление — по команде владельца (правило «сначала баг-репорты»).
