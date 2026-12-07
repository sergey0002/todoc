---
id: doc:projects/todoc/user/troubleshooting/stale-dependencies.md
title: "stale: устаревшие или неразрешимые зависимости"
doc_type: troubleshooting
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: howto
audience: ["user", "agent"]
tags: ["troubleshooting", "docs", "user-docs", "staleness", "derived-from"]
---

# stale: устаревшие или неразрешимые зависимости

## Симптом

`todoc stale` показывает документы в `result.stale`, `--git-range` отказывает, а
`--ack` или `--reanchor` не записывают изменения.

## Коды диагностик

| Код | Что означает |
|---|---|
| `staleness.anchor_unresolved` | цель якоря `derived_from` не найдена или не разбирается (exit 3 у `--anchor`) |
| `staleness.dependency_outside_root` | зависимость указывает за DATA_ROOT |
| `staleness.git_unavailable` | нет git или корень вне рабочего дерева git (exit 1) |
| `staleness.git_range_invalid` | git не разрешил диапазон коммитов (exit 2) |
| `staleness.code_changed` | документ называет изменённые файлы кода, а сам не менялся |
| `staleness.nothing_to_reanchor` | нет дрейфнувших разрешимых якорей — записывать нечего |
| `staleness.reanchor_ambiguous`, `staleness.reanchor_unsupported` | якорь нельзя заменить автоматически |
| `staleness.ack_unsupported` | `--ack` для JSON-записи или владельца без разрешимых зависимостей (exit 1) |
| `staleness.owner_not_found` | у владельца нет `derived_from` (exit 1) |

## Причины

Документ объявляет в `derived_from` якоря — путь, `путь#/json/pointer` или
`путь#section:Заголовок` — с хэшем содержимого на момент написания. Когда источник
меняется, хэш расходится и документ считается устаревшим. Неразрешимым якорь становится,
когда источник удалён, переименован мимо `docs move` или заголовок раздела изменился.

Воспроизведение: якорь на несуществующий файл и диапазон git вне репозитория (в песочнице
примеров git нет).

```bash doctest
todoc stale --root demo --project todoc --anchor projects/todoc/nope.md --section X --output json
# expect-exit: 3
# expect: "code": "staleness.anchor_unresolved"
```

```bash doctest
todoc stale --root demo --project todoc --git-range HEAD~1..HEAD --output json
# expect-exit: 1
# expect: "code": "staleness.git_unavailable"
```

## Решение

1. Перечитайте источник и сверьте с ним текст документа. Если правка документа не нужна
   (косметика источника), подтвердите текущий хэш: `todoc stale --ack <путь> --reason
   "<почему>"` (предпросмотр, затем `--apply --if-hash <expected_hash>`).
2. Если источник переехал или раздел переименован — `todoc stale --reanchor <путь>`
   перепишет разрешимые дрейфнувшие якоря во front matter (только Markdown с закрытым
   блоком `---`); неоднозначные и неразрешимые якоря правьте вручную.
3. Для JSON-записей обновляйте `derived_from` через `todoc records edit`.
4. `--git-range` запускайте внутри рабочего дерева git с существующей базой
   (`origin/master..HEAD`).

См. также: [устаревание и reanchor](../howto/stale-and-reanchor.md).
