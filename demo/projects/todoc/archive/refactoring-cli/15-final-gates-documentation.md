---
id: doc:projects/todoc/archive/refactoring-cli/15-final-gates-documentation.md
title: "Этап 15: Финальные гейты, документация и бенчмарк"
doc_type: research_report
lang: ru
created: 2026-12-07
updated: 2026-12-07
repo_source: "docs/refactoring-cli/15-final-gates-documentation.md"
status: "done"
tags: ["imported", "research-report", "refactoring-cli"]
---

# Этап 15: Финальные гейты, документация и бенчмарк

**Цель:** закрыть базовый релиз рефакторинга: все гейты, документация
актуальная, бенчмарк в CI, финальная сверка.

**Входные условия:** Этап 1–14 пройдены.

## Задачи

1. **Полная сверка capability-registry vs Click-дерево и vs справочник.**
   - `tools/render_cli_reference.py --check` — проходит.
   - **Сверка с `docs/state/cli.md` (справочник команд — источник истины):**
     каждая из 68 листовых команд есть в справочнике, и наоборот;
     расхождений нет. Справочник генерируется из Click-дерева и должен
     быть в sync с кодом.
   - Список команд (68) — совпадает с `README.md` и `docs/README.md`
     (F18 закрыт).

2. **Полный тест-набор + покрытие.**
   - `pytest` — все проходят.
   - `coverage run --branch --source=src/todoc -m pytest -q && coverage
     report -m --fail-under=100` — 100 %.

3. **Датасет-гейт + linkcheck.**
   - `todoc --root demo validate --all` — 0 диагностик.
   - `tools/linkcheck.py` — 0 broken.

4. **Тест «чтение не пишет».**
   - Для read-команд (docs search/read, records query): попытка записи
     перехватывается; сравниваются снимки data-root.
   - Если read-команда пишет — это баг (конституция: read не пишет).

5. **Бенчмарк в CI.**
   - `bench/`-скрипт на demo-корпусе: rebuild/search.
   - Порог (fixed): rebuild, search — не хуже baseline.
   - Не менять критерии без согласования.

6. **Обновить документацию.**
   - `docs/state/03-cli-reference.md` — актуальный список команд и ключи.
   - `docs/cliaudit.md` — отметить пройденные этапы и закрытые проблемы.
   - `README.md` / `docs/README.md` — согласовать число команд.

7. **Финальный отчёт этапа.**
   - Создать `docs/refactoring-cli/final-report.md`: что сделано, какие
     проблемы закрыты (по F-номмерам из `docs/cliaudit.md`), гейты,
     оставшиеся задачи.

## Обратная совместимость — финальная сверка

- **Полный inventory-check:** все 69 команд (alias `docs mv` удалён на Этап 16, `plan apply` — Этап 17), aliases
  (`docs mv`, `--depth/--max-depth`, `--dry-run/--preview`,
  `--history-tag/--tag`), атрибуты (`--attr-NAME`), exit-codes 0–6 —
  совпадают с baseline Этап 1.
- **Все возможности сохраняются:** проверить, что ни одна команда,
  ключ или semantic не потеряны (golden-тесты всех команд проходят).
- **Документация** описывает контракт как есть, без изменений
  (69 команд, ключи, exit-codes).

## Проверки (гейт этапа)

- Все гейты (tests, coverage 100 %, validate, linkcheck, cli-reference)
  проходят.
- **Сверка capability-registry vs справочник `docs/state/cli.md` —**
  расхождений нет; справочник в sync с кодом (`render_cli_reference --check`).
- Тест «чтение не пишет» проходит.
- Бенчмарк установлен в CI.
- Документация актуальна.
- Финальный отчёт создан.

## Чек-лист завершения

- [x] capability-registry vs Click-дерево совпадает (**69 листьев**, 13 групп; 82 записи в инвентаре).
- [x] **capability-registry vs справочник `docs/state/cli.md` —** расхождений нет.
- [x] `render_cli_reference --check` проходит (exit 0).
- [x] Полный тест-набор + покрытие 100 % (**2189 тестов**; 10607 stmts / 3914 branches).
- [x] Датасет-гейт + linkcheck (validate 0 ошибок, linkcheck 0 broken — 1556 ссылок).
- [x] Тест «чтение не пишет» (`tests/unit/test_read_no_write.py`, 16 команд).
- [x] Бенчмарк в CI (`bench/run_benchmark.py --quick`: K1–K30 все pass).
- [x] Документация обновлена (`docs/state/cli.md` в sync, README согласован: 68 команд, `docs/cliaudit.md` с примечанием о реализации).
- [x] Финальный отчёт создан (`docs/refactoring-cli/final-report.md`).

**Состояние:** реализовано.

## Что не делать

- Не закрывать этап без прохождения всех гейтов.
- Не менять контракт CLI в финальных правках без явного согласования.
