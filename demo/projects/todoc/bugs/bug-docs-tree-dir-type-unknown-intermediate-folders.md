---
id: "doc:projects/todoc/bugs/bug-docs-tree-dir-type-unknown-intermediate-folders.md"
title: "docs tree --dir-type — промежуточная папка без собственного типа получает dir_type \"unknown\" внутри отфильтрованного дерева (тип родителя не наследуется)"
doc_type: bug_report
lang: ru
created: 2026-12-07
updated: 2026-12-09
status: open
severity: docs
agent_impact: friction
tokens_extra_est: 300
tags: [bugs, bug-report, docs-tree, dir-type, folders]
legacy_id: "BUG-130"
---

# docs tree --dir-type — промежуточная папка без собственного типа получает dir_type "unknown" внутри отфильтрованного дерева (тип родителя не наследуется)

| Поле | Значение |
|---|---|
| Bug ID | bug-docs-tree-dir-type-unknown-intermediate-folders |
| Компонент | docs |
| Обнаружено | 2026-12-07 — живая проверка `docs tree --dir-type` по вопросу «группировка файлов по типам папок» |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

В дереве, отфильтрованном по `--dir-type flows`, вложенная папка без
собственного объявления типа показывается с `dir_type: "unknown"`
(`projects/todoc/flows/agent`), при этом её дочерние документы наследуют
родительский тип (`dir_type: flows`). Семантика «папки остаются над
совпавшими элементами» задокументирована для `--tag` (help docs tree), но
лейбл `unknown` в отфильтрованном дереве читается как «тип не определён
совсем», хотя контекст однозначен — папка-контейнер внутри типизированного
родителя. Среди 30 объявленных dir_type (`types list --kind dir_type`)
значения `unknown` нет — маркер синтетический, нигде не описан. Категория:
неочевидный маркер / косметика агрегации.

## Шаги воспроизведения

1. `todoc docs tree --project todoc --dir-type "flows" --depth 3 --limit 40 --root demo --output json`
   → узел `folder:projects/todoc/flows/agent`:
   `{kind: "folder", dir_type: "unknown", ...}`,
   его дети `doc:projects/todoc/flows/agent/brainstorm.md` и остальные —
   `dir_type: "flows"`.
2. `todoc types list --kind dir_type --root demo --output json` → 30 типов,
   значения `unknown` нет.

## Ожидаемое поведение

Один из вариантов: (а) промежуточная папка наследует dir_type родителя в
отображении (`flows`); (б) маркер переименован в нейтральный и
задокументирован (`untyped` / `inherit`), с явной строкой в справочнике docs
tree: «папка без собственного объявления типа показывается как untyped и
остаётся контейнером над совпавшими детьми» (аналог документированной
семантики `--tag`).

## Фактическое поведение

- `dir_type: "unknown"` на промежуточной папке; тип родителя не наследуется.
- Документация семантики маркера отсутствует.

## Доказательства

```
$ todoc docs tree --project todoc --dir-type "flows" --depth 3 --limit 40
folder:projects/todoc/flows            [flows]
  folder:projects/todoc/flows/agent    [unknown]   ← без .config.json
    doc:.../agent/brainstorm.md        [flows]
```

### Дополнительные инстансы (вторая проверка, тот же день)

**Инстанс 2 — карточки скилов** (`projects/core/harness/skill`, parent
`dir_type: "skill"` — тип объявлен, дети-подпапки нет):

```
projects/core/harness/skill            [skill]
  projects/core/harness/skill/doc-flow-capture     [unknown]
  projects/core/harness/skill/doc-release-notes    [unknown]
  projects/core/harness/skill/doc-spec-write       [unknown]
```

**Инстанс 3 — расхождение вывода папка vs документ в одном поддереве.**
Секция `harness/skills/docs/` имеет `.config.json` (только
`{title, description, order}` — dir_type не объявлен) → папка честно
`unknown`, но документ SKILL.md внутри неё несёт `dir_type: "harness"`:

```
projects/core/harness/skills/docs          dir_type='unknown'
  .../docs/jira-fetch                      dir_type='unknown'
    .../jira-fetch/SKILL.md                dir_type='harness'   ← документ типизирован
  .../docs/todoc-docs                      dir_type='unknown'
    .../todoc-docs/references              dir_type='references' ← тип на глубине 3
    .../todoc-docs/SKILL.md                dir_type='harness'
```

Правило вывода dir_type для документов (откуда `harness` при всей-unknown
цепочке папок) нигде не описано и не совпадает с выводом для папок:
дерево показывает тип документа «из ниоткуда» над неизвестной папкой.

## Воздействие

- Подсчёт/фильтрация по узлам дерева с условием `dir_type != "unknown"`
  пропускает легитимные контейнеры; отображение в консоли/панели выглядит
  как дефект данных, а не маркер. ~300 токенов на разбор; риск ошибочного
  «починить .config.json» там, где наследование — норм.
- severity docs: поведение согласованное и безобидное для навигации
  (папки-контейнеры остаются над детьми — как у --tag), проблема в
  неописанном маркере.

## Предложение по исправлению

1. Минимально: описать маркер в справочнике docs tree (и в help: «folders
   without own type are shown as unknown»).
2. Чище: переименовать в `untyped` (или наследовать родительский тип в
   отображении с флагом `dir_type_inherited: true`) — проверить потребителей
   (панель, GT-сценарии, тесты).

## Заметки

- Контейнерная семантика «folders stay above a match» уже документирована
  для `--tag` (help docs tree); расширить её формулировку на `--dir-type`
  и маркер промежуточных папок.
- Вторая проверка добавила инстансы 2–3 (см. Доказательства): паттерн не
  единичный — подпапки карточек `harness/skill/doc-*` и расхождение
  папка/документ в vault скилов. Валидация `--dir-type` при этом честна
  (usage.unknown_value, exit 2, с окном и без — проверено дважды).
- Смежные: [[bug-docs-tree-error-result-shape-items-empty]] (формы result docs tree), [[bug-docs-tree-view-fallback-info-only]] (fallback --view),
  [[bug-unknown-search-filter-silent-empty]] (тихие пустые фильтры — здесь фильтрация честная), [[bug-fields-vocabulary-list-vs-read]]
  (словари полей docs list vs docs read).
- Проверка после фикса: справочник/help описывает маркер и правило вывода
  dir_type для документов; тест на узел промежуточной папки и на
  папка/документ-расхождение в отфильтрованном дереве.
