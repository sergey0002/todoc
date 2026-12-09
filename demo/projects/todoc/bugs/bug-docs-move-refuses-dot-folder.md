---
id: doc:projects/todoc/bugs/bug-docs-move-refuses-dot-folder.md
title: "docs move отказывает move.path_invalid при переносе в зарезервированную папку .research/"
doc_type: bug_report
lang: ru
created: 2026-12-08
updated: 2026-12-09
severity: "minor"
agent_impact: "friction"
tokens_extra_est: 2000
status: "open"
tags: ["bugs", "bug-report", "move", "paths", "research"]
legacy_id: "BUG-132"
---

# docs move отказывает move.path_invalid при переносе в зарезервированную папку .research/

| Поле | Значение |
|---|---|
| Bug ID | bug-docs-move-refuses-dot-folder |
| Компонент | engine |
| Обнаружено | 2026-12-08 — волна 2 карты `roadmap-agent-code-orientation`, задача 5: перенос `plan/competitive-analysis.md` → `.research/competitive-analysis.md` |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

`docs move` отказывает с `move.path_invalid` («Target name is not portable.»), если путь цели
проходит через папку с точкой в начале имени — в том числе через зарезервированную папку
исследований `.research/` (правило `reserved-research`, вид `research`). Проверка размещения
(`folder.doc_type_not_allowed`) при этом сама подсказывает именно этот перенос.

## Шаги воспроизведения

1. В демо до волны 2: `projects/todoc/plan/competitive-analysis.md` (`doc_type: competitive_analysis`).
2. `TODOC_PROJECT=todoc todoc docs move --root demo --from projects/todoc/plan/competitive-analysis.md --to projects/todoc/.research/competitive-analysis.md`
   → `ok: false`, `move.path_invalid`, «Target name is not portable.».
3. `todoc validate --root demo --all` (с описателями волны 2) → `folder.doc_type_not_allowed` с
   `suggested_fixes[0].replacement` = та же команда `docs move … --to projects/todoc/.research/competitive-analysis.md`.

## Ожидаемое поведение

Перенос в существующую зарезервированную папку проходит: точка в начале имени папки допустима
на всех ОС (непереносимы только точка и пробел в конце имени, `src/todoc/application/write.py:232`,
докстринг `portable_name`). Подсказка проверки размещения выполнима.

## Фактическое поведение

`checked_path(..., portable=True)` (`src/todoc/application/move.py:28-40`) сравнивает каждый сегмент
с `portable_name(part)`; `portable_name` делает `strip(" .")` — снимает точки и в начале, поэтому
`portable_name(".research") == "research"` ≠ `.research` → отказ.

## Доказательства

```
$ TODOC_PROJECT=todoc tools/todoc docs move --root demo --from projects/todoc/plan/competitive-analysis.md --to projects/todoc/.research/competitive-analysis.md
ok=false diagnostics=[{"code": "move.path_invalid", "message": "Target name is not portable."}]
```

## Воздействие

- Подсказка `folder.doc_type_not_allowed` для видов `research_report`, `research_note`,
  `competitive_analysis` не выполняется штатной командой; обход — `git mv`, переписать 43
  относительные ссылки скриптом, поправить `source_path` двойника, `sync --apply`.
- `agent_impact: friction`, ~2000 лишних токенов на эпизод.

## Предложение по исправлению

1. В `checked_path` проверять переносимость без снятия ведущих точек: `part.rstrip(" .") != part`
   и запрещённые символы/имена устройств, но не ведущую точку.
2. Тест: `docs move` в `.research/<имя>.md` проходит предпросмотр и `--apply`; цель с точкой в
   конце имени по-прежнему `move.path_invalid`.

## Заметки

Связано с [[bug-docs-move-wikilink-ambiguous-record-twin]] (второй обход той же задачи 5 — у `constitution.md` запись-двойник).
