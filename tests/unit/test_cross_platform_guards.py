"""Cross-platform guards for the history test suite (bug-history-tests-windows-chmod-line-endings).

Windows cannot run chmod-based access checks, and text-mode writes translate
``\\n`` to ``\\r\\n``. These structural assertions keep the history tests and the
journal writer cross-platform without a Windows runner.
"""

import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
HISTORY = REPO / "tests" / "unit" / "test_history.py"


def test_history_marks_chmod_tests_posix_only():
    text = HISTORY.read_text(encoding="utf-8")
    assert "posix_only = pytest.mark.skipif(sys.platform" in text
    assert "import sys" in text
    names = (
        "test_content_at_unreadable_file",
        "test_section_bounds_on_unreadable_file",
        "test_truncated_last_line_survives_unreadable_journal",
        "test_remove_object_survives_locked_directory",
        "test_trim_objects_survives_locked_directory",
        "test_trim_objects_reports_locked_orphan",
    )
    for name in names:
        idx = text.index(f"def {name}")
        assert "@posix_only" in text[max(0, idx - 120):idx], name


def test_history_revert_writes_bytes():
    text = HISTORY.read_text(encoding="utf-8")
    assert 'doc.write_bytes(plan["content"].encode("utf-8"))' in text


def test_history_git_repo_pins_autocrlf():
    text = HISTORY.read_text(encoding="utf-8")
    assert 'git("config", "core.autocrlf", "false")' in text


def test_journal_writes_binary():
    journal = REPO / "src" / "todoc" / "adapters" / "history" / "journal.py"
    text = journal.read_text(encoding="utf-8")
    assert 'open("ab")' in text
    assert ".encode(" in text


def test_current_platform_runs_posix_tests():
    # На Linux маркер не должен ничего пропускать — сценарии chmod активны.
    if sys.platform == "win32":
        return
    text = HISTORY.read_text(encoding="utf-8")
    assert 'sys.platform == "win32"' in text