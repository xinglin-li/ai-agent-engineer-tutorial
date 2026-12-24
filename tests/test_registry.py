"""Model versions with their training recipes, and traces that name every model and version they used."""

import json
from collections.abc import Iterator
from pathlib import Path

import mlflow
import pytest
from langchain_core.messages import AIMessage

from tradeassist.broker import demo_broker
from tradeassist.graph import build_graph
from tradeassist.models import ScriptedChatModel
from tradeassist.registry import Deployment, ModelRef, load_recipe, recipe_id, register_model_dir
from tradeassist.session import send
from tradeassist.tools import Context
from tradeassist.tracing import disable_tracing, enable_tracing


def _model_dir(root: Path, seed: int = 0, drop: str | None = None) -> Path:
    d = root / f"guard-{seed}-{drop}"
    d.mkdir(exist_ok=True)
    (d / "config.json").write_text("{}")
    recipe = {
        "schema": "tradeassist-recipe/1",
        "name": "tradeassist-guard",
        "role": "guard",
        "task": "prompt-injection classification",
        "base_model": "dmis-lab/UltraBERT-150M",
        "base_revision": "0a1b2c",
        "data": [{"file": "07-injection-texts.jsonl", "sha256": "f" * 64, "rows": 1200}],
        "code_commit": "3933bb62",
        "notebook": "08_classifiers.ipynb",
        "hyperparameters": {"learning_rate": 3e-5, "num_train_epochs": 2},
        "seed": seed,
        "hardware": "NVIDIA L4",
        "libraries": {"transformers": "5.26.0"},
        "metrics": {"auroc": 0.97, "attacks caught at 1% false blocks": 0.91},
        "created": "2026-12-21T07:00:00Z",
    }
    recipe["recipe_id"] = recipe_id(recipe)
    if drop:
        del recipe[drop]
    (d / "recipe.json").write_text(json.dumps(recipe))
    return d


def test_the_recipe_id_ignores_when_it_was_written() -> None:
    a = {"name": "m", "seed": 0, "created": "2026-12-21T07:00:00Z"}
    assert recipe_id(a) == recipe_id({**a, "created": "2026-12-22T00:00:00Z"})
    assert recipe_id(a) != recipe_id({**a, "seed": 1})


def test_a_recipe_without_its_data_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="data"):
        load_recipe(_model_dir(tmp_path, drop="data"))


def test_registering_gives_versions_and_does_not_duplicate(tmp_path: Path) -> None:
    uri = f"sqlite:///{(tmp_path / 'registry.db').as_posix()}"
    store = (tmp_path / "artifacts").as_uri()
    first = register_model_dir(_model_dir(tmp_path, seed=0), uri, artifact_location=store)
    again = register_model_dir(_model_dir(tmp_path, seed=0), uri, artifact_location=store)
    second = register_model_dir(_model_dir(tmp_path, seed=1), uri, artifact_location=store)
    assert (first.version, again.version, second.version) == ("1", "1", "2")
    assert first.base_revision == "0a1b2c" and second.label() == "tradeassist-guard@2"
    client = mlflow.MlflowClient(uri)
    latest = client.get_model_version_by_alias("tradeassist-guard", "candidate")
    assert str(latest.version) == "2" and latest.tags["recipe_id"] == load_recipe(_model_dir(tmp_path, seed=1)).get(
        "recipe_id"
    )
    model = client.get_logged_model(latest.tags["model_id"])
    assert model.params["learning_rate"] == "3e-05" and model.params["base_model"] == "dmis-lab/UltraBERT-150M"
    assert {m.key for m in model.metrics or []} >= {"auroc"}
    files = {f.path for f in client.list_logged_model_artifacts(model.model_id)}
    assert {"config.json", "recipe.json"} <= files


@pytest.fixture
def deployment(tmp_path: Path) -> Iterator[Deployment]:
    dep = Deployment(
        app="tradeassist",
        components=[
            ModelRef(
                "chat", "tradeassist-student", "3", base="Qwen/Qwen3.5-4B", base_revision="851bf6e", served_as=None
            ),
            ModelRef("guard", "tradeassist-guard", "2", base="dmis-lab/UltraBERT-150M", base_revision="0a1b2c"),
        ],
        tool_roles={"get_positions": ["guard"]},
    )
    enable_tracing(
        f"sqlite:///{tmp_path.as_posix()}/mlflow.db",
        artifact_location=(tmp_path / "artifacts").as_uri(),
        deployment=dep,
    )
    yield dep
    disable_tracing()


def test_a_trace_names_every_model_and_version(deployment: Deployment) -> None:
    call = AIMessage("", tool_calls=[{"name": "get_positions", "args": {}, "id": "call-1"}])
    model = ScriptedChatModel(responses=[call, AIMessage("You hold 50 AAPL and 20 MSFT.")])
    ctx = Context.open(demo_broker(), "northbrook", "u-alice", "ACCT-1001")
    send(build_graph(model), ctx, "c1", "What do I hold?")
    mlflow.flush_trace_async_logging()
    trace = mlflow.get_trace(mlflow.get_last_active_trace_id())
    assert trace is not None
    assert trace.info.tags["model.chat"] == "tradeassist-student@3"
    assert trace.info.tags["model.guard"] == "tradeassist-guard@2"
    assert trace.info.trace_metadata["mlflow.modelId"] == mlflow.get_active_model_id()
    chat = [s for s in trace.data.spans if s.span_type == "CHAT_MODEL"]
    assert chat and all(s.attributes["tradeassist.model.version"] == "3" for s in chat)
    assert chat[0].attributes["tradeassist.model.base_revision"] == "851bf6e"
    tool = next(s for s in trace.data.spans if s.name == "get_positions")
    assert tool.attributes["tradeassist.guard.model"] == "tradeassist-guard@2"
    app = mlflow.get_logged_model(str(mlflow.get_active_model_id()))
    assert app.tags["component.chat"] == "tradeassist-student@3"
