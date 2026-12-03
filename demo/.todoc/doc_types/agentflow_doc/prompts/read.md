# Чтение: `agentflow_doc`

Витрина агентного флоу — для человека: какие шаги, где агент спросит пользователя, какие скилы и проверки. Истина — запись `agent_flow:<slug>` из `derived_from`.

## Как читать

```bash
todoc docs read --root KB --id doc:<путь> --section "Шаги"
todoc docs read --root KB --id doc:<путь> --section "Таблица решений"
```

Чтобы пройти флоу, витрина не нужна: `todoc flows step --root KB --id agent_flow:<slug> --save-cursor` и скил `process/flow-runner`. Дрейф витрины после правки записи показывает `todoc stale --root KB`.
