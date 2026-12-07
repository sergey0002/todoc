---
created: 2026-11-24
updated: 2026-12-07
id: doc:state-known-issues
title: "Состояние: известные проблемы"
doc_type: state_doc
status: active
lang: ru
repo_source: "docs/state/11-known-issues.md"
tags: [state, as-is, известные, состояние]
---

# 11. Реестр известных дефектов

Ниже статусы из `docs list --type bug_report` на момент обновления документации.
Даты, доказательства и условия закрытия хранятся в репортах. BUG‑022 закрыт
после проверки общего обзора и пагинации.

```bash
todoc --root demo docs list --type bug_report --fields id,path,title,status
todoc --root demo docs list --type bug_report --status 'open|triaged|in_progress' --status-missing
```

| Репорт | Статус в датасете |
|---|---|
| [BUG-001: Явный doc_type без fm-правила резолвится в unknown](../bugs/archive/bug-001--явный-doc_type-без-fm-правила-резолвится-в-unknown.md) | fixed |
| [BUG-002: change open создаёт файлы с doc_type note без правила — резолвится в unknown](../bugs/archive/bug-002--change-open-создаёт-файлы-с-doc_type-note-без-правила---резолвится-в-unknown.md) | fixed |
| [BUG-003: Счётчики демо в README разошлись с фактом](../bugs/archive/bug-003--счётчики-демо-в-readme-разошлись-с-фактом.md) | fixed |
| [BUG-004: docs edit не умеет вставку и удаление строк](../bugs/archive/bug-004--docs-edit-не-умеет-вставку-и-удаление-строк.md) | fixed |
| [BUG-005: docs read --section игнорирует --budget](../bugs/archive/bug-005--docs-read---section-игнорирует---budget.md) | fixed |
| [BUG-006: docs new создаёт кириллические имена файлов из кириллического заголовка](../bugs/archive/bug-006--docs-new-создаёт-кириллические-имена-файлов-из-кириллического-заголовка.md) | fixed |
| [BUG-007: linkcheck из DoD планов не существует как команда CLI](../bugs/archive/bug-007--linkcheck-command-missing.md) | fixed |
| [BUG-008: skills tree показывает счётчик только собственных скилов раздела](../bugs/archive/bug-008--skills-tree-section-count-own-only.md) | fixed |
| [BUG-009: docs suggest нормирует score к максимуму — единственный кандидат всегда 1.0](../bugs/archive/bug-009--suggest-score-normalized-to-max.md) | fixed |
| [BUG-010: диагностика конфигов без location при unicode-escape ключе](../bugs/archive/bug-010--config-location-unicode-escape.md) | fixed |
| [BUG-011: дрейф derived_from при смене статуса/тела исходника требует ручного ре-анкоринга](../bugs/archive/bug-011-dreyf-derived-from-pri-smene-statusa-tela-ishodnika-trebuet-ruchnogo-re-ankoringa.md) | fixed |
| [BUG-012: history-ревизии мутирующих команд загрязняют git-статус](../bugs/archive/bug-012-history-revizii-mutiruyuschih-komand-zagryaznyayut-git-status.md) | fixed |
| [BUG-013: неоднородные id и output-контракты — резолв идентификатора требует ручного grep](../bugs/archive/bug-013-neodnorodnye-id-i-output-kontrakty-rezolv-identifikatora-trebuet-ruchnogo-grep.md) | fixed |
| [BUG-014: docs edit --preview не показывает нумерацию результата](../bugs/archive/bug-014-docs-edit-preview-ne-pokazyvaet-numeraciyu-rezultata.md) | fixed |
| [BUG-015: YAML-lite front matter не обрабатывает backslash-escape кавычек](../bugs/archive/bug-015-yaml-lite-front-matter-ne-obrabatyvaet-backslash-escape-kavychek.md) | fixed |
| [BUG-016: фильтры records query не документированы в справках](../bugs/archive/bug-016-filtry-records-query-ne-dokumentirovany-v-spravkah.md) | fixed |
| [BUG-017: docs tree молча усекает дерево до 50 папок и 50 документов без truncated](../bugs/archive/bug-017-docs-tree-silent-truncation.md) | fixed |
| [BUG-018: docs read без --section игнорирует --budget](../bugs/archive/bug-018-docs-read-full-ignores-budget.md) | fixed |
| [BUG-019: docs search с пустым --query возвращает ok:true и total 0](../bugs/archive/bug-019-docs-search-empty-query.md) | fixed |
| [BUG-020: records list по doc_type возвращает пустой успех вместо диагностики неймспейса](../bugs/archive/bug-020-records-list-wrong-namespace.md) | fixed |
| [BUG-021: usage-ошибки CLI не содержат suggested_fixes и guidance](../bugs/archive/bug-021-usage-errors-without-guidance.md) | fixed |
| [BUG-022: нет обзорной выборки по типу документа](../bugs/archive/bug-022-no-type-overview-query.md) | fixed |
| [BUG-023: CLI недоступен из харнеса — нет venv и entrypoint](../bugs/bug-023-cli-not-reachable-from-harness.md) | open |
| [BUG-024: индекс демо зашумлён 51 unknown-документом скилов, .todocignore отсутствует](../bugs/archive/bug-024-skills-noise-no-todocignore.md) | fixed |
| [BUG-025: решение плана об отложенной идее не связано с самой идеей](../bugs/archive/bug-025-idea-plan-deferral-unlinked.md) | fixed |
| [BUG-026: doctor --scope environment рапортует pass без проверки окружения](../bugs/archive/bug-026-doctor-environment-checks-hardcoded-pass.md) | fixed |
| [BUG-027: skills tree падает traceback на vault с SKILL.md в корне](../bugs/archive/bug-027-skills-tree-crash-on-root-skill-md.md) | fixed |
| [BUG-028: нет runtime-контракта для Windows/WSL-харнесса — пути и кодировка](../bugs/bug-028-no-runtime-contract-for-windows-wsl-harness.md) | open |
| [BUG-029: два хранилища скилов без единой команды обзора](../bugs/archive/bug-029-two-skill-stores-no-unified-listing.md) | fixed |
| [BUG-030: UnicodeEncodeError на Windows при выводе JSON/table с не-ASCII символами](../bugs/bug-030-unicode-encode-error-windows-stdout.md) | open |
| [BUG-031: Тест test_open_reports_path_and_status падает на Windows из-за разделителей путей](../bugs/bug-031-windows-path-separator-test-failure.md) | open |
| [BUG-032: CLI возвращает Windows-пути с backslash в JSON вместо POSIX](../bugs/bug-032-cli-returns-windows-paths-with-backslash.md) | open |
| [BUG-033: History revert не сохраняет line endings (CRLF на Windows)](../bugs/bug-033-history-revert-line-endings-windows.md) | open |
| [BUG-034: change apply пишет за пределы DATA_ROOT по target дельты](../bugs/archive/bug-034-change-apply-target-outside-root.md) | fixed |
| [BUG-034: Тесты истории падают на Windows из-за chmod и line endings](../bugs/bug-034-history-tests-windows-chmod-line-endings.md) | open |
| [BUG-035: history show/diff/blame читают файлы вне DATA_ROOT по --path](../bugs/archive/bug-035-history-path-outside-root.md) | fixed |
| [BUG-035: DUPLICATE of BUG-027: skills tree падает при наличии SKILL.md в корне vault](../bugs/archive/bug-035-skills-tree-crash-root-skill-md.md) | duplicate |
| [BUG-036: skills import --into выходит за пределы DATA_ROOT](../bugs/archive/bug-036-skills-import-outside-root.md) | fixed |
| [BUG-037: глобальный --output игнорируется подкомандами](../bugs/archive/bug-037-global-output-ignored.md) | fixed |
| [BUG-038: records read --view с неизвестным именем молча возвращает всю запись](../bugs/archive/bug-038-records-read-unknown-view.md) | fixed |
| [BUG-039: records aggregate без --type молча выбирает тип workout](../bugs/archive/bug-039-records-aggregate-hidden-default.md) | fixed |
| [BUG-040: skills read падает traceback на некорректном --line-range и принимает --budget -1](../bugs/archive/bug-040-skills-read-invalid-range.md) | fixed |
| [BUG-041: records list --until/--relation фильтруют после limit — total и truncated врут](../bugs/archive/bug-041-records-list-post-limit-filters.md) | fixed |
| [BUG-042: records query падает traceback на некорректном QuerySpec](../bugs/archive/bug-042-records-query-invalid-spec.md) | fixed |
| [BUG-043: docs read --line-range вне файла возвращает пустой успех](../bugs/archive/bug-043-docs-read-line-range-out-of-bounds.md) | fixed |
| [BUG-044: status отдаёт next_actions с ключами action/reason вместо argv/purpose](../bugs/archive/bug-044-status-next-actions-contract.md) | fixed |
| [BUG-045: docs search --budget не ограничивает ответ — считается только текст сниппета](../bugs/archive/bug-045-docs-search-budget-not-honest.md) | fixed |
| [BUG-046: fix --apply заменяет первое вхождение цели в тексте, а не сломанную ссылку](../bugs/archive/bug-046-fix-applies-wrong-occurrence.md) | fixed |
| [BUG-047: Неверная форма target отношения обрушает валидацию](../bugs/archive/bug-047-malformed-relation-target.md) | fixed |
| [BUG-048: Поиск падает на файле с невалидным UTF-8](../bugs/archive/bug-048-invalid-utf8-search-crash.md) | fixed |
| [BUG-049: Preview правки одобряет неисполнимый патч](../bugs/archive/bug-049-edit-preview-invalid-ops.md) | fixed |
| [BUG-050: Нулевой limit зацикливает курсор поиска](../bugs/archive/bug-050-zero-limit-search-cursor.md) | fixed |
| [BUG-051: Конкурентное создание нарушает гарантию create-only](../bugs/archive/bug-051-create-only-concurrent-overwrite.md) | fixed |
| [BUG-052: Сбой rename при публикации уничтожает предыдущий снимок индекса](../bugs/archive/bug-052-index-publish-loses-snapshot.md) | fixed |
| [BUG-053: Контрактные тесты пропускают вложенные команды flow](../bugs/archive/bug-053-contract-tests-missing-nested-leaves.md) | fixed |
| [BUG-054: Актуальная справка описывает отменённое поведение поиска и CSV](../bugs/archive/bug-054-current-docs-search-csv-drift.md) | fixed |
| [BUG-055: Неизвестный --type/--within в docs search даёт тихий пустой результат](../bugs/archive/bug-055-unknown-search-filter-silent-empty.md) | fixed |
| [BUG-056: Нет CLI-команды для списка тегов и фильтра записей по тегу](../bugs/archive/bug-056-no-tag-listing-or-record-filter.md) | fixed |
| [BUG-057: Обзор открытых баг-репортов не получается одной командой](../bugs/archive/bug-057-open-bugs-list-not-discoverable.md) | fixed |
| [BUG-058: Инструкции и маршрутизация скилов не выводят на обзор статусов](../bugs/archive/bug-058-routing-docs-gap.md) | fixed |
| [BUG-059: tools/refresh_demo_state.py не запускается и расходится с demo-копиями](../bugs/archive/bug-059-refresh-demo-state-broken.md) | fixed |
| [BUG-060: docs list --status не принимает альтернативы через pipe](../bugs/archive/bug-060-status-filter-pipe-rejected.md) | fixed |
| [BUG-064: usage.missing_root отдаёт exit 3 вместо обещанных 2](../bugs/archive/bug-064-missing-root-exit-code.md) | fixed |
| [BUG-065: change_id без валидации грамматики](../bugs/archive/bug-065-change-id-grammar.md) | fixed |
| [BUG-066: derived_from читает файлы вне DATA_ROOT без проверки границы](../bugs/archive/bug-066-derived-from-outside-root.md) | fixed |
| [BUG-067: stale --ack перезаписывает CRLF и завершающий newline тела](../bugs/archive/bug-067-stale-ack-line-endings.md) | fixed |
| [BUG-068: docs read без --fields отдаёт все headings вне бюджета — шапка плана стоит 9-13 КБ при --budget 120](../bugs/archive/bug-068-docs-read-headings-bypass-budget.md) | fixed |
| [BUG-069: нет обзора планов и идей с признаком реализации — статусы типов несравнимы, after_plan без status](../bugs/archive/bug-069-no-plans-ideas-implementation-overview.md) | fixed |
| [BUG-070: план docs move доверяет неточным координатам ссылок](../bugs/archive/bug-070-move-link-spans.md) | fixed |
| [BUG-071: план docs move не задаёт безопасную историю удаления и отката](../bugs/archive/bug-071-move-history-transaction-contract.md) | fixed |
| [BUG-072: план docs move может скрыть старый дрейф зависимостей](../bugs/archive/bug-072-move-provenance-reanchoring.md) | fixed |
| [BUG-073: план docs move не связывает preview со всем прочитанным корпусом](../bugs/archive/bug-073-move-review-readset.md) | fixed |
| [BUG-074: проверки плана docs move содержат неверные фикстуры и несовместимый миграционный шов](../bugs/archive/bug-074-move-plan-execution-fixtures.md) | fixed |
| [BUG-075: В плане очереди отсутствует политика маршрутизации ошибок](../bugs/archive/bug-075-queue-error-policy.md) | fixed |
| [BUG-076: В плане очереди недоопределены ветвления и согласованность статусов](../bugs/archive/bug-076-queue-state-and-branches.md) | fixed |
| [BUG-077: Preview и replay очереди имеют противоречивые предусловия](../bugs/archive/bug-077-queue-preview-replay.md) | fixed |
| [BUG-078: Установка типа и generic writers не имеют полного безопасного маршрута](../bugs/archive/bug-078-queue-install-and-generic-bypass.md) | fixed |
| [BUG-079: Общий commit и queue history спланированы без достаточного API контракта](../bugs/archive/bug-079-queue-history-and-commit-contract.md) | fixed |
| [BUG-080: коды ошибок skills.* и attach.exists не описаны в guidance-каталоге](../bugs/archive/bug-080-skills-error-codes-missing-guidance.md) | fixed |
| [BUG-081: логика skills tree/read/attach/import осталась в cli.py](../bugs/archive/bug-081-skills-handlers-not-extracted-from-cli.md) | fixed |
| [BUG-082: план skill-manager расходится с CLI-архитектурой после рефакторинга (контракт, слои, стандарт имён)](../../skill-manager/bugs/archive/bug-082-skill-manager-plan-stale-vs-cli-architecture.md) | fixed |
| [BUG-083: skills tree --depth прячет скилы вместо сворачивания разделов](../bugs/archive/bug-083-skills-tree-depth-hides-sections.md) | fixed |
| [BUG-084: повторный ключ front matter молча перекрывается — validate не предупреждает, первое значение теряется](../bugs/archive/bug-084-duplicate-front-matter-key-silent.md) | fixed |
| [BUG-085: docs new из шаблона agent_skill даёт второй front matter в теле — name и description скила теряются](../bugs/archive/bug-085-template-front-matter-duplicated.md) | fixed |
| [DESIGN-Q01: терминальный статус записи — guard процедурный, движок молчит](../bugs/archive/design-q01-terminalnyy-status-zapisi-guard-procedurnyy-dvizhok-molchit.md) | fixed |
| [DESIGN-Q02: review-first двойной вызов — стоимость для агента против контроля](../bugs/archive/design-q02-review-first-dvoynoy-vyzov-stoimost-dlya-agenta-protiv-kontrolya.md) | fixed |
| [BUG-001: Явный doc_type без fm-правила резолвится в unknown](../records/documents/bug-001-fm-doc-type-unknown.json) | поле отсутствует |
| [BUG-002: change open создаёт файлы с doc_type note без правила — резолвится в unknown](../records/documents/bug-002-change-open-note-unknown.json) | поле отсутствует |
| [BUG-003: Счётчики демо в README разошлись с фактом](../records/documents/bug-003-readme-counters-stale.json) | поле отсутствует |
| [BUG-004: docs edit не умеет вставку и удаление строк](../records/documents/bug-004-docs-edit-line-ops.json) | поле отсутствует |
| [BUG-005: docs read --section игнорирует --budget](../records/documents/bug-005-section-ignores-budget.json) | поле отсутствует |
| [BUG-006: docs new создаёт кириллические имена файлов из кириллического заголовка](../records/documents/bug-006-cyrillic-slug-docs-new.json) | поле отсутствует |
| [BUG-007: linkcheck из DoD планов не существует как команда CLI:friction, token_overrun:1500](../records/documents/bug-007-linkcheck-command-missing.json) | поле отсутствует |
| [BUG-008: skills tree показывает счётчик только собственных скилов раздела:friction:400](../records/documents/bug-008-skills-tree-section-count-own-only.json) | поле отсутствует |
| [BUG-009: docs suggest нормирует score к максимуму — единственный кандидат всегда 1.0:friction:300](../records/documents/bug-009-suggest-score-normalized-to-max.json) | поле отсутствует |
| [BUG-010: диагностика конфигов без location при unicode-escape ключе:friction:300](../records/documents/bug-010-config-location-unicode-escape.json) | поле отсутствует |
| [BUG-011: дрейф derived_from при смене статуса/тела исходника требует ручного ре-анкоринга](../records/documents/bug-011-derived-from-drift-reanchoring.json) | поле отсутствует |
| [BUG-012: history-ревизии мутирующих команд загрязняют git-статус](../records/documents/bug-012-history-journal-git-pollution.json) | поле отсутствует |
| [BUG-013: неоднородные id и output-контракты — резолв идентификатора требует ручного grep](../records/documents/bug-013-id-resolve-output-contracts.json) | поле отсутствует |
| [BUG-014: docs edit --preview не показывает нумерацию результата](../records/documents/bug-014-edit-preview-no-line-numbers.json) | поле отсутствует |
| [BUG-015: YAML-lite front matter не обрабатывает backslash-escape кавычек](../records/documents/bug-015-yaml-lite-quote-escape.json) | поле отсутствует |
| [BUG-016: фильтры records query не документированы в справках](../records/documents/bug-016-query-filters-undocumented.json) | поле отсутствует |
| [DESIGN-Q01: терминальный статус записи — guard процедурный, движок молчит (дизайн-вопрос)](../records/documents/design-q01-terminal-status-guard.json) | поле отсутствует |
| [DESIGN-Q02: review-first двойной вызов — стоимость для агента против контроля (дизайн-вопрос)](../records/documents/design-q02-review-first-cost.json) | поле отсутствует |

[Запись диагностик](06-validation-and-diagnostics.md) · [Связанные работы](16-leftovers-report.md)
