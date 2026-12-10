---
id: "doc:projects/todoc/bugs/bug-skills-tree-counts-not-filtered.md"
title: "skills tree — counts это статистика хранилища, а не выборки: не реагируют на --query и расходятся с выдачей (skills 39 vs 38 в выдаче без --all; sections 3 vs section_meta 4)"
doc_type: bug_report
lang: ru
created: 2026-12-07
updated: 2026-12-09
status: open
severity: docs
agent_impact: friction
tokens_extra_est: 600
tags: [bugs, bug-report, skills-tree, counts, live-scan]
legacy_id: "BUG-129"
---

# skills tree — counts это статистика хранилища, а не выборки: не реагируют на --query и расходятся с выдачей (skills 39 vs 38 в выдаче без --all; sections 3 vs section_meta 4)

| Поле | Значение |
|---|---|
| Bug ID | bug-skills-tree-counts-not-filtered |
| Компонент | skills |
| Обнаружено | 2026-12-07 — живая проверка поиска скилов (`skills tree --query`) по вопросу «поиск скилов с группировкой деревом» |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

`skills tree` отдаёт `counts {skills, sections, muted}` вместе с выдачей, но
числа — статистика всего хранилища, а не выборки: они постоянны при любом
`--query` (в том числе при нуле совпадений), `counts.skills` включает
мьютнутый скил, которого нет в выдаче без `--all` (39 против 38), и
`counts.sections = 3` расходится с длиной `section_meta` (4 — мьютнутый
раздел присутствует в meta, но не в счёте). Агент, читающий `counts` как
«сколько найдено», получает три разных неверных числа в одном вызове.
Категория: неочевидная семантика агрегатов.

## Шаги воспроизведения

1. `todoc skills tree --root demo --output json`
   → `counts: {skills: 39, sections: 3, muted: 1}`,
   skills в выдаче: 38 (один мьютнут, `--all` его раскрывает),
   `section_meta`: 4 раздела.
2. `todoc skills tree --query "планирование" --root demo --output json`
   → skills в выдаче: 6, `counts` те же `{39, 3, 1}`; `section_meta`
   сузилась до 2 (meta фильтруется, counts — нет).
3. `todoc skills tree --query "зззнесуществует" --root demo --output json`
   → skills в выдаче: 0, `section_meta`: 0, `counts` всё ещё `{39, 3, 1}`.
4. `todoc skills tree --all --root demo --output json` → выдача 39 =
   `counts.skills` (расхождение skills исчезает только с `--all`).

## Ожидаемое поведение

Семантика `counts` задокументирована (help/справочник: «counts — статистика
хранилища, выдачу фильтрует --query») и/или числа согласованы: добавить
`counts.matched` (размер выборки после --query/--all), считать `skills` по
видимой выдаче или указать включение мьютнутых; `counts.sections` согласовать
с `section_meta` (либо оба включают мьютнутые, либо оба нет).

## Фактическое поведение

- `counts` игнорируют `--query` при любом исходе (0 совпадений — те же числа).
- Тройное расхождение в одном вызове: counts.skills (39) ≠ len(skills) (38/6/0),
  counts.sections (3) ≠ len(section_meta) (4/2/0).

## Доказательства

```
$ todoc skills tree --root demo
counts={skills:39, sections:3, muted:1} | выдача: 38 | section_meta: 4
$ todoc skills tree --query "планирование"
выдача: 6 | counts={39, 3, 1} | section_meta: 2
$ todoc skills tree --query "зззнесуществует"
выдача: 0 | counts={39, 3, 1} | section_meta: 0
$ todoc skills tree --all
выдача: 39 (= counts.skills)
```

## Воздействие

- Верное чтение выборки требует разбора массива skills; counts провоцируют
  вывод «скилов 39» при 38 доступных (или 6 найденных по запросу). ~600
  токенов перерасхода на эпизод; риск неверного решения о наполнении хранилища.
- severity docs: механика live-scan и фильтрации честная (выдача и
  section_meta фильтруются корректно); проблема в семантике агрегатов и её
  отсутствии в документации.

## Предложение по исправлению

1. Минимально: задокументировать counts как статистику хранилища в help
   `skills tree` и справочнике `docs/state/cli.md`.
2. Чище: добавить `counts.matched` (выборка после --query/--all) и
   согласовать counts.sections с section_meta; использовать counts.matched
   в бейджах UI (панель строит бейджи из counts — сейчас ей нужно считать
   выдачу самой).

## Заметки

- `section_meta` ведёт себя как ожидается от «результата» (сужается с
  запросом) — непоследовательны именно counts.
- Смежные: [[bug-types-list-default-limit-truncates]] (дефолтный лимит types list — родственная тема
  «агрегаты/капы неочевидны»), [[bug-docs-tree-view-fallback-info-only]], [[bug-docs-tree-error-result-shape-items-empty]] (уровни сигналов в конверте).
- Проверка после фикса: help/справочник описывают counts; согласованы
  counts.sections ↔ section_meta и counts.skills ↔ выдача/--all; в demo
  бейджи панели берут число из counts.matched (если появится).
