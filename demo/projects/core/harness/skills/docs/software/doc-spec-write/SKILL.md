---
id: "doc:projects/core/harness/skills/docs/software/doc-spec-write/SKILL.md"
title: "Написание спеки"
name: doc-spec-write
description: >
  Use when a new requirement must be fixed normatively: writes a capability spec with SHALL statements and WHEN/THEN scenarios, an ADDED/MODIFIED/REMOVED delta for the change, and checks it against the constitution before saving. Not for business rules (doc-rule-capture).
doc_type: agent_skill
lang: ru
created: 2026-11-26
updated: 2026-12-12
tags: [skill, documentation, agent]
---

# Написание спеки

## When to Use

- Требование фиксируется нормативно (SHALL) с проверяемыми сценариями;
- изменение вводит дельту требований (OpenSpec-интероп).

## Procedure

1. Эталон: `todoc types prompt spec_doc --op create --root KB`.
2. Гейт до сохранения: сверка с конституцией — `todoc docs read --root KB --id doc:constitution`
   (принципы P1-…); требование противоречит конституции — остановись и доложи.
3. Черновик: `docs new --root KB --doc-type spec_doc --title "<Название>" --path specs/<имя>.md`;
   Requirement: «Система SHALL <проверяемое>» + «Проверка: <тест/команда>»;
   сценарии `#### Scenario: N` с `- **WHEN** / - **THEN**`.
4. Дельта в изменение: SHALL-строки → `requirements_delta` записи `change:<slug>`
   (added/modified/removed) прямой правкой файла + `todoc sync --apply --root KB <путь>`.
5. Проверка: `validate --all` — 0 диагностик; скан заглушек; THEN наблюдаем.

## Example

```markdown
### Requirement: Окно возврата

Система SHALL отклонять возврат позже 30 дней после доставки.
Проверка: `pytest tests/test_refund.py::test_window`.

#### Scenario: 1
- **WHEN** покупатель запрашивает возврат через 40 дней
- **THEN** ответ содержит код `REFUND_DENIED`
```

## Pitfalls

- Требование не проверяемо — вернись к пользователю за критерием.
- Противоречие конституции — не сохраняй, доложи конфликт.
