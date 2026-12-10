---
id: doc:projects/todoc/user/howto/file-bug-report.md
title: "Завести баг-репорт"
doc_type: howto
lang: ru
created: 2026-12-07
updated: 2026-12-09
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

2. Создайте репорт из шаблона в папке `bugs/` проекта. Номера нет: идентификатор — имя
   файла `bug-<слаг>.md`, слаг — короткая суть по-английски (латиница, цифры, дефисы,
   до 60 знаков). Занятое имя `docs new` отвергает с `identity.taken` и называет файл —
   скорее всего, это тот же баг, дополните его. Поля шапки — статус, критичность, влияние
   на агента, компонент — передаются файлом `--attributes-file`, их допустимые значения
   задаёт схема типа (`types show bug_report`):

```bash doctest
cat > attrs.json <<'JSON'
{"status": "open", "severity": "minor", "agent_impact": ["friction"], "component": "engine", "found": "2026-12-07"}
JSON
todoc docs new --root demo --project todoc --doc-type bug_report --title "пример репорта" --path projects/todoc/bugs/bug-example-report.md --attributes-file attrs.json --apply --output json
grep -E '^## ' demo/projects/todoc/bugs/bug-example-report.md
# expect: "applied": true
# expect: ^## Шаги воспроизведения$
```

3. Заполните разделы «Сводка», «Шаги воспроизведения», «Ожидаемое/Фактическое
   поведение», «Доказательства» (точные команды и коды диагностик), затем
   `todoc sync --root demo --project todoc <путь> --apply`.

4. Сверьте заполненный репорт с похожими: `docs dedupe` сравнивает команды из «Шагов
   воспроизведения», коды диагностик, компонент и слова заголовка и показывает пары с оценкой
   от `--min-score` (по умолчанию 0.3). Пара с высокой оценкой — повод прочитать второй репорт:
   тот же дефект — склейте пару `docs merge-duplicate --keep <основной> --duplicate <дубль>`
   (превью, затем `--apply --if-hash <plan_hash>`): у дубля `status: duplicate` и `duplicate_of`,
   в «Заметки» основного — ссылка и недостающие шаги и доказательства. Основной — более ранний
   по `found`.

```bash doctest
todoc docs dedupe --root demo --project todoc --id doc:projects/todoc/bugs/bug-example-report.md --output json
# expect: "ok": true
```

## Проверка

```bash doctest
todoc docs status --root demo --project todoc --id doc:projects/todoc/bugs/bug-example-report.md --output json
todoc validate --root demo --all --output json
# expect: "status": "open"
# expect: "diagnostic_count": 0
```

## Подводные камни

- Статус `fixed` ставит не автор исправления, а владелец после проверки; до этого
  репорт остаётся `open`, даже если проба `tools/bug_acceptance.py` уже даёт `fixed`.
- Ссылайтесь на репорт по идентификатору: `[[bug-<слаг>]]` в тексте, голый `bug-<слаг>`
  в коде. Старый номер (`BUG-NNN`) ищется по полю `legacy_id`.
- Пишите в «Доказательства» код диагностики (`docs.not_found`, `write.hash_mismatch`…) —
  по нему репорт находится поиском.
