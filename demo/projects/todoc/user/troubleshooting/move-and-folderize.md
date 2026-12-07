---
id: doc:projects/todoc/user/troubleshooting/move-and-folderize.md
title: "Перенос или folderize не выполняется"
doc_type: troubleshooting
lang: ru
created: 2026-12-07
updated: 2026-12-07
diataxis: howto
audience: ["user", "agent"]
tags: ["troubleshooting", "docs", "user-docs", "move", "folderize"]
---

# Перенос или folderize не выполняется

## Симптом

`todoc docs move` или `todoc folderize` отказывает уже на предпросмотре или при
применении; откат переноса (`revert --change`) не находит событие.

## Коды диагностик

| Код | Что означает |
|---|---|
| `move.baseline_invalid` | в датасете уже есть ошибки `validate` (exit 3) |
| `move.same_path` | источник и цель совпадают (exit 2) |
| `move.target_dir_missing` | родительской папки цели нет (exit 3) |
| `move.target_exists`, `folderize.target_exists` | цель занята (exit 5) |
| `move.extension_mismatch` | цель меняет расширение Markdown (exit 3) |
| `move.case_only_rename` | новое имя отличается только регистром (exit 3) |
| `move.source_not_markdown`, `move.source_unsupported`, `folderize.source_unsupported` | переносится не один Markdown (JSON, CSV, папка, SKILL.md) |
| `move.target_reserved`, `move.target_symlink`, `move.path_invalid` | путь цели небезопасен |
| `move.link_unsupported`, `move.wikilink_ambiguous` | входящую ссылку нельзя переписать однозначно |
| `move.active_change_conflict` | перенос затрагивает открытое изменение |
| `move.plan_stale`, `folderize.plan_stale` | что-то изменилось после предпросмотра (exit 5) |
| `move.revert_not_found`, `move.revert_conflict` | откат: нет события или файлы уже изменились |
| `move.index_failed` | файлы и история записаны (`committed=true`), индекс — нет |

## Причины

Перенос — транзакция над всем корпусом: он переписывает входящие ссылки, связи и якоря
`derived_from`, поэтому сначала требует валидного датасета, а затем проверяет виртуальное
состояние «после». Всё, что не доказуемо безопасно (неоднозначный wikilink, ссылка с
нестандартной разметкой, дельта открытого изменения), останавливает операцию целиком,
а не переносится частично.

Воспроизведение: совпадающие пути, несуществующая папка и занятая цель.

```bash doctest
todoc docs move --root demo --from projects/todoc/user/howto/tags.md --to projects/todoc/user/howto/tags.md --output json
# expect-exit: 2
# expect: "code": "move.same_path"
```

```bash doctest
todoc docs move --root demo --from projects/todoc/user/howto/tags.md --to projects/todoc/nodir/tags.md --output json
# expect-exit: 3
# expect: "code": "move.target_dir_missing"
```

```bash doctest
todoc docs move --root demo --from projects/todoc/user/howto/tags.md --to projects/todoc/user/howto/work-queue.md --output json
# expect-exit: 5
# expect: "code": "move.target_exists"
```

## Решение

1. `move.baseline_invalid`: сначала `todoc validate --all` и исправление ошибок
   (предупреждения перенос не блокируют).
2. Создайте папку цели отдельно — `docs move` папок не создаёт; для «документ → папка с
   тем же именем» есть `folderize`.
3. Переименование регистра делайте в два шага через временное имя.
4. Неоднозначные ссылки перепишите в обычную inline-ссылку или однозначный wikilink и
   повторите предпросмотр.
5. Открытое изменение сначала примените или архивируйте (`change apply`/`change archive`).
6. `*.plan_stale` — повторите предпросмотр и примените новый `plan_hash`.
7. `move.index_failed` — не повторяйте перенос: выполните `todoc index rebuild --apply`.
8. Откат: `todoc revert --change <change_id>` с полным `change_id` из ответа переноса.

См. также: [перенос и folderize](../howto/move-and-folderize.md).
