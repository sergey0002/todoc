---
created: 2026-11-24
updated: 2026-11-28
id: doc:state-testing
title: "Состояние: тесты и качество"
doc_type: state_doc
status: active
lang: ru
source: docs/state/10-testing-and-quality.md
copied: true
tags: [state, as-is, состояние, качество]
---

# 10. Тестирование и приёмка

На объединённом дереве `2c0085a` прошли 1699 тестов. Покрытие составило 8724 строки и 3242 ветви без пропусков. Проверка выполнена в WSL на Python 3.14.4. Обзор команд и токенизация проверены отдельными сценариями. [Выпуск и приёмка](../notes/unified-cli-release.md)

На рабочей ветке реализации move (2026-11-28) набор расширен до **1923 тестов**. Добавлены проверки read-only preview, полного read-set, URI-encoding, неподтверждённых span, метаданных, stale/ack, отказов записи/истории/индекса/rollback и безопасного whole-event revert. Полевой сценарий на копии demo сравнивает byte-manifest до move и после revert. Результаты финального полного coverage-гейта — в §8 плана docs-move-implementation; исторические измерения выпуска выше не заменяют этот гейт.


При интеграции очередей T1–T4 с актуальным master (2026-11-28): **2083 теста**, полный branch coverage **10641 statements / 4138 branches / 100%**. Сохранены .todocignore, state/archive taxonomy и совместимый docs move; добавлен регрессионный тест привязки queue installer preview к ignore rules. Это не приёмка очередей целиком: T5–T12 и queues CLI ещё не реализованы.

## Проверки перед коммитом

```bash
PYTHONPATH=src .venv/bin/python -m coverage run --branch --source=src/todoc -m pytest -q
.venv/bin/python -m coverage report --fail-under=100
PYTHONPATH=src .venv/bin/python -m todoc --root demo validate --all
PYTHONPATH=src .venv/bin/python tools/render_cli_reference.py --check
.venv/bin/python tools/linkcheck.py
git diff --check
```

Для изменённых исходников обязателен полный pytest с покрытием 100% строк и ветвей. Валидация демо должна вернуть ноль диагностик. В выводе linkcheck нужна строка `broken 0`. Актуальность генерируемого справочника проверяет `--check`.

## Что проверяют тесты

- `tests/cli/test_cli_contract.py` — дерево Click, конверт и справка, ошибки и форматы.
- `test_unified_docs.py`, `test_unified_lists.py`, `test_unified_relations.py` и `test_unified_e2e.py` в `tests/cli/` — метаданные, страницы, чтение, фильтрация, связи, preview и история.
- `tests/unit/test_storage_contracts.py` — встроенные и in-memory реализации, отказ записи и чтения, смена источника и конкурентная публикация.
- Сценарии используют изолированные каталоги. Бенчмарк копирует демо перед проверками.

[Воспроизводимый бенчмарк](15-benchmark.md) · Точный синтаксис команд
