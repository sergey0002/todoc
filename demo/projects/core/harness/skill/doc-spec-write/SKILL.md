---
id: "doc:projects/core/harness/skill/doc-spec-write/SKILL.md"
title: "Написание спеки"
name: doc-spec-write
description: >
  Написание capability-спеки SHALL + WHEN/THEN с дельтой ADDED/MODIFIED/REMOVED и сверкой с конституцией до сохранения. Применять, когда новое требование фиксируется нормативно.
doc_type: agent_skill
lang: ru
created: 2026-11-26
updated: 2026-12-06
tags: [skill, documentation, agent]
---

# Написание спеки

## Когда применять

- Требование фиксируется нормативно (SHALL) с проверяемыми сценариями;
- изменение вводит дельту требований (OpenSpec-интероп).

## Шаги

1. Эталон: `todoc types prompt spec_doc --op create --root KB`.
2. Гейт до сохранения: сверка с конституцией — `todoc docs read --root KB --id doc:constitution`
   (принципы P1-…); требование противоречит конституции — остановись и доложи.
3. Черновик: `docs new --root KB --doc-type spec_doc --title "<Название>" --path specs/<имя>.md`;
   Requirement: «Система SHALL <проверяемое>» + «Проверка: <тест/команда>»;
   сценарии `#### Scenario: N` с `- **WHEN** / - **THEN**`.
4. Дельта в изменение: SHALL-строки → `requirements_delta` записи `change:<slug>`
   (added/modified/removed) прямой правкой файла + `todoc sync --apply --root KB <путь>`.
5. Проверка: `validate --all` — 0 диагностик; скан заглушек; THEN наблюдаем.

## Стоп-условия

- Требование не проверяемо — вернись к пользователю за критерием.
- Противоречие конституции — не сохраняй, доложи конфликт.
