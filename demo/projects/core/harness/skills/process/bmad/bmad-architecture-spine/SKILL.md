---
id: "doc:projects/core/harness/skills/process/bmad/bmad-architecture-spine/SKILL.md"
title: "Скил: архитектурный хребет (BMAD architecture spine)"
doc_type: agent_skill
lang: ru
created: 2026-12-02
updated: 2026-12-07
name: "bmad-architecture-spine"
description: "Use when five or more open ideas, or cross-cutting forks (index or storage layout, front matter fields, type names, CLI flags and envelope keys, rules), must be planned together before slicing waves. Starts from todoc plan portfolio, hunts points where two waves built independently would decide incompatibly, and writes architecture/architecture-spine.md: a plain-language summary, AD-n decisions (Binds / Prevents / Rule), the authority order (rules > AD-n > roadmap > plan) and a Forward Seams table. Not for one to four clear ideas (todoc-plan, bmad-wave-plan) or a single trade-off (adr)."
tags: ["skill", "agent-skill", "bmad", "architecture", "spine"]
---

# Скил: архитектурный хребет (BMAD architecture spine)

Хребет — короткий договор о совместимости, под которым несколько волн строятся
независимо и не ломают друг друга. Он фиксирует только то, в чём две волны,
сделанные порознь, разойдутся несовместимо; всё остальное откладывается.
Результат — один документ `architecture/architecture-spine.md`
(`doc_type: architecture_doc`).

Источник: шаблон `template-arch-spine.md` и рубрика `rubric-architecture.md` из
[BMAD-METHOD](https://github.com/bmad-code-org/BMAD-METHOD) (MIT), иерархия авторитета — `analyze.md` из
[spec-kit](https://github.com/github/spec-kit) (MIT), швы прямой совместимости —
практика Evolutionary Architecture; адаптировано к todoc.

## When to Use

- Использовать для: маршрута `Full Portfolio` из `todoc-plan` — пять и больше
  открытых идей или сквозные развилки (формат индекса и хранилища, поля front
  matter, имена типов, флаги CLI и ключи конверта, правила харнеса).
- Использовать для: обновления существующего хребта, когда новая идея задевает
  уже принятое решение `AD-n`.
- Не использовать для: одной идеи (`todoc-plan`), двух–четырёх понятных идей
  без развилок (`bmad-wave-plan` сразу), одного выбора между вариантами
  (`doc_type: adr`), деталей одной волны — полей, таблиц, точных форматов
  ответа (это план волны).

## Procedure

**Вход (Low Freedom — делать буквально):**

1. Портфель: `todoc plan portfolio --root KB --phase open` — открытые идеи и
   планы, `coverage.orphan_ideas` (идеи без плана), `file_collisions`
   (планы, правящие один файл), `ready_waves`.
2. Есть ли хребет: `todoc docs search --root KB --query "архитектурный хребет AD" --doc-type architecture_doc`.
   Есть — читать `todoc docs read --root KB --id doc:architecture/architecture-spine.md --budget 8000`
   и обновлять его, а не заводить второй.
3. Верхние уровни авторитета прочитать до первого решения: `AGENTS.md`,
   конституция (`todoc docs read --root KB --id doc:constitution --budget 6000`),
   архитектурные документы и ADR
   (`todoc docs search --root KB --query "<тема>" --doc-type 'architecture_doc|adr'`).
   Живые соглашения кода — `rg -n "<имя>" src/`: в существующем проекте
   хребет ратифицирует то, что уже работает, а не спорит с ним.
4. Каждую открытую идею прочитать по разделу `Предложение`
   (`todoc docs read --root KB --id <id> --section "Предложение" --budget 3000`).

**Радар связности (High Freedom — поиск на вашем выборе):**

5. Для каждой пары идей спросить: «где две волны, сделанные порознь, примут
   несовместимые решения?» Типичные места в todoc: формат индекса и кэша,
   новые поля front matter, имена `doc_type`/`entity_type`, флаги и ключи
   ответа CLI, коды подсказок `guidance`, ключи стейта, раскладка папок
   датасета, порядок записи (preview → `--apply --if-hash`). Полный список
   вопросов — в чек-листе (ниже).
6. Решение попадает в хребет, только если прошло три фильтра: две волны
   **могут** разойтись несовместимо; ответ **неочевиден**; это **настоящий**
   выбор с ценой. Не прошло — в «Отложенные решения» с владельцем и
   триггером.

**Документ (Medium Freedom — каркас фиксирован, слова ваши):**

7. Новый хребет: `todoc docs new --root KB --doc-type architecture_doc --title "Архитектурный хребет: <инициатива>" --path architecture/architecture-spine.md --preview`,
   затем `--apply`. Заполнить по каркасу ниже прямой правкой и выполнить
   `todoc sync --root KB --apply architecture/architecture-spine.md`.
8. Сверху — **резюме для человека**: 3–5 строк простым языком, без имён
   файлов, `doc:`, хэшей и кодов багов: что объединяем, какие главные решения,
   что сознательно отложили.
9. Блоки `### AD-n — <решение>`: `Binds` (какие идеи или волны, либо `все`),
   `Prevents` (какое расхождение предотвращает), `Rule` (проверяемая фраза,
   по возможности с командой проверки), необязательный `Why` одной строкой,
   пометка `[ADOPTED]`, если решение уже живёт в коде. Номера стабильны:
   правка — на месте, отменённый номер не переиспользуется, новый — выше
   максимального.
10. Раздел «Иерархия авторитета»: правила (`AGENTS.md`, конституция, правила
    харнеса) > `AD-n` > роадмап > план. План, противоречащий уровню выше, —
    `BLOCKER`: правится план, а изменение хребта или правил выносится к
    пользователю явно.
11. Таблица «Швы прямой совместимости (Forward Seams)»: что оставляем сейчас
    под будущую идею `captured` и чего сознательно не строим (YAGNI).
12. Самопроверка по чек-листу:
    `todoc docs read --root KB --id doc:projects/core/harness/skills/process/bmad/bmad-architecture-spine/references/spine-checklist.md --budget 8000`.
    Главный тест — «две волны»: мысленно построить две волны, буквально
    соблюдающие все `AD-n`; если они всё равно несовместимы — решения не хватает.
13. Итог пользователю: резюме, число `AD-n` и швов, открытые вопросы и
    следующий шаг — `bmad-slice-roadmap` (нарезка волн).

### Каркас документа

```markdown
# Архитектурный хребет: <инициатива>

## Резюме
<3–5 строк для занятого человека>

## Контекст и унаследованные правила
<ссылки на конституцию, AGENTS.md, ADR; принятые соглашения кода>

## Радар связности
<сигналы, общие для нескольких идей, по строке>

## Решения
### AD-1 — <решение>
- **Binds:** <идеи/волны или «все»>
- **Prevents:** <какое расхождение>
- **Rule:** <проверяемое правило>
- **Why:** <одна строка, необязательно>

## Соглашения
| Тема | Соглашение |

## Иерархия авторитета
правила > AD-n > роадмап > план; противоречие уровню выше — BLOCKER.

## Швы прямой совместимости (Forward Seams)
| Шов | Под какую будущую идею | Что оставляем сейчас | Чего не строим |

## Отложенные решения
| Что | Кто решает (волна/план) | Когда вернуться |

## Открытые вопросы

## Связи
<идеи, планы, ADR — ссылками>
```

## Example

```markdown
### AD-3 — Новые поля front matter только в нижнем snake_case и через fm-правило типа
- **Binds:** все
- **Prevents:** волна A добавляет `waveId`, волна B — `wave_id`; индекс видит два поля
- **Rule:** поле объявлено в `type.json` типа; `todoc validate --root KB --all` = 0
- **Why:** имена типов и полей в todoc — snake_case [ADOPTED]
```

Заполненный образец хребта для сверки формата:
`todoc docs read --root KB --id doc:projects/core/harness/skills/process/bmad/bmad-architecture-spine/references/worked-example.md --budget 8000`
(или `todoc skills read --root KB --path process/bmad/bmad-architecture-spine --mode guided`).

## Pitfalls

- Не проектировать таблицы, поля и точные ответы CLI каждой волны — это план волны.
- Не плодить решения: малый портфель — это 2–4 `AD-n`, а не тридцать.
- Не переопределять конституцию и `AGENTS.md` — конфликт выносится к пользователю.
- Не перенумеровывать `AD-n` и не переиспользовать номера.
- Не писать в резюме имена файлов, `doc:`, хэши и коды багов.
- Хребет не меняет код и статусы идей; только документ.

## Verification

- `todoc docs read --root KB --id doc:architecture/architecture-spine.md --fields headings` —
  есть разделы каркаса, включая обязательный `Связи`.
- У каждого `AD-n` есть `Binds`, `Prevents`, `Rule`.
- `todoc validate --root KB --all` — 0 диагностик.
- Пользователю названы резюме, число решений и швов, следующий скил.
