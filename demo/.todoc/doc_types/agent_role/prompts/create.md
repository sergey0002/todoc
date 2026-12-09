# Создание: `agent_role`

Роль субагента команды (волна 18, AD-25): кто он, что получает и отдаёт, какими скилами пользуется, чего не делает; шапка — настройки агента Kilo плоскими ключами (description, mode, model_class, temperature, steps, permission_edit, permission_bash, permission_task, skills, flow_steps). Лежит в harness/agents/ ядра или проекта, имя файла — имя роли; tools/gen_kilo_agents.py собирает из ролей .kilo/agents/*.md. Узел флоу ссылается на роль полем props.agent. НЕ применять: для скила — пошаговой методики (SKILL.md в harness/skills/), для флоу — порядка шагов (agent_flow), для описания человека или команды людей (note), для инструкции пользователю (howto).

## Когда заводить

- В команде нужен новый субагент или проект переопределяет роль ядра (файл с тем же именем в `projects/<slug>/harness/agents/`).
- Методика работы — скил (`SKILL.md`), порядок шагов — флоу (`agent_flow`); роль только связывает их с агентом Kilo.

1. Взять стартовый шаблон: он лежит в `.todoc/doc_types/agent_role/template.md`.
2. Подготовить шапку файлом JSON (`{"description": "…", "mode": "subagent", "model_class": "cheap", "permission_edit": "allow", "skills": ["process/todoc-execute"]}`) и создать каркас одной командой (create-only, без перезаписи):
   `todoc docs new --preview --doc-type agent_role --title "<Заголовок>" --path projects/core/harness/agents/<имя-роли>.md --attributes-file <шапка.json>`,
   затем `--apply --if-hash <hash>` из предпросмотра.
   Шаблоны подставляются как текст: {title} — заголовок, {slug} — имя файла, {date} — дата UTC, {type_id} — тип, {id} — идентификатор документа, {format} — формат.
3. Наполнить разделы напрямую штатным редактором файлов, убрать подсказки в `<!-- ... -->`
   (не редактируя поля `created` и `updated` во front matter).
4. Завершить правку короткой командой `todoc sync --apply --root KB <путь>` — она обновит индекс,
   историю и проверит валидность (`ok: true`, `diagnostics: []`).

## Структура, которую проверит валидатор

Обязательные разделы: `## Роль`, `## Что получаешь`, `## Что отдаёшь`, `## Скилы`, `## Запреты`. Шапка: `description` (≤ 300), `mode` (`primary`|`subagent`|`all`), `model_class` (`smart`|`cheap`|`free`) обязательны; `temperature` 0–1, `steps` ≥ 1, `permission_edit`/`permission_bash` (`allow`|`ask`|`deny`), `permission_task`, `skills`, `flow_steps` — списки.

## После создания

- `todoc sync --apply --root KB <путь>` (или `todoc validate --all`) — должно быть 0 диагностик.
- Если шаблон нарушает структуру типа, `docs new` откажет с `types.template_invalid`
  и ничего не запишет: чините шаблон, а не обходите проверку.

## Чего не делать

- Не создавать файл руками в обход `docs new`: потеряете шаблон и стартовые метаданные.
- Не оставлять подсказки `<!-- ... -->` в готовом документе и не править руками `created`/`updated`.
