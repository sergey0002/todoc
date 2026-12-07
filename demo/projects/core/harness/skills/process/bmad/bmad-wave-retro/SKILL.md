---
id: "doc:projects/core/harness/skills/process/bmad/bmad-wave-retro/SKILL.md"
title: "Скил: приёмка и ретро волны (BMAD wave retro)"
doc_type: agent_skill
lang: ru
created: 2026-12-02
updated: 2026-12-07
name: "bmad-wave-retro"
description: "Use when every task of a wave plan is ticked and the wave must be accepted and closed («прими волну», «закрой волну», «ретро волны»). Collects objective evidence (pytest with coverage, validate --all, stale, linkcheck, stale --git-range for living docs), checks the coverage audit against code and tests rather than checkboxes, appends a Convergence section with new tasks for any gap without rewriting closed ones, writes a 3–4 sentence plain-language report, and moves the plan, ideas and roadmap wave to done in one batch only after explicit user confirmation. Not for reviewing a plan before execution (bmad-adversarial-review)."
tags: ["skill", "agent-skill", "bmad", "retro", "acceptance", "waves"]
---

# Скил: приёмка и ретро волны (BMAD wave retro)

Приёмка решает, выполнила ли волна обещанное, по объективным артефактам —
выводу команд, коду и тестам, а не по отмеченным чекбоксам. Недоделки не
прячутся переписыванием истории: они дописываются новыми задачами в конец
плана. Скил рассчитан и на быструю модель: команды заданы точно.

Источник: `bmad-retrospective` и `acceptance-verdict.md` из
[BMAD-METHOD](https://github.com/bmad-code-org/BMAD-METHOD) (MIT), режим `Append-Only Convergence` — `converge.md` из
[spec-kit](https://github.com/github/spec-kit) (MIT); адаптировано к todoc.

## When to Use

- Использовать для: «прими волну», «закрой волну», «ретро волны» — все
  задачи плана волны отмечены.
- Использовать для: повторной приёмки после доводки (`Convergence`).
- Не использовать для: ревью плана до исполнения (`bmad-adversarial-review`),
  исполнения задач (`todoc-execute`), закрытия без проверки «потому что всё
  отмечено».

## Procedure

**Доказательства (Low Freedom — команды буквально, вывод сохранить):**

1. План волны: `todoc docs read --root KB --id doc:plan/wave-NN-<slug>.md --budget 12000` —
   задачи, «Аудит покрытия источников», «Дельты живых документов»,
   «Definition of Done».
2. Гейты проекта (из `AGENTS.md`; для todoc):
   - `env PYTHONPATH=src .venv/bin/python -m coverage run --branch --source=src/todoc -m pytest -q`
     и `coverage report --fail-under=100` — все тесты зелёные, покрытие 100 %;
   - `todoc validate --root KB --all` — 0 диагностик;
   - `todoc stale --root KB` — 0;
   - `python tools/linkcheck.py` и `python tools/linkcheck.py KB` — 0 битых ссылок.
3. Живые документы: `todoc stale --root KB --git-range <база>..HEAD`, где
   база — коммит перед стартом волны (`git log --format=%h -n 1 --diff-filter=A -- <путь плана>`).
   Каждое предупреждение `staleness.code_changed` — документ, который
   называет изменённый код, но сам не обновлён.
4. Портфель: `todoc plan portfolio --root KB --doc-type 'plan|idea|after_plan|roadmap'` —
   `file_collisions`, `duplicate_assignments`, `done_plan_open_ideas`.

**Приёмка (Medium Freedom — формат фиксирован):**

5. Каждую строку «Аудита покрытия источников» со статусом `покрыт` проверить
   по коду и тестам (`rg -n "<символ>" src/ tests/`): есть реализация и тест,
   который упадёт при регрессии. Отметка `[x]` в задаче доказательством не
   считается. Находки субагентов — показания, их перепроверить по файлу.
6. Каждую дельту живых документов (`ADDED / MODIFIED / REMOVED`) проверить:
   документ действительно изменён; предупреждения шага 3 закрыты.
7. Для каждой находки две отметки: что делать сейчас (`исправить` /
   `отложить` с волной-владельцем / `принять как есть` с причиной) и урок —
   что предотвратит повтор (формулировка в идее, размер задач, недостающий
   гейт или ничего).
8. Вердикт: **принято** (все гейты зелёные, аудит подтверждён) / **принято с
   замечаниями** (остались только `отложить`/`принять` с согласия
   пользователя) / **не принято** (есть `исправить`).

**Доводка — Append-Only Convergence (Low Freedom):**

9. При вердикте «не принято» дописать в конец раздела «5. Задачи» блок
   `### Доводка (Convergence) N` с новыми задачами — по одной на находку
   `исправить`, со ссылкой на строку аудита или гейт. Запрещено: менять,
   перенумеровывать или удалять существующие задачи (включая прошлые
   доводки), править критерии успеха и аудит задним числом. Если доводить
   нечего — план не меняется ни на байт.
10. Датированная строка в «8. Прогресс и отклонения»: вердикт, число находок,
    уроки. Прямая правка + `todoc sync --root KB --apply plan/wave-NN-<slug>.md`.
    Затем исполнение доводки (`todoc-execute`) и повторная приёмка этим скилом.

**Отчёт и закрытие (Medium Freedom):**

11. Отчёт пользователю — 3–4 предложения простыми словами, без имён файлов,
    `doc:`, хэшей и кодов багов: что волна закрыла, что обновили в
    документации о текущем состоянии системы, готова ли следующая волна
    (её зависимости закрыты?).
12. Закрытие — **только после явной фразы пользователя** («закрывай», «да»):
    одним вызовом перевести план и его идеи
    `todoc docs status --root KB --id doc:plan/wave-NN-<slug>.md --id <идея> [--id <идея> ...] --set done --basis "<фраза пользователя>" --preview`,
    затем `--apply --if-hash <plan_hash>` (все документы проверяются до первой
    записи). У идей и плана разные наборы статусов — если какой-то документ
    не принимает `done`, вызов откажет целиком; тогда разделить вызовы по
    типам. В дорожной карте — паспорт волны `Статус волны: done` и строка в
    «5. Прогресс волн»; последняя волна — статус карты `done` тем же порядком.
13. Самопроверка: `todoc validate --root KB --all` — 0; `todoc plan portfolio --root KB --doc-type 'plan|idea|after_plan|roadmap'` —
    закрытая волна не держит открытых идей (`done_plan_open_ideas` пусто),
    следующая волна видна в `ready_waves`, если её план уже написан.

Заполненный образец приёмки для сверки формата:
`todoc docs read --root KB --id doc:projects/core/harness/skills/process/bmad/bmad-wave-retro/references/worked-example.md --budget 8000`
(или `todoc skills read --root KB --path process/bmad/bmad-wave-retro --mode guided`).

## Example

```markdown
### Доводка (Convergence) 1

### Задача 5: Порог по умолчанию при пустом `--days`

**Файлы:**
- Modify: `src/todoc/cli.py`
- Test: `tests/cli/test_stale_digest_cli.py`

Основание: аудит покрытия, строка «порог в днях» — без `--days` команда падает, теста нет.
```

## Pitfalls

- Не принимать волну по чекбоксам — только по выводу команд, коду и тестам.
- Не переписывать закрытые задачи и аудит: недоделки — новыми задачами в конце.
- Не переводить статусы без явной фразы пользователя.
- Не писать в отчёт пользователю имена файлов, `doc:`, хэши и коды багов.
- Не забывать живые документы: `stale --git-range` — обязательный шаг.

## Verification

- Вывод всех гейтов шага 2–4 приведён в ответе (кратко: число тестов, покрытие, диагностики).
- В плане — строка прогресса с вердиктом; при «не принято» — блок доводки в конце задач, старые задачи не тронуты (`git diff` показывает только добавление).
- После закрытия: `todoc docs status --root KB --id <план>` → `done`; `todoc validate --root KB --all` — 0.
