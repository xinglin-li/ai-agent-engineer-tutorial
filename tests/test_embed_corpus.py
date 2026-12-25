"""The script that turns the whole corpus into vectors, with a stand-in for the model."""

import importlib.util
from datetime import date
from pathlib import Path

from tradeassist.rag.dense import FakeEmbedder
from tradeassist.research.edgar import FilingRef
from tradeassist.research.filing_parse import parse_filing_html
from tradeassist.research.store import CorpusStore
from tradeassist.research.vectors import load_vector_cache

SCRIPT = Path(__file__).parents[1] / "scripts" / "embed_corpus.py"


def test_every_passage_gets_a_vector_that_the_notebooks_can_load(tmp_path: Path) -> None:
    spec = importlib.util.spec_from_file_location("embed_corpus_script", SCRIPT)
    assert spec and spec.loader
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    db, out = tmp_path / "research.duckdb", tmp_path / "vectors"
    store = CorpusStore(db)
    parsed = parse_filing_html("<p>Item 1. Business</p>" + "<p>We make widgets.</p>" * 200, "10-K")
    n = store.add_filing(FilingRef("1", "AAA", "10-K", "a-1", date(2025, 2, 1), None, "x.htm", "https://x"), parsed)
    store.con.close()
    assert script.main(["--db", str(db), "--out", str(out)], make_embedder=lambda: FakeEmbedder(16)) == 0
    assert load_vector_cache(out)["a-1"].shape == (n, 16)
