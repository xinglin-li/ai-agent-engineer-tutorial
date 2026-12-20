"""The download script plans the right files without touching the network."""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("download_data", Path("scripts/download_data.py"))
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["download_data"] = module  # dataclasses look their module up here
    spec.loader.exec_module(module)
    return module


def test_financebench_pdfs_are_deduplicated() -> None:
    dl = _load()
    rows = [{"doc_name": "3M_2018_10K"}, {"doc_name": "AMD_2022_10K"}, {"doc_name": "3M_2018_10K"}]
    files = dl.financebench_pdfs(rows)
    assert [f.path for f in files] == ["financebench/pdfs/3M_2018_10K.pdf", "financebench/pdfs/AMD_2022_10K.pdf"]
    assert files[0].url.endswith("/pdfs/3M_2018_10K.pdf")
    assert all(f.license == "CC-BY-NC-4.0" for f in files)


def test_every_dataset_has_a_license() -> None:
    dl = _load()
    for item in dl.FIXED_FILES:
        assert item.license in {"CC-BY-NC-4.0", "CC-BY-SA-4.0"}
        assert item.url.startswith("https://")
