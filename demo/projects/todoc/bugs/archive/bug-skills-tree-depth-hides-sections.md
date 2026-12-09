---
id: "doc:projects/todoc/bugs/archive/bug-skills-tree-depth-hides-sections.md"
title: "skills tree --depth прячет скилы вместо сворачивания разделов — depth 1 пуст, разделы без прямых скилов пропадают, счётчики неполные; каскадной выдачи нет"
doc_type: bug_report
lang: ru
created: 2026-11-30
updated: 2026-12-09
status: fixed
severity: major
agent_impact: [friction, token_overrun]
tokens_extra_est: 9000
tags: [bug, skills, skills-tree, progressive-disclosure, cli]
related: ["[[projects/skill-manager/archive/plan/skill-manager]]", "[[plan-skills-vault]]", "[[bug-skills-tree-section-count-own-only]]", "[[doc:skills-engine-idea]]"]
legacy_id: "BUG-083"
---

# skills tree --depth прячет скилы вместо сворачивания разделов — depth 1 пуст, разделы без прямых скилов пропадают, счётчики неполные; каскадной выдачи нет

| Поле | Значение |
|---|---|
| Bug ID | bug-skills-tree-depth-hides-sections |
| Компонент | cli (`skills tree`) + диспетчер-скил |
| Обнаружено | 2026-11-30 — обсуждение каскадной выдачи скилов для Claude Code (сессия по плану skill-manager) |
| Окружение | todoc 0.1.0, Python 3.11, Linux; датасет `demo` (31 скил, 3 раздела, 1 мьют) |

## Сводка

`skills tree --depth N` фильтрует **скилы** по глубине пути, а дерево строит
только из прошедших фильтр скилов. Поэтому `--depth 1` возвращает пустое
дерево, а при `--depth 2` исчезают разделы без прямых скилов (`coding/`) и
подразделы (`process/superpowers/`), счётчики разделов считаются по видимым
скилам. Тир 0 плана хранилища («разделы + счётчики» = `skills tree --depth 1`)
не работает, и диспетчер не учит каскаду: агент получает весь vault одним
вызовом.

## Шаги воспроизведения

1. `tools/todoc skills tree --root demo --depth 1 --output markdown` → только шапка
   `skills/  (31 skills, 3 sections, 1 muted)`, ни одного раздела; в JSON
   `data.result.root.children == []`.
2. `tools/todoc skills tree --root demo --depth 2 --output markdown` → показаны
   `process/ … (7)` и `docs/ … (2)` с описаниями их скилов; раздела `coding/`
   нет, `process/superpowers/` нет, счётчик `process` = 7 (в полном дереве 22).
3. `tools/todoc skills tree --root demo` (как велит диспетчер) → все 31 скил с
   описаниями: 41 400 байт JSON (17 665 байт markdown).

## Ожидаемое поведение

- План хранилища, таблица тиров Hermes ↔ todoc
  ([skills-vault-implementation.md](../../archive/plan/skills-vault-implementation.md)):
  «0 | `skills_categories()` — разделы + счётчики | `skills tree --depth 1`».
- [[bug-skills-tree-section-count-own-only]] (fixed): счётчик раздела каскадный — свои скилы плюс все скилы
  подразделов; узел с непустым поддеревом печатается.
- Идея [skills-engine](../../archive/ideas/skills-engine.md): дерево работает как
  меню-оглавление разделов и подразделов (progressive disclosure L1).

Ожидается: глубина **сворачивает** папки — узел за границей глубины
печатается свёрнутым (название, описание из `.config.json`, полный счётчик),
скилы печатаются только до границы; счётчики всегда по всему срезу.

## Фактическое поведение

1. `--depth 1` → пустое дерево (скилов на глубине 1 нет, папки строятся только
   из префиксов показанных скилов).
2. `--depth 2` → раздел без прямых скилов исчезает целиком; подразделы не
   показываются даже свёрнутыми.
3. Счётчик раздела при `--depth` — только по видимым скилам (повтор [[bug-skills-tree-section-count-own-only]] в
   режиме глубины).
4. Диспетчер `src/todoc/data/agent-skill/todoc/SKILL.md` (копия
   `.kilo/skills/todoc/SKILL.md`), шаг 1: `todoc skills tree --root …` — без
   `--depth`/`--within`, каскад не описан.
5. Побочно (не часть фикса, отдельное решение): JSON содержит скилы дважды —
   `data.skills` и `data.root.children`; markdown печатает дерево и ту же
   таблицу.

## Доказательства

- `src/todoc/cli.py:572` — `shown = [skill for skill in shown if within_depth(skill.path, scope, max_depth)]`:
  глубина применяется к скилам до построения дерева.
- `src/todoc/cli.py:664-665` — комментарий рендера: «узлы строятся только из
  префиксов показанных секций — отсечка не нужна».
- `src/todoc/cli.py:672-674` — каскадный счётчик [[bug-skills-tree-section-count-own-only]] считается по `sections`,
  собранным из `shown`, а не из всего vault.
- `tests/cli/test_cli_skills_tree.py:126-134` и `:63` — тесты глубины проверяют
  только отрицание («скил не напечатан»), поэтому ошибка прошла.

Размеры вывода на `demo` (JSON / markdown, байт):

```
tree                              41400 / 17665
tree --depth 1                      971 /   248   (пусто)
tree --depth 2                    14009 /  6854   (нет coding/, superpowers/)
tree --within process/superpowers 18697 /  8342
tree --query debug                 3246 /  1157
```

## Воздействие

Агент не может выбрать скил каскадом «раздел → подраздел → скил»: либо
получает весь vault (≈ 10 тыс. токенов JSON на 31 скил, растёт линейно), либо
пустой/неполный ответ и повторные вызовы. Ожидаемый тир 0 — около 400 байт,
тир 1 (один раздел) — 3–8 КБ: перерасход ≈ 5–10× на каждый выбор скила уже на
демо и неограниченный на больших vault. Из-за этого диспетчер проигрывает
нативному листингу скилов Claude Code (описания 31 скила ≈ 5,2 тыс. символов).
`severity: major` — неверный результат команды и обход системы (агент читает
весь vault).

## Предложение по исправлению

Запланировано: [план skill-manager](../../../skill-manager/archive/plan/skill-manager.md), Задача 0
(ревизия 3), до характеризационных эталонов Задачи 1.

1. Счётчики и узлы строятся по всему срезу `--within` (после мьюта и `--query`),
   глубина ограничивает только печать: узел на границе — свёрнутый
   (`collapsed: true`, `count`), скилы глубже границы не печатаются.
2. `next_actions` для свёрнутых узлов — `skills tree --within <раздел> --depth 1`.
3. Диспетчер: «очевидны ключевые слова → `--query`; иначе `--depth 1` →
   `--within <раздел> --depth 1` → `skills read`».
4. Тесты: `--depth 1` показывает все разделы верхнего уровня с полными
   счётчиками; `--depth 2` показывает раздел без прямых скилов.

## Заметки

- Поиск дублей перед созданием (2026-11-30): `docs search --query "skills tree depth глубина"` —
  [[bug-skills-tree-section-count-own-only]] (fixed, счётчики без `--depth`), [[bug-skills-tree-crash-on-root-skill-md]], [[bug-skills-tree-crash-root-skill-md]] (падение на корневом
  SKILL.md), [[bug-skills-handlers-not-extracted-from-cli]] (вынос логики) — не дубли.
- Дубль данных в JSON/markdown (п. 5 фактического поведения) — смена формы
  ответа; вынесено в открытые решения плана skill-manager.
- **2026-12-06 (полный аудит CLI): рецидив тира 0.** `skills tree --depth 1`
  по-прежнему отдаёт пустое дерево: `returned: 0, items: 0` при
  `counts: {skills: 39, sections: 3, muted: 1}`; `--depth 2` → 11, `--depth 3` → 38
  returned. Сценарий «разделы + счётчики одним вызовом» из сводки не работает.
  Зафиксировано в ходе аудита всех 130 команд; статус `fixed` не менял —
  решение о повторном открытии за владельцем.
- 2026-11-30: исправлено Задачей 0 [плана skill-manager](../../../skill-manager/archive/plan/skill-manager.md)
  (исполнение по указанию пользователя «делай дальше по плану»). `skills tree`:
  срез отделён от глубины, папки получают каскадный `count` и `collapsed`,
  свёрнутые разделы печатаются с `▸`, `next_actions` — «Развернуть раздел»
  (`skills tree --within <раздел> --depth 1`); диспетчер учит каскаду. Демо:
  `--depth 1` — 3 раздела (22/2/6), 0 скилов; `--depth 2` — `coding/` со
  свёрнутыми `env/ git/ review/`, `process/superpowers/ (15) ▸`. Проверки:
  полный pytest — 2370 passed, покрытие 100 % branch. Тест:
  `tests/cli/test_cli_skills_tree.py::test_tree_depth_collapses_sections`.
  Commit: `3d846cd` (`fix(skills): tree --depth collapses sections, cascade dispatcher (bug-skills-tree-depth-hides-sections)`).
  Дубль данных в ответе (п. 5) не входил в исправление — решение 5 ревизии 4 плана.
