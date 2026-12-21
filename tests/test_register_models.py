"""The registration script finds trained model folders (or the archives they come back in) and versions them."""

import importlib.util
import json
import sys
import tarfile
from pathlib import Path
from types import ModuleType

import mlflow
import pytest

from tradeassist.registry import recipe_id


def _script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("register_models", Path("scripts/register_models.py"))
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["register_models"] = module
    spec.loader.exec_module(module)
    return module


def _model(folder: Path, name: str, role: str) -> Path:
    folder.mkdir(parents=True)
    (folder / "config.json").write_text("{}")
    recipe = {
        "schema": "tradeassist-recipe/1",
        "name": name,
        "role": role,
        "task": "t",
        "base_model": "dmis-lab/UltraBERT-150M",
        "base_revision": "0a1b2c",
        "data": [{"file": "x.jsonl", "sha256": "0" * 64, "rows": 3}],
        "code_commit": "abc",
        "notebook": {"file": "08_classifiers.ipynb", "cells_sha256": "1" * 64},
        "hyperparameters": {"learning_rate": 3e-5},
        "seed": 0,
        "hardware": "NVIDIA L4",
        "libraries": {},
        "metrics": {"auroc": 0.9},
        "created": "2026-12-21T07:00:00Z",
    }
    recipe["recipe_id"] = recipe_id(recipe)
    (folder / "recipe.json").write_text(json.dumps(recipe))
    return folder


def test_folders_and_archives_are_registered_once(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    models = tmp_path / "download"
    _model(models / "classifiers" / "guard-ultrabert-150m", "tradeassist-guard", "guard")
    _model(models / "classifiers" / "router-ultrabert-150m", "tradeassist-router", "router")
    adapter = _model(tmp_path / "build" / "student-sft-adapter", "tradeassist-student", "chat")
    archive = models / "student-sft-adapter.tgz"
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(adapter, arcname=".")
    registry = tmp_path / "registry"
    script = _script()
    assert script.main(["--registry", str(registry), str(models / "classifiers"), str(archive)]) == 0
    assert script.main(["--registry", str(registry), str(models / "classifiers")]) == 0  # nothing new
    out = capsys.readouterr().out
    assert "tradeassist-guard@1" in out and "tradeassist-router@1" in out and "tradeassist-student@1" in out
    client = mlflow.MlflowClient(f"sqlite:///{(registry / 'mlflow.db').as_posix()}")
    assert {m.name for m in client.search_registered_models()} == {
        "tradeassist-guard",
        "tradeassist-router",
        "tradeassist-student",
    }
    assert all(
        len(client.search_model_versions(f"name='{n}'")) == 1 for n in ("tradeassist-guard", "tradeassist-student")
    )
