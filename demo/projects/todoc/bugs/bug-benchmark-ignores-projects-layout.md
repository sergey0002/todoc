---
id: doc:projects/todoc/bugs/bug-benchmark-ignores-projects-layout.md
title: "bench/run_benchmark.py не выбирает проект — на демо с проектами 18,6 из 30 вместо 29,9"
doc_type: bug_report
lang: ru
created: 2026-12-09
updated: 2026-12-09
legacy_id: "BUG-136"
severity: "minor"
agent_impact: ["none"]
component: "tools"
found: "2026-12-09"
status: "open"
tags: ["bugs", "bug-report", "benchmark", "projects-layout", "docs-intake"]
---

# bench/run_benchmark.py не выбирает проект — на демо с проектами 18,6 из 30 вместо 29,9

| Поле | Значение |
|---|---|
| Bug ID | bug-benchmark-ignores-projects-layout |
| Компонент | tools (`bench/run_benchmark.py`) |
| Обнаружено | 2026-12-09 — приём `docs/state/15-benchmark.md`: повторный прогон, чтобы снять расхождение 29,9 (отчёт) и 29,5 (`metric:bench-score`) |
| Окружение | todoc 0.1.0, Python 3.11.2, Linux (песочница Arena) |

## Сводка

Бенчмарк копирует `demo/` целиком и зовёт CLI без `--project`. С тех пор как демо разложено по
`projects/`, записи отказывают `project.not_selected`, а чтения и проверки находят пустую
выборку — 11 критериев падают не из-за продукта, а из-за обвязки.

## Шаги воспроизведения

1. `python3 bench/run_benchmark.py --skip-competitors --quick --results-dir /tmp/benchres`
   (≈ 25 минут, из них большая часть — полный `pytest` для K28/K29).
2. `head -5 /tmp/benchres/benchmark.md` → «Итоговый балл: 18.6 из 30 (62%)», корпус 2076 документов,
   1405 записей.
3. `grep -c project bench/run_benchmark.py` → 0.

## Ожидаемое поведение

Балл, сопоставимый с последним отчётом `bench/results/benchmark.md` (2026-11-29, 529 документов,
одноуровневое демо): 29,9 из 30.

## Фактическое поведение

| Критерий | Балл | Деталь прогона |
|---|---|---|
| K9 | 0 | `doc_type=None, rule_source=None` |
| K10 | 0 | отказы записи `project.not_selected` |
| K14, K15 | 0 | предпросмотр без цели; запись — exit 3 |
| K17–K19 | 0 | «заголовков: 0, текст: 0 символов» |
| K20, K21 | 0 | «в датасете нет JSON-записей», «строк: 0» |
| K6 | 0,75 | FP=6 на засеянном корпусе |
| K27 | 0,33 | `docs search` 3,7 с, `docs read` 3,9 с на 2076 документах |
| K28 | 0 | 1 упавший тест — `test_published_examples` ловил слово «deprecated» в данных; исправлен в той же ветке ([[bug-prompts-teach-deprecated-options]]) |

## Доказательства

```
**Итоговый балл: 18.6 из 30** (62%)
| K10 | Валидация записей … | fail | 0.0 | отказы записи: [('missing_field', 'project.not_selected'), …
```

## Воздействие

Число в `metric:bench-score` (0,983, «29.5 из 30») и в отчёте `audits/benchmark.md` нельзя
перепроверить: прогон на нынешнем демо меряет обвязку. K27 при этом честный сигнал —
латентность на 4× большем корпусе.

## Предложение по исправлению

Звать CLI с `--project todoc` (или `TODOC_PROJECT=todoc` в окружении подпроцессов), образцы для
K9/K17–K21 брать из `projects/todoc/`; бюджеты K27 пересмотреть отдельно, с замером. После
фикса — прогон, затем обновить `metric:bench-score` и `bench/results/`.

## Заметки

- Расхождение 29,9 / 29,5: отчёт `bench/results/benchmark.md` — 29,9 (2026-11-29); запись метрики —
  29,5 без даты прогона. Какой прогон дал 29,5 — не установлено; запись остаётся до фикса.
- Отчёт [аудит бенчмарка](../audits/benchmark.md) (копия `docs/state/15-benchmark.md`) дополнен.
