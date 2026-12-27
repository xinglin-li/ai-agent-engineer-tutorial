"""Which days can run inside their web page, and what their code needs there.

The page starts Python in the reader's browser (web/worker.js). A day needs the files of this repository that its cells use, and a
few outside packages: some come with Pyodide, some are taken from PyPI in exactly the versions of uv.lock. A package that the
product imports and the day never uses is replaced by an empty stand-in (web/runner.py). `run_in_browser.py` runs all of it in a real
browser and compares every result with the one saved in the notebook.
"""

from __future__ import annotations

import ast
import sys
import tomllib
from collections.abc import Iterable
from functools import cache
from pathlib import Path
from typing import Any

from kit import ROOT, Day, Pair, pick

SRC = ROOT / "src"
WEB = "scripts/days/web"

# Days whose code a web page cannot run, and why.
NOT_HERE: dict[str, Pair] = {
    "a_real_model": ("Today a real language model is loaded, and that is too much for a web page.", "今天要加载一个真的语言模型，网页里装不下。"),
    "another_teams_tools": ("Today the tool server is a second program, and a web page can only run one.", "今天的工具服务器是另一个程序，而网页里只能跑一个。"),
}
MLFLOW = (
    "MLflow keeps its records in a database of its own, and that is too much for a web page. Run this one on your computer or in Colab.",
    "MLflow 要用自己的数据库存记录，网页里装不下。这一格请在自己电脑上或 Colab 里跑。",
)
# Single cells that cannot run there, by their number among the code cells of the day, counted from 0.
SKIP: dict[str, dict[int, Pair]] = {
    "the_process_dies": {
        6: ("This cell starts a second program and kills it. A web page cannot do that.", "这一格要启动另一个程序再把它杀掉，网页里做不到。"),
        7: ("This cell needs five threads at the same time. A web page has only one.", "这一格要五个线程同时跑，网页里只有一个。"),
    },
    "one_agent_or_several": {
        8: ("This cell needs several threads that wait at the same time. A web page has only one.", "这一格要几个线程同时等，网页里只有一个。"),
    },
    "what_would_have_been_right": {10: MLFLOW, 11: MLFLOW},
    "repair_the_code_or_train": {8: MLFLOW},
    "who_still_has_to_look": {2: MLFLOW},
}
# What a day needs beyond the standard library: names of packages that come with Pyodide, and names of wheels in uv.lock.
FROM_PYODIDE = ("pydantic", "xxhash", "orjson", "msgpack", "pyyaml", "packaging", "httpx", "requests", "zstandard", "jsonpatch", "typing-extensions", "anyio")
FROM_PYPI = ("langchain-core", "langchain-protocol", "langchain", "langgraph", "langgraph-checkpoint", "langgraph-prebuilt", "langgraph-sdk", "langsmith")
FROM_PYPI += ("tenacity", "requests-toolbelt", "distro", "websockets", "uuid-utils")  # what else they need comes with the first list
LANGGRAPH = (FROM_PYODIDE, FROM_PYPI)
LOAD: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "one_conversation": LANGGRAPH,
    "a_day_of_customers": LANGGRAPH,
    "finding_the_right_page": (("numpy",), ("bm25s",)),
    "did_it_make_that_up": (("numpy",), ()),
    "ways_to_search": (("numpy",), ()),
    "read_the_failures_first": (("numpy",), ()),
    "is_the_new_version_better": (("numpy",), ()),
    "instructions_in_a_filing": ((*FROM_PYODIDE, "numpy"), FROM_PYPI),
    "the_process_dies": (FROM_PYODIDE, (*FROM_PYPI, "langgraph-checkpoint-sqlite")),
    "more_customers_want_a_person": (("pandas",), ()),
    "who_still_has_to_look": (("numpy",), ()),
}


@cache
def _lock() -> dict[str, Any]:
    return {p["name"]: p for p in tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))["package"]}


def _wheel(name: str) -> str:
    """The address of the wheel that a browser can use: plain Python, or built for Pyodide's platform."""
    urls = [w["url"] for w in _lock()[name]["wheels"]]
    return next(u for ending in ("none-any.whl", "pyemscripten_2026_0_wasm32.whl") for u in urls if u.endswith(ending))


def _names(nodes: Iterable[ast.AST]) -> set[str]:
    found: set[str] = set()
    for node in nodes:
        if isinstance(node, ast.Import):
            found |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            found |= {node.module, *(f"{node.module}.{a.name}" for a in node.names)}
    return found


def _file(module: str) -> Path | None:
    path = SRC.joinpath(*module.split("."))
    return next((p for p in (path.with_suffix(".py"), path / "__init__.py") if p.is_file()), None)


def _follow(modules: set[str]) -> tuple[set[str], set[str]]:
    """Our own files behind these modules, with all they import when they are loaded, and the outside packages among them."""
    files, outside, queue, seen = set(), set(), sorted(modules), set()
    while queue:
        module = queue.pop()
        if module in seen:
            continue
        seen.add(module)
        first, *_ = parts = module.split(".")
        if first != "tradeassist":
            if first not in sys.stdlib_module_names and first != "IPython":  # runner.py has what the days use of IPython
                outside.add(first)
            continue
        for path in filter(None, (_file(".".join(parts[: k + 1])) for k in range(len(parts)))):
            name = path.relative_to(ROOT).as_posix()
            if name not in files:
                files.add(name)
                queue += _names(ast.parse(path.read_text(encoding="utf-8")).body)
    return files, outside


def plan(day: Day) -> dict[str, Any]:
    """Everything web/worker.js has to fetch before the first cell of the day can run. Empty for a day that cannot run there."""
    if day.slug in NOT_HERE:
        return {}
    source = "\n".join(pick(c.text[0], "en") for c in day.cells if c.kind == "code")
    files, outside = _follow(_names(ast.walk(ast.parse(source))))
    packages, wheels = LOAD.get(day.slug, ((), ()))
    beside = {p for p in (*(ROOT / "days" / "data").iterdir(), *day.folder.iterdir()) if p.suffix not in (".ipynb", ".html", ".md") and p.name in source}
    files |= {p.relative_to(ROOT).as_posix() for p in beside}
    if "langgraph" in wheels:
        files |= {f"{WEB}/ormsgpack.py", f"{WEB}/meteorjson.py"}
    loaded = {name.replace("-", "_") for name in (*packages, *wheels)}
    return {
        "folder": day.folder.name,
        "files": sorted(files),
        "packages": list(packages),
        "wheels": [_wheel(name) for name in wheels],
        "unused": sorted(outside - loaded),
        "skip": {str(n): list(why) for n, why in SKIP.get(day.slug, {}).items()},
    }
