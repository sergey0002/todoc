---
id: doc:projects/todoc/bugs/bug-125-parallel-branches-collide-bug-numbers.md
title: "BUG-125: баг-репорты плохо сливаются при параллельной работе — ветки выдают одинаковые BUG-NNN, git сливает их молча, дубликаты по сути не склеиваются"
doc_type: bug_report
lang: ru
created: 2026-12-07
updated: 2026-12-07
bug_id: "BUG-125"
status: "open"
severity: "major"
agent_impact: ["friction", "token_overrun"]
component: "bugs"
found: "2026-12-07"
tags: ["bugs", "bug-report", "merge", "numbering", "parallel-work", "dedupe"]
---

# BUG-125: баг-репорты плохо сливаются при параллельной работе — ветки выдают одинаковые BUG-NNN, git сливает их молча, дубликаты по сути не склеиваются

| Поле | Значение |
|---|---|
| Bug ID | BUG-125 |
| Компонент | bugs / процесс (тип `bug_report`, `tools/bug_acceptance.py`, `validate`) |
| Обнаружено | 2026-12-07 — слияние ветки `arena/cb2cea85-todoc` с `master` (PR #180–182 ветки `arena/0e350d10-todoc`) |
| Окружение | todoc 0.1.0, Python 3.11, git 2.x |

## Сводка

Номер `BUG-NNN` — это «следующий после максимального в рабочей копии». Две ветки,
работающие параллельно, независимо выдали одни и те же номера: в `master` пришли
BUG-086…102 (аудит CLI), а в ветке SDD-плана уже были свои BUG-086…107 о других
дефектах. Git не видит конфликта — у файлов разные слаги, поэтому оба
`bug-093-*.md` спокойно лежат рядом, а `validate` молчит о двух репортах с одинаковым
`bug_id`. Кроме того, один и тот же дефект, найденный в двух ветках, остаётся двумя
репортами с разными номерами (BUG-090 в `master` и BUG-107 в ветке — один и тот же
разнобой CAS-токена), и склеить их нечем, кроме ручной правки.

## Шаги воспроизведения

1. Ветка A и ветка B отходят от `master`, где последний баг — BUG-085.
2. В каждой ветке завести баг: `todoc docs new --root demo --project todoc --doc-type
   bug_report --title "BUG-086: …" --attributes-file attrs.json` с `"bug_id": "BUG-086"`
   (номер агент берёт как max+1 из `docs list --type bug_report`).
3. Слить A в `master`, затем `git merge origin/master` в B.
4. `todoc validate --root demo --all` → 0 диагностик; в `bugs/` два файла `bug-086-*.md`
   с одинаковым `bug_id`. Конфликта git нет (если только слаги случайно не совпали).

Фактически воспроизведено на этом слиянии: 17 пар номеров (086–102) и отдельный
конфликт `UA` по каждому файлу только потому, что параллельно сменилась раскладка
`demo/bugs/` → `demo/projects/todoc/bugs/` (rename detection сработал на папку).

## Ожидаемое поведение

- Номер бага однозначен во всём репозитории после любого слияния; два репорта
  с одним `bug_id` — ошибка, которую видит `validate` и CI, а не человек при чтении HOME.
- Один дефект — один открытый репорт: инструмент подсказывает вероятные дубликаты и
  умеет склеить их (статус `duplicate` + ссылка на канонический, перенос доказательств),
  как требует шаблон типа (`status: … | duplicate`) и правило «репорт не удаляется».

## Фактическое поведение

- Номера сталкиваются; разведение — ручная перенумерация с правкой `bug_id`, `title`,
  имени файла, ссылок в HOME/планах/других репортах, реестра проб `bug_acceptance.py`
  и записей, синхронизированных из документов.
- `validate` не проверяет уникальность `bug_id`; `bug_acceptance.py --gate` проверяет
  только уникальность путей в реестре.
- Поля `duplicate_of` нет; склейка (как BUG-035 → BUG-027 раньше и BUG-107 → BUG-112
  сейчас) делается правкой заголовка «DUPLICATE of …» и текста.

## Доказательства

Слияние `origin/master` (`29c74fe`) в ветку (база `1a2d5bc`), `git status`:

```
UA demo/projects/todoc/bugs/bug-086-nepolnyy-vyzov-komandy-…-usage-oshibki.md
…
UA demo/projects/todoc/bugs/bug-102-stale-v-result-otdaet-tolko-svodku-…-konverta.md
```

рядом с `bug-086-…`…`bug-107-…` ветки (другие дефекты). Разведение 2026-12-07:
номера `master` 086–102 → BUG-108–124 (см. таблицу в «Заметках»), BUG-107 склеен с
BUG-112 как дубликат.

## Воздействие

`major`: при параллельной работе агентов (обычный режим: несколько веток `arena/*`
одновременно) ссылки «BUG-093» становятся двусмысленными, пробы приёмки привязываются
к чужому репорту, счётчики в HOME/README врут. Цена этого слияния — ≈40 вызовов
(диффы, переименование 17 файлов, правка реестра проб, HOME, ссылок, повторный прогон
гейтов) против нуля при уникальных идентификаторах. Дубликаты по сути сейчас ловятся
только чтением глазами: 1 пара из 17 нашлась случайно.

## Предложение по исправлению

**1. Номера, которые не сталкиваются (выбрать один вариант, рекомендуется А).**

- **А. Идентификатор без глобального счётчика + короткий номер при слиянии.** В ветке
  баг получает `bug_id` вида `BUG-20261207-a3f9` (дата + 4 символа хэша от
  title+ветки/ULID) — уникален без координации. Короткий `BUG-NNN` выдаётся один раз,
  при попадании в `master`: шаг CI / `todoc bugs renumber --apply` присваивает
  следующий свободный номер, переименовывает файл, сохраняет старый id в
  `aliases: [BUG-20261207-a3f9]` и переписывает ссылки (по образцу `docs move`). Старые
  ссылки резолвятся через `aliases`.
- **Б. Диапазоны на ветку.** `todoc bugs next-id` резервирует номер в файле-реестре
  `bugs/.ids` (одна строка `BUG-NNN <branch> <date>`); параллельные резервы дают
  конфликт git на одной строке, а не тихое дублирование. Дёшево, но конфликт всё
  равно разруливает человек.
- **В. Префикс ветки/сессии** (`BUG-cb2c-001`). Просто, но номера длинные и не
  упорядочены.

**2. Обнаружение столкновений (нужно при любом варианте).**

- Проверка `validate`: `bug_report.bug_id.duplicate` (error) — два документа с одним
  `bug_id`, и `bug_report.bug_id.filename_mismatch` (warning) — номер в имени файла,
  `title` и `bug_id` расходятся. Проба `probe_bug_125` уже ждёт первую.
- `bug_acceptance.py --gate`: падать на повторяющемся `bug_id` в реестре и на
  репорте, чей `bug_id` не совпадает с ключом пробы.
- Опционально `merge=union` в `.gitattributes` не нужен: столкновение ловится
  проверкой, а не git.

**3. Склейка дублей по сути.**

- Поле `duplicate_of: BUG-NNN` в схеме `bug_report` (обязательно при
  `status: duplicate`, ссылка проверяется `validate`) и обратное ребро `duplicates`
  в графе записей.
- `todoc bugs dedupe --project P` — кандидаты в дубли по «отпечатку»: нормализованная
  команда из «Шагов» (`todoc <группа> <команда>` + флаги без значений) + коды
  диагностик из «Доказательств» + `component`, плюс близость заголовков (токены после
  стоп-слов). Выдаёт пары с оценкой, ничего не пишет.
- `todoc bugs merge --keep BUG-A --duplicate BUG-B` (review-first, `--apply --if-hash`):
  у B ставит `status: duplicate`, `duplicate_of`, префикс «DUPLICATE of» в заголовок,
  в A дописывает в «Заметки» ссылку и перенесённые доказательства/шаги, переводит
  ссылки HOME на A; пробу B заменяет на `DUPLICATE`. Канонический — более ранний по
  `found`, при равенстве — уже бывший в `master`.
- Тот же `dedupe` запускать в CI после слияния как предупреждение.

## Заметки

Перенумерация на слиянии 2026-12-07 (номера `master` → новые, номера ветки сохранены):

| `master` | новый | `master` | новый |
|---|---|---|---|
| BUG-086 | [BUG-108](bug-108-incomplete-command-call-returns-descriptor.md) | BUG-095 | [BUG-117](bug-117-saved-plan-pinned-to-argv-root.md) |
| BUG-087 | [BUG-109](bug-109-blame-silent-empty-for-missing-path.md) | BUG-096 | [BUG-118](bug-118-validate-diagnostics-in-envelope-only.md) |
| BUG-088 | [BUG-110](bug-110-change-open-preview-id-unresolvable.md) | BUG-097 | [BUG-119](bug-119-records-query-as-of-truth-time-only.md) |
| BUG-089 | [BUG-111](bug-111-docs-read-section-inline-code-headings.md) | BUG-098 | [BUG-120](bug-120-sdk-idempotent-replay-missing-generation-id.md) |
| BUG-090 | [BUG-112](bug-112-cas-token-differs-docs-status-tags-set.md) | BUG-099 | [BUG-121](bug-121-docs-tree-view-fallback-info-only.md) |
| BUG-091 | [BUG-113](archive/bug-113-change-open-archive-schema-violating-files.md) | BUG-100 | [BUG-122](bug-122-revert-range-conflict-reports-applied.md) |
| BUG-092 | [BUG-114](bug-114-change-revert-empty-change-revision-unknown.md) | BUG-101 | [BUG-123](bug-123-types-list-default-limit-truncates.md) |
| BUG-093 | [BUG-115](bug-115-sync-outside-git-empty-before-revert-impossible.md) | BUG-102 | [BUG-124](bug-124-stale-result-summary-only.md) |
| BUG-094 | [BUG-116](bug-116-plan-apply-saved-preview-no-apply-flag.md) | | |

Почему перенумерованы номера `master`, а не ветки: на номера ветки 086–107 уже
ссылаются пробы, тесты, план [документации кода](../plan/code-documentation-sdd.md),
коммиты и сгенерированные записи; у репортов `master` ссылок — только HOME и два
соседних репорта. Склеены как дубли: BUG-107 → [BUG-112](bug-112-cas-token-differs-docs-status-tags-set.md).
Транслитерированные слаги `master` заменены короткими английскими (как у остальных
репортов). Прочие пары 086–102 по содержанию разные (проверено по сводкам).
