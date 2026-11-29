# tests/unit/test_stage16_deprecations.py — Stage 16, items #16/#17:
# deprecated CLI spellings carry diagnostics; canonical forms are equivalent.
from __future__ import annotations

import json

from click.testing import CliRunner

from todoc.cli import cli
from todoc.errors import TodocError


def _run(runner, args):
    result = runner.invoke(cli, args)
    if isinstance(result.exception, TodocError):
        result.exit_code = result.exception.exit_code
    return result


def _init(runner, root):
    r = _run(runner, ["init", "--apply", "--root", str(root), "--no-input"])
    assert r.exit_code == 0, r.output


# --- item #16: CAS keys -------------------------------------------------------


def test_if_plan_hash_emits_deprecation_diagnostic(tmp_path):
    runner = CliRunner()
    _init(runner, tmp_path)
    r = _run(runner, ["--root", str(tmp_path), "state", "set", "context.current_project", "x",
                      "--apply", "--if-plan-hash", "abc"])
    assert "deprecated" in r.stderr.lower()
    assert r.exit_code == 5  # write.hash_mismatch exit code


def test_if_hash_canonical_no_diagnostic(tmp_path):
    runner = CliRunner()
    _init(runner, tmp_path)
    r = _run(runner, ["--root", str(tmp_path), "state", "set", "context.current_project", "x",
                      "--apply", "--if-hash", "abc"])
    assert "deprecated" not in r.stderr.lower()
    assert r.exit_code == 5


def test_expected_hash_stale_emits_deprecation_diagnostic(tmp_path):
    runner = CliRunner()
    _init(runner, tmp_path)
    r = _run(runner, ["--root", str(tmp_path), "stale", "--expected-hash", "abc"])
    assert "deprecated" in r.stderr.lower()
    assert r.exit_code == 0


def test_cas_spellings_disagree_rejected(tmp_path):
    runner = CliRunner()
    _init(runner, tmp_path)
    r = _run(runner, ["--root", str(tmp_path), "state", "set", "context.current_project", "x",
                      "--apply", "--if-hash", "aaa", "--if-plan-hash", "bbb"])
    assert r.exit_code == 2
    assert getattr(r.exception, "code", None) == "usage.error"


def test_cas_canonical_equivalent_to_deprecated(tmp_path):
    runner = CliRunner()
    _init(runner, tmp_path)
    deprecated = _run(runner, ["--root", str(tmp_path), "state", "set", "context.current_project",
                               "x", "--apply", "--if-plan-hash", "stale"])
    canonical = _run(runner, ["--root", str(tmp_path), "state", "set", "context.current_project",
                              "x", "--apply", "--if-hash", "stale"])
    assert deprecated.exit_code == canonical.exit_code == 5
    assert getattr(deprecated.exception, "code", None) == getattr(canonical.exception, "code", None)


# --- item #17: --type split ---------------------------------------------------


def test_type_emits_deprecation_diagnostic(tmp_path):
    runner = CliRunner()
    _init(runner, tmp_path)
    r = _run(runner, ["--root", str(tmp_path), "docs", "new", "--title", "T", "--type", "note",
                      "--path", "notes/a.md", "--output", "json"])
    assert "deprecated" in r.stderr.lower()
    assert r.exit_code == 0


def test_doc_type_canonical_no_diagnostic(tmp_path):
    runner = CliRunner()
    _init(runner, tmp_path)
    r = _run(runner, ["--root", str(tmp_path), "docs", "new", "--title", "T", "--doc-type", "note",
                      "--path", "notes/a.md", "--output", "json"])
    assert "deprecated" not in r.stderr.lower()
    assert r.exit_code == 0


def test_entity_type_emits_deprecation_diagnostic(tmp_path):
    runner = CliRunner()
    _init(runner, tmp_path)
    r = _run(runner, ["--root", str(tmp_path), "records", "list", "--type", "workout",
                      "--output", "json"])
    assert "deprecated" in r.stderr.lower()


def test_entity_type_canonical_no_diagnostic(tmp_path):
    runner = CliRunner()
    _init(runner, tmp_path)
    r = _run(runner, ["--root", str(tmp_path), "records", "list", "--entity-type", "workout",
                      "--output", "json"])
    assert "deprecated" not in r.stderr.lower()


def test_type_spellings_disagree_rejected(tmp_path):
    runner = CliRunner()
    _init(runner, tmp_path)
    r = _run(runner, ["--root", str(tmp_path), "docs", "new", "--title", "T",
                      "--doc-type", "note", "--type", "idea", "--path", "notes/a.md"])
    assert r.exit_code == 2
    assert getattr(r.exception, "code", None) == "usage.error"


def test_doc_type_equivalent_to_deprecated(tmp_path):
    runner = CliRunner()
    _init(runner, tmp_path)
    deprecated = _run(runner, ["--root", str(tmp_path), "docs", "new", "--title", "T1",
                               "--type", "note", "--path", "notes/a.md", "--output", "json"])
    canonical = _run(runner, ["--root", str(tmp_path), "docs", "new", "--title", "T2",
                              "--doc-type", "note", "--path", "notes/b.md", "--output", "json"])
    assert deprecated.exit_code == canonical.exit_code == 0
    assert json.loads(deprecated.stdout)["data"]["result"]["attributes"]["doc_type"] == \
        json.loads(canonical.stdout)["data"]["result"]["attributes"]["doc_type"] == "note"


def test_records_create_requires_entity_type(tmp_path):
    runner = CliRunner()
    _init(runner, tmp_path)
    draft = tmp_path.parent / "draft.json"
    draft.write_text(json.dumps({"record_id": "x:1", "entity_type": "workout"}), encoding="utf-8")
    r = _run(runner, ["--root", str(tmp_path), "records", "create", "--input-file", str(draft),
                      "--output", "json"])
    assert r.exit_code == 2
    assert getattr(r.exception, "code", None) == "usage.error"


def test_records_aggregate_requires_entity_type(tmp_path):
    runner = CliRunner()
    _init(runner, tmp_path)
    r = _run(runner, ["--root", str(tmp_path), "records", "aggregate", "--metric", "volume",
                      "--output", "json"])
    assert r.exit_code == 2
    assert getattr(r.exception, "code", None) == "usage.error"
