#!/usr/bin/env python3
"""Code facts generator of plan ``code-documentation-sdd`` (Р3=A): code → records → views.

Reads the source of the three code projects of this repository (``todoc``,
``skill-manager``, ``session-mining``) and keeps their documentation records
current inside the demo DATA_ROOT:

* ``modules``      — ``code_module`` per Python file (AST: public symbols, internal imports, tests);
* ``commands``     — ``cli_command`` per leaf Click command (parameters, help, effect/scope/formats);
* ``diagnostics``  — ``diagnostic_code`` per diagnostic/error code (guidance catalogue + AST);
* ``config``       — ``config_option`` per env variable, state key, dataset.json / .config.json key;
* ``tests``        — ``test_suite`` per test file (test count, internal imports);
* ``render``       — generated reference views ``references/{cli,diagnostics,config}.md``;
* ``coverage``     — documentation gaps (exit 1 unless every gap category is allowed);
* ``counters``     — live counters (status, type folders, commands, collected tests) into the
  whole generated page ``demo/projects/todoc/state/counters.generated.md`` (README and HOME link
  to it; ``-merge`` in ``.gitattributes``); not part of ``all`` because every new document
  changes it — run it before a commit and after a merge (``tools/after_merge.sh``).

The generator owns only the ``facts`` object of a record and whole files marked
``generated: true``; human fields (``responsibility``, ``purpose``, ``cause``,
``fix``, ``relations`` …) survive every run. A record whose code object
disappeared is kept with ``facts.removed: true`` (append-only). Two runs on one
commit give byte-identical files; no network; writes stay inside ``--root``.
After writing, the touched paths are finalized with ``todoc sync --apply``.
"""

from __future__ import annotations

import argparse
import ast
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable

REPO = Path(__file__).resolve().parents[1]
for _path in (REPO / "src", REPO / "packages" / "skill-manager" / "src", REPO / "packages" / "session-mining" / "src"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

CODE_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z0-9_]+)+$")
ENV_RE = re.compile(r"^(TODOC|SKILL_MANAGER|SESSION_MINING)_[A-Z0-9_]+$")
#: Options every todoc command carries; listed once in ``facts.common_options``.
COMMON_OPTIONS = {"roots", "output", "no_input", "log_level", "log_file", "log_stderr", "session_id",
                  "scope_project", "scope_projects", "scope_all_projects", "scope_no_core", "help"}
GENERATED_NOTE = ("<!-- Сгенерировано tools/gen_code_docs.py из записей проекта; руками не править — "
                  "правьте записи (purpose, cause, fix, effect) и перезапустите `render`. -->")


@dataclass(frozen=True)
class CodeProject:
    slug: str
    package: str            # import name
    src: Path               # package directory
    tests: Path
    program: str
    cli: str                # "module:attr"
    guidance: Path | None = None
    title: str = ""


PROJECTS: dict[str, CodeProject] = {
    "todoc": CodeProject("todoc", "todoc", REPO / "src" / "todoc", REPO / "tests", "todoc", "todoc.cli:cli",
                         REPO / "src" / "todoc" / "data" / "guidance" / "ru.json", "todoc"),
    "skill-manager": CodeProject("skill-manager", "skill_manager",
                                 REPO / "packages" / "skill-manager" / "src" / "skill_manager",
                                 REPO / "packages" / "skill-manager" / "tests", "skill-manager",
                                 "skill_manager.cli:main", None, "skill-manager"),
    "session-mining": CodeProject("session-mining", "session_mining",
                                  REPO / "packages" / "session-mining" / "src" / "session_mining",
                                  REPO / "packages" / "session-mining" / "tests", "session-mining",
                                  "session_mining.cli:main", None, "session-mining"),
}

#: entity type → records folder inside a project.
FOLDERS = {"code_module": "code_modules", "cli_command": "cli_commands", "diagnostic_code": "diagnostics",
           "config_option": "config_options", "test_suite": "test_suites"}


# --------------------------------------------------------------------------- helpers

def rel(path: Path) -> str:
    return path.resolve().relative_to(REPO).as_posix()


def sha256_text(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def kebab(text: str) -> str:
    out = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return out or "root"


def dump_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def py_files(base: Path) -> list[Path]:
    return sorted(p for p in base.rglob("*.py") if "__pycache__" not in p.parts)


def module_name(project: CodeProject, path: Path) -> str:
    parts = list(path.relative_to(project.src).with_suffix("").parts)
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join([project.package, *parts])


def module_local(project: CodeProject, path: Path) -> str:
    parts = list(path.relative_to(project.src).with_suffix("").parts)
    if parts[-1] == "__init__":
        parts = parts[:-1] + ["init"]
    return kebab("-".join(parts))


def record_id(type_id: str, project: str, local: str) -> str:
    return f"{type_id}:{project}-{local}"


def parse(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def str_constants(tree: ast.AST) -> set[str]:
    return {node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str)}


def imported_modules(tree: ast.Module, current: str, is_package: bool) -> set[str]:
    """Absolute dotted names that ``tree`` imports (``from a import b`` yields ``a`` and ``a.b``)."""
    out: set[str] = set()
    base_parts = current.split(".") if is_package else current.split(".")[:-1]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                anchor = base_parts[: len(base_parts) - (node.level - 1)] if node.level > 1 else base_parts
                prefix = ".".join(anchor + ([node.module] if node.module else []))
            else:
                prefix = node.module or ""
            if prefix:
                out.add(prefix)
                out.update(f"{prefix}.{alias.name}" for alias in node.names)
    return out


def module_index(project: CodeProject) -> dict[str, Path]:
    return {module_name(project, path): path for path in py_files(project.src)}


def internal_targets(names: Iterable[str], index: dict[str, Path], project: CodeProject, own: str | None = None) -> list[str]:
    hits = {name for name in names if name in index and name != own}
    return sorted(record_id("code_module", project.slug, module_local(project, index[name])) for name in hits)


# --------------------------------------------------------------------------- collectors

def collect_modules(project: CodeProject) -> list[dict[str, Any]]:
    index = module_index(project)
    tests = collect_test_imports(project, index)
    items = []
    for name, path in sorted(index.items(), key=lambda kv: rel(kv[1])):
        text = path.read_text(encoding="utf-8")
        tree = ast.parse(text)
        public = sorted({node.name for node in tree.body
                         if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                         and not node.name.startswith("_")})
        rid = record_id("code_module", project.slug, module_local(project, path))
        parts = path.relative_to(project.src).parts
        doc = ast.get_docstring(tree)
        items.append({
            "record_id": rid,
            "title": rel(path),
            "init": {"layer": parts[0] if len(parts) > 1 else "root"},
            "facts": {
                "path": rel(path),
                "loc": len(text.splitlines()),
                "sha256": sha256_text(text),
                "public_symbols": public,
                "imports_internal": internal_targets(imported_modules(tree, name, path.name == "__init__.py"),
                                                     index, project, own=name),
                "test_files": sorted(test for test, targets in tests.items() if rid in targets),
                "docstring": doc.strip().splitlines()[0] if doc else None,
            },
        })
    return items


def collect_test_imports(project: CodeProject, index: dict[str, Path]) -> dict[str, list[str]]:
    out = {}
    for path in py_files(project.tests):
        if not path.name.startswith("test_"):
            continue
        tree = parse(path)
        out[rel(path)] = internal_targets(imported_modules(tree, "tests.x", False), index, project)
    return out


def collect_tests(project: CodeProject) -> list[dict[str, Any]]:
    index = module_index(project)
    items = []
    for path in py_files(project.tests):
        if not path.name.startswith("test_"):
            continue
        text = path.read_text(encoding="utf-8")
        tree = ast.parse(text)
        count = sum(1 for node in ast.walk(tree)
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"))
        local_parts = list(path.relative_to(project.tests).with_suffix("").parts)
        local_parts[-1] = local_parts[-1].removeprefix("test_")
        items.append({
            "record_id": record_id("test_suite", project.slug, kebab("-".join(local_parts))),
            "title": rel(path),
            "init": {},
            "facts": {"path": rel(path), "test_count": count,
                      "imports_internal": internal_targets(imported_modules(tree, "tests.x", False), index, project),
                      "sha256": sha256_text(text)},
        })
    return items


def load_cli(project: CodeProject) -> Any:
    import importlib

    import click
    module_name_, attr = project.cli.split(":")
    module = importlib.import_module(module_name_)
    obj = getattr(module, attr)
    if not isinstance(obj, click.Command):  # entry point function: find the click group in the module
        groups = [value for value in vars(module).values() if isinstance(value, click.Group)]
        obj = groups[0]
    return obj


def walk_click(command: Any, path: tuple[str, ...] = ()) -> Iterable[tuple[tuple[str, ...], Any]]:
    import click
    if isinstance(command, click.Group):
        for name in sorted(command.commands):
            yield from walk_click(command.commands[name], path + (name,))
    else:
        yield path, command


def _default(value: Any) -> Any:
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, (list, tuple)):
        return [_default(item) for item in value]
    return None  # click sentinels and callables are not facts


def _type_facts(param_type: Any) -> dict[str, Any]:
    """Значения выбора и границы диапазона — то, что `--help` показывает, а имя типа теряет."""
    import click
    facts: dict[str, Any] = {}
    if isinstance(param_type, click.Choice):
        facts["choices"] = [str(c) for c in param_type.choices]
    if isinstance(param_type, (click.IntRange, click.FloatRange)):
        facts["range"] = {"min": param_type.min, "max": param_type.max}
    return facts


def collect_commands(project: CodeProject) -> list[dict[str, Any]]:
    import click
    root = load_cli(project)
    meta: dict[tuple[str, ...], Any] = {}
    if project.slug == "todoc":
        from todoc.output.capabilities import command_inventory
        meta = {item.path: item.metadata for item in command_inventory(root) if not item.group}
    items = []
    for path, command in walk_click(root):
        params, common = [], []
        for param in command.params:
            if param.name in COMMON_OPTIONS:
                common.append(param.name)
                continue
            params.append({
                "name": param.name,
                "spellings": sorted(getattr(param, "opts", []) + getattr(param, "secondary_opts", [])),
                "kind": "argument" if isinstance(param, click.Argument) else "option",
                "type": param.type.name,
                **_type_facts(param.type),
                "required": bool(param.required),
                "multiple": bool(getattr(param, "multiple", False) or getattr(param, "nargs", 1) == -1),
                "default": _default(None if getattr(param, "is_flag", False) and param.default is False else param.default),
                "help": (getattr(param, "help", None) or None),
            })
        help_text = (command.help or command.short_help or "").strip() or None
        info = meta.get(path)
        facts = {
            "argv": [project.program, *path],
            "effect": getattr(info, "effect", None),
            "scope": getattr(info, "scope", None),
            "formats": list(getattr(info, "formats", ()) or ()),
            "parameters": params,
            "common_options": sorted(common),
            "help": help_text,
            "deprecated": bool(getattr(command, "deprecated", False)),
        }
        facts["sha256"] = sha256_text(json.dumps(facts, ensure_ascii=False, sort_keys=True))
        items.append({
            "record_id": record_id("cli_command", project.slug, kebab("-".join(path))),
            "title": " ".join(facts["argv"]),
            "init": {"program": project.program},
            "facts": facts,
        })
    return items


#: Module constant names that hold diagnostic codes (even if unused yet): ``CODE``,
#: ``DEPENDENCY_MISSING``, ``BACKEND_UNAVAILABLE``; not file names or state keys.
CODE_CONSTANT_TOKENS = ("CODE", "DIAG", "MISSING", "CHANGED", "UNAVAILABLE", "UNKNOWN", "INVALID",
                        "FAILED", "ERROR", "UNSAFE", "DUPLICATE", "UNSUPPORTED", "AMBIGUOUS",
                        "UNRESOLVED", "VIOLATION", "DENIED", "CORRUPT", "DISALLOWED", "OUTSIDE")


def _module_code_constants(tree: ast.AST) -> dict[str, str]:
    """String constants assigned at module level whose value looks like a diagnostic code."""
    out: dict[str, str] = {}
    for node in getattr(tree, "body", ()):
        if isinstance(node, ast.Assign):
            targets, value = node.targets, node.value
        elif isinstance(node, ast.AnnAssign):
            targets, value = [node.target], node.value
        else:
            continue
        if not (isinstance(value, ast.Constant) and isinstance(value.value, str)
                and CODE_RE.match(value.value)):
            continue
        for target in targets:
            if isinstance(target, ast.Name):
                out[target.id] = value.value
    return out


def _expr_codes(node: ast.AST | None, constants: dict[str, str]) -> set[str]:
    """Code strings in a value expression: constants, names, both ``IfExp`` branches, tuple/list items."""
    if node is None:
        return set()
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return {node.value} if CODE_RE.match(node.value) else set()
    if isinstance(node, ast.Name):
        return {constants[node.id]} if node.id in constants else set()
    if isinstance(node, ast.IfExp):
        return _expr_codes(node.body, constants) | _expr_codes(node.orelse, constants)
    if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
        return set().union(*(_expr_codes(item, constants) for item in node.elts))
    return set()


def code_literals(tree: ast.AST) -> set[str]:
    """Diagnostic codes of a module: literals in ``*Error``/``*Exception``/``diag``/wrappers,
    ``code=...``, ``{"code": ...}``, ``IfExp``/loop-tuple values and module code constants."""
    constants = _module_code_constants(tree)
    out: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else ""
            candidates = [kw.value for kw in node.keywords if kw.arg == "code"]
            if name.endswith(("Error", "Exception")) or name in {
                    "diag", "diagnostic", "Diagnostic", "_diag", "_finding", "_located"}:
                candidates += node.args[:3]
            for candidate in candidates:
                out.update(_expr_codes(candidate, constants))
        elif isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values):
                if isinstance(key, ast.Constant) and key.value == "code":
                    out.update(_expr_codes(value, constants))
        elif isinstance(node, (ast.For, ast.AsyncFor)):
            names = {child.id for child in ast.walk(node.target) if isinstance(child, ast.Name)}
            if any("code" in name.lower() or "diag" in name.lower() for name in names):
                out.update(_expr_codes(node.iter, constants))
    out.update(value for name, value in constants.items()
               if any(token in name.upper() for token in CODE_CONSTANT_TOKENS))
    return {code for code in out if CODE_RE.match(code)}


def collect_diagnostics(project: CodeProject) -> list[dict[str, Any]]:
    catalogue: dict[str, Any] = {}
    if project.guidance is not None and project.guidance.is_file():
        catalogue = json.loads(project.guidance.read_text(encoding="utf-8"))
    index = module_index(project)
    literals: dict[str, set[str]] = {}
    codes: set[str] = set(catalogue)
    for name, path in index.items():
        tree = parse(path)
        codes |= code_literals(tree)
        literals[rel(path)] = str_constants(tree)
    items = []
    for code in sorted(codes):
        entry = catalogue.get(code)
        hint = entry if isinstance(entry, str) else (entry or {}).get("hint")
        items.append({
            "record_id": record_id("diagnostic_code", project.slug, kebab(code)),
            "title": code,
            "init": {"program": project.program},
            "facts": {
                "code": code,
                "family": code.split(".")[0],
                "hint": hint,
                "skills": sorted((entry or {}).get("skills") or []) if isinstance(entry, dict) else [],
                "docs": sorted((entry or {}).get("docs") or []) if isinstance(entry, dict) else [],
                "emitted_in": sorted(path for path, consts in literals.items() if code in consts),
                "in_catalogue": code in catalogue,
            },
        })
    return items


def _dataset_keys(trees: dict[str, ast.Module]) -> set[str]:
    keys: set[str] = set()
    with tempfile.TemporaryDirectory() as tmp:
        from todoc.config import init_dataset
        init_dataset(Path(tmp))
        keys |= set(json.loads((Path(tmp) / ".todoc" / "dataset.json").read_text(encoding="utf-8")))
    for tree in trees.values():  # dataset.get("x") / dataset["x"]
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "get" \
                    and isinstance(node.func.value, ast.Name) and node.func.value.id == "dataset" and node.args \
                    and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                keys.add(node.args[0].value)
    return keys


def collect_config(project: CodeProject) -> list[dict[str, Any]]:
    index = module_index(project)
    trees = {rel(path): parse(path) for path in index.values()}
    consts = {path: str_constants(tree) for path, tree in trees.items()}
    found: dict[tuple[str, str], None] = {}
    for strings in consts.values():
        for value in strings:
            if ENV_RE.match(value) and value.split("_")[0] == project.package.split("_")[0].upper():
                found[("env", value)] = None
    if project.slug == "todoc":
        from todoc.application.folder_config import _KNOWN_FIELDS
        from todoc.application.state import ALLOWED_KEYS_V1
        found.update({("state", key): None for key in ALLOWED_KEYS_V1})
        found.update({("folder", key): None for key in _KNOWN_FIELDS})
        found.update({("dataset", key): None for key in _dataset_keys(trees)})
    items = []
    for scope, name in sorted(found):
        items.append({
            "record_id": record_id("config_option", project.slug, kebab(f"{scope}-{name}")),
            "title": f"{name} ({scope})",
            "init": {"scope": scope},
            "facts": {"name": name, "read_in": sorted(path for path, strings in consts.items() if name in strings)},
        })
    return items


COLLECTORS: dict[str, tuple[str, Callable[[CodeProject], list[dict[str, Any]]]]] = {
    "modules": ("code_module", collect_modules),
    "commands": ("cli_command", collect_commands),
    "diagnostics": ("diagnostic_code", collect_diagnostics),
    "config": ("config_option", collect_config),
    "tests": ("test_suite", collect_tests),
}


# --------------------------------------------------------------------------- writing records

def record_path(root: Path, project: str, type_id: str, rid: str) -> Path:
    local = rid.split(":", 1)[1].removeprefix(f"{project}-")
    return root / "projects" / project / "records" / FOLDERS[type_id] / f"{local}.json"


def template(root: Path, type_id: str) -> dict[str, Any]:
    return json.loads((root / ".todoc" / "entity_types" / type_id / "template.json").read_text(encoding="utf-8"))


def write_facts(root: Path, project: str, type_id: str, items: list[dict[str, Any]], *, check: bool) -> list[str]:
    """Write ``facts`` of every item; returns changed (or, with ``check``, stale) paths relative to ``root``."""
    changed: list[str] = []
    seen: set[Path] = set()
    base = template(root, type_id)
    for item in items:
        path = record_path(root, project, type_id, item["record_id"])
        seen.add(path)
        if path.is_file():
            data = json.loads(path.read_text(encoding="utf-8"))
            data["facts"] = item["facts"]
        else:
            data = {**base, "record_id": item["record_id"], "title": item["title"], **item["init"],
                    "facts": item["facts"]}
        text = dump_json(data)
        if not path.is_file() or path.read_text(encoding="utf-8") != text:
            changed.append(path.relative_to(root).as_posix())
            if not check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
    folder = root / "projects" / project / "records" / FOLDERS[type_id]
    for path in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        if path in seen:
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        if not data.get("facts", {}).get("removed"):
            data.setdefault("facts", {})["removed"] = True
            changed.append(path.relative_to(root).as_posix())
            if not check:
                path.write_text(dump_json(data), encoding="utf-8")
    return changed


# --------------------------------------------------------------------------- reading records

def load_records(root: Path, project: str, type_id: str) -> list[dict[str, Any]]:
    folder = root / "projects" / project / "records" / FOLDERS.get(type_id, "")
    if type_id not in FOLDERS:
        folder = root / "projects" / project / "records" / {"requirement": "requirements",
                                                            "capability": "capabilities"}[type_id]
    if not folder.is_dir():
        return []
    out = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(folder.glob("*.json"))]
    return [item for item in out if not item.get("facts", {}).get("removed")]


# --------------------------------------------------------------------------- render

def _cell(text: Any) -> str:
    # Cells quote catalog text verbatim: escape table pipes and break link syntax (a hint may show "[text](path)").
    return ((str(text) if text not in (None, "") else "—").replace("|", "\\|").replace("](", "]&#40;")
            .replace("\n", " "))


def _type_label(param: dict[str, Any]) -> str:
    """`choice: a|b`, `integer range 1–500` — значения, которые иначе видны только в `--help`."""
    if param.get("choices"):
        return f"{param['type']}: " + "|".join(param["choices"])
    bounds = param.get("range")
    if bounds and (bounds["min"] is not None or bounds["max"] is not None):
        low = "" if bounds["min"] is None else bounds["min"]
        high = "" if bounds["max"] is None else bounds["max"]
        return f"{param['type']} {low}–{high}"
    return param["type"]


def _front_matter(doc_id: str, title: str, audience: list[str], existing: Path, *, doc_type: str = "reference") -> str:
    keep = ""
    if existing.is_file():
        match = re.match(r"^---\n(.*?)\n---\n", existing.read_text(encoding="utf-8"), re.S)
        if match:
            keep = "".join(line + "\n" for line in match.group(1).splitlines()
                           if line.startswith(("created:", "updated:")))
    if not keep:  # a new view: dates like `docs new` would set; later bumps belong to `todoc sync`
        today = datetime.date.today().isoformat()
        keep = f"created: {today}\nupdated: {today}\n"
    if doc_type == "reference":
        kind = "diataxis: reference\n"
        tags = "tags: [reference, generated]\n"
    else:
        kind = "status: active\n"
        tags = "tags: [state, generated, counters]\n"
    return ("---\n" f"id: {doc_id}\n" f"title: \"{title}\"\n" f"doc_type: {doc_type}\n" "lang: ru\n"
            f"{keep}" "generated: true\n" f"{kind}" f"audience: [{', '.join(audience)}]\n"
            f"{tags}" "---\n\n")


def render_cli(project: CodeProject, commands: list[dict[str, Any]]) -> dict[str, tuple[str, str]]:
    """``references/cli/<group>.md`` per top-level group (todoc) or one ``references/cli.md`` (packages)."""
    groups: dict[str, list[dict[str, Any]]] = {}
    for cmd in commands:
        argv = cmd["facts"]["argv"]
        key = argv[1] if project.slug == "todoc" and len(argv) > 2 else "_all"
        groups.setdefault(key, []).append(cmd)
    pages: dict[str, tuple[str, str]] = {}
    for key, items in sorted(groups.items()):
        lines = []
        for cmd in sorted(items, key=lambda c: c["facts"]["argv"]):
            f = cmd["facts"]
            lines += [f"## `{' '.join(f['argv'])}`", ""]
            if cmd.get("purpose"):
                lines += [f"**Назначение:** {cmd['purpose']}", ""]
            if f.get("help"):
                lines += [f["help"].split("\n\n")[0].strip(), ""]
            meta = [f"эффект `{f['effect']}`" if f.get("effect") else None,
                    f"область `{f['scope']}`" if f.get("scope") else None,
                    "форматы " + ", ".join(f"`{x}`" for x in f["formats"]) if f.get("formats") else None,
                    "**устарела**" if f.get("deprecated") else None]
            meta = [m for m in meta if m]
            if meta:
                lines += ["- " + "; ".join(meta), ""]
            if f["parameters"]:
                lines += ["| Параметр | Тип | Обяз. | По умолчанию | Описание |", "|---|---|---|---|---|"]
                for p in f["parameters"]:
                    name = ", ".join(f"`{s}`" for s in p["spellings"]) or f"`{p['name'].upper()}`"
                    lines.append(f"| {name} | {_cell(_type_label(p))}{' …' if p['multiple'] else ''} | "
                                 f"{'да' if p['required'] else ''} | {_cell(p['default'])} | {_cell(p.get('help'))} |")
                lines.append("")
            for example in cmd.get("examples") or []:
                lines += ["```bash", " ".join(example["argv"]), "```", ""]
            lines += [f"Запись: `{cmd['record_id']}`.", ""]
        if project.slug == "todoc":
            name = "root" if key == "_all" else key
            rel_path = f"references/cli/{name}.md"
            title = f"Справочник CLI todoc: {'команды верхнего уровня' if key == '_all' else key}"
            doc_id = f"doc:{project.slug}-ref-cli-{name}"
        else:
            rel_path, title, doc_id = "references/cli.md", f"Справочник CLI {project.program}", f"doc:{project.slug}-ref-cli"
        body = [f"# {title}", "", GENERATED_NOTE, "",
                f"Команд: {len(items)}. Общие для всех команд опции (`--root`, `--output`, `--project`, "
                "`--log-*` …) перечислены в `facts.common_options` записей." if project.slug == "todoc" else
                f"Команд: {len(items)}.", "", *lines]
        pages[rel_path] = (doc_id, title + "\n" + "\n".join(body))
    if project.slug == "todoc":  # entry page: makes every group reachable from HOME and stands in for the old docs/state/cli.md
        title = "Справочник CLI todoc"
        rows = [f"| [{'команды верхнего уровня' if key == '_all' else key}]({'root' if key == '_all' else key}.md) "
                f"| {len(items)} |" for key, items in sorted(groups.items())]
        body = [f"# {title}", "", GENERATED_NOTE, "",
                f"Команд: {len(commands)} в {len(groups)} группах. Каждая страница — параметры, эффект, "
                "область и примеры команд группы; машиночитаемый источник — записи `cli_command` "
                "(`todoc records list --type cli_command --project todoc`).", "",
                "| Группа | Команд |", "|---|---|", *rows]
        pages["references/cli/README.md"] = (f"doc:{project.slug}-ref-cli", title + "\n" + "\n".join(body))
    return pages


def render_diagnostics(project: CodeProject, codes: list[dict[str, Any]]) -> dict[str, tuple[str, str]]:
    families: dict[str, list[dict[str, Any]]] = {}
    for item in codes:
        families.setdefault(item["facts"]["family"], []).append(item)
    title = f"Справочник диагностик {project.program}"
    lines = [f"# {title}", "", GENERATED_NOTE, "",
             f"Кодов: {len(codes)} в {len(families)} семействах. Подсказка — из каталога guidance; "
             "причина и исправление — человеческие поля записи `diagnostic_code` "
             "(«= подсказка» — исправление совпадает с подсказкой). Разбор частых ситуаций — "
             "`user/troubleshooting/`.", ""]
    for family, items in sorted(families.items()):
        lines += [f"## {family}", "", "| Код | Подсказка | Причина | Исправление |", "|---|---|---|---|"]
        for item in sorted(items, key=lambda i: i["facts"]["code"]):
            f = item["facts"]
            fix = item.get("fix")
            fix_cell = "= подсказка" if fix and fix == f.get("hint") else _cell(fix)
            lines.append(f"| `{f['code']}` | {_cell(f.get('hint'))} | {_cell(item.get('cause'))} | {fix_cell} |")
        lines.append("")
    return {"references/diagnostics.md": (f"doc:{project.slug}-ref-diagnostics", title + "\n" + "\n".join(lines))}


def render_config(project: CodeProject, options: list[dict[str, Any]]) -> dict[str, tuple[str, str]]:
    title = f"Справочник конфигурации {project.program}"
    names = {"env": "Переменные окружения", "state": "Ключи состояния (state.json)",
             "dataset": "Ключи .todoc/dataset.json", "folder": "Ключи .config.json папки", "module": "Константы модулей"}
    lines = [f"# {title}", "", GENERATED_NOTE, "", f"Параметров: {len(options)}.", ""]
    for scope in ("env", "state", "dataset", "folder", "module"):
        items = [o for o in options if o.get("scope") == scope]
        if not items:
            continue
        lines += [f"## {names[scope]}", "", "| Имя | По умолчанию | Эффект | Читается в |", "|---|---|---|---|"]
        for item in sorted(items, key=lambda o: o["facts"]["name"]):
            f = item["facts"]
            read_in = ", ".join(f"`{p.split('/')[-1]}`" for p in f["read_in"][:4]) + (" …" if len(f["read_in"]) > 4 else "")
            lines.append(f"| `{f['name']}` | {_cell(item.get('default'))} | {_cell(item.get('effect'))} | {read_in or '—'} |")
        lines.append("")
    return {"references/config.md": (f"doc:{project.slug}-ref-config", title + "\n" + "\n".join(lines))}


def render(root: Path, project: CodeProject, *, check: bool) -> list[str]:
    pages: dict[str, tuple[str, str]] = {}
    pages.update(render_cli(project, load_records(root, project.slug, "cli_command")))
    pages.update(render_diagnostics(project, load_records(root, project.slug, "diagnostic_code")))
    pages.update(render_config(project, load_records(root, project.slug, "config_option")))
    changed = []
    for rel_path, (doc_id, payload) in sorted(pages.items()):
        title, body = payload.split("\n", 1)
        path = root / "projects" / project.slug / rel_path
        audience = ["user", "agent", "developer"]
        text = _front_matter(doc_id, title, audience, path) + body.rstrip() + "\n"
        old = path.read_text(encoding="utf-8") if path.is_file() else None
        if old is None or _strip_dates(old) != _strip_dates(text):
            changed.append(path.relative_to(root).as_posix())
            if not check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
    return changed


def _strip_dates(text: str) -> str:
    return re.sub(r"^(created|updated): .*\n", "", text, flags=re.M)


# --------------------------------------------------------------------------- coverage

def _documents(root: Path, project: str) -> list[tuple[str, str, str]]:
    """``(path, doc_type-ish, text)`` of human Markdown documents of a project (not generated)."""
    out = []
    for path in sorted((root / "projects" / project).rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        if re.search(r"^generated: true$", text, re.M):
            continue
        match = re.search(r"^doc_type: (\S+)$", text, re.M)
        out.append((path.relative_to(root).as_posix(), match.group(1) if match else "", text))
    return out


def coverage(root: Path, project: CodeProject) -> dict[str, Any]:
    docs = _documents(root, project.slug)
    user_docs = "\n".join(text for _p, kind, text in docs if kind in ("howto", "tutorial", "troubleshooting", "reference"))
    commands = load_records(root, project.slug, "cli_command")
    codes = load_records(root, project.slug, "diagnostic_code")
    modules = load_records(root, project.slug, "code_module")
    requirements = load_records(root, project.slug, "requirement")
    capabilities = load_records(root, project.slug, "capability")
    suites = load_records(root, project.slug, "test_suite")
    verified = {rel_["target"]["id"] for suite in suites for rel_ in suite.get("relations") or []
                if rel_.get("type_id") == "verifies"}
    gaps = {
        "commands_without_user_doc": sorted(c["record_id"] for c in commands
                                            if " ".join(c["facts"]["argv"][1:]) not in user_docs),
        "commands_without_purpose": sorted(c["record_id"] for c in commands if not c.get("purpose")),
        "codes_without_cause_fix": sorted(c["record_id"] for c in codes if not (c.get("cause") and c.get("fix"))),
        "modules_without_responsibility": sorted(m["record_id"] for m in modules if not m.get("responsibility")),
        "requirements_without_verifies": sorted(r["record_id"] for r in requirements if r["record_id"] not in verified),
        "capabilities_without_requirements": sorted(
            c["record_id"] for c in capabilities if not any(r.get("capability") == c["record_id"] for r in requirements)),
    }
    totals = {"commands": len(commands), "codes": len(codes), "modules": len(modules),
              "requirements": len(requirements), "capabilities": len(capabilities), "test_suites": len(suites)}
    return {"project": project.slug, "totals": totals, "gaps": {k: len(v) for k, v in gaps.items()}, "items": gaps}


# --------------------------------------------------------------------------- counters

#: The one file the counters live in (plan slug-ids-instead-of-numbers, task 12): a whole generated page,
#: so a merge never conflicts on numbers inside hand-written README/HOME text.
COUNTERS_PAGE = "projects/todoc/state/counters.generated.md"
COUNTERS_DOC_ID = "doc:todoc-counters"
COUNTER_PROJECTS = ("core", "todoc", "skill-manager", "session-mining", "shop-demo")
TYPE_KINDS = ("dir_type", "doc_type", "entity_type", "relation_type")


def measure(root: Path) -> dict[str, Any]:
    """Live counters of the demo and the repository; the only source for counter blocks."""
    def todoc_json(*args: str) -> dict[str, Any]:
        proc = subprocess.run([str(REPO / "tools" / "todoc"), *args, "--root", str(root), "--output", "json"],
                              capture_output=True, text=True, cwd=str(REPO))
        return json.loads(proc.stdout)["data"]["result"]

    dataset = todoc_json("status")["datasets"][0]
    index = root / ".todoc" / "index" / "current"
    paths = {name: [item["path"] for item in json.loads((index / f"{name}.json").read_text(encoding="utf-8"))]
             for name in ("documents", "records")}
    per_project = {slug: {name: sum(1 for path in items if path.startswith(f"projects/{slug}/"))
                          for name, items in paths.items()} for slug in COUNTER_PROJECTS}
    types = {kind: len(list((root / ".todoc" / f"{kind}s").glob("*/type.json"))) for kind in TYPE_KINDS}
    commands = [c for c in load_records(root, "todoc", "cli_command") if not c["facts"].get("removed")]
    top_level = {c["facts"]["argv"][1] for c in commands}
    collected = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider"],
                               capture_output=True, text=True, cwd=str(REPO),
                               env={**os.environ, "PYTHONPATH": os.pathsep.join(
                                   ["src", "packages/skill-manager/src", "packages/session-mining/src"])})
    tests = re.search(r"(\d+) tests? collected", collected.stdout)
    bugs = len(list(root.glob("projects/*/bugs/bug-*.md")))
    bugs_archived = len(list(root.glob("projects/*/bugs/archive/bug-*.md")))
    return {"documents": dataset["documents"], "records": dataset["records"], "ignored": dataset["ignored"],
            "per_project": per_project, "types": types, "commands": len(commands), "top_level": len(top_level),
            "tests": int(tests.group(1)) if tests else 0, "bugs": bugs,
            "bugs_archived": bugs_archived}


def counter_page(m: dict[str, Any]) -> str:
    """Body of :data:`COUNTERS_PAGE` (without front matter)."""
    t = m["types"]
    types = f"{t['dir_type']} `dir_type`, {t['doc_type']} `doc_type`, {t['entity_type']} `entity_type`, {t['relation_type']} `relation_type`"
    return "\n".join([
        "# Счётчики демо и репозитория",
        "",
        "## Назначение",
        "",
        "Живые числа демо-датасета и репозитория в одном месте. README и HOME ссылаются сюда, а не",
        "держат числа в своём тексте.",
        "",
        "## Реализованное поведение",
        "",
        "| Срез | Документов | Записей |",
        "|---|---|---|",
        *(f"| проект `{slug}` | {m['per_project'][slug]['documents']} | {m['per_project'][slug]['records']} |"
          for slug in COUNTER_PROJECTS),
        f"| **весь `demo/`** (`todoc status`) | **{m['documents']}** | **{m['records']}** |",
        "",
        "| Показатель | Значение |",
        "|---|---|",
        f"| Исключено `.todocignore` | {m['ignored']} |",
        f"| Типы | {types} |",
        f"| Баг-репорты: активные `projects/*/bugs/bug-*.md` / закрытые в `bugs/archive/` "
        f"| {m['bugs']} / {m['bugs_archived']} |",
        f"| Команды CLI (листовые / верхнего уровня) | {m['commands']} / {m['top_level']} |",
        f"| Тесты (`pytest --collect-only`) | {m['tests']} |",
        "",
        "## Контракты и инварианты",
        "",
        "- Файл целиком пишет `tools/gen_code_docs.py counters`; руками не править.",
        "- В `.gitattributes` — `-merge`: при слиянии остаётся копия ветки, `tools/after_merge.sh`",
        "  пересчитывает числа по слитому дереву.",
    ])


def counters(root: Path, *, check: bool) -> list[str]:
    """Rewrite :data:`COUNTERS_PAGE`; returns its path relative to ``root`` when it changed (or, with ``check``, is stale)."""
    path = root / COUNTERS_PAGE
    title, body = counter_page(measure(root)).split("\n", 1)
    text = _front_matter(COUNTERS_DOC_ID, title.removeprefix("# "), ["user", "agent", "developer"], path,
                         doc_type="state_doc") + title + "\n" + body.rstrip() + "\n"
    old = path.read_text(encoding="utf-8") if path.is_file() else None
    if old is not None and _strip_dates(old) == _strip_dates(text):
        return []
    if not check:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return [COUNTERS_PAGE]


# --------------------------------------------------------------------------- CLI

def sync(root: Path, project: str, paths: list[str]) -> None:
    for start in range(0, len(paths), 200):
        chunk = paths[start:start + 200]
        proc = subprocess.run([str(REPO / "tools" / "todoc"), "sync", "--apply", "--allow-derived", "--root", str(root),
                               "--project", project, *chunk, "--output", "json"],
                              capture_output=True, text=True, cwd=str(REPO))
        body = json.loads(proc.stdout or "{}")
        if proc.returncode != 0 or not body.get("ok"):
            diags = [d.get("code") for d in body.get("diagnostics") or []][:5]
            raise SystemExit(f"sync failed for {project}: exit={proc.returncode} {diags} {proc.stderr[-300:]}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("action", choices=[*COLLECTORS, "render", "coverage", "counters", "all"])
    parser.add_argument("--root", default=str(REPO / "demo"))
    parser.add_argument("--project", action="append", choices=sorted(PROJECTS),
                        help="Code project (repeatable); default: all three.")
    parser.add_argument("--check", action="store_true", help="Write nothing; exit 1 when records or views are stale.")
    parser.add_argument("--no-sync", action="store_true", help="Skip `todoc sync --apply` of written paths.")
    parser.add_argument("--allow", action="append", default=[], help="Coverage gap category that does not fail.")
    parser.add_argument("--details", action="store_true", help="Coverage: list record ids of every gap.")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    projects = [PROJECTS[slug] for slug in (args.project or sorted(PROJECTS))]

    if args.action == "coverage":
        reports = [coverage(root, project) for project in projects]
        if not args.details:
            for report in reports:
                report.pop("items")
        print(json.dumps(reports, ensure_ascii=False, indent=2))
        failing = [(r["project"], k) for r in reports for k, v in r["gaps"].items() if v and k not in args.allow]
        return 1 if failing else 0

    if args.action == "counters":
        changed = counters(root, check=args.check)
        if changed and not args.check and not args.no_sync:
            sync(root, "todoc", changed)
        print(json.dumps({"check": args.check, "changed": changed}, ensure_ascii=False, indent=2))
        return 1 if args.check and changed else 0

    actions = list(COLLECTORS) + ["render"] if args.action == "all" else [args.action]
    stale: dict[str, list[str]] = {}
    for project in projects:
        touched: list[str] = []
        for action in actions:
            if action == "render":
                touched += render(root, project, check=args.check)
            else:
                type_id, collect = COLLECTORS[action]
                touched += write_facts(root, project.slug, type_id, collect(project), check=args.check)
        if touched:
            stale[project.slug] = touched
            if not args.check and not args.no_sync:
                sync(root, project.slug, touched)
    print(json.dumps({"check": args.check, "changed": {k: len(v) for k, v in stale.items()},
                      "paths": {k: v[:20] for k, v in stale.items()}}, ensure_ascii=False, indent=2))
    return 1 if args.check and stale else 0


if __name__ == "__main__":
    sys.exit(main())
