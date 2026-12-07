---
id: doc:todoc-ref-diagnostics
title: "Справочник диагностик todoc"
doc_type: reference
lang: ru
created: 2026-12-06
updated: 2026-12-06
generated: true
diataxis: reference
audience: [user, agent, developer]
tags: [reference, generated]
---

# Справочник диагностик todoc

<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->

Кодов: 387 в 53 семействах. Подсказка — из каталога guidance; причина и исправление — человеческие поля записи `diagnostic_code`.

## access

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `access.outside_data_root` | — | — | — |

## agent_flow

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `agent_flow.dead_end` | У не-терминального узла нет выхода. Добавьте ребро или сделайте узел terminal. | — | — |
| `agent_flow.default_branch_invalid` | default_branch должен быть целью одного из исходящих рёбер этого узла. | — | — |
| `agent_flow.edge_dangling` | Ребро указывает на несуществующий узел. Исправьте from/to или добавьте узел. | — | — |
| `agent_flow.no_terminal` | Из стартового узла не достижим ни один terminal. Циклы возврата разрешены, но нужен выход. | — | — |
| `agent_flow.node_duplicate` | Два узла флоу с одним id. Переименуйте один и поправьте рёбра, которые на него указывают. | — | — |
| `agent_flow.subflow_target` | Узлу subflow нужен props.flow_id — id другой записи agent_flow (не самого флоу). | — | — |
| `agent_flow.type_flow_unknown` | Дескриптор типа предлагает в flows несуществующий агентный флоу. Исправьте id или создайте флоу. | — | — |

## attach

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `attach.exists` | Диспетчер уже установлен в целевой каталог. Для обновления повторите skills attach с --force, сначала preview. | — | — |

## change

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `change.already_applied` | — | — | — |
| `change.apply_order_ambiguous` | — | — | — |
| `change.base_hash_mismatch` | — | — | — |
| `change.blocked_by_unresolved` | — | — | — |
| `change.delta_anchor_missing` | — | — | — |
| `change.delta_target_missing` | — | — | — |
| `change.delta_target_outside_root` | Укажите target относительно DATA_ROOT без `..` и без абсолютного пути; дельта не может менять файлы вне датасета. | — | — |
| `change.id_invalid` | — | — | — |
| `change.not_found` | — | — | — |
| `change.post_apply_invalid` | — | — | — |
| `change.target_outside_root` | — | — | — |
| `change.unreadable` | — | — | — |

## config

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `config.already_initialized` | — | — | — |
| `config.ambiguous_rule` | — | — | — |
| `config.duplicate_asset` | — | — | — |
| `config.duplicate_type` | — | — | — |
| `config.invalid` | — | — | — |
| `config.invalid_json` | — | — | — |
| `config.invalid_logging` | Укажите допустимый уровень логирования (off, error, warning, notice, all) и корректные лимиты ротации (max_bytes >= 1024, backup_count 0..100). | — | — |
| `config.invalid_schema` | — | — | — |
| `config.invalid_type_id` | Имя нового типа должно быть из 1–2 слов в snake_case: ^[a-z][a-z0-9]*(?:_[a-z0-9]+)?$ (например state_doc, api_endpoint). | — | — |
| `config.legacy_type_id` | Двусловный дефисный идентификатор типа (kebab-case) сохранён для обратной совместимости; новые типы создавайте в snake_case через todoc types create. | — | — |
| `config.missing_dataset` | — | — | — |
| `config.prompt_missing` | — | — | — |
| `config.schema_missing` | — | — | — |
| `config.template_missing` | — | — | — |
| `config.type_dir_mismatch` | Имя папки типа в .todoc/<kind>s/<dir>/ должно совпадать с полем type_id внутри type.json. | — | — |
| `config.unknown_field` | — | — | — |
| `config.unknown_type` | — | — | — |
| `config.unreadable` | — | — | — |
| `config.unsupported_version` | — | — | — |

## cursor

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `cursor.invalid` | Запросите первую страницу с текущими фильтрами и используйте курсор из её ответа. | — | — |

## docs

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `docs.ambiguous_id` | — | — | — |
| `docs.budget_not_applicable` | — | — | — |
| `docs.derived_edited_directly` | — | — | — |
| `docs.empty_title` | — | — | — |
| `docs.flow_not_found` | — | — | — |
| `docs.flow_render_not_derived` | — | — | — |
| `docs.invalid_csv` | — | — | — |
| `docs.invalid_json` | — | — | — |
| `docs.invalid_scope` | Укажите путь относительно DATA_ROOT, например ideas. | — | — |
| `docs.invalid_selector` | Выбери селектор формата: section или line-range для Markdown, pointer для JSON, columns и where для CSV. | — | — |
| `docs.multiple_roots` | Укажите один --root для обзора документов. | — | — |
| `docs.no_status_field` | — | — | — |
| `docs.not_document` | — | — | — |
| `docs.not_found` | — | — | — |
| `docs.pointer_not_found` | — | — | — |
| `docs.read.metadata_budget` | При явном --budget объёмные headings, tags и related опущены по умолчанию. Лимит считает символы текста, не байты JSON; координаты и lines сохраняются. Для метаданных используйте --fields из next_actions. Их явный запрос не ограничен бюджетом текста. | — | — |
| `docs.section_not_found` | — | — | — |
| `docs.status_not_allowed` | — | — | — |
| `docs.target_exists` | — | — | — |
| `docs.unknown_status` | Сверьте --status/--status-not с наблюдаемыми статусами: docs list --doc-type <тип> --fields status. Для документов без статуса используйте --status-missing. | — | — |
| `docs.unknown_type` | Сверьте --doc-type с объявленными типами через types list. Для списка доступных полей типа используйте docs list --doc-type <тип> --filter-fields. | — | — |
| `docs.unsafe_path` | — | — | — |

## document

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `document.metadata_conflict` | — | — | — |
| `document.metadata_type` | — | — | — |
| `document.schema_violation` | Открой эффективную схему через types show с --kind doc_type. Для существующего датасета types metadata покажет набор нарушений до включения общей схемы. | — | — |

## edit

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `edit.expect_mismatch` | Строка не совпала с `expect`: перечитайте актуальный текст (docs read) и повторите патч; файл не изменён. | — | — |
| `edit.file_missing` | — | — | — |
| `edit.file_unreadable` | — | — | — |
| `edit.invalid_patch` | — | — | — |
| `edit.line_out_of_range` | Номера строк относятся к состоянию после предыдущих операций; сверьтесь с `numbered` из preview и длиной файла. | — | — |
| `edit.op_unknown` | — | — | — |
| `edit.relation_missing` | — | — | — |
| `edit.section_not_found` | Раздел не найден: укажите заголовок из `docs read --fields headings` (`## Текст` или просто текст); файл не изменён. | — | — |

## explain

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `explain.path_not_found` | Путь относителен DATA_ROOT: уберите префикс с именем корня и сверьтесь с docs tree; next_actions содержит исправленный argv. | — | — |

## fields

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `fields.conflict` | Выберите --fields или --exclude-fields. | — | — |
| `fields.unknown` | Проверь поля выбранной команды. Для списка документов доступен docs list --fields-help. | — | — |

## file

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `file.permission_denied` | Проверьте доступ к файлу из диагностики и повторите выборку. | — | — |
| `file.unreadable` | Проверьте читаемость и кодировку файла из диагностики. | — | — |
| `file.unsupported` | Проверьте ограничения размера и формат файла из диагностики. | — | — |

## filter

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `filter.invalid` | Сверь ключ и его тип через docs list --filter-fields. Передавай значения через \| одним аргументом; даты задавай календарным YYYY-MM-DD. | — | — |

## fix

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `fix.cannot_apply` | — | — | — |
| `fix.diagnostic_not_found` | — | — | — |
| `fix.file_missing` | — | — | — |
| `fix.no_fixes` | — | — | — |
| `fix.target_not_found` | — | — | — |

## flows

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `flows.available` | У типа этого объекта есть агентные флоу (поле flows дескриптора). Предложите пользователю пройти подходящий: todoc flows step --id <flow> --save-cursor. | — | — |
| `flows.bundle_conflict` | Пакет agent_flow в датасете изменён или неполон; установщик его не перезаписывает. Сравните файлы .todoc/entity_types/agent_flow с пакетом движка и исправьте вручную. | — | — |
| `flows.disabled` | Флоу выключен (enabled: false). Включите его правкой записи и todoc sync --apply <путь> или выберите другой флоу в todoc flows tree. | — | — |
| `flows.no_cursor` | Сохранённой позиции нет. Начните с todoc flows step --id agent_flow:<slug> --save-cursor. | — | — |
| `flows.node_not_found` | Узла с таким id нет во флоу. Узлы и рёбра видны в todoc docs flow render --id <flow>; без --at шаг начинается со стартового узла. | — | — |
| `flows.not_found` | Агентный флоу не найден. Список — todoc flows tree (с --include-disabled — и выключенные); id имеет вид agent_flow:<slug>. | — | — |
| `flows.plan_stale` | Превью устарело: запросите новое превью и примените с его --if-hash. | — | — |

## folder

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `folder.config.alias_collision` | — | — | — |
| `folder.config.bad_alias` | — | — | — |
| `folder.config.bad_order` | — | — | — |
| `folder.config.duplicate_alias` | — | — | — |
| `folder.config.invalid_json` | — | — | — |
| `folder.config.unknown_field` | — | — | — |
| `folder.config.unknown_harness_id` | disabled_harness ссылается на id без файла: проверьте путь doc:<path к SKILL.md> (todoc skills list) или удалите элемент. Выдача не падает, это предупреждение. | — | — |

## folderize

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `folderize.alias_collision` | Такой алиас уже называет другую папку (без учёта регистра). Выберите другой --aliases или уберите алиас у той папки. | — | — |
| `folderize.already_folderized` | Файл уже лежит в одноимённой папке (ideas/x/x.md): сворачивать дальше некуда. Работайте внутри папки — docs tree --within <папка>, docs new в ней. | — | — |
| `folderize.config_invalid` | Описание папки не проходит схему .config.json: явный --title ≤ 80 симв., --description ≤ 500, алиасы через «\|» не длиннее 80. Сократите значение — явные значения не обрезаются. | — | — |
| `folderize.plan_stale` | Корпус изменился после предпросмотра (или сменилась дата). Запросите новый предпросмотр todoc folderize и примените его свежий plan_hash. | — | — |
| `folderize.source_ambiguous` | --id совпал с несколькими файлами: документ объявляет в front matter тот же id, что и запись (record_id). Укажите нужный файл через --path (путь от DATA_ROOT). | — | — |
| `folderize.source_not_found` | По --path или --id ничего не найдено. Путь — от DATA_ROOT; --id принимает doc_id или record_id. Найдите сущность через docs search / records list и повторите. | — | — |
| `folderize.source_unsupported` | Folderize работает с Markdown-документом и JSON-файлом с одной записью. SKILL.md уже сам по себе папка, CSV и прочие форматы, а также JSON без записи не разворачиваются. | — | — |
| `folderize.target_exists` | Рядом уже есть папка или файл с именем сущности без расширения. Разберитесь, что это (docs tree --within <путь>), и при необходимости перенесите документ туда вручную через docs move. | — | — |
| `folderize.target_ignored` | Будущая папка, файл или её .config.json попадают под .todocignore — сущность выпала бы из индекса. Проверьте правило (todoc ignore check <путь>) до folderize. | — | — |
| `folderize.type_changed` | В новой папке тип сущности стал бы другим даже после закрепления doc_type (для JSON-записи закрепить тип нельзя). Проверьте правило типа (todoc explain-path <путь>) или оставьте сущность на месте. | — | — |

## generation

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `generation.incomplete` | Проверьте доступ к датасету и повторите запрос после завершения текущих правок. | — | — |

## history

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `history.adopt_refs_failed` | Запись базовой линии сохранилась. Проверь её через log и восстанови ссылку head после проверки. | — | — |
| `history.backup_incomplete` | — | — | — |
| `history.backup_unreadable` | — | — | — |
| `history.cleanup_incomplete` | — | — | — |
| `history.journal_invalid` | Проверь указанную строку журнала и восстанови целостность по проверенной копии перед операциями записи. | — | — |
| `history.journal_truncated_line` | Последняя строка журнала требует проверки. Сохрани исходный журнал перед восстановлением. | — | — |
| `history.journal_unreadable` | — | — | — |
| `history.metadata_invalid` | — | — | — |
| `history.multiple_roots` | — | — | — |
| `history.object_corrupt` | — | — | — |
| `history.object_missing` | — | — | — |
| `history.range_conflict` | — | — | — |
| `history.refs_invalid` | — | — | — |
| `history.refs_unreadable` | — | — | — |
| `history.revision_missing` | — | — | — |
| `history.revision_unknown` | — | — | — |
| `history.source_changed` | — | — | — |
| `history.source_unreadable` | — | — | — |
| `history.tagged_revision` | — | — | — |

## ignore

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `ignore.unreadable` | Проверьте права доступа и кодировку UTF-8 указанного файла .todocignore; затем проверьте правила через todoc ignore check. | — | — |

## index

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `index.history_failed` | Снимок индекса опубликован. Проверь состояние журнала перед следующей записью. | — | — |
| `index.publish_failed` | Проверь права на каталог индекса. Сначала проверь состояние командой index status. | — | — |
| `index.stats_failed` | Снимок индекса опубликован. Отдельно проверь возможность обновления производной статистики. | — | — |

## interop

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `interop.anchor_failed` | — | — | — |
| `interop.flow_missing` | — | — | — |
| `interop.no_error_code` | — | — | — |
| `interop.no_node` | — | — | — |
| `interop.no_question` | — | — | — |
| `interop.no_terminal_for_code` | — | — | — |
| `interop.no_terms` | — | — | — |
| `interop.target_not_derived` | — | — | — |
| `interop.write_outside_exports` | — | — | — |
| `interop.wrong_entity_type` | — | — | — |
| `interop.yes_branch_missing` | — | — | — |

## json

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `json.syntax_error` | — | — | — |

## layout

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `layout.already_projects` | Датасет уже в раскладке projects: migrate-flat больше не нужен. Состояние окна: todoc project show; новые проекты — todoc project init <slug>. | — | — |
| `layout.explicit_flat` | В .todoc/dataset.json явно указан layout: legacy_flat. Уберите ключ (или поставьте projects) и повторите превью migrate-flat. | — | — |
| `layout.not_projects` | Датасет плоский: проектов нет. Создайте первый проект (todoc project init <slug>) или перенесите датасет (todoc project migrate-flat). | — | — |
| `layout.outside_projects` | В раскладке projects каждый файл принадлежит проекту. Перенесите элемент в projects/<slug>/ или добавьте его в .todocignore. | — | — |

## markdown

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `markdown.anchor_not_found` | — | — | — |
| `markdown.front_matter.duplicate_key` | Ключ front matter повторяется: индекс берёт последнее значение, первое теряется. Оставьте одну строку (объедините значения), затем sync. | — | — |
| `markdown.front_matter.yaml_unsafe` | Проверьте front matter файла из диагностики. | — | — |
| `markdown.link.target_ignored` | Ссылка указывает на заигноренный в .todocignore файл (вне индекса базы знаний). Перенесите целевой документ в индексируемую папку или добавьте !-исключение в .todocignore. | — | — |
| `markdown.link.target_missing` | — | — | — |
| `markdown.pointer_invalid` | — | — | — |
| `markdown.record_not_found` | — | — | — |
| `markdown.related_invalid` | — | — | — |
| `markdown.section.empty` | — | — | — |
| `markdown.section.missing` | — | — | — |
| `markdown.tags_invalid` | — | — | — |
| `markdown.unreadable` | — | — | — |

## metadata

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `metadata.invalid_patch` | Передай массив metadata с операциями set, remove, add_item или remove_item. Повтори preview и проверь типы полей. | — | — |
| `metadata.invalid_schema` | Проверь JSON Schema датасета через check-config. Допустимые поля перечисляет types show с --kind doc_type. | — | — |
| `metadata.protected` | — | — | — |
| `metadata.schema_exists` | — | — | — |

## migration

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `migration.active_change_conflict` | Открытое изменение (changes/*) целится в файл, байты которого миграция переписывает, и его base_hash устарел бы. Примените или архивируйте изменение, затем повторите превью. | — | — |
| `migration.baseline_invalid` | Перед миграцией датасет должен быть без ошибок: todoc validate --all, исправьте ошибки и повторите превью migrate-flat. | — | — |
| `migration.ignore_changed` | После миграции у перечисленных файлов меняется статус ignore (данные ↔ исключённые). Проверьте правила .todocignore до --apply. | — | — |
| `migration.ignore_rules_kept` | Правила .todocignore с маской в первом сегменте нельзя переякорить автоматически: проверьте их вручную под новые пути projects/. | — | — |
| `migration.link_unsupported` | Ссылку, которую нужно переписать, нельзя безопасно отредактировать (на строке есть < или \ ). Перепишите её в простом виде [текст]&#40;путь) и повторите превью. | — | — |
| `migration.owned_record_paths_kept` | Запись с владельцем (work_queue) перенесена без изменения байтов: пути внутри неё обновите её собственными командами (todoc queues ...). | — | — |
| `migration.target_exists` | Целевой путь миграции уже занят (или два файла попадают в один путь, например skills/x и harness/skills/x). Ничего не записано: разведите пути и запросите новое превью. | — | — |
| `migration.validation_failed` | После переноса корпус был бы невалиден; ничего не записано. Частая причина — схема типа фиксирует старый путь (например pattern ^glossary/ для source_path): ослабьте её до projects-совместимого вида и повторите превью. | — | — |

## move

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `move.ack_invalidated` | Перенесённая опора затрагивает ранее подтверждённый hash. Проверьте зависимость вручную; подтверждение удалено консервативно, не переносите ACK вслепую. | — | — |
| `move.active_change_conflict` | Затронут change delta или его target. Сначала завершите/перепланируйте изменение; v1 не пересчитывает патчи и номера строк. | — | — |
| `move.baseline_invalid` | Сначала устраните error-диагностики из validate --all с тем же --root. Старые warning не блокируют перенос. | — | — |
| `move.case_only_rename` | Переименование только регистра не поддерживается. Выберите другое имя и заново запросите preview. | — | — |
| `move.dependency_cycle` | Перенос требует ре-анкоринга цикла derived_from. Устраните цикл; автоматическое вычисление неподвижной точки не поддерживается. | — | — |
| `move.extension_mismatch` | Сохраните расширение исходного Markdown-файла (.md или .markdown). | — | — |
| `move.hash_mismatch` | Байты источника/затронутого пути изменились. Перечитайте файл и запросите новый preview; не подставляйте старый hash. | — | — |
| `move.history_failed` | Публикация события истории не состоялась; обработанный rollback восстановил файлы. Проверьте доступ/место для истории и получите новый preview. | — | — |
| `move.index_failed` | Источники и событие истории уже сохранены (committed=true). Не повторяйте apply: выполните index rebuild --apply с тем же --root из next_actions. | — | — |
| `move.link_unsupported` | Для затронутой ссылки нет доказанного editable span. Перепишите её вручную в простой inline link/wikilink, выполните sync и запросите новый preview. | — | — |
| `move.metadata_collision` | В baseline.artifacts уже есть ключ нового пути. Разрешите коллизию вручную, не заменяя исторические hashes. | — | — |
| `move.path_invalid` | Используйте DATA_ROOT-relative POSIX-путь без .., backslash, drive/UNC и пустых сегментов; целевое имя должно быть переносимым между ОС. | — | — |
| `move.pin_type_unavailable` | Тип источника не определён: --pin-type нечего закреплять. При необходимости задайте поддержанный doc_type явно и выполните sync. | — | — |
| `move.plan_stale` | Корпус, правила, опции, дата или байты плана изменились. Повторите preview и применяйте только новый plan_hash. | — | — |
| `move.preexisting_stale` | Опора была устаревшей до переноса. Её expected hash сохранён: нужен содержательный review, не автоматическое подтверждение. | — | — |
| `move.revert_ambiguous` | В истории несколько doc.move с таким change_id. Проверьте/восстановите журнал; нельзя выбирать событие по догадке. | — | — |
| `move.revert_conflict` | После операции затронутые файлы изменились или перенос уже отменён. Безопасный revert не затирает последующие правки; согласуйте их вручную. | — | — |
| `move.revert_not_found` | Событие doc.move с таким change_id не найдено. Используйте полный change_id из ответа успешного переноса или log. | — | — |
| `move.revert_unsupported` | Для точного отката не хватает exists-флагов/снимка или событие повреждено. Восстановите историю из резервной копии; не подменяйте отсутствие пустым файлом. | — | — |
| `move.rollback_failed` | Rollback не завершён: recovery_required=true, applied=null. Сохраните журнал и вручную проверьте recovery_paths перед повторными командами. | — | — |
| `move.same_path` | Источник и цель совпадают. Укажите другое имя/папку; no-op не создаёт событие. | — | — |
| `move.source_ambiguous` | Источник выбран неоднозначно. Используйте точный --from относительно DATA_ROOT или устраните дубли id. | — | — |
| `move.source_not_found` | Источник не найден. Проверьте --root и точный путь/id через docs list/tree. | — | — |
| `move.source_not_markdown` | v1 переносит только один Markdown, не JSON/CSV, запись или каталог. | — | — |
| `move.source_unreadable` | Не удалось надёжно прочитать источник. Проверьте доступ, UTF-8 и конкурентные изменения, затем повторите preview. | — | — |
| `move.source_unsupported` | Перенос SKILL.md требует виртуального сканирования vault и не поддержан в v1. Не обходите проверку ручным rename. | — | — |
| `move.target_dir_missing` | Родительская папка цели должна существовать. Создайте её отдельно или выберите существующую; move не создаёт папки. | — | — |
| `move.target_exists` | Целевой путь уже существует или создан конкурентным писателем. Выберите незанятый путь; overwrite не поддерживается. | — | — |
| `move.target_reserved` | Путь содержит hard-exclude сегмент (.todoc/.git и т.п.). Выберите обычную папку данных. | — | — |
| `move.target_symlink` | В цепочке пути найден symlink, включая битый. Выберите физический путь внутри DATA_ROOT; symlink не разыменовывается для записи. | — | — |
| `move.validation_failed` | Виртуальное состояние переноса/отката не прошло валидацию. Устраните указанные причины (включая новые входящие ссылки при revert), затем запросите preview. | — | — |
| `move.wikilink_ambiguous` | Старый или новый basename/stem wikilink неоднозначен. Задайте однозначную поддержанную ссылку; v1 не угадывает цель. | — | — |
| `move.write_failed` | Запись источников не завершилась; обработанный rollback восстановил прежние байты. Проверьте доступ/место и получите новый preview. | — | — |

## plan

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `plan.bind_not_idea` | --idea должен указывать на markdown-документ типа idea; список идей — plan portfolio --doc-type idea. | — | — |
| `plan.bind_not_plan` | --plan должен указывать на markdown-документ типа plan или roadmap; id смотрите в plan portfolio. | — | — |
| `plan.bind_nothing` | Привязывать нечего: план уже содержит эти идеи в covers и актуальные якоря в derived_from, статусы совпадают. Файлы не изменены. | — | — |
| `plan.dataset_mismatch` | — | — | — |
| `plan.digest_mismatch` | — | — | — |
| `plan.empty` | — | — | — |
| `plan.history_failed` | — | — | — |
| `plan.invalid_shape` | — | — | — |
| `plan.not_saved` | — | — | — |
| `plan.unreadable` | — | — | — |
| `plan.unsupported_op` | — | — | — |

## portfolio

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `portfolio.unknown_wave_dependency` | Запись depends_on_waves не нашла план: укажите id плана волны (doc:plan/wave-01-….md) или номер волны той же дорожной карты (поле roadmap); до исправления волна не считается готовой. | — | — |
| `portfolio.unmapped_status` | Статус документа не отображён на фазу: добавьте его в status_phases дескриптора типа (.todoc/doc_types/<тип>/type.json) или исправьте статус документа. Фаза unknown не означает «не сделано». | — | — |

## project

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `project.all_projects_readonly` | --all-projects расширяет только чтение. Для записи выберите проект: --project <slug> или todoc project use <slug> --apply. | — | — |
| `project.core_protected` | core всегда остаётся в окне чтения: убрать его нельзя (в core — разделяемые харнес, гайды и словарь). Уберите прикладные проекты или смените фокус: todoc project focus <slug>. | — | — |
| `project.core_readonly` | core подключён неявно и открыт только для чтения: в нём разделяемые harness/, guides/, glossary/, constitution/. Чтобы править core, выберите его явно: todoc project use core --apply или --project core. | — | — |
| `project.exists` | Проект уже существует: init только создаёт. Откройте его HOME.md или выберите другой slug. | — | — |
| `project.invalid_slug` | Slug проекта — латиница в нижнем регистре и цифры через дефис (billing, crm-2). Список существующих: todoc project list. | — | — |
| `project.layout_switch` | Первый проект в плоском датасете переключает раскладку на projects, и всё вне projects/ пропадает из окна по умолчанию. Сначала перенесите контент: todoc project migrate-flat --into <slug> (превью, затем --apply --if-hash). Осознанная смена без переноса — флаг --allow-layout-switch. | — | — |
| `project.not_found` | Такого проекта нет в projects/. Посмотрите todoc project list или создайте его: todoc project init <slug>. | — | — |
| `project.not_selected` | Запись в раскладке projects идёт в проект-фокус, а он не выбран. Выберите фокус: todoc project use <slug> --apply (или разово --project <slug>). Список проектов: todoc project list. | — | — |
| `project.out_of_scope` | Путь принадлежит проекту вне активного окна. Подключите его: todoc project add <slug> (превью, затем --apply), разово — флаг --project <slug> или --all-projects (только чтение). | — | — |
| `project.outside_projects` | В раскладке projects новые файлы создаются только внутри projects/<slug>/. Укажите путь внутри проекта или перенесите плоский контент: todoc project migrate-flat --into <slug>. | — | — |

## query

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `query.aggregate_overflow` | — | — | — |
| `query.invalid_file` | — | — | — |
| `query.namespace_mismatch` | Для doc_type используйте docs list (обзор по статусам, origin и полям) или docs search. Список объявленных типов даёт types list. | — | — |
| `query.no_records` | — | — | — |
| `query.unit_mismatch` | — | — | — |
| `query.unknown_metric` | — | — | — |
| `query.unknown_type` | Сверьте entity_type с объявленными типами через types list и повторите запрос. | — | — |

## queue

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `queue.attempt_open` | Зафиксируйте исход открытой попытки перед закрытием очереди. Не теряйте работающего внешнего исполнителя при паузе или отмене. | — | — |
| `queue.binding_changed` | Содержимое привязанного источника изменилось относительно закреплённого hash. Это предупреждение; перепроверьте источник и при необходимости обновите pin через edit. | — | — |
| `queue.binding_missing` | Ссылка привязки (based_on/procedure/origin) не найдена. Это предупреждение: готовность шагов не блокируется; обновите или удалите привязку через edit. | — | — |
| `queue.binding_unsupported` | Тип привязки не поддерживается текущей версией (например ссылка на скил вне SKILL.md или небезопасный путь). Привязка сохраняется как advisory и ничего не проверяет. | — | — |
| `queue.branch_unresolved` | Сначала завершите вопрос и явно выберите ветвь. Неразрешённая ветка не равна невыбранной. | — | — |
| `queue.bundle_conflict` | Пакет типа work_queue в датасете частичный или изменён. Установщик ничего не перезаписывает: сравните перечисленные файлы с пакетом и решите вручную. | — | — |
| `queue.bundle_path_invalid` | Папка типов в настройках датасета небезопасна для установки work_queue. Исправьте dataset.entity_types на относительный путь внутри .todoc. | — | — |
| `queue.confirmation_required` | Завершение или отмена очереди требует явного подтверждения человека с причиной. Не подставляйте подтверждение от имени пользователя. | — | — |
| `queue.conformance_unverified` | Соответствие не проверено: checker отсутствует. Mandatory-обязательство блокирует done; based_on не означает проверенное соответствие. | — | — |
| `queue.dependency_incomplete` | Завершите перечисленные зависимости. Порядок показа этапов не заменяет requires. | — | — |
| `queue.duplicate_id` | Задайте уникальные id этапов, рёбер, попыток, incidents и request_id receipts. Не переиспользуйте идентификатор прошлой попытки. | — | — |
| `queue.effect_unknown` | Внешний эффект прошлой попытки неизвестен или уже применён. Перед повтором передайте effect_resolution: not_applied с evidence или repeat_authorized от человека. | — | — |
| `queue.evidence_missing` | Для action/terminal нужны summary и локальный evidence. Для question нужны ответ, допустимая ветвь и зафиксированный автор решения. | — | — |
| `queue.execution_invalid` | Согласуйте текущий статус и attempts. Открытая попытка только одна и последняя; закрытая содержит finished_at и finished_by. | — | — |
| `queue.file_too_large` | Файл очереди превысил бы limits.max_file_bytes; ничего не записано и receipts не удаляются. Разделите работу на несколько очередей или явно увеличьте лимит в конфигурации датасета. | — | — |
| `queue.graph_branch_invalid` | Развилка требует question с mode и минимум двумя branch-рёбрами. Метки ветвей — данные, не исполняемые условия. | — | — |
| `queue.graph_component_invalid` | Укажите entry только у корней. Основная компонента содержит normal-корни, обработчик — ровно один on_error-корень. | — | — |
| `queue.graph_cycle` | Уберите обратное ребро. Для повторения успешной работы добавьте новый этап с repeat_of; не перезаписывайте прошлый результат. | — | — |
| `queue.graph_dangling` | Исправьте from/to ребра: оба этапа должны существовать в tree.nodes. | — | — |
| `queue.handler_unavailable` | Обработчик уже использован и повторно не запускается. Добавьте новый обработчик с repeat_of через queues edit и направьте инцидент туда решением route. | — | — |
| `queue.history_failed` | Событие истории не записано; файл очереди восстановлен до прежних байтов (committed=false). Проверьте .todoc/history и повторите preview/apply. | — | — |
| `queue.human_required` | Это решение принимает человек: ответ на вопрос ask_user, решение по инциденту awaiting_user/stopped или разрешение повтора. Передайте actor.kind=human только с реальным решением человека. | — | — |
| `queue.incident_invalid` | Не обходите ожидающее решение по ошибке изменением статуса. Сохраните исходную error/attempt и используйте явное решение incident. | — | — |
| `queue.incident_unresolved` | Разрешите сохранённый incident: вопрос пользователю, обработчик, безопасный retry или явный stop. Успех обработчика не завершает исходный этап. | — | — |
| `queue.index_failed` | Источники и событие истории уже сохранены (committed=true). Не повторяйте apply: выполните index rebuild --apply с тем же --root из next_actions. | — | — |
| `queue.install_failed` | Установка типа work_queue не записана (committed=false). Проверьте права и место на диске, затем запросите новый preview. | — | — |
| `queue.not_found` | Этап, инцидент, попытка или ребро с таким id не найдены в этой очереди. Проверьте id через queues read / steps list. | — | — |
| `queue.path_invalid` | Путь файла очереди небезопасен (вне DATA_ROOT, служебный компонент или symlink). Укажите относительный POSIX-путь внутри корня, например queues/<id>.json. | — | — |
| `queue.paused` | Очередь приостановлена. Перед новым стартом нужен явный resume; фактический итог уже начатой работы фиксируется отдельно. | — | — |
| `queue.plan_stale` | Очередь, её входы, evidence, control assets или корпус изменились после preview (или expected_revision устарел). Перечитайте очередь, сделайте новый preview с тем же request и примените новый plan_hash. | — | — |
| `queue.policy_invalid` | Route должен ссылаться на существующий корень on_error. Правила политики проверяются последовательно; их id должны быть уникальны. | — | — |
| `queue.precondition_failed` | Состояние изменилось или условие не выполнено: expected_status, attempt_id или завершённость обработчика. Перечитайте очередь, обновите payload и запросите новый preview. | — | — |
| `queue.receipt_invalid` | Receipts сохраняются без перезаписи: уникальные request_id/change_id и возрастающие revision не выше текущей revision очереди. | — | — |
| `queue.reference_changed` | Источник изменился относительно закреплённого hash. Проверьте изменения и подготовьте новый preview, не подтверждайте старый автоматически. | — | — |
| `queue.reference_invalid` | Используйте безопасный относительный путь без абсолютного диска, обратных слешей, dot-segments и служебных каталогов. | — | — |
| `queue.reference_missing` | Проверьте наличие источника ссылки и id этапа. Не заменяйте отсутствующее доказательство фиктивным успешным результатом. | — | — |
| `queue.reference_unsupported` | Источник или профиль ссылки не поддержан. Не объявляйте отсутствующий resolver или checker реализованным. | — | — |
| `queue.replan_required` | Результатом этапа уже воспользовались последующие шаги или этап начат. Не переписывайте прошлое: добавьте новые этапы с repeat_of через queues edit. | — | — |
| `queue.request_conflict` | Этот request_id уже использован с другим payload/планом, либо очередь или целевой файл уже существует. Для повтора отправьте тот же request с исходным plan_hash; для новой операции возьмите новый request_id. | — | — |
| `queue.request_invalid` | Запрос не соответствует схеме операции. Исправьте поле по указанному JSON Pointer и повторите preview. | — | — |
| `queue.required_incomplete` | Обязательный активный этап ещё не завершён либо его ветвь не разрешена. Отсутствие доступных шагов не означает готовность очереди. | — | — |
| `queue.rollback_failed` | Откат не выполнен: файл очереди был изменён посторонним автором во время записи. Посторонняя правка сохранена; проверьте пути из recovery_paths вручную, затем выполните validate и новый preview. | — | — |
| `queue.schema_invalid` | Исправьте структуру очереди по JSON Pointer диагностики; управляющие поля проверяются строго. Расширения храните только в props.extensions. | — | — |
| `queue.semantic_write_required` | Записи work_queue меняются только через todoc queues: generic records create/edit/status, docs edit, fix, revert, change apply и смена entity_type их не трогают. Для смысла используйте queues create/edit/status/steps …; удаления нет — отмена через queues status --set cancelled; вместо отката — queues history и новые этапы с repeat_of. Перенос файла без изменения байтов (docs move) разрешён. | — | — |
| `queue.step_inactive` | Этот этап принадлежит невыбранной ветви или ещё не активированному обработчику. Не помечайте его автоматически cancelled. | — | — |
| `queue.step_not_pending` | Этап не ожидает нового старта. Проверьте текущую попытку; повтор неуспешной работы должен сохранять её историю. | — | — |
| `queue.task_readonly` | task_ref только читается. Меняйте самостоятельную задачу её штатным интерфейсом, не через статус этапа очереди. | — | — |
| `queue.task_status_unknown` | Сверьте статус отдельной task с open/in_progress/done/cancelled. Не угадывайте соответствие неизвестного статуса. | — | — |
| `queue.terminal` | Очередь уже завершена или отменена. Новые попытки не начинаются; для позднего факта отменённой попытки предусмотрен отдельный report. | — | — |
| `queue.time_invalid` | Исправьте UTC-время: created/updated, начало/завершение попыток, incidents и решений должны сохранять хронологический порядок. | — | — |
| `queue.transition_invalid` | Такой переход для текущего состояния этапа или очереди не предусмотрен (таблица §4.3 плана очереди). Прочитайте queues status и выберите разрешённую операцию; во время паузы закрывайте попытку через report. | — | — |
| `queue.type_missing` | Тип work_queue не установлен в этом корне. Выполните preview установки типа очередей, проверьте план и примените его с --if-hash. | — | — |
| `queue.write_failed` | Запись файла очереди не удалась; изменения откатаны, событие истории не создано (committed=false). Устраните причину (права, место на диске) и повторите preview/apply. | — | — |

## read

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `read.changed` | Повтори исходную команду с первой страницы, чтобы использовать актуальный снимок датасета. | — | — |

## record

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `record.duplicate_id` | — | — | — |
| `record.invalid` | — | — | — |
| `record.invalid_input` | — | — | — |
| `record.invalid_json` | — | — | — |
| `record.missing_entity_type` | — | — | — |
| `record.missing_field` | — | — | — |
| `record.missing_id` | — | — | — |
| `record.not_found` | — | — | — |
| `record.schema_violation` | — | — | — |
| `record.target_exists` | — | — | — |
| `record.unknown_entity_type` | — | — | — |
| `record.unreadable_input` | — | — | — |
| `record.unsafe_path` | — | — | — |

## records

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `records.ambiguous_id` | — | — | — |
| `records.not_found` | — | — | — |
| `records.status_basis_unsupported` | — | — | — |
| `records.status_not_allowed` | — | — | — |

## relation

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `relation.dangling_target` | — | — | — |
| `relation.malformed` | — | — | — |
| `relation.missing_target` | — | — | — |
| `relation.unknown_type` | — | — | — |

## relations

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `relations.multiple_roots` | — | — | — |
| `relations.unknown_node` | Вершина --from не найдена. Передайте doc_id, путь документа от DATA_ROOT или record_id; найти id поможет docs search или docs list. | — | — |

## resolve

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `resolve.not_found` | — | — | — |

## session

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `session.invalid_mode` | — | — | — |
| `session.readonly` | — | — | — |

## skills

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `skills.bad_name` | name по стандарту Agent Skills: строчная латиница, цифры, дефисы, ≤64 символов, совпадает с папкой. | — | — |
| `skills.duplicate_name` | Имя скила должно быть уникальным во всём vault. Переименуйте один из скилов из диагностики. | — | — |
| `skills.empty_description` | Опишите скил одной строкой: что делает, когда применять, когда нет. | — | — |
| `skills.lock_invalid` | Lock-файл vault (.skill-manager/lock.json) битый или другой версии схемы. Восстановите его из git или удалите и повторите импорт с --adopt. | — | — |
| `skills.long_description` | description длиннее 1024 символов: перенесите детали в тело SKILL.md или references/. | — | — |
| `skills.missing_front_matter` | SKILL.md без читаемого front matter: добавьте блок --- с name и description (UTF-8, без многострочного YAML). | — | — |
| `skills.name_mismatch` | name должен совпадать с именем папки без префикса !. Переименуйте name или папку. | — | — |
| `skills.not_found` | Скил или хранилище не найдены. Посмотрите пути через skills tree --vault <vault> и передайте --path относительно vault. | — | — |
| `skills.path_exists` | Цель импорта уже существует: импорт не перезаписывает. Выберите другой --into или удалите папку вручную после ревью. | — | — |
| `skills.unsupported_source` | В источнике есть не обычный файл (сокет, устройство). Скопируйте только папку скила с обычными файлами. | — | — |
| `skills.update_conflict` | Файл скила изменён и локально, и в источнике — обновление ничего не записало. Сведите правки вручную, затем повторите preview. | — | — |

## source

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `source.duplicate_path` | — | — | — |
| `source.hash_mismatch` | — | — | — |
| `source.path_invalid` | — | — | — |
| `source.target_exists` | — | — | — |
| `source.target_reserved` | — | — | — |
| `source.target_symlink` | — | — | — |

## staleness

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `staleness.ack_unsupported` | — | — | — |
| `staleness.anchor_unresolved` | Цель якоря не найдена или не разбирается. Формы: путь, путь#/json/pointer, путь#section:Заголовок (или --section с одной целью). | — | — |
| `staleness.code_changed` | Документ называет файлы, изменённые в диапазоне коммитов, а сам не менялся: сверьте описание с кодом и обновите документ (или убедитесь, что он по-прежнему верен). | — | — |
| `staleness.dependency_outside_root` | Укажите в derived_from путь относительно DATA_ROOT; зависимости вне датасета не поддерживаются. | — | — |
| `staleness.git_range_invalid` | git не разрешил диапазон: передайте `БАЗА..HEAD` с существующей базой (ветка, тег или хэш коммита). | — | — |
| `staleness.git_unavailable` | `stale --git-range` работает только внутри рабочего дерева git с установленным git; без git используйте `stale` по якорям `derived_from`. | — | — |
| `staleness.not_document` | — | — | — |
| `staleness.nothing_to_reanchor` | Дрейфнувших разрешимых якорей нет: запись не нужна. Неразрешимые (удалённый файл, переименованный заголовок) — в unresolved, правятся вручную. | — | — |
| `staleness.owner_not_found` | — | — | — |
| `staleness.reanchor_ambiguous` | Старый якорь встречается во front matter не ровно один раз — автоматическая замена небезопасна. Оставьте одну строку с якорем или правьте вручную, новый якорь — stale --anchor. | — | — |
| `staleness.reanchor_unsupported` | --reanchor пишет только front matter markdown-владельца с закрытым блоком ---. JSON-запись правьте напрямую (records edit), якорь возьмите из stale --anchor. | — | — |

## state

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `state.file_unavailable` | — | — | — |
| `state.invalid_value` | — | — | — |
| `state.limit_exceeded` | — | — | — |
| `state.unknown_key` | — | — | — |

## status

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `status.basis_missing` | — | — | — |

## sync

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `sync.derived_view_blocked` | — | — | — |
| `sync.empty_path` | — | — | — |
| `sync.if_hash_multi_target` | — | — | — |
| `sync.internal_path` | — | — | — |
| `sync.preview_only` | Это предпросмотр: файлы, история и индекс не изменены. Чтобы финализировать правку (updated, история, индекс, валидация), повторите команду с --apply — она есть в next_actions. | — | — |
| `sync.root_path` | — | — | — |
| `sync.validation_failed` | — | — | — |

## tags

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `tags.invalid` | Набор тегов нарушает правило: 0–8 kebab-тегов, строки 2–32, [a-z0-9-], кириллица допустима. Исправьте --tags; запись не выполнялась. | — | — |
| `tags.mirror_record` | Цель — JSON-зеркало records/documents: теги живут в исходном документе. Повторите tags set с --id исходника из next_actions. | — | — |
| `tags.new_tag` | В наборе есть теги, которых ещё нет в базе (new_tags). Проверьте tags list --match <часть>: не плодите синонимы существующих тегов. | — | — |
| `tags.target_not_found` | Цель не найдена. Формы --id: doc:<id или путь>, record_id записи, folder:<путь> папки с валидным .config.json. Найти цель: docs list / records list. | — | — |

## temporal

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `temporal.invalid_instant` | — | — | — |

## trace

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `trace.invalid_filter` | Проверьте параметры фильтрации trace: даты --since/--until должны быть в формате ISO-8601 (since <= until), а --root и --global нельзя сочетать одновременно. | — | — |
| `trace.log_inside_data_root` | Укажите путь лога вне DATA_ROOT (по умолчанию используется ~/.local/state/todoc/logs/), чтобы не загрязнять репозиторий данных. | — | — |

## types

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `types.exists` | — | — | — |
| `types.prompt_missing` | — | — | — |
| `types.template_invalid` | — | — | — |
| `types.template_missing` | — | — | — |
| `types.unknown` | — | — | — |

## usage

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `usage.empty_filter` | В списке альтернатив через \| встретился пустой элемент. Укажите непустые значения без ведущих и завершающих \|. | — | — |
| `usage.error` | Проверьте синтаксис в справке команды. | — | — |
| `usage.invalid_cursor` | — | — | — |
| `usage.invalid_id` | Идентификатор изменения имеет вид change:<id>, где <id> — латиница, цифры, точка, дефис или подчёркивание. Пути, `..` и абсолютные пути недопустимы. | — | — |
| `usage.invalid_line_range` | — | — | — |
| `usage.missing_root` | Передайте --root с путём к датасету. | — | — |
| `usage.path_not_found` | Путь относителен DATA_ROOT и должен указывать на существующую папку датасета; проверьте путь через docs tree. | — | — |
| `usage.scope_conflict` | Путь или тип папки указывает на архив при активном --scope active. Передайте явно --scope archive или --scope all. | — | — |
| `usage.unknown_value` | Передано неизвестное значение фильтра (--dir-type или --scope). Сверьте список зарегистрированных типов через todoc types list --kind dir_type. | — | — |

## view

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `view.conflict` | — | — | — |
| `view.fallback` | — | — | — |

## write

| Код | Подсказка | Причина | Исправление |
|---|---|---|---|
| `write.busy` | Дождись завершения команды записи, затем заново получи preview и проверь его хеш. | — | — |
| `write.create_failed` | — | — | — |
| `write.hash_mismatch` | — | — | — |
| `write.history_failed` | Файл уже записан. Прочитай его по указанному пути и сравни хеш. Проверь журнал перед повтором команды. | — | — |
| `write.path_ignored` | Целевой путь исключён правилом .todocignore. Проверьте источник правила через todoc ignore check <path> или выберите активную папку датасета. | — | — |
| `write.target_exists` | — | — | — |
| `write.target_missing` | — | — | — |
