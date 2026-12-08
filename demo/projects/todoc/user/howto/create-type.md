---
id: doc:projects/todoc/user/howto/create-type.md
title: "Создать свой тип"
doc_type: howto
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: howto
audience: ["user", "agent"]
tags: ["howto", "docs", "user-docs", "types"]
---

# Создать свой тип

## Задача

Описать новый тип документа или записи (своя схема, шаблон, обязательные разделы),
чтобы дальше просто говорить агенту «заведи `<тип>`», а `validate` проверял результат.

## Рецепт

1. Создайте дескриптор. Имя — 1–2 слова в `snake_case`; виды: `doc_type`,
   `entity_type`, `relation_type`, `dir_type`:

```bash doctest
todoc init --root kb --apply --output json > /dev/null
todoc types create --root kb --kind doc_type --id meeting_note --description "Протокол встречи" --output json
todoc types create --root kb --kind doc_type --id meeting_note --description "Протокол встречи" --apply --output json
ls kb/.todoc/doc_types/meeting_note
# expect: "applied": true
# expect: type\.json
```

2. Отредактируйте `kb/.todoc/doc_types/meeting_note/type.json` (обязательные разделы
   `required_sections`, допустимые статусы `allowed_statuses`) и `template.md` — это
   обычные файлы. Для записи (`entity_type`) — `schema.json` (JSON Schema) и
   `required_fields`.

```bash doctest
python3 - <<'PY'
import json, pathlib
p = pathlib.Path("kb/.todoc/doc_types/meeting_note/type.json")
d = json.loads(p.read_text(encoding="utf-8"))
d["required_sections"] = ["## Участники", "## Решения"]
p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
PY
todoc check-config --root kb --output json
# expect: "ok": true
```

3. Проверьте тип в деле: документ без обязательного раздела не проходит `validate`.

```bash doctest
mkdir -p kb/meetings
printf -- '---\nid: doc:meetings/m1.md\ntitle: "Встреча"\ndoc_type: meeting_note\n---\n\n# Встреча\n\n## Участники\n\nАня, Борис.\n' > kb/meetings/m1.md
todoc validate --root kb --all --output json
# expect-exit: 3
# expect: Решения
```

## Проверка

`todoc types show --root kb meeting_note` показывает тип, `types guide` включает его в
сгенерированную справку, `validate` проверяет документы этого типа.

## Подводные камни

- `types create` не трогает существующий тип — правка только файлами.
- После смены `type.json` пересоберите промпты типа, если используете их
  (`todoc types prompt`).
- Слишком общий тип путает агента: напишите в описании, когда тип **не** применять.
