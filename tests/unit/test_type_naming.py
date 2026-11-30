from __future__ import annotations

import json
import sys
from pathlib import Path
import pytest
from click.testing import CliRunner

from todoc.cli import cli, main
from todoc.errors import ValidationError
from todoc.typing_system.descriptors import TYPE_ID_RE, validate_type_id_for_create


def _run_main(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], argv: list[str]) -> tuple[int, dict]:
    monkeypatch.setattr(sys, "argv", ["todoc", *argv])
    code = 0
    try:
        main()
    except SystemExit as exc:
        code = int(exc.code or 0)
    return code, json.loads(capsys.readouterr().out)


@pytest.mark.parametrize("valid_id", ["state", "state_doc", "bug_report", "api_v2", "a1_b2"])
def test_valid_snake_case_type_ids_accepted(valid_id: str) -> None:
    assert TYPE_ID_RE.fullmatch(valid_id)
    validate_type_id_for_create(valid_id)


@pytest.mark.parametrize(
    "bad_id",
    ["bug-report", "three_word_type", "BugReport", "отчёт", "_state", "state_", "a__b", "a" * 41, ""],
)
def test_create_rejects_non_snake_case_and_hyphenated_ids(bad_id: str) -> None:
    with pytest.raises(ValidationError) as exc:
        validate_type_id_for_create(bad_id)
    assert exc.value.code == "config.invalid_type_id"


def test_check_config_warns_on_legacy_kebab_and_errors_on_invalid_or_dir_mismatch(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    runner = CliRunner()
    # Чистый свежий датасет — 0 проблем и 0 предупреждений
    clean = json.loads(runner.invoke(cli, ["--root", str(root), "check-config"]).output)
    assert clean["ok"] is True
    assert clean["data"]["result"]["datasets"][0]["issues"] == 0

    # Старый двусловный kebab-тип на диске → warning (ok остаётся True!)
    legacy_dir = root / ".todoc" / "doc_types" / "bug-report"
    legacy_dir.mkdir(parents=True)
    (legacy_dir / "type.json").write_text(
        json.dumps({"schema_version": 1, "type_id": "bug-report", "version": "0.1", "kind": "doc_type", "description": "Legacy."}),
        encoding="utf-8",
    )
    warn_res = runner.invoke(cli, ["--root", str(root), "check-config"])
    assert warn_res.exit_code == 0
    warn_payload = json.loads(warn_res.output)
    assert warn_payload["ok"] is True
    assert warn_payload["diagnostics"][0]["code"] == "config.legacy_type_id"
    assert warn_payload["diagnostics"][0]["severity"] == "warning"
    assert warn_payload["diagnostics"][0]["suggested_fixes"][0]["replacement"] == "bug_report"

    # Попытка создать новый дефисный тип через CLI блокируется error (exit 3)
    bad_code, bad_payload = _run_main(
        monkeypatch, capsys,
        ["--root", str(root), "types", "create", "--apply", "--kind", "doc_type", "--id", "new-bad", "--description", "No"],
    )
    assert bad_code == 3
    assert bad_payload["diagnostics"][0]["code"] == "config.invalid_type_id"

    # Конфликт флагов --preview и --apply (exit 2)
    flag_code, _ = _run_main(
        monkeypatch, capsys,
        ["--root", str(root), "types", "create", "--preview", "--apply", "--kind", "doc_type", "--id", "custom_doc"],
    )
    assert flag_code == 2

    # Preview + CAS (--if-plan-hash) + apply для всех четырёх kind
    prev = json.loads(runner.invoke(
        cli,
        ["--root", str(root), "types", "create", "--preview", "--kind", "doc_type", "--id", "custom_doc", "--description", "Custom"],
    ).output)
    assert prev["data"]["result"]["preview"] is True
    plan_hash = prev["data"]["result"]["plan_hash"]

    stale_code, stale_payload = _run_main(
        monkeypatch, capsys,
        ["--root", str(root), "types", "create", "--apply", "--if-plan-hash", "bad", "--kind", "doc_type", "--id", "custom_doc", "--description", "Custom"],
    )
    assert stale_code == 5
    assert stale_payload["diagnostics"][0]["code"] == "write.hash_mismatch"

    created = runner.invoke(
        cli,
        ["--root", str(root), "types", "create", "--apply", "--if-plan-hash", plan_hash, "--kind", "doc_type", "--id", "custom_doc", "--description", "Custom"],
    )
    assert created.exit_code == 0, created.output

    # Дубликат → conflict (exit 5)
    dup_code, dup_payload = _run_main(
        monkeypatch, capsys,
        ["--root", str(root), "types", "create", "--apply", "--kind", "doc_type", "--id", "custom_doc"],
    )
    assert dup_code == 5
    assert dup_payload["diagnostics"][0]["code"] == "types.exists"

    # entity_type и dir_type тоже создаются через types create
    assert runner.invoke(
        cli, ["--root", str(root), "types", "create", "--apply", "--kind", "entity_type", "--id", "custom_entity"]
    ).exit_code == 0
    assert runner.invoke(
        cli, ["--root", str(root), "types", "create", "--apply", "--kind", "dir_type", "--id", "custom_dir"]
    ).exit_code == 0

    # Несовпадение папки и type_id + невалидный type_id на диске → error в check-config
    mismatch = root / ".todoc" / "dir_types" / "wrong_folder"
    mismatch.mkdir(parents=True)
    (mismatch / "type.json").write_text(
        json.dumps({"schema_version": 1, "type_id": "Three_Word_Bad", "version": "0.1", "kind": "dir_type", "description": "Mismatch."}),
        encoding="utf-8",
    )
    err_code, err_payload = _run_main(monkeypatch, capsys, ["--root", str(root), "check-config"])
    assert err_code == 3
    codes = {d["code"] for d in err_payload["diagnostics"]}
    assert "config.type_dir_mismatch" in codes
    assert "config.invalid_type_id" in codes
