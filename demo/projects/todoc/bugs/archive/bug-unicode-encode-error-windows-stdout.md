---
id: "doc:projects/todoc/bugs/archive/bug-unicode-encode-error-windows-stdout.md"
title: "UnicodeEncodeError на Windows при выводе JSON/table с не-ASCII символами"
doc_type: bug_report
lang: ru
created: 2026-11-28
updated: 2026-12-10
tags: [bugs, bug-report, windows, unicode]
legacy_id: BUG-030
status: fixed
severity: major
agent_impact: [friction, token_overrun]
tokens_extra_est: 1500
component: cli
found: 2026-11-28
---

# UnicodeEncodeError на Windows при выводе JSON/table с не-ASCII символами

| Поле | Значение |
|---|---|
| Bug ID | bug-unicode-encode-error-windows-stdout |
| Компонент | cli (`src/todoc/output/envelope.py:43,60`, `src/todoc/cli.py:61`) |
| Обнаружено | 2026-11-28 — сессия из Windows PowerShell 5.1, рабочая папка UNC-путь `\\wsl.localhost\Ubuntu\home\newuser\projects\todoc` |
| Окружение | todoc 0.1.0, Python 3.14.3, Windows 11 + WSL2 Ubuntu |

## Сводка

CLI падает с `UnicodeEncodeError: 'charmap' codec can't encode character '\u2192'` при выводе JSON или table режима, если в данных есть не-ASCII символы (кириллица, стрелки → и др.). На Windows `sys.stdout` использует кодировку `cp1251`, которая не поддерживает большинство Unicode символов. JSON-режим падает в `envelope.py:43`, table/markdown — в `envelope.py:60`.

## Шаги воспроизведения

1. `python -m todoc docs search --root demo --type bug_report --query "баг" --limit 5`
2. `python -m todoc docs search --root demo --type bug_report --query "баг" --limit 5 --output table`
3. `python -m todoc docs read --root demo --id doc:bug-docs-search-empty-query.md --output json`

Все три команды падают с `UnicodeEncodeError` в `envelope.py` при попытке записи в `sys.stdout`.

## Ожидаемое поведение

CLI должен корректно выводить Unicode в stdout на Windows. Согласно контракту ([[bug-no-runtime-contract-for-windows-wsl-harness]], [[bug-doctor-environment-checks-hardcoded-pass]]), stdout должен быть в UTF-8. Возможные решения:
- Принудительно установить `sys.stdout.reconfigure(encoding="utf-8")` на старте CLI (Python 3.7+)
- Использовать `sys.stdout.buffer.write(text.encode("utf-8"))` вместо `sys.stdout.write(text)`
- Обернуть stdout в `io.TextIOWrapper` с UTF-8

## Фактическое поведение

```
UnicodeEncodeError: 'charmap' codec can't encode character '\u2192' in position 2817: character maps to <undefined>
  File "...\todoc\output\envelope.py", line 43, in emit
    sys.stdout.write(text + "\n")
```

Ошибка воспроизводится детерминированно для любых данных с не-ASCII символами в режимах `json` и `table`/`markdown`.

## Доказательства

```
$ python -m todoc docs search --root demo --type bug_report --query "баг" --limit 5
Traceback (most recent call last):
  ...
  File "...\todoc\output\envelope.py", line 43, in emit
    sys.stdout.write(text + "\n")
  File "C:\Python314\Lib\encodings\cp1251.py", line 19, in encode
    return codecs.charmap_encode(input,self.errors,encoding_table)[0]
UnicodeEncodeError: 'charmap' codec can't encode character '\u2192' in position 2817: character maps to <undefined>

$ python -m todoc docs search --root demo --type bug_report --query "баг" --limit 5 --output table
Traceback (most recent call last):
  ...
  File "...\todoc\output\envelope.py", line 60, in emit
    sys.stdout.write(text)
  File "C:\Python314\Lib\encodings\cp1251.py", line 19, in encode
    return codecs.charmap_encode(input,self.errors,encoding_table)[0]
UnicodeEncodeError: 'charmap' codec can't encode character '\u2192' в position 2015: character maps to <undefined>
```

Код: `src/todoc/output/envelope.py:43` (JSON), `src/todoc/output/envelope.py:60` (table/markdown).

## Воздействие

- Агент не может использовать CLI в Windows напрямую — каждый вызов с не-ASCII данными падает.
- Приходится обходить через WSL (`wsl -e bash -lc "..."`) или перенаправление в файл (`--out`), что требует дополнительных вызовов и чтений (~1.5k токенов за эпизод).
- Нарушает контракт CLI как agent-first инструмента: агент не может полагаться на stdout JSON.
- `severity: major` — неверные результаты (падение вместо данных), обход системы обязателен.

## Предложение по исправлению

В `src/todoc/__main__.py` или в начале `cli.py` добавить переконфигурацию stdout на UTF-8:

```python
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="surrogateescape")
else:
    # Python < 3.7 fallback
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="surrogateescape")
```

Альтернатива — в `envelope.py:emit` использовать `sys.stdout.buffer.write(text.encode("utf-8"))` для JSON и аналогично для human modes. Это надёжнее, так как не зависит от глобального состояния stdout.

Проверка: после фикса все три команды из «Шаги воспроизведения» должны отдавать корректный JSON/table без ошибок.

## Заметки

- Пересекается с [[bug-no-runtime-contract-for-windows-wsl-harness]] (runtime-контракт Windows/WSL) и [[bug-doctor-environment-checks-hardcoded-pass]] (doctor не проверяет кодировку stdout).
- Связан с [[bug-cli-not-reachable-from-harness]] (CLI недоступен из харнесса без venv/entrypoint) — фикс кодировки нужен для работы entrypoint.
- Не затрагивает `--out` (файл пишется в UTF-8 корректно, см. `envelope.py:40-41`).
- Поиск перед созданием: `--type bug_report --query unicode` → [[bug-config-location-unicode-escape]] (unicode-escape в location), `--query stdout` → [[bug-id-resolve-output-contracts]], [[bug-doctor-environment-checks-hardcoded-pass]], [[bug-no-runtime-contract-for-windows-wsl-harness]], `--query charmap` → 0.

## Закрытие

- 2026-12-05, аудит-проверка: **симптом не воспроизводится**, статус `fixed`.
  `cli.main()` вызывает `_configure_utf8_stdio()` (`src/todoc/cli.py:6671,6690`),
  которая делает `reconfigure(encoding="utf-8", errors="replace")` для stdout/stderr.
  Прогон с принудительным cp1251:
  `PYTHONIOENCODING=cp1251 .venv/bin/python -m todoc docs list … --fields id,title`
  → `exit=0`, корректный JSON с кириллицей. Указанных в репорте строк
  `envelope.py:43/60` как мест падения уже нет. Фикс пришёл коммитом `bdd4562`
  (2026-11-29), после даты репорта. Закрыто на `1a2d5bc`.
