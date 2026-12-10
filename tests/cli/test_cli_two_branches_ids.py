"""Plan slug-ids-instead-of-numbers, критерий 3: two branches file bug reports on a temporary git repo.

Different slugs merge without conflicts and ``validate`` stays clean; one slug in one folder is a
git add/add conflict; one slug in two folders merges silently and ``validate`` reports
``identity.duplicate``.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from click.testing import CliRunner

from test_cli_interop import _run

REPO = Path(__file__).resolve().parents[2]
SECTIONS = ("Сводка", "Шаги воспроизведения", "Ожидаемое поведение", "Фактическое поведение", "Доказательства",
            "Воздействие", "Предложение по исправлению")
IGNORED = ".todoc/index/\n.todoc/cache/\n.todoc/history/\n.todoc/locks/\n.todoc/state/\n"


def _git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", *args], cwd=root,
                          capture_output=True, text=True, check=check)


def _report(root: Path, rel: str, title: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    sections = "".join(f"\n## {name}\n\n—\n" for name in SECTIONS)
    path.write_text(f'---\ntitle: "{title}"\ndoc_type: bug_report\nstatus: open\n---\n\n# {title}\n{sections}',
                    encoding="utf-8")


def _repo(tmp_path: Path) -> tuple[CliRunner, Path]:
    runner, root = CliRunner(), tmp_path / "kb"
    root.mkdir()
    assert _run(runner, ["init", "--apply", "--root", str(root), "--no-input"]).exit_code == 0
    shutil.copytree(REPO / "demo/.todoc/doc_types/bug_report", root / ".todoc/doc_types/bug_report")
    (root / "bugs" / "archive").mkdir(parents=True)
    (root / "bugs" / "archive" / ".keep").write_text("", encoding="utf-8")
    (root / ".gitignore").write_text(IGNORED, encoding="utf-8")
    _git(root, "init", "-q", "-b", "master")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    return runner, root


def _branch(root: Path, name: str, rel: str, title: str) -> None:
    _git(root, "checkout", "-q", "-b", name, "master")
    _report(root, rel, title)
    _git(root, "add", rel)
    _git(root, "commit", "-q", "-m", name)


def _land(root: Path, first: str, second: str) -> subprocess.CompletedProcess:
    """Merge ``first`` into master, then master into ``second`` (the usual catch-up of a branch)."""
    _git(root, "checkout", "-q", "master")
    _git(root, "merge", "-q", "--no-edit", first)
    _git(root, "checkout", "-q", second)
    return _git(root, "merge", "--no-edit", "master", check=False)


def _codes(runner: CliRunner, root: Path) -> list[str]:
    result = _run(runner, ["validate", "--all", "--root", str(root)])
    return [d["code"] for d in json.loads(result.stdout)["diagnostics"]]


def test_different_slugs_merge_clean(tmp_path):
    runner, root = _repo(tmp_path)
    _branch(root, "a", "bugs/bug-search-empty-query.md", "Поиск с пустым запросом")
    _branch(root, "b", "bugs/bug-tree-depth-off-by-one.md", "Глубина дерева на единицу больше")
    merged = _land(root, "a", "b")
    assert merged.returncode == 0, merged.stdout + merged.stderr
    assert _codes(runner, root) == []


def test_same_slug_same_folder_is_add_add_conflict(tmp_path):
    _runner, root = _repo(tmp_path)
    _branch(root, "a", "bugs/bug-same-defect.md", "Ветка A")
    _branch(root, "b", "bugs/bug-same-defect.md", "Ветка B")
    merged = _land(root, "a", "b")
    assert merged.returncode != 0
    assert "AA bugs/bug-same-defect.md" in _git(root, "status", "--porcelain").stdout


def test_same_slug_two_folders_is_identity_duplicate(tmp_path):
    runner, root = _repo(tmp_path)
    _branch(root, "a", "bugs/bug-same-defect.md", "Ветка A")
    _branch(root, "b", "bugs/archive/bug-same-defect.md", "Ветка B")
    merged = _land(root, "a", "b")
    assert merged.returncode == 0, merged.stdout + merged.stderr
    assert _codes(runner, root) == ["identity.duplicate", "identity.duplicate"]
