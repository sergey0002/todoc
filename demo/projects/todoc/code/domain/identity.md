---
id: doc:projects/todoc/code/domain/identity.md
title: "Модуль todoc.domain.identity"
doc_type: module_doc
lang: ru
created: 2026-12-10
updated: 2026-12-10
diataxis: explanation
audience: ["developer", "agent"]
tags: ["code", "module-doc", "domain"]
derived_from: ["projects/todoc/records/code_modules/domain-identity.json#/facts@sha256:ebd7838b12e96d435b98e2ce46ff164cff03a13c6cd708a202d995ea5ff1777e"]
---

# Модуль `todoc.domain.identity`

## Ответственность

Слаговая идентичность документов: разбор и проверка объявления `identity` в `type.json`, форма слага, разбиение имени файла на префикс и слаг, область уникальности (проект или датасет); чистые функции без файловой системы и реестра.

Файл `src/todoc/domain/identity.py` (строк кода: 119), слой `domain`.

## Устройство

Публичные символы (первая строка докстроки):

- `IdentitySpec` — Effective ``identity`` declaration of one doc_type.
- `identity_config_problems` — Shape problems of an ``identity`` declaration (empty list = well-formed).
- `slug_problem` — Why ``slug`` is not a valid identity slug, or ``None``.

Импортирует модули todoc: [`todoc.domain.projects`](../../code/domain/projects.md).

## Инварианты

- Идентификатор — основа имени файла (`<префикс><слаг>`); он не меняется при переносе в архивную папку.
- Слаг — `[a-z0-9]+(-[a-z0-9]+)*`, не длиннее `SLUG_MAX` (60) знаков; префикс в длину не входит.
- Некорректное объявление не даёт `IdentitySpec` (`from_descriptor` → `None`): его называет `check-config` через `identity_config_problems`, а не валидатор документов.
- Из нескольких префиксов типа сначала пробуется самый длинный (`design-q-` раньше более короткого совпадения).

## Подводные камни

- Запись-двойник в другом формате (`records/documents/<id>.json`) описывает документ и не считается вторым именем — поле `format` спеки.
- `name_for` не добавляет префикс, если `--slug` уже начинается с префикса типа: `--slug bug-x` и `--slug x` дают одно имя.

Кодов отказа не испускает: форму объявления `identity` называет `check-config`, находки по документам — [`todoc.application.identity`](../../code/application/identity.md).

## Связи

- Запись: [`code_module:todoc-domain-identity`](../../records/code_modules/domain-identity.json) — факты генератора (`facts`), от них зависит этот текст через `derived_from`.
- Возможность: [`capability:todoc-validation`](../../records/capabilities/todoc-validation.json), спека — [validation](../../specs/validation/spec.md); [`capability:todoc-identity-placement`](../../records/capabilities/todoc-identity-placement.json), спека — [identity-placement](../../specs/identity-placement/spec.md).
- Используется в: [`todoc.application.identity`](../../code/application/identity.md), [`todoc.cli`](../../code/root/cli.md), [`todoc.typing_system.descriptors`](../../code/typing-system/descriptors.md).
- Тесты: `tests/unit/test_identity.py`.
- Связанные документы: [ADR о слаговой идентичности](../../adr/adr-slug-identity.md), план [slug-ids-instead-of-numbers](../../archive/plan/slug-ids-instead-of-numbers.md).
- Архитектура: [arc42](../../architecture/arc42.md), [слои и адаптеры](../../architecture/system-architecture.md).
