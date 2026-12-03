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
| [BUG-001: Явный doc_type без fm-правила резолвится в unknown](../../demo/bugs/bug-001--явный-doc_type-без-fm-правила-резолвится-в-unknown.md) | fixed |
| [BUG-002: change open создаёт файлы с doc_type note без правила — резолвится в unknown](../../demo/bugs/bug-002--change-open-создаёт-файлы-с-doc_type-note-без-правила---резолвится-в-unknown.md) | fixed |
| [BUG-003: Счётчики демо в README разошлись с фактом](../../demo/bugs/bug-003--счётчики-демо-в-readme-разошлись-с-фактом.md) | fixed |
| [BUG-004: docs edit не умеет вставку и удаление строк](../../demo/bugs/bug-004--docs-edit-не-умеет-вставку-и-удаление-строк.md) | fixed |
| [BUG-005: docs read --section игнорирует --budget](../../demo/bugs/bug-005--docs-read---section-игнорирует---budget.md) | fixed |
| [BUG-006: docs new создаёт кириллические имена файлов из кириллического заголовка](../../demo/bugs/bug-006--docs-new-создаёт-кириллические-имена-файлов-из-кириллического-заголовка.md) | fixed |
| [BUG-007: linkcheck из DoD планов не существует как команда CLI](../../demo/bugs/bug-007--linkcheck-command-missing.md) | fixed |
| [BUG-008: skills tree показывает счётчик только собственных скилов раздела](../../demo/bugs/bug-008--skills-tree-section-count-own-only.md) | fixed |
| [BUG-009: docs suggest нормирует score к максимуму — единственный кандидат всегда 1.0](../../demo/bugs/bug-009--suggest-score-normalized-to-max.md) | fixed |
| [BUG-010: диагностика конфигов без location при unicode-escape ключе](../../demo/bugs/bug-010--config-location-unicode-escape.md) | fixed |
| [BUG-011: дрейф derived_from при смене статуса/тела исходника требует ручного ре-анкоринга](../../demo/bugs/bug-011-dreyf-derived-from-pri-smene-statusa-tela-ishodnika-trebuet-ruchnogo-re-ankoringa.md) | fixed |
| [BUG-012: history-ревизии мутирующих команд загрязняют git-статус](../../demo/bugs/bug-012-history-revizii-mutiruyuschih-komand-zagryaznyayut-git-status.md) | fixed |
| [BUG-013: неоднородные id и output-контракты — резолв идентификатора требует ручного grep](../../demo/bugs/bug-013-neodnorodnye-id-i-output-kontrakty-rezolv-identifikatora-trebuet-ruchnogo-grep.md) | fixed |
| [BUG-014: docs edit --preview не показывает нумерацию результата](../../demo/bugs/bug-014-docs-edit-preview-ne-pokazyvaet-numeraciyu-rezultata.md) | fixed |
| [BUG-015: YAML-lite front matter не обрабатывает backslash-escape кавычек](../../demo/bugs/bug-015-yaml-lite-front-matter-ne-obrabatyvaet-backslash-escape-kavychek.md) | fixed |
| [BUG-016: фильтры records query не документированы в справках](../../demo/bugs/bug-016-filtry-records-query-ne-dokumentirovany-v-spravkah.md) | fixed |
| [BUG-017: docs tree молча усекает дерево до 50 папок и 50 документов без truncated](../../demo/bugs/bug-017-docs-tree-silent-truncation.md) | fixed |
| [BUG-018: docs read без --section игнорирует --budget](../../demo/bugs/bug-018-docs-read-full-ignores-budget.md) | fixed |
| [BUG-019: docs search с пустым --query возвращает ok:true и total 0](../../demo/bugs/bug-019-docs-search-empty-query.md) | fixed |
| [BUG-020: records list по doc_type возвращает пустой успех вместо диагностики неймспейса](../../demo/bugs/bug-020-records-list-wrong-namespace.md) | fixed |
| [BUG-021: usage-ошибки CLI не содержат suggested_fixes и guidance](../../demo/bugs/bug-021-usage-errors-without-guidance.md) | fixed |
| [BUG-022: нет обзорной выборки по типу документа](../../demo/bugs/bug-022-no-type-overview-query.md) | fixed |
| [BUG-023: CLI недоступен из харнеса — нет venv и entrypoint](../../demo/bugs/bug-023-cli-not-reachable-from-harness.md) | open |
| [BUG-024: индекс демо зашумлён 51 unknown-документом скилов, .todocignore отсутствует](../../demo/bugs/bug-024-skills-noise-no-todocignore.md) | fixed |
| [BUG-025: решение плана об отложенной идее не связано с самой идеей](../../demo/bugs/bug-025-idea-plan-deferral-unlinked.md) | fixed |
| [BUG-026: doctor --scope environment рапортует pass без проверки окружения](../../demo/bugs/bug-026-doctor-environment-checks-hardcoded-pass.md) | fixed |
| [BUG-027: skills tree падает traceback на vault с SKILL.md в корне](../../demo/bugs/bug-027-skills-tree-crash-on-root-skill-md.md) | fixed |
| [BUG-028: нет runtime-контракта для Windows/WSL-харнесса — пути и кодировка](../../demo/bugs/bug-028-no-runtime-contract-for-windows-wsl-harness.md) | open |
| [BUG-029: два хранилища скилов без единой команды обзора](../../demo/bugs/bug-029-two-skill-stores-no-unified-listing.md) | fixed |
| [BUG-030: UnicodeEncodeError на Windows при выводе JSON/table с не-ASCII символами](../../demo/bugs/bug-030-unicode-encode-error-windows-stdout.md) | open |
| [BUG-031: Тест test_open_reports_path_and_status падает на Windows из-за разделителей путей](../../demo/bugs/bug-031-windows-path-separator-test-failure.md) | open |
| [BUG-032: CLI возвращает Windows-пути с backslash в JSON вместо POSIX](../../demo/bugs/bug-032-cli-returns-windows-paths-with-backslash.md) | open |
| [BUG-033: History revert не сохраняет line endings (CRLF на Windows)](../../demo/bugs/bug-033-history-revert-line-endings-windows.md) | open |
| [BUG-034: change apply пишет за пределы DATA_ROOT по target дельты](../../demo/bugs/bug-034-change-apply-target-outside-root.md) | fixed |
| [BUG-034: Тесты истории падают на Windows из-за chmod и line endings](../../demo/bugs/bug-034-history-tests-windows-chmod-line-endings.md) | open |
| [BUG-035: history show/diff/blame читают файлы вне DATA_ROOT по --path](../../demo/bugs/bug-035-history-path-outside-root.md) | fixed |
| [BUG-035: DUPLICATE of BUG-027: skills tree падает при наличии SKILL.md в корне vault](../../demo/bugs/bug-035-skills-tree-crash-root-skill-md.md) | duplicate |
| [BUG-036: skills import --into выходит за пределы DATA_ROOT](../../demo/bugs/bug-036-skills-import-outside-root.md) | fixed |
| [BUG-037: глобальный --output игнорируется подкомандами](../../demo/bugs/bug-037-global-output-ignored.md) | fixed |
| [BUG-038: records read --view с неизвестным именем молча возвращает всю запись](../../demo/bugs/bug-038-records-read-unknown-view.md) | fixed |
| [BUG-039: records aggregate без --type молча выбирает тип workout](../../demo/bugs/bug-039-records-aggregate-hidden-default.md) | fixed |
| [BUG-040: skills read падает traceback на некорректном --line-range и принимает --budget -1](../../demo/bugs/bug-040-skills-read-invalid-range.md) | fixed |
| [BUG-041: records list --until/--relation фильтруют после limit — total и truncated врут](../../demo/bugs/bug-041-records-list-post-limit-filters.md) | fixed |
| [BUG-042: records query падает traceback на некорректном QuerySpec](../../demo/bugs/bug-042-records-query-invalid-spec.md) | fixed |
| [BUG-043: docs read --line-range вне файла возвращает пустой успех](../../demo/bugs/bug-043-docs-read-line-range-out-of-bounds.md) | fixed |
| [BUG-044: status отдаёт next_actions с ключами action/reason вместо argv/purpose](../../demo/bugs/bug-044-status-next-actions-contract.md) | fixed |
| [BUG-045: docs search --budget не ограничивает ответ — считается только текст сниппета](../../demo/bugs/bug-045-docs-search-budget-not-honest.md) | fixed |
| [BUG-046: fix --apply заменяет первое вхождение цели в тексте, а не сломанную ссылку](../../demo/bugs/bug-046-fix-applies-wrong-occurrence.md) | fixed |
| [BUG-047: Неверная форма target отношения обрушает валидацию](../../demo/bugs/bug-047-malformed-relation-target.md) | fixed |
| [BUG-048: Поиск падает на файле с невалидным UTF-8](../../demo/bugs/bug-048-invalid-utf8-search-crash.md) | fixed |
| [BUG-049: Preview правки одобряет неисполнимый патч](../../demo/bugs/bug-049-edit-preview-invalid-ops.md) | fixed |
| [BUG-050: Нулевой limit зацикливает курсор поиска](../../demo/bugs/bug-050-zero-limit-search-cursor.md) | fixed |
| [BUG-051: Конкурентное создание нарушает гарантию create-only](../../demo/bugs/bug-051-create-only-concurrent-overwrite.md) | fixed |
| [BUG-052: Сбой rename при публикации уничтожает предыдущий снимок индекса](../../demo/bugs/bug-052-index-publish-loses-snapshot.md) | fixed |
| [BUG-053: Контрактные тесты пропускают вложенные команды flow](../../demo/bugs/bug-053-contract-tests-missing-nested-leaves.md) | fixed |
| [BUG-054: Актуальная справка описывает отменённое поведение поиска и CSV](../../demo/bugs/bug-054-current-docs-search-csv-drift.md) | fixed |
| [BUG-055: Неизвестный --type/--within в docs search даёт тихий пустой результат](../../demo/bugs/bug-055-unknown-search-filter-silent-empty.md) | fixed |
| [BUG-056: Нет CLI-команды для списка тегов и фильтра записей по тегу](../../demo/bugs/bug-056-no-tag-listing-or-record-filter.md) | fixed |
| [BUG-057: Обзор открытых баг-репортов не получается одной командой](../../demo/bugs/bug-057-open-bugs-list-not-discoverable.md) | fixed |
| [BUG-058: Инструкции и маршрутизация скилов не выводят на обзор статусов](../../demo/bugs/bug-058-routing-docs-gap.md) | fixed |
| [BUG-059: tools/refresh_demo_state.py не запускается и расходится с demo-копиями](../../demo/bugs/bug-059-refresh-demo-state-broken.md) | fixed |
| [BUG-060: docs list --status не принимает альтернативы через pipe](../../demo/bugs/bug-060-status-filter-pipe-rejected.md) | fixed |
| [BUG-064: usage.missing_root отдаёт exit 3 вместо обещанных 2](../../demo/bugs/bug-064-missing-root-exit-code.md) | fixed |
| [BUG-065: change_id без валидации грамматики](../../demo/bugs/bug-065-change-id-grammar.md) | fixed |
| [BUG-066: derived_from читает файлы вне DATA_ROOT без проверки границы](../../demo/bugs/bug-066-derived-from-outside-root.md) | fixed |
| [BUG-067: stale --ack перезаписывает CRLF и завершающий newline тела](../../demo/bugs/bug-067-stale-ack-line-endings.md) | fixed |
| [BUG-068: docs read без --fields отдаёт все headings вне бюджета — шапка плана стоит 9-13 КБ при --budget 120](../../demo/bugs/bug-068-docs-read-headings-bypass-budget.md) | fixed |
| [BUG-069: нет обзора планов и идей с признаком реализации — статусы типов несравнимы, after_plan без status](../../demo/bugs/bug-069-no-plans-ideas-implementation-overview.md) | fixed |
| [BUG-070: план docs move доверяет неточным координатам ссылок](../../demo/bugs/bug-070-move-link-spans.md) | fixed |
| [BUG-071: план docs move не задаёт безопасную историю удаления и отката](../../demo/bugs/bug-071-move-history-transaction-contract.md) | fixed |
| [BUG-072: план docs move может скрыть старый дрейф зависимостей](../../demo/bugs/bug-072-move-provenance-reanchoring.md) | fixed |
| [BUG-073: план docs move не связывает preview со всем прочитанным корпусом](../../demo/bugs/bug-073-move-review-readset.md) | fixed |
| [BUG-074: проверки плана docs move содержат неверные фикстуры и несовместимый миграционный шов](../../demo/bugs/bug-074-move-plan-execution-fixtures.md) | fixed |
| [BUG-075: В плане очереди отсутствует политика маршрутизации ошибок](../../demo/bugs/bug-075-queue-error-policy.md) | fixed |
| [BUG-076: В плане очереди недоопределены ветвления и согласованность статусов](../../demo/bugs/bug-076-queue-state-and-branches.md) | fixed |
| [BUG-077: Preview и replay очереди имеют противоречивые предусловия](../../demo/bugs/bug-077-queue-preview-replay.md) | fixed |
| [BUG-078: Установка типа и generic writers не имеют полного безопасного маршрута](../../demo/bugs/bug-078-queue-install-and-generic-bypass.md) | fixed |
| [BUG-079: Общий commit и queue history спланированы без достаточного API контракта](../../demo/bugs/bug-079-queue-history-and-commit-contract.md) | fixed |
| [BUG-080: коды ошибок skills.* и attach.exists не описаны в guidance-каталоге](../../demo/bugs/bug-080-skills-error-codes-missing-guidance.md) | fixed |
| [BUG-081: логика skills tree/read/attach/import осталась в cli.py](../../demo/bugs/bug-081-skills-handlers-not-extracted-from-cli.md) | fixed |
| [BUG-082: план skill-manager расходится с CLI-архитектурой после рефакторинга (контракт, слои, стандарт имён)](../../demo/bugs/bug-082-skill-manager-plan-stale-vs-cli-architecture.md) | fixed |
| [BUG-083: skills tree --depth прячет скилы вместо сворачивания разделов](../../demo/bugs/bug-083-skills-tree-depth-hides-sections.md) | fixed |
| [BUG-084: повторный ключ front matter молча перекрывается — validate не предупреждает, первое значение теряется](../../demo/bugs/bug-084-duplicate-front-matter-key-silent.md) | fixed |
| [BUG-085: docs new из шаблона agent_skill даёт второй front matter в теле — name и description скила теряются](../../demo/bugs/bug-085-template-front-matter-duplicated.md) | fixed |
| [DESIGN-Q01: терминальный статус записи — guard процедурный, движок молчит](../../demo/bugs/design-q01-terminalnyy-status-zapisi-guard-procedurnyy-dvizhok-molchit.md) | fixed |
| [DESIGN-Q02: review-first двойной вызов — стоимость для агента против контроля](../../demo/bugs/design-q02-review-first-dvoynoy-vyzov-stoimost-dlya-agenta-protiv-kontrolya.md) | fixed |
| [BUG-001: Явный doc_type без fm-правила резолвится в unknown](../../demo/records/documents/bug-001-fm-doc-type-unknown.json) | поле отсутствует |
| [BUG-002: change open создаёт файлы с doc_type note без правила — резолвится в unknown](../../demo/records/documents/bug-002-change-open-note-unknown.json) | поле отсутствует |
| [BUG-003: Счётчики демо в README разошлись с фактом](../../demo/records/documents/bug-003-readme-counters-stale.json) | поле отсутствует |
| [BUG-004: docs edit не умеет вставку и удаление строк](../../demo/records/documents/bug-004-docs-edit-line-ops.json) | поле отсутствует |
| [BUG-005: docs read --section игнорирует --budget](../../demo/records/documents/bug-005-section-ignores-budget.json) | поле отсутствует |
| [BUG-006: docs new создаёт кириллические имена файлов из кириллического заголовка](../../demo/records/documents/bug-006-cyrillic-slug-docs-new.json) | поле отсутствует |
| [BUG-007: linkcheck из DoD планов не существует как команда CLI:friction, token_overrun:1500](../../demo/records/documents/bug-007-linkcheck-command-missing.json) | поле отсутствует |
| [BUG-008: skills tree показывает счётчик только собственных скилов раздела:friction:400](../../demo/records/documents/bug-008-skills-tree-section-count-own-only.json) | поле отсутствует |
| [BUG-009: docs suggest нормирует score к максимуму — единственный кандидат всегда 1.0:friction:300](../../demo/records/documents/bug-009-suggest-score-normalized-to-max.json) | поле отсутствует |
| [BUG-010: диагностика конфигов без location при unicode-escape ключе:friction:300](../../demo/records/documents/bug-010-config-location-unicode-escape.json) | поле отсутствует |
| [BUG-011: дрейф derived_from при смене статуса/тела исходника требует ручного ре-анкоринга](../../demo/records/documents/bug-011-derived-from-drift-reanchoring.json) | поле отсутствует |
| [BUG-012: history-ревизии мутирующих команд загрязняют git-статус](../../demo/records/documents/bug-012-history-journal-git-pollution.json) | поле отсутствует |
| [BUG-013: неоднородные id и output-контракты — резолв идентификатора требует ручного grep](../../demo/records/documents/bug-013-id-resolve-output-contracts.json) | поле отсутствует |
| [BUG-014: docs edit --preview не показывает нумерацию результата](../../demo/records/documents/bug-014-edit-preview-no-line-numbers.json) | поле отсутствует |
| [BUG-015: YAML-lite front matter не обрабатывает backslash-escape кавычек](../../demo/records/documents/bug-015-yaml-lite-quote-escape.json) | поле отсутствует |
| [BUG-016: фильтры records query не документированы в справках](../../demo/records/documents/bug-016-query-filters-undocumented.json) | поле отсутствует |
| [DESIGN-Q01: терминальный статус записи — guard процедурный, движок молчит (дизайн-вопрос)](../../demo/records/documents/design-q01-terminal-status-guard.json) | поле отсутствует |
| [DESIGN-Q02: review-first двойной вызов — стоимость для агента против контроля (дизайн-вопрос)](../../demo/records/documents/design-q02-review-first-cost.json) | поле отсутствует |

[Запись диагностик](06-validation-and-diagnostics.md) · [Связанные работы](16-leftovers-report.md)
