---
id: doc:projects/todoc/bugs/bug-acceptance-gate-red-reports-without-probe.md
title: "Гейт bug_acceptance требует пробу у каждого открытого репорта, правило 3 — только у репорта с фиксом; гейт постоянно красный"
doc_type: bug_report
lang: ru
created: 2026-12-12
updated: 2026-12-12
status: triaged
severity: minor
agent_impact: friction
component: tools
found: "2026-12-12"
tokens_extra_est: 200
tags: [bugs, bug-report, process-audit, bug-acceptance, gate, rule-3]
---

# Гейт bug_acceptance требует пробу у каждого открытого репорта, правило 3 — только у репорта с фиксом; гейт постоянно красный

| Поле | Значение |
|---|---|
| Bug ID | bug-acceptance-gate-red-reports-without-probe |
| Компонент | tools: `tools/bug_acceptance.py` (`run_gate`); docs: `AGENTS.md` правило 3 |
| Обнаружено | 2026-12-12 — [аудит процессов](../audits/process-registry-audit.md), находка P6; план [[process-registry-and-audit]] |
| Окружение | todoc 0.1.0, master `bc33157`, Linux (песочница Arena), демо в раскладке projects |

## Сводка

`run_gate` требует запись в `probe_registry()` (хотя бы `manual`) у каждого незакрытого репорта. Правило 3 `AGENTS.md` требует пробу только у «нового репорта с фиксом». Пять репортов без записи (`bug-docs-move-refuses-dot-folder`, `bug-docs-tree-dir-type-unknown-intermediate-folders`, `bug-docs-tree-error-result-shape-items-empty`, `bug-fields-vocabulary-list-vs-read`, `bug-skills-tree-counts-not-filtered`) держат `--gate` красным несколько PR подряд; PR вливаются с красным гейтом, и гейт перестал что-либо значить.

## Шаги воспроизведения

1. `python3 tools/bug_acceptance.py --root demo --gate` → `GATE FAILED: non-terminal reports without a probe: [5 путей]`.
2. `AGENTS.md` правило 3: «Новый репорт с фиксом — сразу с пробой».

## Ожидаемое поведение

Правило и гейт совпадают: каждый репорт при создании получает запись в `probe_registry()` (автоматическую пробу или `manual(...)` с причиной), гейт зелёный.

## Фактическое поведение

Противоречие правила и гейта; гейт красный постоянно.

## Доказательства

Проба `probe_reports_without_probe`: `reports without probe: 5`.

## Воздействие

Красный гейт игнорируется — значит, не поймает и новые нарушения.

## Предложение по исправлению

1. Правило 3: «каждый репорт — сразу запись в `probe_registry()`».
2. Записи для 5 репортов (пробы или `manual`).

## Заметки

- Поиск перед созданием (2026-12-12): `docs search --doc-type bug_report --scope all` по симптому — дубля нет.
- Проба `tools/bug_acceptance.py --only bug-acceptance-gate-red-reports-without-probe`: `open`. Исправление — по команде владельца (правило «сначала баг-репорты»).
