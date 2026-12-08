---
id: "doc:projects/core/harness/skills/process/bmad/bmad-slice-roadmap/SKILL.md"
title: "Скил: нарезка волн и дорожная карта (BMAD slice roadmap)"
doc_type: agent_skill
lang: ru
created: 2026-12-02
updated: 2026-12-07
name: "bmad-slice-roadmap"
description: "Use when open ideas (usually after bmad-architecture-spine on the Full Portfolio route) must be cut into ordered waves, or an existing roadmap needs re-slicing after ideas were added or dropped. Groups ideas by the Collisions and Shared Setup rules, embeds into existing master and AFTER plans instead of duplicating them, and writes plan/roadmap-<slug>.md (doc_type roadmap) where every wave follows the two-layer card: a plain-language title, four theses for a busy person, then a technical passport. Self-check: todoc plan portfolio with no orphan ideas and a clean wave_cards_lint. Not for detailing one wave (bmad-wave-plan)."
tags: ["skill", "agent-skill", "bmad", "roadmap", "waves"]
---

# Скил: нарезка волн и дорожная карта (BMAD slice roadmap)

Нарезка превращает набор открытых идей в очередь волн. Каждая волна — один
результат, который человек увидит работающим сам по себе. Итог — документ
`plan/roadmap-<slug>.md` (`doc_type: roadmap`). Подробный план пишется только
для ближайшей волны, остальные остаются «тонкими» до своей очереди.

Источник: `slice.md`, `validate-checks.md` и `replan.md` агента `bmad-agent-po`
из [BMAD-METHOD](https://github.com/bmad-code-org/BMAD-METHOD) (MIT), правило «100 % покрытия, 0 сирот» —
`gsd-roadmapper.md` из [get-shit-done](https://github.com/gsd-build/get-shit-done)
(MIT); адаптировано к todoc.

## When to Use

- Использовать для: маршрута `Full Portfolio` из `todoc-plan` — после
  `bmad-architecture-spine`, когда пять и больше идей нужно выстроить в очередь.
- Использовать для: перенарезки существующей дорожной карты — идея добавилась,
  отпала или волна оказалась слишком большой.
- Не использовать для: подробного плана одной волны (`bmad-wave-plan`), одной
  идеи (`todoc-plan`), выбора архитектурных решений (`bmad-architecture-spine`).

## Procedure

**Вход (Low Freedom — делать буквально):**

1. Портфель: `todoc plan portfolio --root KB --phase open` — открытые идеи и
   планы, `coverage.orphan_ideas`, `coverage.duplicate_assignments`,
   `file_collisions`, `ready_waves`. Отложенные планы — тем же вызовом с
   `--phase deferred`.
2. Хребет: `todoc docs read --root KB --id doc:architecture/architecture-spine.md --budget 8000`
   — решения `AD-n` и швы. Хребта нет, а развилки есть — вернуться к
   `bmad-architecture-spine` или вынести общее решение задачей в первую волну,
   которую остальные ждут.
3. Существующие большие планы, в которые надо встраиваться, а не дублировать:
   `todoc docs search --root KB --query "<тема>" --doc-type 'plan|after_plan|roadmap'`
   и планы репозитория вне датасета (`rg -l "<тема>" docs/plan/`). Их реальное
   состояние сверять по живому коду и тестам (`rg -n "<символ>" src/ tests/`),
   а не только по полю `status`.
4. Код: для каждой идеи найти, какие модули и файлы она тронет
   (`rg -n "<имя>" src/`) — это сырьё для матрицы коллизий.

**Нарезка (High Freedom — группировка на вашем выборе):**

5. Сгруппировать идеи в волны по правилам нарезки — полный список с проверками:
   `todoc docs read --root KB --id doc:projects/core/harness/skills/process/bmad/bmad-slice-roadmap/references/slicing-rules.md --budget 8000`.
   Коротко: одна волна — один видимый результат; волны без зависимости не
   делят код, настройки и подготовку (`Collisions`); общую подготовку делает
   самая ранняя волна, остальные её ждут (`Shared Setup`); у каждой открытой
   идеи ровно одно место — волна, существующий план или раздел «Отложено» с
   причиной.
6. Зависимость — только настоящая предпосылка («без волны 1 нечего
   выгружать»), а не пересказ порядка. Циклов нет.

**Документ (Medium Freedom — каркас и карточка фиксированы, слова ваши):**

7. Новая карта: `todoc docs new --root KB --doc-type roadmap --title "<Инициатива простыми словами>" --path plan/roadmap-<slug>.md --preview`,
   затем `--apply`. Шаблон уже содержит все шесть разделов и каноническую
   карточку волны. Прямой правкой вписать во front matter `status: active` и
   `covers: [...]` (идеи тонких волн), не трогая `created`/`updated`, затем
   `todoc sync --root KB --apply plan/roadmap-<slug>.md`.
8. Каждую волну оформить **строго по карточке** (заголовок `### Волна <N>: …`
   от результата, 5–12 слов; четыре тезиса для занятого человека; ниже
   технический паспорт). В тезисах нельзя: имена файлов `.py`, `doc:`,
   `sha256:`, коды багов, имена функций. Карточку копировать из шаблона типа
   или из образца, а не писать по памяти.
9. Раздел «Матрица коллизий и швов»: строка на каждый общий контур — какие
   волны его трогают и какой шов закладывает первая из них.
10. Раздел «Отложено и вне скоупа»: всё, что не попало в волны, с причиной;
    тихое урезание запрещено. Идею, уже покрытую существующим планом, назвать
    здесь же со ссылкой на этот план.
11. Раздел «Прогресс волн»: датированная строка на каждое решение нарезки,
    включая отклонённые варианты.
12. Перенарезка: закрытые волны и план идущей волны не переписывать;
    меняются только не начатые волны, причина — строкой в «Прогресс волн».

**Самопроверка (Low Freedom):**

13. `todoc validate --root KB --all` — 0 диагностик.
14. `todoc plan portfolio --root KB --doc-type 'plan|idea|after_plan|roadmap'`:
    `coverage.orphan_ideas` — пусто (кроме идей, перечисленных в «Отложено»),
    `coverage.duplicate_assignments` — пусто, у карточек новой карты в
    `wave_cards_lint` пустые `missing` и `jargon`.
15. Итог пользователю: резюме карты, список волн одной строкой каждая,
    что отложено, и следующий шаг — `bmad-wave-plan` для первой волны без
    незакрытых зависимостей (`ready_waves` видит только уже написанные планы
    волн, тонкие волны карты в него не попадают).

Заполненный образец карты для сверки формата:
`todoc docs read --root KB --id doc:projects/core/harness/skills/process/bmad/bmad-slice-roadmap/references/worked-example.md --budget 8000`
(или `todoc skills read --root KB --path process/bmad/bmad-slice-roadmap --mode guided`).

## Example

```markdown
### Волна 1: Агент сразу видит, какие документы давно не обновлялись

- **Суть простыми словами:** в начале работы агент получает короткий список документов, которые давно никто не правил.
- **Зачем делаем сейчас:** агент тратит время на устаревшие тексты; общий расчёт давности нужен и следующим волнам.
- **Что получим на выходе:**
  - одна команда показывает давно не обновлённые документы;
  - список помещается в ответ без обрезки.
- **Чего в этой волне ТОЧНО НЕ делаем:** выгрузку списка в файл — это волна 3; формат ответа сразу делаем пригодным для неё.
```

## Pitfalls

- Не резать волны по этапам работы («тесты», «миграция», «документация») —
  только по видимым результатам.
- Не плодить план-конкурент к существующему мастер- или AFTER-плану —
  встраиваться в него.
- Не держать одну идею и в карте, и в плане волны одновременно: пока волна
  тонкая, идею держит `covers` карты; когда `bmad-wave-plan` пишет план волны,
  идея переходит в `covers` плана и убирается из карты — иначе
  `duplicate_assignments`.
- Не писать подробные задачи для дальних волн — они тонкие до своей очереди.
- Не выкидывать идеи молча — только в «Отложено» с причиной.
- Не менять статусы идей без явной фразы пользователя.

## Verification

- `todoc docs read --root KB --id doc:plan/roadmap-<slug>.md --fields headings` —
  шесть разделов шаблона, по `### Волна <N>: …` на волну.
- `todoc plan portfolio --root KB --doc-type 'plan|idea|after_plan|roadmap'` —
  нет сирот и двойных назначений, `wave_cards_lint` чист для новой карты.
- `todoc validate --root KB --all` — 0 диагностик.
