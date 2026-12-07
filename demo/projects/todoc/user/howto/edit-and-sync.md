---
id: doc:projects/todoc/user/howto/edit-and-sync.md
title: "Правка документа и todoc sync"
doc_type: howto
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: howto
audience: ["user", "agent"]
tags: ["howto", "docs", "user-docs", "docs-edit", "sync"]
---

# Правка документа и `todoc sync`

## Задача

Изменить существующий документ и зафиксировать изменение: обновить `updated`, записать
событие в журнал истории, обновить индекс и проверить файл.

## Рецепт

Есть два способа — прямая правка файла и структурный патч.

**Прямая правка + `sync`** (основной путь для людей и агентов). Правьте файл любым
инструментом, затем финализируйте:

```bash doctest
todoc init --root kb --apply --output json > /dev/null
todoc docs new --root kb --doc-type note --title "Заметка" --dir notes --apply --output json > /dev/null
sed -i 's/<!-- ЗАПОЛНИ.*-->/Текст заметки./' kb/notes/zametka.md
todoc sync --root kb notes/zametka.md --output json
todoc sync --root kb notes/zametka.md --apply --output json
# expect: "ok": true
```

`sync` без `--apply` только показывает, что будет зафиксировано.

**Структурный патч `docs edit`** — когда правку нужно сначала показать человеку. Патч —
JSON со списком операций; секционные операции меняют тело раздела по заголовку:

```bash doctest
cat > patch.json <<'JSON'
{"ops": [{"op": "replace_section", "heading": "## Суть", "text": ["Новый текст раздела."]}]}
JSON
todoc docs edit --root kb --id doc:notes/zametka.md --patch-file patch.json --save-plan edit-plan.json --output json
todoc plan apply --root kb --plan-file edit-plan.json --output json
grep -c "Новый текст раздела." kb/notes/zametka.md
# expect: "preview": true
# expect: ^1$
```

`--save-plan` сохраняет предпросмотр, а `plan apply` применяет **ровно показанное**:
если файл успел измениться, применение откажет (`write.hash_mismatch`).

## Проверка

```bash doctest
todoc log --root kb --limit 3 --output json
todoc validate --root kb --all --output json
# expect: "kind": "doc\.(sync|edit)
# expect: "diagnostic_count": 0
```

## Подводные камни

- Забытый `sync` после прямой правки — индекс и журнал отстают; `todoc status` и
  `validate` подскажут, какие файлы не зафиксированы.
- `write.hash_mismatch` — файл изменился между предпросмотром и применением: сделайте
  предпросмотр заново.
- `edit.section_not_found` — заголовок в патче не совпал с документом.
