# Удаление: `agent_role`

Роль субагента команды (волна 18, AD-25): кто он, что получает и отдаёт, какими скилами пользуется, чего не делает; шапка — настройки агента Kilo плоскими ключами (description, mode, model_class, temperature, steps, permission_edit, permission_bash, permission_task, skills, flow_steps). Лежит в harness/agents/ ядра или проекта, имя файла — имя роли; tools/gen_kilo_agents.py собирает из ролей .kilo/agents/*.md. Узел флоу ссылается на роль полем props.agent. НЕ применять: для скила — пошаговой методики (SKILL.md в harness/skills/), для флоу — порядка шагов (agent_flow), для описания человека или команды людей (note), для инструкции пользователю (howto).

## Порядок действий

1. Найти документ: `todoc docs search --query "<заголовок>" --doc-type agent_role --limit 5`.
2. Оценить последствия: `todoc validate --all` — битые ссылки станут `markdown.link.target_missing`, узлы флоу с `props.agent` этой роли — `agent_flow.agent_unknown`, задачи с полем `agent` — `planning.task_ref_unresolved`.
3. Если на документ кто-то ссылается — сначала убрать или перевести ссылки,
   и только потом удалять файл.
4. Удаление делает оператор (или агент по явной команде): `todoc` сам файлы не удаляет.

## Вместо удаления

- Устарело — пометьте статусом и добавьте связь `supersedes` на замену.
- Переехало — обновите ссылки и оставьте короткую заглушку-указатель.

## После удаления

- `todoc validate --all` — не появилось `markdown.link.target_missing`
  или `relation.dangling_target`.
- `todoc index rebuild` — индекс пересобран, счётчики сошлись.

## Чего не делать

- Не удалять документ, не проверив входящие ссылки.
- Не удалять файл, чтобы «пересоздать заново»: история и хеши теряются.
