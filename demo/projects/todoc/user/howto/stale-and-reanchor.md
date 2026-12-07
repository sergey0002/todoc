---
id: doc:projects/todoc/user/howto/stale-and-reanchor.md
title: "Устаревание: найти, подтвердить, переякорить"
doc_type: howto
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: howto
audience: ["user", "agent"]
tags: ["howto", "docs", "user-docs", "staleness", "derived-from"]
---

# Устаревание: найти, подтвердить, переякорить

## Задача

Понять, какие документы отстали от своих источников, и привести их в порядок: обновить
текст и переякорить зависимость или подтвердить, что изменение источника их не касается.

## Рецепт

Документ объявляет источники в `derived_from`: путь, фрагмент (`#section:<заголовок>` или
`#/json/pointer` для записи) и хэш фрагмента на момент написания. `todoc stale` сверяет
хэши с текущими файлами. Пример — на учебном датасете:

1. Две заметки: «Вывод» опирается на раздел «Суть» заметки «Источник». Текущий якорь
   фрагмента печатает `stale --anchor`:

```bash doctest
todoc init --root kb --apply --output json >/dev/null
todoc docs new --root kb --doc-type note --title "Источник" --dir notes --apply --output json >/dev/null
todoc docs new --root kb --doc-type note --title "Вывод" --dir notes --apply --output json >/dev/null
todoc stale --root kb --anchor notes/istochnik.md --section "Суть" --output json
# expect: notes/istochnik.md#section:Суть@sha256:
```

2. Запишите якорь в `derived_from` вывода и проверьте — устаревших нет:

```bash doctest
anchor=$(todoc stale --root kb --anchor notes/istochnik.md --section "Суть" --output json | python3 -c "import json,sys;print(json.load(sys.stdin)['data']['result']['anchors'][0]['anchor'])")
sed -i "s|^lang: ru$|lang: ru\nderived_from: [\"$anchor\"]|" kb/notes/vyvod.md
todoc sync --root kb notes/vyvod.md --apply --output json >/dev/null
todoc stale --root kb --output json
# expect: "stale": 0
```

3. Источник меняется — вывод становится устаревшим (`staleness.dependency_changed`;
   удалённый или перенесённый источник даёт `staleness.dependency_missing`):

```bash doctest
sed -i 's/<!-- ЗАПОЛНИ.*-->/Новый факт./' kb/notes/istochnik.md
todoc sync --root kb notes/istochnik.md --apply --output json >/dev/null
todoc stale --root kb --output json
# expect: "stale": 1
# expect: staleness\.dependency_changed
```

4. Вариант А — изменение касается вывода: обновите его текст, затем переякорите на
   текущие хэши (`--reanchor`, предпросмотр → `--apply --if-hash`; `--only <путь>` —
   только зависимости на один источник):

```bash doctest
todoc stale --root kb --reanchor notes/vyvod.md --output json
hash=$(todoc stale --root kb --reanchor notes/vyvod.md --output json | python3 -c "import json,sys;print(json.load(sys.stdin)['data']['result']['expected_hash'])")
todoc stale --root kb --reanchor notes/vyvod.md --apply --if-hash "$hash" --output json >/dev/null
todoc stale --root kb --output json
# expect: "changes"
# expect: "stale": 0
```

5. Вариант Б — изменение не касается вывода: подтвердите дрейф с причиной (`--ack`
   `--reason`); подтверждение действует, пока источник не изменится снова:

```bash doctest
sed -i 's/Новый факт\./Уточнённый факт./' kb/notes/istochnik.md
todoc sync --root kb notes/istochnik.md --apply --output json >/dev/null
hash=$(todoc stale --root kb --ack notes/vyvod.md --reason "уточнение формулировки" --output json | python3 -c "import json,sys;print(json.load(sys.stdin)['data']['result']['expected_hash'])")
todoc stale --root kb --ack notes/vyvod.md --reason "уточнение формулировки" --apply --if-hash "$hash" --output json >/dev/null
todoc stale --root kb --output json
# expect: "stale": 0
```

## Проверка

`todoc stale` (в раскладке projects — с `--project <slug>`) возвращает `"stale": 0`.

## Подводные камни

- Переякорить, не прочитав изменение, — значит спрятать расхождение. Сначала
  `todoc diff --path <источник>`, потом `--reanchor`.
- Перенос и `folderize` переписывают пути в `derived_from`, а не хэши; правка ссылок
  внутри раздела-источника меняет его хэш.
- Документы, которые упоминают файлы репозитория, изменённые в диапазоне коммитов, —
  `todoc stale --git-range BASE..HEAD`.
- Derived-экспорты (`interop export --write`) перегенерируются той же командой, а не
  переякориваются.
