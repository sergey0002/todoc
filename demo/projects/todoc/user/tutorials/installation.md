---
id: doc:projects/todoc/user/tutorials/installation.md
title: "Установка todoc"
doc_type: tutorial
lang: ru
created: 2026-12-07
updated: 2026-12-09
repo_source: "docs/installation.md"
tags: ["tutorial", "установка", "install", "init", "первый-датасет"]
---

# Установка `todoc`

Каждая команда в этом руководстве выполнена и проверена 2026-12-09 на чистом venv
(`todoc 0.1.0`, Python 3.11.2, Debian; первая проверка — 2026-11-25). Ожидаемый вывод указан
под командой.

## Что получится

Установленный `todoc`, проверенный командой `todoc --version` и `validate` на первом датасете.

## Перед началом

| Что | Значение |
|---|---|
| Python | **3.11 или новее** (`requires-python = ">=3.11"` в [`pyproject.toml`](https://github.com/sergey0002/todoc/blob/master/pyproject.toml)) |
| Зависимости | `click>=8.1`, `jsonschema>=4.18`, `markdown-it-py>=3.0`, `pathspec>=1.0` — ставятся автоматически; `skill-manager` — пакет механики скилов из [`packages/skill-manager/`](https://github.com/sergey0002/todoc/blob/master/packages/skill-manager/README.md), до публикации в PyPI ставится из клона (см. ниже) |
| ОС | Любая с POSIX-семантикой файлов; проверка выполнения — Linux |
| Сборка | `setuptools>=77` (`[build-system]` в `pyproject.toml`; подтягивается самим pip) |

Внешних сервисов, базы данных и фонового процесса нет: `todoc` — это CLI, который читает
и пишет обычные файлы в выбранном каталоге (DATA_ROOT).

Проверить версию Python:

```bash
python3 -V
```

## Шаги

### Установка из исходников

Клонируйте репозиторий и перейдите в него:

```bash
git clone https://github.com/sergey0002/todoc.git
cd todoc
```

#### Вариант 1. Editable — для разработки

Изменения в `src/` начинают действовать сразу, без переустановки. Пакет
`skill-manager` ещё не опубликован в PyPI, поэтому ставится из клона в той же
команде:

```bash
pip install -e packages/skill-manager -e .
```

#### Вариант 2. Обычная установка

Пакет копируется в `site-packages` (вместе с `skill-manager` из клона):

```bash
pip install ./packages/skill-manager .
```

После публикации `skill-manager` в PyPI достаточно `pip install .`, а для
офлайн-установки — `pip download skill-manager==0.1.*` заранее.

Проверено: после установки модуль лежит в
`<venv>/lib/python3.11/site-packages/todoc/__init__.py`.

#### С зависимостями разработки

Добавляет `pytest>=8.0` и `coverage>=7.4`:

```bash
pip install -e packages/skill-manager -e ".[dev]"
```

#### В изолированном окружении

Рекомендуемый способ — не трогать системный Python:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e packages/skill-manager -e ".[dev]"
```

### Проверка установки

```bash
todoc --version
```

```
todoc, version 0.1.0
```

Консольный скрипт `todoc` объявлен в `[project.scripts]` и попадает в `bin/` окружения.
Тот же результат даёт запуск как модуля — удобно, если скрипта нет в `PATH`:

```bash
python3 -m todoc --version
```

### Запуск без установки

Пакет не обязан быть установленным: достаточно добавить в `PYTHONPATH` каталоги
`src/` и `packages/skill-manager/src/` (так делает и `tools/todoc`).

```bash
PYTHONPATH=src:packages/skill-manager/src python3 -m todoc --version
PYTHONPATH=src:packages/skill-manager/src python3 -m pytest tests
```

Второй вариант проверяет, что окружение пригодно для работы: ожидаемый результат —
все тесты `passed` (текущее число — в счётчиках [HOME](../../HOME.md)).

### Первый датасет

После установки создайте DATA_ROOT. `init` создаёт **только** служебный каталог
`.todoc/` и не трогает, не перемещает и не переименовывает ваши файлы. Как и любая
команда записи, без `--apply` он только показывает план (`"applied": false`).

```bash
todoc init --root ./knowledge --apply
```

```json
{"ok": true, "data": {"result": {"dataset_id": "dataset-6b418a91",
  "root": "/.../knowledge", "path": ".todoc/", "created": ".todoc/", "applied": true}}}
```

Создаются `dataset.json`, реестр типов (`dir_types/`, `doc_types/`, `entity_types/`,
`relation_types/` — у типа `type.json`, шаблон, схема и CRUD-промпты), `rules/` с правилами
папок и документов и пустой `queries/`. Набор стартовых типов зависит от версии; посмотреть
его — `todoc types list --root ./knowledge`.

Дальше — обычная последовательность:

```bash
todoc check-config  --root ./knowledge    # конфигурация и реестр типов читаются
todoc index rebuild --root ./knowledge --apply   # опубликовать снимок индекса (без --apply — план)
todoc status        --root ./knowledge    # снимок: документы и записи
todoc validate      --root ./knowledge --all
```

### Как задавать DATA_ROOT

Явный флаг — основной способ; переменная `TODOC_ROOT` ещё читается, но устарела
([adr-deprecated-synonyms](../../adr/adr-deprecated-synonyms.md)): `todoc doctor` предупреждает проверкой
`todoc_root`.

```bash
todoc --root ./knowledge status           # 1. явный флаг
todoc --root ./a --root ./b check         # 2. несколько датасетов за один вызов
TODOC_ROOT=./knowledge todoc status       # устаревший способ — doctor: todoc_root warn
```

Без `--root` и без `TODOC_ROOT` команда завершится с `usage.missing_root` (exit 2),
а на каталоге без `.todoc/dataset.json` — с `config.missing_dataset` (exit 3).

### Обновление и удаление

```bash
git pull && pip install -e packages/skill-manager -e .   # обновление editable-установки
pip uninstall todoc skill-manager                        # удаление
```

После `pip uninstall` консольный скрипт `todoc` исчезает из `bin/`. Данные в DATA_ROOT
при этом не затрагиваются: `.todoc/` и документы остаются на диске.

### Устранение неполадок

| Симптом | Причина и действие |
|---|---|
| `todoc: command not found` | Скрипт установлен в `bin/` того окружения, которое не активно. Активируйте venv или запустите `python3 -m todoc`. |
| `usage.missing_root` (exit 2) | Не задан ни `--root`, ни `TODOC_ROOT`. |
| `config.missing_dataset` | В каталоге нет `.todoc/dataset.json` — выполните `todoc init --root PATH`. |
| `ModuleNotFoundError: todoc` при запуске тестов | Пакет не установлен; запустите с `PYTHONPATH=src:packages/skill-manager/src`. |
| `ModuleNotFoundError: skill_manager` | Не установлен пакет механики скилов: `pip install -e packages/skill-manager` или добавьте `packages/skill-manager/src` в `PYTHONPATH`. |
| `No matching distribution found for skill-manager` | pip ищет `skill-manager` в PyPI, где его ещё нет: ставьте вместе с ним `./packages/skill-manager` (см. «Установка из исходников»). |
| Установка падает на сборке | Нужен `setuptools>=77`; обновите pip: `pip install -U pip setuptools`. |

### Проверка после установки

Полный набор проверок, который проходит на чистом окружении:

```bash
python3 -m pytest -q                                  # все passed
python3 -m coverage run -m pytest -q                  # тесты под coverage
python3 -m coverage report --fail-under=100           # TOTAL … 100%
todoc --root demo validate --all                      # ok, 0 диагностик
```

Строка `TOTAL` — это инструкции, пропуски, ветки, пропуски веток, покрытие; текущие
числа — в счётчиках [HOME](../../HOME.md).

### Что не входит в поставку

MVP намеренно не содержит MCP-сервера, векторного поиска, веб-интерфейса, импорта
PDF/DOCX, синхронизации и LSP. Каждое из этих направлений описано отдельным планом
в `plan/` и `plan/after/` проекта (до 2026-12-06 — `docs/plan/`; список — в [HOME](../../HOME.md), раздел «Пост-MVP направления»). Как получить список открытых
дефектов — в [известных проблемах](../../state/11-known-issues.md).

## Что дальше

- [Быстрый старт и все команды](https://github.com/sergey0002/todoc/blob/master/README.md)
- [Справочник CLI для агента](../../state/03-cli-reference.md)
- [Как агенту работать безопасно](../../state/12-agent-operations.md)
- [Устройство демо-датасета](../../state/13-demo-dataset.md)
