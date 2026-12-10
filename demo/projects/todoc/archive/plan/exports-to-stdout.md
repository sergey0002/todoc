---
id: "doc:projects/todoc/archive/plan/exports-to-stdout.md"
title: "Волна 1: Выгрузки печатаются прямо в ответ, папок с выгрузками больше нет"
doc_type: plan
lang: ru
created: 2026-12-08
updated: 2026-12-09
status: done
status_basis: "Да, закрыть обе (рекомендую)"
wave: 1
roadmap: doc:projects/todoc/plan/roadmap-agent-code-orientation.md
depends_on_waves: []
tags: ["plan", "wave", "interop", "exports", "cli"]
related: ["[[roadmap-agent-code-orientation]]", "[[agent-friendly-product-spec]]", "[[architecture-spine]]"]
---

# Волна 1: Выгрузки печатаются прямо в ответ, папок с выгрузками больше нет — план реализации

> **Резюме волны для занятого человека (без погружения в контекст):**
> - **Суть простыми словами:** выгрузка словаря, флоу и правил во внешние форматы сразу печатается в ответ команды, а в файл пишется только по явному пути вне базы знаний; папки с готовыми выгрузками и их отдельный вид документа удаляются.
> - **Зачем делаем сейчас:** решение владельца уже принято; копии выгрузок в базе устаревают и путают агента; это самая маленькая волна, и она освобождает следующие волны от лишних документов.
> - **Что получим на выходе:** выгрузка без флага записи возвращает текст в ответе; попытка записать выгрузку внутрь базы знаний отклоняется понятной ошибкой с подсказкой; в базе нет ни одной папки с выгрузками, ссылки на них переписаны.
> - **Чего в этой волне ТОЧНО НЕ делаем:** новые форматы выгрузки (OpenSpec и Spec Kit — волна 17) и перестройку папок (волна 2); форма ответа выгрузки остаётся прежней, на неё опираются следующие волны.

> **Исполнителю (агенту):** план самодостаточен — читай его, а не историю сессии.
> Работай по задачам сверху вниз; шаги отмечаются чекбоксами (`- [ ]`) в том же
> коммите, который делает шаг. Начинай всегда с первого неотмеченного.

**Цель:** `todoc interop export` перестаёт создавать документы в базе: без `--write` — артефакт в ответе (`data.result.artifact`), с `--write` — сырой артефакт в файл только вне корня базы; папки `exports/`, тип `export` и правило `fm-export` удалены, ссылки переписаны.
**Спека:** задача 0 плана [agent-friendly-product-spec](../../plan/agent-friendly-product-spec.md) (критерий успеха 9); карточка волны 1 дорожной карты [roadmap-agent-code-orientation](../../plan/roadmap-agent-code-orientation.md); решение владельца «нет папок `exports`: `interop export` печатает в ответ, `--write` — только вне базы или по явному пути».
**Стек:** Python 3.11, `click`, `pytest`; без новых зависимостей.

## 1. Критерии успеха

1. `todoc interop export --root demo --kind rasa --output json` без `--write` возвращает `data.result.artifact` (YAML Rasa) — форма ответа байт в байт прежняя.
2. `--write` с путём внутри любого корня базы (`--root`) отклоняется кодом `interop.write_inside_dataset` (выход 2) с подсказкой из каталога; путь вне базы — предпросмотр с `plan_hash`, затем `--apply` пишет **сырой** артефакт (без front matter) атомарно.
3. `find demo -type d -name exports` пусто; `demo/.todoc/doc_types/export/` и правило `fm-export` удалены; `validate --root demo --all` = 0, `tools/linkcheck.py` — 0 битых.
4. Коды `interop.write_outside_exports` и `interop.target_not_derived` нигде не выдаются; записи `diagnostic_code`, справочники и счётчики перегенерированы (`gen_code_docs all --check` = 0).

### Аудит покрытия источников

| Источник | Пункт | Где покрыт | Статус |
|---|---|---|---|
| Карточка волны 1 | выгрузка без флага записи возвращает текст в ответе | Задача 1 (тест-контракт), критерий 1 | покрыт |
| Карточка волны 1 | запись внутрь базы отклоняется понятной ошибкой | Задача 1 | покрыт |
| Карточка волны 1 | в базе нет папок с выгрузками, ссылки переписаны | Задача 2 | покрыт |
| Карточка волны 1 | удалить вид документа выгрузки | Задача 2 | покрыт |
| Карточка волны 1, шов | ответ выгрузки — `data.result.text` | Задача 1: остаётся `data.result.artifact` | покрыт с поправкой: по [[architecture-spine#ad-cli-additive\|AD-10]] форма ответа не меняется, ключ уже существует; паспорт волны и задача 0 исправлены (§8) |
| Карточка волны 1, шов | `interop.write_inside_dataset` в семействе `interop.*` с подсказкой | Задача 1 | покрыт |
| Задача 0 плана | тест-контракт: stdout, отказ внутри базы, запись вне базы | Задача 1 | покрыт |
| Задача 0 плана | убрать `_export_target` и ограничение `exports/`, help, справочник генератором | Задачи 1, 3 (в коде функция называется `_is_exports_path`) | покрыт |
| Задача 0 плана | удалить `projects/todoc/exports/rasa-glossary.md`, 4 файла `shop-demo/exports/`, тип `export` | Задача 2 | покрыт |
| Задача 0 плана | переписать ссылки: HOME и README todoc и shop-demo, `state/13`, `state/19`, howto, спека `interop-trace`, `references/cli/interop.md`, `references/agent-contract.md`, упоминания в двух планах | Задачи 2, 3 | покрыт; `agent-contract.md` сверен — упоминаний выгрузок нет (только `export TODOC_SESSION_ID`), правка не нужна |
| Матрица коллизий карты | волна 1 трогает в `cli.py` лишь выгрузку | Задача 1 | покрыт |
| Матрица коллизий карты | генератор фактов — волна 1 лишь перегенерирует справочник | Задача 3 | покрыт |
| Матрица коллизий карты | волна 1 удаляет тип и правило `export` | Задача 2 | покрыт |
| Матрица коллизий карты | волна 1 правит `state/13` и `state/19` | Задача 2 | покрыт |
| [[architecture-spine#ad-diagnostic-families\|AD-9]] | новый код с подсказкой в том же коммите и тестом | Задача 1 | покрыт |
| [[architecture-spine#ad-cli-additive\|AD-10]] | командная строка — только добавлением; форма ответов не меняется | Задача 1: опции не добавляются и не удаляются, ключи ответа прежние; меняется только допустимое место `--write` (решение владельца) | покрыт |
| Решение владельца (запрос 9, [[agent-friendly-product-spec#p-rules-only-with-code-map\|П9]]c) | `--write` — только вне базы или по явному пути | Задача 1 | покрыт |
| Найдено при сборе | открытый [[bug-stale-result-summary-only]] воспроизводится на `exports/rasa-glossary.md` | Задача 2: в баг-репорт — пометка и новое воспроизведение на сгенерированном описании модуля (`code/*.md`, тоже с `derived_from`) | покрыт |
| Найдено при сборе | руководство `core/guides/python-api-for-agents.md` обещает `derived_from` у выгрузок | Задача 2 | покрыт |
| Найдено при сборе | требование `requirement:todoc-interop-trace-002` и сценарий дрейфа выгрузки в спеке | Задача 2 | покрыт |

## 2. Вне скоупа

- Новые виды выгрузки (`openspec`, `speckit`) и `interop import` — волна 17 ([[agent-friendly-product-spec#p-plans-beyond-openspec|П19]], У9).
- `docs flow render --write` (витрина `flow_doc` внутри базы) — другая команда, не меняется; тесты, где она пишет в `exports/view.md` временного датасета, не трогаются.
- Тесты `tests/unit/test_sync.py` и `tests/unit/test_sync_foundations.py` объявляют свой тип `export` во временном датасете как пример сгенерированного типа — они не зависят от демо и не меняются.
- Строки журналов прошлых планов и архивные документы (`archive/…`, `bugs/archive/bug-105…`, §8 плана `code-documentation-sdd`) — история, не переписывается.
- Перестройка папок и `allowed_doc_types` — волна 2.

## 3. Глобальные ограничения

- Командная строка меняется только добавлением; ключи конверта и форма ответов прежние ([[architecture-spine#ad-cli-additive|AD-10]], [[adr-cli-first]]).
- Новый код диагностики — в семействе `interop.*`, запись в `src/todoc/data/guidance/ru.json` и тест в том же коммите ([[architecture-spine#ad-diagnostic-families|AD-9]], [[adr-guidance-p15]]).
- Запись в базу — только через предпросмотр → `--apply` (`--if-hash`); писатели не запускать параллельно.
- Покрытие ветвей изменённых модулей не ниже текущего; полный `pytest` зелёный; `validate --root demo --all` = 0; `tools/linkcheck.py` — 0 битых; `gen_code_docs all --check` и `counters --check` = 0; `stale --root demo --project todoc` = 0; `git diff --check` чист.
- Ответ пользователю и тексты документов — по-русски; в коде — английские docstring по образцу соседей.

## 4. Архитектура и файловая карта

Выгрузка остаётся чистой функцией записи (`interop.py`), команда — тонкой обёрткой. Ветвь «без
`--write`» не меняется. Ветвь «с `--write`» вместо документа `doc_type: export` в базе пишет сырой
артефакт во внешний файл: путь разрешается от текущего каталога (как `--save-plan` и `--log-file`),
проверка «не внутри ни одного корня базы» — общей функцией `is_within_root`, запись — `atomic_write`.
Внешний файл не попадает в историю и индекс; перезапись существующего файла защищена хэшем в
`plan_hash` (как сейчас). Документного обёртывания (`build_export_doc`) больше нет.

- `src/todoc/cli.py:4086-4162` — команда `interop export`, удалить `_is_exports_path`; импорт `build_export_doc` (строка 46).
- `src/todoc/application/interop.py:295-322` — удалить `build_export_doc`; докстроку модуля поправить.
- `src/todoc/data/guidance/ru.json` — запись `interop.write_inside_dataset`.
- `demo/.todoc/doc_types/export/`, `demo/.todoc/rules/document-rules.json` (правило `fm-export`).
- `demo/projects/todoc/exports/`, `demo/projects/shop-demo/exports/` — удалить.
- Документы и записи со ссылками — задача 2; сгенерированное — задача 3.

### Швы прямой совместимости (Forward Seams)

| Шов | Для какой волны | Что закладываем сейчас | Чего не строим |
|---|---|---|---|
| Ответ выгрузки `data.result.artifact` + `anchors` | 16 (виды `openspec`, `speckit`; многофайловая выгрузка — список `{path, content}` рядом) | ключи ответа не меняются; новые виды добавят поля, не трогая эти | новые виды |
| `--write` только вне базы | 16 (`--write <каталог вне базы>` для многофайловой выгрузки) | одна функция проверки места записи и атомарной записи во внешний путь | запись каталога |
| Код `interop.write_inside_dataset` | 16, 2 | семейство `interop.*` с подсказкой | — |
| Нет типа `export` | 2 (`allowed_doc_types` описателей папок) | в реестре нет вида, которому нужна папка | — |

### Дельты живых документов

| Документ | Дельта | Что меняется |
|---|---|---|
| `demo/projects/todoc/state/19-interop-exports.md` | MODIFIED | раздел «Команда»: `--write` — сырой артефакт вне базы, `interop.write_inside_dataset`; убраны `exports/`, `doc_type: export`, `derived_from`-дрейф выгрузок и «Витрины демо» в «Реестр типов и демо»; принцип «запись — единственная истина» остаётся |
| `demo/projects/todoc/state/13-demo-dataset.md` | REMOVED | строка таблицы «Экспорты (`exports/`)» |
| `demo/projects/todoc/specs/interop-trace/spec.md` | MODIFIED | req-002: «`--write` SHALL писать сырой артефакт только вне корня базы (`interop.write_inside_dataset`)»; сценарий «правка flow после `--write` → `stale`» — REMOVED |
| `demo/projects/todoc/records/requirements/todoc-interop-trace-002.json` | MODIFIED | `title`, `statement`, `source_anchor` под новый заголовок req-002; `acceptance` — новые тесты задачи 1 |
| `demo/projects/todoc/user/howto/interop-export.md` | MODIFIED | шаг 3: запись в файл вне базы, пример с путём `/tmp/…` |
| `demo/projects/todoc/references/cli/interop.md`, `references/diagnostics.md`, `records/cli_commands/interop-export.json`, `records/diagnostics/interop-*.json` | MODIFIED / REMOVED / ADDED | перегенерация (задача 3): help `--write`; записи двух старых кодов удаляются, новая — с `cause`/`fix` |
| `README.md` (корень), `demo/projects/todoc/README.md`, `demo/projects/todoc/HOME.md`, `demo/projects/shop-demo/HOME.md` | MODIFIED | строки про `exports/` и `doc_type: export` |
| `demo/projects/core/guides/python-api-for-agents.md` | MODIFIED | §19: выгрузки не пересобираются в базе и не несут `derived_from`; `check_drift` — только витрины `flow_doc` |
| `demo/projects/todoc/plan/web-panel-php-js-over-cli.md` | MODIFIED | примеры `exports/` (строки 532, 600, 911, 978) → `references/` и `code/*.md` |

## 5. Задачи

### Задача 1: `interop export --write` пишет только вне базы

**Файлы:**
- Modify: `src/todoc/cli.py:46` (импорт), `src/todoc/cli.py:4086-4162` (`interop_export`, удалить `_is_exports_path`)
- Modify: `src/todoc/application/interop.py:1-10` (докстрока модуля), `src/todoc/application/interop.py:295-322` (удалить `build_export_doc`)
- Modify: `src/todoc/data/guidance/ru.json` (новый код)
- Test: `tests/cli/test_cli_interop.py` (фикстура `_init_interop` строки 74-86 без типа и правила `export`; заменить тесты строк 182-258 и 295-337), `tests/unit/test_interop.py:199,321-…` (удалить `test_build_export_doc_front_matter_and_body` и импорт), `tests/cli/test_cli_contract.py:173` (путь `--write` → вне `tmp_path`), `tests/unit/test_guidance_interop_codes.py` (новый)

**Интерфейсы:**
- Consumes: `is_within_root(root: Path, candidate: Path) -> bool` и `atomic_write(path: Path, content: str | bytes, *, exclusive: bool = False) -> None` из `todoc.adapters.filesystem.scanner`; `resolve_roots`, `_single_context`, `_interop_artifact`, `_cas_precondition`, `selection_key` — как сейчас.
- Produces: ответ без `--write` — прежний `{kind, record_id, id, artifact, anchors}`; предпросмотр с `--write` — `{path, plan: {target_path, expected_hash, new_hash}, plan_hash, preview: true, applied: false}`; запись — `{kind, id, written, hash, plan_hash, applied: true, derived_from}` (`written` — абсолютный путь, `derived_from` — число якорей, как раньше); отказ — `TodocError(..., EXIT_USAGE, "interop.write_inside_dataset")`.

- [x] **Шаг 1: падающие тесты** в `tests/cli/test_cli_interop.py`:
  - `test_export_without_write_shape_unchanged` — `--kind asl --id flow:checkout`: ключи `data.result` ровно `{"kind","record_id","id","artifact","anchors"}`, `'"StartAt": "start"' in artifact`;
  - `test_write_inside_dataset_refused` — `--write tasks/x.yml` при `cwd=tmp_path` (корень базы), `--write <tmp_path>/exports/x.md` и `--write <tmp_path>/.todoc/x` → выход 2, код `interop.write_inside_dataset`, файлы не созданы;
  - `test_write_outside_dataset_preview_then_apply` — корень базы `tmp_path/"kb"`, цель `tmp_path/"out"/"asl-checkout.json"`: предпросмотр не создаёт файл и даёт `plan_hash`; `--apply --if-hash <hash>` пишет файл, его текст равен `artifact` из ответа без `--write` (без `---`), `written` — абсолютный путь; `validate --all` = 0, в индексе базы нового документа нет;
  - `test_write_outside_overwrites_with_cas` — второй `--apply` со старым `--if-hash` после ручной правки файла → `write.hash_mismatch`; с новым хэшем — перезапись;
  - удалить `test_write_only_inside_exports`, `test_write_creates_derived_doc_and_is_fresh`, `test_write_overwrites_derived_target_and_refuses_manual_file`, `test_stale_sees_drift_after_record_edit`, `test_written_export_is_valid_doc_with_export_type`, `test_generated_view_move_preserves_regenerated_payload`, `test_write_accepts_project_exports_folder`; `test_generated_export_preview_is_read_only_and_stale_hash_is_rejected` переписать на путь вне базы.
  - `tests/unit/test_guidance_interop_codes.py`: каждый код `interop.*`, выдаваемый в `src/todoc/cli.py` и `src/todoc/application/interop.py` (поиск `"interop\.[a-z_]+"`), есть в `ru.json` с непустым `hint` (по образцу `tests/unit/test_guidance_project_codes.py`).
- [x] **Шаг 2: убедиться, что тесты падают**
  Run: `.venv/bin/python -m pytest tests/cli/test_cli_interop.py tests/unit/test_guidance_interop_codes.py -q`
  Expected: FAIL — `interop.write_outside_exports` вместо `interop.write_inside_dataset`; нет подсказки в каталоге.
- [x] **Шаг 3: реализовать** в `interop_export`: путь `Path(write_path).expanduser()`, относительный — от `Path.cwd()`, затем `.resolve()`; для каждого корня из `resolve_roots(_effective_roots(roots))` — `is_within_root(root, target)` → `TodocError("--write пишет только вне базы знаний: …", EXIT_USAGE, "interop.write_inside_dataset")`; `expected_hash = file_hash(target)` если файл есть; `content = artifact` (с завершающим `\n`); `plan_hash = selection_key([ctx.dataset_id, {"target_path": str(target), "expected_hash": …, "new_hash": …}])`; при `--apply` — сверка `if_hash`, повторная сверка `expected_hash` с файлом прямо перед записью (`write.hash_mismatch`), `target.parent.mkdir(parents=True, exist_ok=True)`, `atomic_write(target, content)`; `ctx.ensure_index()` и `next_actions` со `stale` убрать. Удалить `_is_exports_path`, `build_export_doc` и его импорт. Help `--write`: «Файл вне базы знаний (путь от текущего каталога); без него артефакт печатается в ответ». Докстрока команды — то же.
  Запись `ru.json`: `"interop.write_inside_dataset": {"hint": "Выгрузка не хранится в базе знаний: уберите --write, чтобы получить текст в ответе, или укажите файл вне корня базы (например, /tmp/<имя>).", "skills": ["docs/todoc-docs"], "docs": ["doc:projects/todoc/user/howto/interop-export.md"]}`.
- [x] **Шаг 4: тесты проходят**
  Run: `.venv/bin/python -m pytest tests/cli/test_cli_interop.py tests/unit/test_interop.py tests/cli/test_cli_contract.py tests/unit/test_guidance_interop_codes.py tests/cli/test_cli_coverage_gaps.py -q`
  Expected: PASS; `rg -n "write_outside_exports|target_not_derived|_is_exports_path|build_export_doc" src tests` — пусто.
- [x] **Шаг 5: коммит** `feat(interop): --write only outside the dataset, raw artifact; interop.write_inside_dataset (wave 1, task 1)`.

### Задача 2: удалить выгрузки из базы и переписать ссылки

**Файлы:**
- Delete: `demo/projects/todoc/exports/rasa-glossary.md`; `demo/projects/shop-demo/exports/{asl-order-placement,dmn-account-blocked-v1,dmn-gateway-down-v1,dmn-no-funds-v1}.md`; `demo/.todoc/doc_types/export/` (`type.json`, `prompts/edit.md`)
- Modify: `demo/.todoc/rules/document-rules.json` (удалить правило `fm-export`)
- Modify: `demo/projects/todoc/HOME.md:475`, `demo/projects/todoc/README.md:50,75`, `demo/projects/shop-demo/HOME.md:19-21`, `README.md:134`
- Modify: `demo/projects/todoc/state/19-interop-exports.md`, `demo/projects/todoc/state/13-demo-dataset.md:52`
- Modify: `demo/projects/todoc/specs/interop-trace/spec.md:32-49`, `demo/projects/todoc/records/requirements/todoc-interop-trace-002.json`
- Modify: `demo/projects/todoc/user/howto/interop-export.md:10,40-45`
- Modify: `demo/projects/core/guides/python-api-for-agents.md:196-198`
- Modify: `demo/projects/todoc/plan/web-panel-php-js-over-cli.md:532,600,911,978`
- Modify: `demo/projects/todoc/bugs/bug-stale-result-summary-only.md` (пометка + новое воспроизведение)
- Test: `tests/unit/test_demo_exports_removed.py` (новый)

**Интерфейсы:**
- Consumes: поведение задачи 1 (тексты описывают его).
- Produces: демо без `exports/` и типа `export`; ссылки целы.

- [x] **Шаг 1: падающий тест** `tests/unit/test_demo_exports_removed.py`: в `demo/` нет каталогов `exports`; нет `demo/.todoc/doc_types/export`; в `document-rules.json` нет правила с `assign.doc_type == "export"`; ни один `*.md` вне `archive/` и `bugs/archive/` в `demo/projects` не содержит `doc_type: export` в front matter.
- [x] **Шаг 2: тест падает** — `.venv/bin/python -m pytest tests/unit/test_demo_exports_removed.py -q` → FAIL.
- [x] **Шаг 3: удалить файлы** (`git rm`), правило `fm-export` и тип; затем `TODOC_PROJECT=todoc tools/todoc sync --apply --root demo --project todoc <удалённые пути> --output json` (и `--project shop-demo` для своих путей) — `ok: true`.
- [x] **Шаг 4: переписать тексты** по таблице «Дельты живых документов» (§4): ссылки на удалённые файлы убрать; фразы о `exports/`, `doc_type: export`, `derived_from` выгрузок — заменить описанием задачи 1. В [[bug-stale-result-summary-only]] добавить абзац «2026-12-08: выгрузки удалены волной 1; воспроизведение — на `code/application/interop.md` (тоже `derived_from`)» и проверить, что `stale` по нему даёт ту же асимметрию; исходные строки бага не переписывать. Строки журналов прошлых планов не трогать. После правок — `sync --apply` по списку файлов.
- [x] **Шаг 5: проверки**
  Run: `.venv/bin/python -m pytest tests/unit/test_demo_exports_removed.py -q`; `tools/todoc validate --root demo --all --output json`; `.venv/bin/python tools/linkcheck.py`; `rg -n "exports/" demo/projects --glob '!**/archive/**' --glob '!**/.todoc/**'`
  Expected: PASS; 0 диагностик; 0 битых; `rg` находит только строки журналов прошлых планов и исследование `.research/agent-friendly-product-spec-formats.md` (там `exports` — внешние форматы, не папка базы).
- [x] **Шаг 6: коммит** `chore(demo): remove exports folders and export doc type, rewrite links (wave 1, task 2)`.

### Задача 3: перегенерировать факты, закрыть волну

**Файлы:**
- Modify (генерация): `demo/projects/todoc/records/cli_commands/interop-export.json`, `demo/projects/todoc/references/cli/interop.md`, `demo/projects/todoc/references/diagnostics.md`, `demo/projects/todoc/code/application/interop.md`, `demo/projects/todoc/code/root/cli.md`, счётчики README
- Delete: `demo/projects/todoc/records/diagnostics/interop-write-outside-exports.json`, `demo/projects/todoc/records/diagnostics/interop-target-not-derived.json` (их удаляет генератор)
- Create: `demo/projects/todoc/records/diagnostics/interop-write-inside-dataset.json` (генератор + ручные `cause`/`fix`)
- Modify: `demo/projects/todoc/plan/agent-friendly-product-spec.md` (задача 0 — чекбоксы, §8), `demo/projects/todoc/plan/roadmap-agent-code-orientation.md` (паспорт волны 1)

**Интерфейсы:**
- Consumes: задачи 1 и 2.
- Produces: справочники и записи совпадают с кодом; волна 1 `done` в карте.

- [x] **Шаг 1:** `env PYTHONPATH=src:packages/skill-manager/src:packages/session-mining/src .venv/bin/python tools/gen_code_docs.py all` (пишет и синхронизирует), затем в новой записи `diagnostic_code:todoc-interop-write-inside-dataset` заполнить `cause` («`--write` указывает внутрь корня базы знаний: выгрузки в базе не хранятся») и `fix` («уберите `--write` — текст придёт в ответе; или укажите файл вне базы»); `sync --apply`.
- [x] **Шаг 2:** `gen_code_docs.py all --check` и `counters --check` → 0; `rg -n "write_outside_exports|target_not_derived" demo/projects --glob '!**/archive/**'` → только строки журналов.
- [x] **Шаг 3: полный гейт** — `pytest` целиком (через фоновый процесс с логом, ~11 мин) зелёный; `validate --root demo --all` = 0; `linkcheck` 0; `stale --root demo --project todoc` = 0; `plan portfolio --doc-type 'plan|idea|after_plan|roadmap'` — карточки чисты; `git diff --check`.
- [x] **Шаг 4:** отметить чекбоксы задачи 0 в `agent-friendly-product-spec.md` и строку §8; в карте — `Статус волны: done (план: [[wave-01-exports-to-stdout]])`; этот план — `status: done` только по фразе владельца.
- [x] **Шаг 5: коммит** `docs(wave-1): regenerate facts, close wave 1 (task 3)`.

## 6. Definition of Done

- Все шаги задач 1–3 отмечены; критерии успеха 1–4 выполнены и проверены командами.
- Полный `pytest` зелёный; покрытие ветвей `cli.py`/`interop.py` не ниже прежнего.
- `validate --root demo --all` = 0; `tools/linkcheck.py` — 0 битых; `stale --root demo --project todoc` = 0.
- `gen_code_docs all --check` = 0, `counters --check` = 0; у нового кода есть подсказка и запись `diagnostic_code` с `cause`/`fix`.
- `plan portfolio`: у плана `wave_cards_lint` без `missing` и `jargon`, нет `file_collisions` и `duplicate_assignments`.

## 7. Риски и митигации

| Риск | В×В | Митигация | Владелец |
|---|---|---|---|
| Внешние сценарии пишут `--write exports/…` относительно корня | С×С | понятный отказ `interop.write_inside_dataset` с подсказкой; howto и справочник обновлены в той же волне | исполнитель задачи 1 |
| Относительный путь `--write` теперь считается от текущего каталога, а не от корня | С×Н | тест с `cwd` внутри базы → отказ; help и howto говорят «путь от текущего каталога» | исполнитель задачи 1 |
| [[bug-stale-result-summary-only]] теряет пример воспроизведения | Н×С | новое воспроизведение на `code/*.md` в задаче 2 | исполнитель задачи 2 |
| Удаление типа ломает документ, который где-то ещё объявляет `doc_type: export` | Н×С | тест задачи 2 и `validate --all` = 0 | исполнитель задачи 2 |
| Перегенерация задевает чужие справочники | Н×Н | `--check` до и после; дифф только в interop и счётчиках | исполнитель задачи 3 |

## 8. Прогресс и отклонения

- `2026-12-08` — план создан скилом `bmad-wave-plan` по карточке волны 1 и задаче 0 плана `agent-friendly-product-spec`. Сверено с кодом: `interop_export` (`cli.py:4086`), проверка `_is_exports_path` (в задаче 0 названа `_export_target`), `build_export_doc` (`interop.py:295`), ответ без `--write` уже несёт `data.result.artifact`. Поправка источника: шов карточки «`data.result.text`» противоречит [[architecture-spine#ad-cli-additive|AD-10]] (форма ответа не меняется) — по иерархии «правила > AD > карта > план» остаётся `artifact`; паспорт волны 1 и задача 0 исправлены. Решение исполнения из решения владельца: `--write` пишет сырой артефакт (без front matter): вне базы `derived_from` и `stale` не работают. `references/agent-contract.md` упоминаний выгрузок не содержит. Идея `agent-code-orientation` уже покрыта планом `agent-friendly-product-spec` (этот план детализирует его задачу 0), поэтому `plan bind` не выполняется — иначе двойное назначение. `plan portfolio`: единственное пересечение файлов — `src/todoc/data/guidance/ru.json` с планом `code-documentation-sdd`; тот план поглощён (`agent-friendly-product-spec`, закрытие ждёт фразы владельца) и не исполняется, правки независимы (новая запись каталога) — зависимость не нужна. Ворота готовности: PASS.
- `2026-12-08` — исполнение задач 1–2. Отклонения от плана: (1) подсказки в `ru.json` добавлены всем
  десяти кодам `interop.*`, а не одному: тест задачи 1 требует подсказку у каждого выдаваемого кода, а в
  каталоге не было ни одной; (2) `references/agent-contract.md` всё же упоминал `exports/*` в границах прямой
  правки — заменено на справочники `references/` и `docs flow render --write`; (3) сценарий спеки «дрейф
  экспорта» заменён двумя сценариями (отказ внутри базы и запись вне базы), а не просто удалён — у
  требования с кодом ошибки должен быть сценарий отказа ([[agent-friendly-product-spec#p-intake-audit-fixes|П24]]); (4) путь `--write`, указывающий на каталог,
  отклоняется `usage.error`. [[bug-stale-result-summary-only]] воспроизведён на `code/application/interop.md`.
- `2026-12-08` — задача 3 исполнена, волна 1 закрыта (статус плана — по фразе владельца). Отклонения: (1) генератор фактов
  append-only — записи `diagnostic_code` двух убранных кодов не удаляются, а получают `facts.removed: true` и
  выпадают из справочника `references/diagnostics.md`; (2) факты шести модулей изменились (`loc`, тесты), их описания
  `code/{application/interop,application/move,output/guidance,root/cli,root/init,root/service}.md` сверены с записями и
  переякорены (`stale --reanchor`), из `interop.md` убран `build_export_doc`, из `cli.md` — два убранных кода; (3) счётчик
  типов в `tests/unit/test_demo_prompts_policy.py` 74 → 73 (удалён тип `export`). Полный `pytest`: 3212 passed, 7 skipped.
