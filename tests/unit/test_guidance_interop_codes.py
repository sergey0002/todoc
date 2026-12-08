"""Every ``interop.*`` code emitted by the interop export has its own guidance (wave 1, AD-9)."""
import re
from pathlib import Path

from todoc.output.guidance import _catalog, guidance_for

SRC = Path(__file__).resolve().parents[2] / "src" / "todoc"
FALLBACK = _catalog()["usage.error"]


def emitted_codes() -> set[str]:
    codes: set[str] = set()
    for py in (SRC / "cli.py", SRC / "application" / "interop.py"):
        codes |= set(re.findall(r"""["'](interop\.[a-z_]+)["']""", py.read_text(encoding="utf-8")))
    return codes


def test_every_interop_code_has_own_guidance():
    codes = emitted_codes()
    assert "interop.write_inside_dataset" in codes
    assert not {"interop.write_outside_exports", "interop.target_not_derived"} & codes
    catalog = _catalog()
    for code in sorted(codes):
        assert code in catalog, code
        item = guidance_for([{"code": code, "severity": "error"}])["items"][0]
        assert item["hint"] != FALLBACK and item["hint"].strip(), code


def test_write_inside_dataset_hint_names_the_way_out():
    item = guidance_for([{"code": "interop.write_inside_dataset", "severity": "error"}])["items"][0]
    assert "--write" in item["hint"] and "вне" in item["hint"]
