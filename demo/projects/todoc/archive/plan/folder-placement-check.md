---
id: "doc:projects/todoc/archive/plan/folder-placement-check.md"
title: "Волна 2: Каждая папка принимает только документы своего вида"
doc_type: plan
lang: ru
created: 2026-12-08
updated: 2026-12-09
status: done
status_basis: "Да, закрыть обе (рекомендую)"
wave: 2
roadmap: doc:projects/todoc/plan/roadmap-agent-code-orientation.md
depends_on_waves: [1]
tags: ["plan", "wave", "folders", "validation", "dir-types"]
related: ["[[roadmap-agent-code-orientation]]", "[[agent-friendly-product-spec]]", "[[architecture-spine]]", "[[exports-to-stdout]]"]
---

# Волна 2: Каждая папка принимает только документы своего вида — план реализации

> **Резюме волны для занятого человека (без погружения в контекст):**
> - **Суть простыми словами:** у каждого вида папки записан список видов документов, которые в ней могут лежать; раскладывать руками можно как угодно, но документ не на своём месте сразу виден в проверке, а коммит с ним не пройдёт; появляются папки для аудитов и для заметок о неподтверждённом.
> - **Зачем делаем сейчас:** сейчас в папке планов лежат исследование, конституция и старый план, а пользовательские объяснения записаны как описание текущего состояния, и агент не может доверять папке; аудит сверки и заметки понадобятся уже в волне 7.
> - **Что получим на выходе:** проверка называет документ чужого вида в папке и подсказывает, куда его перенести; агент при создании или переносе документа ещё до записи видит предупреждение «его место — там»; папки аудитов, идей и заметок узнаются на любой глубине в любой новой базе; все нарушители в демо перенесены, проверка чистая.
> - **Чего в этой волне ТОЧНО НЕ делаем:** запрет ручного переноса — файл не блокируется и не откатывается, другие команды записи из-за такой ошибки не останавливаются; ограничения для записей данных; перенос спецификаций в папку состояния (волна 7) и папки планов с задачами (волна 16).

> **Исполнителю (агенту):** план самодостаточен — читай его, а не историю сессии.
> Работай по задачам сверху вниз; шаги отмечаются чекбоксами (`- [ ]`) в том же
> коммите, который делает шаг. Начинай всегда с первого неотмеченного.

**Цель:** описатель вида папки (`dir_type`) получает ключ `allowed_doc_types`; документ, чей вид задан в шапке и не входит в список своей папки, даёт ошибку `folder.doc_type_not_allowed` в `sync`/`validate` с подсказкой папки и командой `docs move`; `docs new`/`docs move` выдают то же как предупреждение уже на предпросмотре и не отказывают; ошибка размещения не блокирует другие команды записи; движок резервирует папки `ideas`, `audits`, `notes`; демо объявляет списки по §4.3 плана и очищено от нарушителей.
**Спека:** задача 1 плана [agent-friendly-product-spec](../../plan/agent-friendly-product-spec.md) (§4.3, §4.3.1, решения [[agent-friendly-product-spec#p-folder-layers|П1]], В2, В3; критерий успеха 5); карточка волны 2 карты [roadmap-agent-code-orientation](../../plan/roadmap-agent-code-orientation.md); решение владельца 2026-12-07 «ошибка в проверке + предупреждение у команд агента»; [[architecture-spine#ad-folder-layer-dir-type|AD-8]] хребта [architecture-spine](../../architecture/architecture-spine.md).
**Стек:** Python 3.11, `click`, `pytest`; без новых зависимостей.

## 1. Критерии успеха

1. В копии демо документ с `doc_type: audit_report` в шапке, положенный руками в `projects/todoc/plan/`, после `sync --apply` есть в индексе (статус `synced`), а в ответе `sync` и в `validate --root <копия> --all` — ошибка `folder.doc_type_not_allowed` с `path` документа, `location.doc_type`, `location.dir_type`, `location.allowed` и `suggested_fixes[0].replacement` = готовая команда `todoc docs move --from <путь> --to <папка audits/…>/<имя> --preview`.
2. `docs new --doc-type audit_report --path projects/todoc/plan/x.md --preview` и `docs move --from <аудит> --to projects/todoc/plan/<имя> --preview` возвращают `ok: true` и предупреждение `folder.doc_type_not_allowed` (severity `warning`) в `diagnostics` и в `guidance`; `--apply` с тем же `--if-hash` пишет файл (выход 0).
3. Пока в базе есть такая ошибка, `docs move`, `folderize`, `revert` переноса и `project migrate-flat` не отказывают из-за неё (`move.baseline_invalid`, `move.validation_failed`, `migration.baseline_invalid` её не считают); ошибки других кодов блокируют, как раньше.
4. `explain-path projects/todoc/audits` → `dir_type: audit`, `explain-path projects/todoc/ideas/<что угодно>/audits` → тоже `audit`; ответ про папку содержит `allowed_doc_types` (список или `null`). В новой базе (`todoc init`) правила `reserved-ideas`, `reserved-audits`, `reserved-notes` и описатели `idea`, `audit`, `notes` с `allowed_doc_types` по §4.3 созданы.
5. Вид папки без `allowed_doc_types` ничего не ограничивает; JSON-записи (`entity_type`), документы в `archive/` и документы без `doc_type` в шапке (вид назначен правилом) не проверяются.
6. Демо: `validate --root demo --all` = 0 (в том числе 0 `folder.doc_type_not_allowed`); `plan/` содержит только `plan`, `after_plan`, `roadmap`; бенчмарк — `audits/benchmark.md` (`audit_report`); объяснения `user/explanation/*` — `doc_type: explanation`; `tools/linkcheck.py` — 0 битых.

### Аудит покрытия источников

| Источник | Пункт | Где покрыт | Статус |
|---|---|---|---|
| Карточка волны 2 | проверка называет документ чужого вида и подсказывает, куда перенести | Задача 1, критерий 1 | покрыт |
| Карточка волны 2 | предупреждение «его место — там» до записи у `docs new` и `docs move` | Задача 2, критерий 2 | покрыт |
| Карточка волны 2 | папки аудитов и заметок узнаются на любой глубине | Задача 3, критерий 4 | покрыт |
| Карточка волны 2 | все нарушители в демо перенесены, проверка чистая | Задачи 4, 5, критерий 6 | покрыт |
| Карточка волны 2 | не делаем запрет ручного переноса; не ограничиваем записи | Задачи 1, 2 (тесты на отсутствие отказа и на JSON-записи) | покрыт |
| Карточка волны 2, шов | ключ `allowed_doc_types` у `dir_type` ([[architecture-spine#ad-folder-layer-dir-type\|AD-8]]) | Задача 1 | покрыт |
| Карточка волны 2, шов | код `folder.doc_type_not_allowed` | Задача 1 | покрыт |
| Карточка волны 2, шов | зарезервированные `audits`/`notes` и тип `audit_report` для волны 7 | Задачи 3, 4 | покрыт |
| Задача 1 плана | тест-контракт: `explain-path …/audits` → `audit` на любой глубине | Задача 3 | покрыт |
| Задача 1 плана | тест-контракт: чужой тип → ошибка с `suggested_fixes` (папка и `docs move`) | Задача 1 | покрыт |
| Задача 1 плана | тест-контракт: ручной перенос — `sync --apply` принимает и возвращает ошибку | Задача 1 | покрыт |
| Задача 1 плана | тест-контракт: `docs new`/`docs move` — предупреждение на предпросмотре, `--apply` не отказывает | Задача 2 | покрыт |
| Задача 1 плана | тест-контракт: тип без `allowed_doc_types` не ограничивает; JSON-записи не ограничиваются | Задача 1 | покрыт |
| Задача 1 плана | `descriptors.py` (`allowed_doc_types`), проверка в валидаторе, общая функция с предпросмотром | Задачи 1, 2 | покрыт |
| Задача 1 плана | `config.py`: зарезервированные `ideas`/`audits`, описания по §4.3, `init_dataset` | Задача 3 | покрыт |
| Задача 1 плана | тип папки `notes` зарезервирован в движке | Задача 3 | покрыт |
| Задача 1 плана | демо: описатели и правила, `audit_report` по §4.3 | Задача 4 | покрыт |
| Задача 1 плана | перенос: не-планы из `plan/` по В2 | Задача 5 | покрыт |
| Задача 1 плана | перенос: аудиты — в `audits/` и `archive/audits/` | Задача 5 (сверено: вне этих папок аудитов нет, кроме бенчмарка) | покрыт |
| Задача 1 плана | перенос: `state/15-benchmark` → `audits/benchmark.md` | Задача 5 | покрыт |
| Задача 1 плана | перенос: `user/explanation/*` → новый `doc_type: explanation` | Задачи 4, 5 | покрыт |
| §4.3 | вид из шапки; вид, назначенный правилом папки, меняется с папкой — нарушения нет | Задача 1 (тест) | покрыт |
| §4.3 | подсказка — ближайшая разрешённая папка в том же проекте | Задача 1 | покрыт |
| §4.3 | контракт `audit_report`: «Охват и метод», «Вердикт», «Находки», «Действия»; старый P0/P1/P2 допустим через `any_of_sections` | Задача 4 | покрыт с уточнением: движок знает одну группу «хотя бы одна из», поэтому обязательны «Вердикт» и одна из «Находки» / «P0 — …»; «Охват и метод» и «Действия» требуют бланк и промпт создания — см. §4 |
| §4.3, таблица | `plan_folder`, `tasks` | — | отложен: волна 16 ([[agent-friendly-product-spec#p-plans-fit-architecture\|П20]], папки планов с задачами) — по карте |
| §4.3.1 | в `notes/` только `note` — движок, задача 1 | Задачи 3, 4 | покрыт |
| [[agent-friendly-product-spec#p-folder-layers\|П1]] | гейт требует 0 | Задача 6 (гейт), критерий 6 | покрыт |
| [[agent-friendly-product-spec#p-folder-layers\|П1]] | `docs move --apply` не отказывает | Задача 2 + общее правило «ошибка размещения не блокирует запись» (Задача 1) | покрыт |
| В2 | `competitive-analysis` → `.research/`; `constitution` → `constitution/`; `implementation-plan` → `archive/plan/` | Задача 5 | покрыт |
| [[architecture-spine#ad-folder-layer-dir-type\|AD-8]] | схема описателя расширяется ключом, неизвестные ключи остаются ошибкой `check-config` | Задача 1 | покрыт |
| [[architecture-spine#ad-diagnostic-families\|AD-9]] | новый код с подсказкой в каталоге и тестом в том же коммите | Задача 1 | покрыт |
| [[architecture-spine#ad-placement-not-blocking\|AD-24]] | ошибка размещения не блокирует писателей; гейт и `validate` видят `error` | Задача 1 | покрыт |
| [[architecture-spine#ad-cli-additive\|AD-10]] | командная строка и ответы — только добавлением | Задачи 2, 3 (`allowed_doc_types` в `explain-path` — новое поле) | покрыт |
| Найдено при сборе | писатели (`docs move`, `folderize`, `revert` переноса, `project migrate-flat`) отказывают при любой ошибке базы — с новой ошибкой они заблокировали бы и исправляющий перенос | Задача 1: общий фильтр блокирующих ошибок | покрыт |
| Найдено при сборе | у переносимых `constitution`, `competitive-analysis`, `implementation-plan`, `15-benchmark` есть записи-двойники `records/documents/*.json` (`source_path`); `docs move` может отказать `move.wikilink_ambiguous` ([[bug-docs-move-wikilink-ambiguous-record-twin]]) | Задача 5: обход и правка `source_path` | покрыт |
| Найдено при сборе | папка навыка `harness/skills/coding/review/adr/` получает вид папки `adr` по имени | §2: у `adr` списка нет — не ограничивается; заметка в рисках | покрыт |

## 2. Вне скоупа

- Перенос спецификаций `specs/<cap>/spec.md` → `state/<cap>/spec.md` (В1) и контракт `state` (`verified`, якоря, `state.anchor_missing`) — волна 7.
- Виды папок `plan_folder` и `tasks` с их списками — волна 16 ([[agent-friendly-product-spec#p-plans-fit-architecture|П20]]).
- Списки `allowed_doc_types` для остальных видов папок (`user`, `references`, `adr`, `bugs`, `code`, `harness` и др.): по §4.3 ограничения есть только у слоёв; остальные папки не ограничиваются. Разнесение книги использования — волна 9.
- Перекройка содержимого документов (кроме превращения бенчмарка в отчёт аудита — задача 5) и ограничения для JSON-записей.
- Проверка журнала разбора (`intake.*`) — волна 5.

## 3. Глобальные ограничения

- Командная строка меняется только добавлением; ключи конверта и форма ответов прежние ([[architecture-spine#ad-cli-additive|AD-10]], [[adr-cli-first]]). Новое: поле `allowed_doc_types` в ответе `explain-path` про папку, предупреждения в `diagnostics`/`guidance` предпросмотров.
- Новый код `folder.doc_type_not_allowed` — запись в `src/todoc/data/guidance/ru.json` (подсказка, скил `docs/todoc-docs`), тест и запись `diagnostic_code` (генератор + ручные `cause`/`fix`) — в той же волне ([[architecture-spine#ad-diagnostic-families|AD-9]], [[adr-guidance-p15]]).
- Запись в базу — предпросмотр → `--apply --if-hash`; писатели не запускать параллельно; правки `ru.json` — дописыванием к исходному тексту, без пересериализации файла.
- Полный `pytest` зелёный (через фоновый процесс с логом, ~10–15 мин); покрытие строк и ветвей `src/todoc` — 100% (гейт CI); `validate --root demo --all` = 0; `tools/linkcheck.py` — 0; `gen_code_docs all --check` и `counters --check` = 0; `stale --root demo --project todoc` = 0 (смотреть `data.result.stale`); `git diff --check` чист.
- Тексты документов — по-русски; в коде — английские docstring по образцу соседей.

## 4. Архитектура и файловая карта

**Где живёт проверка.** Вид папки документа известен только после разрешения правил папок, а
это делает `DatasetService.scan_and_validate` (`src/todoc/service.py:95-160`), а не
`validate_dataset`: там уже есть `folder_types` и для каждого документа `dir_type`, `archived`,
`attributes`. Проверка — чистая функция нового модуля `src/todoc/application/placement.py`:

```python
NON_BLOCKING_CODES: frozenset[str] = frozenset({"folder.doc_type_not_allowed"})

def allowed_doc_types(dir_types: Mapping[str, dict], dir_type: str) -> tuple[str, ...] | None: ...
def placement_diagnostics(dataset_id: str, documents: list[dict], folders: list[dict],
                          dir_types: Mapping[str, dict], *, severity: str = "error") -> list[dict]: ...
def suggest_folder(doc_path: str, doc_type: str, folders: list[dict],
                   dir_types: Mapping[str, dict]) -> str | None: ...
def blocking_errors(diagnostics: Iterable[dict]) -> list[dict]: ...
```

- Проверяется документ, если: не JSON-запись (у записи `entity_type` — пропуск), не в архиве
  (`archived`), `doc_type` задан **в шапке** (`attributes["doc_type"]` — строка), у вида папки
  есть `allowed_doc_types` и вид документа в него не входит.
- `suggest_folder` — среди папок того же проекта (`projects/<slug>/`, иначе весь корень), чей
  вид разрешает этот вид документа и которые не в архиве, — ближайшая по общему префиксу пути,
  при равенстве — короче путь, затем по алфавиту. Нет такой папки — подсказка без команды:
  «создайте папку вида <список видов папок, разрешающих этот вид>».
- Диагностика: `code: folder.doc_type_not_allowed`, `severity` (`error` в `sync`/`validate`),
  `path`, `message` «<вид> не кладут в папку вида <вид папки>; разрешены: …»,
  `location: {doc_type, dir_type, folder, allowed}`, `suggested_fixes: [{kind: "move",
  replacement: "todoc docs move --from <path> --to <папка>/<имя> --preview",
  basis: "dir_type.allowed_doc_types", autofixable: false}]`.
- `scan_and_validate` дописывает эти диагностики к `diags` после сборки `documents`; так их
  получают `sync`, `validate`, `check` и виртуальная проверка `docs move`.
- **Ошибка размещения не блокирует запись** ([[agent-friendly-product-spec#p-folder-layers|П1]]: «проверка, не запрет»; [[architecture-spine#ad-placement-not-blocking|AD-24]] хребта): все места, где писатель
  отказывает при любой ошибке базы, считают только `blocking_errors(...)` —
  `move.py:135` (`move.baseline_invalid`), `move.py:214` (`move.validation_failed`),
  `move.py:292`, `folderize.py:244`, `history.py:799` (через `validate_files`), `migrate.py:249` и
  `migrate.py:533`. Гейт и `validate` по-прежнему видят `error`.
- **Предпросмотры.** `docs new` строит путь до плана записи (`cli.py:2110-2170`) — вызывает
  `placement_diagnostics` для одного виртуального документа (путь, вид из `--doc-type` или
  шаблона, `dir_type` по `effective_dir_type` и папкам индекса, плюс папки, которые создаст
  запись — их вид разрешается правилами `resolve_type`) с `severity="warning"` и передаёт их в
  `_emit_command_result(..., diagnostics=...)` и на предпросмотре, и на `--apply`. `docs move`:
  `MovePlan.diagnostics` сейчас — только находки переписывания ссылок и `pin_type`, а диагностики
  виртуального состояния `validate_files` возвращает и выбрасывает; поэтому `plan_relocation`
  (`move.py:141-192`) берёт из `virtual["diagnostics"]` записи `folder.doc_type_not_allowed` с
  `path == target`, переводит в `severity: warning` и добавляет к `findings` (как
  `move.pin_type_unavailable`); `plan_hash` от диагностик не зависит, `apply_move` (`move.py:292`)
  предупреждение не блокирует; `docs_move` (`cli.py:6121-6150`) отдаёт их как сейчас. `guidance_for` (`output/guidance.py:15`) сам разрешает только
  ошибки, поэтому обе команды при наличии предупреждения передают
  `guidance=guidance_for(diags, codes=("folder.doc_type_not_allowed",))`; для этого
  `_emit_command_result` (`cli.py:1357`) получает необязательный параметр `guidance` (добавлением,
  прежние вызовы не меняются).
- **Описатель.** `KIND_FIELDS["dir_type"]` (`descriptors.py:110`) получает `allowed_doc_types`;
  `descriptor_diagnostics` проверяет форму: список непустых строк без повторов, иначе
  `config.invalid_schema`. Вид, которого ещё нет в реестре, допустим: в новой базе списки слоёв
  называют виды, которые пользователь заведёт позже (`types create`).
- **Движок по умолчанию** (`config.py:60-83, 220-229`, `typing_system/resolver.py:21-30`):
  `RESERVED_DIR_TYPES` и `default_directory_rules()` получают `ideas` → `idea`, `audits` → `audit`,
  `notes` → `notes` (по имени папки, на любой глубине, приоритет 100); `init_dataset` создаёт
  описатели `idea`, `audit`, `notes` и пишет `allowed_doc_types` по таблице §4.3 в описатели
  `idea` (`idea`), `plan` (`plan`, `after_plan`, `roadmap`), `state` (`state_doc`, `spec_doc`,
  `architecture_doc`), `notes` (`note`), `research` (`research_report`, `research_note`,
  `competitive_analysis`), `audit` (`audit_report`); `DIR_TYPE_DESCRIPTIONS` — описания по §4.3
  (вопрос слоя и «что сюда не кладут»).
- **`audit_report` в демо.** `required_sections: ["## Вердикт"]`, `any_of_sections:
  ["## Находки", "## P0 — критические баги (все доказаны эмпирически)"]`; бланк `template.md` и
  промпт создания — новый формат из четырёх разделов (§4.3); описание — когда применять и когда
  нет. Движок умеет одну группу «хотя бы одна из»; разделы «Охват и метод» и «Действия»
  обязательны по бланку и промпту, машинная проверка — с проверками журнала разбора (волна 5).
- **`explanation` в демо** — новый `doc_type` по `create-type.md`: описание «объяснение идеи или
  устройства для пользователя (Diátaxis: explanation); не инструкция и не описание текущей
  реализации», `required_sections: ["## Связанные тексты"]` — единственный раздел, общий для всех шести файлов
  `user/explanation/*` (сверено 2026-12-08), бланк, четыре промпта; правило `fm-explanation` по образцу
  соседей.

Файлы:
- Create: `src/todoc/application/placement.py`.
- Modify: `src/todoc/service.py:95-160`, `src/todoc/typing_system/descriptors.py:110,252-300`, `src/todoc/typing_system/resolver.py:21-30`, `src/todoc/config.py:60-83,220-229`, `src/todoc/cli.py:2021-2055` (`explain_path`), `src/todoc/application/read.py:107-125` (`explain_path_info`), `src/todoc/cli.py:2110-2170` (`docs_new`), `src/todoc/cli.py:6121-6150` (`docs_move`), `src/todoc/application/move.py:135,214,292`, `src/todoc/application/folderize.py:244`, `src/todoc/application/migrate.py:249,533`, `src/todoc/data/guidance/ru.json`.
- Demo: `demo/.todoc/dir_types/{idea,plan,state,notes,research}/type.json`, `demo/.todoc/dir_types/audit/type.json` (новый), `demo/.todoc/rules/directory-rules.json` (`demo-dir-audits`), `demo/.todoc/doc_types/audit_report/*`, `demo/.todoc/doc_types/explanation/*` (новый), `demo/.todoc/rules/document-rules.json` (`fm-explanation`).

### Швы прямой совместимости (Forward Seams)

| Шов | Для какой волны | Что закладываем сейчас | Чего не строим |
|---|---|---|---|
| `allowed_doc_types` у `dir_type` + `placement_diagnostics` | 16 (`plan_folder`: вид папки по главному файлу; `tasks` — записи) | функция берёт вид папки из `folders` индекса — новый способ назначать вид папки её не меняет | `plan_folder`, проверку записей |
| `NON_BLOCKING_CODES` / `blocking_errors` | 5, 7 (`intake.*`, `state.anchor_missing` — тоже «проверка, не запрет» для писателей, если владелец решит так же) | один список кодов, которые видит гейт, но не писатели | новые коды в списке |
| Вид папки `audit`, папки `audits/` на любой глубине, `audit_report` по §4.3 | 5 (журнал разбора), 7 (аудит сверки `state`) | папка, вид документа и бланк нового формата | проверки `intake.*` и разделов журнала |
| Вид папки `notes` в движке | 7 (неподтверждённое → заметки) | `notes/` на любой глубине в любой базе, список `note` | переходы заметок |
| `allowed_doc_types` у `state` | 7 (`state/<cap>/spec.md`) | `spec_doc` уже разрешён в `state` — перенос спек волны 7 не даст ошибок | перенос спек |
| `explain-path` → `allowed_doc_types` | 3, 11 (навигатор отвечает «куда это положить») | поле в ответе про папку | — |
| `doc_type: explanation` | 9 (книга использования, `usage-page`) | вид для объяснений | перенос в `core` |

### Дельты живых документов

| Документ | Дельта | Что меняется |
|---|---|---|
| `demo/projects/todoc/state/04-config-and-types.md` | MODIFIED | описатель `dir_type`: ключ `allowed_doc_types`, проверка размещения, зарезервированные `ideas`/`audits`/`notes` |
| `demo/projects/todoc/state/06-validation-and-diagnostics.md` | MODIFIED | код `folder.doc_type_not_allowed`; «ошибка размещения не блокирует писателей» |
| `demo/projects/todoc/state/13-demo-dataset.md` | MODIFIED | папки `audits/`, `constitution/`; бенчмарк — в аудитах; вид `explanation` |
| `demo/projects/todoc/state/README.md`, `state/10-testing-and-quality.md` | MODIFIED | ссылки на `15-benchmark` → `audits/benchmark.md` |
| `demo/projects/todoc/state/15-benchmark.md` | REMOVED (перенос) | → `demo/projects/todoc/audits/benchmark.md`, `doc_type: audit_report` |
| `demo/projects/todoc/plan/{competitive-analysis,constitution,implementation-plan}.md` | REMOVED (перенос) | → `.research/`, `constitution/`, `archive/plan/` |
| `demo/projects/todoc/user/explanation/*.md` (6) | MODIFIED | `doc_type: state_doc` → `explanation` |
| `demo/projects/todoc/references/cli/*.md`, `references/diagnostics.md`, `records/diagnostics/folder-doc-type-not-allowed.json`, `records/code_modules/*.json`, `code/**/*.md` | ADDED / MODIFIED | перегенерация и описания модулей (задача 6) |
| `demo/projects/todoc/HOME.md`, `README.md` (корень), `demo/projects/todoc/README.md` | MODIFIED | счётчики, ссылки на перенесённые документы |

## 5. Задачи

### Задача 1: проверка размещения в `sync`/`validate`, писатели не блокируются

**Файлы:**
- Create: `src/todoc/application/placement.py`
- Modify: `src/todoc/service.py:95-160`, `src/todoc/typing_system/descriptors.py:110,252-300`, `src/todoc/application/move.py:135,214,292`, `src/todoc/application/folderize.py:244`, `src/todoc/application/migrate.py:249,533`, `src/todoc/data/guidance/ru.json`
- Test: `tests/unit/test_placement.py` (новый), `tests/cli/test_cli_placement.py` (новый); регрессия — `tests/cli/test_type_assets_cli.py` (проверки описателей)

**Интерфейсы:**
- Consumes: `effective_dir_type`, `is_archived_path` (`service.py:33-52`); `self.registry_types.dir_types`; `_diag`-форма диагностики валидатора.
- Produces: функции модуля `placement` (сигнатуры — §4); диагностика `folder.doc_type_not_allowed` (§4).

- [x] **Шаг 1: падающие тесты** `tests/unit/test_placement.py`:
  - `test_foreign_type_reported_with_move_fix` — документы-словари: `projects/p/plan/a.md` с `attributes.doc_type="audit_report"`, папки `projects/p/plan` (`plan`), `projects/p/audits` (`audit`), описатели с `allowed_doc_types` → одна ошибка; `location.allowed == ["plan","after_plan","roadmap"]`; `suggested_fixes[0].replacement == "todoc docs move --from projects/p/plan/a.md --to projects/p/audits/a.md --preview"`;
  - `test_rule_assigned_type_not_checked` — тот же документ без `doc_type` в `attributes` (вид назначен правилом) → пусто;
  - `test_no_allowed_list_no_restriction`, `test_archived_skipped`, `test_record_skipped` (`entity_type` в документе);
  - `test_suggest_flat_layout` — база без `projects/`: подсказка ищет по всему корню;
  - `test_suggest_same_project_nearest` — две папки `audits` в `projects/p` и `projects/q` → выбрана из `p`; при двух подходящих в `p` — ближайшая по общему префиксу, затем короче путь, затем по алфавиту; нет подходящей → `suggested_fixes == []`, в `message` — виды папок, разрешающих вид;
  - `test_blocking_errors_filters_placement` — `[{code: folder.doc_type_not_allowed, severity: error}, {code: x, severity: error}]` → только второй.
  Run: `.venv/bin/python -m pytest tests/unit/test_placement.py -q` → FAIL (нет модуля).
- [x] **Шаг 2:** `placement.py` по §4; `KIND_FIELDS["dir_type"]` + проверка формы в `descriptor_diagnostics` (`config.invalid_schema`) с тестами в `tests/unit/test_placement.py` (`test_descriptor_allowed_doc_types_shape`: не список / пустая строка / повтор → `config.invalid_schema`; вид, которого нет в реестре, — без диагностики). Run: `tests/unit/test_placement.py tests/cli/test_type_assets_cli.py -q` → PASS.
- [x] **Шаг 3: сквозные тесты** `tests/cli/test_cli_placement.py` на временной базе (`todoc init` + описатели `plan`/`audit` с `allowed_doc_types` + тип `audit_report`):
  - `test_sync_accepts_and_reports` — файл с `doc_type: audit_report` в `plan/` → `sync --apply`: статус `synced`, `ok: false`, ошибка с кодом; `validate --all` — выход ≠ 0 (код 3) с тем же кодом;
  - `test_move_not_blocked_by_placement_error` — при такой ошибке `docs move` этого файла в `audits/` проходит предпросмотр и `--apply`; после — `validate` чист;
  - `test_move_blocked_by_other_error` — битая ссылка в базе → `move.baseline_invalid`, как раньше;
  - `test_folderize_not_blocked_by_placement_error`;
  - `test_revert_move_not_blocked_by_placement_error` — перенос аудита в `audits/`, затем `todoc revert <rev> --path <новый путь>` возвращает его в `plan/`: предпросмотр и `--apply` проходят (виртуальная проверка `history.py:799`), `validate` снова показывает ошибку;
  - `test_migrate_flat_not_blocked_by_placement_error` — плоская база с такой ошибкой: `project migrate-flat --into p` проходит предпросмотр и `--apply` (`migrate.py:249,533`), ошибка остаётся у перенесённого пути.
  Run → FAIL.
- [x] **Шаг 4:** вызов в `scan_and_validate`; `blocking_errors` в шести местах из §4. Run: `tests/cli/test_cli_placement.py tests/unit/test_placement.py tests/unit/test_move*.py tests/cli/test_cli_docs_move.py tests/unit/test_folderize.py tests/unit/test_migrate.py -q` → PASS.
- [x] **Шаг 5:** подсказка `folder.doc_type_not_allowed` в `ru.json` (словарь: `hint` «Документ этого вида не кладут в эту папку. Перенесите его командой из suggested_fixes (предпросмотр → --apply --if-hash) или, если вид указан неверно, исправьте doc_type в шапке», `skills: ["docs/todoc-docs"]`, `docs: ["doc:state-config-types", "doc:state-validation"]` — id документов, как у соседних записей каталога) — дописыванием перед закрывающей скобкой; тест `test_placement_code_has_hint` в `tests/unit/test_placement.py` (запись есть, `hint` непустой, скил существует) — PASS.
- [x] **Шаг 6:** узкий прогон `tests/unit tests/cli -q -k "placement or move or folderize or migrate or revert or descriptor or guidance"` → PASS; покрытие нового модуля: `.venv/bin/python -m coverage run --branch -m pytest -q tests/unit/test_placement.py tests/cli/test_cli_placement.py && .venv/bin/python -m coverage report --include=src/todoc/application/placement.py` → 100% строк и ветвей; коммит `feat(placement): allowed_doc_types check in sync/validate, non-blocking for writers (wave 2, task 1)`.

### Задача 2: предупреждение в предпросмотре `docs new` и `docs move`

**Файлы:**
- Modify: `src/todoc/cli.py:1357-1366` (`_emit_command_result`, параметр `guidance`), `src/todoc/cli.py:2110-2170` (`docs_new`), `src/todoc/cli.py:6121-6150` (`docs_move`), `src/todoc/application/move.py:141-192` (`plan_relocation`)
- Test: `tests/cli/test_cli_placement.py`

**Интерфейсы:**
- Consumes: `placement_diagnostics(..., severity="warning")`, `resolve_type`, `effective_dir_type`, `guidance_for(diagnostics, *, codes=())`.
- Produces: `diagnostics` с предупреждением и `guidance` в ответах предпросмотра и `--apply`; форма `data.result` прежняя.

- [x] **Шаг 1: падающие тесты**:
  - `test_docs_new_preview_warns` — `docs new --doc-type audit_report --path plan/x.md --preview` → `ok: true`, `diagnostics[0].code == "folder.doc_type_not_allowed"`, `severity == "warning"`, `guidance.items` содержит код; `--apply --if-hash <plan_hash>` → выход 0, файл создан, предупреждение то же;
  - `test_docs_new_new_folder_type_resolved` — `--path notes/sub/x.md` с видом `audit_report` при несуществующей `notes/sub` → предупреждение (вид папки разрешён правилом `reserved-notes`);
  - `test_docs_new_allowed_no_warning` — `--doc-type audit_report --path audits/x.md` → `diagnostics == []`;
  - `test_docs_move_preview_warns` — перенос аудита из `audits/` в `plan/` → предупреждение на предпросмотре, `--apply` проходит.
  Run → FAIL.
- [x] **Шаг 2:** реализация по §4. Run: `tests/cli/test_cli_placement.py tests/cli/test_cli.py tests/cli/test_cli_extra.py tests/cli/test_cli_docs_move.py -q` → PASS.
- [x] **Шаг 3:** коммит `feat(docs): placement warning in docs new/move preview (wave 2, task 2)`.

### Задача 3: зарезервированные `ideas`, `audits`, `notes` и описания слоёв в движке

**Файлы:**
- Modify: `src/todoc/typing_system/resolver.py:21-30`, `src/todoc/config.py:60-83,220-229`, `src/todoc/cli.py:2021-2055` (`explain_path`), `src/todoc/application/read.py:107-125`
- Test: `tests/cli/test_cli_placement.py`; регрессия — `tests/cli/test_cli.py`, `tests/cli/test_cli_project.py`, `tests/cli/test_project_init_layout_switch.py`

**Интерфейсы:**
- Produces: правила `reserved-ideas`, `reserved-audits`, `reserved-notes`; описатели `idea`, `audit`, `notes` в новой базе; `allowed_doc_types` слоёв; поле `allowed_doc_types` в ответе `explain-path` про папку.

- [x] **Шаг 1: падающие тесты**: `todoc init` → в `directory-rules.json` три новых правила; описатели `idea`/`audit`/`notes` есть, у шести слоёв `allowed_doc_types` по §4.3; `explain-path audits` и `explain-path ideas/a/audits` → `dir_type: audit`, `allowed_doc_types: ["audit_report"]`; папка без списка → `allowed_doc_types: null`. Run → FAIL.
- [x] **Шаг 2:** реализация. Проверить, что существующие тесты `init` и снимки конфигурации обновлены осознанно (`rg -n "reserved-archive|dir_types" tests/` — каждое падение — ожидаемое новое правило). Run: `tests/unit -q -k "init or config or explain"` и `tests/cli -q -k "init or explain"` → PASS.
- [x] **Шаг 3:** коммит `feat(config): reserve ideas/audits/notes folders, layer allowed_doc_types (wave 2, task 3)`.

### Задача 4: демо — описатели слоёв, `audit_report` по §4.3, тип `explanation`

**Файлы:**
- Modify: `demo/.todoc/dir_types/{idea,plan,state,notes,research}/type.json`, `demo/.todoc/rules/directory-rules.json`, `demo/.todoc/doc_types/audit_report/{type.json,template.md,prompts/*}`, `demo/.todoc/rules/document-rules.json`
- Create: `demo/.todoc/dir_types/audit/type.json`, `demo/.todoc/doc_types/explanation/{type.json,template.md,prompts/create.md,prompts/read.md,prompts/edit.md,prompts/delete.md}`
- Test: `tests/unit/test_demo_placement.py` (новый), `tests/unit/test_demo_prompts_policy.py` (счётчик типов 73 → 74)

- [x] **Шаг 1:** снимок нарушителей до правки: на копии демо (`cp -r demo /tmp/kb`) с описателями этой задачи — `validate --root /tmp/kb --all`, выписать все `folder.doc_type_not_allowed`. Ожидается ровно: `plan/competitive-analysis.md`, `plan/constitution.md`, `plan/implementation-plan.md`; `state/15-benchmark.md` нарушителем не будет (вид `state_doc` разрешён) — он переносится по решению задачи 1 плана. Любой другой нарушитель — в задачу 5 с решением по §4.3 (не молча).
- [x] **Шаг 2:** описатели по §4.3 (описание: вопрос слоя, что сюда кладут и что нет, `allowed_doc_types`), новый `audit` и правило `demo-dir-audits` (`basename: audits`, приоритет 100); `audit_report` — секции по §4; `explanation` — по `create-type.md` буквально, `required_sections: ["## Связанные тексты"]`. Тест `tests/unit/test_demo_placement.py`: у шести слоёв демо `allowed_doc_types` равны таблице §4.3; описатель `audit` есть; тип `explanation` есть. Счётчик в `test_demo_prompts_policy.py` — 74.
- [x] **Шаг 3:** `check-config --root demo` — 0 ошибок; коммит вместе с задачей 5 (иначе демо в промежутке невалидно).

### Задача 5: перенос нарушителей в демо

**Файлы:**
- Delete/Create (перенос): `demo/projects/todoc/plan/competitive-analysis.md` → `demo/projects/todoc/.research/competitive-analysis.md`; `demo/projects/todoc/plan/constitution.md` → `demo/projects/todoc/constitution/constitution.md`; `demo/projects/todoc/plan/implementation-plan.md` → `demo/projects/todoc/archive/plan/implementation-plan.md`; `demo/projects/todoc/state/15-benchmark.md` → `demo/projects/todoc/audits/benchmark.md`
- Modify: `demo/projects/todoc/user/explanation/*.md` (6), `demo/projects/todoc/records/documents/{competitive-analysis,constitution,implementation-plan,15-benchmark}.json` (`source_path`), `demo/projects/todoc/records/metrics/bench-*.json` (ссылки на бенчмарк, если путь в них), ссылки в `demo/projects/**` (переписывает `docs move`; остаток — вручную), `demo/projects/todoc/bugs/archive/bug-docs-move-wikilink-ambiguous-record-twin.md` (если воспроизведётся)
- Test: `tests/unit/test_demo_placement.py`

- [x] **Шаг 1: падающий тест** в `tests/unit/test_demo_placement.py`: `validate` демо (через `DatasetService` или CLI) — 0 `folder.doc_type_not_allowed`; `demo/projects/todoc/audits/benchmark.md` есть, `state/15-benchmark.md` нет; у шести `user/explanation/*.md` `doc_type: explanation`. Run → FAIL.
- [x] **Шаг 2: переносы** — по одному, каждый: `TODOC_PROJECT=todoc todoc docs move --root demo --from <из> --to <в> --preview` → `--apply --if-hash <plan_hash>`. При `move.wikilink_ambiguous` ([[bug-docs-move-wikilink-ambiguous-record-twin]], двойник `records/documents/<stem>.json`) — перенос `git mv`, относительные ссылки и вики-ссылки переписать по `rg -n "<stem>" demo/projects`, `sync --apply` по списку изменённых файлов; в [[bug-docs-move-wikilink-ambiguous-record-twin]] — новое воспроизведение. После каждого: `rg -n "<старый путь>" demo/projects --glob '!**/archive/**'` — только строки журналов; `source_path` двойника — новый путь (`records edit --patch-file` или прямая правка + `sync`).
- [x] **Шаг 3: бенчмарк → отчёт аудита.** В `audits/benchmark.md`: `doc_type: audit_report`, `status: active`; разделы «Охват и метод» (команда воспроизведения и что измеряется — из прежнего «Воспроизведение»), «Вердикт» (итог K1–K30 и измерения K22/K27 — прежний вводный текст), «Находки» (таблица «утверждение | вердикт | доказательство | действие» по K19, K22, K27, обзор идей — только то, что было в документе), «Действия» («нет» или ссылки, если были). Факты не добавлять и не терять: `diff` смысловых чисел до/после (29,9; 500; 0,89; 0,86; 0,96; 12; 3654; 1077).
- [x] **Шаг 4: объяснения** — шесть файлов: `doc_type: state_doc` → `explanation` прямой правкой шапки, `sync --apply`; `validate` — 0 `markdown.section.missing` (если есть — привести разделы к типу, не меняя смысла).
- [x] **Шаг 5:** Run: `tests/unit/test_demo_placement.py -q` → PASS; `validate --root demo --all` = 0; `tools/linkcheck.py` — 0. Коммит задач 4–5: `chore(demo): layer allowed_doc_types, audit/explanation types, move misplaced docs (wave 2, tasks 4-5)`.

### Задача 6: факты, живые документы, закрытие волны

**Файлы:**
- Modify (генерация): `demo/projects/todoc/references/cli/*.md`, `demo/projects/todoc/references/diagnostics.md`, `demo/projects/todoc/records/cli_commands/*.json`, `demo/projects/todoc/records/code_modules/*.json`, `demo/projects/todoc/records/test_suites/*.json`, счётчики `README.md` и `demo/projects/todoc/HOME.md`
- Create: `demo/projects/todoc/records/diagnostics/folder-doc-type-not-allowed.json` (генератор + ручные `cause`/`fix`), `demo/projects/todoc/code/application/placement.md` (описание модуля)
- Modify: `demo/projects/todoc/code/**/*.md` описаний изменённых модулей (`stale` покажет), `demo/projects/todoc/state/{04-config-and-types,06-validation-and-diagnostics,13-demo-dataset,README,10-testing-and-quality}.md`, `demo/projects/todoc/plan/agent-friendly-product-spec.md` (задача 1 — чекбоксы, §8), `demo/projects/todoc/plan/roadmap-agent-code-orientation.md` (паспорт волны 2, §5)

- [x] **Шаг 1:** `env PYTHONPATH=src:packages/skill-manager/src:packages/session-mining/src .venv/bin/python tools/gen_code_docs.py all`; в `records/diagnostics/folder-doc-type-not-allowed.json` — `cause` («`doc_type` из шапки не входит в `allowed_doc_types` вида папки») и `fix` («перенести командой из `suggested_fixes` или исправить `doc_type`; вид, назначенный правилом папки, не проверяется»); `sync --apply`; повторный `gen_code_docs.py all --check` → `changed: {}`; `counters` → `counters --check` = 0.
- [x] **Шаг 2:** описания модулей: `stale --root demo --project todoc` → по каждому `code/**/*.md` сверить `loc`, тесты, коды отказа, символы с записью `code_module` (генератор append-only: исчезнувшее помечается `removed: true`); новый `code/application/placement.md` по образцу соседей (`doc_type: module_doc`, `derived_from` на `#/facts`); `stale --reanchor <путь>` → `--apply --if-hash <expected_hash>`; итог `data.result.stale == 0`.
- [x] **Шаг 3:** дельты живых документов (§4) — правки `state/04`, `state/06`, `state/13`, ссылки `state/README`, `state/10`; `sync --apply`.
- [x] **Шаг 4: полный гейт** — `pytest` целиком через фоновый процесс зелёный; `validate --root demo --all` = 0; `linkcheck` 0; `stale` = 0; `plan portfolio --doc-type 'plan|idea|after_plan|roadmap'` — у плана нет `missing`, `jargon`, `file_collisions`, `duplicate_assignments`; `git diff --check`.
- [x] **Шаг 5:** отметить чекбоксы задачи 1 в `agent-friendly-product-spec.md` и строку §8; в карте — `Статус волны: done (план: [[wave-02-folder-placement-check]])` и строка §5; этот план — `status: done` только по фразе владельца. Коммит `docs(wave-2): regenerate facts, close wave 2 (task 6)`.

## 6. Definition of Done

- Все шаги задач 1–6 отмечены; критерии успеха 1–6 выполнены и проверены командами.
- Полный `pytest` зелёный; покрытие строк и ветвей `src/todoc` — 100%.
- `validate --root demo --all` = 0; `tools/linkcheck.py` — 0 битых; `stale --root demo --project todoc` = 0.
- `gen_code_docs all --check` = 0, `counters --check` = 0; у нового кода есть подсказка и запись `diagnostic_code` с `cause`/`fix`.
- `plan portfolio`: у плана `wave_cards_lint` без `missing` и `jargon`, нет `file_collisions` и `duplicate_assignments`.

## 7. Риски и митигации

| Риск | В×В | Митигация | Владелец |
|---|---|---|---|
| Новые правила `reserved-*` в `init` меняют снимки конфигурации и тесты, которые кладут в `notes/`/`audits/`/`ideas/` документы других видов | С×С | задача 3, шаг 2: каждое падение разобрать — ожидаемое ли это новое правило; поведение тестов не подгонять | исполнитель |
| Ошибка размещения блокирует писателей (move/folderize/migrate/revert отказывают при любой ошибке) | В×В | `blocking_errors` в шести местах + сквозные тесты задачи 1 | исполнитель |
| `docs move` отказывает `move.wikilink_ambiguous` у документов с двойниками ([[bug-docs-move-wikilink-ambiguous-record-twin]]) | В×С | обход `git mv` + ручная правка ссылок и `source_path`, воспроизведение в баг | исполнитель |
| Превращение бенчмарка в отчёт аудита теряет числа | С×С | шаг 3 задачи 5: сверка чисел до/после | исполнитель |
| Папка навыка с именем `adr` (`harness/skills/coding/review/adr/`) получает вид папки `adr`; если в будущем `adr` получит список — навык станет нарушителем | Н×С | в этой волне у `adr` списка нет; при введении — правило по пути, а не по имени | волна, вводящая список |
| `docs new` в ещё несуществующую папку: вид папки неизвестен до создания | С×Н | вид разрешается правилами `resolve_type` по будущему пути (тест `test_docs_new_new_folder_type_resolved`) | исполнитель |

## 8. Прогресс и отклонения

- `2026-12-08` — план создан скилом `bmad-wave-plan` по карточке волны 2 и задаче 1 плана `agent-friendly-product-spec`; ворота готовности — см. ниже. При сборе найдено: писатели отказывают при любой ошибке базы — правило «ошибка размещения не блокирует писателей» выведено из [[agent-friendly-product-spec#p-folder-layers|П1]] и записано в хребет как [[architecture-spine#ad-placement-not-blocking|AD-24]] тем же коммитом; реализация — задача 1. Код `config.unknown_doc_type` не вводится: вид из списка, которого ещё нет в реестре, допустим.
- `2026-12-08` — ворота готовности: **PASS** — готов к исполнению. Трассировка полна (таблица §1, отложены только
  `plan_folder`/`tasks` — волна 16 по карте); архитектурные опоры — [[architecture-spine#ad-folder-layer-dir-type|AD-8]], [[architecture-spine#ad-diagnostic-families|AD-9]], [[architecture-spine#ad-cli-additive|AD-10]], [[architecture-spine#ad-placement-not-blocking|AD-24]]; запретных слов нет;
  у задач пути, интерфейсы и команды проверки; волна 1 закрыта; `plan portfolio` — у плана нет `missing`, `jargon`,
  коллизий файлов. Идея `[[agent-code-orientation]]` остаётся в `covers` плана `agent-friendly-product-spec` (как у
  волны 1) — `plan bind` не нужен, чтобы не было двойного назначения.
- `2026-12-08` — самопроверка плана по коду (вопрос владельца «готов к реализации?»), исправлено: (1) `docs move` —
  диагностики виртуального состояния в `MovePlan` не попадают, предупреждение добавляет `plan_relocation` (задача 2);
  (2) имена команд — `todoc revert` и `project migrate-flat`, а не `history revert`/`project migrate`; (3) сквозные тесты
  на `revert` и `migrate-flat` (критерий 3 их обещал, тестов не было); (4) тест подсказки для базы без `projects/` и
  порядок выбора папки; (5) команда проверки 100% покрытия нового модуля.
- `2026-12-08` — задача 1 исполнена. Отклонения от плана по коду: у `docs move` опции `--from`/`--to`, а не
  `--source`/`--target` — исправлено в подсказке `suggested_fixes` и в тексте плана; `validate` с ошибкой выходит с кодом 3;
  в подсказке каталога — id документов `doc:state-config-types`, `doc:state-validation`. Проверено: без фильтра
  `blocking_errors` четыре сквозных теста писателей падают.
- `2026-12-08` — задачи 2 и 3 исполнены. Задача 3, разбор падений полного `pytest` (осознанно, не подгонкой): документ
  в `archive/ideas/` теперь имеет вид папки `idea` (как `archive/plan/` — `plan`), признак `archived` прежний; фикстура
  `test_sync` держала `doc_type: note` в `plan/` — вид снят, смысл теста (план с `derived_from`) прежний.
- `2026-12-08` — задачи 4–5 исполнены. Снимок нарушителей на копии демо — ровно три ожидаемых (`plan/competitive-analysis`,
  `plan/constitution`, `plan/implementation-plan`). Штатно `docs move` прошли `implementation-plan` и `15-benchmark`
  (у бенчмарка на предпросмотре — предупреждение размещения, вид сменён после переноса). Обходы: `constitution` —
  `move.wikilink_ambiguous` ([[bug-docs-move-wikilink-ambiguous-record-twin]], воспроизведение дописано); `competitive-analysis` — `move.path_invalid` на папке
  `.research/` (новый [[bug-docs-move-refuses-dot-folder]]: проверка переносимости снимает ведущую точку). Оба — `git mv`, относительные ссылки
  переписаны скриптом (61 и 43 файла, включая `README.md` и `docs/README.md`), `source_path` двойников поправлен.
  Тип `explanation` получил `allowed_statuses` (`active`, `deprecated`) и ключ `prompts`; `validate --root demo --all` = 0.
- `2026-12-08` — задача 6: факты перегенерированы (новые записи `application-placement`, `folder-doc-type-not-allowed` с `cause`/`fix`, наборы тестов), описания 10 модулей сверены и переякорены (`stale` = 0, новый `code/application/placement.md`), дельты `state/04`, `06`, `13`, `README`; полный `pytest` — 3250 passed, 7 skipped; гейт зелёный. Волна исполнена; `status: done` плана — по фразе владельца.
