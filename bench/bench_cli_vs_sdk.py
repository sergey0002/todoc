#!/usr/bin/env python3
"""CLI-chain vs PTC-SDK token/time benchmark (Stage 17, DESIGN-Q02).

Compares a batch-capture scenario — the case DESIGN-Q02 was filed for —
driven through repeated CLI subprocess calls against a single in-process
``todoc.sdk`` session.

CLI baseline (review-first convention): for each of N records a temp JSON
file, then two subprocess calls (``--preview`` and ``--apply``) = 2N calls
plus N temp files (P1-9 hazard). Metrics:

- **Tokens**: machine-readable output the agent must consume (CLI stdout
  envelopes) vs the compact SDK result dicts.
- **Time**: wall-clock for the whole scenario.
- **Temp files**: number of temporary JSON files the agent must create.

Usage:
    python3 bench/bench_cli_vs_sdk.py                 # full run on demo
    python3 bench/bench_cli_vs_sdk.py --root PATH     # custom dataset
    python3 bench/bench_cli_vs_sdk.py --count 10      # batch size
    python3 bench/bench_cli_vs_sdk.py --json out.json

Exit code: 0 when token reduction ≥ 70 %, else 1.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

REPO = Path(__file__).resolve().parent.parent


def run_cli(args: list[str], root: Path) -> tuple[dict, str]:
    """Run one CLI call; return (parsed_envelope, raw_stdout)."""
    proc = subprocess.run(
        [sys.executable, "-m", "todoc", *args],
        cwd=REPO,
        env={**os.environ, "PYTHONPATH": str(REPO / "src")},
        capture_output=True,
        text=True,
    )
    raw = proc.stdout
    try:
        return json.loads(raw), raw
    except json.JSONDecodeError:
        return {}, raw


def _record(index: int) -> dict:
    return {
        "record_id": f"bench-{index:04d}",
        "entity_type": "task",
        "title": f"Benchmark task {index}",
        "data": {"summary": f"summary {index}", "status": "open"},
    }


def scenario_cli(root: Path, count: int) -> tuple[int, int, dict]:
    """Batch capture as repeated CLI calls with temp files (DESIGN-Q02 baseline)."""
    tokens = 0
    payloads: dict[str, object] = {}
    started = time.perf_counter()
    temp_files = 0

    for index in range(count):
        record = _record(index)
        input_file = root / f".tmp-bench-{index:04d}.json"
        input_file.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        temp_files += 1

        preview, raw = run_cli(["--root", str(root), "records", "create", "--type", "task",
                                "--input-file", str(input_file), "--preview",
                                "--output", "json"], root)
        tokens += len(raw)
        payloads[f"preview_{index}"] = preview

        apply_res, raw = run_cli(["--root", str(root), "records", "create", "--type", "task",
                                  "--input-file", str(input_file), "--apply",
                                  "--output", "json"], root)
        tokens += len(raw)
        payloads[f"apply_{index}"] = apply_res

        input_file.unlink(missing_ok=True)

    elapsed = time.perf_counter() - started
    return tokens, int(elapsed * 1000), {"payloads": payloads, "temp_files": temp_files}


def scenario_sdk(root: Path, count: int) -> tuple[int, int, dict]:
    """The same batch in one SDK session: one plan build, one apply."""
    sys.path.insert(0, str(REPO / "src"))
    from todoc.sdk import open_session

    payloads: dict[str, object] = {}
    started = time.perf_counter()
    session = open_session(root, mode="readwrite")
    try:
        builder = session.batch_plan()
        for index in range(count):
            builder.create_record(_record(index))
        plan = builder.build()
        payloads["preview"] = plan.to_dict()

        result = session.apply_plan(plan, idempotency_key="bench-batch")
        payloads["apply"] = result.to_dict()
    finally:
        elapsed = time.perf_counter() - started

    serialized = json.dumps(payloads, ensure_ascii=False, default=str)
    return len(serialized), int(elapsed * 1000), {"payloads": payloads, "temp_files": 0}


def _repeat(fn, *args, repeats: int = 3) -> tuple[float, int, dict]:
    samples = []
    tokens = 0
    payloads: dict = {}
    for _ in range(repeats):
        tokens, elapsed_ms, payloads = fn(*args)
        samples.append(float(elapsed_ms))
    return statistics.median(samples), int(tokens), payloads


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(REPO / "demo"))
    parser.add_argument("--count", type=int, default=10, help="Records in the batch.")
    parser.add_argument("--json", default=None, help="Write JSON results to this path.")
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not (root / ".todoc" / "dataset.json").is_file():
        print(f"error: {root} has no .todoc/dataset.json", file=sys.stderr)
        return 2

    # A temp copy keeps the benchmark from mutating the demo dataset.
    with TemporaryDirectory() as tmp:
        work = Path(tmp) / "demo"
        shutil.copytree(root, work)
        cli_tokens, cli_ms, cli_payloads = _repeat(scenario_cli, work, args.count, repeats=args.repeats)
        sdk_tokens, sdk_ms, sdk_payloads = _repeat(scenario_sdk, work, args.count, repeats=args.repeats)

    token_reduction = 100.0 * (1 - sdk_tokens / cli_tokens) if cli_tokens else 0.0
    time_delta = 100.0 * (sdk_ms / cli_ms - 1) if cli_ms else 0.0
    result = {
        "scenario": f"records batch capture ({args.count} records, preview+apply)",
        "root": str(root),
        "cli": {"tokens": cli_tokens, "median_ms": cli_ms,
                "calls": 2 * args.count, "temp_files": args.count},
        "sdk": {"tokens": sdk_tokens, "median_ms": sdk_ms,
                "calls": 2, "temp_files": 0},
        "token_reduction_pct": round(token_reduction, 1),
        "time_delta_pct": round(time_delta, 1),
        "gate_min_token_reduction_pct": 70.0,
        "gate_pass": token_reduction >= 70.0,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.json:
        Path(args.json).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if result["gate_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
