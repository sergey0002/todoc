---
id: "doc:projects/todoc/bugs/bug-incomplete-command-call-returns-descriptor.md"
title: "неполный вызов команды отдаёт дескриптор параметров с ok:true и exit 0 вместо usage-ошибки"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-09
status: open
severity: major
agent_impact: friction
tags: [bugs, bug-report, cli, usage, exit-codes]
legacy_id: "BUG-108"
---

# неполный вызов команды отдаёт дескриптор параметров с ok:true и exit 0 вместо usage-ошибки

| Поле | Значение |
|---|---|
| Bug ID | bug-incomplete-command-call-returns-descriptor |
| Компонент | cli |
| Обнаружено | 2026-12-06 — полный аудит CLI 130 команд (сессия разметки), пропуск обязательных аргументов |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

Любая команда, вызванная без обязательного аргумента/опции, перехватывает
`click.MissingParameter` и возвращает справочник своих параметров как
**успешный** ответ: конверт с `ok: true`, пустым `diagnostics`, кодом выхода 0
и лишь `data.executed: false` как признаком того, что команда не выполнилась.

## Шаги воспроизведения

1. `todoc diff --root demo` → exit 0, `ok: true`, `data.result.parameters` (дескриптор), `data.executed: false`.
2. `todoc blame --root demo` → exit 0, тот же дескриптор.
3. `todoc change show --root demo` → exit 0, тот же дескриптор.
4. `todoc docs read --root demo` → exit 0, тот же дескриптор.
5. Для контраста: `todoc nosuchcmd` → exit 2, `ok: false`, `diagnostics[0].code == "usage.error"`.

## Ожидаемое поведение

Согласно контракту (`demo/references/agent-contract.md` → «Что агент может считать
стабильным»: «Коды выхода: 0 успех, … 2 использование») пропуск обязательного
параметра — usage-ошибка: ожидается `ok: false`, exit 2, диагностика
`usage.*`. Полезный дескриптор параметров при этом можно сохранить — но в
`data` ошибочного ответа, а не как успешный результат.

## Фактическое поведение

`ok: true` и exit 0 на вызове, который ничего не выполнил. Агент (или скрипт),
различающий успех по коду выхода или по `ok`, принимает неполный вызов за
успешный и строит следующие шаги на несуществующем результате; единственный
признак неудачи — `data.executed: false`, о котором контракт не упоминает.

## Доказательства

```
$ tools/todoc diff --root demo; echo exit=$?
exit=0
$ tools/todoc diff --root demo | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['ok'], d['data']['result'].get('executed'), bool(d['data']['result'].get('parameters')))"
True False True
$ tools/todoc blame --root demo >/dev/null; echo exit=$?
0
$ tools/todoc change show --root demo >/dev/null; echo exit=$?
0
$ tools/todoc docs read --root demo >/dev/null; echo exit=$?
0
```

Код: `src/todoc/output/capabilities.py:281-294` — `UnifiedCommand.parse_args`
ловит `click.MissingParameter`, собирает `Envelope.result(...)` (то есть
`ok: true`), дописывает `response.data["executed"] = False` и завершается
`ctx.exit()` (код 0 по умолчанию).

Тесты, закрепляющие текущее поведение: `tests/cli/test_cli_contract.py:61,85`,
`tests/cli/test_cli_trace.py:43`, `tests/cli/test_unified_failures.py:255,471`.

## Воздействие

Агентные харнессы: каждый пропуск обязательного аргумента выглядит успехом.
В ходе этого аудита сам агент трижды отмечал «FAIL exit=0» только потому, что
сравнивал `ok` с ожиданием; скрипт, который этого не делает, пойдёт дальше с
дескриптором вместо данных. Цена эпизода: 1 лишний вызов на обнаружение +
разбор нестандартного ответа (порядка сотен токенов на команду). Обходного
пути нет — форма ответа зашита в общий базовый класс.

## Предложение по исправлению

В `UnifiedCommand.parse_args` отдавать `ok: false`, код выхода
`EXIT_USAGE` (2) и диагностику `usage.missing_parameter` с тем же блоком
`parameters` в `data` (сам механизм самодокументации сохранить — он полезен,
см. также [[bug-usage-errors-without-guidance]] о guidance в usage-ошибках). Обновить
контрактные тесты `test_cli_contract.py` и пункт «Коды выхода» в
`demo/references/agent-contract.md` одним изменением.

## Заметки

Связанные: [[bug-missing-root-exit-code]] (та же группа контракта кодов выхода: `usage.missing_root`
давал 3 вместо 2, fixed), [[bug-usage-errors-without-guidance]] (usage-ошибки без guidance, fixed),
[[bug-contract-tests-missing-nested-leaves]] (контрактные тесты вложенных листьев). Поведение закреплено тестами,
то есть осознанное решение — решение о сохранении `ok:true`/exit 0 за
владельцем репозитория; репорт не закрывать без явного вердикта.
- 2026-12-07: тот же класс подтверждён на `show`: вызов `todoc show <ROOT> <REV>` без `--path` отдаёт дескриптор команды (parameters/summary) с ok:true, exit 0 — вместо ошибки «укажите --path» или содержимого. С корректным `--path <файл> <REV` возвращается контент (sha256 контента совпадает с after-хэшем журнала — проверено GT).
