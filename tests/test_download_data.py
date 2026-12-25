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
    for item in [*dl.FIXED_FILES, *dl.RESEARCH_FILES]:
        assert item.license in {
            "CC-BY-NC-4.0",
            "CC-BY-SA-4.0",
            "OpenMDW-1.1",
            "Apache-2.0",
            "not stated by the publisher",
        }
        assert item.url.startswith("https://")


def test_the_questions_of_the_research_agent_come_only_when_asked_for() -> None:
    """164 MB that notebooks 04 and 05 do not need. The paths are the ones notebook 06 opens."""
    dl = _load()
    assert dl.wanted(research=False) == dl.FIXED_FILES
    more = {f.path for f in dl.wanted(research=True)} - {f.path for f in dl.FIXED_FILES}
    notebook = Path("notebooks/06_research_baseline.ipynb").read_text(encoding="utf-8")
    assert len(more) == 3
    for path in more:
        folder, name = path.removeprefix("finance-agents/").split("/")
        assert f'FA / \\"{folder}\\" / \\"{name}\\"' in notebook
