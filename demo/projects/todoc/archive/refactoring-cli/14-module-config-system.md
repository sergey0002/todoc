---
id: doc:projects/todoc/archive/refactoring-cli/14-module-config-system.md
title: "Этап 14: P2/P3 — Общий config-контейнер и module registry"
doc_type: research_report
lang: ru
created: 2026-12-07
updated: 2026-12-07
repo_source: "docs/refactoring-cli/14-module-config-system.md"
status: "done"
tags: ["imported", "research-report", "refactoring-cli"]
---

# Этап 14: P2/P3 — Общий config-контейнер и module registry

**Цель:** дать общий механизм включения/отключения модулей по конфигу —
не трогая код, не разрушая контракт CLI.

**Входные условия:** Этап 6 (порты), Этап 13 (ranker-registry, парт pattern).

## Задачи

1. **Определить module registry.**
   - `ModuleRegistry` (declarative): decorator `@register_module(name, kind,
     depends_on, enabled_by_default)`.
   - Module kinds: `parser`, `ranker`, `retriever`, `history-backend`,
     `index-backend`, `feature`.

2. **Создать composition root (если ещё нет — объединить с Этап 6).**
   - Единственная функция, которая «собирает» bundle:
     `build_service(config: ModuleConfig) -> ServiceBundle`.
   - Подменяет enabled-модули; use-cases получают bundle.

3. **Создать `todoc.config` (declarative JSON).**
   - `DATA_ROOT/.todoc/config.json`:
     ```json
     { "modules": { "ranker.bm25": {"enabled": false},
                    "parser.yaml": {"enabled": true} } }
     ```
   - Declarative data — без executable code (P10).

4. **Добавить проверку конфига.**
   - unknown-module — явная ошибка (diagnostic), не silent skip.
   - Включенный модуль, который зависит от выключенного — ошибка.
   - `doctor`/`capabilities` показывает включенное/отключенное (diagnostic).

5. **Добавить тесты конфигурации.**
   - Включение/отключение модуля — без правки кода.
   - unknown-module — ошибка.
   - Контракт CLI не меняется (golden-тесты).

## Обратная совместимость

- **Конфигурация — декларативная и опциональная.** Если
  `todoc.config` отсутствует — система ведёт себя как baseline
  (все модули включены по default).
- **Выключение модуля — явное и изменяемое:** не silent; пользователь
  видит включенное/отключенное (doctor/capabilities).
- **Контракт CLI не меняется:** включение/отключение модулей — не
  добавляет новые команды/ключи; выходные коды и ответы прежние.
- **Characterization-тест:** при default-config поведение = baseline
  (golden-тесты, Этап 4).

## Проверки (гейт этапа)

- `ModuleRegistry` и composition root существуют.
- `todoc.config` declarative-формат существует.
- Включение/отключение модулей работает без правки кода.
- unknown-module — явная ошибка.
- Гейты (tests, coverage, validate, linkcheck) проходят.

## Чек-лист завершения

- [x] Module registry. (`application/modules.py`: `Module`/`ModuleRegistry`, декоратор-style `register`, kinds `parser`/`ranker`/`retriever`/`history-backend`/`index-backend`/`feature`.)
- [x] Composition root. (`composition.build_service(root, config) -> ServiceBundle` — единственная функция сборки bundle; валидация unknown-module/disabled-dependency явная.)
- [x] `todoc.config` declarative. (`.todoc/config.json` — декларативный JSON, без исполняемого кода; absence = baseline.)
- [x] Проверка конфига (unknown-module). (`ModuleRegistry.validate` → диагностики; `build_service` raising `TodocError` EXIT_USAGE; tests в `test_modules.py`.)
- [x] Тесты включения/отключения. (`tests/unit/test_modules.py` — включение/отключение без правки кода, unknown-module, disabled-dependency, effective-state.)
- [x] Гейты проходят (tests, coverage 100%, validate 0, linkcheck 0).

**Состояние:** реализовано.

**Аудит (финальный):** composition root добавлен в `composition.py` (`ServiceBundle` + `build_service`); `DEFAULT_MODULES`-registry и declarative config existed ранее. Гейты: 2189 тестов, coverage 100%, validate 0, linkcheck 1556/0, render-check ok, mypy SDK 0.

## Что не делать

- Не делать plugin-API «на будущее» до второй реальной реализации
  (ложенная сложность).
- Не включать исполняемый код в config (P10: только декларатив).
