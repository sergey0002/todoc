# agent_flow: delete

Перед удалением найди ссылки на флоу: `todoc relations search --from <record_id>`, узлы `subflow` других флоу (`props.flow_id`), поле `flows` в дескрипторах типов и привязки очередей. Чаще достаточно выключить флоу (`"enabled": false`). Удаление файла — обычной операцией, затем `todoc validate --all`.
