---
id: "doc:projects/todoc/archive/plan/folderize-implementation.md"
title: "Превращение документа или записи в папку-домен todoc folderize"
doc_type: plan
lang: ru
created: 2026-12-02
updated: 2026-12-08
status: done
status_basis: "Подтверждено пользователем до введения поля status_basis (2026-12-03); основание — в истории PR и сессий"
covers: ["doc:projects/todoc/archive/ideas/entity-to-folder.md"]
tags: ["plan", "folderize", "folder", "config", "move", "records", "within", "cli"]
related: ["[[entity-to-folder]]", "[[docs-move-implementation]]", "[[doc:folder-config-idea]]", "[[agent-contract]]", "[[constitution.md]]"]
derived_from: ["projects/todoc/archive/ideas/entity-to-folder.md#section:Предложение@sha256:36748ea2f3edca7335ef0e8cb8d962fbe75c116a4586627c77936412e4b1f12c"]
---

# Превращение документа или записи в папку-домен `todoc folderize` — план реализации

> **Исполнителю (агенту):** план самодостаточен — читай его, а не историю сессии.
> Работай по задачам сверху вниз; шаги отмечаются чекбоксами (`- [ ]`) в том же
> коммите, который делает шаг. Начинай всегда с первого неотмеченного.
> Каждая задача — отдельный PR в `master` после полного гейта. Закрытие плана и идеи — только по явной фразе пользователя.

**Суть простыми словами:** одна команда превращает разросшуюся идею, план или задачу в папку с тем же именем: сам файл ложится внутрь, рядом появляется описание папки, все ссылки на файл и из него продолжают работать. Сначала показываем, что изменится, записываем только по подтверждению, одним шагом можно откатить.
**Зачем сейчас:** вокруг крупных идей копятся планы, исследования и задачи, разбросанные по разным корневым папкам; ручное разворачивание в папку ломает ссылки и стоит агенту десятка шагов.
**Что получим на выходе:** команду `todoc folderize` с предпросмотром, защищённой записью и откатом; поиск записей внутри папки (`records list/query --within`); обновлённые скилы и документацию.
**Чего ТОЧНО НЕ делаем:** обратное схлопывание папки отдельной командой, перенос уже существующих связанных планов внутрь, перенос папок целиком, CSV-источники, пустые подпапки «на вырост».

**Цель:** транзакционная команда `todoc folderize` для одного Markdown-документа или одной JSON-записи: `<parent>/<stem>.<ext>` → `<parent>/<stem>/<stem>.<ext>` + `<parent>/<stem>/.config.json`, поверх ядра `docs move`, с предпросмотром, CAS-записью, одним событием истории и откатом; плюс фильтр `--within` для записей.
**Спека:** [идея folderize](../ideas/entity-to-folder.md); опоры — [план docs move](docs-move-implementation.md), [идея .config.json](../ideas/folder-config.md), [контракт агента](../../references/agent-contract.md), [конституция](../../constitution/constitution.md).
**Стек:** Python 3.11+, click; без новых runtime-зависимостей. Coverage — 100 % веток всего `src/todoc`.

## 1. Критерии успеха

1. `todoc folderize --id doc:ideas/x.md` (предпросмотр) ничего не пишет и показывает: новый путь, содержимое будущего `.config.json`, число переписанных ссылок, список файлов с хэшами, `plan_hash`. Два предпросмотра на неизменном корпусе в одну дату дают один `plan_hash`.
2. `--apply --if-hash <plan_hash>` одним событием истории (`kind: doc.folderize`) создаёт папку, кладёт в неё файл, пишет `.config.json`, переписывает входящие и исходящие относительные ссылки, `source_path`, `covers`, якоря `derived_from`; после записи `validate --all` = 0 и `docs read --id <новый id>` читает документ. Wikilinks `[[x]]` продолжают резолвиться без правки.
3. Тип документа не меняется: если тип выводился из правила по пути (например, `**/ideas/*.md`) и после переноса правило бы не сработало, `doc_type` материализуется во front matter; если тип всё равно изменился бы — отказ до записи.
4. `todoc revert --change <change_id>` возвращает файл на место, удаляет `.config.json` и пустую папку; при позднейших правках отказ `move.revert_conflict` без порчи данных.
5. `records list --within <папка>` и `records query --within <папка>` возвращают только записи из поддерева; несколько папок через `|`; в датасете с проектами путь считается от проекта.
6. Полный pytest, 100 % веток, `validate --all` = 0, `stale` = 0, `linkcheck` = 0/0, `render_cli_reference --check`, `refresh_demo_state --check`, полевой сценарий на копии демо.

## 2. Вне скоупа

- **Обратная команда `unfolderize`/`flatten`.** Свежий `folderize` откатывается `revert --change`; схлопывание папки с детьми — отдельная идея при появлении спроса (ответ на открытый вопрос идеи).
- **Флаг `--subdirs`.** Пустые папки не хранятся ни в git, ни в истории todoc и не откатываются; дочерняя папка появляется сама при первом `docs new --path <папка>/plan/<файл>.md`. Отказ от исходного пункта идеи записан в §8.
- **`--with-related` / перенос существующих планов внутрь.** Делается последующими `docs move` по одному документу (ответ на открытый вопрос идеи).
- **`--index-name index.md`.** Имя файла внутри папки всегда `<stem>.<ext>`: десяток `index.md` сделал бы wikilinks `[[index]]` неоднозначными (ответ на открытый вопрос идеи).
- Перенос папок целиком, CSV-источники и файлы с несколькими записями, скилы (`SKILL.md` — путь задаёт хранилище скилов), файлы вне индекса, служебные пути `.todoc/`.
- Дефолт `--within` из `context.current_project`: фокус проекта уже задаёт `--project`/стейт, отдельный дефолт не вводится.
- Алиасы `todoc docs folderize` / `todoc records folderize`: одна команда верхнего уровня.

## 3. Глобальные ограничения

- Навигация и проверки — только CLI todoc; новые документы — `docs new`; правки существующих — напрямую + `todoc sync --root demo --apply <путь>`.
- Предпросмотр по умолчанию; запись только `--apply --if-hash <plan_hash>`; предпросмотр и любой отказ не трогают источники, индекс, кэш, историю и стейт.
- Ядро переноса одно: `src/todoc/application/move.py` + `move_rewrite.py`; вторую реализацию переписывания ссылок не писать.
- Слои: `cli.py`, `service.py`, `application/*` не импортируют `todoc.adapters.history.*` и `todoc.application.registry` (архитектурный тест).
- Коды ошибок — в каталоге подсказок `src/todoc/data/guidance/ru.json` (полнота каталога проверяется тестом); новые коды с префиксом `folderize.`.
- Имена файлов — английский kebab-case; `created`/`updated` руками не трогать; без CI; без фоновых процессов; без `# pragma: no cover`.
- Golden-тесты CLI обновлять через `TODOC_UPDATE_GOLDEN=1` только при осознанном изменении вывода.

## 4. Архитектура и файловая карта

Подход: `folderize` — частный случай `docs move` с целевым путём `<parent>/<stem>/<stem>.<ext>`, которому разрешено создать одну новую папку, и с одним дополнительным файлом `.config.json` в том же наборе изменений. Планировщик переноса обобщается на JSON-запись (её байты не меняются: `record_id` и пути внутри записи не зависят от её места). Описание папки собирается детерминированно из метаданных и проверяется тем же кодом, что и `validate`.

### 4.1. Контракт команды

```bash
todoc folderize --root KB (--id <doc_id|record_id> | --path <rel_path>) \
  [--title T] [--description D] [--aliases "a|b"] [--order N] [--keep-id] \
  [--preview | --apply --if-hash <plan_hash>] [--verbose] [--output json|table|markdown]
```

Ответ (`data.result`): `preview`, `applied`, `plan_hash`, `kind` (`document|record`), `source`, `target`, `folder`, `config_path`, `config` (объект будущего `.config.json`), `old_id`, `new_id`, `old_type`, `new_type`, `type_pinned`, `rewrites` (`links`, `records`, `derived_from`), `files_total/returned/truncated`, `files[]` (`path`, `before_hash`, `after_hash`), `new_stale`; после записи — `change_id`, `rev`, `index_published`. `next_actions`: предпросмотр → команда записи; запись → `docs tree --within <folder>`, `docs read --id <new_id>`, `revert --change <change_id>`.

Коды отказа: `folderize.already_folderized` (файл уже лежит в одноимённой папке, exit 4), `folderize.target_exists` (папка или файл `<parent>/<stem>` уже есть, exit 4), `folderize.source_unsupported` (`SKILL.md`, CSV, файл с несколькими записями, не Markdown/JSON), `folderize.source_not_found`, `folderize.config_invalid` (переопределение не проходит схему `.config.json`), `folderize.alias_collision`, `folderize.type_changed`, `folderize.target_ignored` (папка, файл или `.config.json` попадают под `.todocignore` — документ пропал бы из индекса), `folderize.plan_stale`; плюс унаследованные `move.*` ядра (`move.baseline_invalid`, `move.wikilink_ambiguous`, `move.validation_failed`, `move.dependency_cycle`, а при сбое записи — `move.write_failed`, `move.rollback_failed`, `move.history_failed`: коды фиксации общие с `docs move` и не переименовываются) и `queue.semantic_write_required`, если переписывание задело бы запись, которой владеет живая очередь.

### 4.2. Генерация `.config.json`

- `schema_version: 1`.
- `title`: `--title` или `title` front matter / записи (`title`, иначе `name`), иначе первый H1, иначе `<stem>`. Длиннее 80 символов — обрезка по границе слова до ≤ 79 + `…`. Явный `--title` длиннее 80 — отказ `folderize.config_invalid`.
- `description`: `--description` или `description` front matter / `summary`/`description` записи, иначе первый абзац раздела «Суть», иначе первый абзац тела; разметка ссылок `[текст](../../plan/путь)` → `текст`, пробелы схлопываются; длиннее 500 — обрезка по слову до ≤ 499 + `…`. Пусто — поле не пишется.
- `lang`, `tags`: из front matter / записи, только валидные значения (lang ≤ 10, теги — строки 1–80); остальное отбрасывается молча.
- `aliases`, `order`: только из флагов; совпадение алиаса с алиасом другой папки (без учёта регистра) — отказ `folderize.alias_collision`.
- Итоговый текст (`json.dumps(..., ensure_ascii=False, indent=2) + "\n"`) проверяется функцией `check_config_text` из `folder_config.py` — той же, что читает конфиги в `validate`.

### 4.3. Карта файлов

- Modify: `src/todoc/application/folder_config.py` — выделить `check_config_text(rel_cfg: str, text: str) -> tuple[FolderConfig | None, list[dict]]` из цикла `load_folder_configs` (поведение `validate` не меняется).
- Create: `src/todoc/application/folderize.py` — `build_folder_config(...)`, `FolderizePlan`, `plan_folderize(...)`, `apply_folderize(...)`.
- Modify: `src/todoc/application/move.py` — общий внутренний планировщик `plan_relocation(...)` (Markdown и JSON-запись, разрешение одной новой папки, виртуальная папка в скане, дополнительные файлы); `plan_move` — тонкая обёртка с прежним поведением и прежним `plan_hash`; `commit_files(..., kind=...)` без изменений контракта.
- Modify: `src/todoc/application/move_rewrite.py` — `rewrite_corpus` принимает источник-запись (байты источника не меняются, переписываются только входящие ссылки и путевые поля).
- Modify: `src/todoc/application/history.py` — `plan_revert_event`/`revert_event` принимают события `doc.folderize`; после отката удаляется оставшаяся пустой папка события.
- Modify: `src/todoc/cli.py` — команда `folderize`; опция `--within` у `records list` и `records query`.
- Modify: `src/todoc/data/guidance/ru.json` — коды `folderize.*`.
- Modify: `docs/state/03-*.md` (команды), `docs/state/17-*`/`09-*` по факту, `docs/cli.md` (генерируется), `demo/notes/agent-contract.md`, `README.md` (счётчик команд), копии `demo/state/`.
- Modify: `demo/skills/process/todoc-plan/SKILL.md`, `demo/skills/docs/todoc-docs/SKILL.md` — когда и как разворачивать идею в папку.
- Test: `tests/unit/test_records_within.py`, `tests/unit/test_folder_config_check.py`, `tests/unit/test_folderize.py`, `tests/cli/test_folderize_cli.py`.

## 5. Задачи

### Задача 1: `--within` для `records list` и `records query`

**Файлы:**
- Modify: `src/todoc/cli.py` (`records_list`, `records_query`)
- Test: `tests/unit/test_records_within.py`

**Интерфейсы:**
- Produces: опция `--within TEXT` (несколько папок через `|`) у обеих команд; `meta.scope.within` (и `within_resolved` в датасете с проектами) в ответе.

- [x] **Шаг 1: падающие тесты** на копии демо: `records list --within tasks` возвращает только `tasks/*`; `--within 'tasks|records/flows'` — объединение; несуществующая папка — пустой список без ошибки; `--within` в архив без `--scope` — `usage.scope_conflict` (как у `docs search`); в датасете с проектами путь считается от проекта (`_scoped_within`); `records query --within tasks --attribute status open`.
- [x] **Шаг 2: реализация** через `normalize_scopes` и `_within_any` (`application/documents.py`), `_scoped_within`, `resolve_archive_scope` с `folder_types` из раздела `folders` индекса; у `records list` `--scope` имеет значение по умолчанию `active`, поэтому «задан ли `--scope` явно» определять через `click.get_current_context().get_parameter_source("archive_scope")`, а не по значению; фильтр по `record["path"]` до пагинации; `within` входит в selection-ключ курсора.
- [x] **Шаг 3: документация** — `docs/state/03` (опция), `render_cli_reference.py`; полный гейт; PR.

### Задача 2: проверка текста `.config.json` и генератор описания папки

**Файлы:**
- Modify: `src/todoc/application/folder_config.py`
- Create: `src/todoc/application/folderize.py` (только `build_folder_config`)
- Test: `tests/unit/test_folder_config_check.py`

**Интерфейсы:**
- Produces: `check_config_text(rel_cfg: str, text: str) -> tuple[FolderConfig | None, list[dict]]`; `build_folder_config(meta: dict, body: str | None, stem: str, *, title=None, description=None, aliases=None, order=None) -> dict`.

- [x] **Шаг 1: падающие тесты**: `check_config_text` даёт те же диагностики, что `load_folder_configs` на тех же байтах (битый JSON, неизвестное поле, длинный title, плохой order); `build_folder_config`: обрезка title 81+ символов по слову с `…`; описание из «Суть» без markdown-ссылок; описание 600 символов → ≤ 500; невалидные теги отброшены; запись (`name`, `summary`) → title/description; явный `--title` > 80 → `folderize.config_invalid`.
- [x] **Шаг 2: реализация**; `load_folder_configs` вызывает `check_config_text` — существующие тесты конфигов зелёные без правок.
- [x] **Шаг 3:** полный гейт; PR.

### Задача 3: планировщик `folderize` поверх ядра переноса

**Файлы:**
- Modify: `src/todoc/application/move.py`, `src/todoc/application/move_rewrite.py`
- Modify: `src/todoc/application/folderize.py`
- Test: `tests/unit/test_folderize.py`

**Интерфейсы:**
- Consumes: `build_folder_config`, `check_config_text`, `rewrite_corpus`, `validate_files`, `stale_findings`.
- Produces: `plan_relocation(ctx, doc, target, *, keep_id, pin_type, create_dir: str | None = None, control: tuple[MoveFile, ...] = ()) -> MovePlan` (`control` — служебные файлы вроде `.config.json`: входят в `files` и `plan_hash`, но **не** попадают в виртуальный скан, потому что настоящий сканер их пропускает); `FolderizePlan` (поля §4.1 + `move: MovePlan`, `config_path`, `config`, `plan_hash`); `plan_folderize(ctx, *, path=None, entity_id=None, title=None, description=None, aliases=None, order=None, keep_id=False) -> FolderizePlan`.

- [x] **Шаг 1: падающие тесты** (на копиях во `tmp_path`):
  - Markdown-идея `ideas/x.md` с входящей ссылкой из `HOME.md`, исходящей `../plan/y.md`, wikilink `[[x]]` в другом документе, `covers` в плане и `derived_from` на неё → в плане файлы `ideas/x/x.md` (создан), `ideas/x.md` (удалён), `ideas/x/.config.json` (создан), переписанные `HOME.md` и план; исходящая ссылка стала `../../plan/y.md`; wikilink не тронут; `new_id = doc:ideas/x/x.md`;
  - тип по правилу `**/ideas/*.md` без `doc_type` во front matter → `type_pinned: true`, `doc_type: idea` записан; тип остаётся `idea`;
  - JSON-запись `tasks/t.json` → `tasks/t/t.json` байт в байт, `record_id` прежний, входящая markdown-ссылка переписана;
  - отказы: уже в одноимённой папке; папка существует; `SKILL.md`; CSV; файл не найден; `--id` неизвестен; baseline с ошибкой; коллизия алиаса;
  - предпросмотр ничего не пишет (снимок дерева и `.todoc/` до/после совпадает); два предпросмотра — один `plan_hash`;
  - `.config.json` не появляется среди документов виртуального состояния (число документов до и после одинаково, `.config.json` нет в `documents`);
  - цель под `.todocignore` (правило `ideas/x/`) → `folderize.target_ignored`;
  - входящая ссылка из записи, которой владеет очередь, → `queue.semantic_write_required` до записи; перенос самой такой записи (байты те же) разрешён;
  - `plan_move` для прежних сценариев даёт прежний `plan_hash` (регрессия ядра).
- [x] **Шаг 2: реализация** `plan_relocation` (вынос тела `plan_move`; `create_dir` разрешает отсутствующую родительскую папку ровно этого пути; `virtual_scan` добавляет `ScannedFolder` для неё и пропускает файлы `control`; `.config.json` проверяется `check_config_text`, коллизия алиасов — по `load_folder_configs`; проверка `.todocignore` — `ctx.ignore_matcher.is_ignored` для папки, цели и `.config.json`) и `plan_folderize` (резолв `--id`/`--path` через индекс; `pin_type`, если виртуальный тип без пина отличается от исходного; после пина тип отличается — `folderize.type_changed`).
- [x] **Шаг 3:** полный гейт; PR.

### Задача 4: запись, история и откат

**Файлы:**
- Modify: `src/todoc/application/folderize.py` (`apply_folderize`), `src/todoc/application/history.py`
- Test: `tests/unit/test_folderize.py`

**Интерфейсы:**
- Produces: `apply_folderize(ctx, plan: FolderizePlan, *, if_plan_hash: str) -> dict` (под `move.lock`, перерасчёт плана на живом корпусе, CAS, `commit_files(..., kind="doc.folderize", change_id="folderize:<hex>")`); `plan_revert_event` принимает `doc.move` и `doc.folderize`.

- [x] **Шаг 1: падающие тесты**: запись → файлы на местах, одно событие `doc.folderize` с тремя+ путями, индекс опубликован, `validate` 0; устаревший `plan_hash` (корпус изменён после предпросмотра) → `folderize.plan_stale`, ничего не записано; сбой записи → откат источников (через подмену `atomic_write`, как в тестах `docs move`); `revert` → исходное дерево побайтно, папка удалена; правка файла после записи → `move.revert_conflict`; повторный откат → `move.revert_conflict`; посторонний файл, положенный в папку после записи, — откат проходит, папка остаётся; после записи `load_folder_configs` видит папку с её `title`.
- [x] **Шаг 2: реализация**; удаление пустой папки — только папки, которую создало событие (родитель пути `.config.json` из записей события `doc.folderize`; новых полей события не вводим), и только если в ней не осталось файлов; `commit_files` без изменений.
- [x] **Шаг 3:** полный гейт; PR.

### Задача 5: команда `todoc folderize`

**Файлы:**
- Modify: `src/todoc/cli.py`, `src/todoc/data/guidance/ru.json`
- Test: `tests/cli/test_folderize_cli.py`

- [x] **Шаг 1: падающие тесты** CLI: предпросмотр (поля §4.1, `next_actions` с командой записи); `--apply` без `--if-hash` → `usage.error`; `--id` и `--path` вместе → `usage.error`; запись → `next_actions` (`docs tree --within`, `docs read`, `revert`); `--output table|markdown` содержат `guidance`; каждый код `folderize.*` есть в каталоге подсказок.
- [x] **Шаг 2: реализация** по образцу `docs_move` (`_move_failure` для отказов); регистрация в инвентаре команд, если тест полноты инвентаря этого требует.
- [x] **Шаг 3:** `render_cli_reference.py`; счётчики в `README.md` (листовых команд 101 → 102, верхнего уровня 35 → 36); если тесты инвентаря команд или golden перечисляют команды — обновить осознанно (`TODOC_UPDATE_GOLDEN=1`); полный гейт; PR.

### Задача 6: скилы, документация и полевой сценарий

**Файлы:**
- Modify: `demo/skills/process/todoc-plan/SKILL.md`, `demo/skills/docs/todoc-docs/SKILL.md`, `demo/notes/agent-contract.md`, `docs/state/*` (+ копии `demo/state/`), `demo/HOME.md`

- [x] **Шаг 1:** `todoc-plan` — при плане по крупной идее предложить `todoc folderize --id <идея>` и класть план в `<папка идеи>/plan/`; `todoc-docs` — когда разворачивать документ в папку и как откатить.
- [x] **Шаг 2:** документация состояния: команда, коды, событие `doc.folderize`, `records --within`; `refresh_demo_state.py`; `sync`.
- [x] **Шаг 3: полевой сценарий на копии демо**: развернуть `ideas/entity-to-folder.md` → `validate` 0, `linkcheck` 0, `docs tree --within ideas/entity-to-folder --meta` показывает описание папки, `docs suggest --query folderize` находит папку, `revert` возвращает дерево; результаты — в §8.
- [x] **Шаг 4:** полный гейт; PR; отчёт пользователю с предложением закрыть план.

## 6. Definition of Done

- [x] `todoc folderize` для Markdown и JSON-записи: предпросмотр, запись по `plan_hash`, одно событие `doc.folderize`, откат с удалением пустой папки.
- [x] Ссылки, `covers`, `source_path`, `derived_from`, wikilinks и тип документа сохраняются; отказы §4.1 покрыты тестами.
- [x] `records list/query --within` работают, в том числе в датасете с проектами.
- [x] Скилы `todoc-plan`, `todoc-docs`, контракт агента и документация состояния описывают команду.
- [x] Полный pytest, 100 % веток, `validate --all` 0, `stale` 0, `linkcheck` 0/0, cliref и demo_state актуальны, полевой сценарий записан в §8.

## 7. Риски и митигации

| Риск | В × В | Митигация | Владелец |
|---|---|---|---|
| Обобщение ядра переноса ломает `docs move` | С × В | `plan_move` — тонкая обёртка; регрессионный тест прежнего `plan_hash`; весь набор тестов `docs move` без правок | Задача 3 |
| Тип документа «слетает» в `unknown` после переноса глубже | В × С | Автоматический пин `doc_type`; иначе отказ `folderize.type_changed` до записи | Задача 3 |
| `.config.json` не проходит `validate` (длина, алиасы) | С × С | Генератор режет по лимитам, итог проверяется `check_config_text`, коллизия алиасов — отказ | Задача 2 |
| Откат оставляет пустую папку или удаляет чужие файлы | Н × В | Удаляется только папка события и только пустая; тест с посторонним файлом | Задача 4 |
| Запись внутри закрытого проекта мульти-проектного датасета | Н × С | Тот же `guard_source_changes(primary=...)`, что у `docs move`: цели операции проверяются, входящие правки разрешены | Задача 4 |
| Пустые папки `--subdirs` ожидаются по идее | С × Н | Вне скоупа с причиной; дочерние папки создаёт `docs new --path` | План |

## 8. Прогресс и отклонения

- `2026-12-02` — план создан по команде владельца «давай создадим план, проведём его аудит и реализуем» (маршрут `Quick`: одна идея). Открытые вопросы идеи закрыты решениями по умолчанию из самой идеи: имя файла внутри папки — `<stem>.<ext>`; обратной команды нет, откат — `revert --change`; `--with-related` — вне скоупа. Отклонения от идеи: без `--subdirs` (пустые папки не хранятся в истории и не откатываются); без алиасов `docs folderize`/`records folderize`; без дефолта `--within` из стейта.
- `2026-12-02` — **аудит плана** (скил `bmad-adversarial-review`, четыре линзы + проверка читаемости; утверждения сверены с кодом `move.py`, `move_rewrite.py`, `scanner.py`, `history.py`, `source_commit.py`, `write_guard.py`, `cli.py`). Вердикт: **CONCERNS → исправлено в плане**, к исполнению готов.

| # | Серьёзность | Линза | Где | Проблема | Исправление | Что будет без исправления |
|---|---|---|---|---|---|---|
| 1 | BLOCKER | Edge-Case Hunter | Задача 3 | `virtual_scan` добавляет в скан каждый новый файл, а настоящий сканер пропускает `.config.json` (`SYSTEM_CONTROL_FILES`) — виртуальная проверка увидела бы лишний JSON-документ | Параметр `control`: служебные файлы в `plan_hash` и записи, но не в виртуальном скане; тест «число документов не меняется» | Ложные ошибки проверки или расхождение предпросмотра с реальным индексом |
| 2 | WARNING | Edge-Case Hunter | §4.1, задача 3 | Цель под `.todocignore`: после записи документ исчез бы из индекса | Отказ `folderize.target_ignored` + тест | Тихая «пропажа» документа |
| 3 | WARNING | Verification-Gap | Задача 4 | Как найти папку для удаления при откате, не сказано; риск удалить чужое | Папка = родитель `.config.json` из записей события; удалять только пустую; тест с посторонним файлом | Пустые папки после отката или потеря чужого файла |
| 4 | WARNING | Edge-Case Hunter | Задача 1 | У `records list` `--scope` по умолчанию `active` — защита архива не отличит явный флаг | `get_parameter_source` | `--within` в архив без `--scope` молча вернёт пусто |
| 5 | WARNING | Adversarial | §4.1 | Коды сбоев фиксации приходят как `move.*`, план их не называл | Коды перечислены, переименование не делаем | Подсказки и тесты каталога пропустят коды |
| 6 | WARNING | Cross-Wave Wiring | Задача 3 | Переписывание входящих полей в записях живой очереди запрещено охранником записей | Отказ `queue.semantic_write_required` назван и покрыт тестом | Непонятный отказ на датасетах с очередями |
| 7 | WARNING | Verification-Gap | Задача 5 | Счётчики README и перечни команд в golden/инвентаре | Шаг 3 задачи 5 | Расхождение витрин с фактом |
| 8 | NOTE | Adversarial | ядро | `plan_hash` включает дату (наследуется от `docs move`): предпросмотр после полуночи устаревает | Оставить, описано в документации команды | — |
| 9 | NOTE | Читаемость | шапка | Четыре тезиса для человека есть и без жаргона кода | — | — |
- `2026-12-02` — **Задача 1 выполнена.** `records list` и `records query` получили `--within A|B`: фильтр по пути записи до пагинации, папки входят в ключ курсора и в `meta.scope.within`; защита архива как у `docs search` (у `records list` явность `--scope` определяется по источнику параметра, у `records query` явным считается и `scope` из QuerySpec); в датасете с проектами путь раскрывается по активным проектам (включая неявный `core`). Общий предикат папок `within_any` (бывший `_within_any`) стал публичным в `application/documents.py`. Тесты — `tests/unit/test_records_within.py`; документация — `docs/state/08`, `docs/state/cli.md`. Отклонение: тест на «несуществующая папка → пусто» оставлен для плоского датасета; в датасете с проектами поведение наследуется от `docs search`.
- `2026-12-02` — **Задача 2 выполнена.** `folder_config.check_config_text(rel_cfg, text)` — проверка одного текста `.config.json`, вынесенная из цикла `load_folder_configs` без изменения поведения (тест сверяет диагностики и результат на восьми вариантах, включая битый JSON, неизвестное поле, длинный `title`, плохие `order`/алиасы и повтор алиаса). Новый модуль `application/folderize.py`: `build_folder_config` (заголовок из `title` → `name` → первый H1 → имя файла, обрезка по слову до 80 с `…`; описание из `description`/`summary` → первый абзац «Суть»/`Summary` → первый абзац тела, без разметки ссылок, блоков кода, списков и цитат, до 500; `lang` и `tags` только валидные; явные `--title`/`--description` не обрезаются, а отклоняются `folderize.config_invalid`) и `render_folder_config` (JSON с отступом 2 + проверка `check_config_text`, предупреждения не мешают). Тесты — `tests/unit/test_folder_config_check.py`. Отклонение: незакрытый блок `---` в начале не считается front matter (как и в парсере Markdown), поэтому заголовок берётся из H1 тела.
- `2026-12-02` — **Задача 3 выполнена.** `move.plan_relocation(ctx, payload, doc, target, *, keep_id, pin_type, create_dir=None, control=())` — тело `plan_move` вынесено без изменения порядка проверок; `plan_hash` у `plan_move` побайтно прежний (сверено со старым кодом на одном датасете, в тестах закреплена формула). Запись JSON переносится байт в байт (`rewrite_corpus` не трогает источник-запись, `doc:`-id следует за путём, `record_id` прежний). `virtual_scan`/`validate_files` принимают `create_dir` (виртуальная папка); файлы `control` входят в `files` и хэш, но не в скан. `folderize.plan_folderize` и `plan_summary`: резолв `--path`/`--id` (doc_id или record_id), отказы `already_folderized`, `target_exists`, `source_unsupported`, `source_not_found`, `target_ignored` (папка, файл, `.config.json`), `config_invalid`, `alias_collision`, `type_changed`; пин типа — если без пина тип меняется или виртуальная валидация падает; `queue.semantic_write_required` — на предпросмотре через `guard_source_changes`. Отклонения от плана: (1) `plan_relocation` дополнительно принимает уже прочитанный `payload` индекса, чтобы обёртки не читали индекс дважды; (2) `--keep-id` для записи — `usage.error` (у записи и так сохраняется `record_id`); (3) JSON-массив записью не считается (в индексе запись — только объект верхнего уровня), поэтому «файл с несколькими записями» на практике — обычный JSON-документ и получает `folderize.source_unsupported`; (4) живая очередь `work_queue` не содержит путевых полей, которые переписывает ядро, поэтому отказ проверен на подменённом владельце (`SEMANTIC_OWNERS`), а перенос самой записи с теми же байтами разрешён. Тесты — `tests/unit/test_folderize.py`.
- `2026-12-02` — **Задача 4 выполнена.** `folderize.apply_folderize` — под `move.lock` перерасчёт плана на живом корпусе и CAS (`folderize.plan_stale` при изменённом корпусе, другой дате, чужом хэше или расхождении живого плана), одна запись `commit_files(kind="doc.folderize", change_id="folderize:<hex>")`; при сбое до точки фиксации источники откатываются ядром, а оставшаяся пустой новая папка удаляется (`remove_empty_folder`); при сбое публикации индекса после фиксации папка остаётся. `history.plan_revert_event` принимает `doc.move` и `doc.folderize`, в предпросмотре — `kind` и `folder` (родитель `.config.json`, добавленного событием; новых полей события нет). `revert_event` пишет `doc.folderize.revert` (`folderize-revert:<hex>`) и удаляет папку, только если в ней ничего не осталось, — до пересборки индекса, поэтому папка не остаётся в индексе. Отклонение: `commit_files` получил необязательный хук `before_publish` (между фиксацией и публикацией индекса); без него поведение и контракт прежние. Тесты в `tests/unit/test_folderize.py`: событие с пятью путями, `validate --all` без диагностик, `load_folder_configs` видит папку с `title` и алиасом, побайтный откат с удалением папки, посторонний файл оставляет папку, правка после записи и повторный откат — `move.revert_conflict`, круг для JSON-записи.
- `2026-12-02` — **Задача 5 выполнена.** Команда верхнего уровня `todoc folderize` (`--path | --id`, `--title`, `--description`, `--aliases`, `--order`, `--keep-id`, `--preview | --apply --if-hash`, `--verbose`, `--output json|table|markdown`): предпросмотр отдаёт поля §4.1 и `next_actions` с командой записи (все переопределения повторены); запись — `docs tree --within <папка>`, `docs read --id <new_id>`, `revert --change <change_id>`; отказы — через общий `_move_failure`. Команда — в `_WRITE_COMMANDS` реестра возможностей; девять кодов `folderize.*` — в `guidance/ru.json` (подсказка + скил `docs/todoc-docs` + этот план). Счётчики: 102 листовые команды, 36 верхнего уровня (`README.md`, `docs/state/02` и копия, `docs/state/cli.md`, `tests/unit/test_capability_registry.py`). Тесты — `tests/cli/test_folderize_cli.py`. Полевая проба на копии демо выявила ограничение общего ядра: строка, где есть `<` или `\` хоть где-то (даже в инлайн-коде вроде `<slug>`), целиком исключалась из правки ссылок, и `docs move`/`folderize` отказывали `move.link_unsupported` почти на любой идее. Исправлено в `editable_link_spans`: учитываются только `<`/`\` вне инлайн-кода, а сам фрагмент ссылки не должен их содержать; сверка с разбором парсера сохраняется (тесты в `tests/unit/test_move_spans.py`). После исправления на копии демо `folderize` идеи `entity-to-folder` переписал 31 ссылку в 13 файлах, `validate --all` 0, `linkcheck` 0, предсказанные предпросмотром 2 дрейфа (`new_stale`) совпали с `stale`; откат вернул дерево побайтно и удалил папку. Отклонения: (1) коды отказа `already_folderized` и `target_exists` выходят с кодом 5 (конфликт, как `move.target_exists`), а не 4, как ошибочно указано в §4.1; (2) описание папки дополнительно очищается от одиночного курсива `*…*`.
- `2026-12-02` — **Задача 6 выполнена.** Скилы: `todoc-plan` — крупную идею с собственными планом, исследованиями и задачами по согласию пользователя сначала разворачивать `todoc folderize --id doc:ideas/<slug>.md`, план создавать в `ideas/<slug>/plan/`, маленькую идею не разворачивать, `new_stale` — решение пользователя; `todoc-docs` — шаг 8 (когда и как разворачивать, `--within`, откат) и подводный камень «не создавать папку руками», в `description` добавлен маршрут на folderize. Документация: `docs/state/03` (раздел «Документ или запись → папка»), `docs/state/09` (события `doc.folderize`/`doc.folderize.revert`, удаление папки при откате), `docs/state/08` (`--within` — задача 1), `demo/notes/agent-contract.md`; копии `demo/state/` обновлены. **Полевой сценарий на копии демо** (`/tmp`, исходный датасет не тронут): `folderize --path ideas/entity-to-folder.md` — предпросмотр 13 файлов, 31 ссылка, 1 `derived_from`, тип `idea` сохранён без пина, 2 предсказанных дрейфа; запись — `validate --all` 0, `linkcheck` 0, `stale` ровно те 2 плана из `new_stale` (`plan/multi-project-workspace.md`, `plan/todocignore-state-and-archive-taxonomy.md`: их опоры — идеи, где переписались ссылки); `docs tree --within ideas/entity-to-folder` показывает заголовок и описание папки из `.config.json`; `docs suggest --query folderize` первой находит папку `ideas/entity-to-folder` (score 1.0, «title/desc/tags»); откат вернул дерево побайтно (`diff -r` пуст), папка удалена, `stale` 0. Запись `records/competitors/anythingllm.json` — перенос байт в байт, `records list --within records/competitors/anythingllm` её находит, `validate` 0, откат удаляет папку. Находка сценария: `--id competitor:anythingllm` совпал с двумя файлами (документ `competitors/anythingllm.md` объявляет в front matter тот же id, что у записи) — добавлен код `folderize.source_ambiguous` с подсказкой выбрать файл через `--path` (подсказка в каталоге, тест). Отклонения: (1) у `docs tree` нет флага `--meta` из шага 3 — заголовок и описание папки дерево отдаёт и без него; (2) новый код `folderize.source_ambiguous` сверх списка §4.1. Все пункты DoD выполнены; план остаётся `active` до подтверждения владельца, идея — `planned`.
