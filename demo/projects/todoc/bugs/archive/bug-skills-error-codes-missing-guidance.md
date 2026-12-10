---
id: "doc:projects/todoc/bugs/archive/bug-skills-error-codes-missing-guidance.md"
title: "коды ошибок skills.* и attach.exists не описаны в guidance-каталоге — агент получает подсказку «Проверьте синтаксис»"
doc_type: bug_report
lang: ru
created: 2026-11-30
updated: 2026-12-09
status: fixed
severity: minor
agent_impact: friction
tokens_extra_est: 600
tags: [bug, skills, guidance, i18n, cli]
related: ["[[projects/skill-manager/archive/plan/skill-manager]]", "[[bug-usage-errors-without-guidance]]"]
legacy_id: "BUG-080"
---

# коды ошибок skills.* и attach.exists не описаны в guidance-каталоге — агент получает подсказку «Проверьте синтаксис»

| Поле | Значение |
|---|---|
| Bug ID | bug-skills-error-codes-missing-guidance |
| Компонент | cli / guidance |
| Обнаружено | 2026-11-29 — аудит плана `plan/skill-manager.md` против CLI-архитектуры |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux |

## Сводка

Ни один из 10 кодов, которые испускают команды `skills tree/read/attach/import`
(`skills.not_found`, `skills.path_exists`, `skills.unsupported_source`,
`skills.missing_front_matter`, `skills.bad_name`, `skills.name_mismatch`,
`skills.empty_description`, `skills.long_description`, `skills.duplicate_name`,
`attach.exists`), не имеет записи в `src/todoc/data/guidance/ru.json`. Резолвер
молча подставляет запись `usage.error`, и агент на ошибке «скил не найден»
получает нерелевантный совет «Проверьте синтаксис в справке команды.».

## Шаги воспроизведения

1. `tools/todoc skills read --root demo --path nope` — выход 1.
2. Посмотреть поле `guidance` ответа.

## Ожидаемое поведение

Правило P15 (AGENTS.md, правило 7): в Python зашиваются только коды ситуаций,
а подсказки и ссылки на скилы/документы хранятся в i18n-каталоге и покрываются
контрактными тестами. Для каждого кода, который испускает команда, в каталоге
должна быть своя запись с подсказкой по сути ошибки.

## Фактическое поведение

- `guidance.items[0].hint` = «Проверьте синтаксис в справке команды.» (текст `usage.error`), `skills` и `docs` пусты.
- Контрактного теста «каждый испускаемый код есть в каталоге» нет, поэтому пропуск не ловится.

## Доказательства

```
$ tools/todoc skills read --root demo --path nope
diagnostics[0].code = skills.not_found
guidance = {'profile': 'ru', 'mode': 'on_error', 'items': [{'code': 'skills.not_found',
  'hint': 'Проверьте синтаксис в справке команды.', 'skills': [], 'docs': []}]}
```

- `src/todoc/output/guidance.py:24`: `guidance = catalog.get(code, catalog["usage.error"])` — тихий fallback.
- `grep -rhoE '"skills\.[a-z_]+"' src/todoc --include=*.py | sort -u` даёт 9 кодов `skills.*`, плюс `attach.exists` в `cli.py` (`skills attach`); `grep -c 'skills\.' src/todoc/data/guidance/ru.json` по ключам — 0.

## Воздействие

Агент, получивший `skills.not_found`, перечитывает справку команды (бесполезно),
затем вызывает `skills tree`, чтобы понять, что путь неверный: 1–2 лишних вызова
и ~600 токенов на эпизод. Обходимо, функциональность не нарушена — severity minor.

## Предложение по исправлению

Добавить 10 записей в `src/todoc/data/guidance/ru.json` (формат объекта
`hint/skills/docs`; ссылка на скил `docs/todoc-docs` не подходит, в `docs`
указать `doc:state-skills-vault` — `demo/state/17-skills-and-vault.md`) и unit-тест, который перечисляет коды
`skills.*`/`attach.*` из исходников и проверяет, что каждый есть в каталоге.
Запланировано: `plan/skill-manager.md`, Задача 2.

## Заметки

- Поиск перед созданием (2026-11-29): `docs search --type bug_report --query "guidance каталог skills"` и `--query "skills cli.py вынос логики application"` — совпадений по компоненту и причине нет; [[bug-usage-errors-without-guidance]] (usage-ошибки без guidance) закрыт и касался отсутствия поля, а не пропуска кодов в каталоге.
- fixed 2026-11-29, коммит `fix(guidance): catalog entries for skills.* and attach.exists (bug-skills-error-codes-missing-guidance)` (skill-manager, Задача 2): 10 записей `hint/skills/docs` с `docs: [doc:state-skills-vault]` в `src/todoc/data/guidance/ru.json`; тест `tests/unit/test_guidance_skills_codes.py` перечисляет коды `skills.*`/`attach.*` из исходников (10 шт.). Проба `bug_acceptance.py --only bug-skills-error-codes-missing-guidance` → `fixed` (`skills read --path <нет>` отдаёт свой hint). Эталон `tests/cli/golden/skills/tree_lost_source.json` обновлён: изменился только guidance (запасной hint → hint `skills.missing_front_matter`).
