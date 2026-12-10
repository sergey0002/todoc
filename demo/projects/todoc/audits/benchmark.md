---
created: 2026-11-25
updated: 2026-12-09
id: doc:state-benchmark
title: "Аудит: бенчмарк качества и сравнение с конкурентами"
doc_type: audit_report
status: active
lang: ru
repo_source: "docs/state/15-benchmark.md"
tags: [audits, audit-report, benchmark, quality, competitors]
---

# Бенчмарк качества

Отчёт аудита качества todoc по критериям K1–K30 на выпуске единого CLI и после обновления
документации. До волны 2 карты `roadmap-agent-code-orientation` документ лежал в `state/` как
`15-benchmark.md`; смысл и числа не менялись, изменились только папка, вид и разделы.

## Охват и метод

Измеряются критерии K1–K30 ([список](https://github.com/sergey0002/todoc/blob/master/bench/criteria.md)):
поиск, чтение, бюджеты ответов, запись, проверки. Воспроизведение:

```bash
results="$(mktemp -d)"
PYTHONPATH=src .venv/bin/python bench/run_benchmark.py --skip-competitors --results-dir "$results"
```

Сценарий создаёт изолированные копии демо, вносит размеченные дефекты в одну
копию, измеряет время и пишет `benchmark.json` и `benchmark.md`. `--quick`
уменьшает число повторов латентности. Частичный результат может завершиться
с кодом 0, поэтому проверяйте статусы всех критериев. Проверки используют
PyYAML для K8 и coverage для K29.

## Вердикт

На выпуске единого CLI K1–K30 получили `pass`, итоговая оценка 29,9 из 30.
[Результаты выпуска](../reports/unified-cli-release.md)

## Находки

| Утверждение | Вердикт | Доказательство | Действие |
|---|---|---|---|
| K19 ограничивает полезный текст 500 символами Unicode; размер конверта с метаданными измеряется отдельно | доказано | `bench/run_benchmark.py`, критерий K19 | нет |
| K22 после обновления документации: Recall@3 0,89, Precision@3 0,86 и MRR 0,96 для 12 запросов | доказано | `bench/run_benchmark.py`, критерий K22 | нет |
| K27 уложился во все шесть бюджетов | доказано | `bench/run_benchmark.py`, критерий K27 | нет |
| Обзор 20 идей по четырём полям — 3654 байта UTF-8 и 1077 токенов `o200k_base` | доказано | `bench/run_benchmark.py`, замер обзора идей | нет |

Повтор 2026-12-09 (приём `docs/`, `--quick`, 2076 документов) дал 18,6 из 30: обвязка бенчмарка
не выбирает проект в раскладке `projects/` — [bug-benchmark-ignores-projects-layout](../bugs/bug-benchmark-ignores-projects-layout.md).
Числа выше — срез выпуска (529 документов); на нынешнем демо они не перепроверены. Запись
`metric:bench-score` (0,983, «29.5 из 30») расходится с этим отчётом (29,9) — источник 29,5 не
установлен, разбор — в том же баг-репорте.

## Действия

1. Исправить обвязку и перепрогнать — [bug-benchmark-ignores-projects-layout](../bugs/bug-benchmark-ignores-projects-layout.md);
   затем обновить вердикт и `metric:bench-score`.

[Исторический отчёт](https://github.com/sergey0002/todoc/blob/master/bench/results/benchmark.md) · [Тестовый гейт](../state/10-testing-and-quality.md)
