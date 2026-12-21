"""Parse a folder of one-page PDFs with one parser and write one JSON line per page.

    python scripts/parse_pages.py PARSER PAGES_DIR OUT.jsonl [--vlm-url URL] [--workers N]

PARSER is one of:

- `pypdf`, `pdfplumber`: PDF text extraction, CPU.
- `docling`: Docling's standard pipeline (layout model, then TableFormer in accurate mode for tables), GPU if there
  is one; tables come out as Markdown.
- `granite-docling-v2-2b`: Docling's VLM pipeline; the page image goes to IBM's granite-docling-v2-2b, served by
  vLLM at `--vlm-url` (an OpenAI-compatible base URL such as http://localhost:8000/v1).
- `paddleocr-vl-1.8`: PaddleOCR's VL pipeline (PP-DocLayoutV4 finds the blocks, PaddleOCR-VL-1.8 reads each one);
  tables come out as HTML inside the Markdown.

The script imports only the parser it runs, so each parser can live in its own virtual environment (Docling,
PaddlePaddle and vLLM pin different libraries). Pages already in OUT are skipped, so a rerun continues. Each line:
`{"page_id", "parser", "text", "seconds", "error"}`.
"""

from __future__ import annotations

import argparse
import json
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PARSERS = ("pypdf", "pdfplumber", "docling", "granite-docling-v2-2b", "paddleocr-vl-1.8")
GRANITE_REPO = "ibm-granite/granite-docling-v2-2b"


def _pypdf() -> Callable[[Path], str]:
    import pypdf

    return lambda path: "\n".join(page.extract_text() or "" for page in pypdf.PdfReader(path).pages)


def _pdfplumber() -> Callable[[Path], str]:
    import pdfplumber

    def parse(path: Path) -> str:
        with pdfplumber.open(path) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages)

    return parse


def _docling() -> Callable[[Path], str]:
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions, TableFormerMode
    from docling.document_converter import DocumentConverter, PdfFormatOption

    options = PdfPipelineOptions(do_ocr=False, do_table_structure=True)  # born-digital filings: no OCR needed
    options.table_structure_options.mode = TableFormerMode.ACCURATE
    converter = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)})
    return lambda path: converter.convert(path).document.export_to_markdown()


def _granite(vlm_url: str) -> Callable[[Path], str]:
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import VlmConvertOptions, VlmPipelineOptions
    from docling.datamodel.vlm_engine_options import ApiVlmEngineOptions
    from docling.document_converter import DocumentConverter, PdfFormatOption
    from docling.pipeline.vlm_pipeline import VlmPipeline

    local = threading.local()  # one converter per worker thread

    def parse(path: Path) -> str:
        if not hasattr(local, "converter"):
            engine = ApiVlmEngineOptions(
                url=f"{vlm_url.rstrip('/')}/chat/completions", params={"model": GRANITE_REPO}, timeout=600
            )
            vlm = VlmConvertOptions.from_preset("granite_docling_v2_2b", engine_options=engine)
            local.converter = DocumentConverter(
                format_options={
                    InputFormat.PDF: PdfFormatOption(
                        pipeline_cls=VlmPipeline,
                        # the model is served by vLLM over HTTP, which Docling allows only when asked
                        pipeline_options=VlmPipelineOptions(vlm_options=vlm, enable_remote_services=True),
                    )
                }
            )
        return str(local.converter.convert(path).document.export_to_markdown())

    return parse


def _paddle() -> Callable[[Path], str]:
    from paddleocr import PaddleOCRVL

    pipeline = PaddleOCRVL(pipeline_version="v1.8")
    lock = threading.Lock()  # one pipeline, one page at a time

    def parse(path: Path) -> str:
        with lock:
            return "\n\n".join(res.markdown["markdown_texts"] for res in pipeline.predict(str(path)))

    return parse


def make_parser(name: str, vlm_url: str = "") -> Callable[[Path], str]:
    if name == "pypdf":
        return _pypdf()
    if name == "pdfplumber":
        return _pdfplumber()
    if name == "docling":
        return _docling()
    if name == "granite-docling-v2-2b":
        if not vlm_url:
            raise SystemExit("granite-docling-v2-2b needs --vlm-url")
        return _granite(vlm_url)
    if name == "paddleocr-vl-1.8":
        return _paddle()
    raise SystemExit(f"unknown parser {name!r}; choose from {', '.join(PARSERS)}")


def done_ids(out: Path) -> set[str]:
    if not out.exists():
        return set()
    return {json.loads(line)["page_id"] for line in out.read_text(encoding="utf-8").splitlines() if line.strip()}


def run(name: str, pages_dir: Path, out: Path, parse: Callable[[Path], str], workers: int = 1) -> int:
    """Parse every PDF in pages_dir not yet in out; returns how many pages were written."""
    todo = [p for p in sorted(pages_dir.glob("*.pdf")) if p.stem not in done_ids(out)]
    out.parent.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()

    def one(path: Path) -> None:
        start, text, error = time.perf_counter(), "", None
        try:
            text = parse(path)
        except Exception as exc:  # one bad page must not stop the run; the error is kept with the page
            error = f"{type(exc).__name__}: {exc}"[:500]
        line = {
            "page_id": path.stem,
            "parser": name,
            "text": text,
            "seconds": round(time.perf_counter() - start, 3),
            "error": error,
        }
        with lock, out.open("a", encoding="utf-8") as f:
            f.write(json.dumps(line) + "\n")

    with ThreadPoolExecutor(max(1, workers)) as pool:
        list(pool.map(one, todo))
    return len(todo)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("parser", choices=PARSERS)
    ap.add_argument("pages", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--vlm-url", default="")
    ap.add_argument("--workers", type=int, default=1)
    args = ap.parse_args(argv)
    t = time.time()
    n = run(args.parser, args.pages, args.out, make_parser(args.parser, args.vlm_url), args.workers)
    print(f"{args.parser}: {n} pages in {time.time() - t:.0f} s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
