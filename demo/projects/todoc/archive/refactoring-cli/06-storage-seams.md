---
id: doc:projects/todoc/archive/refactoring-cli/06-storage-seams.md
title: "Этап 6: P1 — Разделение хранения и данных (порты + fake)"
doc_type: research_report
lang: ru
created: 2026-12-07
updated: 2026-12-07
repo_source: "docs/refactoring-cli/06-storage-seams.md"
status: "done"
tags: ["imported", "research-report", "refactoring-cli"]
---

# Этап 6: P1 — Разделение хранения и данных (порты + fake)

**Цель:** чтобы слой приложения зависел от **логических интерфейсов**,
а не от физических файлов, и чтобы замена хранилища (JSON → SQLite,
embedded → git) не тронула приложение и CLI.

**Входные условия:** Этап 4 (golden-тесты — защита поведения).

## Задачи

1. **Определить порты (интерфейсы) для хранилища.**
   - `IndexStore`: `read_index(...)`, `write_index(...)`, `publish_index(...)`.
   - `BeforeImageSource`: «где взять старую версию файла».
   - `HistoryStore`: «сохранить/почитать события истории».
   - `CacheStore`: «снимок данных / кэш разбора».
   - Все в `src/todoc/ports/` (или `application/ports.py`).

2. **Выделить адаптеры (физическую реализацию).**
   - `adapters/filesystem/` и `adapters/formats/` уже существуют —
     сделать их реализациями портов.
   - Адаптер отвечает только за физическое хранение; правила — в
     application-layer.

3. **Создать fake-адаптеры.**
   - `FakeIndexStore`, `FakeHistoryStore` (в-memory) — для tests без IO.
   - Contract-тест: real-адаптер и fake ведут себя одинаково на парных
     вызовах (тесты подстановки).

4. **Внедрить composition root.**
   - В `src/todoc/composition.py`: функция, которая «собирает» bundle —
     подменяет адаптеры. Use-cases не знают о физическом хранении.

5. **Тест на подменяемость.**
   - Тест: заменить IndexStore на fake → приложение работает одинаково.
   - Тест: правила (validator/scanner) не зависят от физического файла.

## Обратная совместимость

- **Физический формат данных не меняется.** Появление портов и
  composition root — внутренняя деталь; JSON-индекс и JSONL-история
  остаются тем же форматом и тем же путем.
- **Semantics adapтеров не меняется:** fake и real-адаптер ведут себя
  одинаково — это и есть гарантия обратной совместимости.
- Ответы команд, exit-codes — без изменений (golden-тесты, Этап 4).

## Проверки (гейт этапа)

- Порты (`IndexStore`, `BeforeImageSource`, `HistoryStore`, `CacheStore`)
  определены и используются application-layer.
- Real-адаптер и fake-адаптер проходят contract-тесты (ведут себя одинаково).
- Composition root существует (единственная точка подмены).
- Application-layer не имеет прямого доступа к физическим файлам (кроме
  через порты/адаптеры).
- Гейты (tests, coverage 100 %, validate, linkcheck) проходят.

## Чек-лист завершения

- [x] Порты определены.
- [x] Адаптеры — реализации портов.
- [x] Fake-адаптеры и contract-тесты.
- [x] Composition root. (storage-wiring: `composition.py` — `default_index`/
  `default_parse_cache`/`default_history_store`/`default_history_backend`;
  module-level composition root `build_service` — Этап 14, не противоречит.)
- [x] Application-layer не трогает физические файлы напрямую.
- [x] Гейты проходят.

**Состояние:** реализовано — порты (storage.py, ports/history.py) + composition root + fake-адаптеры (src/todoc/testing/fakes.py) + contract-тесты.

## Что не делать

- Не делать порты для «всего подряд» — только там, где есть реальная
  подмена/зависимость.
- Не разрешать application-layer прямой IO (todo: current direct IO in cli.py
  остаётся, см. этапы 9–12 — оно уходит в follow-up).
