---
id: doc:projects/todoc/bugs/archive/bug-prompts-teach-deprecated-options.md
title: "бланки типов и скилы учат устаревшим опциям --type и --if-plan-hash"
doc_type: bug_report
lang: ru
created: 2026-12-09
updated: 2026-12-09
legacy_id: "BUG-135"
severity: "docs"
agent_impact: ["friction"]
component: "docs"
found: "2026-12-09"
status: fixed
tags: ["bugs", "bug-report", "deprecated-options", "prompts", "docs-intake"]
---

# бланки типов и скилы учат устаревшим опциям --type и --if-plan-hash

> Один документ = один баг. Пиши для исполнителя без контекста сессии: каждый шаг
> с точной командой, каждое утверждение с доказательством. Статус, критичность
> и класс влияния на агента живут во front matter и меняются там же (репорт
> не удаляется никогда):
>
> - `status: open | triaged | in_progress | fixed | wontfix | duplicate`
>   (закрытый репорт переносится в `bugs/archive/`; `fixed` по пробе — автоматически,
>   `tools/bug_acceptance.py --close-fixed --apply`)
> - `severity: critical | major | minor | docs`
> - `agent_impact: none | friction | token_overrun` — можно списком.
>   `friction` = баг потребовал повторных вызовов CLI / обходного пути и
>   доставил агенту неудобство; `token_overrun` = перерасход токенов против
>   прямого взаимодействия с файлами без CLI. Оба — «баг» по определению
>   этого типа: система должна быть дешевле прямого доступа, а не дороже.
> - `tokens_extra_est: <число>` — опционально, приблизительный перерасход
>   в токенах за один эпизод (для последующего анализа экономики).

| Поле | Значение |
|---|---|
| Bug ID | bug-prompts-teach-deprecated-options |
| Компонент | docs (бланки реестра `demo/.todoc/`, скилы `core/harness/`, README, HOME) |
| Обнаружено | 2026-12-09 — приём `docs/` (флоу `doc-intake-one`), узел `route`: `todoc types prompt idea --op create` выдал команду с `--type` и `--dir` |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

Бланки создания типов (`types prompt <тип> --op create`), скилы ядра и вводные страницы демо
показывают команды с устаревшими опциями: `--type` вместо `--doc-type` / `--entity-type`,
`--if-plan-hash` и `--expected-hash` вместо `--if-hash`. Команды работают, но каждый вызов
печатает `DeprecationWarning`, а агент, следуя бланку, закрепляет форму, которую
[adr-deprecated-synonyms](../../adr/adr-deprecated-synonyms.md) обещает снять.

## Шаги воспроизведения

1. `todoc --root demo types prompt idea --op create` → в тексте `todoc docs new --apply --root KB --type idea …`.
2. `todoc --root demo docs new --help` → `--type TEXT  Deprecated: use --doc-type. (DEPRECATED)`.
3. `grep -rlE -- "--type [a-z_<]" demo/.todoc demo/projects/core/harness` → 121 файл (до исправления).

## Ожидаемое поведение

Учебные тексты показывают канонические опции из справки команды (`--help`) — так требует
[adr-deprecated-synonyms](../../adr/adr-deprecated-synonyms.md): синоним живёт ради старых скриптов, новых
вызовов с ним быть не должно.

## Фактическое поведение

- 173 строки в 133 файлах: бланки `prompts/*.md` всех типов документов и записей, `SKILL.md`
  ядра и скилов `doc-*` / `process/*`, `README.md` и `HOME.md` проекта `todoc`,
  `references/agent-contract.md`, `references/how-to-read-this-demo.md`.
- Ещё три места — `--if-plan-hash` (`skill/SKILL.md`, `bmad-architecture-spine` worked example) и
  `--expected-hash` (`README.md`). Попутно `--max-depth` заменён на `--depth` в `README.md` и
  `todoc-docs/references/query-cheatsheet.md` — это равноправный алиас без предупреждения
  ([adr-deprecated-synonyms](../../adr/adr-deprecated-synonyms.md)), замена только ради единообразия.

## Доказательства

```
$ todoc --root demo records list --help | grep -- --type
  --type TEXT   Deprecated: use --entity-type. (DEPRECATED)
$ todoc --root demo relations graph --help | grep -- --type
  --type TEXT   Deprecated: use --entity-type. (DEPRECATED)
```

## Воздействие

Каждый агент, создающий документ по бланку, получает предупреждение в выводе (лишние ~60
токенов на вызов) и учится устаревшей форме; после снятия синонимов бланки сломались бы
разом. Severity `docs`: поведение CLI верное, ошибочны только тексты.

## Предложение по исправлению

Исправлено в той же ветке: строки переписаны сценарием, который для каждой команды берёт
каноническую опцию из её `--help` (`Deprecated: use --doc-type` / `--entity-type`), остальные
места — вручную. Проверка: `grep -rnE -- "--type [a-z_<]" demo/.todoc demo/projects/core/harness`
→ пусто. Второй проход (2026-12-09) нашёл пропущенное: корневые `SKILL.md` (тело расходилось с
копией в демо — падал `tests/unit/test_agent_entry_consistency.py`) и `README.md`, пакетный бланк
`src/todoc/data/queue/prompts/create.md` и его копию в реестре демо, `src/todoc/data/agent-skill/todoc/SKILL.md`.
Чтобы не повторилось — тест `tests/unit/test_teaching_texts_use_canonical_options.py` и проба
`probe_bug_135` в `tools/bug_acceptance.py` (бланки реестра, скилы ядра, `src/todoc/data`,
`SKILL.md`, `AGENTS.md`, `README.md`; разрешён только `trace clear --if-plan-hash`).

Попутно исправлен тест `tests/unit/test_published_examples.py`: он искал слово «deprecated» во
всём выводе команды, и данные (имя файла [[adr-deprecated-synonyms]]) давали ложное падение; теперь проверяется
только `stderr`, куда пишется `DeprecationWarning`.

## Заметки

- Не правились: конституция (`constitution/constitution.md` §примеры — нормативный документ,
  правка через владельца; там же `relations graph --type performed_by` теперь значит тип
  записи, а не тип связи), история (баг-репорты, архив, исследования, журнал приёма).
- Исключение — `trace clear`: у команды только `--if-plan-hash` ([bug-cas-token-differs-docs-status-tags-set](../bug-cas-token-differs-docs-status-tags-set.md)).
- 2026-12-09 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-prompts-teach-deprecated-options) → `fixed` (deprecated spellings in teaching texts: 0 []); перенесён в `bugs/archive/` (`--close-fixed --apply`).
