"""Plan slug-ids-instead-of-numbers, задачи 5–6: ``tools/migrate_numbered_ids.py`` on a throwaway git tree.

The tree carries numbers the real table does not know by hand (128, 132, ADR-0007), so the generic
rules are what is tested: the number leaves the file name, title and H1; mentions become wikilinks in
prose and bare ids elsewhere; a table chain 128 → 132 never glues two reports together.
"""
from __future__ import annotations

import csv
import importlib.util
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("migrate_numbered_ids", REPO / "tools" / "migrate_numbered_ids.py")
mig = importlib.util.module_from_spec(SPEC)
sys.modules["migrate_numbered_ids"] = mig  # dataclasses resolve annotations through sys.modules
SPEC.loader.exec_module(mig)

BUGS = "demo/projects/todoc/bugs"


def _bug(number: str, slug: str, *, status: str = "open", title: str = "", body: str = "Тело.") -> str:
    path = f"{BUGS}/bug-{number}-{slug}.md"
    return (f'---\nid: "doc:{path.removeprefix("demo/")}"\ntitle: "BUG-{number}: {title or slug}"\n'
            f"doc_type: bug_report\nbug_id: BUG-{number}\nstatus: {status}\n---\n\n# BUG-{number}: {title or slug}\n\n"
            f"| Поле | Значение |\n|---|---|\n| Bug ID | BUG-{number} |\n\n{body}\n")


TREE = {
    f"{BUGS}/bug-128-alpha-thing.md": _bug("128", "alpha-thing", body="Связан с BUG-132; см. `BUG-132` в коде."),
    f"{BUGS}/bug-132-beta-thing.md": _bug("132", "beta-thing", body="Был BUG-128/132, а BUG-1370 — не номер."),
    f"{BUGS}/archive/bug-140-gamma.md": _bug("140", "gamma", status="duplicate",
                                             title="DUPLICATE of BUG-128: гамма"),
    "demo/projects/todoc/adr/0007-some-decision.md": (
        '---\nid: "doc:projects/todoc/adr/0007-some-decision.md"\ntitle: "ADR-0007: решение"\n'
        "doc_type: adr\nstatus: accepted\n---\n\n# ADR-0007: решение\n\nСм. [ADR-0007](0007-some-decision.md).\n"),
    "demo/projects/todoc/plan/p.md": (
        "# План\n\nЗакрыть BUG-128, BUG-132 и BUG-140; решение ADR-0007.\n\n```\ntodoc show BUG-128\n```\n\n"
        "Ссылка: [отчёт](../bugs/bug-128-alpha-thing.md).\n"
        "Строки перенумерованы: BUG-090 → BUG-128.\n"),
    "src/mod.py": "# BUG-132: guard\nKEY = \"BUG-128\"\n",
}


def _tree(tmp_path: Path, files: dict[str, str] = TREE) -> Path:
    root = tmp_path / "repo"
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", "commit", "-qm", "init"],
                   cwd=root, check=True)
    return root


def _read(root: Path, rel: str) -> str:
    return (root / rel).read_text(encoding="utf-8")


def test_preview_writes_nothing(tmp_path, capsys):
    root = _tree(tmp_path)
    assert mig.main(["--repo", str(root)]) == 0
    assert "entries=4 " in capsys.readouterr().out
    assert (root / f"{BUGS}/bug-128-alpha-thing.md").exists()
    assert not (root / mig.MAPPING).exists()


def test_apply_renames_rewrites_and_writes_the_table(tmp_path, capsys):
    root = _tree(tmp_path)
    assert mig.main(["--repo", str(root), "--apply"]) == 0
    out = capsys.readouterr().out
    assert "unresolved=0" in out and "kept=1" in out

    alpha = _read(root, f"{BUGS}/bug-alpha-thing.md")
    assert 'title: "alpha-thing"' in alpha and "# alpha-thing" in alpha
    assert "legacy_id: BUG-128" in alpha and "bug_id" not in alpha
    assert "| Bug ID | bug-alpha-thing |" in alpha  # own id, not a self-link
    assert "Связан с [[bug-beta-thing]]; см. `bug-beta-thing` в коде." in alpha
    assert 'id: "doc:projects/todoc/bugs/bug-alpha-thing.md"' in alpha

    beta = _read(root, f"{BUGS}/bug-beta-thing.md")
    # the group expands; the chain 128 → alpha, 132 → beta does not glue; BUG-1370 is not a number of the table
    assert "Был [[bug-alpha-thing]], bug-beta-thing, а BUG-1370 — не номер." in beta

    gamma = _read(root, f"{BUGS}/archive/bug-gamma.md")
    assert 'duplicate_of: "bug-alpha-thing"' in gamma

    adr = _read(root, "demo/projects/todoc/adr/adr-some-decision.md")
    assert 'legacy_id: "ADR-0007"' in adr and "# решение" in adr
    assert "См. [adr-some-decision](adr-some-decision.md)." in adr

    plan = _read(root, "demo/projects/todoc/plan/p.md")
    assert "Закрыть [[bug-alpha-thing]], [[bug-beta-thing]] и [[bug-gamma]]; решение [[adr-some-decision]]." in plan
    assert "todoc show bug-alpha-thing\n" in plan  # code block: bare id, no wikilink
    assert "[отчёт](../bugs/bug-alpha-thing.md)" in plan
    assert "Строки перенумерованы: BUG-090 → BUG-128." in plan  # historical line stays

    assert _read(root, "src/mod.py") == '# bug-beta-thing: guard\nKEY = "bug-alpha-thing"\n'

    with (root / mig.MAPPING).open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert [(r["legacy_id"], r["new_id"], r["legacy_path"]) for r in rows] == [
        ("ADR-0007", "adr-some-decision", "projects/todoc/adr/0007-some-decision.md"),
        ("BUG-128", "bug-alpha-thing", "projects/todoc/bugs/bug-128-alpha-thing.md"),
        ("BUG-132", "bug-beta-thing", "projects/todoc/bugs/bug-132-beta-thing.md"),
        ("BUG-140", "bug-gamma", "projects/todoc/bugs/archive/bug-140-gamma.md"),
    ]
    status = subprocess.run(["git", "status", "--short"], cwd=root, capture_output=True, text=True).stdout
    assert "R  demo/projects/todoc/bugs/bug-128-alpha-thing.md -> demo/projects/todoc/bugs/bug-alpha-thing.md" in [
        line[:1] + "  " + line[3:] for line in status.splitlines()]


def test_second_run_changes_nothing(tmp_path, capsys):
    root = _tree(tmp_path)
    mig.main(["--repo", str(root), "--apply"])
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    capsys.readouterr()
    assert mig.main(["--repo", str(root)]) == 0
    assert "entries=0 moves=0 changed_files=0" in capsys.readouterr().out


def test_invalid_new_slug_stops_before_writing(tmp_path):
    root = _tree(tmp_path, {f"{BUGS}/bug-150-кириллица.md": _bug("150", "кириллица")})
    try:
        mig.main(["--repo", str(root), "--apply"])
    except SystemExit as exc:
        assert "MANUAL_IDS" in str(exc)
    else:  # pragma: no cover - the guard must fire
        raise AssertionError("an invalid slug must stop the migration")
    assert (root / f"{BUGS}/bug-150-кириллица.md").exists()


def test_doubled_number_without_a_telling_word_refuses_apply(tmp_path, capsys):
    files = {
        f"{BUGS}/bug-034-history-tests-windows-chmod-line-endings.md": _bug("034", "history-tests-windows-chmod-line-endings"),
        f"{BUGS}/archive/bug-034-change-apply-target-outside-root.md": _bug("034", "change-apply-target-outside-root"),
        "demo/projects/todoc/plan/q.md": "# Q\n\nСм. BUG-034.\n",
    }
    root = _tree(tmp_path, files)
    assert mig.main(["--repo", str(root), "--apply"]) == 1
    assert "UNRESOLVED demo/projects/todoc/plan/q.md 3 BUG-034" in capsys.readouterr().out
    assert (root / f"{BUGS}/archive/bug-034-change-apply-target-outside-root.md").exists()


def test_catch_up_uses_the_table_and_converts_new_reports(tmp_path, capsys):
    """A branch forked before the migration: the table's ids for old numbers, the number stripped from new ones."""
    root = _tree(tmp_path)
    table = tmp_path / "id-migration.csv"
    table.write_text("legacy_id,new_id,path,project,status,legacy_path\n"
                     "BUG-128,bug-alpha-renamed,projects/todoc/bugs/bug-alpha-renamed.md,todoc,open,"
                     "projects/todoc/bugs/bug-128-alpha-thing.md\n", encoding="utf-8")
    assert mig.main(["--repo", str(root), "--catch-up", "--mapping", str(table), "--apply"]) == 0
    assert (root / f"{BUGS}/bug-alpha-renamed.md").exists()
    assert (root / f"{BUGS}/bug-beta-thing.md").exists()
    assert "[[bug-alpha-renamed]]" in _read(root, "demo/projects/todoc/plan/p.md")
    assert "legacy_id: BUG-132" in _read(root, f"{BUGS}/bug-beta-thing.md")
    assert not (root / mig.MAPPING).exists()


def test_catch_up_needs_a_mapping(tmp_path, capsys):
    root = _tree(tmp_path)
    try:
        mig.main(["--repo", str(root), "--catch-up"])
    except SystemExit as exc:
        assert exc.code == 2
    else:  # pragma: no cover
        raise AssertionError("--catch-up without --mapping is a usage error")


def test_groups_stop_at_another_kind_and_at_a_year():
    rewriter = mig.Rewriter({}, {"DESIGN-Q01": "design-q-a", "DESIGN-Q02": "design-q-b", "BUG-023": "bug-x",
                                 "BUG-024": "bug-y", "ADR-0003": "adr-c", "ADR-0004": "adr-d"}, {})
    assert rewriter.rewrite("x.md", "Решения DESIGN-Q01/Q02, BUG-023/024 и ADR-0003/0004.") == (
        "Решения [[design-q-a]], [[design-q-b]], [[bug-x]], [[bug-y]] и [[adr-c]], [[adr-d]].")
    assert rewriter.rewrite("x.md", "см. BUG-023, 2026-12-09") == "см. [[bug-x]], 2026-12-09"
    assert rewriter.rewrite("x.py", "BUG-023…BUG-024") == "bug-x, bug-y"


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", *args], cwd=root,
                          check=True, capture_output=True, text=True).stdout


def test_catch_up_then_merge_without_rename_conflicts(tmp_path):
    """Задача 6, шаг 2: a branch forked before the migration catches up, then merges master cleanly."""
    root = _tree(tmp_path)
    _git(root, "branch", "-M", "master")
    _git(root, "checkout", "-q", "-b", "feature")
    new_report = f"{BUGS}/bug-150-delta-thing.md"
    (root / new_report).write_text(_bug("150", "delta-thing", body="Похож на BUG-128."), encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "feature: a numbered report")

    _git(root, "checkout", "-q", "master")
    assert mig.main(["--repo", str(root), "--apply"]) == 0
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "migration")
    table = tmp_path / "id-migration.csv"
    table.write_text(_git(root, "show", f"master:{mig.MAPPING}"), encoding="utf-8")

    _git(root, "checkout", "-q", "feature")
    assert mig.main(["--repo", str(root), "--catch-up", "--mapping", str(table), "--apply"]) == 0
    assert not (root / mig.MAPPING).exists()  # the table arrives with the merge, a second copy would conflict
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "catch-up")
    merge = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", "merge", "-q",
                            "--no-edit", "master"], cwd=root, capture_output=True, text=True)
    assert merge.returncode == 0, merge.stdout + merge.stderr

    names = sorted(p.name for p in (root / BUGS).rglob("*.md"))
    assert names == ["bug-alpha-thing.md", "bug-beta-thing.md", "bug-delta-thing.md", "bug-gamma.md"]
    delta = _read(root, f"{BUGS}/bug-delta-thing.md")
    assert "legacy_id: BUG-150" in delta and "Похож на [[bug-alpha-thing]]." in delta
    assert "<<<<<<<" not in _read(root, "demo/projects/todoc/plan/p.md")


def test_catch_up_keeps_rename_records_and_is_idempotent(tmp_path):
    """A line naming the old stem next to its new name is a rename record: catch-up leaves it (rehearsal 2026-12-10)."""
    root = _tree(tmp_path)
    table = tmp_path / "id-migration.csv"
    table.write_text("legacy_id,new_id,path,project,status,legacy_path\n"
                     "BUG-128,bug-alpha-renamed,projects/todoc/bugs/bug-alpha-renamed.md,todoc,open,"
                     "projects/todoc/bugs/bug-128-alpha-thing.md\n", encoding="utf-8")
    log = "demo/projects/todoc/plan/log.md"
    (root / log).write_text("# Log\n\nПереименовано: `bug-128-alpha-thing.md` → `bug-alpha-renamed.md`.\n"
                            "Ссылка: [old](../bugs/bug-128-alpha-thing.md)\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "log")
    assert mig.main(["--repo", str(root), "--catch-up", "--mapping", str(table), "--apply"]) == 0
    text = _read(root, log)
    assert "`bug-128-alpha-thing.md` → `bug-alpha-renamed.md`" in text
    assert "(../bugs/bug-alpha-renamed.md)" in text
    snapshot = {p: p.read_bytes() for p in root.rglob("*") if p.is_file() and ".git" not in p.parts}
    assert mig.main(["--repo", str(root), "--catch-up", "--mapping", str(table), "--apply"]) == 0
    assert {p: p.read_bytes() for p in root.rglob("*") if p.is_file() and ".git" not in p.parts} == snapshot
