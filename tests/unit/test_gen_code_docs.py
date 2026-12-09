"""Plan code-documentation-sdd, wave 2: the code facts generator ``tools/gen_code_docs.py``."""
from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("gen_code_docs", REPO / "tools" / "gen_code_docs.py")
gen = importlib.util.module_from_spec(SPEC)
sys.modules["gen_code_docs"] = gen  # dataclasses resolve annotations through sys.modules
SPEC.loader.exec_module(gen)


@pytest.fixture()
def mini(tmp_path: Path, monkeypatch):
    """A tiny code project and a data root that carries the demo entity types."""
    monkeypatch.setattr(gen, "REPO", tmp_path / "code")  # fact paths are repository-relative
    src = tmp_path / "code" / "pkg"
    (src / "sub").mkdir(parents=True)
    (src / "__init__.py").write_text('"""Package."""\n', encoding="utf-8")
    (src / "core.py").write_text('"""Core."""\nfrom pkg.sub import helper\n\ndef run():\n    raise Error("pkg.broken")\n\n'
                                 'def _private():\n    pass\n', encoding="utf-8")
    (src / "sub" / "__init__.py").write_text("", encoding="utf-8")
    (src / "sub" / "helper.py").write_text("VALUE = 1\n", encoding="utf-8")
    tests = tmp_path / "code" / "tests"
    tests.mkdir()
    (tests / "test_core.py").write_text("from pkg import core\n\ndef test_a():\n    pass\n\n"
                                        "class TestB:\n    def test_b(self):\n        pass\n", encoding="utf-8")
    root = tmp_path / "data"
    shutil.copytree(REPO / "demo" / ".todoc" / "entity_types", root / ".todoc" / "entity_types",
                    ignore=shutil.ignore_patterns("prompts"))
    project = gen.CodeProject("mini", "pkg", src, tests, "mini", "pkg.cli:main", None, "mini")
    return project, root


def _modules(project, root, *, check=False):
    return gen.write_facts(root, "mini", "code_module", gen.collect_modules(project), check=check)


def test_modules_are_deterministic_and_check_detects_drift(mini) -> None:
    project, root = mini
    written = _modules(project, root)
    assert "projects/mini/records/code_modules/core.json" in written
    snapshot = {p: (root / p).read_bytes() for p in written}
    assert _modules(project, root) == []
    assert {p: (root / p).read_bytes() for p in written} == snapshot
    assert _modules(project, root, check=True) == []
    core = root / "projects/mini/records/code_modules/core.json"
    data = json.loads(core.read_text(encoding="utf-8"))
    assert data["record_id"] == "code_module:mini-core"
    assert "run" in data["facts"]["public_symbols"] and "_private" not in data["facts"]["public_symbols"]
    data["facts"]["loc"] = 999
    core.write_text(json.dumps(data), encoding="utf-8")
    assert _modules(project, root, check=True) == ["projects/mini/records/code_modules/core.json"]


def test_human_fields_survive_and_gone_modules_are_marked_removed(mini) -> None:
    project, root = mini
    _modules(project, root)
    core = root / "projects/mini/records/code_modules/core.json"
    data = json.loads(core.read_text(encoding="utf-8"))
    data["responsibility"] = "Запуск."
    core.write_text(gen.dump_json(data), encoding="utf-8")
    (project.src / "sub" / "helper.py").unlink()
    changed = _modules(project, root)
    assert json.loads(core.read_text(encoding="utf-8"))["responsibility"] == "Запуск."
    helper = root / "projects/mini/records/code_modules/sub-helper.json"
    assert "projects/mini/records/code_modules/sub-helper.json" in changed
    assert json.loads(helper.read_text(encoding="utf-8"))["facts"]["removed"] is True
    assert helper.is_file()  # append-only: never deleted
    assert _modules(project, root) == []


def test_tests_and_diagnostics_collectors(mini) -> None:
    project, _root = mini
    suites = {item["record_id"]: item for item in gen.collect_tests(project)}
    suite = suites["test_suite:mini-core"]
    assert suite["facts"]["test_count"] == 2
    codes = {item["facts"]["code"] for item in gen.collect_diagnostics(project)}
    assert "pkg.broken" in codes


def test_diagnostics_render_marks_fix_equal_to_hint(mini) -> None:
    project, _root = mini
    codes = [
        {"facts": {"code": "pkg.a", "family": "pkg", "hint": "Do X."}, "cause": "Why.", "fix": "Do X."},
        {"facts": {"code": "pkg.b", "family": "pkg", "hint": None}, "cause": "Why.", "fix": "Do Y."},
    ]
    (_doc_id, text), = gen.render_diagnostics(project, codes).values()
    assert "| `pkg.a` | Do X. | Why. | = подсказка |" in text
    assert "| `pkg.b` | — | Why. | Do Y. |" in text


def test_cells_escape_pipes_and_link_syntax() -> None:
    assert gen._cell(None) == "—"
    assert gen._cell("a|b") == "a\\|b"
    assert gen._cell("см. [текст](путь)\nдальше") == "см. [текст]&#40;путь) дальше"


def test_choice_values_and_range_bounds_reach_the_reference() -> None:
    import click
    assert gen._type_facts(click.Choice(["json", "table"])) == {"choices": ["json", "table"]}
    assert gen._type_facts(click.IntRange(1, 500)) == {"range": {"min": 1, "max": 500}}
    assert gen._type_facts(click.STRING) == {}
    assert gen._type_label({"type": "choice", "choices": ["a", "b"]}) == "choice: a|b"
    assert gen._type_label({"type": "integer range", "range": {"min": 1, "max": None}}) == "integer range 1–"
    assert gen._type_label({"type": "integer range", "range": {"min": None, "max": None}}) == "integer range"
    assert gen._type_label({"type": "text"}) == "text"


def test_demo_records_and_views_are_up_to_date() -> None:
    """The committed demo facts match the code (gate of the plan's DoD)."""
    assert gen.main(["all", "--check", "--root", str(REPO / "demo")]) == 0


def test_counter_blocks_replace_only_the_marked_region(tmp_path: Path, monkeypatch) -> None:
    measured = {"documents": 10, "records": 4, "ignored": 2, "bugs": 3, "bugs_archived": 5, "commands": 7, "top_level": 5, "tests": 99,
                "types": {"dir_type": 1, "doc_type": 2, "entity_type": 3, "relation_type": 4},
                "per_project": {slug: {"documents": 2, "records": 1} for slug in gen.COUNTER_PROJECTS}}
    blocks = gen.counter_blocks(measured)
    assert set(blocks) == {"demo/projects/todoc/HOME.md", "README.md"}
    assert "| **весь `demo/`** (`todoc status`) | **10** | **4** |" in blocks["demo/projects/todoc/HOME.md"]
    assert "| Тестов | 99 " in blocks["README.md"] and "7 листовых (5 " in blocks["README.md"]
    assert "закрытые в `bugs/archive/` | 3 / 5 |" in blocks["demo/projects/todoc/HOME.md"]

    text = f"head\n{gen.COUNTER_BEGIN}\nstale 46\n{gen.COUNTER_END}\ntail\n"
    assert gen.replace_block(text, "fresh") == f"head\n{gen.COUNTER_BEGIN}\nfresh\n{gen.COUNTER_END}\ntail\n"
    with pytest.raises(SystemExit):
        gen.replace_block("no markers", "fresh")

    monkeypatch.setattr(gen, "REPO", tmp_path)
    monkeypatch.setattr(gen, "measure", lambda root: measured)
    for rel_path in blocks:
        (tmp_path / rel_path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel_path).write_text(text, encoding="utf-8")
    assert sorted(gen.counters(tmp_path, check=True)) == sorted(blocks)
    assert (tmp_path / "README.md").read_text(encoding="utf-8") == text  # --check writes nothing
    assert sorted(gen.counters(tmp_path, check=False)) == sorted(blocks)
    assert gen.counters(tmp_path, check=False) == []  # idempotent
