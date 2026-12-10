---
id: doc:projects/todoc/user/howto/history-and-revert.md
title: "История изменений и откат"
doc_type: howto
lang: ru
created: 2026-12-07
updated: 2026-12-10
diataxis: howto
audience: ["user", "agent"]
tags: ["howto", "docs", "user-docs", "history", "revert"]
---

# История изменений и откат

## Задача

Узнать, кто и когда менял документ, увидеть его прежнее содержимое и разницу между
версиями, пометить важное состояние и откатить неудачную правку.

## Рецепт

Каждая запись через CLI (`docs new`, `docs edit`, `sync`, перенос, откат) попадает в
журнал `.todoc/history/` вместе с образом файла «до» правки. Пример — на учебном
датасете:

1. Подготовьте заметку и две правки через `docs edit`:

```bash doctest
todoc init --root kb --apply --output json >/dev/null
todoc docs new --root kb --doc-type note --title "Журнал" --dir notes --apply --output json >/dev/null
cat > v1.json <<'JSON'
{"ops": [{"op": "replace_section", "heading": "## Суть", "text": ["Версия 1."]}]}
JSON
cat > v2.json <<'JSON'
{"ops": [{"op": "replace_section", "heading": "## Суть", "text": ["Версия 2."]}]}
JSON
todoc docs edit --root kb --id doc:notes/zhurnal.md --patch-file v1.json --apply --output json >/dev/null
todoc docs edit --root kb --id doc:notes/zhurnal.md --patch-file v2.json --apply --output json >/dev/null
grep 'Версия' kb/notes/zhurnal.md
# expect: ^Версия 2\.$
```

2. Журнал файла — от новых событий к старым; у события `rev`, `kind` и пути:

```bash doctest
todoc log --root kb --path notes/zhurnal.md --output json
# expect: "kind": "doc.edit"
# expect: "rev"
```

3. Содержимое на ревизии и разница между ревизиями (`show REV`, `diff REV_A REV_B`;
   без ревизий — текущее состояние и последняя правка):

```bash doctest
revs=$(todoc log --root kb --path notes/zhurnal.md --output json | python3 -c "import json,sys;print(' '.join(i['rev'] for i in json.load(sys.stdin)['data']['result']['items']))")
set -- $revs
todoc show "$2" --root kb --path notes/zhurnal.md --output json
todoc diff "$2" "$1" --root kb --path notes/zhurnal.md --output json
# expect: Версия 1\.
# expect: "changed": true
```

4. Кто менял раздел (`blame --section`) и общая хронология (`timeline`):

```bash doctest
todoc blame --root kb --path notes/zhurnal.md --section "## Суть" --output json
todoc timeline --root kb --path notes/zhurnal.md --output json
# expect: "ranges"
# expect: "entry": "event"
```

   Пустой ответ с предупреждением значит опечатку, а не отсутствие истории: путь, которого
   нет ни в датасете, ни в журнале, даёт `history.path_not_found`, несуществующий раздел —
   `history.section_not_found`:

```bash doctest
todoc blame --root kb --path notes/zhurnal-opechatka.md --output json
todoc blame --root kb --path notes/zhurnal.md --section "## Нет такого" --output json
# expect: "history.path_not_found"
# expect: "history.section_not_found"
```

5. Пометьте состояние именем (`tag`, по умолчанию — последнее событие) — имя потом
   работает вместо `rev` и в фильтре `log --tag`:

```bash doctest
todoc tag stable --root kb --apply --output json
todoc log --root kb --tag stable --output json
# expect: "stable"
```

6. Откатите последнюю правку: `revert REV` возвращает файлу образ «до» этого события.
   Предпросмотр показывает `current_hash`, `new_hash` и `range_conflict` — признак, что
   после события файл менялся ещё и откат сотрёт эти правки. `current_hash` передайте в
   `--if-hash`: откат не пройдёт, если файл успел измениться:

```bash doctest
last=$(todoc log --root kb --path notes/zhurnal.md --limit 1 --output json | python3 -c "import json,sys;print(json.load(sys.stdin)['data']['result']['items'][0]['rev'])")
todoc revert "$last" --root kb --path notes/zhurnal.md --output json
hash=$(todoc revert "$last" --root kb --path notes/zhurnal.md --output json | python3 -c "import json,sys;print(json.load(sys.stdin)['data']['result']['current_hash'])")
todoc revert "$last" --root kb --path notes/zhurnal.md --apply --if-hash "$hash" --output json >/dev/null
grep 'Версия' kb/notes/zhurnal.md
# expect: "range_conflict": false
# expect: ^Версия 1\.$
```

Откат всех файлов одного изменения — `revert --change change:<id>`.

7. Обслуживание журнала. `history export --to <папка>` копирует журнал и снимки для
   резервной копии (папка — внутри датасета, новая); `history adopt` снимает текущее
   состояние файлов как базовую линию — для датасета, который вели без журнала. Обе
   команды сначала показывают план:

```bash doctest
todoc history export --root kb --to backup/history --output json
todoc history adopt --root kb --output json
# expect: "files"
# expect: "paths"
```

## Проверка

`log --path` показывает событие отката поверх прежних, `show` без ревизии — текущий
текст.

## Подводные камни

- Журнал хранит только образы «до». Правка файла в редакторе с последующим `sync`
  образа «до» не оставляет: `show`/`revert` такой ревизии отвечают
  `history.revision_unknown` вместо чужой версии ([[bug-show-diff-wrong-version-for-sync-revisions]]). Правьте через `docs edit`,
  если важна история.
- Неизвестная ревизия — `history.revision_unknown`, а не текущий файл.
- Журнал растёт; старые снимки чистит `todoc history gc` (сначала предпросмотр).
