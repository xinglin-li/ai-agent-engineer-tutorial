"""Turn every passage of the research corpus into a vector, once, for all the experiments that search in it.

    python scripts/embed_corpus.py --db DATA/research/research.duckdb --out DATA/vectors/harrier-oss-v1-0.6b

Notebook 09 needs these vectors. The other notebooks work without them, but then a run waits whenever it opens a report
that nobody has opened before. Our 978,058 passages took about eight hours on an L4. The script can be stopped at any
time; started again, it goes on where it was.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable, Sequence
from pathlib import Path

from tradeassist.rag.dense import Embedder
from tradeassist.research.store import CorpusStore
from tradeassist.research.vectors import embed_corpus

MODEL = "microsoft/harrier-oss-v1-0.6b"


def real_embedder() -> Embedder:
    import torch

    from tradeassist.rag.dense import SentenceTransformerEmbedder

    embedder = SentenceTransformerEmbedder(
        MODEL, query_prompt_name="web_search_query", batch_size=64, model_kwargs={"dtype": torch.float16}
    )
    embedder.model.max_seq_length = 2048  # one passage has 13,000 tokens; without a limit it fills the graphics card
    return embedder


def main(argv: Sequence[str] | None = None, make_embedder: Callable[[], Embedder] = real_embedder) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--db", type=Path, required=True, help="the corpus, from build_research_corpus.py")
    parser.add_argument("--out", type=Path, required=True, help="a folder for the vectors")
    args = parser.parse_args(argv)
    store = CorpusStore(args.db, read_only=True)
    rows = embed_corpus(
        store, make_embedder(), args.out, progress=lambda done, total: print(f"{done:,} of {total:,}", flush=True)
    )
    print(f"{rows:,} passages in {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
