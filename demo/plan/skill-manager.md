---
id: doc:plan/skill-manager.md
title: "План: скил-менеджер (общий модуль управления скилами)"
doc_type: plan
lang: ru
created: 2026-11-29
updated: 2026-11-29
related: ["[[plan-skills-vault]]", "[[context-marking-and-session-mining]]", "[[folder-config]]", "[[agent-flow-queue]]", "[[multi-project-workspace]]"]
---

# План: скил-менеджер (общий модуль управления скилами) — план реализации

> **Исполнителю (агенту):** план самодостаточен — читай его, а не историю сессии.
> Работай по задачам сверху вниз; шаги отмечаются чекбоксами (`- [ ]`) в том же
> коммите, который делает шаг. Начинай всегда с первого неотмеченного.

**Цель:** Вынести всю логику управления скилами (установка, дерево, роутер,
чтение, attach, placement/dedup, оглавление) в **один самодостаточный модуль
`skill-manager`**, который является **общей недублируемой зависимостью** todoc и
системы session-mining, и может быть использован по отдельности и вместе.

**Спека:** `ideas/context-marking-and-session-mining.md` §11.7 (древовидное
оглавление + роутер), §11.8 (установка скил-а из repo), §11.9 (вынос модуля,
single source of truth), §12 (семья из трёх репозиториев и план разделения).
Логика заимствована по механике из todoc (`skills tree/read/attach/import`).

**Стек:** Python; pip-пакет (версионированный); файловая система + Markdown
(SKILL.md, оглавления); CLI (Click-style, как todoc).

## 1. Критерии успеха

- `skill-manager` — импортируемый пакет; CLI-оболочка (`skill-manager …`) работает
  standalone, без todoc и без session-mining.
- Полный набор команд покрывает скил-механику: `install`, `tree`, `router`,
  `read`, `attach`, `place`, `index`, `validate`.
- todoc и session-mining зависят от **одной** версии skill-manager; правка в
  module-repo → одна версия → обе стороны получают (single source of truth).
- При установке скил-а из repo через `install` пересобирается оглавление
  (роутер включает скил); `preview` не пишет без ревью.
- Deterministic: tree/router/index генерируются без ИИ; суждение о placement
  (неоднозначный раздел) — у агента, не в CLI.
- Скилл `install-skill` (в session-mining) использует skill-manager как
  dependency; todoc-скил-команды — тонкие обёртки над ним.

## 2. Вне скоупа

- **Не** знание-подстилка todoc: `docs`, search/выборка, особые правила, типы
  директорий, `validate --all`, `sync`, `flow`, `relations`, bug-report, `trace` —
  это **только todoc**, не skill-manager.
- **Не** анализ сессий: маркеры, детекторы тупиков, success-miner, драйверы
  сессий — это **только session-mining**.
- **Не** новые типы скилов или дообучение моделей — только скил-механика.
- **Не** замена платформенных каталогов скилов (`.claude/skills/`, …) — `attach`
  лишь экспортирует в них.

## 3. Глобальные ограничения

- Пакет **версионирован** (semver); consumers задают version range.
- **Без ИИ в core**: install/tree/router/read/place/index — детерминированные;
  суждение (раздел, сегментация) — у агента, только по evidence.
- **Не дублируется**: ровно одна копия логики в module-repo; потребители не
  копируют в себя (этап B §11.9). Этап A — vendor'им в session-mining на старте.
- Именование: скил-имя каноническое, lower-snake_case; оглавление derived,
  пересобирается.
- Платформа: файлы (SKILL.md + оглавления) + CLI; без обязательного датасета.
- Импортированные скилы — неподозренные до проверки: review-first (`preview`),
  gated-admit (§11.8).

## 4. Архитектура и файловая карта

Модуль — чистая библиотека + CLI-оболочка. Файловый каркас module-repo:

```
skill-manager/
├─ skill_manager/
│   ├─ __init__.py           # публичный API
│   ├─ install.py            # install/import произвольного скил-а из repo/path
│   ├─ tree.py               # древовидное оглавление + router-дескрипции
│   ├─ read.py               # bounded / progressive disclosure (грузить ветку)
│   ├─ attach.py             # экспорт в каталоги скилов платформы
│   ├─ place.py              # placement: определение раздела + дедуп
│   ├─ index.py              # derived-оглавление: пересборка
│   ├─ validate.py           # формат SKILL.md, согласованность index, маркеры
│   └─ cli.py                # CLI-оболочка: install/tree/router/read/attach/place/index
├─ tests/
└─ pyproject.toml            # версионированный пакет
```

**Границы:** скил-механика → здесь; знание-подстилка → todoc; анализ →
session-mining (§12.3). Стык — dependency (library) и CLI, без общего кода.

## 5. Задачи

### Задача 1: каркас пакета и публичный API

**Файлы:**
- Create: `skill_manager/__init__.py`, `skill_manager/cli.py`, `pyproject.toml`
- Test: `tests/test_smoke.py`

**Интерфейсы:**
- Consumes: —
- Produces: `skill_manager` импортируемый; CLI `skill-manager --help`.

- [ ] **Шаг 1:** написать падающий тест `import skill_manager; skill_manager.__version__`
- [ ] **Шаг 2:** убедиться, что тест падает (`ModuleNotFoundError`)
- [ ] **Шаг 3:** собрать `skill_manager/__init__.py` с `__version__` и
  `pyproject.toml` (name, version, entry-point console script)
- [ ] **Шаг 4:** убедиться, что тест проходит; `skill-manager --help` выводит
  список команд
- [ ] **Шаг 5:** коммит

### Задача 2: `install` — установка произвольного скил-а из repo/path

**Файлы:**
- Create: `skill_manager/install.py`, `tests/test_install.py`

**Интерфейсы:**
- Consumes: `install(src, into, *, preview, update)`
- Produces: скил-папка в `into`; запись в оглавление (задача 6).

- [ ] **Шаг 1:** падающий тест: копирует `**/SKILL.md` из `src` в `into`,
  `preview` не пишет
- [ ] **Шаг 2:** убедиться, что тест падает
- [ ] **Шаг 3:** реализовать `install(src, into, *, preview=False, update=False)`:
  `--src` (папка-скил / репо-пакет), `--into <раздел>`, `--preview`,
  `--update` (patch, не перезапись, M3)
- [ ] **Шаг 4:** тесты проходят; preview не пишет, apply пишет
- [ ] **Шаг 5:** коммит

### Задача 3: `tree` + `router` — древовидное оглавление и дескрипции

**Файлы:**
- Create: `skill_manager/tree.py`, `tests/test_tree_router.py`

**Интерфейсы:**
- Consumes: структура `skills/<раздел>/…/SKILL.md`
- Produces: `tree()` — очерк (описания); `router(parent)` — дескрипции детей
  (не тела).

- [ ] **Шаг 1:** падающий тест: `tree()` отдаёт описания, `router(parent)` —
  дескрипции детей без тел
- [ ] **Шаг 2:** убедиться, что тест падает
- [ ] **Шаг 3:** реализовать `tree()` (вершина) + `router(parent)` (дочерние
  дескрипции: описание + trigger); вложенность — любая
- [ ] **Шаг 4:** тесты проходят; тело скил-а не в описаниях
- [ ] **Шаг 5:** коммит

### Задача 4: `read` — bounded / progressive disclosure

**Файлы:**
- Create: `skill_manager/read.py`, `tests/test_read.py`

**Интерфейсы:**
- Consumes: `router` (задача 3)
- Produces: `read(path, *, budget)` — только нужную ветку.

- [ ] **Шаг 1:** падающий тест: `read()` грузит тело одного скил-а в budget
- [ ] **Шаг 2:** убедиться, что тест падает
- [ ] **Шаг 3:** реализовать `read(path, *, budget)`: description → body →
  references; остальное — не грузится
- [ ] **Шаг 4:** тесты проходят; контекст содержит только нужную ветку
- [ ] **Шаг 5:** коммит

### Задача 5: `attach` — экспорт в каталоги скилов платформы

**Файлы:**
- Create: `skill_manager/attach.py`, `tests/test_attach.py`

**Интерфейсы:**
- Consumes: скил-папка
- Produces: `attach(skill, to)` — копия в `--to` (.claude/skills/ и т.п.),
  подстановка `{ROOT}`.

- [ ] **Шаг 1:** падающий тест: `attach()` копирует скил в платформенный каталог
- [ ] **Шаг 2:** убедиться, что тест падает
- [ ] **Шаг 3:** реализовать `attach(skill, to, *, force=False)`
- [ ] **Шаг 4:** тесты проходят
- [ ] **Шаг 5:** коммит

### Задача 6: `place` + `index` — placement/dedup и derived-оглавление

**Файлы:**
- Create: `skill_manager/place.py`, `skill_manager/index.py`,
  `tests/test_place_index.py`

**Интерфейсы:**
- Consumes: tree, install
- Produces: `place(skill) -> разддел`; `reindex()` — пересборка оглавления
  (без ИИ).

- [ ] **Шаг 1:** падающий тест: `reindex()` пересобирает оглавление при
  добавлении скил-а
- [ ] **Шаг 2:** убедиться, что тест падает
- [ ] **Шаг 3:** реализовать `place(skill)`: детерминированно по trigger/tags;
  `reindex()` — derived-оглавление, детерминированно
- [ ] **Шаг 4:** тесты проходят; оглавление включает новый скил
- [ ] **Шаг 5:** коммит

### Задача 7: `validate` + CLI-оболочка, полный набор команд

**Файлы:**
- Create: `skill_manager/validate.py`; Modify: `skill_manager/cli.py`

**Интерфейсы:**
- Consumes: все предыдущие
- Produces: CLI: `install/tree/router/read/attach/place/index/validate`.

- [ ] **Шаг 1:** падающий тест: `validate()` проверяет формат SKILL.md +
  согласованность index
- [ ] **Шаг 2:** убедиться, что тест падает
- [ ] **Шаг 3:** реализовать `validate()`; завести все команды в `cli.py`
- [ ] **Шаг 4:** тесты проходят; `skill-manager …` end-to-end
- [ ] **Шаг 5:** коммит

### Задача 8: потребители — todoc (thin-wrapper) и session-mining (dependency)

**Файлы:**
- Modify: todoc skills-команды → обёртки над skill-manager;
- Create: в session-mining `skills install` + скил `install-skill` (§11.8).

**Интерфейсы:**
- Consumes: skill_manager API
- Produces: todoc и session-mining зависят от одной версии.

- [ ] **Шаг 1:** падающий тест: todoc-скил-команда использует skill-manager
- [ ] **Шаг 2:** убедиться, что тест падает
- [ ] **Шаг 3:** перевести todoc skills-команды в thin-wrapper; подключить
  session-mining как dependency
- [ ] **Шаг 4:** тесты проходят; одна копия логики
- [ ] **Шаг 5:** коммит

## 6. Definition of Done

- Все команды CLI покрыты тестами; suite проходит в CI.
- `skill-manager` — версионированный pip-пакет, импортируемый и в CLI.
- todoc и session-mining используют одну версию (dependency); логика не
  дублируется.
- Оглавление пересобирается детерминированно при добавлении/удалении скил.
- Импорт скил-а из repo: `preview` без ревью не пишет; импортированный скил —
  неподозренный до проверки.
- Документация: README + API + policy разделения (§12.3) в module-repo.

## 7. Риски и митигации

| Риск (В/С/Н × В/С/Н) | Митигация | Владелец |
|---|---|---|
| Злонамеренный скил при импорте из repo (В×В) | review-first (`preview`), gated-admit, импортированный — неподозренный до проверки | skill-manager |
| Пере-детерминизация placement (С×С) | placement deterministic по trigger/tags; неоднозначный — agent-суждение, не CLI | skill-manager |
| Связь через shared-dependency смягчает «чёрный box» (§10.3) (С×С) | два этапа: A vendor'им (автономия), B общая зависимость (explicit decision) | архитекторы |
| Разрыв версий между потребителями (С×С) | version range + bump policy; CONTRACT фиксирует policy | skill-manager |
| Потеря evidence/доказательности при update (С×С) | `--update` = patch (M3), не перезапись с нуля | skill-manager |

## 8. Прогресс и отклонения

- Resume-безопасно: новая сессии начинает с первого неотмеченного чекбокса.
- Отклонения фиксируются здесь: что не собралось, какой тест оказался неверным,
  какой подход выбран вместо планового и почему. Шаги задним числом не
  переписывать.

## Связанные планы

- **`skills-vault-implementation.md`** (`doc:plan-skills-vault`, done) — **todoc-сторонний**
  план хранилища-движка скилов. Это **источник логики** для skill-manager:
  skill-manager выносит скил-механику из него в общий модуль (single source of
  truth, §11.9). Связь: skill-manager = вынос логики skills-vault в shared-dependency.
- **`folder-config-implementation.md`** — конфиг папок, дерево с описаниями,
  suggest-скоринг — связан с skills-vault (`related: [[plan-skills-vault]]`).
- **`agent-flow-queue-implementation.md`** — привязки к флоу, скил и CLI.
- **`multi-project-workspace.md`** — мульти-проектное пространство, параллельный
  скоуп CLI — соответствует модели трёх репозиториев (§12).
- **`action-logging-implementation.md`** — лог действий/вызовов CLI — связь с
  драйверами сессий (§3 идеи).

**Идея-спека:** `ideas/context-marking-and-session-mining.md` §11.7–11.9, §12.
