---
created: 2026-11-24
updated: 2026-12-09
id: doc:state-known-issues
title: "Состояние: известные проблемы"
doc_type: state_doc
status: active
lang: ru
repo_source: "docs/state/11-known-issues.md"
tags: [state, as-is, известные, состояние, баги, реестр-дефектов, открытые, закрытые]
---

# 11. Реестр известных дефектов

Реестр — это сами баг-репорты (`doc_type: bug_report`): открытые лежат в
`bugs/`, закрытые — в `bugs/archive/`. Отдельной таблицы статусов здесь нет: она
расходилась с репортами (на 2026-12-09 — 18 строк «поле отсутствует» и 43 репорта, не внесённых
в таблицу). Актуальный список — всегда из CLI:

```bash
# открытые: что чинить
todoc --root demo docs list --project todoc --doc-type bug_report --status open --fields id,path,title,status
# все, включая закрытые в архиве
todoc --root demo docs list --project todoc --doc-type bug_report --scope all --fields id,path,title,status
# по теме: поиск перед новым репортом
todoc --root demo docs search --project todoc --doc-type bug_report --scope all --query "<симптом>" --limit 10
```

Правила:

- Статусы репорта: `open | triaged | in_progress | fixed | wontfix | duplicate`; в демо сейчас
  встречаются только `open`, `fixed`, `duplicate`. `docs list --status` принимает лишь
  встречающиеся значения: `--status 'open|triaged'` отвечает `docs.unknown_status`, пока ни один
  репорт не в `triaged`.
- Закрытый репорт переносится в `bugs/archive/`; автозакрытие по пробе —
  `tools/bug_acceptance.py --close-fixed --apply` ([контракт агента](../references/agent-contract.md)).
- Дизайн-вопросы (`design-q-terminal-status-guard`, `design-q-review-first-cost`) — тоже репорты в `bugs/archive/`; решения по ним —
  в ADR.
- Число открытых и закрытых — в счётчиках [HOME](../HOME.md).

[Запись диагностик](06-validation-and-diagnostics.md) · [Связанные работы](16-leftovers-report.md)
