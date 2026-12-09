# tests/cli/test_cli_identity.py — слаг-идентификатор (план slug-ids-instead-of-numbers, задачи 2–3):
# коды identity.* в validate и `docs new --slug` с отказом identity.taken.
import json

from click.testing import CliRunner

from todoc.cli import cli
from todoc.errors import TodocError

IDENTITY = {"prefix": ["bug-", "design-q-"], "scope": "dataset", "duplicate_status": "duplicate"}


def _run(runner, args):
    result = runner.invoke(cli, args)
    if isinstance(result.exception, TodocError):
        result.exit_code = result.exception.exit_code
    return result


def _bug(path, *, status="open", extra="", body="Тело."):
    return (f'---\nid: doc:{path}\ntitle: "Баг"\ndoc_type: bug\nlang: ru\ncreated: 2026-01-01\n'
            f"updated: 2026-01-01\nstatus: {status}\n{extra}---\n\n# Баг\n\n{body}\n")


def _setup(tmp_path, identity=IDENTITY, files=None):
    runner = CliRunner()
    assert _run(runner, ["init", "--apply", "--root", str(tmp_path), "--no-input"]).exit_code == 0
    folder = tmp_path / ".todoc" / "doc_types" / "bug"
    folder.mkdir(parents=True)
    (folder / "type.json").write_text(json.dumps(
        {"schema_version": 1, "type_id": "bug", "version": "0.1", "kind": "doc_type", "description": "Баг.",
         "format": "markdown", "allowed_statuses": ["open", "fixed", "duplicate"], "identity": identity},
        ensure_ascii=False), encoding="utf-8")
    for path, text in (files or {}).items():
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    assert _run(runner, ["index", "rebuild", "--apply", "--root", str(tmp_path)]).exit_code == 0
    return runner


def _code(result):
    return getattr(result.exception, "code", None)


def _validate(runner, root):
    r = _run(runner, ["validate", "--root", str(root), "--all"])
    return [d for d in json.loads(r.stdout)["diagnostics"] if d["code"].startswith("identity.")]


FILES = {
    "bugs/bug-same-thing.md": _bug("bugs/bug-same-thing.md", body="См. bug-no-such-report и bug-same-thing."),
    "bugs/archive/bug-same-thing.md": _bug("bugs/archive/bug-same-thing.md", status="fixed"),
    "bugs/0042-old-number.md": _bug("bugs/0042-old-number.md"),
    "bugs/bug-dup.md": _bug("bugs/bug-dup.md", status="duplicate"),
    "bugs/bug-dup-ok.md": _bug("bugs/bug-dup-ok.md", status="duplicate",
                               extra='duplicate_of: "[[bug-same-thing]]"\n'),
    # a record twin of a report (records/documents/<id>.json, doc_type of the report) is not a second name
    "records/documents/bug-dup-ok.json": json.dumps(
        {"schema_version": 1, "record_id": "document:bug-dup-ok", "entity_type": "document", "title": "Баг",
         "doc_type": "bug", "source_path": "bugs/bug-dup-ok.md"}),
}


def test_validate_reports_identity_codes(tmp_path):
    runner = _setup(tmp_path, files=FILES)
    found = sorted((d["code"], d["path"], d["severity"]) for d in _validate(runner, tmp_path))
    assert found == [
        ("identity.duplicate", "bugs/archive/bug-same-thing.md", "error"),
        ("identity.duplicate", "bugs/bug-same-thing.md", "error"),
        ("identity.duplicate_of_missing", "bugs/bug-dup.md", "error"),
        ("identity.mention_unresolved", "bugs/bug-same-thing.md", "warning"),
        ("identity.prefix_missing", "bugs/0042-old-number.md", "error"),
    ]
    mention = next(d for d in _validate(runner, tmp_path) if d["code"] == "identity.mention_unresolved")
    assert mention["location"] == {"line": 13, "column": 5}


def test_enforce_false_keeps_validate_green(tmp_path):
    runner = _setup(tmp_path, identity={**IDENTITY, "enforce": False}, files=FILES)
    assert {d["severity"] for d in _validate(runner, tmp_path)} == {"warning"}


def test_identity_guidance_is_specific(tmp_path):
    runner = _setup(tmp_path, files=FILES)
    r = _run(runner, ["validate", "--root", str(tmp_path), "--all"])
    items = {item["code"]: item for item in json.loads(r.stdout)["guidance"]["items"]}
    assert "docs move" in items["identity.prefix_missing"]["hint"]
    assert "doc:projects/todoc/adr/adr-slug-identity.md" in items["identity.duplicate"]["docs"]


def _new(runner, root, *args):
    return _run(runner, ["docs", "new", "--root", str(root), "--title", "Новый баг", *args])


def test_docs_new_requires_slug_for_identity_type(tmp_path):
    runner = _setup(tmp_path)
    r = _new(runner, tmp_path, "--doc-type", "bug", "--dir", "bugs")
    assert _code(r) == "identity.slug_required"
    r = _new(runner, tmp_path, "--template", "bug", "--dir", "bugs")
    assert _code(r) == "identity.slug_required"
    r = _new(runner, tmp_path, "--doc-type", "bug", "--dir", "bugs", "--slug", "Bad_Slug")
    assert _code(r) == "identity.slug_invalid"


def test_docs_new_slug_names_file_and_refuses_taken_id(tmp_path):
    runner = _setup(tmp_path, files={"bugs/archive/bug-old-thing.md": _bug("bugs/archive/bug-old-thing.md")})
    r = _new(runner, tmp_path, "--doc-type", "bug", "--dir", "bugs", "--slug", "fresh-thing")
    assert r.exit_code == 0, r.stdout
    assert "bugs/bug-fresh-thing.md" in json.dumps(json.loads(r.stdout)["data"]["result"]["plan"])
    r = _new(runner, tmp_path, "--doc-type", "bug", "--dir", "bugs", "--slug", "design-q-open-question", "--apply")
    assert r.exit_code == 0, r.stdout
    assert (tmp_path / "bugs" / "design-q-open-question.md").exists()
    r = _new(runner, tmp_path, "--doc-type", "bug", "--dir", "bugs", "--slug", "old-thing")
    assert _code(r) == "identity.taken" and "bugs/archive/bug-old-thing.md" in str(r.exception)


def test_docs_new_path_checked_against_identity(tmp_path):
    runner = _setup(tmp_path)
    r = _new(runner, tmp_path, "--doc-type", "bug", "--path", "bugs/0007-numbered.md")
    assert _code(r) == "identity.prefix_missing"
    r = _new(runner, tmp_path, "--doc-type", "bug", "--path", "bugs/bug-Upper.md")
    assert _code(r) == "identity.slug_invalid"
    r = _new(runner, tmp_path, "--doc-type", "bug", "--path", "bugs/bug-by-path.md")
    assert r.exit_code == 0, r.stdout
    r = _new(runner, tmp_path, "--doc-type", "bug", "--path", "bugs/bug-x.md", "--slug", "x")
    assert r.exit_code == 2 and "mutually exclusive" in r.output


def test_docs_new_slug_for_plain_type(tmp_path):
    runner = _setup(tmp_path)
    r = _new(runner, tmp_path, "--dir", "notes", "--slug", "custom-name", "--apply")
    assert r.exit_code == 0, r.stdout
    assert (tmp_path / "notes" / "custom-name.md").exists()
    r = _new(runner, tmp_path, "--dir", "notes", "--slug", "Плохо")
    assert _code(r) == "identity.slug_invalid"


def test_every_identity_code_has_own_guidance():
    from todoc.output.guidance import _catalog, guidance_for
    fallback = _catalog()["usage.error"]
    for code in ("identity.duplicate", "identity.slug_invalid", "identity.prefix_missing",
                 "identity.duplicate_of_missing", "identity.duplicate_of_unresolved", "identity.mention_unresolved",
                 "identity.taken", "identity.slug_required"):
        item = guidance_for([{"code": code, "severity": "error"}])["items"][0]
        assert item["hint"] != fallback and "doc:projects/todoc/adr/adr-slug-identity.md" in item["docs"], code
