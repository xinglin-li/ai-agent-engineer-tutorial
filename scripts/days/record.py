"""Prepares and collects the days whose code needs a model: they run on another machine, and their results are saved here.

    python scripts/days/record.py cells SLUG FOLDER      writes FOLDER/SLUG.en.json and .zh.json, the code cells to run there
    python scripts/days/record.py keep SLUG FOLDER       takes FOLDER/SLUG.*.done.json into recorded/

On the other machine, `python run_cells.py SLUG.en.json` (this folder's run_cells.py) runs the cells and writes SLUG.en.done.json.
"""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "content")]

from kit import LANGS, notebook  # noqa: E402


def cells(slug: str, folder: Path) -> None:
    """The code cells in both languages, without the first one that only prepares the reader's machine."""
    day = importlib.import_module(slug).DAY
    for lang in LANGS:
        nb = notebook(day, lang, [day])
        sources = [c.source for c in nb.cells if c.cell_type == "code" and "setup" not in c.metadata.get("tags", [])]
        (folder / f"{slug}.{lang}.json").write_text(json.dumps(sources, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        print(f"{slug}.{lang}.json: {len(sources)} cells")


def tidy(outputs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """What a reader wants to see: no warnings of the other machine, and printed lines in one piece."""
    out: list[dict[str, Any]] = []
    for o in outputs:
        if o["output_type"] == "stream":
            if o["name"] == "stderr":
                continue
            text = "".join(o["text"])
            if out and out[-1]["output_type"] == "stream":
                out[-1]["text"] += text
                continue
            o = {**o, "text": text}
        out.append(o)
    return out


def keep(slug: str, folder: Path) -> None:
    """Moves the results into recorded/. A cell that failed is not accepted."""
    (HERE / "recorded").mkdir(exist_ok=True)
    for lang in LANGS:
        done = json.loads((folder / f"{slug}.{lang}.done.json").read_text(encoding="utf-8"))
        failed = [i for i, cell in enumerate(done, 1) if any(o["output_type"] == "error" for o in cell["outputs"])]
        if failed:
            raise SystemExit(f"{slug}.{lang}: cells {failed} ended with an error")
        done = [{"source": c["source"], "outputs": tidy(c["outputs"])} for c in done]
        (HERE / "recorded" / f"{slug}.{lang}.json").write_text(json.dumps(done, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(f"recorded/{slug}.{lang}.json: {len(done)} cells")


if __name__ == "__main__":
    {"cells": cells, "keep": keep}[sys.argv[1]](sys.argv[2], Path(sys.argv[3]))
