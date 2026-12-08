---
id: doc:projects/todoc/plan/bug-127-wikilink-twin/bug-127-wikilink-twin.md
title: "BUG-127: перенос документа с одноимённой записью-двойником"
doc_type: plan
lang: ru
created: 2026-12-08
updated: 2026-12-08
status: "active"
covers: ["doc:projects/todoc/bugs/bug-127-docs-move-wikilink-ambiguous-record-twin.md"]
tags: ["plan", "bug-fix", "team-task", "pilot"]
---

# BUG-127: перенос документа с одноимённой записью-двойником — план реализации

> **Исполнителю (агенту):** план самодостаточен — читай его и контекст [context](context.md), а не историю сессии.
> Работай по задачам сверху вниз; шаги отмечаются чекбоксами (`- [ ]`) в том же коммите, который делает шаг.

**Цель:** `docs move` переносит документ с одноимённой записью-двойником `records/documents/<stem>.json`, когда на него ведут вики-ссылки по имени.
**Спека:** [BUG-127](../../bugs/bug-127-docs-move-wikilink-ambiguous-record-twin.md); исследование [wikilink-resolution](research/wikilink-resolution.md); контекст [context](context.md).
**Стек:** Python 3.11, pytest; `src/todoc/application/{validator,move_rewrite}.py`.

## 1. Критерии успеха

1. Перенос документа `a.md` с двойником `a.json` и вики-ссылкой `[[a]]` проходит; ссылка не меняется (тест).
2. Два Markdown-файла `a.md` — по-прежнему `move.wikilink_ambiguous`; текст ошибки называет файл со ссылкой, ссылку и кандидатов (тест).
3. В демо `TODOC_PROJECT=todoc todoc docs move --root demo --from projects/todoc/references/agent-contract.md --to projects/todoc/notes/agent-contract.md --preview` → `ok: true`.

## 2. Вне скоупа

- Разрешение ссылок в `validate`, `docs links`, `migrate`, `read`.
- Поля `path`/`evidence` у `ValidationError` и диагностик CLI.
- Сам перенос `agent-contract.md` в демо (только предпросмотр как проверка).

## 3. Глобальные ограничения

- Покрытие строк и ветвей `src/todoc` — 100 % (CI).
- Тест `tests/unit/test_move_rewrite.py::test_reference_and_ambiguity` не ослаблять.

## 4. Архитектура и файловая карта

Правило предпочтения Markdown — одна функция рядом с `_wikilink_candidates`; `rewrite_links` применяет её к кандидатам до и после переноса и при отказе собирает текст с файлом, ссылкой и кандидатами.

| Файл | Что меняется |
|---|---|
| `src/todoc/application/validator.py` | новая `prefer_markdown(target: str, candidates: list[str]) -> list[str]` |
| `src/todoc/application/move_rewrite.py` | `rewrite_links`: кандидаты через `prefer_markdown`; сообщение отказа |
| `tests/unit/test_move_rewrite.py` | тесты двойника и текста отказа |

## 5. Задачи

### Задача 1: Markdown важнее записи-двойника при переносе

**Файлы:**
- Modify: `src/todoc/application/validator.py`, `src/todoc/application/move_rewrite.py`
- Test: `tests/unit/test_move_rewrite.py`

**Интерфейсы:**
- Consumes: `_wikilink_candidates(target, by_basename, *, source_path)` (`validator.py`).
- Produces: `prefer_markdown(target: str, candidates: list[str]) -> list[str]` — если у `target` нет расширения, кандидатов больше одного и ровно один оканчивается на `.md`, возвращает `[этот]`; иначе — `candidates` без изменений.

- [ ] **Шаг 1: падающие тесты** в `tests/unit/test_move_rewrite.py`: `test_record_twin_does_not_block_move` (в `kb`: двойник формы демо `records/documents/a.json` — `{"record_id": "document:a", "entity_type": "document", "title": "A", "source_path": "inbox/a.md"}`, `notes/hub.md` с `[[a]]`; `plan_move(..., source="inbox/a.md", target="other/a.md")` проходит, `hub` не в изменённых файлах) и `test_ambiguity_message_names_link` (два `a.md`: отказ, в тексте — `notes/hub.md`, `[[a]]` и оба пути).
  Проверка: `.venv/bin/python -m pytest tests/unit/test_move_rewrite.py -q` → ожидается: 2 failed.
- [ ] **Шаг 2: `prefer_markdown`** в `validator.py` и её вызов в `rewrite_links` для старого и нового индекса; текст отказа: `Ambiguous wikilink [[<ссылка>]] in <файл>: <кандидаты через запятую>.`
  Проверка: `.venv/bin/python -m pytest tests/unit/test_move_rewrite.py tests/unit/test_move.py -q` → ожидается: все passed.
- [ ] **Шаг 3: проверка в демо и покрытие**.
  Проверка: `TODOC_PROJECT=todoc tools/todoc docs move --root demo --from projects/todoc/references/agent-contract.md --to projects/todoc/notes/agent-contract.md --preview` → ожидается: `ok: true`; `.venv/bin/coverage run --branch -m pytest tests/unit/test_move_rewrite.py tests/unit/test_move.py -q && .venv/bin/coverage report -m --include=src/todoc/application/validator.py,src/todoc/application/move_rewrite.py` → строки `prefer_markdown` и `rewrite_links` не в Missing.

## 6. Definition of Done

- Шаги задачи 1 отмечены; тесты зелёные; покрытие 100 %.
- Ревью без замечаний по существу; гейты `validate --all` = 0, `stale` = 0.
- Баг-репорт BUG-127 закрывается пробой `tools/bug_acceptance.py` (после приёмки).

## 7. Риски и митигации

| Риск | В×В | Митигация | Владелец |
|---|---|---|---|
| Предпочтение Markdown скроет настоящую неоднозначность | Н×С | правило только при ровно одном `.md`; тест двух `a.md` | coder |
| Вики-ссылка на запись `[[x.json]]` сломается | Н×С | правило только для цели без расширения | coder |

## 8. Прогресс и отклонения

- `2026-12-08` — план написан ролью `planner` в репетиции `team-task` (волна 18, задача 9).
- `2026-12-08` — аудит: CONCERNS ([отчёт](audits/2026-12-08-audit.md)); человек на `q-audit`: «Исполнять [Рекомендуется]». Planner учёл оба замечания: двойник в тесте — формы `document:<stem>`, в шаге 3 — команда покрытия (план и запись задачи).
