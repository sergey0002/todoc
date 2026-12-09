---
id: doc:projects/todoc/user/howto/move-and-folderize.md
title: "Перенести документ и превратить его в папку"
doc_type: howto
lang: ru
created: 2026-12-07
updated: 2026-12-09
diataxis: howto
audience: ["user", "agent"]
tags: ["howto", "docs", "user-docs", "move", "folderize"]
---

# Перенести документ и превратить его в папку

## Задача

Переложить документ в другое место базы так, чтобы ссылки на него не сломались, или
превратить разросшийся документ в одноимённую папку, куда лягут его части.

## Рецепт

Пример идёт на учебном датасете — на большом датасете перенос медленный ([[bug-docs-move-slow-no-batch]]).

1. Подготовьте датасет с двумя связанными заметками:

```bash doctest
todoc init --root kb --apply --output json >/dev/null
todoc docs new --root kb --doc-type note --title "Исходная" --dir notes --apply --output json >/dev/null
todoc docs new --root kb --doc-type note --title "Ссылающаяся" --dir notes --apply --output json >/dev/null
printf '\nСм. [исходную](ishodnaya.md).\n' >> kb/notes/ssylayuschayasya.md
todoc sync --root kb notes/ssylayuschayasya.md --apply --output json
# expect: "status": "synced"
```

2. Предпросмотр переноса: новый путь, новый `doc_id` и список файлов, где будут
   переписаны ссылки:

```bash doctest
mkdir -p kb/archive
todoc docs move --root kb --id doc:notes/ishodnaya.md --to archive/ishodnaya.md --output json
# expect: "old_id": "doc:notes/ishodnaya.md"
# expect: "new_id": "doc:archive/ishodnaya.md"
```

3. Примените с `plan_hash` предпросмотра в `--if-hash` (без него `--apply` отказывает).
   Ссылка в соседней заметке переписывается автоматически:

```bash doctest
hash=$(todoc docs move --root kb --id doc:notes/ishodnaya.md --to archive/ishodnaya.md --output json | python3 -c "import json,sys;print(json.load(sys.stdin)['data']['result']['plan_hash'])")
todoc docs move --root kb --id doc:notes/ishodnaya.md --to archive/ishodnaya.md --apply --if-hash "$hash" --output json >/dev/null
grep -o '(../archive/ishodnaya.md)' kb/notes/ssylayuschayasya.md
# expect: \.\./archive/ishodnaya\.md
```

`--keep-id` сохраняет прежний `doc_id` в front matter — внешние ссылки по id не
ломаются.

4. Превратите документ в папку: `notes/x.md` переезжает в `notes/x/x.md`, рядом
   появляется `.config.json` с заголовком и описанием из документа, ссылки переписываются:

```bash doctest
todoc folderize --root kb --id doc:notes/ssylayuschayasya.md --output json
hash=$(todoc folderize --root kb --id doc:notes/ssylayuschayasya.md --output json | python3 -c "import json,sys;print(json.load(sys.stdin)['data']['result']['plan_hash'])")
todoc folderize --root kb --id doc:notes/ssylayuschayasya.md --apply --if-hash "$hash" --output json >/dev/null
ls -A kb/notes/ssylayuschayasya
# expect: "target": "notes/ssylayuschayasya/ssylayuschayasya.md"
# expect: ^\.config\.json$
```

## Проверка

Старый id больше не находится, база валидна:

```bash doctest
todoc validate --root kb --output json
# expect: "diagnostic_count": 0
```

```bash doctest
# expect-exit: 3
todoc docs read --root kb --id doc:notes/ishodnaya.md --output json
# expect: docs.not_found
```

## Подводные камни

- Перенос по одному документу; пакетного режима нет ([[bug-docs-move-slow-no-batch]]).
- Предпросмотр переноса не проверяет окно записи — скоуп проверяется на `--apply`
  ([[bug-move-preview-ignores-write-scope]]).
- Папки `.research` перенос отвергает ([[bug-move-rejects-dot-directories]]).
- Поле `source:` в front matter перенос переписывает как ссылку ([[bug-move-rewrites-source-provenance]]) — для пути к
  исходнику в репозитории используйте `repo_source:`.
