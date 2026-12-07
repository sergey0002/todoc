---
id: doc:projects/todoc/user/howto/file-bug-report.md
title: "Завести баг-репорт"
doc_type: howto
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: howto
audience: ["user", "agent"]
tags: ["howto", "docs", "user-docs", "bugs"]
---

# Завести баг-репорт

## Задача

Зафиксировать ошибку или трение в работе `todoc` типизированным документом
`bug_report`, чтобы его можно было найти, проверить пробой и закрыть по подтверждению.

## Рецепт

1. Проверьте, что такого репорта ещё нет:

```bash doctest
todoc docs search --root demo --project todoc --doc-type bug_report --query "docs move медленно" --limit 3 --output json
# expect: "ok": true
```

2. Создайте репорт из шаблона в папке `bugs/` проекта. Номер `BUG-NNN` — следующий
   свободный (последние видны в `docs list --doc-type bug_report`); поля шапки —
   номер, статус, критичность, влияние на агента, компонент — передаются файлом
   `--attributes-file`, их допустимые значения задаёт схема типа (`types show bug_report`):

```bash doctest
cat > attrs.json <<'JSON'
{"bug_id": "BUG-999", "status": "open", "severity": "minor", "agent_impact": ["friction"], "component": "engine", "found": "2026-12-07"}
JSON
todoc docs new --root demo --project todoc --doc-type bug_report --title "BUG-999: пример репорта" --path projects/todoc/bugs/bug-999-example.md --attributes-file attrs.json --apply --output json
grep -E '^## ' demo/projects/todoc/bugs/bug-999-example.md
# expect: "applied": true
# expect: ^## Шаги воспроизведения$
```

3. Заполните разделы «Сводка», «Шаги воспроизведения», «Ожидаемое/Фактическое
   поведение», «Доказательства» (точные команды и коды диагностик), затем
   `todoc sync --root demo --project todoc <путь> --apply`.

## Проверка

```bash doctest
todoc docs status --root demo --project todoc --id doc:projects/todoc/bugs/bug-999-example.md --output json
todoc validate --root demo --all --output json
# expect: "status": "open"
# expect: "diagnostic_count": 0
```

## Подводные камни

- Статус `fixed` ставит не автор исправления, а владелец после проверки; до этого
  репорт остаётся `open`, даже если проба `tools/bug_acceptance.py` уже даёт `fixed`.
- Пишите в «Доказательства» код диагностики (`docs.not_found`, `write.hash_mismatch`…) —
  по нему репорт находится поиском.
