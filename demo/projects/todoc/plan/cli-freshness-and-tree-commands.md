---
id: "doc:projects/todoc/plan/cli-freshness-and-tree-commands.md"
title: "План: tree-команды и «свежесть выдачи» (без индекса / без кэша)"
doc_type: plan
lang: ru
status: active
status_basis: "Принят к реализации B1 (панель); B2 (CLI) — решение владельца"
tags: [plan, cli, tree, freshness, cache, panel]
created: 2026-12-07
updated: 2026-12-09
---

# План: tree-команды и «свежесть выдачи» (без индекса / без кэша)

Статус: принят к реализации B1 (панель); B2 (CLI) — решение владельца.
Связанные баги: [[bug-docs-tree-error-result-shape-items-empty]] (форма result на error-пути), [[bug-skills-tree-counts-not-filtered]] (counts skills
tree), [[bug-docs-tree-dir-type-unknown-intermediate-folders]] (dir_type unknown), [[bug-fields-vocabulary-list-vs-read]] (словари полей list vs read).

## 0. Контекст


Вопрос владельца: `docs tree` + `skills tree` — не дублируют ли они друг
друга, зачем две; и идея — «атрибут: без индекса, без кэша — к выдаче всего».

Разбор (2026-12-07, прогонами и по исходникам):

- Команды работают на **двух корпусах**: `docs tree` — производная индекса
  (`_tree_items` → `ctx.read_index(sections=('folders',))`), `skills tree` —
  live-скан vault (`build_skills_tree`, «P1: без индекса»). SKILL.md при этом
  и индексируются (`doc_type: agent_skill`, `rule_source: rule:fm-agent-skill`).
- Live-слой скилов — **осознанное дважды подтверждённое решение**: P1
  конституции («файлы — истина, индексы — производные и удаляемые») + README
  skill-manager («every call walks the vault live, there is no persistent
  skills index»). Скилы нужны агенту до и вокруг индекса (свежий клон,
  протухший digest); live-семантика (секции, mute `!`, проектные слои с
  shadowed_by) в индекс-документе не выражается.
- Дубля нет: пересечение только в семантике mute/disable — общий механизм.

## 1. Критерии успеха


- [x] B1 смержен и верифицирован на живом сервере (miss/hit/bypassed).
- [x] План зафиксирован в датасете (этот документ).
- [ ] B2 — решение владельца (принять/отклонить; при принятии — фазы в §11).
- [ ] Документация cli.md по [[bug-docs-tree-dir-type-unknown-intermediate-folders]], [[bug-fields-vocabulary-list-vs-read]] (задача A, владелец).

## 2. Вне скоупа

- Live-скан docs-команд «без индекса» — осознанно не делаем: дублирует `todoc sync`; свежесть
  индекса держат digest, `stale` и сравнение mtime (см. задачу B, слой 2).
- B2 (флаг `--fresh` в CLI) — до решения владельца.

## 3. Глобальные ограничения

- P1 конституции: файлы — истина, индексы и кэши — производные и удаляемые.
- Слой скилов остаётся live (README skill-manager: постоянного индекса скилов нет).

## 4. Архитектура и файловая карта

- `docs tree` — `_tree_items` → `ctx.read_index(sections=('folders',))` (индекс).
- `skills tree` — `build_skills_tree` (live-скан vault).
- Панель: `CliBridge::run()` / `cacheStatus()`, `Controller::run()`, preview-сервер (Map-кэш по
  digest и argv), клиентский `api.get(..., { fresh: true })`.

## 5. Задачи

### Задача A: разобраться с нюансами команд


Часть уже зафиксирована баг-репортами; остаток — за владельцем:

- [x] Формы result/counts/marker задокументированы как баги ([[bug-docs-tree-error-result-shape-items-empty]], [[bug-skills-tree-counts-not-filtered]], [[bug-docs-tree-dir-type-unknown-intermediate-folders]],
  131 — с доказательствами и предложениями).
- [x] Правило вывода dir_type найдено в индексе: `rule_source` у каждой записи
  (папка — правила по пути/`.config.json`; документ — по frontmatter,
  `rule:fm-agent-skill` → dir_type `harness`). [[bug-docs-tree-dir-type-unknown-intermediate-folders]] дополнен инстансами.
- [ ] Владелец: описать словарь `fm-*`-правил → dir_type и маркер `unknown` в
  `docs/state/cli.md` (предложения в [[bug-docs-tree-dir-type-unknown-intermediate-folders]], [[bug-fields-vocabulary-list-vs-read]]).
- [ ] Владелец: семантика counts skills tree — документировать или добавить
  `counts.matched` ([[bug-skills-tree-counts-not-filtered]]).

### Задача B: «свежесть выдачи» — атрибут без индекса/без кэша


#### Слои свежести (термины)

1. **Live-скан** — по файлам, без индекса: уже есть у `skills *` (P1).
2. **Индекс** — у docs-команд; «без индекса» = live-скан корпуса —
   **осознанно не делаем** (дублирует `todoc sync`; свежесть индекса
   гарантируется контрактом digest + `stale` + сравнение mtime).
3. **Кэш панели** — CliBridge Cache по (root, digest, argv) — вот его можно
   и нужно уметь обходить.

#### B1 — реализовано (панель)

- [x] `CliBridge::run()`: каждый конверт несёт `panel.cache` =
  `off | bypassed | miss | hit`; `cacheStatus()` для нестандартных ответов.
- [x] GET-маршруты панели принимают `?fresh=1` (и `fresh=true`) — кэш чтений
  обходится на этот запрос (`Controller::run()`-обёртка, `cache => false`);
  `/api/meta` отдаёт `cache` в result.
- [x] Preview-сервер — зеркало: Map-кэш по (digest, argv) с капом 200,
  те же статусы `panel.cache`, `?fresh=1`, `meta.cache`.
- [x] Клиент: `api.get(route, params, { fresh: true })`; диагностик-вью
  запрашивает validate/stale всегда свежими (`fresh: true`).
- [x] Тесты: php-кейс статусов (off/miss/hit/bypassed + cacheStatus),
  php-кейс fresh контроллера, статический гейт 79/0; прогон на живом сервере.

#### B2 — предложение владельцу (CLI, не реализовано)

- Глобальный флаг `--fresh` на группу команд: в `meta` конверта добавить
  `source: "live" | "index"` (skills-команды всегда `live`, docs — `index`)
  и `fresh: true` при явном запросе; кэши (будущие) при этом запрещены.
- Честное ограничение: `--fresh` **не** превращает docs-команды в live-скан —
  это отдельная большая функция (и она дублирует sync). «Свежесть» корпуса
  остаётся за digest/stale; `--fresh` — про прозрачность и запрет кэшей.
- DoD B2: флаг на всех командах, `meta.source` в гейтах справочника,
  тест на `meta.source=live` у skills tree.

## 6. Definition of Done

- B1: статусы `panel.cache` (off/miss/hit/bypassed) и `?fresh=1` покрыты тестами и проверены на
  живом сервере — выполнено.
- B2: см. «DoD B2» в задаче B — после решения владельца.

## 7. Риски и митигации

- Ожидание, что `--fresh` даёт live-скан docs-команд → в B2 явно записано честное ограничение
  (флаг — про прозрачность источника и запрет кэшей).

## 8. Прогресс и отклонения

- 2026-12-07: B1 реализован в панели; задача A записана баг-репортами [[bug-docs-tree-error-result-shape-items-empty]], [[bug-skills-tree-counts-not-filtered]], [[bug-docs-tree-dir-type-unknown-intermediate-folders]], [[bug-fields-vocabulary-list-vs-read]].
- 2026-12-09: при слиянии с веткой приёма `docs/` документ получил front matter и разделы шаблона
  `plan` (содержание не менялось), иначе он не проходил проверку папки `plan/`.
