---
id: "doc:projects/core/harness/skills/process/bmad/bmad-wave-plan/SKILL.md"
title: "Скил: план волны (BMAD wave plan)"
doc_type: agent_skill
lang: ru
created: 2026-12-02
updated: 2026-12-07
name: "bmad-wave-plan"
description: "Use when one wave must get a detailed implementation plan: the next ready wave of a roadmap, or two to four clear related ideas on the Standard route of todoc-plan. Writes plan/wave-NN-<slug>.md (doc_type plan) with a plain-language title and a four-thesis summary for a busy person right under it, a multi-source coverage audit, Forward Seams, ADDED / MODIFIED / REMOVED deltas for living docs, and tasks free in decomposition but never silently cut in scope; runs a PASS / CONCERNS / FAIL readiness gate and binds ideas with todoc plan bind. Not for cutting many ideas into waves (bmad-slice-roadmap) or a single simple idea (todoc-plan)."
tags: ["skill", "agent-skill", "bmad", "plan", "waves"]
---

# Скил: план волны (BMAD wave plan)

План волны — самодостаточный документ, по которому исполнитель (в том числе
быстрая модель через `todoc-execute`) строит волну, не придумывая решений,
которых нигде нет. Итог — `plan/wave-NN-<slug>.md` (`doc_type: plan`).

Источник: `bmad-spec`, `bmad-create-epics-and-stories` и `readiness-gate.md`
из [BMAD-METHOD](https://github.com/bmad-code-org/BMAD-METHOD) v6.12.4 (MIT), запрет урезания скоупа и аудит покрытия
источников — `gsd-planner.md` из [get-shit-done](https://github.com/gsd-build/get-shit-done)
(MIT), дельты живых документов — [OpenSpec](https://github.com/Fission-AI/OpenSpec) (MIT);
адаптировано к todoc.

## When to Use

- Использовать для: ближайшей волны дорожной карты (`bmad-slice-roadmap`),
  когда её зависимости закрыты.
- Использовать для: маршрута `Standard` из `todoc-plan` — две–четыре понятные
  связанные идеи без архитектурных развилок; тогда отдельные хребет и карта не
  нужны, план волны один.
- Не использовать для: одной простой идеи (`todoc-plan`), нарезки многих идей
  на волны (`bmad-slice-roadmap`), исполнения готового плана (`todoc-execute`).

## Procedure

**Вход (Low Freedom — делать буквально):**

1. Источники волны собрать полностью:
   - карточка волны в карте: `todoc docs read --root KB --id doc:plan/roadmap-<slug>.md --section "3. Волны реализации" --budget 8000`
     (на маршруте `Standard` карты нет — источник только идеи);
   - каждая идея: `todoc docs read --root KB --id <id> --budget 6000`;
   - хребет, если есть: решения `AD-n`, в `Binds` которых эта волна или «все»;
   - исследования по теме (`todoc docs search --root KB --query "<тема>" --doc-type 'research_report|research_note'`);
   - решения пользователя, уже записанные в идеях и картах.
2. Готовность к старту: `todoc plan portfolio --root KB --doc-type 'plan|idea|after_plan|roadmap'` —
   волны из «Зависит от волн» закрыты; `file_collisions` с другими открытыми
   планами нет (или есть зависимость).
3. Код, который волна тронет: `rg -n "<имя>" src/ tests/` — точные пути для
   файловой карты.

**Декомпозиция (High Freedom — разбиение на задачи на вашем выборе):**

4. Разбить волну на задачи так, как удобнее строить и проверять: размер и
   порядок задач — ваше решение. Каждая задача самодостаточна: файлы,
   интерфейсы, шаги с командой проверки и ожидаемым результатом.
5. **Запрет тихого урезания скоупа.** В задачах нельзя: «v1», «упрощённая
   версия», «пока захардкодим», «заглушка», «подключим позже», «в будущем»,
   «минимальная реализация». Решение из источника реализуется целиком.
   Разделить или отложить можно только по трём причинам: задача не влезает в
   половину контекста исполнителя; нет нужных сведений ни в одном источнике;
   конфликт зависимостей. Тогда — предложить пользователю разделение волны
   (`wave-NNa`/`wave-NNb`), а не резать молча.

**Документ (Medium Freedom — каркас фиксирован, слова ваши):**

6. `todoc docs new --root KB --doc-type plan --title "Волна <N>: <результат понятными словами>" --path plan/wave-NN-<slug>.md --preview`,
   затем `--apply`. Заголовок H1 получится `# Волна <N>: … — план реализации`.
7. **Сразу под H1** — блок резюме, тезисы те же, что в карточке волны карты
   (на маршруте `Standard` — написать заново по тому же стандарту):

   ```markdown
   > **Резюме волны для занятого человека (без погружения в контекст):**
   > - **Суть простыми словами:** …
   > - **Зачем делаем сейчас:** …
   > - **Что получим на выходе:** …
   > - **Чего в этой волне ТОЧНО НЕ делаем:** …
   ```

   В тезисах нельзя имён файлов `.py`, `doc:`, `sha256:`, кодов багов и имён функций.
8. Front matter (прямая правка, не трогая `created`/`updated`): `status: active`,
   `wave: <N>`, `roadmap: doc:plan/roadmap-<slug>.md` (если есть карта),
   `depends_on_waves: [<M>]` (номера волн той же карты или id планов).
   Затем `todoc sync --root KB --apply plan/wave-NN-<slug>.md`.
9. Восемь разделов шаблона заполнить, добавив подразделы:
   - в «1. Критерии успеха» — `### Аудит покрытия источников`: таблица
     `| Источник | Пункт | Где покрыт | Статус |`; источники — карточка волны,
     идеи, `AD-n` хребта, исследования, решения пользователя; статус
     `покрыт` (номер задачи) или `отложен` (только с подтверждением
     пользователя и ссылкой на волну-владельца);
   - в «4. Архитектура и файловая карта» — `### Швы прямой совместимости (Forward Seams)`
     (что закладываем под следующие волны) и `### Дельты живых документов`
     (`| Документ | ADDED / MODIFIED / REMOVED | Что меняется |` — какие
     `docs/state/*`, `architecture/*`, справочники CLI поменяются);
   - в «5. Задачи» — строки `- Create:/Modify:/Test:` с точными путями: по ним
     `plan portfolio` ищет коллизии файлов.
10. Ворота готовности: пройти чек-лист
    `todoc docs read --root KB --id doc:projects/core/harness/skills/process/bmad/bmad-wave-plan/references/readiness-gate.md --budget 8000`
    и вынести вердикт `PASS / CONCERNS / FAIL` (что делать при каждом — там же).
11. После `PASS` (или `CONCERNS`, принятых пользователем) привязать идеи:
    `todoc plan bind --root KB --plan doc:plan/wave-NN-<slug>.md --idea <id> [--idea <id> ...] --section "Предложение" --preview`,
    затем `--apply --if-hash <plan_hash>`. Статус идей (`--set-status planned`)
    — только по явной фразе пользователя. Если идеи держал `covers` карты —
    убрать их оттуда прямой правкой + `todoc sync`, а в паспорте волны карты
    записать ссылку на план вместо «тонкая волна».
12. Самопроверка: `todoc validate --root KB --all` — 0; `todoc plan portfolio --root KB --doc-type 'plan|idea|after_plan|roadmap'` —
    у плана `wave_cards_lint` без `missing` и `jargon`, нет `duplicate_assignments`
    и `file_collisions`. Итог пользователю: резюме волны, вердикт ворот, число
    задач, что отложено и почему.

Заполненный образец плана волны для сверки формата:
`todoc docs read --root KB --id doc:projects/core/harness/skills/process/bmad/bmad-wave-plan/references/worked-example.md --budget 8000`
(или `todoc skills read --root KB --path process/bmad/bmad-wave-plan --mode guided`).

### Каноническая карточка волны

Карточка из дорожной карты (стандарт плана bmad, §4.3) — дословно; её четыре
тезиса переносятся в резюме плана:

```markdown
### Волна <N>: <Понятное название результата без техжаргона>

- **Суть простыми словами:** <1–2 предложения без внутренних ID и имён .py-файлов: что делаем в этом этапе>.
- **Зачем делаем сейчас:** <какую проблему снимаем и какие следующие волны это разблокирует>.
- **Что получим на выходе:**
  - <наблюдаемый результат 1 простыми словами>;
  - <наблюдаемый результат 2 простыми словами>.
- **Чего в этой волне ТОЧНО НЕ делаем:** <что сознательно оставлено на следующие волны и какой задел под это оставляем сейчас>.

**Технический паспорт волны (для агента и CLI):**
- Статус волны: `planned | active | done` (план: `[[wave-0N-slug]]` или `тонкая волна — детальный план создаётся перед стартом`)
- Покрываемые идеи: `[[idea-a]]`, `[[idea-b]]`
- Зависит от волн: `нет` (или `Волна <M>`)
- Затрагиваемые контуры кода: `src/todoc/...`
- Швы прямой совместимости под будущие волны: <какой интерфейс/колонку/параметр закладываем сразу, чтобы не переписывать в Волне N+1>
```

## Example

```markdown
# Волна 1: Агент сразу видит, какие документы давно не обновлялись — план реализации

> **Резюме волны для занятого человека (без погружения в контекст):**
> - **Суть простыми словами:** в начале работы агент получает короткий список документов, которые давно никто не правил.
> - **Зачем делаем сейчас:** агент тратит время на устаревшие тексты; общий расчёт давности нужен следующим волнам.
> - **Что получим на выходе:** одна команда со списком; порог в днях; список помещается в ответ без обрезки.
> - **Чего в этой волне ТОЧНО НЕ делаем:** напоминания о задачах и выгрузку в файл — это волны 2 и 3.
```

## Pitfalls

- Не урезать скоуп молча и не писать «v1», «заглушка», «потом подключим».
- Не придумывать решения, которых нет в источниках, — вопрос пользователю или
  `bmad-forge-idea` / `bmad-architecture-spine`.
- Не держать идею одновременно в `covers` карты и плана волны.
- Не переводить идеи в `planned` без явной фразы пользователя.
- Не писать в резюме имена файлов, `doc:`, хэши и коды багов.

## Verification

- `todoc docs read --root KB --id doc:plan/wave-NN-<slug>.md --fields headings` —
  H1 `Волна <N>: …`, восемь разделов шаблона и три подраздела (аудит, швы, дельты).
- `todoc plan portfolio --root KB --doc-type 'plan|idea|after_plan|roadmap'` —
  карточка плана чиста, двойных назначений и коллизий файлов нет.
- `todoc validate --root KB --all` — 0 диагностик.
