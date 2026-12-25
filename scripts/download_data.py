"""Download the public datasets this project uses, with a manifest of sources, sizes, hashes and licenses.

    python scripts/download_data.py --out data/raw [--research]          (or set TRADEASSIST_DATA)

- FinanceBench (open sample, CC BY-NC 4.0): 150 questions with evidence pages, and the 84 SEC filings
  (PDF) they reference, from the dataset's GitHub repository. Non-commercial use only.
- FiQA from BEIR (CC BY-SA 4.0): about 57,600 finance forum answers, 6,648 questions, relevance labels.
- With --research, three question sets for the research agent (notebooks 06 and later, 166 MB): NVIDIA's Nemotron
  RL Agentic Finance (OpenMDW 1.1), the public sample of the Vals finance agent benchmark (no license stated; we
  only evaluate with it) and Snorkel's finance reasoning set (Apache 2.0).

Files already present with the recorded size are skipped. Nothing here is committed to the repository.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

HF = "https://huggingface.co/datasets"
FINANCEBENCH_PDFS = "https://raw.githubusercontent.com/patronus-ai/financebench/main/pdfs"


@dataclass(frozen=True)
class RemoteFile:
    path: str  # relative to the output folder
    url: str
    license: str


FIXED_FILES = [
    RemoteFile(
        "financebench/financebench_merged.jsonl",
        f"{HF}/PatronusAI/financebench/resolve/main/financebench_merged.jsonl",
        "CC-BY-NC-4.0",
    ),
    RemoteFile(
        "fiqa/corpus.parquet", f"{HF}/BeIR/fiqa/resolve/main/corpus/corpus-00000-of-00001.parquet", "CC-BY-SA-4.0"
    ),
    RemoteFile(
        "fiqa/queries.parquet", f"{HF}/BeIR/fiqa/resolve/main/queries/queries-00000-of-00001.parquet", "CC-BY-SA-4.0"
    ),
    *(
        RemoteFile(f"fiqa/qrels/{s}.tsv", f"{HF}/BeIR/fiqa-qrels/resolve/main/{s}.tsv", "CC-BY-SA-4.0")
        for s in ("train", "dev", "test")
    ),
]

# The folders are the ones the notebooks open.
RESEARCH_FILES = [
    RemoteFile(
        "finance-agents/nemotron-rl-finance/train.jsonl",
        f"{HF}/nvidia/Nemotron-RL-Agentic-Finance-v1/resolve/main/data/train.jsonl",
        "OpenMDW-1.1",
    ),
    RemoteFile(
        "finance-agents/vals-fab-v2.1/questions.csv",
        f"{HF}/vals-ai/finance_agent/resolve/main/questions.csv",
        "not stated by the publisher",
    ),
    RemoteFile(
        "finance-agents/snorkel-finance-reasoning/train.parquet",
        f"{HF}/snorkelai/agent-finance-reasoning/resolve/main/train.parquet",
        "Apache-2.0",
    ),
]


def wanted(research: bool) -> list[RemoteFile]:
    return [*FIXED_FILES, *RESEARCH_FILES] if research else FIXED_FILES


def financebench_pdfs(rows: list[dict[str, Any]]) -> list[RemoteFile]:
    names = sorted({r["doc_name"] for r in rows})
    return [RemoteFile(f"financebench/pdfs/{n}.pdf", f"{FINANCEBENCH_PDFS}/{n}.pdf", "CC-BY-NC-4.0") for n in names]


def fetch(item: RemoteFile, out: Path, manifest: dict[str, Any]) -> None:
    target = out / item.path
    known = manifest.get(item.path)
    if target.exists() and known and target.stat().st_size == known["bytes"]:
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(item.url, headers={"User-Agent": "tradeassist-sim-data/0.1"})
    with urllib.request.urlopen(request, timeout=120) as response:
        data = response.read()
    target.write_bytes(data)
    manifest[item.path] = {
        **asdict(item),
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "retrieved": dt.date.today().isoformat(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", default=os.environ.get("TRADEASSIST_DATA", "data/raw"))
    parser.add_argument("--research", action="store_true", help="also the questions for the research agent")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    manifest_path = out / "MANIFEST.json"
    manifest: dict[str, Any] = json.loads(manifest_path.read_text("utf-8")) if manifest_path.exists() else {}
    for item in wanted(args.research):
        fetch(item, out, manifest)
    rows = [json.loads(line) for line in (out / FIXED_FILES[0].path).read_text("utf-8").splitlines() if line]
    pdfs = financebench_pdfs(rows)
    for i, item in enumerate(pdfs, 1):
        fetch(item, out, manifest)
        print(f"\r{i}/{len(pdfs)} filings", end="", flush=True)
    manifest_path.write_text(json.dumps(manifest, indent=1, sort_keys=True), "utf-8")
    total = sum(v["bytes"] for v in manifest.values())
    print(f"\n{len(manifest)} files, {total / 1e6:.0f} MB in {out}")


if __name__ == "__main__":
    main()
