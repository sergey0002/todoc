"""Plan folderize, task 2: one checker for ``.config.json`` text and the folder-description generator."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from todoc.application.folder_config import check_config_text, load_folder_configs
from todoc.application.folderize import build_folder_config, render_folder_config
from todoc.errors import ValidationError

CASES = {
    "broken": "{not json",
    "array": "[1, 2]",
    "unknown": json.dumps({"schema_version": 1, "title": "T", "colour": "red"}),
    "long_title": json.dumps({"schema_version": 1, "title": "x" * 81}),
    "bad_order": json.dumps({"schema_version": 1, "title": "T", "order": "1"}),
    "bad_alias": json.dumps({"schema_version": 1, "title": "T", "aliases": "a|" + "b" * 81}),
    "duplicate_alias": json.dumps({"schema_version": 1, "title": "T", "aliases": "a|a"}),
    "good": json.dumps({"schema_version": 1, "title": "T", "description": "d", "tags": ["x"], "lang": "ru"}),
}


@pytest.mark.parametrize("name", sorted(CASES))
def test_check_config_text_matches_the_validate_loader(tmp_path: Path, name: str) -> None:
    folder = tmp_path / "kb" / name
    folder.mkdir(parents=True)
    (folder / ".config.json").write_text(CASES[name], encoding="utf-8")
    loaded, loaded_diags = load_folder_configs(tmp_path / "kb")
    config, diags = check_config_text(f"{name}/.config.json", CASES[name])
    assert diags == loaded_diags
    assert (config is None) == (name not in loaded)
    if config is not None:
        assert config == loaded[name]


def test_root_config_keeps_the_dot_path() -> None:
    config, diags = check_config_text("./.config.json", json.dumps({"schema_version": 1, "title": "Root"}))
    assert diags == [] and config is not None and config.path == "."


IDEA = """---
title: "Идея: todoc folderize — преобразование любой сущности в папку-домен с .config.json, сохранением связей"
lang: ru
tags: [idea, folderize, "", 7]
---

# Идея: folderize

- Тип: `idea`

## Суть

Добавить команду **`todoc folderize`**, которая превращает [документ](../x.md) в папку
и [[docs-move|ядро переноса]] переиспользует.

```text
код не берём
```

## Проблема

Плоские свалки.
"""


def test_build_folder_config_from_markdown() -> None:
    config = build_folder_config({"title": IDEA.split('"')[1], "lang": "ru", "tags": ["idea", "folderize", "", 7]},
                                 IDEA, "entity-to-folder")
    assert len(config["title"]) <= 80 and config["title"].endswith("…")
    assert config["title"].startswith("Идея: todoc folderize")
    assert config["description"] == ("Добавить команду todoc folderize, которая превращает документ в папку "
                                     "и ядро переноса переиспользует.")
    assert config["lang"] == "ru" and config["tags"] == ["idea", "folderize"]
    assert list(config)[:2] == ["schema_version", "title"] and "aliases" not in config


def test_build_folder_config_fallbacks() -> None:
    body = "# Заголовок H1\n\n- Тип: note\n\nПервый абзац\nв две строки.\n\n## Дальше\n\nещё\n"
    assert build_folder_config({}, body, "stem") == {"schema_version": 1, "title": "Заголовок H1",
                                                     "description": "Первый абзац в две строки."}
    assert build_folder_config({}, "", "stem") == {"schema_version": 1, "title": "stem"}
    empty_summary = "# T\n\n## Суть\n\n- только список\n\n## Дальше\n\nабзац тела\n"
    assert build_folder_config({}, empty_summary, "s")["description"] == "абзац тела"
    assert "tags" not in build_folder_config({"tags": ["", 3]}, None, "s")
    assert build_folder_config({}, "# T\n\n## Summary\n\nпоследний раздел\n", "s")["description"] == "последний раздел"
    fenced = "```\n# не заголовок\n```\n\nтекст"
    assert build_folder_config({}, fenced, "s") == {"schema_version": 1, "title": "s", "description": "текст"}
    unterminated = "---\ntitle: x\n\n# H\n"
    assert build_folder_config({}, unterminated, "s")["title"] == "H"


def test_build_folder_config_from_record_and_long_description() -> None:
    record = {"record_id": "task:t", "name": "  Задача   выгрузки ", "summary": "слово " * 120, "lang": "toolonglang1"}
    config = build_folder_config(record, None, "t")
    assert config["title"] == "Задача выгрузки"
    assert len(config["description"]) <= 500 and config["description"].endswith("…")
    assert "lang" not in config
    titled = build_folder_config({"title": "T", "description": "Описание [с ссылкой](x.md) *курсив* 2 * 3"},
                                 None, "t")
    assert titled["description"] == "Описание с ссылкой курсив 2 * 3"
    word = build_folder_config({"title": "a" * 120}, None, "t")["title"]
    assert word == "a" * 79 + "…"


def test_explicit_values_win_and_are_never_shortened() -> None:
    config = build_folder_config({"title": "Из файла"}, "# H\n\nабзац\n", "s", title=" Явный ", description="Явно",
                                 aliases="folderize|папка", order=3)
    assert config == {"schema_version": 1, "title": "Явный", "description": "Явно",
                      "aliases": "folderize|папка", "order": 3}
    for kwargs in ({"title": "x" * 81}, {"title": "  "}, {"description": "y" * 501}):
        with pytest.raises(ValidationError) as caught:
            build_folder_config({}, None, "s", **kwargs)
        assert caught.value.code == "folderize.config_invalid"


def test_render_folder_config_uses_the_validate_checker() -> None:
    data = render_folder_config("ideas/x/.config.json", {"schema_version": 1, "title": "Т"})
    assert data == '{\n  "schema_version": 1,\n  "title": "Т"\n}\n'.encode("utf-8")
    with pytest.raises(ValidationError) as caught:
        render_folder_config("ideas/x/.config.json", {"schema_version": 1, "title": "T", "aliases": "b" * 81})
    assert caught.value.code == "folderize.config_invalid" and "folder.config.bad" in caught.value.message
    warned = render_folder_config("ideas/x/.config.json", {"schema_version": 1, "title": "T", "aliases": "a|a"})
    assert b'"a|a"' in warned
