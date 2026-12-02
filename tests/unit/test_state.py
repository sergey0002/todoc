# tests/unit/test_state.py — Задача 1 плана agent-state: ядро хранилища стейта
import json
from pathlib import Path

import pytest

from todoc.application.state import (
    ALLOWED_KEYS_V1,
    get_var,
    load_state,
    set_var,
    state_path,
    unset_var,
)
from todoc.errors import ValidationError


@pytest.fixture(autouse=True)
def _xdg(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))


def test_state_path_under_xdg():
    import os

    assert state_path("dataset-x") == Path(
        os.environ["XDG_STATE_HOME"]) / "todoc" / "state-dataset-x.json"


def test_default_path_without_xdg(tmp_path, monkeypatch):
    monkeypatch.delenv("XDG_STATE_HOME", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    assert state_path("d") == tmp_path / ".local/state/todoc/state-d.json"


def test_set_get_roundtrip(tmp_path):
    set_var("dataset-x", "context.current_project", "shop", now="2026-11-25T00:00:00Z")
    assert get_var("dataset-x", "context.current_project") == "shop"
    raw = json.loads((tmp_path / "state/todoc/state-dataset-x.json").read_text(encoding="utf-8"))
    assert raw == {"schema_version": 1, "vars": {"context.current_project": "shop"},
                   "updated_at": "2026-11-25T00:00:00Z"}


def test_missing_file_returns_empty(tmp_path):
    assert load_state("dataset-x") == {"schema_version": 1, "vars": {}, "updated_at": None}
    assert get_var("dataset-x", "context.current_project") is None


def test_unknown_key_rejected(tmp_path):
    with pytest.raises(ValidationError) as err:
        set_var("dataset-x", "foo.bar", "x")
    assert err.value.code == "state.unknown_key"
    assert ALLOWED_KEYS_V1 == ("context.current_project", "log.level", "context.projects", "agent.guidance_mode",
                               "flow.active")


def test_unknown_key_rejected_on_get_and_unset():
    with pytest.raises(ValidationError) as e1:
        get_var("dataset-x", "nope")
    with pytest.raises(ValidationError) as e2:
        unset_var("dataset-x", "nope")
    assert e1.value.code == e2.value.code == "state.unknown_key"


@pytest.mark.parametrize("bad", ["", "x" * 257, 123, None])
def test_invalid_value_rejected(bad):
    with pytest.raises(ValidationError) as err:
        set_var("dataset-x", "context.current_project", bad)
    assert err.value.code == "state.invalid_value"


def test_limit_exceeded_on_keys(tmp_path, monkeypatch):
    # счётчик хранимых vars: (0 хранимых + 1 новая) > лимита 0
    monkeypatch.setattr("todoc.application.state._MAX_KEYS", 0)
    with pytest.raises(ValidationError) as err:
        set_var("dataset-x", "context.current_project", "shop")
    assert err.value.code == "state.limit_exceeded"


def test_limit_exceeded_on_file_size(tmp_path, monkeypatch):
    monkeypatch.setattr("todoc.application.state._MAX_BYTES", 10)
    set_var("dataset-x", "context.current_project", "shop")  # файл уже больше 10 байт
    with pytest.raises(ValidationError) as err:
        set_var("dataset-x", "context.current_project", "shop2")
    assert err.value.code == "state.limit_exceeded"


def test_file_unavailable_on_write(tmp_path):
    """Каталог стейта занят файлом: mkstemp даёт NotADirectoryError (работает и под root)."""
    (tmp_path / "state").mkdir()
    (tmp_path / "state/todoc").write_text("занято другим файлом", encoding="utf-8")
    with pytest.raises(ValidationError) as err:
        set_var("dataset-x", "context.current_project", "shop")
    assert err.value.code == "state.file_unavailable"
    assert "state-dataset-x.json" in str(err.value)


def test_load_file_unavailable_on_read(tmp_path):
    """Чтение при «каталоге»-файле: NotADirectoryError → state.file_unavailable (не FileNotFoundError)."""
    (tmp_path / "state").mkdir()
    (tmp_path / "state/todoc").write_text("занято другим файлом", encoding="utf-8")
    with pytest.raises(ValidationError) as err:
        load_state("dataset-x")
    assert err.value.code == "state.file_unavailable"


def test_corrupted_file_reported(tmp_path):
    p = tmp_path / "state/todoc"
    p.mkdir(parents=True)
    (p / "state-dataset-x.json").write_text("не-json", encoding="utf-8")
    with pytest.raises(ValidationError) as err:
        load_state("dataset-x")
    assert err.value.code == "state.file_unavailable"


def test_corrupted_structure_reported(tmp_path):
    p = tmp_path / "state/todoc"
    p.mkdir(parents=True)
    (p / "state-dataset-x.json").write_text('{"schema_version": 1}', encoding="utf-8")
    with pytest.raises(ValidationError) as err:
        load_state("dataset-x")
    assert err.value.code == "state.file_unavailable"


def test_unset_removes_and_reports_absence(tmp_path):
    set_var("dataset-x", "context.current_project", "shop", now="2026-11-25T00:00:00Z")
    assert unset_var("dataset-x", "context.current_project") is True
    assert get_var("dataset-x", "context.current_project") is None
    assert unset_var("dataset-x", "context.current_project") is False  # уже нет
    assert get_var("dataset-x", "context.current_project") is None  # файл жив, vars пуст


def test_save_file_unavailable_on_readonly_dir(tmp_path):
    """Файл читается, но каталог стал read-only: mkstemp падает → state.file_unavailable из _save."""
    import os

    d = tmp_path / "state/todoc"
    d.mkdir(parents=True)
    set_var("dataset-x", "context.current_project", "shop")  # файл создан и читается
    os.chmod(d, 0o500)
    try:
        with pytest.raises(ValidationError) as err:
            set_var("dataset-x", "context.current_project", "shop2")
        assert err.value.code == "state.file_unavailable"
    finally:
        os.chmod(d, 0o700)


def test_projects_key_roundtrip():
    set_var("dataset-x", "context.projects", "core|billing|auth", now="2026-11-28T00:00:00Z")
    assert get_var("dataset-x", "context.projects") == "core|billing|auth"
    with pytest.raises(ValidationError) as err:
        set_var("dataset-x", "context.projects", "x" * 257)
    assert err.value.code == "state.invalid_value"


def test_set_vars_is_one_atomic_update():
    from todoc.application.state import set_vars
    set_var("dataset-x", "log.level", "error", now="2026-11-27T00:00:00Z")
    preview = set_vars("dataset-x", {"context.current_project": "billing", "context.projects": "billing|auth"},
                       apply=False)
    assert preview["vars"]["context.projects"] == "billing|auth"
    assert preview["updated_at"] == "2026-11-27T00:00:00Z"  # a preview does not stamp time
    assert get_var("dataset-x", "context.projects") is None
    data = set_vars("dataset-x", {"context.current_project": "billing", "context.projects": "billing|auth",
                                  "log.level": None}, now="2026-11-28T00:00:00Z")
    assert data["vars"] == {"context.current_project": "billing", "context.projects": "billing|auth"}
    assert load_state("dataset-x") == data
    with pytest.raises(ValidationError) as err:
        set_vars("dataset-x", {"context.projects": "a", "nope": "b"})
    assert err.value.code == "state.unknown_key" and get_var("dataset-x", "context.projects") == "billing|auth"
    with pytest.raises(ValidationError) as err:
        set_vars("dataset-x", {"context.current_project": ""})
    assert err.value.code == "state.invalid_value"
