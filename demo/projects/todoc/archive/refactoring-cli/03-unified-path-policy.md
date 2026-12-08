---
id: doc:projects/todoc/archive/refactoring-cli/03-unified-path-policy.md
title: "Этап 3: P0 — Единая политика путей"
doc_type: research_report
lang: ru
created: 2026-12-07
updated: 2026-12-07
repo_source: "docs/refactoring-cli/03-unified-path-policy.md"
status: "done"
tags: ["imported", "research-report", "refactoring-cli"]
---

# Этап 3: P0 — Единая политика путей

**Цель:** чтобы все сценарии записи (экспорт, витрины, теги, документы)
проверяли границы DATA_ROOT **одним и тем же механизмом**, без дублирования
и без путей, вырывающихся из корня.

**Входные условия:** Этап 1 (baseline), желательно Этап 2 (транспорт/launcher).

## Задачи

1. **Создать `src/todoc/application/policy.py` — единую функцию проверки пути.**
   - Функции:
     - `assert_within_root(root, target)` — проверка, что target внутри root
       после normalization.
     - `normalize_within(root, target)` — normalization + resolve + проверка.
     - `check_scope(root, scope)` — проверка подкорневого scope.
   - Правило: symlinks, `..`, абсолютные пути — все раскрываются и проверяются.

2. **Пусти все сценарии записи использовать `policy.py`.**
   - Заменить существующие дублированные проверки (в cli.py и
     application-layer) на единый API.
   - Особенно: экспорт, витрины, запись тегов, `docs new/edit`, `records`.

3. **Добавить контрольные (negative) тесты.**
   - Для каждого сценария записи: попытка выйти через `../`, через symlink,
     через абсолютный путь, через путь с обходом — должна **отклоняться**.
   - Тесты покрывают не только cli-уровень, но и application-layer (policy-unit-tests).

4. **Добавить diagnostic для явного нарушения.**
   - Если путь не проходит политику — явная ошибка (exit 2 / exit code
     contract), не silent skip и не тройной fallback.

5. **Зафиксировать контракт политики.**
   - Записать в `docs/refactoring-cli/` (или обновление `docs/state/`) правила:
     что считается внутри корня, как обрабатываются symlinks, абсолютные
     пути, `..`-обходы.

## Обратная совместимость

- **Поведение не меняется для допустимых путей.** `policy.py` проверяет
  то же, что и текущие проверки — без новых ограничений для ранее
  допустимых сценариев (characterization-тесты: каждый рабочий сценарий
  из baseline проходят как есть).
- **Ответы и exit-codes** — без изменений.
- Атрибуты и ключи — без изменений (политика — интернальная деталь).

## Проверки (гейт этапа)

- `policy.py` существует и используется везде (grep: нет старых дублированных
  проверок пути в cli.py/application).
- Control-тесты на выход за пределы корня (`../`, symlink, абсолютный путь)
  проходят и падают при нарушении.
- Только один механизм проверки пути (статический анализ + тесты).
- Все гейты (tests, coverage, validate, linkcheck) проходят.

## Чек-лист завершения

- [x] `policy.py` создан.
- [x] Все сценарии записи используют `policy.py` (без дублирования).
- [x] Control-тесты на `../`, symlink, абсолютный путь в тест-наборе.
- [x] Явное diagnostic на нарушение.
- [x] Контракт политики записан.
- [x] Гейты проходят.

**Состояние:** реализовано — `src/todoc/application/policy.py`
(`within_root`/`normalize_within`/`assert_within_root`/`check_scope`/`relative_within`);
write-сценарии (`write.py`, `metadata_patch.py`, `changes.py`, `staleness.py`,
`skills.py`, `cli.py`) проведены через `policy.within_root`.

## Что не делать

- Не оставлять старые проверки в cli.py (дублирование — причина багов).
- Не допускать silent fallback — нарушение должно быть явным.
