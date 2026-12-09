# Правка: `agent_role`

Роль субагента команды (волна 18, AD-25): кто он, что получает и отдаёт, какими скилами пользуется, чего не делает; шапка — настройки агента Kilo плоскими ключами (description, mode, model_class, temperature, steps, permission_edit, permission_bash, permission_task, skills, flow_steps). Лежит в harness/agents/ ядра или проекта, имя файла — имя роли; tools/gen_kilo_agents.py собирает из ролей .kilo/agents/*.md. Узел флоу ссылается на роль полем props.agent. НЕ применять: для скила — пошаговой методики (SKILL.md в harness/skills/), для флоу — порядка шагов (agent_flow), для описания человека или команды людей (note), для инструкции пользователю (howto).

## Как править

1. Прочитать целевой раздел через `todoc docs read --id doc:<путь> --section "<заголовок>"`
   (если нужна сверка конкурентных правок — запомнить `hash`).
2. Внести изменения напрямую в файл штатным редактором (не трогая поля `created` и `updated`
   во front matter).
3. Сразу после прямой правки выполнить короткую команду финализации:
   `todoc sync --apply --root KB <путь>` (при необходимости с `--if-hash <hash>`), убедившись,
   что `ok: true` и `diagnostics: []`.

После правки шапки пересоберите конфиги Kilo: `tools/gen_kilo_agents.py`, проверка — `--check`.

## Что нельзя ломать

Обязательные разделы: `## Роль`, `## Что получаешь`, `## Что отдаёшь`, `## Скилы`, `## Запреты`. Шапка: `description` (≤ 300), `mode` (`primary`|`subagent`|`all`), `model_class` (`smart`|`cheap`|`free`) обязательны; `temperature` 0–1, `steps` ≥ 1, `permission_edit`/`permission_bash` (`allow`|`ask`|`deny`), `permission_task`, `skills`, `flow_steps` — списки.

- Заголовки, по которым документ ищется: меняя заголовок, меняйте и ссылки на него.
- Ссылки на другие документы: `todoc sync` проверит целостность и обновит `updated` и историю.

## Чего не делать

- Не забывать вызывать `todoc sync --apply --root KB <путь>` после прямой правки файла.
- Не править вручную автособираемые витрины (`"generated": true`) — правьте их запись-источник.
