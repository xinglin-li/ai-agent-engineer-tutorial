"""Corpus embeddings computed once, ahead of the agent runs.

The research tools embed a filing the first time a run retrieves from it and keep the vectors per accession
(`ResearchContext.vector_cache`). That is fine for one conversation, but a batch of hundreds of runs then spends most
of its time waiting on one embedder, filing by filing, while the GPU serves the model at the same time. Embedding
the whole corpus once, in large batches, removes the wait; the vectors are the same, so results do not change.

Layout on disk: `vectors.npy`, a float16 matrix with one row per chunk, ordered by accession and then by position in
the filing (the order the tools read a filing's chunks in), and `index.json` with the row range of each accession.
Loading maps the file into memory, so a 2 GB matrix costs no copy.

A full corpus takes hours on one GPU, so a run can stop partway (a time limit, a lost session). After each batch the
rows written so far are recorded in `progress.json`; the next run on the same corpus continues from there, and
`index.json`, the file loaders look for, is written only once every row is in place.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from tradeassist.research.store import CorpusStore


def embed_corpus(
    store: CorpusStore,
    embedder: Any,
    out_dir: Path,
    batch_size: int = 20_000,
    tenant: str = "public",
    progress: Callable[[int, int], None] | None = None,
) -> int:
    """Embed every chunk the tenant owns, continuing an interrupted run; returns the number of rows."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = store.con.execute(
        "SELECT accession, text FROM chunks WHERE tenant = ? ORDER BY accession, start_pos", [tenant]
    ).fetchall()
    ranges: dict[str, list[int]] = {}
    for i, (acc, _) in enumerate(rows):
        ranges.setdefault(acc, [i, 0])[1] += 1
    index_file, progress_file = out_dir / "index.json", out_dir / "progress.json"
    if index_file.exists() and json.loads(index_file.read_text())["rows"] == len(rows):
        return len(rows)
    matrix, first = _resume(out_dir / "vectors.npy", progress_file, len(rows))
    for start in range(first, len(rows), batch_size):
        vectors = np.asarray(embedder.encode([t for _, t in rows[start : start + batch_size]]), dtype=np.float16)
        if matrix is None:
            matrix = np.lib.format.open_memmap(
                out_dir / "vectors.npy", mode="w+", dtype=np.float16, shape=(len(rows), vectors.shape[1])
            )
        matrix[start : start + len(vectors)] = vectors
        matrix.flush()
        progress_file.write_text(json.dumps({"rows": len(rows), "done": start + len(vectors)}))
        if progress:
            progress(start + len(vectors), len(rows))
    dim = 0 if matrix is None else int(matrix.shape[1])
    index_file.write_text(json.dumps({"rows": len(rows), "dim": dim, "accessions": ranges}))
    progress_file.unlink(missing_ok=True)
    return len(rows)


def _resume(matrix_file: Path, progress_file: Path, rows: int) -> tuple[np.memmap | None, int]:
    """The partly written matrix and the first row still to embed, when the recorded progress is for this corpus."""
    if not (matrix_file.exists() and progress_file.exists()):
        return None, 0
    state = json.loads(progress_file.read_text())
    matrix = np.load(matrix_file, mmap_mode="r+")
    if state.get("rows") != rows or matrix.shape[0] != rows:
        return None, 0
    return matrix, int(state["done"])


def load_vector_cache(out_dir: Path) -> dict[str, np.ndarray]:
    """Accession -> its rows of the precomputed matrix, ready to pass as `ResearchContext.vector_cache`."""
    out_dir = Path(out_dir)
    index = json.loads((out_dir / "index.json").read_text())
    if not index["rows"]:
        return {}
    matrix = np.load(out_dir / "vectors.npy", mmap_mode="r")
    return {acc: matrix[start : start + count] for acc, (start, count) in index["accessions"].items()}
