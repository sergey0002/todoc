---
id: doc:projects/todoc/plan/wikilink-record-twin/wikilink-record-twin.md
title: "bug-docs-move-wikilink-ambiguous-record-twin: перенос документа с одноимённой записью-двойником"
doc_type: plan
lang: ru
created: 2026-12-08
updated: 2026-12-09
status: done
status_basis: "Владелец 2026-12-08: «да» на «поставить плану bug-docs-move-wikilink-ambiguous-record-twin статус done»"
covers: ["doc:projects/todoc/bugs/archive/bug-docs-move-wikilink-ambiguous-record-twin.md"]
tags: ["plan", "bug-fix", "team-task", "pilot"]
---

# bug-docs-move-wikilink-ambiguous-record-twin: перенос документа с одноимённой записью-двойником — план реализации

> **Исполнителю (агенту):** план самодостаточен — читай его и контекст [context](context.md), а не историю сессии.
> Работай по задачам сверху вниз; шаги отмечаются чекбоксами (`- [ ]`) в том же коммите, который делает шаг.

**Цель:** `docs move` переносит документ с одноимённой записью-двойником `records/documents/<stem>.json`, когда на него ведут вики-ссылки по имени.
**Спека:** [bug-docs-move-wikilink-ambiguous-record-twin](../../bugs/archive/bug-docs-move-wikilink-ambiguous-record-twin.md); исследование [wikilink-resolution](research/wikilink-resolution.md); контекст [context](context.md).
**Стек:** Python 3.11, pytest; `src/todoc/application/{validator,move_rewrite}.py`.

## 1. Критерии успеха

1. Перенос документа `a.md` с двойником `a.json` и вики-ссылкой `[[a]]` проходит; ссылка не меняется (тест).
2. Два Markdown-файла `a.md` — по-прежнему `move.wikilink_ambiguous`; текст ошибки называет файл со ссылкой, ссылку и кандидатов (тест).
3. В демо `TODOC_PROJECT=todoc todoc docs move --root demo --from projects/todoc/constitution/constitution.md --to projects/todoc/notes/constitution.md --preview` → `ok: true` (до исправления — `move.wikilink_ambiguous`). Перенос `agent-contract.md` упирается в отдельный [bug-link-line-drift-after-multiline-code-span](../../bugs/archive/bug-link-line-drift-after-multiline-code-span.md) — см. §8.

## 2. Вне скоупа

- Разрешение ссылок в `validate`, `docs links`, `migrate`, `read`.
- Поля `path`/`evidence` у `ValidationError` и диагностик CLI.
- Сам перенос двойников в демо (только предпросмотр как проверка).
- [[bug-link-line-drift-after-multiline-code-span]]: строка ссылки после код-спана с переносом строки (найден на шаге 3).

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

- [x] **Шаг 1: падающие тесты** в `tests/unit/test_move_rewrite.py`: `test_record_twin_does_not_block_move` (в `kb`: двойник формы демо `records/documents/a.json` — `{"record_id": "document:a", "entity_type": "document", "title": "A", "source_path": "inbox/a.md"}`, `notes/hub.md` с `[[a]]`; `plan_move(..., source="inbox/a.md", target="other/a.md")` проходит, `hub` не в изменённых файлах) и `test_ambiguity_message_names_link` (два `a.md`: отказ, в тексте — `notes/hub.md`, `[[a]]` и оба пути).
  Проверка: `.venv/bin/python -m pytest tests/unit/test_move_rewrite.py -q` → ожидается: 2 failed.
- [x] **Шаг 2: `prefer_markdown`** в `validator.py` и её вызов в `rewrite_links` для старого и нового индекса; текст отказа: `Ambiguous wikilink [[<ссылка>]] in <файл>: <кандидаты через запятую>.`
  Проверка: `.venv/bin/python -m pytest tests/unit/test_move_rewrite.py tests/unit/test_move.py -q` → ожидается: все passed.
- [x] **Шаг 3: проверка в демо и покрытие**.
  Проверка: `TODOC_PROJECT=todoc tools/todoc docs move --root demo --from projects/todoc/constitution/constitution.md --to projects/todoc/notes/constitution.md --preview` → ожидается: `ok: true` (до исправления — `move.wikilink_ambiguous`); `.venv/bin/coverage run --branch -m pytest tests/unit/test_move_rewrite.py tests/unit/test_move.py -q && .venv/bin/coverage report -m --include=src/todoc/application/validator.py,src/todoc/application/move_rewrite.py` → в Missing нет строк `prefer_markdown` и новых строк `rewrite_links` (100 % всего `src/todoc` — этап `test`).

## 6. Definition of Done

- Шаги задачи 1 отмечены; тесты зелёные; покрытие 100 %.
- Ревью без замечаний по существу; гейты `validate --all` = 0, `stale` = 0.
- Баг-репорт [[bug-docs-move-wikilink-ambiguous-record-twin]] закрывается пробой `tools/bug_acceptance.py` (после приёмки).

## 7. Риски и митигации

| Риск | В×В | Митигация | Владелец |
|---|---|---|---|
| Предпочтение Markdown скроет настоящую неоднозначность | Н×С | правило только при ровно одном `.md`; тест двух `a.md` | coder |
| Вики-ссылка на запись `[[x.json]]` сломается | Н×С | правило только для цели без расширения | coder |

## 8. Прогресс и отклонения

- `2026-12-08` — план написан ролью `planner` в репетиции `team-task` (волна 18, задача 9).
- `2026-12-08` — аудит: CONCERNS ([отчёт](audits/2026-12-08-audit.md)); человек на `q-audit`: «Исполнять [Рекомендуется]». Planner учёл оба замечания: двойник в тесте — формы `document:<stem>`, в шаге 3 — команда покрытия (план и запись задачи).
- `2026-12-08` — `implement` (coder): шаги 1–3 выполнены (красная фаза: 3 failed; зелёная: 42 passed). Отклонение на шаге 3: предпросмотр переноса `agent-contract.md` после исправления дал `move.link_unsupported` — в `HOME.md:168` ссылка стоит после код-спана с переносом строки, парсер занижает её строку на 1. Это отдельный дефект, заведён [bug-link-line-drift-after-multiline-code-span](../../bugs/archive/bug-link-line-drift-after-multiline-code-span.md), вне скоупа; проверка шага 3 и критерий 3 перенесены на двойник `constitution` (`ok: true`, до исправления — `move.wikilink_ambiguous`). В тест двойника добавлена посторонняя `[[b]]` — покрывает пропуск чужой вики-ссылки в `rewrite_links`.
- `2026-12-08` — приёмка: владелец ответил «да» — очередь `work_queue:todoc-team-task-bug-127` закрыта (`done`, подтверждение `human:owner`), статус плана `done`. [[bug-docs-move-wikilink-ambiguous-record-twin]] закрыт пробой `tools/bug_acceptance.py` и перенесён в `bugs/archive/`.
