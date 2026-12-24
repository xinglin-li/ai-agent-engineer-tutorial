"""Runs the code cells written by `record.py cells` in one notebook kernel and saves what they print. Needs nbclient and ipykernel."""

import json
import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient

path = Path(sys.argv[1])
nb = nbformat.v4.new_notebook()
nb.cells = [nbformat.v4.new_code_cell(source) for source in json.loads(path.read_text(encoding="utf-8"))]
client = NotebookClient(nb, timeout=3600, kernel_name="python3", allow_errors=True)
with client.setup_kernel():
    for i, cell in enumerate(nb.cells):
        client.execute_cell(cell, i)
        print(f"cell {i + 1}/{len(nb.cells)}", "ERROR" if any(o.output_type == "error" for o in cell.outputs) else "ok", flush=True)
        done = [{"source": c.source, "outputs": c.get("outputs", [])} for c in nb.cells[: i + 1]]
        path.with_suffix(".done.json").write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
