---
id: "doc:projects/core/harness/skills/process/bmad/bmad-adversarial-review/SKILL.md"
title: "Скил: стресс-ревью плана в четыре линзы (BMAD adversarial review)"
doc_type: agent_skill
lang: ru
created: 2026-12-02
updated: 2026-12-07
name: "bmad-adversarial-review"
description: "Use when the user asks to review or stress-test a wave plan, a roadmap or an architecture spine before execution («сделай ревью плана», «проверь план на прочность»). Runs four lenses separately — Adversarial, Edge-Case Hunter, Verification-Gap, Cross-Wave Wiring & Future-Rework — plus a mandatory 20-second readability check of every wave title and four-thesis summary for a busy person, then triages findings into BLOCKER / WARNING / NOTE with location, problem, fix and consequence. Never invoke uninvited, and not for reviewing code diffs of a finished wave (bmad-wave-retro) or acting on earlier review feedback."
tags: ["skill", "agent-skill", "bmad", "review", "waves"]
---

# Скил: стресс-ревью плана в четыре линзы (BMAD adversarial review)

Ревью ищет, где план волны, дорожная карта или хребет сломаются при
исполнении или заставят переделывать следующие волны. Сообщать только
реальное: не раздувать список ради вида тщательности и не хвалить.

Источник: `bmad-review` и линзы `lens-adversarial.md`, `lens-edge-case-hunter.md`,
`lens-verification-gap.md` из [BMAD-METHOD](https://github.com/bmad-code-org/BMAD-METHOD) (MIT); четвёртая линза и
проверка читаемости — по плану bmad todoc; адаптировано к todoc.

## When to Use

- Использовать для: явной просьбы пользователя «сделай ревью / стресс-тест»
  плана волны (`plan/<slug>.md` с атрибутом `wave`), дорожной карты (`plan/roadmap-*.md`) или
  хребта (`architecture/architecture-spine.md`) до начала исполнения.
- Использовать для: вызова из другого скила, который прямо просит ревью
  (например, после вердикта `CONCERNS` ворот `bmad-wave-plan`).
- Не использовать для: ревью без просьбы (в том числе своих только что
  сделанных правок), ревью кода закрытой волны (`bmad-wave-retro`),
  исполнения замечаний прошлого ревью — это правка, а не ревью.

## Procedure

**Подготовка (Low Freedom):**

1. Прочитать объект ревью целиком:
   `todoc docs read --root KB --id <id> --budget 12000` (при обрезке —
   дочитать по разделам `--section`).
2. Собрать контекст: дорожную карту и соседние волны
   (`todoc plan portfolio --root KB --doc-type 'plan|idea|after_plan|roadmap'`),
   хребет, идеи из `covers`, `AGENTS.md` и конституцию. Утверждения автора
   плана («тест уже есть», «команда уже умеет») — отдельно: это показания,
   а не доказательства.
3. Механическая проверка карточек: `wave_cards_lint` в том же ответе
   `plan portfolio` — запомнить находки `missing` и `jargon` объекта.

**Линзы (High Freedom — глубина поиска на вашем выборе):**

4. Прогнать четыре линзы **по отдельности**, не смешивая позиции; если
   платформа умеет параллельных субагентов — по субагенту на линзу (скил
   `process/superpowers/dispatching-parallel-agents`). Метод и вопросы каждой линзы:
   `todoc docs read --root KB --id doc:projects/core/harness/skills/process/bmad/bmad-adversarial-review/references/lenses.md --budget 10000`.
   - **Adversarial** — чего не хватает и что неверно; набрать не меньше
     десяти кандидатов, пустой список — повод перепроверить.
   - **Edge-Case Hunter** — механический обход путей и границ: пустые
     датасеты, отсутствующие поля, старые форматы, мультипроект, ошибки
     записи; показания автора читаются только после обхода.
   - **Verification-Gap** — где поведение может сломаться, а ни одна
     проверка плана не упадёт; находка — только с названной регрессией.
   - **Cross-Wave Wiring & Future-Rework** — стыки с соседними волнами и
     хребтом: не придётся ли следующей волне переписывать сделанное.
5. **Проверка читаемости (обязательна).** Для каждого заголовка волны и её
   четырёх тезисов: поймёт ли занятой человек без знания кода и истории чата
   за 20 секунд, что появится в продукте, зачем сейчас, что получим и чего не
   делаем? Читать «с холодного старта», как посторонний.

**Сортировка и вывод (Medium Freedom — формат фиксирован):**

6. Склеить дубликаты между линзами, отбросить то, что не подтвердилось при
   проверке по файлам и коду (`rg`, `todoc docs read`).
7. Каждой находке — серьёзность:
   - `BLOCKER` — план не исполним как записан, противоречит правилам или
     `AD-n`, тихо урезан скоуп, в тезисах волны техжаргон или внутренние ID
     (`.py`, `doc:`, `sha256:`, коды багов), пропущен тезис или заголовок не
     от результата;
   - `WARNING` — риск переделки или регрессии, тезис понятен лишь с
     контекстом, проверка слишком слабая;
   - `NOTE` — улучшение без риска.
8. Вывод пользователю — таблица находок
   `| # | Серьёзность | Линза | Где | Проблема | Исправление | Что будет, если не исправить |`,
   затем вердикт одной строкой: есть `BLOCKER` → план возвращается в
   `bmad-wave-plan` (или в `bmad-slice-roadmap` / `bmad-architecture-spine`,
   если корень там); только `WARNING`/`NOTE` → решает пользователь.
9. Записать итог ревью одной датированной строкой в раздел прогресса объекта
   («8. Прогресс и отклонения» плана или «5. Прогресс волн» карты): число
   находок по серьёзности и вердикт; прямая правка +
   `todoc sync --root KB --apply <путь>`. Полный отчёт отдельным документом
   (`doc_type: audit_report`) — только если пользователь просит сохранить.
10. Сам объект ревью не исправлять: исправления — отдельный шаг по решению
    пользователя.

## Example

| # | Серьёзность | Линза | Где | Проблема | Исправление | Что будет, если не исправить |
|---|---|---|---|---|---|---|
| 1 | BLOCKER | Читаемость | Резюме, «Суть простыми словами» | в тезисе имя модуля `staleness_age.py` | заменить на «расчёт давности документа» | руководитель не поймёт волну без кода; `wave_cards_lint` даёт `jargon` |
| 2 | WARNING | Cross-Wave | 4, швы | расчёт давности принимает только документы, а волне 2 нужны задачи | принимать дату и порог, а не документ | волна 2 перепишет функцию и её тесты |

Заполненный образец стресс-ревью для сверки формата:
`todoc docs read --root KB --id doc:projects/core/harness/skills/process/bmad/bmad-adversarial-review/references/worked-example.md --budget 8000`
(или `todoc skills read --root KB --path process/bmad/bmad-adversarial-review --mode guided`).

## Pitfalls

- Не запускать ревью без явной просьбы.
- Не раздувать список: находка без подтверждения в файлах или коде отбрасывается.
- Не смешивать линзы в один проход — каждая теряет свою позицию.
- Не верить показаниям автора плана без проверки по коду и тестам.
- Не исправлять объект ревью в том же шаге.

## Verification

- В ответе: таблица находок с серьёзностью и вердикт.
- Проверка читаемости выполнена для каждой карточки; находки `wave_cards_lint` вошли в таблицу как `BLOCKER`.
- В разделе прогресса объекта — датированная строка с итогом ревью; `todoc validate --root KB --all` — 0 диагностик.
