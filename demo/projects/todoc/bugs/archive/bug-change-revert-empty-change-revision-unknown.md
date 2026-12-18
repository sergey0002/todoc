---
id: "doc:projects/todoc/bugs/archive/bug-change-revert-empty-change-revision-unknown.md"
title: "change revert пустого изменения (без дельт) падает history.revision_unknown вместо честного отказа"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-18
status: fixed
severity: minor
agent_impact: friction
tags: [bugs, bug-report, change, revert, history]
legacy_id: "BUG-114"
---

# change revert пустого изменения (без дельт) падает history.revision_unknown вместо честного отказа

| Поле | Значение |
|---|---|
| Bug ID | bug-change-revert-empty-change-revision-unknown |
| Компонент | engine |
| Обнаружено | 2026-12-06 — полный аудит CLI, проверка `change revert` на копии датасета |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

`change revert` для изменения, применённого без дельт (артефакты объявлены, но
`changes/<slug>/deltas/` пуст — `change apply --apply` записал 0 файлов),
падает на примене с `history.revision_unknown` («Не удалось восстановить
<файл> из истории»), хотя превью того же revert проходит успешно и предлагает
план с файлами.

## Шаги воспроизведения

1. `todoc change open --title "Т" --artifact references/agent-contract.md --apply` (дельты не создаются).
2. `todoc change apply <id> --apply` → `applied: true`, `files: []` (0 файлов, history-событие не пишется).
3. `todoc change revert <id>` (превью) → ok, план с файлом и baseline-хэшами.
4. `todoc change revert <id> --apply` → exit 3, `history.revision_unknown`.

## Ожидаемое поведение

Изменение без дельт не меняло файлы — откатывать нечего: ожидается честный
ответ «нечего откатывать / изменение не меняло файлы» (ok, applied: false,
или статус reverted без файловых операций), либо превью должно заранее
отказывать так же, как примен.

## Фактическое поведение

Превью и примен противоречат друг другу: превью обещает план восстановления,
примен падает на подборе «before»-снимка из журнала (`first_before` не находит
события, потому что `change apply` не писал в журнал — файлов не записывал).
Контраст: для изменения с настоящей дельтой (ADDED → apply → revert) весь
цикл работает корректно и содержимое возвращается.

## Доказательства

```
$ tools/todoc change apply --root R change:audit-cikl-revert --apply | …
applied: true, files: []
$ tools/todoc change revert --root R change:audit-cikl-revert          # превью
ok: true, files: [{path: references/agent-contract.md, …}]
$ tools/todoc change revert --root R change:audit-cikl-revert --apply; echo exit=$?
exit=3  # history.revision_unknown: Не удалось восстановить references/agent-contract.md из истории
```

Код: `src/todoc/application/changes.py:778` — `first_before(...)` вернул None
→ `history.revision_unknown`; события `change.apply` в журнале нет при пустом
списке файлов (запись истории — только внутри цикла записи файлов,
`changes.py:679`). Контрольный прогон с дельтой `## ADDED` на том же
артефакте: validate applicable → apply → revert → вставка удалена (ok).

## Воздействие

Агент, откатывающий «пустое» изменение, получает ошибку, говорящую о проблеме
истории, хотя история в порядке; распознавание требует чтения кода
(`changes.py`). В аудите — 2 лишних вызова и контрольный прогон с дельтой.
Обход: не применять change без дельт либо удалять запись как archive.

## Предложение по исправлению

В `revert_change` (или на уровне плана) случай «файлы не менялись» определять
по пустому списку записанных файлов и возвращать честный результат
(`applied: false`, статус reverted, diagnostics пуст) либо заранее отказывать
в превью тем же кодом. Контрактный тест: open без дельт → apply → revert =
ok без `history.*` ошибок.

## Заметки

Связь: [[bug-change-open-archive-schema-violating-files]] (change open создаёт невалидные proposal/tasks), [[bug-change-apply-target-outside-root]],
[[bug-change-id-grammar]]. Проверено в том же аудите: полный цикл с дельтой (ADDED) работает —
дефект касается только вырожденного случая без дельт.
- 2026-12-18 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-change-revert-empty-change-revision-unknown) → `fixed` (revert apply exit=0 status=reverted files=[] codes=[]); перенесён в `bugs/archive/` (`--close-fixed --apply`).
