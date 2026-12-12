---
id: doc:projects/todoc/bugs/bug-agents-md-bug-rule-teaches-numbers.md
title: "Правило 3 AGENTS.md и agent-contract учат номерам BUG-NNN после перехода на слаги и не знают правила «сначала баг-репорты»"
doc_type: bug_report
lang: ru
created: 2026-12-12
updated: 2026-12-12
status: triaged
severity: docs
agent_impact: [friction, token_overrun]
component: docs
found: "2026-12-12"
tokens_extra_est: 1500
tags: [bugs, bug-report, agents-md, process, bug-lifecycle, slug-ids]
---

# Правило 3 AGENTS.md и agent-contract учат номерам BUG-NNN после перехода на слаги и не знают правила «сначала баг-репорты»

| Поле | Значение |
|---|---|
| Bug ID | bug-agents-md-bug-rule-teaches-numbers |
| Компонент | docs: `AGENTS.md` правило 3, `demo/projects/todoc/references/agent-contract.md` («Баг-репорты: поиск перед записью») |
| Обнаружено | 2026-12-12 — разведка к плану [[process-registry-and-audit]]: вопрос владельца «этот процесс описан?» про цикл «аудит → баг-репорты → исправление» |
| Окружение | todoc 0.1.0, ветка `arena/cb2cea85-todoc` на `1537571` |

## Сводка

Главный документ агента описывает жизненный цикл бага по правилам до перехода на слаги
(решение владельца 2026-12-09: id = `bug-<слаг>`, номеров нет). Правило 3 `AGENTS.md`
велит создавать репорт с заголовком `"BUG-NNN: суть"` и «продолжать номер NNN по папке
`bugs/`»; `agent-contract.md` велит «сослаться на `BUG-NNN`». Правило владельца
«сначала баг-репорты, исправления — отдельной командой» (2026-12-10) не записано ни в одном
документе процесса — только в заметках отдельных репортов.

## Шаги воспроизведения

1. `grep -n "BUG-NNN\|Номер NNN" AGENTS.md` → строки 129, 138, 143.
2. `grep -n "BUG-NNN" demo/projects/todoc/references/agent-contract.md` → строка 164.
3. `grep -rln "сначала баг-репорт" AGENTS.md demo/projects/todoc/references demo/projects/todoc/user demo/projects/core` → пусто.

## Ожидаемое поведение

Правило 3 и контракт учат текущему процессу: файл `bugs/bug-<слаг>.md`, заголовок без номера,
ссылки по слагу (`[[bug-<слаг>]]`); старый номер ищется по `legacy_id`. Правило «сначала
баг-репорты» записано там же, где весь цикл бага (поиск дубля → репорт с пробой →
решение владельца → исправление по команде → автозакрытие).

## Фактическое поведение

- `AGENTS.md:129`: `--title "BUG-NNN: суть"`; `:143`: «Номер NNN продолжай по папке `bugs/`».
- `agent-contract.md:164`: «сослаться на `BUG-NNN`».
- Тест `test_no_numbered_mentions` отклоняет литеральные номера в данных, а агент, следуя
  `AGENTS.md`, их пишет — отказ и переделка.

## Доказательства

```
$ grep -n "BUG-NNN\|Номер NNN" AGENTS.md
129:   todoc docs new ... --doc-type bug_report --title "BUG-NNN: суть" --dir bugs
138:   на `BUG-NNN`, не создавай; канон: ...
143:   списком; при перерасходе — `tokens_extra_est`) — во front matter. Номер NNN
```

Проба `probe_agents_md_bug_rule` в `tools/bug_acceptance.py`: `open`.

## Воздействие

Каждый новый агент заводит репорт по неверному образцу: номер в заголовке, поиск «следующего
номера» по `bugs/` и `bugs/archive/` (лишний `docs list --scope all`), отказ проверки и правка —
2–4 лишних вызова на репорт. Без записанного правила «сначала репорты» агент чинит молча и
теряет след дефекта.

## Предложение по исправлению

1. `AGENTS.md` правило 3 и `agent-contract.md`: заголовок без номера, путь `bugs/bug-<слаг>.md`,
   ссылка `[[bug-<слаг>]]`, старый номер — по `legacy_id`.
2. Записать правило «сначала баг-репорты, исправления — отдельной командой владельца» в
   правило 3 и в процесс `process:bug-lifecycle` (план [[process-registry-and-audit]], волна 1).
3. Проба `probe_agents_md_bug_rule` → `fixed`.

## Заметки

- Поиск перед созданием (2026-12-12): `docs search --doc-type bug_report --scope all --query "BUG-NNN AGENTS"` —
  ближайший архивный bug-parallel-branches-collide-bug-numbers (сам переход на слаги), не этот дефект.
- Исправление — по команде владельца (правило «сначала баг-репорты»); в плане — задача 2.
