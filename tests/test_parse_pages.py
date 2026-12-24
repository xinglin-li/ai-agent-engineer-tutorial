"""The page-parsing script writes one line per page, keeps going past a bad page, and continues a rerun."""

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pypdf
import pytest


def _script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("parse_pages", Path("scripts/parse_pages.py"))
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["parse_pages"] = module
    spec.loader.exec_module(module)
    return module


def _pages(folder: Path, names: list[str]) -> Path:
    folder.mkdir()
    for name in names:
        writer = pypdf.PdfWriter()
        writer.add_blank_page(width=612, height=792)
        writer.write(folder / f"{name}.pdf")
    return folder


def _lines(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_each_page_gets_a_line_and_a_failing_page_keeps_its_error(tmp_path: Path) -> None:
    pp = _script()
    pages = _pages(tmp_path / "pages", ["a__p1", "b__p2", "c__p3"])

    def parse(path: Path) -> str:
        if path.stem == "b__p2":
            raise ValueError("bad table")
        return f"text of {path.stem}"

    out = tmp_path / "out.jsonl"
    assert pp.run("fake", pages, out, parse, workers=2) == 3
    rows = {r["page_id"]: r for r in _lines(out)}
    assert set(rows) == {"a__p1", "b__p2", "c__p3"}
    assert rows["a__p1"]["text"] == "text of a__p1" and rows["a__p1"]["error"] is None
    assert rows["b__p2"]["text"] == "" and rows["b__p2"]["error"] == "ValueError: bad table"
    assert all(r["parser"] == "fake" and r["seconds"] >= 0 for r in rows.values())


def test_a_rerun_parses_only_the_missing_pages(tmp_path: Path) -> None:
    pp = _script()
    pages = _pages(tmp_path / "pages", ["a__p1", "b__p2"])
    out = tmp_path / "out.jsonl"
    out.write_text(json.dumps({"page_id": "a__p1", "parser": "fake", "text": "x", "seconds": 1, "error": None}) + "\n")
    seen: list[str] = []

    def parse(page: Path) -> str:
        seen.append(page.stem)
        return ""

    assert pp.run("fake", pages, out, parse, workers=1) == 1
    assert seen == ["b__p2"]
    assert [r["page_id"] for r in _lines(out)] == ["a__p1", "b__p2"]


def test_pypdf_runs_end_to_end_and_unknown_parsers_are_refused(tmp_path: Path) -> None:
    pp = _script()
    pages = _pages(tmp_path / "pages", ["blank__p0"])
    out = tmp_path / "out.jsonl"
    assert pp.main(["pypdf", str(pages), str(out)]) == 0
    assert _lines(out)[0]["text"] == "" and _lines(out)[0]["error"] is None
    with pytest.raises(SystemExit):
        pp.make_parser("granite-docling-v2-2b")  # needs the vLLM server URL
    with pytest.raises(SystemExit):
        pp.main(["tesseract", str(pages), str(out)])
