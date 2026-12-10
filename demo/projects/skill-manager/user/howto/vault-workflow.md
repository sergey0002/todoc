---
id: doc:projects/skill-manager/user/howto/vault-workflow.md
title: "Работа с хранилищем скилов через skill-manager"
doc_type: howto
lang: ru
created: 2026-12-10
updated: 2026-12-10
diataxis: howto
audience: ["user", "agent"]
tags: ["howto", "skill-manager", "skills", "user-docs"]
---

# Работа с хранилищем скилов через skill-manager

## Задача

Завести хранилище (vault) скилов по стандарту Agent Skills, наполнить его, найти и прочитать
нужный скил, проверить качество, разложить скилы по харнессам (Claude Code, OpenCode, Kilo) с
учётом ролей и правил, сравнить варианты скила по оценкам. Хранилище — обычная папка: каждая
папка с `SKILL.md` — скил, любая другая — раздел.

## Рецепт

Хранилище задаётся `--vault DIR` (или `$SKILL_MANAGER_VAULT`, по умолчанию — текущая папка).
Каждая команда печатает один JSON-конверт `{ok, command, result, diagnostics}`. Пишущие команды
без `--apply` только показывают план с `plan_hash`; запись — `--apply --if-hash <plan_hash>`.

### 1. Наполнить хранилище

```bash
skill-manager install --vault vault --src path/to/skills --into coding        # предпросмотр
skill-manager install --vault vault --src path/to/skills --into coding --apply --if-hash <plan_hash>
skill-manager check --vault vault                    # что изменилось локально и в источнике
skill-manager install --vault vault --src path/to/skills --into coding --update   # трёхстороннее обновление
```

`install` копирует только папки с `SKILL.md` и никогда не перезаписывает: существующая цель
пропускается. `--adopt` принимает уже лежащие в хранилище скилы под учёт lock-файла
(`.skill-manager/lock.json`), `--update` обновляет пофайлово по трём хешам (база из lock,
локальный файл, источник), `--prune` разрешает удалять файлы, ушедшие из источника,
`--fail-on high` блокирует установку при находках внешних сканеров из профиля. `check` — сухой
прогон обновления по lock (статус `up_to_date`, локальные правки, правки источника).

Новый скил без источника: `skill-manager place --vault vault --name my-skill --description "…"`
предлагает раздел по словам имени и описания; `ambiguous: true` — выбор за вами.

### 2. Найти и прочитать скил

```bash
skill-manager tree --vault vault --text              # дерево разделов и скилов с описаниями
skill-manager tree --vault vault --within coding --query test --max-depth 1
skill-manager router --vault vault --parent coding   # прямые дети раздела: разделы, затем скилы
skill-manager read --vault vault --path coding/demo-skill --budget 4000
skill-manager read --vault vault --path coding/demo-skill --line-range 1-40
```

Дерево и роутер показывают только описания; тело читает `read`, по одному скилу, под бюджет
символов или диапазон строк, с проверкой хеша. Заглушённые скилы (папка с префиксом `!`)
видны с `--all`.

### 3. Проверить качество

```bash
skill-manager validate --vault vault --lint          # стандарт Agent Skills + линт-предупреждения
skill-manager validate --vault vault --strict --format sarif > skills.sarif
skill-manager index --vault vault                    # производное оглавление (markdown)
skill-manager index --vault vault --format agents-md --write AGENTS.md --apply --if-hash <plan_hash>
skill-manager validate --vault vault --index AGENTS.md   # индекс не устарел?
```

`validate` возвращает код 3, если есть диагностика уровня `error`; `--lint` добавляет
предупреждения `skills.lint_*` (нет «Use when …», короткое описание, длинное тело, нет
примера); `--format agnix` — отчёт в форме agnix.

### 4. Роли, правила, профиль

Роли — `roles/<name>/ROLE.md` (маски скилов `skills`/`deny`, режим, модель, правила), правила —
`rules/<name>/RULE.md` (активация `always|globs|description|manual`).

```bash
skill-manager role list --vault vault
skill-manager role show --vault vault --name reviewer        # роль и доступные ей скилы
skill-manager rule list --vault vault --role reviewer --conditional
skill-manager rule read --vault vault --name style
skill-manager read --vault vault --path coding/demo-skill --role reviewer   # отказ, если роли нельзя
skill-manager disable --vault vault skill demo-skill --target claude        # профиль, не файлы
skill-manager enable --vault vault skill demo-skill --target claude
skill-manager profile --vault vault                  # отключённое, заглушённое, активные варианты
```

`disable`/`enable` принимают вид `skill|rule|role` и имя, сужаются `--role` и `--target` и пишут
только профиль `.skill-manager/profile.json` (предпросмотр, затем `--apply --if-hash`).

### 5. Разложить по харнессам

```bash
skill-manager project --vault vault --project-root . --target claude --target kilo
skill-manager project --vault vault --project-root . --target claude --target kilo --apply --if-hash <plan_hash>
skill-manager attach --package path/to/dispatcher --to .claude/skills --name todoc --set ROOT=demo
```

`project` монтирует скилы по режиму профиля (`copy`, `shim`, по умолчанию `dispatch` — ничего не
монтируется), пишет состояния видимости в `SKILL.md` или конфиг харнесса, агентов ролей и
правила; каждый записанный файл попадает в раздел `mounts` lock-файла. `attach` ставит один
пакет-диспетчер в папку скилов платформы с подстановками `--set KEY=VALUE` в `SKILL.md`;
повторная установка — `--force`.

### 6. Варианты и оценки

```bash
skill-manager variant add --vault vault --skill demo-skill --label short     # копия как вариант
skill-manager variant list --vault vault
skill-manager eval show --vault vault --skill demo-skill                     # тесты и триггеры
skill-manager eval export --vault vault --skill demo-skill --format promptfoo --variants main,short --out runs/demo
skill-manager eval import --vault vault --skill demo-skill --report runs/demo/results.json
skill-manager variant activate --vault vault demo-skill@short --apply --if-hash <plan_hash>
```

Варианты лежат в `.skill-manager/variants/<skill>@<label>/` и не видны сканеру вторым скилом.
`eval export` пишет рабочую папку внешнего раннера (`agentskills`, `skillgrade`, `promptfoo`),
`eval import` сохраняет отчёт и рекомендует по порогам профиля, какой вариант оставить; сама
активация — только `variant activate`.

## Проверка

- `skill-manager validate --vault vault` — `ok: true`, `errors: 0`.
- `skill-manager tree --vault vault --text` показывает новые скилы в нужных разделах.
- После `project` повторный предпросмотр того же набора целей не предлагает изменений.
- `skill-manager check --vault vault` — все записи lock в статусе `up_to_date`.

## Подводные камни

- Пишущая команда без `--if-hash` с `--apply` или с устаревшим хешем останавливается
  (`write.hash_mismatch`): повторите предпросмотр.
- `install` без `--update` при занятых всех целях отказывает `skills.path_exists`; правка и
  локально, и в источнике — `skills.update_conflict` (перезапись только `--force-conflicts`).
- `enable` не снимает заглушение префиксом `!` (`skills.muted`): переименуйте папку.
- Цели, которым нужны разные правила в одном файле, — `rules.shared_block`.
- Комментарии `kilo.jsonc` при записи конфига теряются; `project` предупреждает заранее.
- Причины и исправления всех кодов — в [справочнике диагностик](../../references/diagnostics.md);
  флаги команд — в [справочнике CLI](../../references/cli.md).
