"""Stage 14 — declarative module registry and config."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from todoc.application.modules import (
    DEFAULT_MODULES,
    ModuleRegistry,
    load_module_config,
)


def test_register_and_lookup() -> None:
    reg = ModuleRegistry()
    mod = reg.register(name="parser.markdown", kind="parser")
    assert reg.get("parser.markdown") is mod
    assert reg.get("missing") is None
    assert "parser.markdown" in reg.names()
    assert len(reg.all()) == 1


def test_resolve_defaults() -> None:
    reg = ModuleRegistry()
    reg.register(name="a", kind="feature", enabled_by_default=True)
    reg.register(name="b", kind="feature", enabled_by_default=False)
    effective = reg.resolve(None)
    assert effective == {"a": True, "b": False}


def test_resolve_overrides() -> None:
    reg = ModuleRegistry()
    reg.register(name="a", kind="feature", enabled_by_default=True)
    reg.register(name="b", kind="feature", enabled_by_default=False)
    effective = reg.resolve({"modules": {"a": {"enabled": False}, "b": {"enabled": True}}})
    assert effective == {"a": False, "b": True}


def test_validate_unknown_module() -> None:
    reg = ModuleRegistry()
    reg.register(name="a", kind="feature")
    errors = reg.validate({"modules": {"nope": {"enabled": True}}})
    assert any("unknown module: nope" in e for e in errors)


def test_validate_disabled_dependency() -> None:
    reg = ModuleRegistry()
    reg.register(name="dep", kind="feature", enabled_by_default=False)
    reg.register(name="app", kind="feature", depends_on=("dep",))
    errors = reg.validate(None)
    assert any("depends on disabled module: dep" in e for e in errors)


def test_validate_clean_config() -> None:
    reg = ModuleRegistry()
    reg.register(name="a", kind="feature")
    assert reg.validate(None) == []
    assert reg.validate({"modules": {"a": {"enabled": True}}}) == []


def test_validate_unknown_dependency() -> None:
    reg = ModuleRegistry()
    reg.register(name="a", kind="feature", depends_on=("ghost",))
    errors = reg.validate(None)
    assert any("depends on unknown module: ghost" in e for e in errors)


def test_validate_enabled_dependency_is_clean() -> None:
    reg = ModuleRegistry()
    reg.register(name="dep", kind="feature")
    reg.register(name="app", kind="feature", depends_on=("dep",))
    assert reg.validate(None) == []


def test_load_module_config_absent(tmp_path: Path) -> None:
    assert load_module_config(tmp_path) is None


def test_load_module_config_present(tmp_path: Path) -> None:
    dotdoc = tmp_path / ".todoc"
    dotdoc.mkdir()
    (dotdoc / "config.json").write_text(
        json.dumps({"modules": {"ranker.lexical": {"enabled": False}}}), encoding="utf-8")
    config = load_module_config(tmp_path)
    assert config == {"modules": {"ranker.lexical": {"enabled": False}}}


def test_load_module_config_invalid_json(tmp_path: Path) -> None:
    dotdoc = tmp_path / ".todoc"
    dotdoc.mkdir()
    (dotdoc / "config.json").write_text("not json", encoding="utf-8")
    assert load_module_config(tmp_path) == {"modules": {}}


def test_load_module_config_non_dict_json(tmp_path: Path) -> None:
    dotdoc = tmp_path / ".todoc"
    dotdoc.mkdir()
    (dotdoc / "config.json").write_text("[1, 2]", encoding="utf-8")
    assert load_module_config(tmp_path) == {"modules": {}}


def test_override_without_enabled_keeps_default() -> None:
    reg = ModuleRegistry()
    reg.register(name="a", kind="feature", enabled_by_default=True)
    reg.register(name="b", kind="feature", enabled_by_default=False)
    # an override entry that does not name "enabled" keeps the module default
    effective = reg.resolve({"modules": {"a": {}, "b": {"note": "x"}}})
    assert effective == {"a": True, "b": False}
    assert reg.validate({"modules": {"a": {}, "b": {"note": "x"}}}) == []


def test_default_modules_registered() -> None:
    names = DEFAULT_MODULES.names()
    assert "parser.markdown" in names
    assert "ranker.lexical" in names
    assert "history-backend.embedded" in names
    assert DEFAULT_MODULES.validate(None) == []


def test_build_service_baseline(tmp_path: Path) -> None:
    from todoc.composition import build_service

    bundle = build_service(tmp_path)
    assert bundle.root == tmp_path
    assert bundle.registry is DEFAULT_MODULES
    assert bundle.modules == DEFAULT_MODULES.resolve(None)
    assert bundle.index is not None
    assert bundle.parse_cache is not None
    assert bundle.history_store is not None
    assert bundle.history_backend is not None


def test_build_service_unknown_module_raises(tmp_path: Path) -> None:
    from todoc.composition import build_service
    from todoc.errors import EXIT_USAGE, TodocError

    with pytest.raises(TodocError) as excinfo:
        build_service(tmp_path, {"modules": {"ranker.bm25": {"enabled": True}}})
    assert excinfo.value.exit_code == EXIT_USAGE
    assert "ranker.bm25" in str(excinfo.value)


def test_build_service_disabled_dependency_raises(tmp_path: Path) -> None:
    from todoc.composition import build_service
    from todoc.errors import EXIT_USAGE, TodocError

    reg = ModuleRegistry()
    reg.register(name="feature.a", kind="feature", depends_on=("ranker.lexical",))
    reg.register(name="ranker.lexical", kind="ranker", enabled_by_default=True)
    with pytest.raises(TodocError) as excinfo:
        build_service(
            tmp_path,
            {"modules": {"feature.a": {"enabled": True}, "ranker.lexical": {"enabled": False}}},
            registry=reg,
        )
    assert excinfo.value.exit_code == EXIT_USAGE


def test_build_service_effective_state(tmp_path: Path) -> None:
    from todoc.composition import build_service

    bundle = build_service(
        tmp_path,
        {"modules": {"ranker.lexical": {"enabled": False}, "ranker.tag_boost": {"enabled": True}}},
    )
    assert bundle.modules["ranker.lexical"] is False
    assert bundle.modules["ranker.tag_boost"] is True
    # unknown module in a custom registry is reported too
    from todoc.errors import TodocError

    reg = ModuleRegistry()
    reg.register(name="only.feature", kind="feature")
    with pytest.raises(TodocError):
        build_service(tmp_path, {"modules": {"unknown.mod": {}}}, registry=reg)
