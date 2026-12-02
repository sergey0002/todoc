"""Plan folderize, task 5: the ``todoc folderize`` command."""
import json
import re
from pathlib import Path

import pytest
from click.testing import CliRunner

from todoc.cli import cli
from todoc.config import init_dataset
from todoc.output.guidance import _catalog, guidance_for

SRC = Path(__file__).resolve().parents[2] / "src" / "todoc"


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    root = tmp_path / "kb"
    root.mkdir()
    init_dataset(root)
    (root / "ideas").mkdir()
    (root / "ideas/x.md").write_text("---\ntitle: Идея X\n---\n# Идея X\n\n## Суть\n\nКоротко.\n", encoding="utf-8")
    (root / "HOME.md").write_text("# Home\n\n[x](ideas/x.md)\n", encoding="utf-8")
    return root


def run(root, *args):
    return CliRunner().invoke(cli, ["--root", str(root), *args])


def body(result):
    assert result.exit_code == 0, (result.output, result.exception)
    return json.loads(result.stdout)


def test_preview_apply_and_revert_by_next_actions(root):
    preview = body(run(root, "folderize", "--path", "ideas/x.md", "--title", "Папка X", "--aliases", "икс",
                       "--order", "3", "--verbose"))
    result = preview["data"]["result"]
    assert result["preview"] and not result["applied"] and result["diff"]
    for field in ("plan_hash", "kind", "source", "target", "folder", "config_path", "config", "old_id", "new_id",
                  "old_type", "new_type", "type_pinned", "rewrites", "files_total", "files_returned",
                  "files_truncated", "files", "new_stale"):
        assert field in result, field
    assert result["config"] == {"schema_version": 1, "title": "Папка X", "description": "Коротко.",
                                "aliases": "икс", "order": 3}
    argv = preview["next_actions"][0]["argv"]
    assert argv[3:] == ["folderize", "--path", "ideas/x.md", "--title", "Папка X", "--aliases", "икс",
                        "--order", "3", "--apply", "--if-hash", result["plan_hash"]]
    assert not (root / "ideas/x").exists()
    applied = body(CliRunner().invoke(cli, argv[1:]))
    done = applied["data"]["result"]
    assert done["applied"] and done["committed"] and not done["preview"] and "index" not in done
    assert [a["argv"][3:5] for a in applied["next_actions"]] == [["docs", "tree"], ["docs", "read"],
                                                                   ["revert", "--change"]]
    tree = body(CliRunner().invoke(cli, applied["next_actions"][0]["argv"][1:]))
    assert tree["data"]["result"]["root"]["title"] == "Папка X"
    reverse = body(CliRunner().invoke(cli, applied["next_actions"][2]["argv"][1:]))
    assert reverse["data"]["result"]["folder"] == "ideas/x"
    restored = body(CliRunner().invoke(cli, reverse["next_actions"][0]["argv"][1:]))
    assert restored["data"]["result"]["folder_removed"] and (root / "ideas/x.md").is_file()


def test_keep_id_and_id_selector(root):
    preview = body(run(root, "folderize", "--id", "doc:ideas/x.md", "--keep-id"))
    assert preview["data"]["result"]["new_id"] == "doc:ideas/x.md"
    assert preview["next_actions"][0]["argv"][-4:-2] == ["--keep-id", "--apply"]


@pytest.mark.parametrize("fmt", ["json", "table", "markdown"])
def test_formats_and_usage_errors(root, fmt):
    out = run(root, "folderize", "--output", fmt, "--path", "ideas/x.md")
    assert out.exit_code == 0 and "guidance" in out.output
    out = run(root, "folderize", "--output", fmt, "--path", "ideas/x.md", "--apply")
    assert out.exit_code == 2 and "usage.error" in out.output
    out = run(root, "folderize", "--output", fmt, "--path", "ideas/x.md", "--id", "doc:ideas/x.md")
    assert out.exit_code == 2 and "usage.error" in out.output
    out = run(root, "folderize", "--output", fmt, "--path", "ideas/x.md", "--preview", "--apply")
    assert out.exit_code == 2
    assert not (root / "ideas/x").exists()


def test_refusal_codes_reach_the_envelope(root):
    (root / "ideas/x").mkdir()
    out = run(root, "folderize", "--path", "ideas/x.md")
    assert out.exit_code == 5
    assert json.loads(out.stdout)["diagnostics"][0]["code"] == "folderize.target_exists"
    out = run(root, "folderize", "--path", "ideas/x.md", "--apply", "--if-hash", "sha256:stale")
    assert json.loads(out.stdout)["diagnostics"][0]["code"] == "folderize.target_exists"


def test_stale_hash_is_refused(root):
    out = run(root, "folderize", "--path", "ideas/x.md", "--apply", "--if-hash", "sha256:stale")
    assert out.exit_code == 5 and json.loads(out.stdout)["diagnostics"][0]["code"] == "folderize.plan_stale"


def test_every_folderize_code_has_guidance():
    codes = set()
    for py in SRC.rglob("*.py"):
        codes |= set(re.findall(r"""["'](folderize\.[a-z_]+)["']""", py.read_text(encoding="utf-8")))
    assert {"folderize.already_folderized", "folderize.target_exists", "folderize.source_unsupported",
            "folderize.source_not_found", "folderize.source_ambiguous", "folderize.config_invalid", "folderize.alias_collision",
            "folderize.type_changed", "folderize.target_ignored", "folderize.plan_stale"} <= codes
    fallback = _catalog()["usage.error"]
    for code in sorted(codes):
        assert code in _catalog(), code
        item = guidance_for([{"code": code, "severity": "error"}])["items"][0]
        assert item["hint"] and item["hint"] != fallback, code
