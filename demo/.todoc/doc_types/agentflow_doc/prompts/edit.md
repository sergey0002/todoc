# Правка: `agentflow_doc`

`agentflow_doc` — автособираемая витрина (`"generated": true`). **Не редактируйте её вручную**: пересборка затрёт правки, а `todoc sync` отклонит прямую правку (`docs.derived_edited_directly`).

## Как обновлять правильно

1. Запись-источник указана в `derived_from` шапки (`records/agent_flows/<slug>.json` или другая папка).
2. Отредактируйте запись напрямую и выполните `todoc sync --apply --root KB <путь-к-записи>`; `todoc validate --root KB --all` проверит граф флоу.
3. Пересоберите витрину: `todoc docs flow render --root KB --id agent_flow:<slug> --write <путь-витрины>` (preview), затем `--apply --if-hash <plan_hash>` из `next_actions`.

> **Метаданные:** шапку витрины (`doc_type`, `derived_from`) пишет движок — руками не заполнять.
