---
id: "doc:projects/todoc/plan/subagent-team-task.md"
title: "Волна 18: Задачу решает команда субагентов, и дешёвые модели не сбиваются"
doc_type: plan
lang: ru
created: 2026-12-08
updated: 2026-12-09
status: "active"
wave: 18
roadmap: doc:projects/todoc/plan/roadmap-agent-code-orientation.md
depends_on_waves: [2]
tags: ["plan", "wave", "subagents", "kilo", "planning"]
related: ["[[roadmap-agent-code-orientation]]", "[[agent-friendly-product-spec]]", "[[architecture-spine]]", "[[folder-placement-check]]"]
covers: ["doc:projects/todoc/ideas/agent-code-orientation.md"]
derived_from: ["projects/todoc/ideas/agent-code-orientation.md#section:Предложение@sha256:747587ce9e694cbed57f7eeee9e8032ba7c6184018e57a13eaada6aeb9928385"]
---

# Волна 18: Задачу решает команда субагентов, и дешёвые модели не сбиваются — план реализации

> **Резюме волны для занятого человека (без погружения в контекст):**
> - **Суть простыми словами:** задача — папка плана, где лежат план, исследования, общий контекст задачи, аудиты и задачи-записи; у каждого субагента (исследователь, контекст-менеджер, планировщик, аудитор, реализатор, ревьюер, тестер) есть документ-роль с классом модели, скилами, разрешениями и шагами флоу, а конфиг субагентов Kilo собирается из ролей скриптом; флоу «задача командой» говорит, какая роль делает какой шаг, очередь работ ведёт этапы, а машина проверяет, что каждая задача самодостаточна.
> - **Зачем делаем сейчас:** владелец уже решает задачи командой субагентов в Kilo Code; опора для дешёвых моделей нужна сейчас, а проверка размещения волны 2 даёт папке плана список разрешённых видов документов.
> - **Что получим на выходе:** папка сама понимает, что она — папка плана; контекст задачи — документ по бланку с ограничением объёма, устаревает вместе с исследованиями; роли — документы в общем разделе, конфиг Kilo собирается из них одной командой и сверяется в гейте; задача без файлов, проверки, результата, ссылок на раздел плана и на контекст — ошибка проверки; вопросы человеку задаёт только оркестратор; пилот на реальной задаче записан.
> - **Чего в этой волне ТОЧНО НЕ делаем:** запуска моделей из программы — запускает Kilo; конкретных имён моделей в базе — только класс; перевода задач старых планов и проверок плана до и после реализации — это волна 16; изменения схемы очереди.

> **Исполнителю (агенту):** план самодостаточен — читай его, а не историю сессии.
> Работай по задачам сверху вниз; шаги отмечаются чекбоксами (`- [ ]`) в том же
> коммите, который делает шаг. Начинай всегда с первого неотмеченного.

**Цель:** папка с главным файлом `<имя папки>.md` вида `plan` получает вид `plan_folder` (новое совпадение правила папки `main_doc_type`); в ней один документ `task_context` (контекст задачи, ≤ 8000 символов текста); задачи — записи `task` v2 в `tasks/` со ссылками на план, контекст, раздел плана и роль; роли субагентов — документы `agent_role` в `projects/core/harness/agents/`; `tools/gen_kilo_agents.py` собирает из них `.kilo/agents/*.md`; узел флоу знает роль (`props.agent`); флоу `team-task` описывает работу команды; проверки `planning.*` и `agent_flow.agent_unknown` ловят формальные пропуски до умной модели.
**Спека:** задача 17 плана [agent-friendly-product-spec](agent-friendly-product-spec.md) (§4.19, решение [[agent-friendly-product-spec#p-team-task|П25]]; §4.17.1 — `plan_folder`, `task` v2; критерий успеха 15); карточка волны 18 карты [roadmap-agent-code-orientation](roadmap-agent-code-orientation.md); хребет [architecture-spine](../architecture/architecture-spine.md) — [[architecture-spine#ad-folder-layer-dir-type|AD-8]], [[architecture-spine#ad-diagnostic-families|AD-9]], [[architecture-spine#ad-cli-additive|AD-10]], [[architecture-spine#ad-placement-not-blocking|AD-24]], [[architecture-spine#ad-subagent-role-document|AD-25]], [[architecture-spine#ad-task-context-document|AD-26]].
**Стек:** Python 3.11, `click`, `jsonschema` (Draft 2020-12), `pytest`; без новых зависимостей.

## 1. Критерии успеха

1. В копии демо `todoc folderize --id <план>` превращает план в `plan/<slug>/<slug>.md`; после `sync --apply` `explain-path projects/todoc/plan/<slug>` → `dir_type: plan_folder`, `rule_source: rule:demo-plan-folder`, `allowed_doc_types: ["plan", "task_context", "research_report", "audit_report", "note"]`; `tree` и `explain-path` показывают один и тот же вид. Папка, где главный файл не `plan` (или его нет), остаётся прежнего вида.
2. Второй `task_context` в той же папке плана → `planning.context_duplicate` (error) у обоих путей; контекст длиннее 8000 символов текста (без шапки) → `planning.context_too_long` (warning); у каждого кода — подсказка в каталоге (`ru.json`) и тест.
3. Запись `task` с полем `plan` без любого из `context`, `plan_section`, `agent`, `files`, `steps` → `record.schema_violation`; задача, чей `plan`, `context`, `plan_section` (заголовок в главном файле) или `agent` (роль) не находится → `planning.task_ref_unresolved` (error, `location.field` называет поле); задача лежит не в `tasks/` папки своего `plan` → `planning.task_misplaced` (error) с командой переноса в `suggested_fixes`. Старые задачи без поля `plan` (снимки Jira, архив `session-mining`) не проверяются.
4. Узел `agent_flow` с `props.agent`, которого нет среди ролей, → `agent_flow.agent_unknown` (error); узел `ask-user` у роли, чей `mode` не `primary`, → `agent_flow.ask_user_subagent` (error); `flows step` отдаёт `node.agent`.
5. В `projects/core/harness/agents/` восемь документов `agent_role` (`orchestrator`, `researcher`, `context-manager`, `planner`, `auditor`, `coder`, `reviewer`, `tester`); проект перекрывает роль файлом с тем же именем в своём `harness/agents/`; `validate --root demo --all` = 0.
6. `tools/gen_kilo_agents.py --root demo --project todoc --out .kilo/agents --models .kilo/model-classes.json` пишет восемь файлов `.kilo/agents/<имя>.md` в формате Kilo (шапка `description`, `mode`, `model`, `temperature`, `steps`, `permission`; у оркестратора `permission.task` — `"*": deny` и `allow` для его ролей), пометку «сгенерировано из роли» и общий хвост; класса нет в файле моделей → `model` не пишется, в отчёте — предупреждение; чужие файлы папки не трогает; `--check` → выход 1 при расхождении; тест `test_kilo_agents_up_to_date` держит `.kilo/agents/` в гейте.
7. Флоу `agent_flow:team-task` (десять узлов §4.19 п. 5, роль у каждого рабочего узла) и роли у шагов `agent_flow:task-exec` проходят `validate`; `flows step --id agent_flow:team-task --at audit` → `node.agent == "auditor"`.
8. Пилот: реальная задача todoc пройдена через `team-task` в Kilo; в очереди записаны все этапы с `actor {kind: agent, id: <роль>, session_id}`; субагенты не задавали вопросов человеку; расход умной модели и число возвратов записаны в `projects/todoc/audits/team-task-pilot.md`.
9. Гейт: полный `pytest` зелёный, покрытие строк и ветвей `src/todoc` — 100%; `validate --root demo --all` = 0; `linkcheck` 0; `stale` 0; `gen_code_docs all --check` и `counters --check` = 0; `gen_kilo_agents --check` = 0.

### Аудит покрытия источников

| Источник | Пункт | Где покрыт | Статус |
|---|---|---|---|
| Карточка волны 18 | папка понимает, что она — папка плана, по главному файлу | Задача 1, критерий 1 | покрыт |
| Карточка волны 18 | в папке один контекст задачи, задачи — в `tasks/` | Задачи 1, 3, критерии 2, 3 | покрыт |
| Карточка волны 18 | контекст — документ по бланку с ограничением объёма; изменилось исследование — контекст устарел | Задача 4 (вид, бланк, `derived_from` на разделы исследований), Задача 3 (`planning.context_too_long`); устаревание — действующий `stale` | покрыт |
| Карточка волны 18 | роли — документы в общем разделе, проект может перекрыть роль | Задачи 4, 6, критерий 5 | покрыт |
| Карточка волны 18 | конфиг Kilo собирается одной командой, расхождение видно в гейте | Задача 7, критерий 6 | покрыт |
| Карточка волны 18 | задача без файлов, проверки, результата, ссылок на раздел плана и контекст — ошибка | Задачи 3, 4 (схема `task` v2), критерий 3 | покрыт |
| Карточка волны 18 | вопросы человеку задаёт только оркестратор | Задача 5 (`agent_flow.ask_user_subagent`), Задача 7 (хвост «человеку вопросов не задавать») | покрыт |
| Карточка волны 18 | каждый этап, исполнитель и сессия записаны в очереди | Задача 8 (флоу и скил оркестратора: `actor`), Задача 9 (пилот) | покрыт |
| Карточка волны 18 | пилот на реальной задаче: расход умной модели и возвраты записаны | Задача 9, критерий 8 | покрыт |
| Карточка волны 18 | не делаем: запуск моделей, имена моделей в базе, перевод старых задач, проверки до/после, схема очереди | §2 | покрыт |
| Карточка волны 18, шов | поле `plan` задачи станет ребром `part_of` (волна 4) | §4 «Швы» | покрыт |
| Карточка волны 18, шов | `task` v2 и `plan_folder` — общий формат для волн 16 и 17 | Задачи 1, 4; §4 «Швы» | покрыт |
| Карточка волны 18, шов | `model_class` вместо имени модели | Задачи 4, 7 | покрыт |
| Задача 17 плана | `plan_folder`, `match.main_doc_type`, `allowed_doc_types` по §4.19; тип папки `agents` с `agent_role` | Задачи 1, 4 | покрыт |
| Задача 17 плана | `task_context` по правилам создания типа; `planning.context_too_long`, `planning.context_duplicate` с подсказками | Задачи 3, 4 | покрыт |
| Задача 17 плана | схема `task` v2; `planning.task_ref_unresolved`, `planning.task_misplaced` | Задачи 3, 4 | покрыт |
| Задача 17 плана | вид `agent_role`; восемь ролей; `props.agent`; `agent_flow.agent_unknown` | Задачи 4, 5, 6 | покрыт |
| Задача 17 плана | `gen_kilo_agents.py` (+ `--check` в гейте), `.kilo/model-classes.example.json`, `.kilo/agents/*.md` | Задача 7 | покрыт |
| Задача 17 плана | флоу `team-task` и скилы ролей по `superpowers/writing-skills`; `task-exec` — роли у шагов | Задача 8 | покрыт |
| Задача 17 плана | пилот, отчёт `audits/team-task-pilot.md`; гейт, коммит | Задачи 9, 10 | покрыт |
| §4.19 п. 1 | состав папки: `<slug>.md`, `context.md`, `research/`, `audits/`, `tasks/NN-slug.json` | Задачи 1, 4, 8 (скил оркестратора) | покрыт |
| §4.19 п. 2 | шапка контекста `plan`, `derived_from`; семь разделов; ведёт `context-manager` | Задачи 4, 6, 8 | покрыт |
| §4.19 п. 3 | шапка роли: `description`, `mode`, `model_class`, `temperature`, `steps`, `permission`, `skills`, `flow_steps`; пять разделов | Задачи 4, 6 (`permission` — тремя плоскими ключами, см. «Найдено при сборе») | покрыт с уточнением |
| §4.19 п. 4 | генератор: перекрытие проектом, общий хвост, `model-classes.json` локальный, пометка, `--check`, чужие файлы не трогать | Задача 7 | покрыт |
| §4.19 п. 5 | десять узлов флоу, `ask-user` только у оркестратора | Задача 8, Задача 5 | покрыт |
| §4.19 п. 6 | очередь — диспетчер, схема не меняется | Задача 8 (скил оркестратора), §2 | покрыт |
| §4.19 п. 7 | поля `task` v2; схема; `task_ref_unresolved`; `task_misplaced` | Задачи 3, 4 | покрыт |
| §4.19 п. 8 | пилот | Задача 9 | покрыт |
| §4.17.1 | правило папки по типу главного файла; тип главного файла — из шапки и правил документов, без учёта вида папки (круга нет); вид следует за содержимым | Задача 1 | покрыт |
| §4.17.1 | `tasks/` получает вид `tasks` по имени; в базовые правила новой базы — добавить | Задача 1 (`default-tasks` в `init`) | покрыт |
| §4.17.1 против §4.19 п. 7 | форма шага: `{title, done}` (§4.17.1, пример) против `{text, verify, expected}` (§4.19, позднее решение [[agent-friendly-product-spec#p-team-task\|П25]]) | Задача 4: `{text, verify, expected}` обязательны, `done` — необязательный (отметка шага `records edit`); подтверждено владельцем 2026-12-08 | покрыт |
| §4.17.1 | `records create --plan`, ребро `part_of`, `records list --group-by plan`, перенос JSON-записи, `planning.plan_not_folder`, `planning.task_unlinked_plan`, `short_name`, перенос папки плана в архив целиком | — | отложен: волна 16 (по карте; волна 18 берёт только `plan_folder`, `task` v2 и `task_misplaced` — запись спеки §8 от 2026-12-08) |
| [[architecture-spine#ad-folder-layer-dir-type\|AD-8]] | слой папки объявляет только `allowed_doc_types` вида папки: `plan_folder` и `agents` — списками, `tasks` — без списка | Задачи 1, 2 | покрыт |
| [[architecture-spine#ad-diagnostic-families\|AD-9]] | каждый новый код — подсказка в `ru.json` и тест в том же коммите | Задачи 3, 5 | покрыт |
| [[architecture-spine#ad-cli-additive\|AD-10]] | командная строка и ответы — только добавлением | Задачи 1, 5 (`node.agent`) | покрыт |
| [[architecture-spine#ad-placement-not-blocking\|AD-24]] | новые коды не останавливают писателей (`NON_BLOCKING_CODES`) | Задача 3 (`planning.*` — тоже неблокирующие; дописано в [[architecture-spine#ad-task-context-document\|AD-26]] коммитом плана) | покрыт |
| [[architecture-spine#ad-subagent-role-document\|AD-25]] | источник — `agent_role`; `.kilo/agents` только генерируется; `model_class`; `ask-user` только у оркестратора; `agent_flow.agent_unknown` | Задачи 4–8 | покрыт |
| [[architecture-spine#ad-task-context-document\|AD-26]] | один контекст; `derived_from` на разделы исследований; ≤ 8000; поручение несёт id; ссылки задачи разрешаются; папка = поле `plan` | Задачи 3, 4, 8 | покрыт |
| Решение владельца [[agent-friendly-product-spec#p-team-task\|П25]] | «тип документа агент и доп скриптик для генерации конфигов кило»; папка задачи = папка плана; контекст — документ со своим бланком на якорях | Задачи 4, 6, 7 | покрыт |
| Найдено при сборе | шапка Markdown — YAML-lite: вложенных словарей нет (`permission: {…}` читается строкой) | Задача 4: `permission_edit`, `permission_bash`, `permission_task`; генератор собирает из них вложенный `permission` Kilo | покрыт |
| Найдено при сборе | вид папки вычисляется в двух местах `service.py` (полный обход и предпросмотр размещения) без знания документов | Задача 1: общая функция `main_doc_types` и параметр `main_doc_type` у `resolve_type` | покрыт |
| Найдено при сборе | `task_context` вне папки плана волна 2 не ловит: у обычных папок нет списка | Задача 3: `planning.context_outside_plan` (warning) не вводится — вид папки `plan` (список без `task_context`) и `folder.doc_type_not_allowed` закрывают основной случай; остальное — §7 | покрыт с уточнением |
| Найдено при сборе | подпапка `research/` папки плана без правила наследует вид `plan_folder` (`effective_dir_type`), где `research_report` разрешён | Задача 1 (тест), отдельное правило не нужно | покрыт |
| Найдено при сборе | выбор задачи пилота в источниках не записан | Задача 9, шаг 1: владелец выбирает задачу сам перед пилотом (ответ 2026-12-08 «Выберу сам перед пилотом») | покрыт |

## 2. Вне скоупа

- Запуск моделей и субагентов из todoc — запускает Kilo; todoc даёт роли, флоу, очередь и проверки.
- Конкретные имена моделей в базе — только `model_class`; сопоставление — локальный `.kilo/model-classes.json` (в `.gitignore`).
- `records create --plan`, ребро `part_of` и поле `plan` по ребру, `records list --group-by plan`, перенос JSON-записи командой, `planning.plan_not_folder`, `planning.task_unlinked_plan`, `short_name`, перенос папки плана в архив целиком (`tools/archive_terminal.py`), перевод задач старых планов и проверки плана до и после реализации (`clarify.open`, `artifact.requires_missing`) — волна 16 ([[agent-friendly-product-spec#p-plans-fit-architecture|П20]]); ребро `part_of` — волна 4 ([[agent-friendly-product-spec#p-universal-relations|П21]]).
- Изменение схемы `work_queue` — не меняется (§4.19 п. 6).
- Доставка ролей и видов `task_context`/`agent_role` в новую базу через `todoc init` — волна 9 «две книги» (встроенный раздел `core`); в этой волне `init` получает только виды папок `plan_folder`, `agents`, `tasks` и их правила.
- Перенос флоу в `core` (флоу документирования, [[agent-friendly-product-spec#p-agent-flows|П16]]) — волны 5 и 10; `team-task` живёт рядом с `task-exec` в `projects/todoc/records/agent_flows/`.
- Исправление [[bug-docs-move-wikilink-ambiguous-record-twin]] и [[bug-docs-move-refuses-dot-folder]] — только если владелец выберет их задачей пилота (задача 9).

## 3. Глобальные ограничения

- Командная строка меняется только добавлением; ключи конверта прежние ([[architecture-spine#ad-cli-additive|AD-10]], [[adr-cli-first]]). Новое: совпадение правила `match.main_doc_type`, поле `node.agent` в ответе `flows step`, необязательное `props.agent` у узла `agent_flow`.
- Каждый новый код (`planning.context_duplicate`, `planning.context_too_long`, `planning.task_ref_unresolved`, `planning.task_misplaced`, `agent_flow.agent_unknown`, `agent_flow.ask_user_subagent`) — запись в `src/todoc/data/guidance/ru.json`, тест «у кода есть подсказка» (по образцу `tests/unit/test_guidance_project_codes.py`) и запись `diagnostic_code` с ручными `cause`/`fix` в задаче 10 ([[architecture-spine#ad-diagnostic-families|AD-9]]).
- Схема `agent_flow` живёт в двух одинаковых копиях — `src/todoc/data/agent_flow/schema.json` и `demo/.todoc/entity_types/agent_flow/schema.json`; правятся вместе.
- Запись в базу — предпросмотр → `--apply --if-hash`; `types create` — `--apply --if-plan-hash`; писатели не запускать параллельно; `ru.json` — дописыванием, без пересериализации.
- Новые виды — строго по `projects/todoc/user/howto/create-type.md` (`types create` → `type.json`/`schema.json`/`template.md` → `check-config` → промпты create/read/edit/delete → проба `docs new`); в `type.json` после `types create` ключ `prompts` дописать руками.
- Новые скилы — по `process/superpowers/writing-skills` (шапка `name`/`description` «Use when…», разделы When to Use / Procedure / Pitfalls / Verification).
- Полный `pytest` зелёный (фоновый процесс с логом, ~11–14 мин); покрытие строк и ветвей `src/todoc` — 100%; `validate --root demo --all` = 0; `tools/linkcheck.py` — 0.
- Тексты документов — по-русски; в коде — английские docstring по образцу соседей.

## 4. Архитектура и файловая карта

**Вид папки по главному файлу.** Вид документа не зависит от вида папки (`validator.py:736` — `resolve_type(doc_rules, …)` без папок), поэтому круга нет: сначала разрешаются виды документов, затем папок. `resolve_type` получает необязательный параметр `main_doc_type: str | None` (вид файла `<папка>/<имя папки>.md`), `_match_one` для `kind: directory` понимает `match.main_doc_type` (строка) и возвращает специфичность `150` (между `basename` — 100 и `front_matter` — 200). Общая функция в `src/todoc/application/placement.py`:

```python
def main_doc_types(folder_paths: Iterable[str], doc_types: Mapping[str, str]) -> dict[str, str]:
    """``folder -> doc_type`` of its same-named main file ``<folder>/<basename>.md`` (only folders that have one)."""
```

`service.py:125` (полный обход) берёт `doc_types` из `doc_info` (`{path: info["doc_type"]}`); `placement_preview` (`service.py:201`) обходит только папки, без разбора документов, — там вид главного файла разрешается тем же кодом, что в `sync.py:107`: шапка `<папка>/<имя папки>.md` + `resolve_type(self.doc_rules, …)`. Правило `demo-plan-folder` / `default-plan-folder`: `{"kind": "directory", "main_doc_type": "plan"}` → `plan_folder`, `priority: 100`. Архивная папка плана остаётся архивной: `is_archived_path` смотрит предков.

**Проверки папки плана — модуль `src/todoc/application/planning.py`** (по образцу `placement.py`, вызов в `scan_and_validate` сразу после записей и связей, `service.py:~195`):

```python
CONTEXT_DOC_TYPE = "task_context"; PLAN_FOLDER = "plan_folder"; TASK_ENTITY = "task"; ROLE_DOC_TYPE = "agent_role"
CONTEXT_MAX_CHARS = 8000
CODES = ("planning.context_duplicate", "planning.context_too_long", "planning.task_ref_unresolved", "planning.task_misplaced")

def plan_folder_of(path: str, folder_types: Mapping[str, str]) -> str | None:
    """Nearest ancestor folder of ``path`` whose dir_type is ``plan_folder`` (archived folders included)."""

def role_names(documents: list[dict[str, Any]], project: str | None) -> set[str]:
    """Stems of ``agent_role`` documents visible to ``project``: ``projects/core/harness/agents`` plus the project's own."""

def planning_diagnostics(dataset_id: str, documents: list[dict[str, Any]], folders: list[dict[str, Any]],
                         records: list[dict[str, Any]], body_chars: Mapping[str, int]) -> list[dict[str, Any]]:
    """``planning.*`` findings of plan folders, task contexts and v2 tasks (AD-26)."""
```

- `planning.context_duplicate` (error) — в одной папке плана больше одного `task_context` (по `plan_folder_of`); диагностика у каждого, `location.others` — остальные пути.
- `planning.context_too_long` (warning) — `body_chars[path] > 8000`; `body_chars` — длина текста без шапки, считается в цикле документов `validator.py` и кладётся в `doc_info[path]["body_chars"]` только для Markdown.
- `planning.task_ref_unresolved` (error) — для записи `task` с полем `plan`: нет документа с id `plan`; нет документа с id `context` или его вид не `task_context`; `plan_section` не совпадает ни с одним заголовком главного файла (`headings[].title`, точное совпадение после снятия `#` и пробелов); `agent` не входит в `role_names` проекта записи. Одна диагностика на поле, `location.field`, `location.value`.
- `planning.task_misplaced` (error) — у записи `task` с полем `plan` папка записи ≠ `<папка главного файла плана>/tasks`; `suggested_fixes[0]` — `mv <путь> <папка плана>/tasks/<имя> && todoc sync --apply …` (перенос JSON-записи командой — волна 16), `autofixable: false`.
- Решение по [[architecture-spine#ad-placement-not-blocking|AD-24]]: коды `planning.*` — ошибки `validate`/гейта, но не останавливают писателей: `NON_BLOCKING_CODES` в `placement.py` расширяется кодами `planning.context_duplicate`, `planning.task_ref_unresolved`, `planning.task_misplaced` (иначе недописанная задача заблокирует `docs move` и `folderize` всей базы — тот же довод, что в [[architecture-spine#ad-placement-not-blocking|AD-24]]). Записано в Rule [[architecture-spine#ad-task-context-document|AD-26]] коммитом этого плана.

**Роль у шага флоу.** `props.agent` — строка `^[a-z][a-z0-9-]*$` в обеих копиях схемы `agent_flow`. Проверки — в `_agent_flow_diagnostics` (`validator.py:862`): роли берутся из `doc_info` (вид `agent_role`, имя = основа файла, проект — по пути `projects/<p>/harness/agents/`, плюс `core`), флоу проекта видит роли `core` и своего проекта. `agent_flow.agent_unknown` (error) — роли нет; `agent_flow.ask_user_subagent` (error) — узел `ask-user` (`props.mode`) с ролью, у которой `mode` не `primary` ([[architecture-spine#ad-subagent-role-document|AD-25]] «узлы `ask-user` — только у роли `orchestrator`»: общий признак — `primary`). Узел без `agent` не проверяется — старые флоу работают. `build_step` (`agent_flows.py:240`) добавляет `node.agent`.

**Роль — документ `agent_role`** (`projects/core/harness/agents/<имя>.md`, вид папки `agents` по правилу `**/harness/agents`, список `["agent_role"]`). Шапка (YAML-lite — плоские ключи, схема `doc_types/agent_role/schema.json` нормализует числа):

| Ключ | Тип | Значения |
|---|---|---|
| `description` | строка ≤ 300 | по ней главный агент выбирает субагента |
| `mode` | enum | `primary`, `subagent`, `all` |
| `model_class` | enum | `smart`, `cheap`, `free` |
| `temperature` | число 0–1 | необязательно |
| `steps` | целое ≥ 1 | необязательно |
| `permission_edit`, `permission_bash` | enum | `allow`, `ask`, `deny` |
| `permission_task` | список имён ролей | кого можно звать (у оркестратора — все семь) |
| `skills` | список путей хранилища | `process/todoc-execute` и т. п. |
| `flow_steps` | список | `agent_flow:<id>#<узел>` |

Разделы: `## Роль`, `## Что получаешь`, `## Что отдаёшь`, `## Скилы`, `## Запреты`.

**Генератор `tools/gen_kilo_agents.py`** (по образцу `tools/gen_code_docs.py`: `argparse`, JSON-отчёт на stdout, `--check` → выход 1):

```python
def load_roles(root: Path, project: str | None) -> dict[str, Role]:      # core, затем перекрытие проектом
def render_agent(role: Role, models: Mapping[str, str], all_roles: Iterable[str]) -> tuple[str, list[str]]:  # текст, предупреждения
def main(argv: list[str] | None = None) -> int:
```

Файл агента: шапка Kilo — `description`, `mode`, `model` (по `models[model_class]`, нет — ключ не пишется и предупреждение `model_class_unmapped`), `temperature`, `steps`, `permission: {edit, bash, task}` (у роли с `permission_task`: `task: {"*": deny, <роль>: allow …}`); первая строка тела — `<!-- generated by tools/gen_kilo_agents.py from <путь роли>; edit the role in the knowledge base -->`; дальше разделы роли и общий хвост (прочитать контекст задачи `todoc docs read --id <контекст из поручения>`, взять свой шаг `todoc flows step --id <флоу> --at <узел>`, читать скилы `todoc skills read --path …`, сдать итог в очередь с доказательствами `evidence_refs`, неясность — вернуть оркестратору, человеку вопросов не задавать; у `primary` вместо последнего — «вопросы человеку — только твои»). Генератор пишет и удаляет только файлы с этой пометкой.

**Флоу `team-task`** — `demo/projects/todoc/records/agent_flows/team-task.json`, узлы §4.19 п. 5: `research` (subflow → `agent_flow:deep-research`, `agent: researcher`), `context` (`context-manager`, скил `process/task-context`), `plan` (`planner`, `process/bmad/bmad-wave-plan`), `split` (`planner`), `audit` (`auditor`, `process/task-audit`), `q-audit` (question, `ask-user`, `orchestrator`; FAIL → `plan`/`split`, CONCERNS → человек, PASS → `implement`), `implement` (subflow → `agent_flow:task-exec`, `agent: coder`), `review` (`reviewer`, `coding/review/code-review`), `test` (`tester`, `process/superpowers/verification-before-completion`), `accept` (`orchestrator`), терминалы `done`, `stopped`. `task-exec` получает роли: `entry-audit`, `implement`, `verify`, `fix`, `report` — `coder`; `q-adjust` — `orchestrator`; `adjust` — `planner`.

**Скилы ролей** (новые, `projects/core/harness/skills/process/`): `team-task/` (оркестратор: очередь из флоу, поручение с id контекста и задачи, приём итога, возвраты), `task-context/` (контекст-менеджер: бланк, якоря на разделы исследований, переякоривание по `stale`), `task-audit/` (аудитор: соответствие задачи плану, самодостаточность, `audit_report` с вердиктом). Остальные роли используют существующие скилы.

**Файловая карта**

| Файл | Изменение | Задача |
|---|---|---|
| `src/todoc/typing_system/resolver.py` | `main_doc_type` у `_match_one`/`resolve_type` | 1 |
| `src/todoc/service.py` | вид папки по главному файлу в обходе и предпросмотре; вызов `planning_diagnostics` | 1, 3 |
| `src/todoc/application/placement.py` | `main_doc_types`; `NON_BLOCKING_CODES` + `planning.*` | 1, 3 |
| `src/todoc/config.py` | правила `default-plan-folder`, `default-tasks`, `default-agents`; виды `plan_folder`, `tasks`, `agents`, описания и списки | 1 |
| `src/todoc/application/planning.py` | новый модуль | 3 |
| `src/todoc/application/validator.py` | `body_chars` в `doc_info`; роли в `_agent_flow_diagnostics` | 3, 5 |
| `src/todoc/application/agent_flows.py` | `agent_findings`, `node.agent` в `build_step` | 5 |
| `src/todoc/data/agent_flow/schema.json`, `demo/.todoc/entity_types/agent_flow/schema.json` | `props.agent` | 5 |
| `src/todoc/data/guidance/ru.json` | шесть подсказок | 3, 5 |
| `demo/.todoc/dir_types/{plan_folder,agents}/type.json`, `demo/.todoc/rules/directory-rules.json` | виды папок и правила | 2 |
| `demo/.todoc/doc_types/{task_context,agent_role}/`, `demo/.todoc/rules/document-rules.json` | новые виды | 4 |
| `demo/.todoc/entity_types/task/{schema.json,template.json,prompts/*.md,type.json}` | `task` v2 | 4 |
| `demo/projects/core/harness/agents/*.md` | восемь ролей | 6 |
| `tools/gen_kilo_agents.py`, `.kilo/model-classes.example.json`, `.kilo/agents/*.md`, `.gitignore` | генератор и сгенерированные агенты | 7 |
| `demo/projects/todoc/records/agent_flows/{team-task,task-exec}.json`, `demo/projects/todoc/flows/agent/team-task.md` | флоу | 8 |
| `demo/projects/core/harness/skills/process/{team-task,task-context,task-audit}/SKILL.md` | скилы ролей | 8 |
| `demo/projects/todoc/plan/<пилот>/`, `demo/projects/todoc/audits/team-task-pilot.md` | пилот | 9 |
| `demo/projects/todoc/records/**` (генератор), `code/**/*.md`, `state/*.md`, `user/howto/team-task-kilo.md` | факты и живые документы | 10 |

### Швы прямой совместимости (Forward Seams)

- **Волна 4 (связи):** поле `plan` задачи переводится в ребро `part_of` → документ плана; `planning.task_misplaced` начнёт сверять место с ребром — сигнатура `planning_diagnostics` уже принимает записи целиком.
- **Волна 16 (У4–У8):** `task` v2 и `plan_folder` — общий формат; `records create --plan` положит запись в `<папка плана>/tasks/` по тем же `plan_folder_of`/`main_doc_types`; `planning.plan_not_folder` и `planning.task_unlinked_plan` встают в тот же модуль `planning.py`.
- **Волна 17 (У9):** задачи Spec Kit (`tasks.md`) импортируются в `task` v2 — поля `files`, `steps[]` уже совпадают по смыслу.
- **Волна 9 (две книги):** роли, `task_context`, `agent_role`, флоу и скилы ролей лежат в `core` или переносятся туда — встроенный раздел `core` доставит их в любую базу без копирования.
- **[[architecture-spine#ad-subagent-role-document|AD-25]]:** `model_class` — единственная связь базы с моделями; новый класс — новое значение enum и строка в локальном файле.

### Дельты живых документов

| Документ | ADDED / MODIFIED / REMOVED | Что меняется |
|---|---|---|
| `demo/projects/todoc/state/04-config-and-types.md` | MODIFIED | совпадение `match.main_doc_type`, виды `plan_folder`, `agents`, `tasks` в `init`; виды `task_context`, `agent_role` в демо |
| `demo/projects/todoc/state/06-validation-and-diagnostics.md` | MODIFIED | коды `planning.*`, `agent_flow.agent_unknown`, `agent_flow.ask_user_subagent`; неблокирующие коды |
| `demo/projects/todoc/state/08-records-and-relations.md` | MODIFIED | `task` v2: поля и условная обязательность |
| `demo/projects/todoc/state/12-agent-operations.md` | MODIFIED | задача командой: роли, контекст по ссылке, вопросы человеку только у оркестратора |
| `demo/projects/todoc/state/13-demo-dataset.md` | MODIFIED | `core/harness/agents/`, папка плана пилота |
| `demo/projects/todoc/state/17-skills-and-vault.md` | MODIFIED | `.kilo/agents/` генерируется из ролей; скилы ролей |
| `demo/projects/todoc/user/howto/team-task-kilo.md` | ADDED | рецепт: собрать конфиг Kilo, завести папку плана, запустить оркестратор |
| `demo/projects/todoc/references/diagnostics.md`, `references/cli/flows-step.md` | MODIFIED | генератор витрин (новые коды, поле `node.agent`) |

## 5. Задачи

### Задача 1: вид папки по главному файлу; `plan_folder`, `tasks`, `agents` в `init`

**Файлы:**
- Modify: `src/todoc/typing_system/resolver.py:114-178`, `src/todoc/service.py:96-170,201-226`, `src/todoc/application/placement.py`, `src/todoc/config.py:60-115,246-253`
- Test: `tests/unit/test_resolver.py`, `tests/unit/test_placement.py`, `tests/cli/test_cli_plan_folder.py` (новый); регрессия — `tests/unit/test_project_rules.py`, `tests/cli/test_archive_and_dir_type_docs.py`, `tests/unit/test_read.py`

**Интерфейсы:**
- Consumes: `doc_info[path]["doc_type"]` (`validator.py:772`), `effective_dir_type`, `is_archived_path` (`service.py`).
- Produces: `resolve_type(..., main_doc_type=None)`; `placement.main_doc_types`; правило `match.main_doc_type`; виды `plan_folder` (`["plan", "task_context", "research_report", "audit_report", "note"]`), `tasks` (без списка), `agents` (`["agent_role"]`).

- [x] **Шаг 1: падающие тесты** `tests/unit/test_resolver.py`: `test_main_doc_type_rule_matches` (папка `plan/x` с `main_doc_type="plan"` → `plan_folder`, источник `rule:<id>`); `test_main_doc_type_other_type_no_match` (`idea` → прежний вид); `test_main_doc_type_missing_main_no_match` (`None`); `test_main_doc_type_beats_basename_same_priority` (специфичность 150 > 100). `tests/unit/test_placement.py`: `test_main_doc_types_only_same_named` (`plan/x/x.md` — да, `plan/x/y.md` — нет, `plan/x/x.json` — нет). Run: `.venv/bin/python -m pytest tests/unit/test_resolver.py tests/unit/test_placement.py -q` → FAIL.
- [x] **Шаг 2:** `resolver.py`, `placement.main_doc_types`, вызовы в `service.py` (полный обход и `placement_preview`); `match.main_doc_type` не строка → правило не совпадает (как любые неизвестные ключи совпадения сейчас: проверки формы правил в `check-config` нет — сверено, `config.py:354` только читает правила), тест `test_main_doc_type_non_string_no_match`. Run → PASS.
- [x] **Шаг 3: сквозные тесты** `tests/cli/test_cli_plan_folder.py` на временной базе (`todoc init` + вид `plan`): `test_folderized_plan_is_plan_folder` (`folderize` плана → `explain-path` папки = `plan_folder`, `allowed_doc_types` по §4; `tree` показывает тот же вид); `test_research_subfolder_inherits_plan_folder` (`research_report` в `plan/x/research/` — без `folder.doc_type_not_allowed`); `test_audit_report_in_plan_folder_audits` (`plan/x/audits/` — `audit`); `test_tasks_folder_typed_tasks`; `test_archived_plan_folder_stays_archived`; `test_rename_folder_type_follows_content` (переименование папки → вид прежний, пока главный файл назван по папке; главный файл переименован → вид снимается). Run → FAIL, затем `config.py`: правила `default-plan-folder` (`main_doc_type: plan` → `plan_folder`), `default-tasks` (`basename: tasks`), `default-agents` (`glob: **/harness/agents`), описатели с описаниями в `DIR_TYPE_DESCRIPTIONS` и списками в `DEFAULT_ALLOWED_DOC_TYPES`. Run → PASS.
- [x] **Шаг 4:** регрессия `tests/unit tests/cli -q -k "resolver or rules or placement or init or explain or tree or folderize or archive"` → PASS (падения разобрать: новое правило `init` или ошибка; снимки конфигурации обновить только при ожидаемом изменении); покрытие `resolver.py`, `placement.py` — 100% строк и ветвей; коммит `feat(rules): folder type by main document, plan_folder/tasks/agents defaults (wave 18, task 1)`.

### Задача 2: демо — виды папок `plan_folder` и `agents`, правила

**Файлы:**
- Create: `demo/.todoc/dir_types/plan_folder/type.json`, `demo/.todoc/dir_types/agents/type.json`
- Modify: `demo/.todoc/rules/directory-rules.json`, `demo/.todoc/dir_types/tasks/type.json` (описание: и задачи плана, и снимки трекера)
- Test: `tests/unit/test_demo_placement.py`

**Интерфейсы:**
- Consumes: правило `match.main_doc_type` (задача 1).
- Produces: правила демо `demo-plan-folder` (после `reserved-plan`), `demo-dir-agents` (`glob: **/harness/agents`, после `demo-dir-skill`).

- [x] **Шаг 1:** тесты в `tests/unit/test_demo_placement.py`: `test_demo_plan_folder_rule` (правило есть, вид и список по §4), `test_demo_agents_rule` (`agents` → `["agent_role"]`). Run → FAIL.
- [x] **Шаг 2:** описатели (`kind`, описание по-русски, `allowed_doc_types`) и правила; `tools/todoc check-config --root demo` → `ok`, `[]`; `TODOC_PROJECT=todoc tools/todoc sync --root demo --apply`; `tools/todoc validate --root demo --all` → 0. Run тестов → PASS; коммит `chore(demo): plan_folder and agents folder types (wave 18, task 2)`.

### Задача 3: проверки папки плана `planning.*`

**Файлы:**
- Create: `src/todoc/application/planning.py`
- Modify: `src/todoc/service.py:~195`, `src/todoc/application/validator.py:735-780` (`body_chars`), `src/todoc/application/placement.py` (`NON_BLOCKING_CODES`), `src/todoc/data/guidance/ru.json`
- Test: `tests/unit/test_planning.py` (новый), `tests/cli/test_cli_planning.py` (новый), `tests/unit/test_guidance_planning_codes.py` (новый)

**Интерфейсы:**
- Consumes: `folders`, `documents` (`attributes`, `headings`, `path`), `records` (`data`, `path`) из `scan_and_validate`; `doc_info[path]["body_chars"]`.
- Produces: функции модуля `planning` (§4); четыре кода; `NON_BLOCKING_CODES` = размещение + три ошибки `planning.*`.

- [x] **Шаг 1: падающие тесты** `tests/unit/test_planning.py` на словарях: `test_context_duplicate_both_reported`; `test_single_context_ok`; `test_context_too_long_warning` (8001 → warning, 8000 → нет); `test_task_without_plan_not_checked`; `test_task_refs_resolved_ok`; `test_task_ref_unresolved_each_field` (параметры `plan`, `context` — нет документа, `context` — вид не `task_context`, `plan_section`, `agent`; `location.field` = имя поля); `test_task_misplaced_fix` (запись в `plan/a/tasks/` с `plan` = главный файл `plan/b/b.md` → error, `suggested_fixes[0].replacement` начинается с `mv `); `test_task_in_plan_folder_root_misplaced` (не в `tasks/`); `test_role_names_project_override` (`core` + проект; роль чужого проекта не видна); `test_planning_codes_non_blocking` (`blocking_errors` пропускает три кода). Run: `.venv/bin/python -m pytest tests/unit/test_planning.py -q` → FAIL.
- [x] **Шаг 2:** `planning.py` по §4; `body_chars` в `doc_info` (только Markdown); вызов в `scan_and_validate` после связей; `NON_BLOCKING_CODES`. Run → PASS.
- [x] **Шаг 3: сквозные** `tests/cli/test_cli_planning.py` (временная база: `init`, виды `plan`, `task_context`, `agent_role` короткими описателями (`type.json` с `required_sections`), сущность `task` со схемой v2): `test_validate_reports_planning_codes` (`validate --all` → код 3 и коды); `test_docs_move_not_blocked_by_planning_errors`; `test_sync_reports_context_duplicate`. Run → PASS.
- [x] **Шаг 4:** подсказки в `ru.json` (дописыванием перед закрывающей скобкой; `skills: ["process/team-task"]` — скил появится в задаче 8, до него — `["docs/todoc-docs"]`, в задаче 8 заменить); `tests/unit/test_guidance_planning_codes.py` по образцу `test_guidance_project_codes.py` — у каждого кода `planning.*` из `planning.CODES` есть непустой `hint`. Run → PASS; покрытие `planning.py` — 100%; коммит `feat(planning): plan folder checks — one context, resolvable task refs, task placement (wave 18, task 3)`.

### Задача 4: виды `task_context`, `agent_role` и запись `task` v2 в демо

**Файлы:**
- Create: `demo/.todoc/doc_types/task_context/{type.json,schema.json,template.md,prompts/{create,read,edit,delete}.md}`, `demo/.todoc/doc_types/agent_role/{type.json,schema.json,template.md,prompts/{create,read,edit,delete}.md}`
- Modify: `demo/.todoc/rules/document-rules.json` (`fm-task-context`, `fm-agent-role`, priority 200, после `fm-explanation`), `demo/.todoc/entity_types/task/{schema.json,template.json,type.json,prompts/create.md,prompts/edit.md}`, `tests/unit/test_demo_prompts_policy.py:13` (74 → 76)
- Test: `tests/unit/test_demo_team_task_types.py` (новый)

**Интерфейсы:**
- Produces: `task_context` — `required_sections` `## Цель`, `## Ограничения`, `## Принятые решения`, `## Факты и ссылки`, `## Термины`, `## Чего не делать`, `## Открытые вопросы`; схема: `plan` (строка `^doc:`) обязательна, `derived_from` — список; `allowed_statuses` `active`, `superseded`. `agent_role` — шапка по таблице §4 (схема с enum и числами), разделы `## Роль`, `## Что получаешь`, `## Что отдаёшь`, `## Скилы`, `## Запреты`; `allowed_statuses` `active`, `deprecated`. `task` v2 — поля `plan` (`^doc:`), `context` (`^doc:`), `plan_section` (строка 1–200), `agent` (`^[a-z][a-z0-9-]*$`), `files` (`{create, modify, test}` — списки строк, `additionalProperties: false`), `steps` (список ≥ 1 объектов `{text, verify, expected}` обязательны, `done` — необязательный boolean); `dependentRequired: {"plan": ["context", "plan_section", "agent", "files", "steps"]}`; `views.summary` + `plan`, `agent`.

- [x] **Шаг 1:** `types create --kind doc_type --id task_context …` и `--id agent_role …` (предпросмотр → `--apply --if-plan-hash`); `type.json` (описание с «НЕ применять», `required_sections`, `allowed_statuses`, ключ `prompts`), `schema.json`, `template.md` (подсказки в `<!-- … -->`), четыре промпта по образцу `doc_types/explanation/prompts/`; правила документов. `tools/todoc check-config --root demo` → `ok`, `[]`.
- [x] **Шаг 2:** `task` v2 — схема, `template.json` (пример с полями v2), промпты create/edit («задача плана: `plan`, `context`, `plan_section`, `agent`, `files`, `steps[]` с `verify` и `expected`; без `plan` — задача трекера, как раньше»). Проба: `records create --entity-type task --input-file <без context> --path projects/todoc/plan/x/tasks/01-x.json --preview` → `record.schema_violation`; с полями → `ok`.
- [x] **Шаг 3:** тесты `tests/unit/test_demo_team_task_types.py`: `test_task_context_type` (разделы, схема, правило), `test_agent_role_type` (enum `mode`/`model_class`/`permission_*`), `test_task_v2_dependent_required` (схема на двух записях: без `plan` — валидна, с `plan` без `steps` — нет), `test_old_tasks_still_valid` (все `task` демо проходят схему); счётчик 76 в `test_demo_prompts_policy.py`. Run: `.venv/bin/python -m pytest tests/unit/test_demo_team_task_types.py tests/unit/test_demo_prompts_policy.py -q` → PASS; `validate --root demo --all` → 0; коммит `feat(demo): task_context and agent_role doc types, task v2 schema (wave 18, task 4)`.

### Задача 5: роль у шага флоу — `props.agent`, `agent_flow.agent_unknown`, `agent_flow.ask_user_subagent`

**Файлы:**
- Modify: `src/todoc/data/agent_flow/schema.json`, `demo/.todoc/entity_types/agent_flow/schema.json`, `src/todoc/application/agent_flows.py:140-163,240-268`, `src/todoc/application/validator.py:788,862-904`, `src/todoc/data/guidance/ru.json`
- Test: `tests/unit/test_agent_flows.py`, `tests/cli/test_flows_cli.py`, `tests/unit/test_guidance_planning_codes.py` (два кода `agent_flow.*`)

**Интерфейсы:**
- Consumes: `doc_info` (вид `agent_role`, шапка `mode`).
- Produces: `agent_findings(records, roles: Mapping[str, Mapping[str, str]]) -> list[tuple[str, dict]]` (`roles`: проект → имя → `mode`); `node.agent` в `build_step`.

- [x] **Шаг 1: падающие тесты** `tests/unit/test_agent_flows.py`: `test_agent_unknown`, `test_agent_known_core_role`, `test_agent_project_override_visible_only_in_project`, `test_ask_user_subagent` (узел `ask-user` с ролью `mode: subagent` → error), `test_ask_user_primary_ok`, `test_node_without_agent_not_checked`, `test_build_step_exposes_agent`; `test_schema_copies_identical` (если такого теста нет — добавить: две копии схемы совпадают). Run → FAIL.
- [x] **Шаг 2:** схема (обе копии), `agent_findings`, роли из `doc_info` в `_agent_flow_diagnostics` (подпись получает `doc_info`), `build_step`. Run → PASS.
- [x] **Шаг 3:** подсказки двух кодов в `ru.json` + тест подсказок; `tests/cli/test_flows_cli.py::test_flows_step_agent_field` (временная база с ролью и флоу → `flows step` отдаёт `node.agent`). Регрессия `tests -q -k "flow or guidance"` → PASS; покрытие `agent_flows.py` — 100%; коммит `feat(flows): agent role on flow nodes, unknown role and subagent ask-user checks (wave 18, task 5)`.

### Задача 6: восемь ролей в `core`

**Файлы:**
- Create: `demo/projects/core/harness/agents/{orchestrator,researcher,context-manager,planner,auditor,coder,reviewer,tester}.md`
- Test: `tests/unit/test_demo_agent_roles.py` (новый)

**Интерфейсы:**
- Consumes: вид `agent_role` (задача 4), флоу `team-task` и `task-exec` (узлы — §4; `flow_steps` ссылаются на них, проверка ссылок — после задачи 8).
- Produces: роли по таблице:

| Роль | `mode` | `model_class` | `permission_edit` / `_bash` | `permission_task` | `skills` |
|---|---|---|---|---|---|
| `orchestrator` | `primary` | `smart` | `deny` / `allow` | все семь | `process/team-task`, `process/flow-runner`, `process/queue-builder` |
| `researcher` | `subagent` | `cheap` | `allow` / `allow` | — | `docs/todoc-docs` |
| `context-manager` | `subagent` | `cheap` | `allow` / `allow` | — | `process/task-context`, `docs/todoc-docs` |
| `planner` | `subagent` | `smart` | `allow` / `allow` | — | `process/bmad/bmad-wave-plan`, `process/todoc-plan` |
| `auditor` | `subagent` | `smart` | `allow` / `allow` | — | `process/task-audit`, `process/bmad/bmad-adversarial-review` |
| `coder` | `subagent` | `cheap` | `allow` / `allow` | — | `process/todoc-execute`, `process/superpowers/test-driven-development`, `process/superpowers/systematic-debugging` |
| `reviewer` | `subagent` | `cheap` | `deny` / `allow` | — | `coding/review/code-review`, `process/superpowers/receiving-code-review` |
| `tester` | `subagent` | `free` | `deny` / `allow` | — | `process/superpowers/verification-before-completion` |

Классы — по §4.19 п. 3 (`orchestrator`, `planner`, `auditor` — `smart`, остальные дешёвые); `free` у тестера — запуск гейтов и чтение вывода не требует рассуждений.

- [x] **Шаг 1:** восемь файлов через `docs new --doc-type agent_role --path projects/core/harness/agents/<имя>.md --project core` (предпросмотр → `--apply --if-hash`), затем прямая правка шапки и разделов + `TODOC_PROJECT=core tools/todoc sync --root demo --apply --project core <пути>`. «Запреты» каждой подчинённой роли: не задавать вопросов человеку, не править чужие задачи, не менять план и контекст (кроме `planner` и `context-manager` соответственно).
- [x] **Шаг 2:** `tests/unit/test_demo_agent_roles.py`: восемь ролей, у всех вид `agent_role`; ровно одна `primary` (`orchestrator`); `permission_task` оркестратора = остальные семь; каждый путь из `skills` существует в хранилище (после задачи 8 — включая новые; до неё тест помечает отсутствующие новые скилы как ожидаемые через список `PENDING_SKILLS`, который задача 8 очищает). `validate --root demo --all` → 0. Коммит `docs(core): eight subagent roles (wave 18, task 6)`.

### Задача 7: генератор конфига Kilo `tools/gen_kilo_agents.py`

**Файлы:**
- Create: `tools/gen_kilo_agents.py`, `.kilo/model-classes.example.json`, `.kilo/agents/*.md` (сгенерированы)
- Modify: `.gitignore` (`.kilo/model-classes.json`)
- Test: `tests/unit/test_gen_kilo_agents.py` (новый)

**Интерфейсы:**
- Consumes: роли (`parse_markdown` из `todoc.adapters.formats.markdown`; разделы — по заголовкам `##`).
- Produces: CLI `gen_kilo_agents.py [--root KB] [--project P] [--out DIR] [--models FILE] [--check]`; JSON-отчёт `{"check": bool, "changed": [...], "removed": [...], "warnings": [...]}`; выход 1 при `--check` и расхождении.

- [x] **Шаг 1: падающие тесты** на фикстурной базе в `tmp_path`: `test_render_frontmatter_kilo` (ключи и значения, `model` из файла классов); `test_unmapped_class_omits_model_and_warns`; `test_orchestrator_task_permission` (`"*": deny` + allow для семи); `test_project_override_wins`; `test_marker_and_tail` (пометка в первой строке тела, хвост с `todoc docs read`, `todoc flows step`, «человеку вопросов не задавать»; у `primary` — «вопросы человеку — только твои»); `test_foreign_files_untouched` (свой файл без пометки в `--out` не меняется и не удаляется); `test_removed_role_file_deleted` (файл с пометкой без роли удаляется); `test_check_exit_code` (0 — совпадает, 1 — расхождение, ничего не пишет). Run → FAIL.
- [x] **Шаг 2:** генератор; `.kilo/model-classes.example.json` — `{"smart": "<provider/model>", "cheap": "<provider/model>", "free": "<provider/model>"}`; `.gitignore`. Генерация для репозитория — без файла моделей (класс не сопоставлен → `model` не пишется, Kilo наследует модель родителя): `.venv/bin/python tools/gen_kilo_agents.py --root demo --project todoc --out .kilo/agents`. Тест гейта `test_kilo_agents_up_to_date` — `--check` по `demo` и `.kilo/agents` → 0. Run → PASS; коммит `feat(tools): gen_kilo_agents — Kilo subagent configs from agent_role documents (wave 18, task 7)`.

### Задача 8: флоу `team-task`, роли у шагов `task-exec`, скилы ролей

**Файлы:**
- Create: `demo/projects/todoc/records/agent_flows/team-task.json`, `demo/projects/todoc/flows/agent/team-task.md` (описание флоу по образцу `task-exec.md`), `demo/projects/core/harness/skills/process/{team-task,task-context,task-audit}/SKILL.md`
- Modify: `demo/projects/todoc/records/agent_flows/task-exec.json`, `src/todoc/data/guidance/ru.json` (`skills` подсказок `planning.*` → `process/team-task`), `tests/unit/test_demo_agent_roles.py` (`PENDING_SKILLS` → пусто), `.kilo/agents/*.md` (перегенерация, если тексты ролей менялись)
- Test: `tests/unit/test_demo_team_task_flow.py` (новый)

**Интерфейсы:**
- Consumes: роли (задача 6), `props.agent` (задача 5), флоу `deep-research`, `task-exec`.
- Produces: флоу из §4; три скила по `writing-skills`. Скил `team-task` (оркестратор): собрать очередь из флоу для папки плана по `process/queue-builder` (этап задачи — `task_ref` на запись), поручение субагенту = роль + id контекста + id задачи + узел флоу (не текст), приём итога с `evidence_refs`, попытка с `actor {kind: agent, id: <роль>, session_id}`, возврат на доработку — повтор этапа (`queues steps … retry`), вопросы человеку — только на `q-audit` и при инциденте. Скил `task-context`: бланк семи разделов, `derived_from` на `#section:` исследований, ≤ 8000 символов, по `stale` — сверка и `stale --reanchor`. Скил `task-audit`: по каждой задаче — соответствие разделу плана, самодостаточность (файлы, шаги с проверкой и ожидаемым), машинные `planning.*` сначала (`validate --root KB --all`, диагностики с путём папки плана), вердикт PASS / CONCERNS / FAIL в `audit_report` папки `audits/`.

- [x] **Шаг 1:** тесты `tests/unit/test_demo_team_task_flow.py`: десять узлов §4.19 п. 5 + терминалы; у каждого рабочего узла роль; единственный `ask-user` — у `orchestrator`; `flow_steps` всех ролей разрешаются в узлы существующих флоу; `task-exec` — роли по §4. Run → FAIL.
- [x] **Шаг 2:** флоу `team-task.json` (через `records create --entity-type agent_flow --path projects/todoc/records/agent_flows/team-task.json`, предпросмотр → `--apply --if-hash`) и правка `task-exec.json` (прямая правка + `sync --apply`); описание `flows/agent/team-task.md`; три скила (`skills` проверка `validate --root demo --all` без `skills.*`). Run тестов → PASS; `flows step --id agent_flow:team-task --at audit` → `node.agent == "auditor"`.
- [x] **Шаг 3:** подсказки `planning.*` → скил `process/team-task`; `PENDING_SKILLS` пуст; перегенерация `.kilo/agents`; `validate --root demo --all` → 0; коммит `feat(flows): team-task flow, roles on task-exec steps, role skills (wave 18, task 8)`.

### Задача 9: пилот на реальной задаче

**Файлы:**
- Create: `demo/projects/todoc/plan/<пилот>/` (создаёт команда в Kilo), `demo/projects/todoc/audits/team-task-pilot.md`
- Test: `validate --root demo --all`, `queues read`/`history` очереди пилота

**Интерфейсы:**
- Consumes: всё из задач 1–8; локальный `.kilo/model-classes.json` владельца.
- Produces: отчёт аудита пилота (`audit_report`: Охват и метод / Вердикт / Находки / Действия).

- [x] **Шаг 1 (владелец):** выбрать задачу пилота (решение владельца 2026-12-08: «выберу сам перед пилотом»; подсказка — исправление [[bug-docs-move-refuses-dot-folder]]: маленькая, с готовым воспроизведением, кодом и тестом, задевает все роли). Владелец заполняет `.kilo/model-classes.json` и запускает `tools/gen_kilo_agents.py --root demo --project todoc --out .kilo/agents --models .kilo/model-classes.json`.
- [ ] **Шаг 2 (владелец, Kilo):** главный агент `orchestrator`, поручение «задача: <пилот> по флоу team-task». Команда проходит узлы `research` → `accept`; todoc ничего не запускает.
- [ ] **Шаг 3:** после прогона — `validate --root demo --all` (критерий 15: `planning.task_ref_unresolved` = `planning.task_misplaced` = `planning.context_duplicate` = 0 в папке пилота); `queues read`/`queues history` очереди: все этапы с `actor.kind == "agent"`, `id` — роль, `session_id` есть; вопросов человеку от субагентов нет (`ask_user` только у узлов оркестратора).
- [ ] **Шаг 4:** отчёт `audits/team-task-pilot.md` (`docs new --doc-type audit_report --path projects/todoc/audits/team-task-pilot.md`): расход токенов умной модели (из статистики сессии Kilo — со слов владельца), число возвратов на доработку по ролям (повторы этапов в истории очереди), находки с доказательствами, действия; коммит `docs(wave-18): team-task pilot report (task 9)`.

### Задача 10: факты, живые документы, закрытие волны

**Файлы:**
- Modify: `demo/projects/todoc/records/**` (генератор), `demo/projects/todoc/references/**` (витрины), `demo/projects/todoc/code/**/*.md` (описания изменённых модулей, новый `code/application/planning.md`), `demo/projects/todoc/state/{04,06,08,12,13,17}-*.md`, `demo/projects/todoc/plan/agent-friendly-product-spec.md` (задача 17 — чекбоксы, §8), `demo/projects/todoc/plan/roadmap-agent-code-orientation.md` (паспорт волны 18, §5)
- Create: `demo/projects/todoc/user/howto/team-task-kilo.md`
- Test: полный `pytest`

- [x] **Шаг 1:** `env PYTHONPATH=src:packages/skill-manager/src:packages/session-mining/src .venv/bin/python tools/gen_code_docs.py all`; у шести новых `diagnostic_code` — ручные `cause`/`fix`; у нового `code_module` (`application-planning`) — `responsibility`, `invariants`, `gotchas`, `relations` (`implements` → `capability:todoc-validation`); `sync --apply`; `gen_code_docs.py all --check` → `changed: {}`; `coverage --project todoc` — все пробелы 0; `counters` → `counters --check` = 0.
- [x] **Шаг 2:** описания модулей: `stale --root demo --project todoc` → сверить `loc`, импорты, тесты, коды с записью `code_module`; новый `code/application/planning.md` по образцу `code/application/placement.md`; `stale --reanchor <путь>` → `--apply --if-hash <expected_hash>`; итог `data.result.stale == 0`.
- [x] **Шаг 3:** дельты живых документов (§4) и рецепт `user/howto/team-task-kilo.md` (как собрать конфиг Kilo, завести папку плана, запустить оркестратор, где смотреть очередь); `sync --apply`; `tools/linkcheck.py` → 0.
- [ ] **Шаг 4: полный гейт** — `pytest` целиком через фоновый процесс зелёный; `validate --root demo --all` = 0; `stale` = 0; `gen_kilo_agents --check` = 0; `plan portfolio --doc-type 'plan|idea|after_plan|roadmap'` — у плана нет `missing`, `jargon`, `file_collisions`, `duplicate_assignments`; `git diff --check`.
- [ ] **Шаг 5:** отметить чекбоксы задачи 17 в `agent-friendly-product-spec.md` и строку §8; в карте — `Статус волны: done (план: [[wave-18-team-task]])` и строка §5; этот план — `status: done` только по фразе владельца. Коммит `docs(wave-18): regenerate facts, close wave 18 (task 10)`.

## 6. Definition of Done

- Все шаги задач 1–10 отмечены; критерии успеха 1–9 выполнены и проверены командами (критерий 8 — после прогона владельца).
- Полный `pytest` зелёный; покрытие строк и ветвей `src/todoc` — 100%.
- `validate --root demo --all` = 0; `tools/linkcheck.py` — 0 битых; `stale --root demo --project todoc` = 0.
- `gen_code_docs all --check` = 0, `counters --check` = 0, `gen_kilo_agents --check` = 0; у каждого нового кода есть подсказка и запись `diagnostic_code` с `cause`/`fix`.
- `plan portfolio`: у плана `wave_cards_lint` без `missing` и `jargon`, нет `file_collisions` и `duplicate_assignments`.

## 7. Риски и митигации

| Риск | В×В | Митигация | Владелец |
|---|---|---|---|
| Новые правила `init` (`default-tasks`, `default-plan-folder`, `default-agents`) меняют снимки конфигурации и тесты с папками `tasks/` | С×С | задача 1, шаг 4: каждое падение разобрать; поведение тестов не подгонять | исполнитель |
| Вид папки по главному файлу меняет вид уже развёрнутых папок | Н×С | сверено 2026-12-08: в демо две папки с одноимённым главным файлом — `session-mining/ideas/context-marking-and-session-mining/` (`idea`) и `todoc/constitution/` (`constitution`), обе не `plan`; правило только для `plan` | исполнитель |
| Недописанная задача плана блокирует переносы всей базы | В×С | `planning.*` в `NON_BLOCKING_CODES` + сквозной тест задачи 3 | исполнитель |
| Шапка роли не выражает вложенный `permission` Kilo | В×В | плоские ключи `permission_*`, генератор собирает словарь; тест `test_render_frontmatter_kilo` | исполнитель |
| Опечатка в `match.main_doc_type` (не строка, неизвестный вид) молча не срабатывает | Н×С | тест `test_main_doc_type_non_string_no_match`; признак — `explain-path` папки плана не `plan_folder` (критерий 1) | исполнитель |
| Формат Kilo меняется (`custom-subagents.md`) | С×С | генератор — единственное место формата; при расхождении — правка генератора и перегенерация, роли не меняются | исполнитель |
| Дешёвая модель всё равно спрашивает человека | С×С | неинтерактивность — свойство Kilo; хвост роли и запрет в «Запретах»; пилот считает такие случаи | владелец (пилот) |
| Контекст разрастается и не помещается в окно дешёвой модели | С×С | `planning.context_too_long` (8000), скил `task-context` выносит детали в исследования по ссылкам | контекст-менеджер |
| `task_context` положен вне папки плана | Н×С | в `plan/` — `folder.doc_type_not_allowed`; в прочих папках — без кода в этой волне; при повторении — код в волне 16 | волна 16 |
| Пилот зависит от прогона владельца | С×С | задачи 1–8 и 10 закрываются без пилота; волна `done` — после отчёта пилота | владелец |

## 8. Прогресс и отклонения

- `2026-12-08` — план создан скилом `bmad-wave-plan` по карточке волны 18, задаче 17 и §4.19 плана `agent-friendly-product-spec`, [[architecture-spine#ad-subagent-role-document|AD-25]] и [[architecture-spine#ad-task-context-document|AD-26]]. При сборе найдено: шапка Markdown не держит вложенных словарей — `permission` роли записывается тремя плоскими ключами; вид папки вычисляется в двух местах `service.py` — общая функция `main_doc_types`; `planning.*` сделаны неблокирующими для писателей по доводу [[architecture-spine#ad-placement-not-blocking|AD-24]], узел `ask-user` проверяется по `mode: primary` роли (`agent_flow.ask_user_subagent`) — оба уточнения дописаны в Rule [[architecture-spine#ad-task-context-document|AD-26]] и [[architecture-spine#ad-subagent-role-document|AD-25]] тем же коммитом; форма шага задачи — `{text, verify, expected, done?}` (§4.19 поверх примера §4.17.1).
- `2026-12-08` — ворота готовности: **CONCERNS**. Трассировка полна (таблица §1; отложено только то, что карта отдаёт волнам 4, 9 и 16);
  архитектурные опоры — [[architecture-spine#ad-folder-layer-dir-type|AD-8]], [[architecture-spine#ad-diagnostic-families|AD-9]], [[architecture-spine#ad-cli-additive|AD-10]], [[architecture-spine#ad-placement-not-blocking|AD-24]], [[architecture-spine#ad-subagent-role-document|AD-25]], [[architecture-spine#ad-task-context-document|AD-26]] (два уточнения дописаны в хребет); запретных слов нет; у каждой задачи —
  пути, интерфейсы, шаги с командой и ожидаемым результатом; `wave_cards_lint` чист. Пробелы для владельца:
  1. `file_collisions` с планами волн 1 и 2 (`document-rules.json`, `test_demo_placement.py`): обе волны исполнены, но остаются
     `active` — закрыть их `done` можно только фразой владельца; после этого пересечений нет;
  2. задача пилота в источниках не выбрана — рекомендация: исправление [[bug-docs-move-refuses-dot-folder]];
  3. форма шага задачи — `{text, verify, expected}` из §4.19 с необязательным `done` из §4.17.1.
- `2026-12-08` — ответы владельца на CONCERNS: волны 1 и 2 закрыть («Да, закрыть обе (рекомендую)» — `status: done`, планы
  перенесены в `archive/plan/`, пересечений файлов больше нет); задачу пилота владелец выберет сам перед пилотом; форма шага —
  `{text, verify, expected}` + необязательный `done`. Ворота: **PASS** — готов к исполнению; владелец: «Да, после ответов выше».
- `2026-12-08` — исполнение: задачи 1–3 сделаны. Отступление в задаче 3: `body_chars` считается не для всех Markdown, а только
  для видов `BODY_CHARS_DOC_TYPES` (`task_context`) — кэш разбора текста не хранит, и длина стоит чтения файла; на проверку
  `planning.context_too_long` это не влияет. Описание модуля `code/application/planning.md` написано сразу (шаг 2 задачи 10),
  чтобы ссылки из описаний `placement` и `service` не были битыми.
- `2026-12-08` — задачи 4–8 сделаны. Отступления: задача 4 — `task_context` требует `plan`, поэтому `docs new` контекста
  идёт с `--attributes-file`; вид `task` поднят до версии 0.2. Задача 7 — генератор пишет `.kilo/agents/*.md` с пометкой в
  первой строке тела; у главного агента хвост «вопросы человеку — только твои», у субагентов — «человеку вопросов не задавать».
  Задача 8 — `records create` по правилу §4.1 J дал флоу id `agent_flow:todoc-team-task`; id исправлен в файле на
  `agent_flow:team-task` (как у `task-exec`, `deep-research`, и как в `flow_steps` ролей и критерии 7) + `sync --apply`.
  У подсказок `planning.context_*` к `process/team-task` добавлен `process/task-context`; `process/team-task` получили и
  обе подсказки `agent_flow.agent_unknown`/`ask_user_subagent`. Рендер `docs flow render` колонку роли (`props.agent`) не
  показывает — улучшение рендера вне волны.
- `2026-12-08` — задача 9, шаг 1: владелец выбрал пилот — исправление [[bug-docs-move-refuses-dot-folder]] («[[bug-docs-move-refuses-dot-folder]] [Рекомендуется]»); файл
  `.kilo/model-classes.json` не заводится («Без файла [Рекомендуется]») — субагенты наследуют модель главного агента,
  в репозитории остаются `.kilo/agents/*.md` без ключа `model`. Шаг 2 — прогон в Kilo владельцем.
- `2026-12-08` — задача 10, шаги 1–2 и часть шага 3: у шести новых `diagnostic_code` (`planning.*`,
  `agent_flow.agent_unknown`, `agent_flow.ask_user_subagent`) — `cause`/`fix`; у `code_module:todoc-application-planning` —
  `responsibility`, `invariants`, `gotchas`, `implements` → `capability:todoc-validation`; `gen_code_docs coverage` — у todoc
  все пробелы 0; `stale` = 0; рецепт `user/howto/team-task-kilo.md` написан. Полный `pytest` (на коммите задачи 8):
  3334 passed, 7 skipped. Дельты `state/*` и закрытие волны — после пилота (задача 9, шаги 2–4).
- `2026-12-08` — задача 10, шаг 3: дельты живых документов по §4 — `state/04` (`match.main_doc_type`, правила `init`,
  виды `plan_folder`/`agents`, `task_context`/`agent_role`), `state/06` (коды `planning.*`, `agent_flow.*`, неблокирующие
  коды), `state/08` (`task` 0.2), `state/12` (задача командой), `state/13` (роли в `core/harness/agents/`, счётчики
  реестра и индекса), `state/17` (флоу `team-task`, скилы ролей, генератор Kilo). Строка про папку пилота в `state/13` —
  после пилота. План привязан к идее `agent-code-orientation` (раздел «Предложение», `plan bind`).
- `2026-12-08` — **репетиция без Kilo** перед пилотом задачи 9: флоу `team-task` пройден на [[bug-docs-move-wikilink-ambiguous-record-twin]], все роли — один агент, актор этапа — роль; ответ на `q-audit` — владелец. Очередь `work_queue:todoc-team-task-bug-127`: 10 этапов по одной попытке, возвратов 0, `queues validate` чисто, `can_finish: true` (закрытие `done` — за владельцем, движок требует человека). [[bug-docs-move-wikilink-ambiguous-record-twin]] исправлен и закрыт пробой; найден [[bug-link-line-drift-after-multiline-code-span]] (строка ссылки после код-спана с переносом). Находки (скил `task-context` про хеши якорей, ветки `q-audit`, доказательства роли без правки, скорость `docs move`, промпт типа очереди) — [отчёт репетиции](../audits/team-task-rehearsal.md). Пилот задачи 9 ([[bug-docs-move-refuses-dot-folder]] в Kilo) не тронут.
