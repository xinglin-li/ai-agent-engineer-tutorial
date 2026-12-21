"""Register trained models, with their recipes, in the local model registry.

Usage:
    python scripts/register_models.py --registry DATA/registry PATH [PATH ...]

A PATH is a model folder (it holds recipe.json), a folder of model folders, or a .tgz archive of either, as the Colab
runs download them. Archives are unpacked next to themselves. Each model becomes a numbered version of its
registered name (MLflow model registry in DATA/registry/mlflow.db, files in DATA/registry/artifacts); the same recipe
is never registered twice. Prints name@version per model.
"""

from __future__ import annotations

import argparse
import tarfile
from pathlib import Path

from tradeassist.registry import register_model_dir


def model_dirs(path: Path) -> list[Path]:
    if path.is_file() and path.name.endswith((".tgz", ".tar.gz")):
        target = path.with_name(path.name.removesuffix(".tgz").removesuffix(".tar.gz"))
        if not target.exists():
            target.mkdir(parents=True)
            with tarfile.open(path) as tar:
                tar.extractall(target, filter="data")
        path = target
    if (path / "recipe.json").exists():
        return [path]
    return sorted(p.parent for p in path.glob("*/recipe.json"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("paths", type=Path, nargs="+")
    args = parser.parse_args(argv)
    args.registry.mkdir(parents=True, exist_ok=True)
    uri = f"sqlite:///{(args.registry / 'mlflow.db').as_posix()}"
    store = (args.registry / "artifacts").resolve().as_uri()
    found = [d for p in args.paths for d in model_dirs(p)]
    if not found:
        print("no model folders with recipe.json found")
        return 1
    for d in found:
        ref = register_model_dir(d, uri, artifact_location=store)
        print(f"{ref.label()}  base {ref.base}@{ref.base_revision}  from {d}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
