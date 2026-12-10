---
id: doc:projects/todoc/user/troubleshooting/write-rejected.md
title: "Запись отклонена: устаревший план или занятый датасет"
doc_type: troubleshooting
lang: ru
created: 2026-12-07
updated: 2026-12-09
diataxis: howto
audience: ["user", "agent"]
tags: ["troubleshooting", "docs", "user-docs", "cas", "review-first"]
---

# Запись отклонена: устаревший план или занятый датасет

## Симптом

`--apply --if-hash …` отвечает exit 5 и `ok: false`: файл не изменён, хотя предпросмотр
был успешным. Или команда записи сразу отказывает, потому что идёт другая запись.

## Коды диагностик

| Код | Где возникает |
|---|---|
| `write.hash_mismatch` | большинство команд с `--if-hash`: `docs edit`, `records edit`, `sync`, `revert`, `project init`, `plan apply` |
| `move.plan_stale`, `folderize.plan_stale` | `docs move`, `docs folderize`, откат переноса |
| `queue.plan_stale` | переходы `todoc queues …` |
| `flows.plan_stale` | `flows step` с позицией |
| `change.base_hash_mismatch` | `change apply`: цель изменилась после записи дельты |
| `plan.digest_mismatch` | пакетный план SDK |
| `edit.expect_mismatch` | строковая операция патча с `expect` |
| `source.hash_mismatch`, `move.hash_mismatch` | файл изменился прямо во время записи |
| `write.busy` | другая команда держит блокировку записи |

## Причины

Запись в todoc — review-first: предпросмотр возвращает хэш состояния, а применение
сверяет его (compare-and-swap, CAS). Хэш расходится, если между предпросмотром и
применением:

- файл правили руками, другим агентом или другой командой;
- изменились правила, типы, опции команды или дата (у переноса хэш покрывает весь план);
- в `--if-hash` подставили хэш из другого ответа или из другого поля.

Поле с хэшем у разных команд называется по-разному ([[bug-if-hash-token-differs-per-command]]): `plan_hash` (`docs move`,
`folderize`, `docs new`, `interop export`, `change archive`, `records status`),
`expected_hash` (`docs edit`, `records edit`, `tags set`, `stale --ack|--reanchor`),
`current_hash` (`revert`). `write.busy` значит, что параллельно идёт другая запись — два
писателя в один датасет todoc не пускает.

Воспроизведение — применение с чужим хэшем:

```bash doctest
cat > patch.json <<'JSON'
{"ops": [{"op": "replace_section", "heading": "## Проверка", "text": ["Теги видны в tags list."]}]}
JSON
todoc docs edit --root demo --project todoc --id doc:projects/todoc/user/howto/tags.md \
  --patch-file patch.json --apply --if-hash sha256:0000000000000000000000000000000000000000000000000000000000000000 --output json
# expect-exit: 5
# expect: "code": "write.hash_mismatch"
```

## Решение

1. Не подставляйте старый хэш повторно. Сделайте предпросмотр заново, прочитайте diff и
   примените **новый** хэш:

```bash doctest
h=$(todoc docs edit --root demo --project todoc --id doc:projects/todoc/user/howto/tags.md \
      --patch-file patch.json --output json \
    | python3 -c 'import json,sys; print(json.load(sys.stdin)["data"]["result"]["expected_hash"])')
todoc docs edit --root demo --project todoc --id doc:projects/todoc/user/howto/tags.md \
  --patch-file patch.json --apply --if-hash "$h" --output json
# expect: "applied": true
```

2. Если файл изменил кто-то другой — сначала посмотрите, что именно
   (`todoc diff --path <путь>`, `todoc log --path <путь>`), и решите, нужна ли ваша правка
   поверх.
3. Чтобы применить ровно показанное, сохраните предпросмотр: `--save-plan plan.json`, затем
   `todoc plan apply --plan-file plan.json` (файл плана — вне датасета).
4. `change.base_hash_mismatch`: перечитайте цель, обновите дельту и `change validate`.
5. `write.busy`: дождитесь завершения другой команды и повторите предпросмотр; не удаляйте
   блокировку вручную, пока писатель жив.

См. также: [правка и sync](../howto/edit-and-sync.md),
[review-first и CAS](../explanation/review-first-and-cas.md).
