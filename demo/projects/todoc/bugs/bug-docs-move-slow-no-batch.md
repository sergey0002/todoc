---
id: doc:projects/todoc/bugs/bug-docs-move-slow-no-batch.md
title: "docs move идёт ~45 секунд на файл и не умеет пакет или папку"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-09
legacy_id: "BUG-096"
status: "open"
severity: "major"
agent_impact: ["friction", "token_overrun"]
component: "engine"
found: "2026-12-06"
tags: ["bugs", "bug-report", "move", "performance"]
---

# docs move идёт ~45 секунд на файл и не умеет пакет или папку

| Поле | Значение |
|---|---|
| Bug ID | bug-docs-move-slow-no-batch |
| Компонент | engine: `docs move` (план и применение) |
| Обнаружено | 2026-12-06 — перенос 18 документов между проектами демо |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux; демо в раскладке projects (5 проектов, ~560 документов); ветка `arena/cb2cea85-todoc` |

## Сводка

На демо (~560 документов, 235 записей) один `docs move` = предпросмотр ~13 с + apply ~30 с
(CPU 100%, `time`: real 12.7 s на предпросмотр). Пакетного режима и переноса папки нет:
18 файлов — ~14 минут фоновых циклов в shell. Агенту без фоновых процессов это недоступно
(таймауты инструментов), а `project migrate-flat` переносит 633 файла за ~30 с — то есть
дело не в объёме данных, а в пофайловой полной пересборке.

## Шаги воспроизведения

1. `time todoc docs move --root demo --project todoc --from projects/todoc/references/workflow.md --to projects/core/harness/skill/references/workflow.md` → real ≈ 12.7 s.
2. `--apply --if-hash <h>` → ≈ 30 s.

## Ожидаемое поведение

Секунды на файл; `docs move --from-list moves.tsv` или перенос папки одной транзакцией
с одним планом и одним хешем.

## Фактическое поведение

~45 с на файл, только по одному.

## Доказательства

- `time` в сессии 2026-12-06; логи `/tmp/mv2.log`, `/tmp/moves.log` (9 + 9 переносов).

## Воздействие

Реорганизация датасета упирается во время; агент вынужден обходить команду `mv`
(и терять переписывание ссылок, см. [[bug-move-rejects-dot-directories]]). `agent_impact: friction, token_overrun`.

## Предложение по исправлению

Профилировать (вероятно, полный скан и ре-валидация датасета на каждом шаге); пакетный
план для списка переносов, переиспользующий один снимок индекса.

## Заметки

- 2026-12-06 — найден при волне 0 плана code-documentation-sdd.
- 2026-12-07 — добавлена проба `probe_bug_096` в `tools/bug_acceptance.py` (интроспекция опций Click): статус `open` — у `docs move` нет пакетных опций.
