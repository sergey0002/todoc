# Чтение: `spec_doc`

Capability-спека (OpenSpec + Spec Kit): пользовательские истории с приоритетом, SHALL-требования с ID req-NNN (каждое — запись requirement), WHEN/THEN-сценарии, критерии успеха; маркер [NEEDS CLARIFICATION: …] запрещён в status: active.

## Как читать

```bash
todoc docs read --root KB --id doc:<путь или id> --section "<секция>"
todoc docs read --root KB --id doc:<id>          # целиком (с бюджетом)
```

Обязательные секции: `## Требования`, `## Сценарии`, `## Открытые вопросы`.
