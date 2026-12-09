# tests/unit/test_published_examples.py — сводный план «обзор статусов, каталог тегов,
# перепривязка якорей», Задача 4 (bug-routing-docs-gap, решение D11): примеры команд в
# AGENTS.md и скилах исполняются, а не только читаются.
#
# Источник примеров — строки fenced-блоков и inline-код, начинающиеся с формы
# запуска (`todoc …`, `tools/todoc …`, `python3 -m todoc …`, обёртка
# `wsl … bash -lc "… python3 -m todoc …"`). Корень `demo` / `{ROOT}` заменяется
# копией демо; пример без `--root` исполняется с `--root` копии (агент запускает его
# внутри датасета). Read-only примеры из белого списка исполняются; мутирующие и с
# плейсхолдерами `<…>` пропускаются и считаются.
from __future__ import annotations

import re
import shlex
import shutil
from pathlib import Path

from click.testing import CliRunner
import pytest

from todoc.cli import cli

def _skip_derived(src, names):
    """Skip only the derived `.todoc/{history,index,cache}`: a data folder may be named `history`."""
    return {n for n in names if Path(src).name == ".todoc" and n in {"history", "index", "cache"}}


REPO = Path(__file__).resolve().parents[2]

SOURCES: dict[str, tuple[Path, str | None]] = {
    "AGENTS.md": (REPO / "AGENTS.md", "## Быстрая шпаргалка"),
    "dispatcher": (REPO / "src" / "todoc" / "data" / "agent-skill" / "todoc" / "SKILL.md", None),
    "todoc-backlog": (REPO / "demo" / "projects" / "core" / "harness" / "skills" / "process" / "todoc-backlog" / "SKILL.md", None),
    "todoc-docs": (REPO / "demo" / "projects" / "core" / "harness" / "skills" / "docs" / "todoc-docs" / "SKILL.md", None),
}

#: Read-only command paths the test executes.
READ_ONLY = {
    ("docs", "list"), ("docs", "search"), ("docs", "read"), ("docs", "tree"),
    ("records", "list"), ("skills", "tree"), ("skills", "read"), ("types", "list"),
    ("plan", "portfolio"), ("tags", "list"), ("validate",), ("status",), ("stale",),
}

#: Flags that turn an otherwise read-only command into a write.
WRITE_FLAGS = {"--apply", "--ack", "--reanchor"}

_FENCE = re.compile(r"^```[^\n]*\n(.*?)^```", re.M | re.S)
_INLINE = re.compile(r"`([^`\n]+)`")
_LAUNCH = re.compile(r"(?:^|\s)(?:tools/todoc|todoc|python3? -m todoc)\s")


def _section(text: str, heading: str | None) -> str:
    if heading is None:
        return text
    start = text.index(heading)
    following = re.search(r"^## ", text[start + len(heading):], re.M)
    return text[start:start + len(heading) + following.start()] if following else text[start:]


def _candidates(text: str) -> list[str]:
    lines: list[str] = []
    for block in _FENCE.findall(text):
        joined = re.sub(r"\s*\\\n\s*", " ", block)
        lines.extend(line.strip() for line in joined.splitlines())
    outside = _FENCE.sub("", text)
    lines.extend(span.strip() for span in _INLINE.findall(outside))
    return [line for line in lines if line and not line.startswith("#") and _LAUNCH.search(" " + line)]


def _argv(line: str) -> list[str] | None:
    """Arguments after the launcher, or None when the line is not a single command."""
    try:
        tokens = shlex.split(line)
    except ValueError:
        return None
    if tokens[:1] == ["wsl"] and "-lc" in tokens:
        return _argv(tokens[tokens.index("-lc") + 1])
    if "&&" in tokens:
        tokens = tokens[len(tokens) - tokens[::-1].index("&&"):]
    for index, token in enumerate(tokens):
        if token in ("todoc", "tools/todoc"):
            return tokens[index + 1:]
        if token == "-m" and tokens[index + 1:index + 2] == ["todoc"]:
            return tokens[index + 2:]
    return None


def _command_path(argv: list[str]) -> tuple[str, ...]:
    positional = [token for token in argv[:2] if not token.startswith("-")]
    return tuple(positional[:2]) if tuple(positional[:1]) not in READ_ONLY else tuple(positional[:1])


def _classify(argv: list[str]) -> str:
    if re.search(r"<[^>]+>|…", " ".join(argv)):
        return "placeholder"
    if _command_path(argv) not in READ_ONLY or WRITE_FLAGS.intersection(argv):
        return "not read-only"
    return "run"


def _with_root(argv: list[str], root: Path) -> list[str]:
    out = [str(root) if token == "{ROOT}" else token for token in argv]
    for index, token in enumerate(out[:-1]):
        if token == "--root" and out[index + 1] in ("demo", str(root)):
            out[index + 1] = str(root)
    # A bare example (`todoc validate`) is run where the agent runs it: inside the dataset.
    return out if "--root" in out else [*out, "--root", str(root)]


@pytest.fixture(scope="module")
def demo_copy(tmp_path_factory) -> Path:
    root = tmp_path_factory.mktemp("published") / "demo"
    shutil.copytree(REPO / "demo", root,
                    ignore=_skip_derived)
    return root


def test_extraction_forms():
    wrapped = ('wsl -d Ubuntu -- bash -lc "cd ~/projects/todoc && env PYTHONPATH=src '
               "python3 -m todoc docs list --root demo --doc-type 'a|b'\"")
    assert _argv(wrapped) == ["docs", "list", "--root", "demo", "--doc-type", "a|b"]
    assert _argv("tools/todoc validate --root demo") == ["validate", "--root", "demo"]
    assert _argv("echo 'unbalanced") is None
    assert _argv("printf todoc-free") is None
    text = "x\n```bash\ntodoc docs list --root demo \\\n  --limit 5\n# todoc comment\n```\n`todoc types list --root {ROOT}`"
    assert _candidates(text) == ["todoc docs list --root demo --limit 5", "todoc types list --root {ROOT}"]
    assert _classify(["docs", "read", "--id", "<id>"]) == "placeholder"
    assert _classify(["skills", "read", "--path", "<путь", "из", "дерева>"]) == "placeholder"
    assert _classify(["sync", "--root", "demo", "x.md"]) == "not read-only"
    assert _classify(["stale", "--root", "demo", "--ack", "x"]) == "not read-only"
    assert _classify(["validate", "--root", "demo"]) == "run"
    assert _with_root(["types", "list", "--root", "{ROOT}"], Path("/r")) == ["types", "list", "--root", "/r"]
    assert _with_root(["validate"], Path("/r")) == ["validate", "--root", "/r"]
    assert _section("a\n## B\nb\n## C\nc", "## B") == "## B\nb\n"
    assert _section("a\n## B\nb", "## B") == "## B\nb"


@pytest.mark.parametrize("source", sorted(SOURCES))
def test_published_examples_run(source, demo_copy):
    path, heading = SOURCES[source]
    text = _section(path.read_text(encoding="utf-8"), heading)
    executed: list[str] = []
    skipped: list[tuple[str, str]] = []
    failures: list[str] = []
    for line in _candidates(text):
        argv = _argv(line)
        if argv is None:
            skipped.append((line, "not a single command"))
            continue
        verdict = _classify(argv)
        if verdict != "run":
            skipped.append((line, verdict))
            continue
        result = CliRunner().invoke(cli, _with_root(argv, demo_copy))
        output = result.output + (result.stderr or "")
        # Deprecation is a warning on stderr; stdout carries data that may mention the word.
        if result.exit_code != 0 or "deprecat" in (result.stderr or "").lower():
            failures.append(f"exit {result.exit_code}: {line}\n    {output.strip()[:300]}")
        executed.append(line)
    report = "\n".join(f"  skipped ({why}): {line}" for line, why in skipped)
    assert not failures, "\n".join(failures) + "\n" + report
    assert executed, f"{source}: no executable read-only example\n{report}"
