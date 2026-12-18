"""Plan code-documentation-sdd, task 18: user documentation examples are executable.

Every fenced block ```` ```bash doctest ```` in ``demo/projects/todoc/user/**/*.md`` runs as a
``bash -e`` script on a private copy of the demo (``--root demo`` resolves to the copy: the
working directory is the copy's parent) with ``todoc`` on ``PATH``. Inside a block:

* ``# expect: <regex>`` — the combined stdout+stderr of the block must match (``re.M``);
* ``# expect-exit: <n>`` — the block must end with this exit code (``set -e`` is off then).

Blocks of one document share the sandbox in order, like one shell session; ``HOME`` and
``XDG_STATE_HOME`` point into the sandbox, so window/state/trace writes stay there.

No network; each block has a 90 s timeout (a write/sync on a demo copy takes ~20–35 s on
the growing dataset, so 30 s timed out — bug found by the 2026-12-17 audit). A document
without doctest blocks is skipped.
"""
from __future__ import annotations

import os
import re
import shutil
import stat
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
USER_DOCS = REPO / "demo" / "projects" / "todoc" / "user"
FENCE = re.compile(r"^```bash doctest[^\n]*\n(.*?)^```\s*$", re.S | re.M)
TIMEOUT = 90


@dataclass
class Block:
    line: int
    script: str
    expects: list[str] = field(default_factory=list)
    exit_code: int | None = None


def parse_blocks(text: str) -> list[Block]:
    blocks = []
    for match in FENCE.finditer(text):
        body = match.group(1)
        block = Block(text.count("\n", 0, match.start()) + 1, body)
        for raw in body.splitlines():
            line = raw.strip()
            if line.startswith("# expect-exit:"):
                block.exit_code = int(line.split(":", 1)[1])
            elif line.startswith("# expect:"):
                block.expects.append(line.split(":", 1)[1].strip())
        blocks.append(block)
    return blocks


def _skip_derived(src: str, names: list[str]) -> set[str]:
    """The index is kept (no rebuild per copy); history and caches are not needed."""
    return {n for n in names if Path(src).name == ".todoc" and n in {"history", "cache"}}


def sandbox(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    shutil.copytree(REPO / "demo", tmp_path / "demo", ignore=_skip_derived)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    shim = bin_dir / "todoc"
    shim.write_text(f'#!/bin/sh\nexec "{sys.executable}" -m todoc "$@"\n', encoding="utf-8")
    shim.chmod(shim.stat().st_mode | stat.S_IEXEC)
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}",
           "PYTHONPATH": os.pathsep.join(str(REPO / p) for p in
                                         ("src", "packages/skill-manager/src", "packages/session-mining/src")),
           "NO_COLOR": "1", "XDG_STATE_HOME": str(tmp_path / "state"), "HOME": str(tmp_path / "home")}
    env.pop("TODOC_ROOT", None)
    return tmp_path, env


def run_block(block: Block, cwd: Path, env: dict[str, str]) -> list[str]:
    """Problems of one block (empty when it passes)."""
    flags = "" if block.exit_code is not None else "set -e\n"
    proc = subprocess.run(["bash", "-c", flags + block.script], cwd=str(cwd), env=env,
                          capture_output=True, text=True, timeout=TIMEOUT)
    output = proc.stdout + proc.stderr
    problems = []
    expected_exit = 0 if block.exit_code is None else block.exit_code
    if proc.returncode != expected_exit:
        problems.append(f"line {block.line}: exit {proc.returncode} != {expected_exit}\n{output[-1500:]}")
    for pattern in block.expects:
        if not re.search(pattern, output, re.M):
            problems.append(f"line {block.line}: no match for /{pattern}/\n{output[-1500:]}")
    return problems


def _user_docs() -> list[Path]:
    return sorted(USER_DOCS.rglob("*.md")) if USER_DOCS.is_dir() else []


@pytest.mark.parametrize("doc", _user_docs(), ids=lambda p: p.relative_to(USER_DOCS).as_posix())
def test_user_doc_examples_run(doc: Path, tmp_path: Path) -> None:
    blocks = parse_blocks(doc.read_text(encoding="utf-8"))
    if not blocks:
        pytest.skip("no doctest blocks")
    cwd, env = sandbox(tmp_path)
    problems = [p for block in blocks for p in run_block(block, cwd, env)]
    assert not problems, "\n\n".join(problems)


def test_harness_detects_broken_examples(tmp_path: Path) -> None:
    doc = """# Пример

```bash doctest
todoc --root demo docs list --project todoc --doc-type state_doc --output json
# expect: "ok": true
```

```bash doctest
todoc --root demo docs read --project todoc --id doc:does-not-exist --output json
# expect-exit: 3
# expect: docs\\.not_found
```

```bash doctest
echo hello
# expect: goodbye
```

```bash doctest
false
echo unreachable
```

```bash
echo not a doctest
```
"""
    blocks = parse_blocks(doc)
    assert [b.line for b in blocks] == [3, 8, 14, 19]
    assert blocks[1].exit_code == 3 and blocks[1].expects == [r"docs\.not_found"]
    cwd, env = sandbox(tmp_path)
    assert run_block(blocks[0], cwd, env) == []
    assert run_block(blocks[1], cwd, env) == []
    assert "no match for /goodbye/" in run_block(blocks[2], cwd, env)[0]
    assert "exit 1 != 0" in run_block(blocks[3], cwd, env)[0]
