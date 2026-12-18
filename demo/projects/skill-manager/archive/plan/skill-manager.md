---
id: "doc:projects/skill-manager/archive/plan/skill-manager.md"
title: "План: скил-менеджер (общий модуль управления скилами)"
doc_type: plan
lang: ru
status: done
status_basis: "Подтверждено пользователем до введения поля status_basis (2026-12-03); основание — в истории PR и сессий"
tags: [plan, skills, skill-manager, architecture, refactoring]
created: 2026-11-29
updated: 2026-12-17
related: ["[[plan-skills-vault]]", "[[context-marking-and-session-mining]]", "[[doc:folder-config-idea]]", "[[agent-flow-queue]]", "[[projects/todoc/archive/ideas/multi-project-workspace]]", "[[bug-skills-error-codes-missing-guidance]]", "[[bug-skills-handlers-not-extracted-from-cli]]", "[[bug-skill-manager-plan-stale-vs-cli-architecture]]", "[[bug-skills-tree-depth-hides-sections]]", "[[projects/todoc/ideas/toggleable-rules]]", "[[skill-management-validation-testing-landscape]]"]
---

# План: скил-менеджер (общий модуль управления скилами) — план реализации

> **Исполнителю (агенту):** план самодостаточен — читай его, а не историю сессии.
> Работай по задачам сверху вниз; шаги отмечаются чекбоксами (`- [ ]`) в том же
> коммите, который делает шаг. Начинай всегда с первого неотмеченного.

> **Ревизия 2 (2026-11-29).** План сверен с CLI-архитектурой после рефакторинга
> (Этапы 1–17, `docs/refactoring-cli/final-report.md` в корне репозитория).
> Редакция 1 не исполнялась (0 из 41 шага), поэтому задачи переписаны целиком.
> Что изменилось и почему — раздел 8; дефекты, найденные аудитом, — [[bug-skills-error-codes-missing-guidance]],
> [[bug-skills-handlers-not-extracted-from-cli]], [[bug-skill-manager-plan-stale-vs-cli-architecture]].

> **Ревизия 3 (2026-11-30).** Добавлена Задача 0 — каскадная выдача
> `skills tree` ([[bug-skills-tree-depth-hides-sections]]) **до** эталонов Задачи 1, иначе эталоны заморозили
> бы дефект. Задача 8: `--update` переведён на трёхстороннее сравнение с
> lock-файлом (прежний вариант молча затирал локальные правки). Добавлена
> фаза D — эскиз развития после 0.1.0: режимы монтирования в харнесы
> (Claude Code, OpenCode/Kilo), роли и наборы скилов, правила, включение и
> выключение, версии и варианты, слой оценки (evals) без собственного
> раннера. Переоценка приоритетов, рисков и открытые решения — раздел 8,
> «Ревизия 3».

> **Ревизия 4 (2026-11-30).** Приняты решения пользователя по шести открытым
> вопросам ревизии 3. Главное: пакет живёт **в этом репозитории** —
> `packages/skill-manager/` — и с первого коммита устроен так, чтобы его
> можно было выделить в отдельный репозиторий без правок кода (§4.5,
> инварианты I1–I9 и локальная проверка `tools/check_isolated.py`). Встроенный парсер пакета
> читает многострочный YAML (только автономный режим); `.skill-manager/`
> исключает сам сканер пакета, а не ignore todoc; правила — формат и
> генерация в skill-manager. Из ресёрча
> [конкурентов](../../.research/skill-management-validation-testing-landscape.md)
> в 0.1.0 добавлены строгие проверки спецификации, команда `check` и рендер
> блока скилов для AGENTS.md; в фазу D — четыре состояния видимости,
> экспорт тестов в форматы раннеров и Задача 19 (внешние сканеры и линт
> качества). Подробно — раздел 8, «Ревизия 4».

**Цель:** вынести скил-механику todoc (скан и валидацию vault, дерево и роутер,
bounded-чтение, установку диспетчера, импорт скилов) в самодостаточный
версионированный пакет `skill-manager` и перевести на него команды
`todoc skills …` без изменения CLI-контракта.

**Спека:** [идея §11.7–11.9, §12](../../../session-mining/ideas/context-marking-and-session-mining/context-marking-and-session-mining.md)
(дерево + роутер, установка скила, вынос модуля, семья из трёх репозиториев).
Источник логики — `src/todoc/application/skills.py` и `src/todoc/cli.py:529–935`
(`skills tree/read/attach/import`), план
[skills-vault-implementation.md](../../../todoc/archive/plan/skills-vault-implementation.md). Архитектура —
[state/02-cli-architecture.md](../../../todoc/state/02-cli-architecture.md),
`docs/refactoring-cli/README.md` (корень репозитория).

**Стек:** Python ≥ 3.11 (проверяется локально на 3.11 и 3.12, если обе есть в системе); setuptools ≥ 77; Click ≥ 8.1 (только
CLI-оболочка пакета); pytest, coverage (100 % branch), mypy --strict. Runtime
без сети.

**Фазы (порядок обязателен):**

| Фаза | Где | Задачи | Результат |
|---|---|---|---|
| A. Шов в todoc | этот репозиторий | 0–3 | Каскадная выдача `skills tree` исправлена ([[bug-skills-tree-depth-hides-sections]]); контракт `skills *` заморожен тестами; логика вынесена из `cli.py` в `application/skills.py`; guidance для кодов `skills.*` |
| B. Пакет | этот репозиторий, `packages/skill-manager/` (выделяемый, §4.5) | 4–11 | Пакет 0.1.0: API + standalone CLI, паритет с todoc на эталонах фазы A; копия каталога пакета проходит гейты вне репозитория |
| C. Миграция todoc | этот репозиторий | 12–13 | todoc зависит от пакета по имени дистрибутива; `application/skills.py` — адаптер; одна копия логики |
| D. Развитие (эскиз) | `packages/skill-manager/`; генераторы — в пакете | 14–19 | Монтирование в харнесы, роли, правила, профили включения, версии и варианты, слой evals. Детализируется отдельной ревизией после 0.1.0 |

Фаза B начинается после A: эталоны A — мерило паритета. Фаза C — после
тега `skill-manager-v0.1.0`; публикация в PyPI обязательна до первого
релиза todoc, который содержит Задачу 12. Задача 0 — первая по порядку: это единственный шаг фазы A,
который сразу меняет поведение для агента. Фаза D начинается после C и
не блокирует релиз 0.1.0.

## 1. Критерии успеха

- CLI-контракт todoc не меняется: 69 листовых команд и 13 групп, опции и aliases
  `skills tree/read/attach/import`, envelope v2, коды выхода 0–6, коды
  диагностик. Характеризационные тесты Задачи 1 проходят после Задач 3 и 12
  **без перегенерации эталонов**. Единственное намеренное изменение
  поведения — исправление [[bug-skills-tree-depth-hides-sections]] в Задаче 0 (смысл существующей опции
  `--depth`, новых опций нет); эталоны снимаются после него.
- Каскад работает (Задача 0): `skills tree --depth 1` на `demo` возвращает 3
  раздела верхнего уровня с полными счётчиками (`process` 22, `docs` 2,
  `coding` 6) и без скилов;
  `--depth 2` показывает `coding/` со свёрнутыми `env/ git/ review/`.
- Обработчики `skills_*` в `cli.py` не делают файлового IO и не строят планы:
  в их исходнике нет `scan_skills`, `shutil`, `hashlib`, `rglob`, `file_hash`,
  `atomic_write`, `selection_key`, `read_verified_text` (тест Задачи 3).
- `import skill_manager` работает в venv, где нет todoc; `skill-manager --help`
  перечисляет `tree router read install attach place index validate`.
- Логика скилов существует в одной копии: после Задачи 12 в `src/todoc` нет
  `NAME_RE`, `rglob("SKILL.md")`, `shutil.copytree` (grep-проверка Задачи 12);
  `skill_manager` импортирует только `src/todoc/application/skills.py`.
- `plan_hash` для `skills import` и `skills attach` побайтно прежний на том же
  входе: CAS-клиенты (`--if-hash`) не ломаются.
- Каждый код `skills.*` и `attach.*`, который испускает todoc, имеет собственную
  запись в `src/todoc/data/guidance/ru.json` (закрывает [[bug-skills-error-codes-missing-guidance]]).
- Детерминизм: tree, router, place и index — чистые функции от файлов; `place`
  возвращает ранжированных кандидатов и флаг неоднозначности, а выбор делает
  агент.
- **Выделяемость (§4.5):** копия `packages/skill-manager/` во временном
  каталоге вне репозитория ставится в чистый venv без todoc и проходит
  свои гейты (`packages/skill-manager/tools/check_isolated.py`); тест границ `test_boundary.py`
  зелёный; todoc импортирует только публичный API `skill_manager`.
- Гейты зелёные в обоих проектах (todoc и `packages/skill-manager/`, каждый
  со своим pytest и покрытием): pytest, coverage 100 % branch, mypy
  --strict для `skill_manager`; в todoc ещё `validate --root demo --all` =
  0 диагностик, `tools/linkcheck.py` = 0 broken,
  `tools/render_cli_reference.py --check`.

## 2. Вне скоупа

- **Знание-подстилка todoc** (`docs`, поиск и выборка, особые правила, типы,
  `validate --all`, `sync`, `flow`, `relations`, `trace`) остаётся только в todoc.
- **Анализ сессий** (маркеры, детекторы тупиков, success-miner, драйверы
  сессий) — только session-mining.
- **Интеграция session-mining** (вендоринг на этапе A §11.9 или зависимость на
  этапе B, скил `install-skill`, CONTRACT.md системы) — отдельный план в
  репозитории session-mining. Этот план отдаёт ему пакет 0.1.0 и README с API.
- **Новые опции CLI todoc.** Возможности пакета сверх текущего контракта
  (`router`, `place`, `index`, `install --update`) в `todoc skills …` не
  выставляются: расширение контракта — решение пользователя. Задача 0 новых
  опций не добавляет: она чинит смысл существующей `--depth`.
- **Дубль данных в ответе `skills tree`** (скилы и в `data.skills`, и в
  `data.root.children`; в markdown — дерево и та же таблица): решено убрать,
  но **отдельным решением после Задачи 1** (ревизия 4, решение 5): это смена
  формы ответа и эталонов; в этот план не входит.
- **`todoc.sdk`:** skills-namespace не добавляется; `skills import/attach`
  остаются Tier D (`docs/refactoring-cli/17-python-agent-api-ptc.md`).
- **Модульный реестр** (`application/modules.py`): `build_service` в runtime не
  вызывается (`grep -rn build_service src` находит только определение), поэтому
  регистрация `feature.skills` была бы инертной.
- **Многострочный YAML в todoc** (`description: >`): todoc остаётся на своём
  YAML-lite (`adapters/formats/markdown.py:88`) и передаёт его пакету через
  порт; смена парсера todoc меняет результат `validate` для 5 файлов
  `demo/skill/*/SKILL.md` — отдельное решение. Встроенный парсер пакета
  многострочный YAML читает (ревизия 4, решение 2; Задача 5).
- **Постоянный индекс скилов в todoc:** по P1 скан живой; `render_index` пакета
  рендерит оглавление по запросу и в todoc не подключается.
- Установка из URL/git: `install` принимает только локальный путь, как
  `skills import`; git-источники (`--ref`, `--path`, как у Gemini CLI) —
  кандидат 0.2. Выбор скила за агента и исполнение `scripts/` — нет.
- **Не делаем совсем** (ресёрч, §10): свой реестр и каталог скилов, свой
  раннер агентов для evals, свой сканер безопасности, оценку качества
  LLM-судьёй в ядре пакета.
- **В 0.1.0** нет монтирования скилов vault в платформенные каталоги
  (`.claude/skills/`, …), ролей, правил, профилей включения, вариантов и
  evals: это фаза D (Задачи 14–19), после миграции todoc.

## 3. Глобальные ограничения

Дословно из источников; неявно действуют в каждой задаче.

- **P11:** «один источник бизнес-правил»; CLI-обработчики «остались тонкими
  (разбор аргументов + вызов use-case + вывод)» —
  `docs/refactoring-cli/final-report.md`.
- **Контракт CLI:** «Все 69 команд …, ключи, атрибуты, ответы и exit-codes
  работают так же, как раньше» — `docs/refactoring-cli/README.md`, цель 1.
  Exit-коды: 0 success, 1 operation, 2 usage, 3 validation, 4 access,
  5 conflict, 6 incomplete — `src/todoc/errors.py`.
- **P15:** «В Python-коде зашиваются только коды ситуаций (`code`), а сами
  подсказки и ссылки хранятся в переключаемом `i18n`-каталоге и покрываются
  контрактными тестами CLI» — AGENTS.md, правило 7.
- **P1:** «Файлы — источник истины; индекс и кэш — производные и
  пересобираемые»; «every call walks the vault live — no persistent skills
  index» — `src/todoc/application/skills.py`.
- **P5:** «Deterministic and offline: sorted traversal, sorted output, no
  network» — там же.
- **P7:** ограниченный вывод: `--limit` 1–1000, `truncated`/`next_cursor`,
  бюджет символов в `read` (по умолчанию 4000).
- «The engine never picks a skill and never executes `scripts/`» —
  `src/todoc/application/skills.py`.
- **Стандарт Agent Skills:** `name` соответствует
  `^[a-z0-9]+(-[a-z0-9]+)*$`, ≤ 64 символов, равен имени папки без `!`;
  `description` непустой, ≤ 1024; неизвестные ключи front matter
  игнорируются.
- **Мьют:** «Mute is a naming convention, not deletion»; `!`-сегмент пути
  скрывает скил и потомков без `--all`.
- **Запись:** `--preview` (alias `--dry-run` у import) по умолчанию, `--apply`
  пишет; `--if-hash` сравнивается с `plan_hash`; `--if-plan-hash` —
  deprecated alias; импорт — no-overwrite (`skills.path_exists`).
- **Пути:** границы записи в todoc проходят через `application/policy.py`
  (`resolve_output_within`, `within_root`); symlink в источнике или цели —
  отказ `access.outside_data_root`.
- **Направление зависимостей:** `skill_manager` не импортирует `todoc`
  (проверяется тестом); todoc обращается к пакету только из
  `src/todoc/application/skills.py` и только через публичный API
  (`from skill_manager import …`, без подмодулей).
- **Граница монорепозитория (§4.5):** всё, что нужно пакету, лежит внутри
  `packages/skill-manager/` — без исключений; ни один файл пакета не
  ссылается на пути вне своего каталога.
- **CI в репозитории нет и не добавляется** (решение пользователя,
  2026-11-30): `.github/workflows/` удалён; все гейты — локальные, перед
  коммитом (AGENTS.md, правило 6).
- **Гейты:** «Изменения кода `src/`: полный `pytest` и гейт покрытия 100 %
  … — это проектное правило, падение останавливает коммит» — AGENTS.md, правило 6.
- **Коды диагностик и ошибок пакета совпадают с кодами todoc**
  (`skills.not_found`, `skills.path_exists`, `skills.unsupported_source`,
  `skills.missing_front_matter`, `skills.bad_name`, `skills.name_mismatch`,
  `skills.empty_description`, `skills.long_description`,
  `skills.duplicate_name`, `attach.exists`, `access.outside_data_root`,
  `read.changed`, `file.unreadable`, `usage.invalid_line_range`,
  `write.hash_mismatch`): таблица соответствия не нужна. Коды только пакета
  (в todoc не выставляются): `skills.update_conflict` (Задача 8),
  `skills.index_stale` (Задача 11) и строгие проверки спецификации
  (Задача 5, только `strict=True`): `skills.long_compatibility`,
  `skills.bad_metadata`, `skills.bad_allowed_tools`, `skills.long_body`
  (warning), `skills.missing_reference` (warning). По умолчанию
  (`strict=False`) пакет выдаёт ровно диагностики todoc — паритет
  Задачи 13 не нарушается.

## 4. Архитектура и файловая карта

### 4.1 Текущее состояние (снимок 2026-11-29)

| Что | Где |
|---|---|
| Сканер, `validate_skills` (дубликаты), `effective_name`, `NAME_RE` | `src/todoc/application/skills.py` (177 строк) |
| `skills tree` + `_skills_tree_text` | `src/todoc/cli.py:534–688` |
| `skills read` | `src/todoc/cli.py:691–754` |
| `skills attach` (только пакетный диспетчер `data/agent-skill/todoc`) | `src/todoc/cli.py:757–824` |
| `skills import` | `src/todoc/cli.py:827–933` |
| Слияние в `validate --all` (только vault `skills/`) | `src/todoc/application/validator.py:766` (`_skills_diagnostics`) |
| Мьют в поиске | `src/todoc/application/search.py:181` |
| Метаданные разделов `.config.json` | `src/todoc/application/folder_config.py` (`load_folder_configs`) |
| Write-метаданные | `src/todoc/output/capabilities.py` (`_WRITE_COMMANDS`) |
| Трасса write-команд | `src/todoc/application/action_log.py:244–245` |
| Диспетчер-скил | `src/todoc/data/agent-skill/todoc/SKILL.md` (копия в `.kilo/skills/todoc/`) |
| Тесты | `tests/cli/test_cli_skills_{tree,attach,import}.py`, `tests/unit/test_skills_scan.py`, `test_validator_skills.py`, `test_search_muted.py`; ветки в `test_cli_coverage_gaps.py`, `test_bugfixes.py`, `test_cli_contract.py` |

Хелперы todoc, которые используют обработчики: `parse_markdown` (YAML-lite),
`file_hash`, `read_verified_text`, `atomic_write`, `is_within_root`
(`adapters/filesystem/scanner.py`), `load_ignore_matcher`, `page` и
`selection_key` (`application/paging.py`), `normalize_scope`, `within_depth`,
`folder_tree`, `parse_line_range`, `check_line_start`
(`application/documents.py`).

### 4.2 Целевая архитектура

```
todoc (потребитель)                                  packages/skill-manager/src/ (библиотека, без todoc)
cli.py  skills tree|read|attach|import               skill_manager/
  └─ разбор опций → use-case → Envelope/emit           ├─ __init__.py     публичный API, __version__
application/skills.py — адаптер (единственный         ├─ errors.py       SkillError(message, code, kind)
  импорт skill_manager в todoc):                      ├─ model.py        SkillInfo, SectionMeta, порты
  ├─ DatasetContext → vault_root (policy.py)          ├─ paths.py        within(), reject_symlink()
  ├─ IgnoreMatcher → IgnorePredicate                  ├─ frontmatter.py  YAML-lite (паритет с todoc)
  ├─ load_folder_configs → SectionMeta                ├─ hashing.py      canonical_hash(), file_hash()
  ├─ parse_markdown → FrontMatterParser               ├─ fsio.py         read_verified(), atomic_write()
  ├─ SkillError → TodocError (тот же code)            ├─ scan.py         scan_vault(), check_duplicates()
  └─ plan_hash = selection_key(...) — формула todoc   ├─ tree.py         filter_skills(), vault_counts(),
cli.py: paging, --fields, folder_tree, next_actions   │                  router(), render_tree_text()
application/validator.py::_skills_diagnostics         ├─ read.py         resolve_skill(), read_skill()
  └─ application.skills.vault_diagnostics()           ├─ install.py      plan_install(), apply_install()
data/guidance/ru.json — подсказки skills.*            ├─ attach.py       plan_attach(), apply_attach()
data/agent-skill/todoc — контент диспетчера           ├─ place.py        suggest_sections()
                                                      ├─ index.py        render_index()
                                                      ├─ sections.py     load_section_meta()
                                                      ├─ validate.py     validate_vault(strict=…)
                                                      └─ cli.py          standalone CLI
```

**Правило разделения.** Механика (что такое скил, как его найти, проверить,
прочитать, скопировать) живёт в пакете. Представление и контракт todoc
остаются в todoc: envelope v2, cursor-пагинация, проекции `--fields`,
`next_actions`, guidance, exit-коды, формула `plan_hash`, политика путей
DATA_ROOT, `.todocignore`, диагностики `.config.json`.

### 4.3 Порты пакета (инъекция вместо импорта todoc)

```python
# skill_manager/model.py
FrontMatterParser = Callable[[str], dict[str, Any]]  # исключение → skills.missing_front_matter
IgnorePredicate = Callable[[str], bool]              # аргумент — путь SKILL.md относительно vault (posix)
```

- `scan_vault(..., parse_front_matter=None, ignore=None)`: `None` означает
  встроенный YAML-lite из `frontmatter.py` и «ничего не игнорировать». todoc
  передаёт `lambda text: parse_markdown(text).front_matter` и предикат поверх
  `IgnoreMatcher`, поэтому результат побайтно совпадает с текущим.
- `SectionMeta` todoc строит из `load_folder_configs`, его диагностики
  остаются в todoc. Standalone-режим читает `sections.load_section_meta(vault_root)`:
  подмножество `.config.json` — `title`, `description`, `order`, `aliases`, `tags`.
- Диагностика пакета — `dict` с ключами `code, severity, path, message,
  location, evidence, suggested_fixes`. Адаптер todoc добавляет впереди
  `dataset_id: ""` и `id: ""`, как сейчас делает `_diag` в
  `application/skills.py`.

### 4.4 Файловая карта

**todoc (фазы A и C):**
- Modify: `src/todoc/application/skills.py` — use-cases (A), затем адаптер над пакетом (C).
- Modify: `src/todoc/cli.py:529–935` — тонкие обработчики `skills_*`; `_skills_tree_text` уходит в application (A), затем в пакет (C).
- Modify: `src/todoc/application/validator.py:766–792` — `_skills_diagnostics` через `application.skills.vault_diagnostics`.
- Modify: `src/todoc/data/guidance/ru.json` — 10 записей.
- Modify: `pyproject.toml` — зависимость `skill-manager>=0.1,<0.2` по имени дистрибутива, без path-ссылки (C).
- Modify: `AGENTS.md` — рецепт venv ставит `-e packages/skill-manager` перед `-e '.[dev]'` (C).
- Create: `tests/cli/test_skills_characterization.py`, `tests/cli/golden/skills/*.json`, `tests/unit/test_guidance_skills_codes.py`, `tests/unit/test_skills_usecases.py`, `tests/unit/test_skills_adapter.py`.
- Modify (docs): `docs/state/17-skills-and-vault.md`, `docs/state/02-cli-architecture.md`, `docs/installation.md`; затем `python tools/refresh_demo_state.py` для копий в `demo/state/`.

**skill-manager (фаза B), всё внутри `packages/skill-manager/`:**
`src/skill_manager/` (модули из 4.2, `py.typed`), `tests/` (свои фикстуры),
`pyproject.toml`, `README.md`, `CHANGELOG.md`, `LICENSE` (MIT, копия),
`AGENTS.md` (правила для агентов внутри пакета), `tools/check_isolated.py`
(локальная проверка выделяемости). Файлов вне каталога у пакета нет.

### 4.5 Монорепозиторий и выделение без боли (ревизия 4, решение 1)

Пакет живёт в `packages/skill-manager/` этого репозитория до 0.1.0 и
дальше — пока не наступит триггер выделения. Чтобы выделение было
механическим, с первого коммита действуют инварианты:

| # | Инвариант | Чем проверяется |
|---|---|---|
| I1 | Каталог пакета самодостаточен: свой `pyproject.toml` (src-layout), `README.md`, `CHANGELOG.md`, `LICENSE`, `AGENTS.md`, `tests/` | `tools/check_isolated.py` |
| I2 | Пакет не импортирует `todoc` ни в коде, ни в тестах | `tests/test_smoke.py`, `tests/test_boundary.py` |
| I3 | Ни один файл пакета не ссылается на пути вне каталога: нет `../` за пределы корня пакета, `src/todoc`, `demo/`, `docs/`, `tools/`; ссылки в `*.md` пакета — только внутри каталога | `tests/test_boundary.py`; `tools/linkcheck.py` todoc |
| I4 | Фикстуры — копии внутри `packages/skill-manager/tests/fixtures/`; тесты пакета не читают `tests/` и `demo/` todoc | `test_boundary.py` + `tools/check_isolated.py` |
| I5 | todoc зависит от пакета **по имени** (`skill-manager>=0.1,<0.2`), а не по пути; при разработке пакет ставится `pip install -e packages/skill-manager` | Задача 12, рецепт venv в AGENTS.md |
| I6 | todoc импортирует только публичный API (`from skill_manager import …`) и только в `application/skills.py` | `test_single_copy_of_skill_logic` (Задача 12) |
| I7 | Свои версия, CHANGELOG и теги вида `skill-manager-vX.Y.Z`; коммиты пакета — с префиксом области `(skill-manager)` и не смешиваются с правками todoc | ревью; Задача 11 |
| I8 | Раздельные гейты: pytest todoc собирает только `tests/` (`testpaths`), покрытие todoc — `--source=src/todoc`; пакет меряет своё покрытие и mypy сам; wheel todoc не включает пакет (`packages.find where = ["src"]`) | локальные гейты обоих проектов |
| I9 | Служебные файлы пакета в vault — только в `<vault>/.skill-manager/`; сканер пакета исключает этот каталог жёстко (как todoc — `.todoc`) | тест Задачи 5 |

**Триггер выделения** (любой): session-mining начинает зависеть от пакета;
у пакета появляются свои потребители или темп релизов расходится с todoc;
решение пользователя.

**Рецепт выделения** (без правок кода):
1. `git filter-repo --subdirectory-filter packages/skill-manager` на копии
   репозитория — история пакета сохраняется; теги
   `skill-manager-vX.Y.Z` переименовать в `vX.Y.Z`.
2. В новом репозитории гейты те же, что в `packages/skill-manager/AGENTS.md`;
   переносить нечего — всё уже внутри каталога.
3. В todoc: удалить `packages/skill-manager/`; рецепт venv в AGENTS.md
   ставит пакет из PyPI (или `git+https://…@vX.Y.Z`); `pyproject.toml`
   todoc **не меняется** (I5).
4. Перенести открытые баги пакета из `demo/bugs/` в issues нового
   репозитория со ссылкой назад.
Критерий: после шагов 1–3 гейты обоих репозиториев зелёные без единой
правки в `src/`.

## 5. Задачи

**Фаза A — шов в todoc (этот репозиторий).**

### Задача 0: каскадная выдача `skills tree` — глубина сворачивает разделы (bug-skills-tree-depth-hides-sections)

> Идёт **до** Задачи 1: эталоны снимаются с исправленного поведения. Это
> единственное намеренное изменение поведения в плане; новых опций нет.

**Файлы:**
- Modify: `src/todoc/cli.py:571–688` (`skills_tree`, `_skills_tree_text`) — Задача 3 потом перенесёт этот код в `application/skills.py` вместе с исправлением.
- Modify: `src/todoc/data/agent-skill/todoc/SKILL.md` — процедура каскада; копия `.kilo/skills/todoc/SKILL.md` обновляется через `skills attach --force`.
- Modify: `tests/cli/test_cli_skills_tree.py` — новый тест; тесты `:63`, `:126`, `:183` остаются зелёными без правок.
- Modify: `docs/state/17-skills-and-vault.md` — абзац о каскаде; затем `python3 tools/refresh_demo_state.py`.

**Интерфейсы:**
- Consumes: `within_depth`, `folder_tree`, `normalize_scope` (`application/documents.py`), `page` (`application/paging.py`).
- Produces (форма ответа расширяется аддитивно, существующие ключи не меняются):
  - узел-папка в `data.result.root` получает `count: int` (каскадный, по всему срезу) и `collapsed: bool`;
  - `next_actions` — для каждого свёрнутого узла (в порядке `order`, затем пути; не больше 5)
    `["skills", "tree", "--within", <путь>, "--depth", "1"]` с `purpose` «Развернуть раздел»; затем прежнее действие `skills read`, если есть строки скилов;
  - текстовое дерево: свёрнутый узел печатается как `<имя>/ — <title>: <description> (<count>) ▸`.

**Семантика (вместо `cli.py:572`):**
1. `matched` = скилы среза `--within` после мьюта и `--query` — **без** фильтра глубины.
2. `rows` (страница `--limit/--cursor`) = скилы из `matched`, у которых
   `within_depth(path, scope, max_depth)`; `meta.total` = их число (как раньше).
3. Узлы-папки строятся из **всех** `matched`: папка на относительной глубине
   `d ≤ max_depth` печатается, если в её поддереве есть скил из `matched`;
   `count` = число таких скилов; `collapsed = True`, если в поддереве есть скил,
   не попавший в `rows` по глубине.
4. Счётчики шапки (`counts`) — по всему vault, как сейчас.

- [x] **Шаг 1:** падающий тест:

```python
# tests/cli/test_cli_skills_tree.py
def test_tree_depth_collapses_sections(tmp_path):
    _vault(tmp_path)
    base = ["skills", "tree", "--root", str(tmp_path)]
    env = _json(_run(CliRunner(), base + ["--depth", "1"]))
    top = {n["path"]: n for n in env["data"]["result"]["root"]["children"]}
    assert set(top) == {"coding", "docs"}
    assert (top["coding"]["count"], top["coding"]["collapsed"]) == (2, True)
    assert (top["docs"]["count"], top["docs"]["collapsed"]) == (2, True)
    assert env["data"]["result"]["skills"] == []
    assert ["skills", "tree", "--within", "coding", "--depth", "1"] in [
        a["argv"][-6:] for a in env["next_actions"]]
    text = _run(CliRunner(), base + ["--depth", "2", "--output", "table"]).output
    assert "coding/" in text and "git/" in text and "▸" in text
    assert "jira-fetch" in text and "commit-message" not in text
```

- [x] **Шаг 2:** `env PYTHONPATH=src python3 -m pytest tests/cli/test_cli_skills_tree.py -q -k collapses`
  → `1 failed` (`KeyError: 'coding'` или пустой `children`).
- [x] **Шаг 3:** реализовать семантику 1–4 в `skills_tree` и `_skills_tree_text`;
  `folder_tree` получает свёрнутые папки как строки `{"id": "folder:<p>", "path": <p>, "kind": "folder", "count", "collapsed", **section_meta}`.
- [x] **Шаг 4:** диспетчер, раздел Procedure, шаг 1 заменить на:
  «1. Есть очевидные ключевые слова → `todoc skills tree --root {ROOT} --query <слово>`;
  иначе `todoc skills tree --root {ROOT} --depth 1` (только разделы) →
  `--within <раздел> --depth 1` до уровня скилов». Затем
  `tools/todoc skills attach --to .kilo/skills --root demo --force --apply`.
- [x] **Шаг 5:** проверка на демо:
  `tools/todoc skills tree --root demo --depth 1 --output markdown` → 3 раздела
  (`process` 22, `docs` 2, `coding` 6), ни одного скила, вывод < 1 КБ;
  `--depth 2` показывает `coding/` со свёрнутыми `env/ git/ review/` и `process/superpowers/ (15) ▸`.
- [x] **Шаг 6:** полный pytest + покрытие 100 % (`coverage report --fail-under=100`),
  `tools/render_cli_reference.py --check`; [[bug-skills-tree-depth-hides-sections]] → `status: fixed` с датой и коммитом,
  `todoc sync --root demo demo/bugs/bug-skills-tree-depth-hides-sections.md`;
  коммит `fix(skills): tree --depth collapses sections, cascade dispatcher (bug-skills-tree-depth-hides-sections)`.

### Задача 1: характеризационные тесты контракта `skills *`

**Файлы:**
- Create: `tests/cli/test_skills_characterization.py`
- Create: `tests/cli/golden/skills/*.json` (14 эталонов, генерирует сам тест)

**Интерфейсы:**
- Consumes: `todoc.cli.cli` (код после Задачи 0, без других правок), `todoc.application.paging.selection_key`.
- Produces: эталоны ответов, против которых сверяются Задачи 3 и 12; `normalize(payload, root) -> dict`.

Фикстура `_vault(root)`: `init --apply`, затем 5 скилов из
`tests/cli/test_cli_skills_tree.py::_vault` и
`skills/coding/.config.json` = `{"title": "Кодинг", "description": "Разработка", "order": 1, "aliases": ["programming"]}`.
Источник импорта `_repo(base)`: `src-repo/skills/{alpha,beta}/SKILL.md` и
`src-repo/hooks/x.sh`.

| Эталон | argv после `--root <ROOT>` | exit |
|---|---|---|
| `tree_json` | `skills tree --all --output json` | 0 |
| `tree_table` | `skills tree --within coding --max-depth 2 --output table` | 0 |
| `tree_sections` | `skills tree --depth 1` (каскад Задачи 0: только разделы, `collapsed`, `next_actions`) | 0 |
| `tree_query_alias` | `skills tree --query programming` | 0 |
| `tree_page2` | `skills tree --limit 2`, затем `--cursor <next_cursor>` | 0 |
| `tree_lost_source` | `skills tree` после записи `skills/broken/x/SKILL.md` без front matter | 6 |
| `read_budget` | `skills read --path coding/git/commit-message --budget 20` | 0 |
| `read_range` | `skills read --path skills/coding/git/commit-message/SKILL.md --line-range 1-3` | 0 |
| `read_missing` | `skills read --path nope` | 1 |
| `attach_preview` | `skills attach --to <ROOT>/agent` | 0 |
| `attach_exists` | `skills attach --to <ROOT>/agent --apply`, затем то же повторно | 5 |
| `import_preview` | `skills import --src <ROOT>/src-repo --into process` | 0 |
| `import_apply` | то же с `--apply --if-hash <plan_hash из preview>` | 0 |
| `import_all_exist` | `import_apply` повторно | 5 |

- [x] **Шаг 1:** написать тест-модуль (ядро ниже; 14 тестов вызывают `check()` с argv из таблицы):

```python
# tests/cli/test_skills_characterization.py
import json
import os
from pathlib import Path

from click.testing import CliRunner

from todoc.application.paging import selection_key
from todoc.cli import cli
from todoc.errors import TodocError

GOLDEN = Path(__file__).parent / "golden" / "skills"
UPDATE = os.environ.get("TODOC_UPDATE_GOLDEN") == "1"
VOLATILE = ("plan_hash", "dataset_id", "next_cursor", "hash", "source_hash", "expected_hash")


def normalize(payload, root: Path):
    text = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    text = text.replace(str(root.resolve()), "<ROOT>").replace(str(root), "<ROOT>")

    def scrub(node):
        if isinstance(node, dict):
            return {k: ("<V>" if k in VOLATILE and v else scrub(v)) for k, v in node.items()}
        if isinstance(node, list):
            return [scrub(v) for v in node]
        return node

    return scrub(json.loads(text))


def run(args):
    result = CliRunner().invoke(cli, args)
    code = result.exception.exit_code if isinstance(result.exception, TodocError) else result.exit_code
    out = result.stdout.strip()
    return code, (json.loads(out) if out.startswith("{") else out)


def check(name: str, code: int, payload, root: Path) -> None:
    body = normalize(payload, root) if isinstance(payload, dict) else payload.replace(str(root), "<ROOT>")
    got = {"exit": code, "body": body}
    path = GOLDEN / f"{name}.json"
    if UPDATE:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(got, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    assert path.exists(), f"нет эталона {path}: запусти с TODOC_UPDATE_GOLDEN=1"
    assert got == json.loads(path.read_text(encoding="utf-8"))


def test_import_plan_hash_formula(tmp_path):
    _vault(tmp_path); src = _repo(tmp_path)
    _, env = run(["skills", "import", "--root", str(tmp_path), "--src", str(src), "--into", "process"])
    res, scope = env["data"]["result"], env["data"]["meta"]["scope"]
    expected = selection_key([scope["dataset_id"], str(src.resolve()), "skills", "process",
                              res["manifest"], res["adopted"], res["skipped"]])
    assert res["plan_hash"] == expected


def test_attach_plan_hash_formula(tmp_path):
    _vault(tmp_path)
    _, env = run(["skills", "attach", "--root", str(tmp_path), "--to", str(tmp_path / "agent")])
    res = env["data"]["result"]
    assert res["plan_hash"] == selection_key([res["root_embedded"], res["path"], res["manifest"]])
```

- [x] **Шаг 2:** сгенерировать эталоны и прогнать без генерации:
  `TODOC_UPDATE_GOLDEN=1 env PYTHONPATH=src python3 -m pytest tests/cli/test_skills_characterization.py -q`,
  затем `env PYTHONPATH=src python3 -m pytest tests/cli/test_skills_characterization.py -q`.
  Ожидается: `16 passed`; в `tests/cli/golden/skills/` 14 файлов.
- [x] **Шаг 3:** проверка чувствительности: временно заменить в `cli.py`
  строку `"Прочитать SKILL.md выбранного скила"` на `"x"` → тест `tree_json`
  падает с diff по `next_actions`; откатить (`git checkout src/todoc/cli.py`).
- [x] **Шаг 4:** полный прогон: `env PYTHONPATH=src python3 -m pytest -q` —
  0 failed; коммит `test(skills): characterization goldens for skills tree/read/attach/import`.

### Задача 2: guidance для кодов `skills.*` и `attach.exists` (bug-skills-error-codes-missing-guidance)

**Файлы:**
- Modify: `src/todoc/data/guidance/ru.json` — 10 новых ключей.
- Create: `tests/unit/test_guidance_skills_codes.py`

**Интерфейсы:**
- Consumes: `todoc.output.guidance.guidance_for(diagnostics, *, codes=()) -> dict`.
- Produces: записи каталога формата `{"hint": str, "skills": [], "docs": ["doc:state-skills-vault"]}`.

- [x] **Шаг 1:** падающий тест:

```python
# tests/unit/test_guidance_skills_codes.py
import re
from pathlib import Path

from todoc.output.guidance import _catalog, guidance_for

SRC = Path(__file__).resolve().parents[2] / "src" / "todoc"
FALLBACK = _catalog()["usage.error"]


def emitted_codes() -> set[str]:
    codes: set[str] = set()
    for py in SRC.rglob("*.py"):
        codes |= set(re.findall(r'"((?:skills|attach)\.[a-z_]+)"', py.read_text(encoding="utf-8")))
    return codes


def test_every_skills_code_has_own_guidance():
    codes = emitted_codes()
    assert {"skills.not_found", "skills.path_exists", "attach.exists"} <= codes
    for code in sorted(codes):
        item = guidance_for([{"code": code, "severity": "error"}])["items"][0]
        assert item["hint"] != FALLBACK, code
        assert item["docs"] == ["doc:state-skills-vault"], code
```

- [x] **Шаг 2:** `env PYTHONPATH=src python3 -m pytest tests/unit/test_guidance_skills_codes.py -q`
  → `1 failed` (`AssertionError: attach.exists`).
- [x] **Шаг 3:** добавить в `ru.json` записи (hint дословно; `skills: []`, `docs: ["doc:state-skills-vault"]`):
  - `skills.not_found` — «Скил или хранилище не найдены. Посмотрите пути через skills tree --vault <vault> и передайте --path относительно vault.»
  - `skills.path_exists` — «Цель импорта уже существует: импорт не перезаписывает. Выберите другой --into или удалите папку вручную после ревью.»
  - `skills.unsupported_source` — «В источнике есть не обычный файл (сокет, устройство). Скопируйте только папку скила с обычными файлами.»
  - `skills.missing_front_matter` — «SKILL.md без читаемого front matter: добавьте блок --- с name и description (UTF-8, без многострочного YAML).»
  - `skills.bad_name` — «name по стандарту Agent Skills: строчная латиница, цифры, дефисы, ≤64 символов, совпадает с папкой.»
  - `skills.name_mismatch` — «name должен совпадать с именем папки без префикса !. Переименуйте name или папку.»
  - `skills.empty_description` — «Опишите скил одной строкой: что делает, когда применять, когда нет.»
  - `skills.long_description` — «description длиннее 1024 символов: перенесите детали в тело SKILL.md или references/.»
  - `skills.duplicate_name` — «Имя скила должно быть уникальным во всём vault. Переименуйте один из скилов из диагностики.»
  - `attach.exists` — «Диспетчер уже установлен в целевой каталог. Для обновления повторите skills attach с --force, сначала preview.»
- [x] **Шаг 4:** тест проходит (`1 passed`); `python3 -m pytest tests/cli -q -k guidance` — 0 failed.
- [x] **Шаг 5:** [[bug-skills-error-codes-missing-guidance]]: `status: fixed`, в «Заметках» `fixed <дата>, commit <hash>`;
  `todoc sync --root demo demo/bugs/bug-skills-error-codes-missing-guidance.md`;
  коммит `fix(guidance): catalog entries for skills.* and attach.exists (bug-skills-error-codes-missing-guidance)`.

### Задача 3: вынос use-cases `skills *` из `cli.py` в `application/skills.py` (bug-skills-handlers-not-extracted-from-cli)

**Файлы:**
- Modify: `src/todoc/application/skills.py` — добавить use-cases ниже.
- Modify: `src/todoc/cli.py:529–935` — обработчики `skills_tree`, `skills_read`, `skills_attach`, `skills_import` делают только разбор опций, CAS-проверку `_cas_precondition`, сборку envelope, `next_actions` и `emit`; `_skills_tree_text` удалить.
- Modify: `src/todoc/application/validator.py:766–792` — `_skills_diagnostics` вызывает `vault_diagnostics`.
- Create: `tests/unit/test_skills_usecases.py`

**Интерфейсы:**
- Consumes: `DatasetContext` (`ctx.root`, `ctx.dataset_id`, `ctx.ignore_matcher`), хелперы из 4.1.
- Produces (сигнатуры зафиксированы — фаза C подменяет реализацию, не сигнатуры):

```python
@dataclass(frozen=True)
class TreeRequest:
    vault: str; within: str; query: str | None; show_all: bool; max_depth: int

@dataclass
class TreeResult:
    items: list[dict[str, Any]]            # id, name, path, section, description, muted, refs, scripts, assets
    folders: list[dict[str, Any]]          # Задача 0: path, count (каскадный), collapsed, title, description
    counts: dict[str, int]                 # skills, sections, muted — по всему vault
    section_meta: dict[str, dict[str, Any]]
    warnings: list[dict[str, Any]]         # находки сканера в срезе, severity="warning"
    lost_source: list[dict[str, Any]]      # skills.missing_front_matter / access.outside_data_root → exit 6
    config_diags: list[dict[str, Any]]
    large_vault: bool                      # > 500 скилов → предупреждение в stderr

@dataclass
class SkillRead:
    skill_path: str; skill_md: str; name: str; description: str; muted: bool
    content: str; hash: str; truncated: bool; source_len: int

@dataclass
class AttachPlan:
    dest: Path; root: Path; files: dict[str, tuple[bytes, str | None]]
    manifest: list[dict[str, Any]]; plan_hash: str

@dataclass
class ImportPlan:
    vault: str; section: str; vault_root: Path; src: Path
    imported: list[dict[str, str]]; adopted: list[str]; skipped: list[dict[str, str]]
    targets: list[tuple[Path, Path]]; manifest: list[dict[str, Any]]; plan_hash: str

def build_skills_tree(ctx: DatasetContext, req: TreeRequest) -> tuple[Path, TreeResult]
def render_tree_text(rows: list[dict[str, Any]], counts: dict[str, int], truncated: bool,
                     section_meta: dict[str, dict[str, Any]], fields: tuple[str, ...]) -> str
def read_skill(ctx: DatasetContext, *, vault: str, path: str, line_range: str | None,
               budget: int) -> SkillRead
def plan_attach(root: Path, to_dir: str, *, force: bool) -> AttachPlan
def apply_attach(plan: AttachPlan, *, force: bool) -> None
def plan_import(ctx: DatasetContext, *, src_dir: str, skill_filter: str | None, section: str,
                vault: str, adopt: bool) -> ImportPlan
def apply_import(plan: ImportPlan) -> list[dict[str, Any]]   # диагностики импортированных, путь от DATA_ROOT
def vault_diagnostics(root: Path, vault_rel: str = "skills", *,
                      ignore_matcher: Any = None) -> list[dict[str, Any]]
```

Перенос буквальный: тела берутся из текущих обработчиков (строки по 4.1), а
порядок проверок и исключений сохраняется. Пример: в `plan_import` проверка
`src.is_dir()` идёт до фильтра `--skill`, а `skills.path_exists` бросается
только тогда, когда пропущены все цели.

- [x] **Шаг 1:** падающий тест тонкости обработчиков и юнит-тест use-case:

```python
# tests/unit/test_skills_usecases.py
import inspect

from todoc import cli as cli_mod

FORBIDDEN = ("scan_skills", "shutil", "hashlib", "rglob", "file_hash", "atomic_write",
             "selection_key", "read_verified_text")


def test_skills_handlers_are_thin():
    for name in ("skills_tree", "skills_read", "skills_attach", "skills_import"):
        source = inspect.getsource(getattr(cli_mod, name).callback)
        assert not [t for t in FORBIDDEN if t in source], name


def test_build_skills_tree_counts_whole_vault(tmp_path):
    from todoc.application.skills import TreeRequest, build_skills_tree
    from todoc.service import DatasetContext  # тот же класс, что возвращает cli._single_context
    for rel in ("a/one", "a/!two", "b/three"):
        d = tmp_path / "skills" / rel; d.mkdir(parents=True)
        n = rel.split("/")[-1].lstrip("!")
        (d / "SKILL.md").write_text(f"---\nname: {n}\ndescription: d\n---\n", encoding="utf-8")
    ctx = DatasetContext(tmp_path)
    _, res = build_skills_tree(ctx, TreeRequest("skills", ".", None, False, 6))
    assert res.counts == {"skills": 3, "sections": 2, "muted": 1}
    assert [i["name"] for i in res.items] == ["one", "three"]
```

- [x] **Шаг 2:** `env PYTHONPATH=src python3 -m pytest tests/unit/test_skills_usecases.py -q` →
  `2 failed` (`ImportError: TreeRequest`; в обработчиках найдены `scan_skills`, `shutil`, `hashlib`).
  Сигнатура контекста (сверено 2026-11-29): `DatasetContext(root: Path, *, index_store=None, parse_cache=None, history_store=None)`.
- [x] **Шаг 3:** перенести логику в use-cases, обработчики сократить; `_skills_diagnostics`
  переписать как обёртку над `vault_diagnostics` (преобразование в `Diagnostic` остаётся в validator).
- [x] **Шаг 4:** `env PYTHONPATH=src python3 -m pytest tests/unit/test_skills_usecases.py tests/cli/test_skills_characterization.py tests/cli/test_cli_skills_tree.py tests/cli/test_cli_skills_import.py tests/cli/test_cli_skills_attach.py tests/unit/test_validator_skills.py -q`
  → 0 failed, **эталоны не перегенерированы** (`git status tests/cli/golden` чистый).
- [x] **Шаг 5:** полный pytest и покрытие: `env PYTHONPATH=src .venv/bin/python -m coverage run --branch --source=src/todoc -m pytest -q && .venv/bin/python -m coverage report --fail-under=100`
  → `TOTAL … 100%`; `env PYTHONPATH=src python3 tools/render_cli_reference.py --check` → exit 0.
- [x] **Шаг 6:** [[bug-skills-handlers-not-extracted-from-cli]] → `status: fixed` + `todoc sync`; коммит
  `refactor(skills): move skills use-cases out of cli.py (bug-skills-handlers-not-extracted-from-cli)`.

**Фаза B — пакет `skill-manager` (`packages/skill-manager/` этого репозитория, выделяемый по §4.5).**

Во всех задачах фазы B команды запускаются из `packages/skill-manager/`
(корень пакета); пути `src/skill_manager/…` и `tests/…` в задачах —
относительно него. Окружение пакета — своё:
`python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'` (каталог
`.venv` пакета не коммитится). Эталонные фикстуры переносятся из todoc
копированием файлов (I4): тесты пакета не импортируют todoc и не читают его
каталоги.

### Задача 4: каркас пакета, ошибки, локальные гейты

**Файлы:**
- Create (в `packages/skill-manager/`): `pyproject.toml`, `src/skill_manager/__init__.py`,
  `src/skill_manager/errors.py`, `src/skill_manager/model.py`, `src/skill_manager/py.typed`,
  `src/skill_manager/cli.py`, `tests/test_smoke.py`, `tests/test_boundary.py`, `README.md`,
  `CHANGELOG.md`, `LICENSE`, `AGENTS.md`, `.gitignore` (`.venv/`, `dist/`), `tools/check_isolated.py`.
- Вне каталога пакета ничего не создаётся; `.github/` не заводится (CI в репозитории нет).

**Интерфейсы:**
- Consumes: —
- Produces:

```python
# skill_manager/errors.py
Kind = Literal["operation", "usage", "validation", "access", "conflict", "incomplete"]
EXIT_CODES: dict[str, int] = {"operation": 1, "usage": 2, "validation": 3,
                              "access": 4, "conflict": 5, "incomplete": 6}

class SkillError(Exception):
    def __init__(self, message: str, code: str, kind: Kind = "operation") -> None: ...
    # атрибуты: message, code, kind; exit_code -> EXIT_CODES[kind]

# skill_manager/model.py
@dataclass(frozen=True)
class SkillInfo:
    name: str; path: str; skill_md: str; section: str; description: str
    muted: bool; refs: int; scripts: int; assets: int

@dataclass(frozen=True)
class SectionMeta:
    path: str; title: str = ""; description: str = ""; order: int | None = None
    aliases: tuple[str, ...] = (); tags: tuple[str, ...] = ()

Diagnostic = dict[str, Any]
FrontMatterParser = Callable[[str], dict[str, Any]]
IgnorePredicate = Callable[[str], bool]
```

`pyproject.toml`: `name = "skill-manager"`, `version = "0.1.0.dev0"`,
`requires-python = ">=3.11"`, `license = "MIT"`, `dependencies = ["click>=8.1"]`,
`[project.optional-dependencies] dev = ["pytest>=8.0", "coverage>=7.4", "mypy>=1.10"]`,
`[project.scripts] skill-manager = "skill_manager.cli:main"`,
`[tool.setuptools.packages.find] where = ["src"]`, `[tool.pytest.ini_options] testpaths = ["tests"]`.
Локальные гейты пакета (из `packages/skill-manager/`, перед каждым коммитом
пакета): `pytest -q`, `coverage run --branch --source=skill_manager -m pytest -q`,
`coverage report --fail-under=100`, `mypy --strict src/skill_manager`.
`tools/check_isolated.py` (только stdlib; I1, I4) копирует каталог пакета во
временный каталог вне репозитория, создаёт свежий venv, ставит
`pip install -e '.[dev]'`, гоняет `pytest -q` и проверяет
`importlib.util.find_spec("todoc") is None`; код выхода ≠ 0 при любой ошибке.
Запускается перед релизом и после изменений границы (`pyproject.toml`,
фикстуры, `test_boundary.py`).
`AGENTS.md` пакета: локальные гейты пакета, `check_isolated.py`, запрет ссылок наружу (I3), правило префикса коммитов (I7), «CI не добавлять».

- [x] **Шаг 1:** падающий тест:

```python
# tests/test_smoke.py
import subprocess, sys

def test_version_and_no_todoc_import():
    code = "import skill_manager, sys; print(skill_manager.__version__); print('todoc' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout.split()
    assert out == ["0.1.0.dev0", "False"]

def test_error_exit_codes():
    from skill_manager.errors import SkillError
    assert SkillError("x", "skills.path_exists", "conflict").exit_code == 5

def test_cli_help_lists_commands():
    from click.testing import CliRunner
    from skill_manager.cli import main
    out = CliRunner().invoke(main, ["--help"]).output
    for cmd in ("tree", "router", "read", "install", "check", "attach", "place", "index", "validate"):
        assert cmd in out
```

```python
# tests/test_boundary.py — инварианты I2–I4 (§4.5 плана todoc)
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # корень пакета
OUTSIDE = re.compile(r"\bimport todoc\b|\bfrom todoc\b|src/todoc|\.\./\.\./|\b(demo|docs|tools)/")

def test_package_does_not_reach_outside():
    files = [p for p in ROOT.rglob("*") if p.is_file() and p.suffix in {".py", ".toml", ".md", ".json", ".yml"}
             and ".venv" not in p.parts and p.name != "test_boundary.py"]
    offenders = [p.relative_to(ROOT).as_posix() for p in files if OUTSIDE.search(p.read_text(encoding="utf-8"))]
    assert offenders == []
```

Регулярное выражение `(demo|docs|tools)/` уточняется при первом ложном
срабатывании на фикстурах; ослаблять его можно только списком исключений
в самом тесте с комментарием.

- [x] **Шаг 2:** `.venv/bin/python -m pytest -q` → `ModuleNotFoundError: skill_manager`.
- [x] **Шаг 3:** создать файлы; в `cli.py` — группа `main` с девятью подкомандами-заглушками,
  которые бросают `SkillError("not implemented", "usage.not_implemented", "usage")`; реальные тела
  появятся в Задачах 5–11, и каждая задача заменяет свою заглушку.
- [x] **Шаг 4:** `.venv/bin/python -m pytest -q` → `4 passed`; `.venv/bin/python -m mypy --strict src/skill_manager` → `Success`.
- [x] **Шаг 5:** проверка выделяемости локально: `rm -rf /tmp/sm && cp -r . /tmp/sm && cd /tmp/sm &&
  python3 -m venv .venv && .venv/bin/pip install -q -e '.[dev]' && .venv/bin/python -m pytest -q` → `4 passed`;
  из корня todoc `env PYTHONPATH=src .venv/bin/python -m pytest -q` не собирает тесты пакета
  (число тестов todoc не изменилось).
- [x] **Шаг 6:** `.venv/bin/python tools/check_isolated.py` → exit 0; коммит `chore(skill-manager): package skeleton, errors, local gates`.

### Задача 5: `frontmatter`, `scan_vault`, `check_duplicates` — паритет со сканером todoc

**Файлы:**
- Create: `skill_manager/frontmatter.py`, `skill_manager/paths.py`, `skill_manager/scan.py`, `tests/test_scan.py`, `tests/test_frontmatter.py`, `tests/fixtures/vault/**` (копия фикстур `tests/unit/test_skills_scan.py` и `test_validator_skills.py` todoc).

**Интерфейсы:**
- Consumes: `SkillInfo`, `Diagnostic`, `FrontMatterParser`, `IgnorePredicate` (Задача 4).
- Produces:

```python
# skill_manager/frontmatter.py
def parse_yaml_lite(text: str) -> dict[str, Any]      # копия семантики todoc adapters/formats/markdown.py::_parse_front_matter;
                                                      # для паритетных тестов
def parse_front_matter(text: str) -> dict[str, Any]   # парсер по умолчанию (standalone): YAML-lite + блоки `>`/`|`
                                                      # (со `-`/`+`), списки скаляров `- x`, вложенные карты одного уровня
                                                      # (`metadata:`, `hooks:`); якоря, теги и многодокументность — нет

# skill_manager/paths.py
def within(root: Path, candidate: Path) -> bool       # resolve() кандидата внутри resolve() корня

# skill_manager/scan.py
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$"); NAME_MAX = 64; DESC_MAX = 1024
def effective_name(folder: str) -> str                # "!legacy-deploy" -> "legacy-deploy"
def scan_vault(vault_root: Path, *, parse_front_matter: FrontMatterParser | None = None,
               ignore: IgnorePredicate | None = None,
               strict: bool = False) -> tuple[list[SkillInfo], list[Diagnostic]]
def check_duplicates(skills: Sequence[SkillInfo]) -> list[Diagnostic]   # skills.duplicate_name
```

Поведение (из `src/todoc/application/skills.py`): `sorted(rglob("SKILL.md"))`;
`ignore(rel_md)` → пропуск; вне vault → `access.outside_data_root`; не UTF-8,
исключение парсера или пустой front matter → `skills.missing_front_matter`
(скил не добавляется); `skills.bad_name`, `skills.name_mismatch`,
`skills.empty_description`/`skills.long_description` → скил добавляется;
`muted` — любой сегмент с `!`; итоговая сортировка по пути без `!`.
Тексты `message` и `suggested_fixes` — дословно из todoc. Каталог
`.skill-manager/` на любом уровне пропускается всегда (I9), до вызова
`ignore`. Решение 2 ревизии 4: многострочный YAML понимает только
`parse_front_matter` по умолчанию; todoc передаёт свой YAML-lite через порт,
поэтому результат для todoc не меняется.

**Строгие проверки (`strict=True`, только пакет; ресёрч §8 п.1):**
`compatibility` длиннее 500 → `skills.long_compatibility`; `metadata` не
карта «строка → строка» → `skills.bad_metadata`; `allowed-tools` не строка
→ `skills.bad_allowed_tools`; тело длиннее 500 строк → `skills.long_body`
(warning); ссылка из тела на `references/…`, `scripts/…`, `assets/…`, которой
нет на диске → `skills.missing_reference` (warning). При `strict=False`
этих кодов нет.

- [x] **Шаг 1:** падающие тесты — перенос 9 тестов из `test_skills_scan.py` и `test_validator_skills.py`
  (замены: `scan_skills` → `scan_vault`, `validate_skills(root, s)` → `check_duplicates(s)`), плюс:

```python
def test_parser_port_and_ignore(tmp_path):
    d = tmp_path / "a" / "x"; d.mkdir(parents=True)
    (d / "SKILL.md").write_text("---\nname: x\ndescription: d\n---\n", encoding="utf-8")
    calls = []
    skills, _ = scan_vault(tmp_path, parse_front_matter=lambda t: calls.append(t) or {"name": "x", "description": "p"})
    assert calls and skills[0].description == "p"
    assert scan_vault(tmp_path, ignore=lambda rel: rel == "a/x/SKILL.md") == ([], [])

def test_service_dir_and_strict(tmp_path):
    v = tmp_path / ".skill-manager" / "variants" / "x@b"; v.mkdir(parents=True)
    (v / "SKILL.md").write_text("---\nname: x\ndescription: d\n---\n", encoding="utf-8")
    s = tmp_path / "a" / "y"; s.mkdir(parents=True)
    (s / "SKILL.md").write_text("---\nname: y\ndescription: d\nmetadata: oops\n---\nсм. references/gone.md\n",
                                encoding="utf-8")
    skills, diags = scan_vault(tmp_path)
    assert [k.name for k in skills] == ["y"] and diags == []
    codes = {d["code"] for d in scan_vault(tmp_path, strict=True)[1]}
    assert codes == {"skills.bad_metadata", "skills.missing_reference"}
```

```python
# tests/test_frontmatter.py
from skill_manager.frontmatter import parse_front_matter, parse_yaml_lite

CLAUDE = "name: deploy\ndescription: >\n  Deploy the app.\n  Use when releasing.\npaths:\n  - src/**\nmetadata:\n  version: \"2\"\n"

def test_multiline_only_in_default_parser():
    fm = parse_front_matter(CLAUDE)
    assert fm["description"] == "Deploy the app. Use when releasing.\n"
    assert fm["paths"] == ["src/**"] and fm["metadata"] == {"version": "2"}
    assert parse_yaml_lite(CLAUDE)["description"] != fm["description"]   # todoc-семантика не меняется
```

Перенесённые 9 тестов запускаются с `parse_front_matter=parse_yaml_lite` —
это и есть паритет с todoc.

- [x] **Шаг 2:** `.venv/bin/python -m pytest tests/test_scan.py tests/test_frontmatter.py -q` → `ImportError`.
- [x] **Шаг 3:** реализовать модули.
- [x] **Шаг 4:** `12 passed`; покрытие модулей 100 %; коммит `feat(skill-manager): vault scanner with parity to todoc, strict checks, multiline YAML`.

### Задача 6: `tree` и `router` — фильтры, счётчики, дерево, дескрипции детей

**Файлы:**
- Create: `skill_manager/tree.py`, `skill_manager/sections.py`, `tests/test_tree_router.py`

**Интерфейсы:**
- Consumes: `SkillInfo`, `SectionMeta` (Задача 4), `scan_vault` (Задача 5).
- Produces:

```python
def load_section_meta(vault_root: Path) -> dict[str, SectionMeta]   # .config.json в папках разделов; битый JSON — пропуск
def filter_skills(skills: Sequence[SkillInfo], *, within: str = ".", max_depth: int = 6,
                  show_all: bool = False, query: str | None = None,
                  sections: Mapping[str, SectionMeta] | None = None) -> list[SkillInfo]
def vault_counts(skills: Sequence[SkillInfo]) -> dict[str, int]    # {"skills", "sections" (верхний уровень), "muted"}
def router(skills: Sequence[SkillInfo], sections: Mapping[str, SectionMeta], parent: str = ".",
           *, show_all: bool = False) -> list[dict[str, Any]]
def fold_sections(matched: Sequence[SkillInfo], within: str, max_depth: int,
                  sections: Mapping[str, SectionMeta]) -> list[dict[str, Any]]
    # узлы-папки до max_depth: {"path", "title", "description", "count", "collapsed"} (Задача 0)
def render_tree_text(rows: Sequence[Mapping[str, Any]], counts: Mapping[str, int], truncated: bool,
                     sections: Mapping[str, Mapping[str, Any]], fields: tuple[str, ...]) -> str
```

Семантика `filter_skills` — как в todoc после Задачи 0: без `show_all` убрать
`muted`; `query` и срез `within` применяются ко всем скилам; глубина
`within_depth(path, within, max_depth)` (путь относительно `within` имеет
≤ `max_depth` частей) отбирает только печатаемые строки, а узлы-папки со
`count` и `collapsed` строит `fold_sections(matched, within, max_depth, sections)`
по всем совпавшим скилам (функция добавляется в `tree.py` рядом с `router`); `query` — lowercase-подстрока в `name`,
`description` или `path`, либо скил лежит в разделе (или подразделе), где
`query` входит в `title + description + "|".join(aliases) + " ".join(tags)`.
`router(parent)` возвращает прямых детей узла: разделы
`{"kind": "section", "path", "title", "description", "count"}` (`count`
каскадный, [[bug-skills-tree-section-count-own-only]]) и скилы `{"kind": "skill", "path", "name", "description", "muted"}`,
без тел. Сортировка: разделы по `(order or 10**9, path)`, затем скилы по пути
без `!`. `router(parent)` и `fold_sections(..., max_depth=1)` для одного узла
дают одинаковые разделы — это один каскад в двух формах (API и CLI-дерево).
`render_tree_text` — перенос `_skills_tree_text` после Задачи 0 дословно
(включая свёрнутые узлы `▸`).

- [x] **Шаг 1:** падающие тесты:

```python
def test_router_returns_children_descriptions_only(vault):
    skills, _ = scan_vault(vault)
    rows = router(skills, {"coding": SectionMeta("coding", title="Кодинг", order=1)})
    assert [r["path"] for r in rows] == ["coding", "docs"]
    assert rows[0] == {"kind": "section", "path": "coding", "title": "Кодинг",
                       "description": "", "count": 2}
    assert all("content" not in r for r in router(skills, {}, "coding/git"))

def test_filter_query_matches_section_alias(vault):
    skills, _ = scan_vault(vault)
    got = filter_skills(skills, query="programming",
                        sections={"coding": SectionMeta("coding", aliases=("programming",))})
    assert {s.name for s in got} == {"commit-message", "adr"}
```

  Плюс `test_render_tree_text_matches_todoc_golden`: вход — `items`/`counts`/`section_meta`
  из `tests/fixtures/golden/tree_table.json` (копия эталона Задачи 1); выход равен
  `body` из эталона, без строк конверта.
- [x] **Шаг 2:** `pytest tests/test_tree_router.py -q` → `ImportError`.
- [x] **Шаг 3:** реализовать.
- [x] **Шаг 4:** тесты проходят, покрытие 100 %; коммит `feat(tree): filter, counts, router, text tree`.

### Задача 7: `read` — bounded / progressive disclosure

**Файлы:**
- Create: `skill_manager/hashing.py`, `skill_manager/fsio.py`, `skill_manager/read.py`, `tests/test_read.py`

**Интерфейсы:**
- Consumes: `scan_vault`, `SkillInfo`, `SkillError`.
- Produces:

```python
# hashing.py
def file_hash(path: Path) -> str                       # "sha256:<hex>"
def canonical_hash(payload: Any) -> str                # sha256(json.dumps(payload, sort_keys=True)) — та же формула, что todoc selection_key
# fsio.py
def read_verified(root: Path, rel: str, expected_hash: str) -> str   # read.changed / file.unreadable (kind="incomplete"); CRLF → LF
def atomic_write(path: Path, content: bytes, *, exclusive: bool = False) -> None
# read.py
@dataclass(frozen=True)
class SkillContent:
    skill: SkillInfo; name: str; description: str; content: str; hash: str; truncated: bool; source_len: int
def resolve_skill(skills: Sequence[SkillInfo], findings: Sequence[Diagnostic], scope: str) -> SkillInfo
def read_skill(vault_root: Path, skill: SkillInfo, *, line_range: tuple[int, int] | None = None,
               budget: int = 4000, parse_front_matter: FrontMatterParser | None = None) -> SkillContent
```

`resolve_skill`: `scope` относительно vault; суффикс `/SKILL.md` срезается; ищется
`path in (scope, "!" + scope)`; иначе находка сканера для `scope/SKILL.md` →
`SkillError(message, code, "incomplete")`; иначе `SkillError("Skill not found: …", "skills.not_found")`.
`read_skill`: хеш → `read_verified` → повторный разбор front matter; если `(name, description)`
изменились → `read.changed` (incomplete); `line_range` с началом после конца файла →
`SkillError(…, "usage.invalid_line_range", "validation")`; затем срез `[:budget]`;
`truncated = len(content) < source_len`.

- [x] **Шаг 1:** падающие тесты: бюджет 20 → `truncated is True`, `len(content) == 20`;
  `line_range=(1, 3)` → 3 строки; изменение файла между `file_hash` и чтением (monkeypatch
  `fsio.read_verified`) → `SkillError.code == "read.changed"`; мьютнутый скил находится по пути без `!`;
  `canonical_hash([1, "a"]) == hashlib.sha256(json.dumps([1, "a"], sort_keys=True).encode()).hexdigest()`.
- [x] **Шаг 2:** `pytest tests/test_read.py -q` → `ImportError`.
- [x] **Шаг 3:** реализовать.
- [x] **Шаг 4:** тесты проходят, покрытие 100 %; коммит `feat(read): verified bounded skill read`.

### Задача 8: `install` — импорт скилов: preview/apply, no-overwrite, adopt, lock, update

**Файлы:**
- Create: `skill_manager/install.py`, `skill_manager/lock.py`, `tests/test_install.py`, `tests/test_lock.py`

**Интерфейсы:**
- Consumes: `scan_vault`, `check_duplicates`, `effective_name`, `within`, `file_hash`, `canonical_hash`, `atomic_write`.
- Produces:

```python
@dataclass(frozen=True)
class FileOp:
    op: Literal["add", "modify", "delete"]; path: str; source_hash: str | None; expected_hash: str | None

@dataclass(frozen=True)
class InstallPlan:
    src: Path; section_root: Path
    imported: list[dict[str, str]]          # {"name", "folder"}
    adopted: list[str]; skipped: list[dict[str, str]]
    targets: list[tuple[Path, Path]]        # (папка-источник, папка-цель) для новых скилов
    manifest: list[dict[str, Any]]          # {"path": <цель относительно section_root.parent…>, "files": [{"path","hash","mode"}]}
    updates: dict[str, list[FileOp]]        # имя скила → операции (только при update=True)
    conflicts: dict[str, list[str]]         # имя скила → файлы, изменённые и локально, и в источнике
    plan_hash: str                          # canonical_hash([str(src), manifest, adopted, skipped, updates, conflicts])

# skill_manager/lock.py — <vault>/.skill-manager/lock.json, коммитится вместе с vault
@dataclass(frozen=True)
class LockEntry:
    path: str                               # папка скила относительно vault
    source: dict[str, str]                  # {"kind": "local", "uri": <src>, "subpath": <папка в источнике>}
    files: dict[str, str]                   # rel → sha256 на момент установки/обновления (база 3-way)

def read_lock(vault_root: Path) -> dict[str, LockEntry]   # нет файла → {}
def write_lock(vault_root: Path, entries: Mapping[str, LockEntry]) -> None   # atomic_write, sort_keys

def plan_install(src: Path, section_root: Path, *, skill: str | None = None, adopt: bool = False,
                 update: bool = False, prune: bool = False) -> InstallPlan
def apply_install(plan: InstallPlan) -> list[Diagnostic]   # диагностики только по установленным скилам
```

Поведение без `update` — дословно `skills import` (`cli.py:846–913`). Папки:
`[src]`, если в нём есть `SKILL.md`, иначе `sorted(p.parent for p in src.rglob("SKILL.md"))`;
`skill` фильтрует по `effective_name`. Цель = `section_root / folder.name` (префикс `!`
сохраняется). Цель существует и не пуста → `skipped`; все пропущены →
`SkillError(…, "skills.path_exists", "conflict")`. Symlink в источнике →
`access.outside_data_root` (access); не обычный файл → `skills.unsupported_source` (access).
`adopt` — цель обязана существовать (`skills.not_found`), копии нет.
`apply_install` записывает в lock запись каждого установленного скила
(`source`, хеши файлов). **`update=True` (M3, patch вместо перезаписи,
ревизия 3 — трёхстороннее сравнение):** база — хеши из lock; для каждого файла
`base` (lock), `local` (цель), `upstream` (источник):
`local == base`, `upstream != base` → `modify`/`add` (`expected_hash` = хеш цели);
`local != base`, `upstream == base` → оставить, в `skipped` с `reason: "local_edit"`;
оба изменены и различаются → в `conflicts`, файл не трогается; скил без записи
в lock → весь скил в `skipped` с `reason: "no_lock_entry"` (сначала `adopt`).
`delete` (нет в источнике, `local == base`) — только при `prune=True`, иначе файл
остаётся и попадает в `skipped` с `reason: "extra_file"`. Есть `conflicts` →
`apply` без `--force-conflicts` не пишет ничего (`skills.update_conflict`,
conflict). `adopt` создаёт запись lock по текущему состоянию цели. `apply_install` проверяет
`expected_hash` каждой операции (`write.hash_mismatch`, conflict) и пишет через
`atomic_write`. После записи — `scan_vault` и `check_duplicates`, диагностики
фильтруются по установленным скилам.

**`check` (ресёрч §8 п.2, аналог `skills check` у vercel):** функция
`check_updates(vault_root, sources: Mapping[str, Path] | None = None) -> list[dict]`
проходит по записям lock, для каждой строит `plan_install(update=True)` к
источнику из `LockEntry.source` и возвращает сводку
`{"skill", "path", "status": "up_to_date" | "update_available" | "local_edit" | "conflict" | "source_missing", "files": [...]}`.
Ничего не пишет; недоступный источник → `source_missing`, а не ошибка.
Хеш дерева папки (как `skillFolderHash` у vercel) не нужен: lock хранит
пофайловые хеши — это строго больше информации.

- [x] **Шаг 1:** падающие тесты: preview не меняет ФС (снимок `sorted(rglob("*"))` до/после
  равен); apply копирует 2 скила и не переносит `hooks/`; повтор → `SkillError.code == "skills.path_exists"`;
  apply пишет `.skill-manager/lock.json` с хешами обоих скилов;
  `update=True` после правки `beta/SKILL.md` в источнике → одна операция `modify`, `apply` меняет
  только этот файл и обновляет lock; локальная правка `alpha/SKILL.md` без изменения в источнике →
  `skipped`/`local_edit`, файл не тронут; правка одного файла и там, и там → `conflicts`, apply
  → `skills.update_conflict`, ФС не меняется; лишний файл в цели без `prune` остаётся; изменение
  цели между plan и apply → `write.hash_mismatch`; symlink в источнике → `access.outside_data_root`;
  `check_updates`: после правки источника — `update_available`, после локальной правки — `local_edit`,
  удалённый источник — `source_missing`, снимок ФС до и после равен.
- [x] **Шаг 2:** `pytest tests/test_install.py -q` → `ImportError`.
- [x] **Шаг 3:** реализовать.
- [x] **Шаг 4:** тесты проходят, покрытие 100 %; коммит `feat(skill-manager): preview/apply import, lock file, three-way update, check`.

### Задача 9: `attach` — установка пакета-диспетчера в каталог скилов платформы

**Файлы:**
- Create: `skill_manager/attach.py`, `tests/test_attach.py`

**Интерфейсы:**
- Consumes: `within`, `file_hash`, `canonical_hash`, `atomic_write`.
- Produces:

```python
@dataclass(frozen=True)
class AttachPlan:
    dest: Path; files: dict[str, tuple[bytes, str | None]]   # rel → (содержимое, хеш цели до записи)
    manifest: list[dict[str, Any]]                             # {"path","source_hash","expected_hash"}
    plan_hash: str                                             # canonical_hash([str(dest), manifest])

def plan_attach(package_dir: Path, to_dir: Path, *, name: str,
                substitutions: Mapping[str, str] | None = None, force: bool = False) -> AttachPlan
def apply_attach(plan: AttachPlan, *, force: bool = False) -> None
```

Семантика — `cli.py:776–819`: `dest = to_dir.resolve() / name`; если `dest` — symlink
или существует без `force` → `SkillError(…, "attach.exists", "conflict")`. Подстановки
применяются только к файлам `SKILL.md`, остальные копируются байтами. Цель вне `dest`
или symlink → `access.outside_data_root`. При apply цель, изменённая после plan, даёт
`write.hash_mismatch`; новый файл пишется с `exclusive=True`, а `FileExistsError`
превращается в `attach.exists`. Пакет **не** копирует скилы vault в платформу:
attach ставит только тот пакет, который передал потребитель (для todoc — диспетчер).

- [x] **Шаг 1:** падающие тесты: `{ROOT}` заменён только в `SKILL.md`; повтор без `force` →
  `attach.exists`; `force` + изменённый файл цели между plan и apply → `write.hash_mismatch`;
  preview не создаёт `dest`.
- [x] **Шаг 2:** `pytest tests/test_attach.py -q` → `ImportError`.
- [x] **Шаг 3:** реализовать.
- [x] **Шаг 4:** тесты проходят, покрытие 100 %; коммит `feat(attach): dispatcher package installer`.

### Задача 10: `place` и `index` — детерминированные кандидаты раздела и derived-оглавление

**Файлы:**
- Create: `skill_manager/place.py`, `skill_manager/index.py`, `tests/test_place_index.py`

**Интерфейсы:**
- Consumes: `SkillInfo`, `SectionMeta`, `scan_vault`, `router`.
- Produces:

```python
@dataclass(frozen=True)
class Placement:
    section: str; score: int; evidence: tuple[str, ...]      # "alias:git", "title:review", "sibling:commit"

@dataclass(frozen=True)
class PlacementResult:
    candidates: list[Placement]; ambiguous: bool; duplicate_of: str | None

def suggest_sections(name: str, description: str, sections: Mapping[str, SectionMeta],
                     skills: Sequence[SkillInfo]) -> PlacementResult
def render_index(skills: Sequence[SkillInfo], sections: Mapping[str, SectionMeta],
                 *, show_all: bool = False, fmt: Literal["markdown", "agents-md"] = "markdown") -> str
def splice_block(text: str, block: str) -> str   # заменяет содержимое между маркерами, иначе дописывает в конец
```

`suggest_sections`: токены — `re.findall(r"\w{3,}", (name.replace("-", " ") + " " + description).lower())`.
Счёт раздела = 3 × совпадения с токенами `aliases`/`tags` + 2 × с `title` + 1 × с
`description` + 1 × с токенами имён скилов этого раздела. Кандидаты со счётом > 0
сортируются по `(-score, section)`. `ambiguous` = кандидатов нет или у первых двух
равный счёт. `duplicate_of` — путь скила с тем же `name`, если он есть (тогда
`candidates == []`). Выбор при `ambiguous` делает агент; CLI не угадывает (§11.7 п.7).
`render_index`: первая строка `<!-- derived: skill-manager render_index — не править руками -->`,
затем `# Skills`, для каждого раздела в порядке `router` — `## <path> — <title>`,
описание, список `- \`<name>\` — <description> (<path>)`. Файл не пишется:
запись делает CLI (Задача 11) только с `--apply`.
`fmt="agents-md"` (ресёрч §8 п.3; аналоги — OpenSkills `sync`, SkillPort
`doc`, skills-ref `to-prompt`): блок между
`<!-- skill-manager:skills:begin -->` и `<!-- skill-manager:skills:end -->`
для AGENTS.md харнесов без нативных скилов — список разделов верхнего уровня
с описаниями и инструкция «сначала `tree --within <раздел>`, затем `read`»;
скилы перечисляются только при числе ≤ 30 (иначе каскад). Довод — evals
Vercel: индекс в AGENTS.md (100 %) обошёл скилы, которые агент должен
вызвать сам (53–79 %).

- [x] **Шаг 1:** падающие тесты: скил `git-rebase` с описанием «rebase в git» при разделе
  `coding/git` (alias `git`) → первый кандидат `coding/git`, `ambiguous is False`; два раздела с
  одинаковым счётом → `ambiguous is True`; повтор имени → `duplicate_of` заполнен;
  `render_index` идемпотентен (два вызова на одной ФС дают равные строки) и включает новый
  скил после его добавления; `splice_block` дважды подряд даёт тот же текст, а текст вне
  маркеров не меняется.
- [x] **Шаг 2:** `pytest tests/test_place_index.py -q` → `ImportError`.
- [x] **Шаг 3:** реализовать.
- [x] **Шаг 4:** тесты проходят, покрытие 100 %; коммит `feat(place,index): deterministic placement and derived index`.

### Задача 11: standalone CLI, `validate`, релиз 0.1.0

**Файлы:**
- Modify: `skill_manager/cli.py`, `skill_manager/__init__.py` (реэкспорт API, `__version__ = "0.1.0"`), `pyproject.toml` (`version = "0.1.0"`), `README.md`, `CHANGELOG.md`
- Create: `skill_manager/validate.py`, `tests/test_cli.py`

**Интерфейсы:**
- Consumes: все функции Задач 5–10.
- Produces:

```python
def validate_vault(vault_root: Path, *, index_file: Path | None = None,
                   parse_front_matter: FrontMatterParser | None = None,
                   ignore: IgnorePredicate | None = None, strict: bool = False) -> list[Diagnostic]
    # scan_vault + check_duplicates; index_file задан и != render_index(...) → "skills.index_stale"
```

CLI: `skill-manager <cmd> --vault PATH …`, вывод — JSON
`{"ok": bool, "command": str, "result": …, "diagnostics": […]}` (свой
минимальный конверт, не envelope v2 todoc). Exit-код = `SkillError.exit_code`,
при диагностиках severity=error у `validate` — 3. Команды:
`tree [--within --query --all --max-depth --text]`, `router [--parent]`,
`read --path [--line-range N-M --budget]`, `install --src --into [--skill --adopt --update --prune --force-conflicts --apply --if-hash]`,
`check [--skill]` (только чтение, Задача 8),
`attach --package --to --name [--set KEY=VALUE … --force --apply --if-hash]`,
`place --name --description`, `index [--format markdown|agents-md --write PATH --apply]`,
`validate [--index PATH --strict --format json|sarif]` (`sarif` — SARIF 2.1.0 для внешних систем проверки у пользователей пакета, правило = код
диагностики; ресёрч §8 п.4).
Записывающие команды без `--apply` только показывают план; `--if-hash` ≠ `plan_hash` → exit 5
`write.hash_mismatch`.

- [x] **Шаг 1:** падающий e2e-тест через `CliRunner`: `install` (preview → apply с `--if-hash`) →
  `tree` содержит новый скил → `router --parent process` отдаёт его описание → `read` отдаёт
  тело → `index --write INDEX.md --apply` → `validate --index INDEX.md` → `ok: true`,
  exit 0; затем правка описания скила → `validate --index` → `skills.index_stale`, exit 3.
- [x] **Шаг 2:** `pytest tests/test_cli.py -q` → заглушки бросают `usage.not_implemented`.
- [x] **Шаг 3:** реализовать команды и `validate_vault`; README: установка, API (подписи из
  Задач 4–10), политика разделения (§12.3 идеи), semver-политика (minor — новые функции,
  major — смена сигнатур или кодов).
- [x] **Шаг 4:** полный прогон в `packages/skill-manager/`: `pytest -q`, `coverage report --fail-under=100`,
  `mypy --strict src/skill_manager` — зелёные; `python -m build` создаёт sdist и wheel; job
  `tools/check_isolated.py` → exit 0; в sdist нет файлов вне каталога пакета.
- [ ] **Шаг 5:** тег `skill-manager-v0.1.0` (I7), публикация в PyPI из `packages/skill-manager/`
  (имя свободно на 2026-11-29: `https://pypi.org/pypi/skill-manager/json` → 404);
  коммит `release(skill-manager): 0.1.0`. **Отложен решением владельца (2026-12-01):** ни тега,
  ни PyPI; пакет живёт внутри репозитория, todoc ставит его из `packages/skill-manager/`.

**Фаза C — миграция todoc (этот репозиторий).**

### Задача 12: todoc поверх `skill-manager` — адаптер, одна копия логики

**Файлы:**
- Modify: `pyproject.toml` — `dependencies += ["skill-manager>=0.1,<0.2"]` (по имени, I5).
- Modify: `AGENTS.md` — рецепт venv: `pip install -e packages/skill-manager -e '.[dev]'`.
- Modify: `src/todoc/application/skills.py` — use-cases Задачи 3 делегируют пакету; удалить `NAME_RE`, `NAME_MAX`, `DESC_MAX`, `_diag`, `_count_dir`, тело `scan_skills`; оставить `scan_skills`/`validate_skills`/`effective_name` как тонкие обёртки (их импортируют `cli.py` и тесты).
- Create: `tests/unit/test_skills_adapter.py`

**Интерфейсы:**
- Consumes: `skill_manager.{scan_vault, check_duplicates, effective_name, filter_skills, vault_counts, render_tree_text, resolve_skill, read_skill, plan_install, apply_install, plan_attach, apply_attach, SkillError, SectionMeta}`.
- Produces: те же сигнатуры, что в Задаче 3 (`build_skills_tree`, `read_skill`, `plan_attach`, `apply_attach`, `plan_import`, `apply_import`, `vault_diagnostics`), плюс:

```python
def to_todoc_error(exc: SkillError) -> TodocError
    # kind → класс: operation/usage → TodocError(msg, EXIT_OPERATION|EXIT_USAGE, code),
    # validation → ValidationError, access → AccessError, conflict → ConflictError,
    # incomplete → IncompleteError; code сохраняется
```

Правила адаптера:
1. `parse_front_matter = lambda text: parse_markdown(text).front_matter`.
2. Если у контекста есть `ignore_matcher`, предикат =
   `lambda rel: m.has_rules and m.is_ignored(f"{prefix}/{rel}" if prefix else rel)`.
   Иначе (сейчас так вызывают read и import) — `load_ignore_matcher(vault_root)`,
   как делает текущий `scan_skills(vault_root)`.
3. Диагностики пакета → `{"dataset_id": "", "id": "", **d}`.
4. `plan_hash` считается формулами todoc поверх `manifest` пакета, а
   `InstallPlan.plan_hash` и `AttachPlan.plan_hash` пакета не используются:
   import — `selection_key([dataset_id, str(src), vault, section, manifest, adopted, skipped])`,
   attach — `selection_key([str(root), str(dest), manifest])`.
5. `manifest[].path` для import — относительно `ctx.root`, как сейчас; при
   расхождении формата пакет не меняется, адаптер пересчитывает путь.
6. Каждый вызов пакета обёрнут в `try/except SkillError as e: raise to_todoc_error(e) from e`.

- [x] **Шаг 1:** падающий тест:

```python
# tests/unit/test_skills_adapter.py
import re
from pathlib import Path

import pytest
from skill_manager import SkillError

from todoc.application.skills import to_todoc_error
from todoc.errors import EXIT_CONFLICT, EXIT_INCOMPLETE

SRC = Path(__file__).resolve().parents[2] / "src" / "todoc"


def test_single_copy_of_skill_logic():
    offenders = [p for p in SRC.rglob("*.py")
                 if re.search(r'NAME_RE|rglob\("SKILL\.md"\)|copytree', p.read_text(encoding="utf-8"))]
    assert offenders == []
    importers = [p.relative_to(SRC).as_posix() for p in SRC.rglob("*.py")
                 if "skill_manager" in p.read_text(encoding="utf-8")]
    assert importers == ["application/skills.py"]
    adapter = (SRC / "application" / "skills.py").read_text(encoding="utf-8")
    assert re.findall(r"skill_manager\.\w+", adapter) == []      # только публичный API (I6)


@pytest.mark.parametrize("kind,exit_code", [("conflict", EXIT_CONFLICT), ("incomplete", EXIT_INCOMPLETE)])
def test_error_mapping_keeps_code(kind, exit_code):
    err = to_todoc_error(SkillError("m", "skills.path_exists", kind))
    assert (err.exit_code, err.code, err.message) == (exit_code, "skills.path_exists", "m")
```

- [x] **Шаг 2:** `env PYTHONPATH=src .venv/bin/python -m pytest tests/unit/test_skills_adapter.py -q` →
  `ModuleNotFoundError: skill_manager` (до установки), после
  `.venv/bin/python -m pip install -e packages/skill-manager` → `test_single_copy_of_skill_logic` падает.
- [x] **Шаг 3:** переписать `application/skills.py` по правилам 1–6;
  `.venv/bin/python -m pip install -e packages/skill-manager -e '.[dev]'`.
- [x] **Шаг 4:** эталоны и паритет:
  `env PYTHONPATH=src .venv/bin/python -m pytest tests/cli/test_skills_characterization.py tests/unit/test_skills_usecases.py tests/unit/test_skills_adapter.py -q`
  → 0 failed, `git status tests/cli/golden` чистый.
- [x] **Шаг 5:** полные гейты todoc: pytest, `coverage report --fail-under=100`,
  `env PYTHONPATH=src python3 -m todoc validate --root demo --all` (0 диагностик),
  `python3 tools/linkcheck.py` (0 broken), `python3 tools/render_cli_reference.py --check` (exit 0);
  коммит `refactor(skills): delegate skills mechanics to skill-manager`.

### Задача 13: документация и end-to-end сверка на демо

**Файлы:**
- Modify: `docs/state/17-skills-and-vault.md` — раздел «Реализация»: пакет `skill-manager`, адаптер `application/skills.py`, какие возможности пакета не выставлены в CLI todoc и почему.
- Modify: `docs/state/02-cli-architecture.md` — строка таблицы слоёв: «Скилы | `application/skills.py` → `skill_manager` | адаптер над внешним пакетом».
- Modify: `docs/installation.md` — зависимость `skill-manager`; установка из клона: `pip install ./packages/skill-manager .`; офлайн — `pip download skill-manager==0.1.*` (после публикации).
- Modify: `demo/state/*` — `python3 tools/refresh_demo_state.py`.

**Интерфейсы:**
- Consumes: результат Задачи 12.
- Produces: документация, совпадающая с кодом; протокол сверки в разделе 8.

- [x] **Шаг 1:** снять «до» (на коммите перед Задачей 12) и «после» на демо:
  `for v in skills skill; do env PYTHONPATH=src python3 -m todoc skills tree --root demo --vault $v --limit 1000 --output json; done > /tmp/tree.<до|после>.json`
  и `env PYTHONPATH=src python3 -m todoc validate --root demo --all > /tmp/validate.<до|после>.json`.
- [x] **Шаг 2:** `diff /tmp/tree.до.json /tmp/tree.после.json` и тот же diff для validate → пусто
  (ожидаемые счётчики: `skills` — 31 скил, 3 раздела, 1 мьют; `skill` — 6 скилов).
- [x] **Шаг 3:** обновить документы, `python3 tools/refresh_demo_state.py`,
  `todoc sync --root demo demo/state/17-skills-and-vault.md demo/state/02-cli-architecture.md`.
- [x] **Шаг 4:** `validate --root demo --all` = 0, `tools/linkcheck.py` = 0 broken; отметить
  итог в разделе 8; коммит `docs(skills): skill-manager architecture and parity report`.

**Фаза D — развитие после 0.1.0 (эскиз; детализируется отдельной ревизией).**

Задачи 14–19 описаны на уровне целей, интерфейсов и критериев приёмки.
Порядок (ревизия 4, решение 6): **14 → 15 → 17 → 18 → 16 → 19**; первые
цели — Claude Code и OpenCode/Kilo.
Перед исполнением каждая получает файлы, сигнатуры и TDD-шаги, как Задачи
1–13. Общие правила фазы:
- **Источник истины — vault.** Нативные конфиги харнесов генерируются и
  затираются только генератором через preview/apply с хешами в lock.
- **Состояние отдельно от содержимого.** Включение/выключение и активные
  варианты хранятся в `<vault>/.skill-manager/profile.json`, а не в SKILL.md:
  иначе lock видит «локальную правку», и обновление из источника конфликтует.
- **Обеспечение — у харнеса.** skill-manager генерирует нативные механизмы
  (Claude `skills:`/`skillOverrides`, OpenCode `permission.skill`), а не
  эмулирует права. `tree/read --role` — мягкий фильтр диспетчера.
- **Цели по очереди:** Claude Code и OpenCode/Kilo, затем Codex, затем
  общий каталог `.agents/skills/` (его читают Codex, Gemini CLI, OpenCode,
  по данным документации Gemini — Cursor, Copilot, Antigravity) и блок
  AGENTS.md (Задача 10). Каждая цель — отдельный модуль `targets/<name>.py` с
  тестами на образцах файлов.

### Задача 14: режимы монтирования и проекция в харнесы (Claude Code, OpenCode/Kilo)

**Цель:** часто нужные скилы — нативным механизмом харнеса, редкие — через
диспетчер. Без этого диспетчер в Claude Code отключает нативные возможности:
повторное прикрепление скила после сжатия контекста, `/имя`, `paths`,
`context: fork`, `skills:` у субагентов, учёт неиспользуемых скилов в
`/doctor` и замер срабатывания в skill-creator.

**Интерфейсы (эскиз):**
- `profile.json` → `targets.<t>.dir`, `targets.<t>.mount: {<skill>: "copy" | "shim" | "dispatch"}`
  (по умолчанию `dispatch`), `visibility: {<skill>: "on" | "name-only" | "user-only" | "off"}` — четыре
  состояния по образцу `skillOverrides` (ресёрч §8 п.5), общие для всех целей. Проекция: Claude —
  `skillOverrides` (`user-only` → `user-invocable-only`; на скилы плагинов не действует); OpenCode/Kilo —
  `permission.skill` (`off` → `deny`) и `metadata.opencode/autoinvoke: false` для `user-only`; Codex —
  `allow_implicit_invocation: false` / `[[skills.config]] enabled = false`. Состояние, которое цель
  выразить не может (`name-only` вне Claude), — warning в плане, а не молчаливая подмена.
- `skill-manager project --target claude|opencode|kilo --preview|--apply [--if-hash]`:
  `copy` — копия папки без `evals/`, хеши в lock (`mounts`); `shim` — SKILL.md
  только с `name`/`description`, тело подгружает источник из vault (механизм
  проверяется spike-шагом); `dispatch` — только диспетчер (Задача 9).
  Для Claude — слияние ключа `skillOverrides` в `.claude/settings.json`.
- Отчёт о бюджете листинга: сумма `description` смонтированных скилов против
  бюджета каждой цели (Claude Code — около 1 % окна, не больше 1536 символов на скил;
  Codex — не больше 2 % окна или 8000 символов).
- Несколько целей одной командой: `project --target claude --target opencode` (как `-a` у vercel `skills`).

**Детализация (ревизия 5, 2026-12-01).** Форматы сверены с первоисточниками на
GitHub: CHANGELOG Claude Code (`skillOverrides`: `off` скрывает от модели и из
`/`, `user-invocable-only` — только от модели, `name-only` сворачивает
описание; после сжатия список скилов отправляется заново), документация
OpenCode (`disable-model-invocation: true` = `metadata.opencode/autoinvoke:
false`; новый формат правил — список `permissions`) и конфиги Kilo
(`permission` — карта).

Файлы пакета:
- `profile.py` — `Profile`, `TargetProfile`, `load_profile(vault)`,
  `parse_profile(data)`; ошибка `skills.profile_invalid` (validation).
- `jsonc.py` — `loads_jsonc(text) -> (data, had_comments)` для `.kilo/kilo.jsonc`.
- `targets/__init__.py` — контракт `Target` (каталог и конфиг по умолчанию,
  `project(visibility) -> Projection`, `read_section`/`write_section`, бюджет,
  `listing`), `get_target`, `target_names`; `skills.unknown_target` (usage).
- `targets/claude.py` — `skillOverrides` в `.claude/settings.json`; бюджет
  `context_tokens × 4 / 100` символов, 1536 на описание.
- `targets/opencode.py` — цели `opencode` (`opencode.json`) и `kilo`
  (`.kilo/kilo.jsonc`): `off` → `permission.skill: deny`, `user-only` →
  `disable-model-invocation: true` в смонтированном SKILL.md, `name-only` —
  предупреждение; список `permissions: [...]` не сливается.
- `project.py` — `plan_project(vault, project_root, targets, *, profile=None,
  parse_front_matter=None, ignore=None) -> ProjectPlan`,
  `apply_project(plan)`; трёхстороннее сравнение (lock / диск / желаемое),
  `local_edit`, `unmanaged`, владение записями конфига, отчёт о бюджете.
- `lock.py` — раздел `mounts` (`read_mounts`/`write_mounts`), `write_lock`
  его сохраняет.
- `cli.py` — `project --target … [--project-root] [--apply --if-hash]`.

- [x] **Шаг 1:** профиль и JSONC — тесты на круговой проход, умолчания и
  каждую ошибку формы (`tests/test_profile_targets.py`).
- [x] **Шаг 2:** цели на образцах файлов `tests/fixtures/targets/`
  (`claude-settings.json`, `kilo.jsonc` с комментариями, `opencode-v2.json`).
- [x] **Шаг 3:** `plan_project`/`apply_project` — copy/shim/dispatch,
  идемпотентность, `local_edit`, `unmanaged` и принятие идентичной папки,
  размонтирование, владение конфигом, бюджет, CAS (`tests/test_project.py`,
  `tests/test_lock_mounts.py`).
- [x] **Шаг 4:** команда `project` в CLI, README («Projection into harnesses»),
  CHANGELOG, экспорт в `__init__`; приёмка на копии демо —
  `tests/integration/test_skill_projection_demo.py` в todoc.
- [x] **Шаг 5:** spike на реальном Claude Code (критерий ниже) — вне песочницы; закрыт без
  ручного прогона решением владельца (2026-12-01), см. §8.

**Критерии приёмки:**
- [x] Spike на реальном Claude Code: обёртка `shim` видна в `/skills`, вызывается
  инструментом `Skill`, после `/compact` тело прикрепляется заново; итог — в разделе 8
  (закрыт без ручного прогона: достаточно автотестов на эталонных файлах).
- [x] `project --target claude` на `demo` идемпотентен: повторный preview — пустой план.
- [x] Ручная правка смонтированной копии → следующий `project` сообщает `local_edit` и не затирает.

### Задача 15: роли и наборы скилов для ролей

**Цель:** субагент с ролью видит свой набор скилов.

**Интерфейсы (эскиз):**
- `<vault>/roles/<name>/ROLE.md`: front matter `name`, `description`,
  `mode: primary | subagent`, `model`, `skills` (маски путей vault, allow),
  `deny`, `rules`, `tools` (передаётся в цель как есть), `targets`; тело —
  стартовый промпт роли.
- Направление связи — **роль → скилы** (как у всех харнесов). В SKILL.md
  допускается только подсказка `metadata.roles`.
- `role list|show`, `tree --role R`, `read --role R` (отказ `roles.skill_not_allowed`).
- Генераторы: `.claude/agents/<name>.md` (`skills:` — только для небольших
  наборов, иначе диспетчер с `--role`), `.opencode/agents/<name>.md` с
  `permission.skill` (allow/deny по маскам; так же для Kilo),
  `.codex/agents/<name>.toml` (`developer_instructions`).

**Детализация (ревизия 5, 2026-12-01).** Форматы агентов сверены с
документацией OpenCode (`.opencode/agents/<name>.md`, правила V2
`permissions: [{action, resource, effect}]`, побеждает последнее совпавшее) и
агентами Kilo (`.kilo/agent/<name>.md`, карта `permission`).

Файлы пакета:
- `roles.py` — `Role`, `scan_roles(vault, *, parse_front_matter=None)`,
  `role_allows`, `filter_for_role`, `find_role` (`roles.not_found`),
  `ensure_allowed` (`roles.skill_not_allowed`, access), `role_checks`
  (предупреждения `roles.empty_mask`, `roles.unknown_target`); ошибки формы
  `roles.missing_front_matter`, `roles.bad_name`, `roles.missing_description`,
  `roles.bad_mode`, `roles.bad_list`. Маска — glob по пути скила от vault
  (`*` пересекает `/`) или по имени.
- `targets/` — `AgentSpec`, `render_agent` и `agents_dir` у каждой цели:
  Claude — `skills:` (предзагрузка, не больше 8 смонтированных скилов роли),
  OpenCode — `permissions` (без `tools`, предупреждение
  `roles.tools_not_projected`), Kilo — `permission.skill` и `tools` как есть.
- `project.py` — файлы агентов в том же трёхстороннем сравнении и в lock
  (`mounts.<цель>.agents_dir`, `roles`); подсказка диспетчера в теле агента,
  если часть скилов роли харнес не видит; скил `dispatcher` из профиля
  разрешается такому агенту.
- `profile.py` — ключи `dispatcher`, `tree_command`, `role_read_command`,
  `targets.<t>.agents_dir`; `validate.py` — роли в `validate`; `cli.py` —
  `role list|show`, `--role` у `tree`/`router`/`read`.

- [x] **Шаг 1:** скан ролей, маски, проверки, поиск (`tests/test_roles.py`).
- [x] **Шаг 2:** рендер агентов трёх целей на эталонных строках.
- [x] **Шаг 3:** `project` с ролями — фильтр `targets`, предзагрузка и
  переход на диспетчер, `local_edit`, `unmanaged`, удаление роли, смена папки.
- [x] **Шаг 4:** CLI, README (раздел «Roles» со стартовым набором), CHANGELOG;
  приёмка на копии демо (`tests/integration/test_skill_projection_demo.py`).

**Критерии приёмки:**
- [x] Роль `reviewer` с `skills: ["coding/review/*"]`: `tree --role reviewer` показывает только 3 скила
  раздела, `read --role reviewer --path docs/jira-fetch` → `roles.skill_not_allowed`.
- [x] Сгенерированный `.opencode/agents/reviewer.md` содержит `deny` для всех скилов вне маски.
- [x] README пакета: стартовый набор ролей (orchestrator, planner, coder, debugger, reviewer,
  kb-curator, session-analyst) как пример, без встраивания промптов в код.

### Задача 16: правила (rules) с активацией и проекцией

**Решение (ревизия 4, решение 4):** формат правил и генерация нативных
файлов — в skill-manager; todoc читает правила через адаптер
`application/skills.py` (как скилы) и своего формата правил не вводит.
Предусловие исполнения — переформулировать идею
[toggleable-rules](../../../todoc/archive/ideas/toggleable-rules.md) под это решение.

**Интерфейсы (эскиз):** `<vault>/rules/<name>/RULE.md` — `description`,
`activation: always | globs | description | manual`, `globs`, `roles`,
`priority`; тело — правило. Генераторы: Claude — `.claude/rules/*.md` с
`paths`; Cursor — `.cursor/rules/*.mdc`; OpenCode/Kilo/Codex — раздел
AGENTS.md между маркерами `<!-- skill-manager:rules -->`.

**Детализация (ревизия 5, 2026-12-01).** Предусловие выполнено: идея
[toggleable-rules](../../../todoc/archive/ideas/toggleable-rules.md) переформулирована под
решение 4. Форматы сверены: Claude Code читает `.claude/rules/*.md`, `paths:`
во front matter принимает YAML-список масок (CHANGELOG); OpenCode грузит
`AGENTS.md` и `instructions`, масок для правил у него нет (`rules.mdx`,
`instructions.mdx`); Kilo — форк OpenCode.
- `rules.py` — `Rule(name, rule_md, description, activation, globs, roles,
  priority, body)`, `scan_rules`, `find_rule`, `rule_checks` (предупреждения
  `rules.unknown_role`, `roles.unknown_rule`), `belongs_to`,
  `rules_for_role(rules, role, conditional=False)`, `agent_rules`,
  `render_rules` (правила `always`/`globs` целиком, `description`/`manual` —
  каталогом с командой чтения), `splice_rules`/`block_body` для блока между
  `<!-- skill-manager:rules -->` и `<!-- /skill-manager:rules -->`.
- `targets` — `Target.rules_dir` / `render_rule` (Claude: `.claude/rules`,
  `paths:` для масок) и `rules_file` (`AGENTS.md`); `AgentSpec.rules` —
  раздел «Rules» в теле агента.
- `project.py` — `_plan_rules`: файлы правил и `_catalog.md` по трём хэшам
  (общий помощник `_plan_files` с агентами ролей) или блок `AGENTS.md` (хэш
  блока в lock `rules_block`, правка руками сохраняется —
  `rules.block_edited`, разные блоки двух целей одного запуска —
  `rules.shared_block`); правила ролей — в агентах.
- `profile.py` — `rule_read_command`; `cli.py` — `rule list [--role R]
  [--conditional] [--all]`, `rule read --name N`, `rules` в выводе
  `project`; `disable rule` требует существующего правила.

- [x] **Шаг 1:** формат правил и проверки в `validate`.
- [x] **Шаг 2:** `rule list --role R` и `rule read`.
- [x] **Шаг 3:** проекция в Claude Code, OpenCode и Kilo, правила ролей в агентах.
- [x] **Шаг 4:** README («Rules»), CHANGELOG, тесты приёмки в
  `tests/test_rules.py`.

**Критерии приёмки:**
- [x] `rule list --role R` = правила `always` плюс правила роли; правило с `globs` проецируется
  только в цели, которые поддерживают маски, а в остальные — с пометкой области.

### Задача 17: включение/выключение, версии и варианты

**Интерфейсы (эскиз):**
- `enable|disable skill|rule|role <name> [--role R] [--target T]` → запись в
  `profile.json`; `tree`/`project` учитывают профиль. Мьют `!` остаётся
  как прежний механизм и в профиле отображается как `disabled`.
- Версия: `metadata.version` (строка, по стандарту Agent Skills) плюс
  `source.rev` в lock.
- Варианты: `<vault>/.skill-manager/variants/<skill>@<label>/` — вне скана vault;
  `variant add|list|activate`; `project` монтирует активный вариант.

**Детализация (ревизия 5, 2026-12-01).**
- `profile.py` — `Disabled(kind, name, role, target)`, `Profile.disabled`,
  `Profile.variants`, `Profile.is_disabled(kind, name, *, role, target)`
  (запись без `role`/`target` действует везде, с ними — только там);
  `plan_profile_change(vault, mutate) -> ProfileChange` и
  `apply_profile_change(change)` — preview/apply с CAS, неизвестные ключи
  сохраняются.
- `variants.py` — `.skill-manager/variants/<skill>@<label>/` (вне скана),
  `list_variants`, `variant_info`, `resolve_variant_path` (для `read`),
  `plan_variant_add`/`apply_variant_add`; метка `main` — папка vault;
  коды `skills.variant_label`, `skills.variant_not_found`.
- `install.py` — `git_rev(path)` читает коммит из `.git` (HEAD, loose ref,
  `packed-refs`, `gitdir:` worktree) без процесса git → `source.rev` в lock;
  `check` отдаёт `version` (`metadata.version`) и `rev`.
- `project.py` — выключенный скил не монтируется и не попадает в агентов
  ролей (с учётом `--role`/`--target`), выключенная роль не получает агента,
  активный вариант монтируется вместо папки vault.
- `cli.py` — `enable|disable skill|rule|role NAME [--role] [--target]`,
  `profile`, `variant add|list|activate`; `tree`/`router` скрывают выключенное
  (`--all` показывает); `enable` заглушённого скила → `skills.muted`.

- [x] **Шаг 1:** профиль — разбор, области действия, preview/apply/CAS.
- [x] **Шаг 2:** `git_rev` и `version`/`rev` в `check`.
- [x] **Шаг 3:** варианты — API, CLI, проекция активного варианта.
- [x] **Шаг 4:** CLI, README («State, versions and variants»), CHANGELOG,
  тесты приёмки в `tests/test_state.py`.

**Критерии приёмки:**
- [x] `disable skill X` не меняет ни одного файла скила и не ломает `install --update`.
- [x] `variant activate X@b` → `project` монтирует вариант `b`; `variant activate X@main` возвращает исходный.

### Задача 18: слой оценки (evals) без собственного раннера

**Цель:** skill-manager хранит и проверяет тесты и варианты, а прогоняют их
внешние раннеры: Anthropic skill-creator, skillgrade, skilljack-evals,
agent-skills-eval. Собственный раннер агентов не пишется.

**Интерфейсы (эскиз):**
- `validate` проверяет `evals/evals.json` (`skill_name`, `evals[].id`, `prompt`,
  `expected_output`, `files`, `assertions`) → диагностики `skills.evals_*`.
- `evals/` не монтируется в харнесы (Задача 14) и учитывается в lock.
- Наборы срабатывания рядом с тестами качества (ресёрч §5, §8 п.8):
  `evals/triggers.json` — `should` / `should_not` / `near_miss` (фразы,
  которые должны уйти соседнему скилу, с его именем).
- `eval export --skill X --variants a,b --format agentskills|skillgrade|promptfoo` → рабочая папка
  с вариантами и тестами; для `promptfoo` наборы срабатывания превращаются в утверждения
  `skill-used` / `not-skill-used`. `eval import --report PATH` (`benchmark.json` skill-creator,
  результаты promptfoo, skillgrade) → `.skill-manager/evals/<skill>/<дата>.json`.
- Ограничение: скил, выданный через диспетчер (`dispatch`), раннеры не видят как вызов
  скила — видят только вызов CLI. Тесты срабатывания имеют смысл для режимов `copy`/`shim`.
- Пороги в профиле (например, доля побед ≥ 0,7 — оставить, 0,5–0,7 — доработать,
  < 0,5 — убрать) дают **рекомендацию** `variant activate`; решение — за человеком.
- Онлайн-A/B по реальным сессиям — не здесь: нужны метрики session-mining
  (маркеры `#skill-x#`, `#role-x#`).

**Детализация (ревизия 5, 2026-12-01).** Форматы сверены по источникам:
`references/schemas.md` и `scripts/run_eval.py` skill-creator (`expectations`,
`run_summary.<конфигурация>.pass_rate.mean`, наборы
`[{"query", "should_trigger"}]`, порог срабатывания 0,5), страница
agentskills.io «Evaluating skills» (`assertions` вместо `expectations`),
`src/assertions/skill.ts` promptfoo (`skill-used` / `not-skill-used`,
провайдер `anthropic:claude-agent-sdk` с `working_dir`), README skillgrade
(`eval.yaml`: `skill`, `tasks[].instruction`, `workspace`, грейдер
`llm_rubric`; отчёт `EvalReport.pass_rate`).
- `evals.py` — `EvalCase`, `TriggerCase(query, should_trigger, kind,
  neighbour)`, `EvalSet`; `load_evals(vault, skill, known_skills)` и
  `check_evals(vault, skills)` → диагностики с `path` файла и
  `location.field` (`evals[1].prompt`): `skills.evals_invalid`,
  `skills.evals_duplicate`, `skills.evals_file_missing`,
  `skills.evals_skill_name`, предупреждение `skills.evals_neighbour`;
  `validate_vault` их добавляет.
- `plan_export(vault, skill, fmt, out, labels)` / `apply_export` — рабочая
  папка `agentskills|skillgrade|promptfoo`; YAML пишет свой эмиттер
  (`to_yaml`, строки в JSON-кавычках), зависимостей не добавлено.
- `plan_import(vault, skill, report, profile, variant)` / `apply_import` —
  формат определяется по содержимому; запись в
  `.skill-manager/evals/<skill>/<дата>-<формат>-<хэш>.json`;
  `recommend()` — `keep` / `rework` / `remove` по порогам профиля
  `evals.keep` / `evals.rework` (0,7 / 0,5) и `variant activate X@L`, если
  лучший вариант не активен.
- `cli.py` — группа `eval`: `show`, `export` и `import` (preview, `--apply
  --if-hash`).

- [x] **Шаг 1:** проверка наборов и интеграция в `validate`.
- [x] **Шаг 2:** экспорт в три формата; проверка YAML на PyYAML вручную.
- [x] **Шаг 3:** импорт трёх видов отчётов и рекомендация по порогам.
- [x] **Шаг 4:** CLI, README («Evaluations»), CHANGELOG, тесты приёмки в
  `tests/test_evals.py`.

**Критерии приёмки:**
- [x] Битый `evals.json` → диагностика с путём и полем; корректный → 0 диагностик.
- [x] Экспорт → импорт отчёта skill-creator (`benchmark.json`) → рекомендация по порогу в выводе.
- [x] `eval export --format promptfoo` на скиле с `triggers.json` даёт по одному тесту на фразу:
  `skill-used` для `should`, `not-skill-used` для `should_not` и `near_miss`.

### Задача 19: внешние сканеры безопасности и детерминированный линт качества

**Цель:** сигнал о риске и качестве до установки — без собственного
сканера и без LLM в ядре. Основание — ресёрч §4: сканеры обходятся (Trail
of Bits, июнь 2026), поэтому их вердикт — сигнал в плане установки, а не
ворота доверия.

**Интерфейсы (эскиз):**
- Профиль: `scanners: [{"name": "cisco", "cmd": ["skill-scanner", "scan", "{path}", "--format", "sarif"]}, …]`;
  `install` и `check` в preview запускают сканеры **только если они настроены**, разбирают SARIF и
  кладут в план `findings` (сканер, версия, уровень, правило, файл). `apply` не блокируется, кроме
  `--fail-on high`. Вердикт и версия сканера пишутся в `LockEntry.scans`.
- `validate --lint`: детерминированные предупреждения качества по мотивам Tessl review и agnix —
  в `description` есть условие применения («Use when» / «Используй, когда»), длина `description`
  80–1024, тело ≤ 500 строк, есть хотя бы один пример; коды `skills.lint_*`, только warning.
- Совместимость с agnix: `validate --format json` использует те же поля, что и вывод agnix,
  чтобы внешние инструменты пользователей могли сливать отчёты (сверить по документации agnix при детализации).

**Детализация (ревизия 5, 2026-12-01).** Форматы сверены по источникам:
README и `sarif_reporter.py` Cisco `skill-scanner` (SARIF 2.1.0,
`properties.severity` CRITICAL…SAFE, `level` error/warning/note) и
`crates/agnix-cli/src/json.rs` agnix (`{version, files_checked,
diagnostics[{level, rule, file, line, column, message, suggestion?,
category?, applies_to_tool?}], summary{errors, warnings, info}}`).
- `scanners.py` — `Scanner(name, cmd, timeout=300)`, `Finding`,
  `ScanResult(verdict clean|findings|failed)`; `parse_scanners` (профиль),
  `parse_sarif` (уровень из `properties.severity`, затем
  `security-severity`, затем `level`; путь файла — относительно папки скила),
  `run_scanner` (подстановки `{path}` и `{output}`, тайм-аут, ошибка запуска
  или не-SARIF → `failed`), `run_scanners`, `findings_rows`, `blocking`.
- `profile.py` — `Profile.scanners`; `lock.py` — `LockEntry.scans`
  (пишется, только если не пуст); `install.py` — `InstallPlan.scan_dirs`
  (папка-источник каждого скила плана) и `scans`.
- `cli.py` — `install` сканирует папки плана, если сканеры настроены, и
  кладёт `findings`/`scans` в preview; `--fail-on LEVEL` с `--apply` → exit 5
  `skills.scan_blocked`; сбой сканера — предупреждение `skills.scan_failed`.
  `check` сканирует источник скилов с `update_available`.
- `lint.py` — `lint_skills`: `skills.lint_when`,
  `skills.lint_description_short` (< 80 символов), `skills.lint_body_long`
  (> 500 строк), `skills.lint_no_example`; `validate --lint`.
- `validate.py` — `to_agnix`; `validate --format agnix`.

- [x] **Шаг 1:** сканеры в профиле, разбор SARIF, запуск с тайм-аутом.
- [x] **Шаг 2:** `install`/`check` со сканерами, `--fail-on`, `LockEntry.scans`.
- [x] **Шаг 3:** `validate --lint` и `--format agnix`.
- [x] **Шаг 4:** README, CHANGELOG, тесты приёмки в `tests/test_scanners.py`.

**Критерии приёмки:**
- [x] Без настроенных сканеров `install` ведёт себя как в 0.1.0 (никаких внешних процессов).
- [x] С фиктивным сканером, который возвращает SARIF с одним `error`, preview показывает finding,
  `apply --fail-on high` → exit 5, без флага — установка проходит и lock содержит `scans`.

## 6. Definition of Done

- Задачи 0–13 отмечены; каждый шаг закоммичен вместе с кодом. Фаза D (Задачи 14–19)
  в Definition of Done релиза 0.1.0 не входит.
- Выделяемость (§4.5): `tools/check_isolated.py` → exit 0; `test_boundary.py` зелёный;
  todoc зависит от пакета по имени; рецепт выделения в §4.5 актуален.
- todoc: полный pytest — 0 failed; покрытие 100 % branch; `validate --root demo --all` = 0;
  `tools/linkcheck.py` = 0 broken; `tools/render_cli_reference.py --check` = 0;
  эталоны `tests/cli/golden/skills/` не менялись после Задачи 1.
- skill-manager (`packages/skill-manager/`): pytest — 0 failed на 3.11 и 3.12; покрытие 100 % branch;
  `mypy --strict` — 0 ошибок; тег `skill-manager-v0.1.0`, 0.1.0 опубликован (отложено владельцем
  2026-12-01, см. §8); README содержит API,
  политику разделения, semver и строгие проверки (`--strict`).
- Одна копия механики: тест `test_single_copy_of_skill_logic` зелёный.
- [[bug-skills-error-codes-missing-guidance]], [[bug-skills-handlers-not-extracted-from-cli]] и [[bug-skills-tree-depth-hides-sections]] — `status: fixed` с датой и коммитом.
- Каскад на демо: `skills tree --root demo --depth 1` — 3 раздела с полными счётчиками,
  блок дерева < 1 КБ (Задача 0; полный ответ ужимается решением 5 ревизии 4 — см. §8, «Исполнение»).
- Демо: дерево обоих vault и `validate` побайтно совпадают «до» и «после» (Задача 13).
- Импорт из чужого репозитория: preview ничего не пишет (тест Задачи 8); в ответе
  todoc сохранён `audit_note` («аудируй чужие скилы перед использованием»).

## 7. Риски и митигации

| Риск (вероятность × влияние) | Митигация | Владелец |
|---|---|---|
| Злонамеренный скил при импорте (В×В) | review-first: preview по умолчанию, `--if-hash`, `audit_note`; symlink и не обычные файлы отклоняются; `scripts/` не исполняются | skill-manager |
| Дрейф поведения при переносе (С×В) | эталоны Задачи 1 до любых правок; порт `FrontMatterParser` даёт todoc его собственный парсер; запрет перегенерации эталонов в Задачах 3 и 12 | исполнитель |
| Сломанные CAS-хеши у клиентов (Н×В) | формулы `plan_hash` остаются в todoc; тесты `test_*_plan_hash_formula` | todoc |
| Имя `skill-manager` занято в PyPI к моменту релиза (Н×С) | проверить `https://pypi.org/pypi/skill-manager/json` перед Задачей 11; запасное имя `skill-manager-core` (404 на 2026-11-29); импортное имя `skill_manager` не меняется; при смене имени дистрибутива меняется одна строка зависимости todoc | владелец репозитория |
| Новая runtime-зависимость ломает офлайн-установку todoc (С×С) | wheel пакета без бинарных частей, единственная зависимость `click`; `docs/installation.md` — офлайн-рецепт `pip download` | todoc |
| Разрыв версий у потребителей (С×С) | диапазон `>=0.1,<0.2`; semver в README; смена кода диагностики — только major | skill-manager |
| Связь через общую зависимость ослабляет «чёрный ящик» §10.3 (С×С) | направление зависимостей одно (todoc → пакет), пакет не знает todoc (smoke-тест); session-mining решает вендоринг или зависимость в своём плане | архитектор |
| Пере-детерминизация placement (С×С) | `place` отдаёт кандидатов с evidence и `ambiguous`; выбор раздела — за агентом | skill-manager |
| Потеря правок при обновлении скила (С×С) | `--update` — пофайловый patch с `expected_hash`; лишние файлы удаляются только с `--prune`; база сравнения — lock (ревизия 3) | skill-manager |
| Задача 0 меняет поведение до эталонов (Н×С) | изменение только смысла `--depth`; ключи JSON добавляются, существующие не меняются; старые тесты глубины проходят без правок; эталоны снимаются после Задачи 0 | исполнитель |
| Локальные правки скила затираются при обновлении (С×В) | lock-файл и трёхстороннее сравнение (Задача 8); конфликт останавливает apply | skill-manager |
| Разрастание охвата до «менеджера конфигурации агентов» (В×С) | фаза D вне 0.1.0, задачи по очереди; отличие от rulesync/ruler — фильтр по роли в CLI, lock и версии, данные evals, связка с session-mining; второстепенные цели можно отдавать через экспорт, а не свой генератор | архитектор |
| Пакет срастается с todoc внутри монорепозитория, выделение становится дорогим (С×В) | инварианты I1–I9 (§4.5); `test_boundary.py`; `tools/check_isolated.py` копирует каталог пакета наружу и гоняет гейты без todoc; todoc зависит по имени, а не по пути | архитектор |
| Сканер todoc (до Задачи 12) или пакет видит варианты и служебные файлы в `<vault>/.skill-manager/` (Н×С) | сканер пакета жёстко исключает `.skill-manager/` (I9, тест Задачи 5); варианты появляются только в фазе D, когда todoc уже сканирует через пакет; ignore todoc по умолчанию не расширяется (решение 3) | skill-manager |
| Строгие проверки меняют вывод `validate` todoc (Н×С) | строгие коды только при `strict=True`; адаптер todoc вызывает пакет с `strict=False`; паритет Задачи 13 | исполнитель |
| Форматы харнесов меняются (В×С) | цель = отдельный модуль `targets/<name>.py` с тестами на образцах файлов; генерация только через preview/apply | skill-manager |
| Инструкции скила, прочитанного через диспетчер, теряются после сжатия контекста (С×С) | Задача 14: часто нужные скилы — `copy`/`shim`; в диспетчере — правило «после сжатия перечитать скил через `skills read`» | skill-manager |

## 8. Прогресс и отклонения

- Resume-безопасно: новая сессия начинает с первого неотмеченного чекбокса.
- Отклонения фиксируются здесь: что не собралось, какой тест оказался неверным,
  какой подход выбран вместо планового и почему. Шаги задним числом не
  переписывать.

### Исполнение

**Задача 0 — выполнена (2026-11-30).** Каскад `skills tree --depth`
([[bug-skills-tree-depth-hides-sections]]) — `src/todoc/cli.py`: срез (`--within`, мьют, `--query`) отделён от
глубины; `_skills_fold` считает каскадные `count` и свёрнутые разделы на
границе глубины, `_annotate_folds` добавляет `count`/`collapsed` всем папкам
дерева, `next_actions` — до пяти «Развернуть раздел» в порядке `order`;
текст — `имя/ … (N) ▸`. Диспетчер учит каскаду; `.kilo/skills/todoc/`
обновлён через `skills attach --force --apply`. Тесты `:63`, `:126`, `:183`
прошли без правок; полный pytest — 2370 passed, покрытие 100 % branch,
`render_cli_reference.py --check` = 0.

Замер на демо: `--depth 1` — 3 раздела (`process` 22, `docs` 2, `coding` 6),
0 скилов; `--depth 2` — `coding/` со свёрнутыми `env/ (1) git/ (2) review/ (3)`
и `process/superpowers/ (15) ▸`.

**Отклонение от шага 5:** критерий «вывод < 1 КБ» не выполнен буквально:
markdown-ответ `--depth 1` — 1625 байт, JSON — 3603 байта (было: полный
`tree` — 41 400 байт JSON). Сам блок дерева — около 400 байт; остальное —
конверт (`meta`, `section_meta` с повтором заголовков разделов, `guidance`,
`next`). Ужимать форму ответа в Задаче 0 нельзя: это решение 5 ревизии 4
(отдельно, после Задачи 1). Критерий DoD уточнён: «блок дерева < 1 КБ».

**Задача 1 — выполнена (2026-11-30).** `tests/cli/test_skills_characterization.py`
и 14 эталонов `tests/cli/golden/skills/*.json`: 16 passed, три прогона подряд
без генерации стабильны, в эталонах нет абсолютных путей и `dataset-*`.
Шаг 3: подмена `purpose` «Прочитать SKILL.md выбранного скила» роняет
`tree_json` (и ещё `tree_table`, `tree_query_alias`, `tree_page2`), откат —
16 passed. `tree_sections` фиксирует каскад Задачи 0 (`collapsed`, `count`,
два «Развернуть раздел»). Полный pytest — 2386 passed, покрытие 100 % branch.

Отклонения от кода шага 1:
- **Ошибки.** Под `CliRunner` `TodocError` всплывает исключением, а конверт
  ошибки печатает только `main()` — `run()` из плана давал пустое тело для
  `read_missing`, `attach_exists`, `import_all_exist`. Эталон ошибки —
  `{"error": {"code", "message"}}` из исключения плюс `exit`. Полный
  конверт ошибки эталонами не закреплён: общий контракт конверта проверяет
  подпроцессом `tests/cli/test_cli_contract.py`, guidance для `skills.*` и
  `attach.exists` с тестами — Задача 2 ([[bug-skills-error-codes-missing-guidance]]).
- **Текстовые тела.** `scrub` работает только по JSON-ключам; в выводе
  `--output table` `dataset_id` печатается строкой и делал `tree_table`
  нестабильным. Для текста добавлена замена `dataset-[0-9a-f]{8}` → `<V>`.
- `aliases` в `.config.json` — строка с разделителем `|` и
  `schema_version: 1` (контракт `folder_config`), а не список из плана.

**Задача 2 — выполнена (2026-11-29).** В `src/todoc/data/guidance/ru.json`
добавлено 10 записей (`hint` дословно по шагу 3, `skills: []`,
`docs: ["doc:state-skills-vault"]`). Тест `tests/unit/test_guidance_skills_codes.py`
сначала упал на первом коде без записи, после правки — 1 passed. Тесты
guidance — 9 passed. Проба `bug_acceptance.py` для [[bug-skills-error-codes-missing-guidance]] из `manual` стала
настоящей: каталог покрывает все коды из исходников, а `skills read --path <нет>`
отдаёт свой hint → `fixed`. [[bug-skills-error-codes-missing-guidance]] → `fixed`.
Отклонение: эталон `tests/cli/golden/skills/tree_lost_source.json` перегенерирован.
Изменился только блок guidance: запасной hint заменён записью
`skills.missing_front_matter`. Это и есть предмет задачи, а не регрессия.

**Задача 3 — выполнена (2026-11-29).** В `src/todoc/application/skills.py`
добавлены `TreeRequest`/`TreeResult`/`SkillRead`/`AttachPlan`/`ImportPlan` и
use-cases `build_skills_tree`, `render_tree_text`, `read_skill`,
`plan_attach`/`apply_attach`, `plan_import`/`apply_import`, `vault_diagnostics`.
Перенос буквальный, порядок проверок сохранён. Четыре обработчика `skills *`
в `cli.py` теперь только разбирают опции, проверяют CAS, собирают envelope и
`next_actions`. `_skills_tree_text`, `_skills_fold` и `_section_sort_key`
удалены из `cli.py`, они стали `render_tree_text`, `skills_fold` и
`section_sort_key`; `_annotate_folds` осталась в CLI как сборка дерева
envelope. `_skills_diagnostics` в validator — обёртка над `vault_diagnostics`.
Шаг 2: 2 failed (`ImportError`, толстые обработчики). Шаг 4: 161 passed,
`git status tests/cli/golden` чист. Шаг 5: полный pytest — 2717 passed,
покрытие 100 % branch, `render_cli_reference.py --check` = 0. Проба [[bug-skills-handlers-not-extracted-from-cli]]
стала настоящей (обработчики тонкие, use-cases есть, `skills tree` exit 0) →
`fixed`.
Отклонения:
- `render_tree_text` получила обязательные keyword-аргументы `cascade` и
  `collapsed`: без них не нарисовать каскад Задачи 0. Позиционная часть
  сигнатуры совпадает с планом.
- У `TreeResult` есть свойства `cascade` и `collapsed`, которые выводятся из
  `folders` (`path`/`count`/`collapsed`/`title`/`description`). Поля
  dataclass совпадают с планом.
- Тест шага 1 из плана создавал `DatasetContext` без датасета и падал на
  `missing .todoc/dataset.json`. В тест добавлен `init_dataset(tmp_path)`.
- `tests/cli/test_unified_failures.py`: две гонки (`skills read` и `attach`)
  патчили `scan_skills`, `file_hash`, `selection_key` и `atomic_write` в
  `todoc.cli`. Теперь они патчат `todoc.application.skills`, где эти вызовы
  живут. Сценарии и ожидаемые коды не менялись.
- В `skills tree` `--within` нормализуется в use-case после
  `resolve_output_within(vault)`, как в исходном коде. Обработчик повторяет
  нормализацию после вызова — только для `meta.scope`.

**Задача 4 — выполнена (2026-11-30).** Каркас `packages/skill-manager/`:
`pyproject.toml` (src-layout, `click>=8.1`, extra `dev`, скрипт `skill-manager`),
`errors.py` (`SkillError`, `Kind`, `EXIT_CODES`), `model.py` (`SkillInfo`,
`SectionMeta`, порты), `py.typed`, `cli.py` (девять заглушек `tree router read
install check attach place index validate` → `usage.not_implemented`, exit 2),
`README.md`, `CHANGELOG.md`, `LICENSE`, `AGENTS.md`, `.gitignore`,
`tools/check_isolated.py`. Шаг 2: 3 failed (`ModuleNotFoundError`), тест границ
на пустом каталоге прошёл. Гейты пакета: pytest 14 passed, покрытие 100 % branch,
`mypy --strict` — Success. `check_isolated.py` — exit 0 (копия в `/tmp`, свежий
venv, 14 passed, `find_spec("todoc") is None`). Негативная проба: файл с
`from todoc import x` роняет `test_boundary.py`. В todoc по-прежнему собирается
2789 тестов, linkcheck 0 битых.
Отклонения:
- **Число тестов** 14 вместо 4: без `tests/test_cli.py` (заглушки
  параметризованно и `--version`) покрытие 100 % недостижимо.
- **Версия** задаётся один раз в `skill_manager.__version__`; `pyproject.toml`
  читает её через `dynamic = ["version"]`, а не дублирует строку.
- **Тест границ** получил список исключений `ALLOWED` с одной записью и
  комментарием: `tools/check_isolated.py`. Это собственный путь пакета, а
  регулярное выражение `(demo|docs|tools)/` ловило его в `AGENTS.md`.
- **CLI:** группа `_Group` печатает `SkillError` как `<code>: <message>` в stderr и
  выходит с кодом его вида. Добавлен `--version`.
- **Venv:** гейты пакета идут из его собственного `packages/skill-manager/.venv`, а
  не из venv todoc: там нет mypy, а рецепт venv todoc меняет только Задача 12.
- **Коммиты:** отметки шагов вынесены в отдельный коммит, а не в коммит шага.
  Правило I7 не даёт смешивать коммиты пакета с правками todoc.
- **На будущее (Задачи 6 и 12):** после мульти-проектного плана `skills tree`
  в todoc собирает несколько слоёв vault (`meta.scope.layers`, `shadowed_by`,
  `disabled_harness`). Пакет работает с одним `vault_root`. Каскад слоёв
  остаётся в адаптере todoc: он вызывает `scan_vault` на каждый слой и сам
  сливает результаты. Эталоны фазы A слоёв не содержат, паритет не нарушается.

**Задача 5 — выполнена (2026-11-30).** В пакете появились `frontmatter.py`
(`parse_yaml_lite`, `parse_front_matter`, `split_front_matter`, `body_of`,
`parse_scalar`), `paths.py` (`within`) и `scan.py` (`scan_vault`,
`check_duplicates`, `effective_name`, `NAME_RE`/`NAME_MAX`/`DESC_MAX`). Всё это
экспортируется из `skill_manager`. Шаг 2: оба файла тестов падают на импорте.
Шаг 4: `tests/test_scan.py` и `tests/test_frontmatter.py` — 12 passed. Весь пакет —
35 passed, покрытие 100 % branch, `mypy --strict` — Success, `check_isolated.py` —
exit 0. Ручная сверка паритета на `demo/skills` (32), `demo/skill` (6) и
пакетном диспетчере (1): `scan_vault(..., parse_front_matter=parse_yaml_lite)`
и порт с `parse_markdown` todoc дают те же `SkillInfo`, диагностики (без
`dataset_id`/`id`) и дубликаты, что `scan_skills`/`validate_skills`. Парсер по
умолчанию верно читает пять `description: >` в `demo/skill`. Строгий режим на
`demo/skills` даёт два warning `skills.missing_reference`: это пример
`scripts/tool.sh` в inline-коде `writing-skills`, для warning допустимо.
Отклонения:
- **Порт получает полный текст `SKILL.md`** (§4.3, как `parse_markdown` todoc),
  поэтому оба парсера ищут блок между `---`. Пример в `test_frontmatter.py`
  обёрнут в `---`: голый блок по контракту порта — текст без front matter.
- **Тесты:** перенесено 9 тестов. Девятый (`validate_dataset` склеивает vault)
  в пакете неприменим, поэтому заменён проверкой «нет vault → пусто, пути
  относительно vault». Фикстуры строятся в `tmp_path`, как в исходных тестах
  todoc: каталог `tests/fixtures/vault/` не понадобился. Для покрытия добавлены
  `tests/test_scan_edges.py` (symlink за пределы vault, не-dict от порта, скил в
  корне vault, вложенный `.skill-manager/`, каждый строгий код) и четыре теста
  парсеров.
- **Имена фикстур:** `docs/…`, `tools/…` и `todoc-docs` переименованы в
  `writing/`, `tracker/`, `allowed/` и `kb-guide`: тест границ (I3) верно
  принимал их за пути наружу. Регулярное выражение не ослаблялось.
- **Пустой `metadata:`** (YAML null; плоский YAML-lite видит `""`) строгий режим
  считает отсутствующим полем. Иначе диспетчер todoc с вложенным `metadata` под
  `parse_yaml_lite` получал ложный `skills.bad_metadata`.
- **Тексты строгих кодов** написаны по-русски, как все сообщения сканера.

**Задача 6 — выполнена (2026-11-30).** В пакете появились `sections.py`
(`load_section_meta`) и `tree.py`: `match_skills`, `filter_skills`, `vault_counts`,
`skills_fold`, `fold_sections`, `router`, `section_dicts`, `section_sort_key`,
`within_depth`, `render_tree_text`. Шаг 2 — `ImportError`. Шаг 4: пакет — 43 passed,
покрытие 100 % branch, `mypy --strict` — Success, `check_isolated.py` — exit 0.
Эталоны todoc `tree_table` и `tree_sections` скопированы в
`tests/fixtures/golden/`. Текстовое дерево совпадает с телом `tree_table` побайтно,
узлы и каскадные счётчики — с деревом `tree_sections`. Ручная сверка с
`build_skills_tree` на `demo/skills` (32 скила, 3 раздела) дала совпадение строк,
`folders`, `counts` и текста во всех 200 комбинациях: `within` × `depth` × `query`
× `--all`.
Отклонения:
- **`match_skills`** — срез без глубины, отдельная публичная функция.
  `filter_skills` — это она же плюс глубина. Без неё `fold_sections` не получить
  «все совпавшие скилы», а повторять фильтр в адаптере значило бы держать две
  копии логики.
- **`fold_sections`**, как `TreeResult.folders` todoc, возвращает предков на всех
  глубинах, включая сам `within`, а не только «до `max_depth`». Иначе адаптер
  Задачи 12 не воспроизведёт `folders` и `_annotate_folds`. Граница глубины видна
  по `collapsed`.
- **`render_tree_text`** получила keyword-аргументы `cascade` и `collapsed` (как в
  todoc после Задачи 3) и `root_label="skills"` для автономного vault с другим
  именем. `section_dicts` переводит `SectionMeta` в словари, которые принимает
  дерево.
- **`load_section_meta`** в автономном режиме снисходителен: `aliases` — строка с
  `|` или список, неверные поля игнорируются, корень vault разделом не считается,
  dot-каталоги и symlink-папки не обходятся. Валидация `.config.json` остаётся в
  todoc: адаптер строит `SectionMeta` из `load_folder_configs`.
- **Фикстура:** раздел `docs` назван `notes` (тест границ I3). При сравнении с
  `tree_sections` путь `docs` в эталоне заменяется на `notes`; эталона
  `tree_table` (`--within coding`) это не касается.
- **Коммит** `feat(skill-manager): tree, router and text tree with parity to todoc`:
  область `(skill-manager)` по правилу I7 вместо `(tree)` из шага 4.

**Задача 7 — выполнена (2026-12-01).** В пакете появились `hashing.py`
(`file_hash`, `canonical_hash`), `fsio.py` (`read_verified`, `atomic_write`) и
`read.py` (`SkillContent`, `resolve_skill`, `read_skill`, `parse_line_range`,
`DEFAULT_BUDGET = 4000`). Шаг 2 — `ImportError`. Шаг 4: пакет — 61 passed, покрытие
100 % branch, `mypy --strict` — Success, `check_isolated.py` — exit 0. Ручная
сверка с `read_skill` todoc на `demo/skills` дала 0 расхождений в 1608
комбинациях. Это 32 скила по двум формам пути (с `!` и без, с `/SKILL.md`) плюс
несуществующие пути, восемь `line_range` (включая ошибочные) и три бюджета.
Сравнивались путь, метаданные, `content`, `hash`, `truncated`, `source_len`, а у
ошибок — `code`, `message` и код выхода.
Отклонения:
- **`line_range`** принимает и кортеж `(start, end)`, и строку `N`/`N-M`/`N-`.
  Строка разбирается через `parse_line_range` с текстами ошибок todoc, поэтому
  адаптер Задачи 12 передаёт опцию как есть, а сообщения не меняются.
- **Тест шага 1 «мьютнутый скил по пути без `!`»** проверяет скил верхнего
  уровня (`!legacy` по `legacy`). Находка: todoc (и пакет ради паритета) пробует
  `!` только перед всем путём. Поэтому `coding/!legacy` по `coding/legacy` не
  находится (`skills.not_found`), хотя дерево показывает этот скил с путём без
  `!`-сегмента в ключе сортировки. Поведение закреплено тестом
  `test_nested_mute_mark_needs_the_exact_path`. Исправлять ли его — решение
  пользователя: это смена поведения `todoc skills read`.
- **Коммит** `feat(skill-manager): verified bounded skill read`: область
  `(skill-manager)` по I7 вместо `(read)`.

**Задача 8 — выполнена (2026-12-01).** В пакете появились `lock.py`
(`LockEntry`, `read_lock`, `write_lock`, файл `<vault>/.skill-manager/lock.json`
с `schema_version: 1`) и `install.py` (`FileOp`, `InstallPlan`, `plan_install`,
`apply_install`, `check_updates`). Шаг 2 — `ImportError`. Шаг 4: пакет — 82 passed,
покрытие 100 % branch, `mypy --strict` — Success, `check_isolated.py` — exit 0.
Ручная сверка с `plan_import` todoc (режим без `update`) дала 0 расхождений в 60
комбинациях: шесть источников (`demo/skills`, `demo/skill`, встроенный скил
todoc, раздел, одиночный скил, весь `demo`), пять фильтров `skill`, с `adopt` и
без. Сравнивались `imported`, `skipped`, `adopted`, `targets`, `manifest` (с
хешами и `mode`), а у ошибок — `code` и `message`.
Отклонения:
- **Пути относительно vault.** Добавлен обязательный для хоста параметр
  `vault_root` (по умолчанию `section_root`), и все пути отчёта — `imported[].path`
  (в спецификации — `folder`; имя ключа взято из todoc), `skipped[].path`, `manifest[].path`,
  ключи lock — относительны vault. todoc отдаёт `path` от DATA_ROOT, а в
  `skipped` — абсолютный путь; адаптер Задачи 13 добавляет свой префикс.
  `plan_hash` не включает `dataset_id`/`vault`/`section` — их добавит хост.
- **`InstallPlan`** дополнительно несёт `vault_root`, `update_dirs` (имя →
  папки источника и цели) и `lock_entries` (записи lock, которые запишет apply).
  `source.subpath` — папка относительно `src` (`.` для одиночного скила).
- **`apply_install`** принимает `force_conflicts` (конфликтные файлы не
  трогаются, остальное пишется), `record_lock=False` (lock хранит хост) и порты
  `parse_front_matter` / `ignore` для сканера. Перед записью проверяются и хеш
  цели (`expected_hash`), и хеш источника (`source_hash`) — `write.hash_mismatch`.
- **Сходящиеся файлы** (`local == upstream`, в том числе одинаковое удаление)
  без операций обновляют базу lock: повторный план — `updates == {}`.
- **`check_updates`:** `files` — файлы с ожидающими операциями и лишние файлы
  (`extra_file`) для `update_available`, правки для `local_edit`, конфликтные
  файлы для `conflict`.
- **Новый код ошибки** `skills.lock_invalid` (validation) — битый или чужой
  `lock.json`.
- **Тесты lock** лежат в `tests/test_install_edges.py` вместе с краевыми
  случаями install, отдельного `tests/test_lock.py` нет.

**Задача 9 — выполнена (2026-12-01).** В пакете появился `attach.py`
(`AttachPlan`, `plan_attach`, `apply_attach`). Шаг 2 — `ImportError`. Шаг 4:
пакет — 88 passed, покрытие 100 % branch, `mypy --strict` — Success,
`check_isolated.py` — exit 0. Ручная сверка с `plan_attach`/`apply_attach` todoc
на встроенном диспетчере (`{ROOT}` → DATA_ROOT, два корня, включая путь с
пробелом; без `force`, с `force` на пустом и на изменённом каталоге) дала 0
расхождений в 6 комбинациях. Сравнивались `dest`, `files`, `manifest` и байты
установленного дерева, а для повторной установки без `force` — код и текст
`attach.exists`.
Отклонения:
- **Чтение `SKILL.md`:** текст декодируется как UTF-8 и переводы строк
  нормализуются в LF — так же, как `read_text()` в todoc. Не-UTF-8 `SKILL.md` →
  `file.unreadable` (incomplete), а не необработанное исключение.
- **Проверки, которых нет в todoc:** нет `SKILL.md` в пакете →
  `skills.not_found`; `name` не одним сегментом пути (`""`, `.`, `..`, со
  слешем) → `access.outside_data_root`; symlink внутри пакета →
  `access.outside_data_root` (todoc следует за ним); каталог `dest`, появившийся
  между plan и apply без `force`, → `attach.exists` (в todoc — необработанный
  `FileExistsError`).
- **`plan_hash`** — `canonical_hash([str(dest), manifest])` без DATA_ROOT:
  корень уже учтён через подстановку в `source_hash`; хост добавит свои поля.
- **Коммит** `feat(skill-manager): dispatcher package installer`: область
  `(skill-manager)` по I7 вместо `(attach)`.

**Задача 10 — выполнена (2026-12-01).** В пакете появились `place.py`
(`Placement`, `PlacementResult`, `suggest_sections`, `tokens`) и `index.py`
(`render_index`, `splice_block`, константы `DERIVED`, `BEGIN`, `END`,
`LIST_LIMIT = 30`). Шаг 2 — `ImportError`. Шаг 4: пакет — 97 passed, покрытие
100 % branch, `mypy --strict` — Success, `check_isolated.py` — exit 0. Прогон на
`demo/skills`: оглавление — 59 строк, блок AGENTS.md — три раздела верхнего
уровня без перечня скилов (их 31 > 30), повтор имени `package-install` →
`duplicate_of: coding/env/package-install`.
Отклонения:
- **Кандидаты `suggest_sections`** — разделы с `.config.json` плюс любой
  раздел, где уже лежит скил (у раздела без метаданных считаются только
  соседи). Каждый токен считается один раз на поле; токен и в `aliases`, и в
  `tags` идёт как `alias:`. Улики упорядочены: alias/tag, title, description,
  sibling, внутри — по алфавиту.
- **`duplicate_of`** заполнен → `candidates == []` и `ambiguous is True`
  (буквально по правилу «кандидатов нет»).
- **`render_index`:** корневые скилы идут сразу под `# Skills`; раздел без
  `title` — заголовок `## <path>`; мьютнутые скилы (только при `show_all`)
  помечены ` [muted]`. Новый параметр `command` (по умолчанию `skill-manager`)
  задаёт префикс подсказок `tree --within` / `read` в блоке AGENTS.md — todoc
  передаст `todoc skills`. Строка раздела в блоке:
  `` - `<path>/` — <title>: <description> (N skills) ``.
- **`splice_block`:** блок без маркеров, только один маркер или `end` раньше
  `begin` → `skills.index_markers` (validation, новый код). Пустой текст →
  ровно блок; при дописывании блок отделяется пустой строкой.
- **Коммит** `feat(skill-manager): deterministic placement and derived index`:
  область `(skill-manager)` по I7 вместо `(place,index)`.

**Задача 11 — шаги 1–4 выполнены (2026-12-01), шаг 5 ждёт решения
пользователя.** В пакете появился `validate.py` (`validate_vault`, `check_index`,
`has_errors`, `to_sarif`), заглушки `cli.py` заменены девятью командами, README
переписан (установка, команды, подписи API, граница по §12.3 идеи, политика
semver). Шаг 2 — заглушки отвечают `usage.not_implemented`. Шаг 4: пакет —
94 passed, покрытие 100 % branch, `mypy --strict` — Success, `python -m build`
собирает sdist и wheel, в sdist только файлы пакета, `check_isolated.py` —
exit 0; wheel в чистом venv: `tree` и `validate` на `demo/skills` — `ok: true`,
0 диагностик. **Шаг 5 не сделан:** тег `skill-manager-v0.1.0` и публикация в
PyPI необратимы и требуют учётных данных PyPI — это решение пользователя;
версия остаётся `0.1.0.dev0`.
Отклонения:
- **Ошибка в конверте:** `{"ok": false, "command", "error": {"code", "message",
  "kind"}, "diagnostics": []}` на stdout вместо строки `code: message` в stderr.
  `tree --text` печатает текстовое дерево без конверта, `validate --format sarif` —
  чистый SARIF.
- **Общие опции:** `--vault` по умолчанию `.`, переменная `SKILL_MANAGER_VAULT`;
  `attach` работает без vault. `--set KEY=VALUE` без `=` → `usage.error` (2).
  `install --into` вне vault → `access.outside_data_root` (4).
- **`index`:** без `--write` отдаёт текст; `--apply`/`--if-hash` без `--write` →
  `usage.error`. `plan_hash` = `canonical_hash([путь, хеш до, хеш после])`; файл
  без изменений не переписывается (`changed: false`). Новые опции `--all` и
  `--command` (префикс подсказок блока AGENTS.md); у `validate` тоже есть
  `--command`, им же формируется `suggested_fixes`.
- **`validate_vault`** получил параметр `command`. Файл индекса с маркерами
  AGENTS.md сравнивается по блоку, иначе целиком; отсутствующий или нечитаемый
  файл → `skills.index_stale`. Результат `validate` — `{"errors", "warnings"}`.
- **SARIF:** правило на код, `level` — `error`/`warning`/`note`, пути
  относительно базы `VAULT` (`originalUriBaseIds`, file URI vault).
- **Коммит** `feat(skill-manager): standalone CLI, validate_vault and SARIF export`
  вместо коммита релиза — релизный коммит относится к шагу 5.
- **Тесты из sdist** без `tests/fixtures/` (golden-файлы не входят в sdist);
  полный прогон тестов — из репозитория.

**Задача 12 — выполнена (2026-12-01).** `application/skills.py` стал
адаптером над пакетом: сканер, стандартные проверки, срез и каскад дерева,
текстовое дерево, проверенное чтение, `attach` и `import` выполняет
`skill-manager`. В todoc остались слои проектов, `.todocignore` и
`.config.json`, пути от DATA_ROOT, формулы `plan_hash`, форма диагностик и
`to_todoc_error`. Шаг 2 — `ImportError` (до установки — `ModuleNotFoundError`).
Шаг 4: эталоны `tests/cli/golden` не изменились, 186 тестов скилов зелёные.
Шаг 5: todoc — 2797 passed, покрытие 100 %, `validate --all` — 0, linkcheck — 0
broken, `render_cli_reference --check` — exit 0, `bug_acceptance --gate`,
`refresh_demo_state --check` и `check-config` чистые. Ручная сверка на живом
`demo`: 70 вызовов `skills tree` и `skills read` (все 32 скила, с `!` и без,
диапазоны строк, бюджет, `--query`, `--within`, таблица, несуществующий путь)
у кода из `master` и у адаптера дали 0 расхождений по коду выхода и stdout.
Отклонения:
- **Зависимость** — `skill-manager>=0.1.0.dev0,<0.2`: по PEP 440 `>=0.1` не
  принимает `0.1.0.dev0`. Пока релиза нет (шаг 5 Задачи 11 ждёт решения), пакет
  ставится из папки: `pip install -e packages/skill-manager -e '.[dev]'`.
- **Запуск без установки:** `tools/bootstrap.sh` добавляет в `PYTHONPATH` и
  `packages/skill-manager/src`; AGENTS.md («Запуск CLI», рецепт venv) называет
  основным маршрутом `tools/todoc`, прямой — с обоими путями. Остальные
  документы с `PYTHONPATH=src python3 -m todoc` (31 место) — Задача 13.
- **Больше API пакета, меньше копий:** кроме перечня из плана, адаптер берёт
  `match_skills`, `skills_fold`, `within_depth`, `section_sort_key` и
  `render_tree_text`; хостовые копии трёх последних удалены, `cli.py`
  импортирует их из `application/skills.py` как раньше (реэкспорт).
  `SkillInfo` — dataclass пакета (frozen); `effective_name` — из пакета.
- **Тексты ошибок `read`:** для `skills.not_found` и `file.unreadable` адаптер
  оставляет путь, который передал пользователь (`Skill not found: skills/x`), —
  пакет знает только путь внутри vault.
- **`apply_import`:** диагностики — из `apply_install` пакета (точный фильтр по
  установленным папкам; todoc фильтровал по префиксу раздела и имени папки и мог
  захватить одноимённый скил глубже в разделе). Lock-файл не пишется
  (`record_lock=False`): `.skill-manager/` в датасете todoc не появляется.
  `ImportPlan` получил поле `install` (план пакета, по нему пишет apply).
- **Сканер пропускает `.skill-manager/`** — соглашение пакета; в демо таких
  папок нет.
- **Тесты:** две подмены в `test_unified_failures.py` перенаправлены на модули
  пакета (`skill_manager.read.file_hash`, `skill_manager.attach.atomic_write`);
  `test_guidance_skills_codes.py` собирает коды и из модулей пакета, которые
  вызывает адаптер, кроме кодов строгого скана (todoc его не запускает); в
  `ru.json` добавлены подсказки `skills.lock_invalid` и `skills.update_conflict`.
  Ветку `check_line_start` раньше покрывал только `skills read`, поэтому
  добавлен тест `docs read` с диапазоном за концом файла.

**Задача 13 — выполнена (2026-12-01).** Шаги 1–2: «до» снято на `a68654e`
(коммит перед Задачей 12), «после» — на адаптере; `skills tree --limit 1000
--output json` для `--vault skills` и `--vault skill` и `validate --root demo
--all` совпали байт в байт (diff пуст). Счётчики: `skills` — 32 скила (31
видимый, 1 мьют), 3 раздела; `skill` — 6 скилов; `validate` — 0 диагностик.
Шаг 3: `docs/state/17` получил раздел «Реализация» (пакет, адаптер, таблица
невыставленных возможностей с причинами, итог сверки), `docs/state/02` — строку
«Скилы | `skills.py` → `skill_manager`», `docs/installation.md` — установку из
клона (`pip install ./packages/skill-manager .`, editable-вариант, офлайн после
публикации) и три строки в таблице неполадок; `refresh_demo_state` обновил три
копии, `sync` — ok. Шаг 4: `validate --all` — 0, linkcheck — 0 broken.
Отклонения:
- **Команды запуска без установки** в живых инструкциях (AGENTS.md — 20 мест,
  README.md — 4 и блок установки, `docs/installation.md`, `docs/state/README.md`)
  получили `PYTHONPATH=src:packages/skill-manager/src`. Исторические документы
  (баги, закрытые планы, `.doc/` аудиты) не переписывались: это свидетельства
  своего времени. Вызовы через `.venv/bin/python` не менялись — в `.venv`
  пакет установлен.
- **Проверка установки** в чистом venv: `pip install ./packages/skill-manager .`
  → `todoc --version` и `skills tree` работают; голый `pip install .` падает с
  `No matching distribution found for skill-manager` — это записано в таблицу
  неполадок до публикации пакета.
- **Ссылка на README пакета** из `docs/state/17` дана путём в обратных
  кавычках: копия в `demo/state/` не может ссылаться за пределы датасета
  (`markdown.link.target_missing`).
- **Счётчик в плане** («31 скил») — число видимых строк; всего в `skills` 32
  скила с одним мьютом.

#### Задача 14 — режимы монтирования и проекция в харнесы (2026-12-01)

Сделано: профиль `.skill-manager/profile.json`, цели `claude`, `opencode`,
`kilo` (по модулю на харнес в `targets/`), `project` с preview/apply, раздел
`mounts` в lock, отчёт о бюджете листинга. Пакет: 132 теста, покрытие 100 %,
`mypy --strict`, проверка изоляции. Приёмка на копии `demo/skills`: первый
`project --target claude` монтирует 3 скила (copy + 2 shim), мьют
`legacy-deploy` — предупреждение `skills.mount_muted`; повторный preview пуст;
ручная правка копии → `local_edit`, файл не затёрт.

Отклонения:
- **Spike на реальном Claude Code не выполнен** (в песочнице нет Claude Code).
  Критерий и Шаг 5 открыты. Косвенно: CHANGELOG Claude Code подтверждает, что
  после сжатия список скилов отправляется заново; видимость `shim` в
  `/skills` и повторное прикрепление тела после `/compact` проверить вручную:
  `skill-manager project --vault demo/skills --target claude --apply` в
  рабочей копии, затем `/skills`, вызов, `/compact`.
- `user-only` для OpenCode/Kilo — `disable-model-invocation: true` вместо
  `metadata.opencode/autoinvoke: false` из эскиза: по документации OpenCode
  эффект тот же, а ключ верхнего уровня не конфликтует с блоком `metadata`
  скила. Ключ, который скил уже задаёт, не меняется (предупреждение).
- Новый формат OpenCode `permissions: [...]` не сливается
  (`skills.config_unmergeable`); поддержан формат `permission.skill` (Kilo и
  прежний OpenCode).
- JSONC-конфиг при перезаписи теряет комментарии — предупреждение
  `skills.config_comments` в плане, решение за пользователем на apply.
- Ручное удаление смонтированного файла считается `local_edit` (как в
  `install --update`): чтобы снять монтирование, скил переводят в `dispatch`.
- Lock хранит один корень проекта на цель (`mounts.<цель>.dir` относительно
  `--project-root`).
- В todoc команда не выставлена (строка в таблице `docs/state/17`).

#### Задача 15 — роли и наборы скилов для ролей (2026-12-01)

Сделано: роли `roles/<name>/ROLE.md`, `role list|show`, `--role` у
`tree`/`router`/`read`, роли в `validate`, файлы агентов для Claude Code,
OpenCode и Kilo из `project`. Пакет: 139 тестов, покрытие 100 %,
`mypy --strict`, изоляция. Приёмка на копии демо: `tree --role reviewer` —
ровно 3 скила `coding/review`; `read --role reviewer --path docs/jira-fetch`
→ `roles.skill_not_allowed` (exit 4); по `.opencode/agents/reviewer.md` с
правилом «побеждает последнее» каждый из 29 остальных скилов демо — `deny`.

Отклонения:
- `deny` в агенте OpenCode — одно правило `skill * deny` перед `allow` для
  скилов роли, а не перечисление каждого чужого скила: это родной механизм
  харнеса, и новый скил в vault закрыт по умолчанию. Тест проверяет итоговое
  действие для всех 32 скилов демо.
- Агенты Codex (`.codex/agents/<name>.toml`) не генерируются: цель Codex по
  плану идёт после Claude Code и OpenCode/Kilo.
- OpenCode V2 не принимает `tools` в агенте: ключ не пишется,
  предупреждение `roles.tools_not_projected`.
- `rules` роли читаются и хранятся, проекция — в Задаче 16 (сделана).
- В todoc `--role` не выставлен (строка в таблице `docs/state/17`).

#### Задача 17 — включение/выключение, версии и варианты (2026-12-01)

Сделано: `enable|disable` с областями `--role`/`--target`, `profile`,
версии (`metadata.version`, `source.rev`) в `check`, варианты и их
монтирование. Пакет: 147 тестов, покрытие 100 %, `mypy --strict`, изоляция.
Приёмка (`tests/test_state.py`): после `disable skill review` байты папки
скила и lock не изменились, `install --update` из источника даёт `modify`
без конфликтов; `variant activate review@b` → `project` монтирует тело
варианта (copy) и путь варианта в `shim`, `review@main` возвращает исходное.

Отклонения:
- `disable rule` пишет запись в профиль, но правил ещё нет: учёт — в
  Задаче 16.
- `read` выключенного скила не запрещён: профиль фильтрует `tree`/`router`
  и проекцию, как сказано в плане; прямое чтение по пути остаётся.
- `source.rev` записывается только для источника внутри git-checkout;
  `install` из архива или папки без `.git` пишет lock без `rev`.
- Профиль пакета todoc не читает (строка в таблице `docs/state/17`).

#### Задача 18 — слой оценки (2026-12-01)

Сделано: проверка `evals/evals.json` и `evals/triggers.json` в `validate`,
`eval show|export|import`, рекомендация по порогам профиля. Пакет: 190
тестов, покрытие 100 %, `mypy --strict`, изоляция. Приёмка
(`tests/test_evals.py`): 14 видов битого `evals.json` дают диагностику с
путём `<skill>/evals/evals.json` и полем в `location.field`, корректные
наборы дают 0 диагностик; `eval export --format agentskills` →
`benchmark.json` с `with_skill` 0,85 → `eval import` возвращает `keep`,
`delta` 0,55 и `variant activate csv@b`; экспорт в promptfoo даёт ровно один
тест на фразу (`skill-used` для `should`, `not-skill-used` для `should_not`
и `near_miss`).

Отклонения:
- `evals.json` принимает и `expectations` (skill-creator), и `assertions`
  (agentskills.io): у источников разные имена поля.
- Вместо skilljack-evals и agent-skills-eval поддержаны skill-creator,
  skillgrade и promptfoo: у них документированы форматы входа и отчёта.
- В skillgrade нет утверждений о срабатывании, поэтому фразы попадают туда
  только как `evals/eval_queries.json` (`skills.evals_format_gap`).
- Провайдеры promptfoo не ограничивают сессию одним скилом (`skills:`):
  ограничение спрятало бы соседей для `near_miss`.
- Импорт складывает каждый отчёт в отдельный файл (имя включает хэш), чтобы
  отчёты одного дня не перезаписывали друг друга.
- `todoc validate` наборы не проверяет (строка в таблице `docs/state/17`).

#### Задача 16 — правила с активацией и проекцией (2026-12-01)

Сделано: идея `toggleable-rules` переформулирована под решение 4; формат
`rules/<name>/RULE.md`, `rule list|read`, проекция правил в Claude Code
(`.claude/rules/`), OpenCode и Kilo (блок `AGENTS.md`) и в агентов ролей.
Пакет: 204 теста, покрытие 100 %, `mypy --strict`, изоляция. Приёмка
(`tests/test_rules.py`): `rule list --role reviewer` = `review-checklist`
(правило роли), `security` (из `rules` роли) и `style` (`always`), у
`writer` — только `style`; правило `py-tests` с `globs` в Claude Code
получает `paths:` без пометки, а в `AGENTS.md` — «Applies to files matching
`tests/**/*.py`».

Отклонения:
- Cursor (`.cursor/rules/*.mdc`) не сделан: такой цели в пакете нет, фаза D
  ограничена Claude Code, OpenCode и Kilo. Codex читает тот же `AGENTS.md`,
  но цели `codex` тоже нет.
- Правила `description` и `manual` не грузятся сами: они перечислены
  каталогом (`_catalog.md` или блок `AGENTS.md`) с командой чтения, потому
  что нативной активации по описанию нет ни у одной из трёх целей.
- В OpenCode и Kilo правила идут в блок `AGENTS.md`, а не в `instructions`
  конфига: это единственное общее место для обеих целей, и оно не требует
  слияния списков в JSONC.
- Правило проекта из `rules` роли попадает в агента, только если само не
  грузится (`description`/`manual`); `always`/`globs` уже есть у всех.
- `disable rule` теперь требует существующего правила (`rules.not_found`).

#### Задача 19 — внешние сканеры и линт качества (2026-12-01)

Сделано: сканеры из профиля (`scanners`) запускаются в `install` и `check`
только если настроены, их SARIF превращается в `findings` плана, сводка —
в `LockEntry.scans`; `install --apply --fail-on LEVEL` отказывает с exit 5.
`validate --lint` даёт четыре предупреждения `skills.lint_*`,
`validate --format agnix` — отчёт в форме JSON agnix. Пакет: 224 теста,
покрытие 100 %, `mypy --strict`, изоляция. Приёмка
(`tests/test_scanners.py`): без сканеров `install` не запускает ни одного
процесса и не меняет конверт; фиктивный сканер с одним `error` → finding в
preview, `--apply --fail-on high` → exit 5 `skills.scan_blocked`, без флага
установка проходит и lock содержит `scans`.

Отклонения:
- `validate --format json` остался конвертом skill-manager: менять его
  нельзя без поломки todoc и скриптов. Форма agnix вынесена в отдельный
  `--format agnix`.
- agnix не вызывается: линт — свои детерминированные проверки «по мотивам»;
  кто хочет agnix целиком, подключает его как сканер или сливает отчёты.
- Верхняя граница `description` (1024) не дублируется в линте — это уже
  ошибка сканера vault.
- Сбой сканера (нет программы, тайм-аут, не-SARIF) не блокирует установку
  даже с `--fail-on`: это предупреждение `skills.scan_failed` и вердикт
  `failed` в lock.

#### Решения владельца по открытым вопросам (2026-12-01)

- Релиз 0.1.0 (Задача 11, шаг 5) **отложен**: тег и PyPI не делаются; это
  единственный незакрытый пункт Definition of Done (строка про тег и
  публикацию), поэтому план остаётся `active`.
- Spike на реальном Claude Code (Задача 14) закрыт без ручного прогона:
  проверка — автотесты на эталонных файлах `tests/fixtures/targets/`.
  Риск: поведение `/skills` и `/compact` в живом Claude Code не подтверждено.
- Мьют на вложенной папке: путь без `!` теперь находит скил с `!` на любом
  сегменте (`coding/legacy` → `coding/!legacy`, `old/one` → `!old/one`);
  точный путь важнее заглушённого. Исправлено в `resolve_skill` пакета и в
  поиске по слоям проектов todoc (`skills read`).
- `todoc validate` вызывает `validate_vault` пакета: роли, правила и наборы
  оценок проверяются вместе с датасетом; `todoc validate --lint` добавляет
  предупреждения `skills.lint_*`. Демо: без `--lint` — 0 диагностик, с
  `--lint` — 23 предупреждения (19 без примера, 3 без «когда применять», 1
  короткое описание).
- Цели Cursor и Codex по-прежнему не делаются.
- План переведён в `done` по решению владельца (2026-12-01): всё, кроме
  релиза, выполнено; релиз 0.1.0 (тег и PyPI) не входит в закрытие и
  делается отдельно, когда владелец решит публиковать.

### Ревизия 2 — аудит против CLI-архитектуры (2026-11-29)

Основание: запрос пользователя «мы слегка переделали CLI-архитектуру после
написания плана». Редакция 1 не исполнялась (0/41 шагов), поэтому шаги
переписаны целиком, а не дополнены. Дефект плана — [[bug-skill-manager-plan-stale-vs-cli-architecture]].

| # | Находка в редакции 1 | Факт в коде (2026-11-29) | Что сделано в ревизии 2 |
|---|---|---|---|
| 1 | Нет фазы выноса: «todoc-скил-команды — тонкие обёртки» | Логика `skills *` — в `cli.py:534–935`; Этап 10 заявлял `skills_tree`, но не вынес ([[bug-skills-handlers-not-extracted-from-cli]]) | Фаза A: Задачи 1 (эталоны) и 3 (use-cases) до появления пакета |
| 2 | Контракт CLI не упомянут | 69 листовых команд, envelope v2, exit 0–6, aliases, `--if-hash`/`--if-plan-hash` | §1 и §3: контракт неизменен; эталоны без перегенерации |
| 3 | Имя — «lower-snake_case» | Стандарт и `NAME_RE` — kebab-case, ≤ 64 | §3 дословно по стандарту |
| 4 | `attach(skill, to)` копирует любой скил | `skills attach` ставит только диспетчер из `data/agent-skill/todoc`; витрина не монтируется | Задача 9: `attach` ставит переданный потребителем пакет |
| 5 | `install` без связи с `skills import` | `import`: `--src/--skill/--into/--vault/--preview/--adopt/--apply/--if-hash`, no-overwrite | Задача 8: семантика import дословно + аддитивный `update`; в CLI todoc не выставляется |
| 6 | Нет plan/apply и CAS | `plan_hash = selection_key(...)` в import/attach/doctor | Задачи 1 и 12: формулы остаются в todoc, тесты формул |
| 7 | P15 не учтён | 10 кодов `skills.*`/`attach.exists` без записи в каталоге ([[bug-skills-error-codes-missing-guidance]]) | Задача 2 |
| 8 | Пакет «самодостаточен», но чем заменить зависимости — не сказано | Сканер использует `parse_markdown` (YAML-lite), `.todocignore`, `.config.json` | §4.3: порты `FrontMatterParser`, `IgnorePredicate`, `SectionMeta` |
| 9 | `index`/`reindex` — постоянное оглавление | P1: живой скан, без индекса скилов | `render_index` — по запросу, только в standalone; в todoc не подключается |
| 10 | Задача 8 охватывала todoc и session-mining | Правило типа plan: «один план = одна подсистема» | session-mining — во «Вне скоупа», отдельный план |
| 11 | Не учтены Tier D SDK и модульный реестр | `skills import/attach` вне SDK; `build_service` не вызывается | §2: явные исключения с причинами |
| 12 | Опечатка «разддел», нет ссылок, `status` и `tags` | — | Исправлено |

### Ревизия 3 — каскад, lock, фаза D и переоценка (2026-11-30)

Основание: обсуждение с пользователем — роли агентов и субагентов в
харнесах, тестирование скилов, интеграция с Claude Code, проверка каскадной
выдачи `skills tree`. Запрос: «добавь в план и переоценку сделай».
Шаги ревизии 2 не исполнялись (0 отмечено), поэтому правки вносятся в задачи
напрямую.

| # | Находка | Факт (2026-11-30) | Что сделано в ревизии 3 |
|---|---|---|---|
| 1 | Каскад «разделы → подраздел → скил» не работает | `--depth 1` пуст, `--depth 2` теряет `coding/` и `superpowers/`, счётчики неполные; диспетчер каскаду не учит; полный `tree` на демо — 41 400 байт JSON ([[bug-skills-tree-depth-hides-sections]]) | Задача 0 до эталонов; эталон `tree_sections` в Задаче 1; `TreeResult.folders` в Задаче 3; `fold_sections` в Задаче 6 |
| 2 | `install --update` молча затирал локальные правки | `expected_hash` = хеш цели защищает только от гонки между plan и apply, а правку от обновления источника не отличает | Задача 8: `lock.json` и трёхстороннее сравнение `base/local/upstream`, `conflicts`, `skills.update_conflict` |
| 3 | Ценность для Claude Code | Диспетчер отключает нативные возможности (повторное прикрепление после сжатия, `/имя`, `paths`, `context: fork`, `skills:` у субагентов, `/skill-doctor`). Нативный листинг 31 скила — около 5,2 тыс. символов описаний, дешевле нынешнего `tree` | Фаза D, Задача 14: режимы `copy/shim/dispatch`, `skillOverrides`, отчёт о бюджете листинга |
| 4 | Роли и наборы скилов | Связь везде описана со стороны роли: Claude `skills:`, OpenCode `permission.skill` (deny скрывает скил), Copilot `agents`/`handoffs`; Kilo на новой платформе отказался от папок `skills-{mode}` | Задачи 15 (роли), 16 (правила), 17 (включение и выключение, версии, варианты) |
| 5 | Тестирование скилов | Встроенного раннера в харнесах нет; ближе всех официальный плагин Anthropic skill-creator. Де-факто формат — `evals/evals.json` (agentskills.io); внешние раннеры: skillgrade, skilljack-evals, agent-skills-eval | Задача 18: проверка и хранение тестов и вариантов, экспорт и импорт отчётов, свой раннер не пишется |
| 6 | Многострочный YAML | Скилы Claude Code используют `description: >`, списки `paths`, вложенные `hooks`; YAML-lite их не читает | Открытое решение 2 |

**Переоценка.**

1. **Ценность по фазам.** В фазе A пользователь сразу заметит только
   Задачу 0; Задачи 1–3 — страховка контракта, без них перенос рискован. Фазы
   B и C — рефакторинг без нового поведения для пользователей todoc: их
   ценность — автономный пакет для session-mining и других проектов. Основная
   польза для пользователя появится в фазе D: монтирование в Claude Code и
   OpenCode/Kilo, роли.
2. **Критический путь:** 0 → 1 → 3 → 4–9, 11 → 12 → 13 → 14 → 15. Задача 2
   (guidance) независима и может идти параллельно с 1–3. Задача 10
   (`place`/`index`) на путь todoc не влияет: она нужна скилу
   `install-skill` из session-mining. Если session-mining к релизу не начат,
   Задачу 10 можно перенести в 0.2 без ущерба паритету.
3. **Относительный объём** (S/M/L, без сроков): 0 — M; 1 — M; 2 — S; 3 — L;
   4 — S; 5–7 — M; 8 — L (вырос из-за lock); 9 — S; 10 — M; 11 — M; 12 — L;
   13 — S; 14 — L (со spike); 15 — L; 16–18 — M.
4. **Рамка 0.1.0 остаётся узкой:** механика, каскад, lock. Фазу D в 0.1.0
   не тянуть: каждая цель-харнес — постоянная поддержка меняющихся форматов.
5. **Вердикт:** план исполним и разумен; ревизия 3 устраняет два дефекта,
   которые иначе попали бы в эталоны и в релиз (каскад и затирание правок),
   и задаёт направление развития без расширения 0.1.0.

**Открытые решения (за пользователем)** — решены в ревизии 4, см. ниже.

| # | Вопрос | Рекомендация | На что влияет |
|---|---|---|---|
| 1 | Где живёт пакет до 0.1.0: отдельный репозиторий (как в плане) или `packages/skill-manager/` в todoc | Монорепозиторий до выхода session-mining 0.1, затем выделение; тест «пакет не импортирует todoc» сохраняется | Пути фазы B, CI, Задача 12 (зависимость `path`/`git+…#subdirectory`) |
| 2 | Многострочный YAML во встроенном парсере пакета | Да: `>`/`|` и вложенные карты одного уровня только в standalone-парсере; todoc передаёт свой YAML-lite через порт — паритет сохраняется | Задача 5; импорт скилов Claude Code |
| 3 | `.skill-manager/` в ignore по умолчанию у todoc | Да: lock, профиль и варианты — служебные файлы, не документы | `adapters/filesystem/ignore.py`, `validate --all` |
| 4 | Кто владеет правилами: skill-manager (`rules/<name>/RULE.md`) или todoc (`doc_type: rules`, идея toggleable-rules) | Формат и проекция — в skill-manager; todoc читает правила как документы через адаптер; идею переформулировать | Задача 16 |
| 5 | Убрать дубль в ответе `skills tree` (`data.skills` и `data.root`, таблица в markdown) | Отдельным решением после Задачи 1: это смена формы ответа | Эталоны, клиенты JSON |
| 6 | Порядок фазы D и первые цели | 14 → 15 → 17 → 18 → 16; сначала Claude Code и OpenCode/Kilo | Детализация фазы D |

### Ревизия 4 — решения пользователя, монорепозиторий, выводы ресёрча (2026-11-30)

Основание: ответ пользователя на шесть открытых решений ревизии 3 («доработай
план») и ресёрч
[систем управления, валидации и тестирования скилов](../../.research/skill-management-validation-testing-landscape.md).
Шаги не исполнялись (0 отмечено), поэтому правки вносятся в задачи напрямую.

**Решения:**

| # | Вопрос | Решение | Что изменено |
|---|---|---|---|
| 1 | Где живёт пакет | `packages/skill-manager/` **в этом репозитории**; с первого коммита предусмотрено безболезненное выделение | Фазы, §1, §3, §4.4, новый §4.5 (инварианты I1–I9, триггер и рецепт выделения), Задачи 4, 11, 12, 13, DoD, риск «срастание» |
| 2 | Многострочный YAML во встроенном парсере | Да, только в автономном режиме; todoc остаётся на своём YAML-lite через порт | §2, Задача 5: `parse_front_matter` (с `>`/`\|`, списками, картами одного уровня) и `parse_yaml_lite` для паритета; `test_frontmatter.py` |
| 3 | `.skill-manager/` в ignore todoc по умолчанию | Нет | Исключение делает сам сканер пакета (I9, тест Задачи 5); риск про варианты в `.skill-manager/` |
| 4 | Владелец правил | Формат и генерация — skill-manager; todoc читает через адаптер | Задача 16: предусловие заменено решением; идею toggleable-rules переформулировать |
| 5 | Дубль данных в ответе `skills tree` | Убрать, но отдельным решением после Задачи 1 | §2: остаётся вне этого плана с явной отсылкой |
| 6 | Порядок фазы D | 14 → 15 → 17 → 18 → 16 (+19 последней); сначала Claude Code и OpenCode/Kilo | Вступление фазы D |

Дополнение (2026-11-30, после ревизии 4): по решению пользователя CI в
репозитории нет и не будет — `.github/workflows/tests.yml` удалён, проверка
выделяемости вместо job CI — локальный `tools/check_isolated.py` пакета.

Примечание к решению 3: в ревизии 3 рекомендация была «да»; принято «нет»,
потому что служебный каталог — забота пакета (I9), а правило в ignore
todoc не защитило бы автономный режим.

**Выводы ресёрча, внесённые в план:**

| # | Вывод | Где в плане | Входит в 0.1.0 |
|---|---|---|---|
| 1 | Проверка спецификации у skills-ref и `claude plugin validate` шире нашей | Задача 5: `strict=True`, коды `skills.long_compatibility`, `bad_metadata`, `bad_allowed_tools`, `long_body`, `missing_reference` | да |
| 2 | `skills check` у vercel — сухой прогон обновления | Задача 8: `check_updates`; Задача 11: команда `check` | да |
| 3 | Блок скилов в AGENTS.md (OpenSkills, SkillPort); evals Vercel: индекс в AGENTS.md 100 % против 53–79 % у скилов | Задача 10: `fmt="agents-md"`, `splice_block` | да |
| 4 | SARIF для внешних систем проверки (Cisco, eval-harness) | Задача 11: `validate --format sarif` | да |
| 5 | Четыре состояния видимости (`skillOverrides`) и их аналоги в OpenCode и Codex | Задача 14: `visibility` в профиле и проекция в цели | нет (фаза D) |
| 6 | Наборы срабатывания и `skill-used` / `not-skill-used` (promptfoo) | Задача 18: `triggers.json`, экспорт `promptfoo` | нет |
| 7 | Сканеры безопасности — сигнал, а не ворота | Задача 19: адаптер внешних сканеров, `LockEntry.scans` | нет |
| 8 | Детерминированный линт качества (Tessl review, agnix) | Задача 19: `validate --lint` | нет |
| 9 | Общий каталог `.agents/skills/` | Вступление фазы D: цель после Claude Code и OpenCode/Kilo | нет |
| 10 | Свой реестр, раннер, сканер, LLM-судья | §2: «не делаем совсем» | — |

**Исправление фактов ревизии 3:** команды `/skill-doctor` в Claude Code нет —
неиспользуемые скилы против их стоимости в контексте показывает `/doctor`
(исправлено в Задаче 14; таблица ревизии 3 оставлена как была).

**Переоценка после ревизии 4.**
1. Монорепозиторий упрощает фазы B–C: не нужен отдельный репозиторий до
   релиза, эталоны и пакет меняются в одном PR; цена — дисциплина границ,
   которую держат автоматические проверки (I2–I4, I6, I8) и `tools/check_isolated.py`.
2. Объём: Задача 4 — S → M (граница и проверка выделяемости); Задача 5 — M (строгие
   проверки и многострочный парсер добавляют тесты, но не меняют
   архитектуру); Задачи 8, 10 и 11 — без изменения размера; Задача 19 — M.
3. Критический путь прежний: 0 → 1 → 3 → 4–9, 11 → 12 → 13 → 14 → 15.
4. Открытых решений, блокирующих фазу A, нет. Перед фазой D: переформулировать
   идею toggleable-rules (решение 4) и решить вопрос дубля в `skills tree`
   (решение 5).

## Связанные планы

- [skills-vault-implementation.md](../../../todoc/archive/plan/skills-vault-implementation.md) (`doc:plan-skills-vault`, done) —
  todoc-сторонний план хранилища скилов и **источник логики** пакета.
- [folder-config-implementation.md](../../../todoc/archive/plan/folder-config-implementation.md) — `.config.json` разделов:
  источник `SectionMeta` и запросов по алиасам.
- [agent-flow-queue-implementation.md](../../../todoc/archive/plan/agent-flow-queue-implementation.md) — привязки к флоу,
  элементы очереди `kind: skill`.
- [multi-project-workspace.md](../../../todoc/archive/plan/multi-project-workspace.md) — мульти-проектное пространство,
  соответствует модели трёх репозиториев (§12 идеи).
- [action-logging-implementation.md](../../../todoc/archive/plan/action-logging-implementation.md) — трасса вызовов CLI,
  `skills attach/import` в списке write-команд.
- [ideas/toggleable-rules.md](../../../todoc/archive/ideas/toggleable-rules.md) (captured) — отключаемые правила
  харнеса; переформулировать под решение 4 ревизии 4 (формат — в skill-manager) до Задачи 16.
- [bugs/bug-skills-tree-depth-hides-sections.md](../../../todoc/bugs/archive/bug-skills-tree-depth-hides-sections.md) —
  каскад `skills tree`, исправляется Задачей 0.
- [.research/skill-management-validation-testing-landscape.md](../../.research/skill-management-validation-testing-landscape.md) —
  ресёрч конкурентов: что взять и что улучшить (основание ревизии 4).

**Идея-спека:** [ideas/context-marking-and-session-mining.md](../../../session-mining/ideas/context-marking-and-session-mining/context-marking-and-session-mining.md) §11.7–11.9, §12.
