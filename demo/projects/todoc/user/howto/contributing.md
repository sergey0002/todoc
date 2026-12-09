---
id: doc:projects/todoc/user/howto/contributing.md
title: "Внести изменение в todoc: гейты, тесты, баги, именование"
doc_type: howto
lang: ru
created: 2026-12-07
updated: 2026-12-09
diataxis: howto
audience: ["developer", "agent"]
tags: ["howto", "docs", "user-docs", "contributing", "testing", "quality"]
---

# Внести изменение в todoc: гейты, тесты, баги, именование

## Задача

Изменить код `src/todoc` или данные демо так, чтобы изменение прошло локальные гейты
проекта (CI нет — [adr-no-ci](../../adr/adr-no-ci.md)), не сломало контракт CLI и оставило
документацию кода в согласии с фактами.

## Рецепт

1. **Окружение.** Проектный `.venv` с пакетами в режиме разработки:

```bash
python3 -m venv .venv
.venv/bin/pip install -e . -e packages/skill-manager -e packages/session-mining pytest coverage pyyaml
```

   Обёртка `tools/todoc` запускает CLI из исходников (`PYTHONPATH=src:…`).

2. **Где писать код.** Правила размещения — в [02. Архитектура CLI](../../state/02-cli-architecture.md):
   команда в `cli.py` — только декоратор Click и делегирование; логика — в
   `application/<подсистема>.py`; новый формат — в `adapters/formats/`; хранилище — порт и
   адаптер, подключение только в `composition.py`. Application-слой не импортирует адаптеры
   хранилища — это проверяет архитектурный тест в `tests/unit/test_storage_contracts.py`.
   Новая ситуация отказа — новый стабильный `code` и подсказка в
   `src/todoc/data/guidance/ru.json`, а не текст в коде ([adr-guidance-p15](../../adr/adr-guidance-p15.md)).

3. **Тест первым.** Падающий тест рядом с подсистемой: `tests/unit/` (use-case),
   `tests/cli/` (конверт и коды выхода), `tests/integration/` (демо, многошаговые сценарии).
   Контракт вывода защищают golden-эталоны (`tests/cli/golden/`): изменение формата ответа —
   осознанное обновление эталона (`TODOC_UPDATE_GOLDEN=1` в тестах, где он поддерживается)
   и проверка diff эталона глазами.

4. **Быстрый прогон** во время работы:

```bash
env PYTHONPATH=src:packages/skill-manager/src:packages/session-mining/src \
  .venv/bin/python -m pytest -q tests/unit/test_<подсистема>.py tests/cli/test_<команда>.py
```

5. **Документация кода.** Факты (`facts`) записей `code_module`, `cli_command`,
   `diagnostic_code`, `config_option`, `test_suite` пишет генератор; авторские поля
   (`purpose`, `cause`/`fix`, `responsibility`) и тексты правятся руками:

```bash
env PYTHONPATH=src:packages/skill-manager/src:packages/session-mining/src \
  .venv/bin/python tools/gen_code_docs.py all        # факты + витрины references/
env PYTHONPATH=src:packages/skill-manager/src:packages/session-mining/src \
  .venv/bin/python tools/gen_code_docs.py counters   # state/counters.generated.md
tools/todoc stale --root demo --project todoc       # проза, устаревшая из-за кода
```

   Новый код ошибки без `cause`/`fix` виден в `gen_code_docs.py coverage`
   (`codes_without_cause_fix`); команда без пользовательского текста —
   `commands_without_user_doc`. Пример в `user/**/*.md` с блоком `bash doctest` исполняется
   тестом `tests/docs/test_doc_examples.py`.

6. **Данные демо.** Новые документы — `todoc docs new`, записи — `todoc records create`
   (предпросмотр → `--apply`); правка существующего файла — в файле и сразу
   `todoc sync --apply --root demo <путь>`.

7. **Баг-репорт** на любой дефект или недочёт эксплуатации (лишние вызовы, обходные пути,
   перерасход токенов) — до исправления, с поиском дубликата:
   [завести баг-репорт](file-bug-report.md). Исправленный баг получает пробу в
   `tools/bug_acceptance.py`, а репорт — статус и заметку с датой и коммитом.

8. **Именование.** Заголовок — на русском в `title`; файл — латиница, kebab-case
   (`docs new --path <папка>/<english-slug>.md`); id новых типов — `snake_case` из 1–2 слов.
   Коммиты — Conventional Commits (`fix(project): … (bug-project-init-flat-layout-hides-corpus)`, `docs(todoc): …`).

## Проверка

Перед коммитом — все гейты зелёные:

```bash
tools/todoc validate --root demo --all                          # 0 диагностик (флага --project у validate нет)
.venv/bin/python tools/linkcheck.py                             # broken 0
env PYTHONPATH=src:packages/skill-manager/src:packages/session-mining/src \
  .venv/bin/python tools/gen_code_docs.py all --check            # факты совпадают с кодом
env PYTHONPATH=src:packages/skill-manager/src:packages/session-mining/src \
  .venv/bin/python tools/gen_code_docs.py counters --check
git diff --check
env PYTHONPATH=src:packages/skill-manager/src:packages/session-mining/src \
  .venv/bin/python -m coverage run --branch --source=src/todoc -m pytest -q
.venv/bin/python -m coverage report -m --fail-under=100         # TOTAL 100%
env PYTHONPATH=src:packages/skill-manager/src .venv/bin/python tools/bug_acceptance.py --root demo --gate
```

Быстрая самопроверка данных демо без полного прогона:

```bash doctest
todoc validate --root demo --all --output json
# expect: "ok": true
```

## Подводные камни

- Покрытие 100 % строк **и ветвей** — проектное правило: непокрытая ветка останавливает
  коммит так же, как падающий тест.
- `gen_code_docs.py counters` не входит в `all` (каждый новый документ меняет счётчики) —
  запускайте его отдельно перед коммитом, иначе упадёт
  `test_demo_records_and_views_are_up_to_date`.
- Полный прогон с покрытием идёт десятки минут — запускайте его в фоне, а во время работы
  гоняйте затронутые файлы тестов.
- Без `--project todoc` команды демо видят только `core` — см.
  [проекты и окно чтения](projects-and-window.md).
- Тесты с жёсткими путями к демо (`demo/projects/todoc/…`) правятся вместе с переносом
  файлов демо.
