---
id: "doc:projects/todoc/bugs/archive/bug-change-open-preview-id-unresolvable.md"
title: "превью change open возвращает change_id, который не резолвится до --apply, без подсказки"
doc_type: bug_report
lang: ru
created: 2026-12-06
updated: 2026-12-18
status: fixed
severity: minor
agent_impact: friction
tags: [bugs, bug-report, change, preview, ids]
legacy_id: "BUG-110"
---

# превью change open возвращает change_id, который не резолвится до --apply, без подсказки

| Поле | Значение |
|---|---|
| Bug ID | bug-change-open-preview-id-unresolvable |
| Компонент | cli |
| Обнаружено | 2026-12-06 — полный аудит CLI, прогон жизненного цикла `change` на копии датасета |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

`todoc change open` без `--apply` возвращает готовый `change_id`
(`change:<slug>`) и `plan_hash`, но запись при этом не создаётся; все
пять команд чтения/исполнения (`change show`, `change validate`,
`change verify`, `change apply`, `change archive`) на этот id отвечают
`change.not_found` (exit 3/6), а `next_actions` и `guidance` превью пусты —
подсказки «запись появится при `--apply`» нет.

## Шаги воспроизведения

1. `todoc change open --root <R> --title "Аудит CLI: тестовая дельта"` → `change_id: change:audit-cli-testovaya-delta`, `applied: false`, `next_actions: []`.
2. `todoc change show --root <R> change:audit-cli-testovaya-delta` → exit 6, `change.not_found`.
3. `todoc change validate --root <R> change:audit-cli-testovaya-delta` → exit 3, `change.not_found`.
4. `todoc change list --root <R>` → записи с этим id нет.
5. `find <R>/changes -name "*audit-cli*"` → пусто: записи на диске нет.

## Ожидаемое поведение

Либо превью сохраняет черновик записи (тогда id резолвится), либо в
`next_actions` превью приходит готовый argv с `--apply`
(`todoc change open --title … --apply`), а `guidance` объясняет, что
`change_id` из превью до применения не существует.

## Фактическое поведение

Агент, получив `change_id`, первым делом проверяет его `change show` —
получает `not_found` и ищет несуществующую запись (в этом аудите — 4 лишних
вызова, прежде чем стало ясно, что запись материализуется только с `--apply`).

## Доказательства

```
$ tools/todoc change open --root /tmp/todoc-audit/demo-copy --title "Аудит CLI: тестовая дельта" | python3 -c "import json,sys; d=json.load(sys.stdin); r=d['data']['result']; print(r['change_id'], r['applied'], d['next_actions'], d['guidance'])"
change:audit-cli-testovaya-delta False [] {'profile': 'ru', 'mode': 'compact', 'items': []}
$ tools/todoc change show --root /tmp/todoc-audit/demo-copy change:audit-cli-testovaya-delta >/dev/null; echo exit=$?
6
$ tools/todoc change validate --root /tmp/todoc-audit/demo-copy change:audit-cli-testovaya-delta 2>/dev/null | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['diagnostics'][0]['code'])"
change.not_found
```

Код: `change open` возвращает план без записи (превью по умолчанию —
review-first, [[design-q-review-first-cost]]); резолв id идёт по папке `changes/<slug>/`
(`change_dir`), которой до `--apply` нет.

## Воздействие

Агент: 4 повторных вызова + поиск по датасету на каждое превью `change open`,
пока не поймёт паттерн; человек — путаница «id выдан, но не находится».
Обходной путь: сразу звать с `--apply`, минуя превью, что подрывает
review-first, или игнорировать выданный id. Цена эпизода ~1-2 тыс. токенов.

## Предложение по исправлению

В превью `change open` добавлять `next_actions` c argv
`["todoc","change","open","--title",<title>,"--apply"]` и/или пункт
guidance по коду ситуации (P15: подсказки хранятся в i18n-каталоге и
покрываются контрактными тестами — `src/todoc/typing_system/prompts.py`).
Альтернатива: в ответе превью поле `change_id` помечать как
`pending_apply: true`.

## Заметки

Связанные: [[bug-change-open-note-unknown]] (`change open` создавал файлы с несуществующим doc_type),
[[bug-change-id-grammar]] (грамматика change_id), [[bug-incomplete-command-call-returns-descriptor]] (другой случай «успешного» ответа
без исполнения). Замечено при аудите, где полный жизненный цикл
open → show → validate → verify → apply → revert → archive на копии датасета
пройден успешно после `--apply`.
- 2026-12-18 — закрыт автоматически: проба `tools/bug_acceptance.py` (bug-change-open-preview-id-unresolvable) → `fixed` (preview pending=True apply_actions=1 apply exit=0 applied=True); перенесён в `bugs/archive/` (`--close-fixed --apply`).
