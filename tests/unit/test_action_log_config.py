from __future__ import annotations

import json
from pathlib import Path

import pytest

from todoc.application.action_log import (
    DEFAULT_BACKUP_COUNT,
    DEFAULT_MAX_BYTES,
    LEVEL_ORDER,
    LOG_LEVELS,
    log_file_for,
    logs_dir,
    resolve_logging_config,
    validate_logging_section,
)
from todoc.application.state import get_var, set_var, state_path
from todoc.config import load_dataset
from todoc.errors import AccessError, ValidationError
from todoc.output.guidance import guidance_for


def test_level_order_logs_dir_and_state_whitelist(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("XDG_STATE_HOME", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    assert logs_dir() == tmp_path / ".local" / "state" / "todoc" / "logs"

    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "xdg"))
    assert logs_dir() == tmp_path / "xdg" / "todoc" / "logs"
    assert LOG_LEVELS == ("off", "error", "warning", "notice", "all")
    assert [LEVEL_ORDER[k] for k in LOG_LEVELS] == [0, 10, 20, 30, 40]

    set_var("dataset-demo", "log.level", "all")
    assert get_var("dataset-demo", "log.level") == "all"

    with pytest.raises(ValidationError) as exc:
        set_var("dataset-demo", "log.level", "verbose")
    assert exc.value.code == "state.invalid_value"


def test_precedence_chain_and_corrupt_state_fail_open(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    xdg = tmp_path / "xdg"
    monkeypatch.setenv("XDG_STATE_HOME", str(xdg))
    monkeypatch.delenv("TODOC_LOG_LEVEL", raising=False)
    monkeypatch.delenv("TODOC_LOG_FILE", raising=False)
    monkeypatch.delenv("TODOC_SESSION_ID", raising=False)

    # 5. default
    cfg = resolve_logging_config(dataset_id="dataset-1", default_level="notice")
    assert (cfg.level, cfg.source, cfg.max_bytes, cfg.backup_count) == (
        "notice", "default", DEFAULT_MAX_BYTES, DEFAULT_BACKUP_COUNT,
    )
    assert cfg.log_file == logs_dir() / "dataset-1.jsonl"
    assert log_file_for(None) == logs_dir() / "global.jsonl"
    assert log_file_for("dataset-1", tmp_path / "explicit.jsonl") == (tmp_path / "explicit.jsonl").resolve()

    # 4. dataset.json (also when level omitted in dataset logging section)
    partial_ds = validate_logging_section({"max_bytes": 2048})
    cfg_partial = resolve_logging_config(dataset_id="dataset-1", dataset_logging=partial_ds, default_level="notice")
    assert (cfg_partial.level, cfg_partial.source, cfg_partial.max_bytes) == ("notice", "default", 2048)

    ds_cfg = validate_logging_section({"level": "warning", "max_bytes": 4096, "backup_count": 2})
    cfg = resolve_logging_config(dataset_id="dataset-1", dataset_logging=ds_cfg, default_level="notice")
    assert (cfg.level, cfg.source, cfg.max_bytes, cfg.backup_count) == ("warning", "dataset", 4096, 2)

    # 3. state.json overrides dataset.json
    set_var("dataset-1", "log.level", "all")
    cfg = resolve_logging_config(dataset_id="dataset-1", dataset_logging=ds_cfg, default_level="notice")
    assert (cfg.level, cfg.source) == ("all", "state")

    # Invalid value manually written into state.json degrades fail-open to dataset.json
    state_path("dataset-1").write_text(
        json.dumps({"schema_version": 1, "vars": {"log.level": "bogus"}, "updated_at": None}),
        encoding="utf-8",
    )
    cfg = resolve_logging_config(dataset_id="dataset-1", dataset_logging=ds_cfg, default_level="notice")
    assert (cfg.level, cfg.source) == ("warning", "dataset")

    # Corrupt state.json degrades fail-open to dataset.json
    state_path("dataset-1").write_text("{broken", encoding="utf-8")
    cfg = resolve_logging_config(dataset_id="dataset-1", dataset_logging=ds_cfg, default_level="notice")
    assert (cfg.level, cfg.source) == ("warning", "dataset")

    # 2. ENV overrides state/dataset (including TODOC_LOG_FILE and TODOC_SESSION_ID normalization)
    env_log = tmp_path / "env.jsonl"
    monkeypatch.setenv("TODOC_LOG_LEVEL", "error")
    monkeypatch.setenv("TODOC_LOG_FILE", str(env_log))
    monkeypatch.setenv("TODOC_SESSION_ID", "  " + ("s" * 140) + "  ")
    cfg = resolve_logging_config(dataset_id="dataset-1", dataset_logging=ds_cfg, default_level="notice")
    assert (cfg.level, cfg.source, cfg.log_file, cfg.session_id) == (
        "error", "env", env_log.resolve(), "s" * 128,
    )

    monkeypatch.setenv("TODOC_SESSION_ID", "   ")
    cfg_empty_sess = resolve_logging_config(dataset_id=None, default_level="off")
    assert cfg_empty_sess.session_id is None

    # 1. CLI overrides ENV (and outside log_file passes active_roots containment check)
    custom_log = tmp_path / "custom.jsonl"
    other_root = tmp_path / "other-root"
    other_root.mkdir()
    cfg = resolve_logging_config(
        cli_level="off",
        cli_file=str(custom_log),
        log_stderr=True,
        cli_session_id="sess-cli",
        dataset_id="dataset-1",
        dataset_logging=ds_cfg,
        default_level="notice",
        active_roots=[other_root],
    )
    assert (cfg.level, cfg.source, cfg.log_file, cfg.log_stderr, cfg.session_id) == (
        "off", "cli", custom_log.resolve(), True, "sess-cli",
    )


@pytest.mark.parametrize(
    "bad_section",
    [
        "not-a-dict",
        {"unknown_key": 1},
        {"level": "debug"},
        {"level": 123},
        {"max_bytes": True},
        {"max_bytes": 512},
        {"backup_count": False},
        {"backup_count": -1},
        {"backup_count": 101},
    ],
)
def test_validate_logging_section_rejects_malformed_inputs(bad_section: object) -> None:
    with pytest.raises(ValidationError) as exc:
        validate_logging_section(bad_section)
    assert exc.value.code == "config.invalid_logging"


def test_invalid_logging_config_env_cli_and_data_root_guard(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ds_path = root / ".todoc" / "dataset.json"
    original = json.loads(ds_path.read_text(encoding="utf-8"))

    # Valid logging block in dataset.json loads cleanly
    original["logging"] = {"level": "notice", "max_bytes": 8192, "backup_count": 4}
    ds_path.write_text(json.dumps(original), encoding="utf-8")
    loaded = load_dataset(root)
    assert loaded["logging"] == {"level": "notice", "max_bytes": 8192, "backup_count": 4}

    # Invalid logging block in dataset.json raises config.invalid_logging
    original["logging"] = {"level": "debug"}
    ds_path.write_text(json.dumps(original), encoding="utf-8")
    with pytest.raises(ValidationError) as exc:
        load_dataset(root)
    assert exc.value.code == "config.invalid_logging"

    # Invalid CLI / ENV / default levels raise config.invalid_logging
    with pytest.raises(ValidationError) as cli_exc:
        resolve_logging_config(cli_level="bogus")
    assert cli_exc.value.code == "config.invalid_logging"

    with pytest.raises(ValidationError) as def_exc:
        resolve_logging_config(default_level="bogus")
    assert def_exc.value.code == "config.invalid_logging"

    monkeypatch.setenv("TODOC_LOG_LEVEL", "bogus")
    with pytest.raises(ValidationError) as env_exc:
        resolve_logging_config()
    assert env_exc.value.code == "config.invalid_logging"
    monkeypatch.delenv("TODOC_LOG_LEVEL")

    # Log file inside DATA_ROOT (or equal to DATA_ROOT) is refused
    with pytest.raises(AccessError) as acc:
        resolve_logging_config(cli_file=str(root / "inside.jsonl"), active_roots=[root])
    assert acc.value.code == "trace.log_inside_data_root"

    monkeypatch.setenv("TODOC_LOG_FILE", str(root))
    with pytest.raises(AccessError) as acc_env:
        resolve_logging_config(active_roots=[root])
    assert acc_env.value.code == "trace.log_inside_data_root"
    monkeypatch.delenv("TODOC_LOG_FILE")

    for code in ("config.invalid_logging", "trace.log_inside_data_root", "trace.invalid_filter"):
        g = guidance_for([{"code": code, "severity": "error"}])
        assert g["mode"] == "on_error" and g["items"][0]["code"] == code
