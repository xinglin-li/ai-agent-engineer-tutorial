"""Model versions, the recipes that produced them, and which versions a deployment runs.

Every trained model is kept the way a production team keeps it:

- **Weights and recipe together.** Training writes `recipe.json` next to the weights: the base model and the exact
  Hugging Face commit it started from, every data file with its SHA-256 and row count, the code commit, the notebook,
  all hyperparameters and the seed, the GPU, library versions, and the evaluation results. `recipe_id` is a hash of
  all of that except the time it was written, so the same recipe always gets the same id.
- **A registry with versions.** `register_model_dir` stores the folder in MLflow as a logged model (parameters,
  metrics, files) and registers it under its name; the registry numbers versions 1, 2, 3, ... and the newest gets the
  alias `candidate`. Registering the same recipe twice returns the existing version instead of a duplicate.
- **Deployments name their versions.** A `Deployment` lists the model behind every role (chat, embedder, reranker,
  guard, checker, router, judge). With tracing on, every trace is tagged `model.<role> = name@version` (searchable),
  every chat-model span and every tool span that uses a model carries its name, version, base model and base
  revision as attributes, and the whole set is recorded as one application version that traces link to.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import mlflow

RECIPE_SCHEMA = "tradeassist-recipe/1"
REQUIRED = (
    "schema",
    "name",
    "role",
    "task",
    "base_model",
    "base_revision",
    "data",
    "code_commit",
    "notebook",
    "hyperparameters",
    "seed",
    "hardware",
    "libraries",
    "metrics",
    "created",
    "recipe_id",
)
LLM_ROLES = ("chat", "teacher", "judge", "user-simulator")


def recipe_id(recipe: dict[str, Any]) -> str:
    """A short hash of everything in the recipe except when it was written (and the id itself)."""
    body = {k: v for k, v in recipe.items() if k not in ("created", "recipe_id")}
    return hashlib.sha256(json.dumps(body, sort_keys=True, default=str).encode()).hexdigest()[:12]


def load_recipe(model_dir: Path) -> dict[str, Any]:
    recipe: dict[str, Any] = json.loads((Path(model_dir) / "recipe.json").read_text(encoding="utf-8"))
    missing = [k for k in REQUIRED if k not in recipe]
    if missing:
        raise ValueError(f"recipe.json is missing {missing}")
    if recipe["schema"] != RECIPE_SCHEMA:
        raise ValueError(f"unknown recipe schema {recipe['schema']!r}")
    if recipe["recipe_id"] != recipe_id(recipe):
        raise ValueError("recipe_id does not match the recipe's contents")
    return recipe


@dataclass(frozen=True)
class ModelRef:
    """One model as a deployment uses it. `version` is a registry version for our own models, or the Hugging Face
    commit for a public one; `served_as` is the name the serving endpoint reports, when it differs from `name`."""

    role: str
    name: str
    version: str
    base: str | None = None
    base_revision: str | None = None
    served_as: str | None = None

    def label(self) -> str:
        return f"{self.name}@{self.version}"

    def span_attributes(self, prefix: str = "tradeassist.model") -> dict[str, str]:
        out = {f"{prefix}.name": self.name, f"{prefix}.version": self.version, f"{prefix}.role": self.role}
        if self.base:
            out[f"{prefix}.base"] = self.base
        if self.base_revision:
            out[f"{prefix}.base_revision"] = self.base_revision
        return out


def _key(text: str) -> str:
    """MLflow keys allow letters, digits, _ - . space and /."""
    return re.sub(r"[^\w\-. /]", "_", text)[:250]


def _flat(values: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in values.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out |= _flat(v, f"{key}.")
        else:
            out[_key(key)] = v
    return out


def _ref(recipe: dict[str, Any], version: str) -> ModelRef:
    return ModelRef(recipe["role"], recipe["name"], str(version), recipe["base_model"], recipe["base_revision"])


def register_model_dir(
    model_dir: Path,
    tracking_uri: str,
    experiment: str = "tradeassist-models",
    artifact_location: str | None = None,
    alias: str = "candidate",
) -> ModelRef:
    """Store a trained model folder (weights plus recipe.json) in the registry; returns its version.

    The process's tracking URI is switched to `tracking_uri` while registering and restored afterwards.
    """
    recipe = load_recipe(model_dir)
    name = recipe["name"]
    client = mlflow.MlflowClient(tracking_uri)
    for mv in client.search_model_versions(f"name='{name}'"):
        if mv.tags.get("recipe_id") == recipe["recipe_id"]:
            return _ref(recipe, mv.version)
    previous = mlflow.get_tracking_uri()
    mlflow.set_tracking_uri(tracking_uri)
    try:
        return _register(recipe, model_dir, client, experiment, artifact_location, alias)
    finally:
        mlflow.set_tracking_uri(previous)


def _register(
    recipe: dict[str, Any],
    model_dir: Path,
    client: mlflow.MlflowClient,
    experiment: str,
    artifact_location: str | None,
    alias: str,
) -> ModelRef:
    name = recipe["name"]
    exp = mlflow.get_experiment_by_name(experiment)
    exp_id = exp.experiment_id if exp else mlflow.create_experiment(experiment, artifact_location=artifact_location)
    params = {"base_model": recipe["base_model"], "base_revision": recipe["base_revision"], "seed": recipe["seed"]}
    params |= _flat(recipe["hyperparameters"])
    tags = {
        "recipe_id": recipe["recipe_id"],
        "task": recipe["task"],
        "code_commit": recipe["code_commit"],
        "notebook": recipe["notebook"] if isinstance(recipe["notebook"], str) else json.dumps(recipe["notebook"]),
        "hardware": recipe["hardware"],
        "data": json.dumps(recipe["data"])[:5000],
        "libraries": json.dumps(recipe["libraries"])[:5000],
    }
    model = mlflow.initialize_logged_model(
        name=name,
        params={k: str(v)[:6000] for k, v in params.items()},
        tags=tags,
        model_type=recipe["role"],
        experiment_id=exp_id,
    )
    metrics = {k: float(v) for k, v in _flat(recipe["metrics"]).items() if isinstance(v, int | float)}
    if metrics:
        mlflow.log_metrics(metrics, model_id=model.model_id)
    client.log_model_artifacts(model.model_id, str(model_dir))
    mlflow.finalize_logged_model(model.model_id, "READY")
    mv = mlflow.register_model(
        f"models:/{model.model_id}",
        name,
        tags={k: tags[k] for k in ("recipe_id", "code_commit", "notebook")} | {"base_model": recipe["base_model"]},
    )
    client.set_registered_model_alias(name, alias, mv.version)
    return _ref(recipe, str(mv.version))


@dataclass
class Deployment:
    """The models behind each role of one running application, and which tool spans use which roles."""

    app: str
    components: list[ModelRef]
    tool_roles: dict[str, list[str]] = field(default_factory=dict)

    def by_role(self, role: str) -> ModelRef | None:
        return next((c for c in self.components if c.role == role), None)

    def trace_tags(self) -> dict[str, str]:
        return {f"model.{c.role}": c.label() for c in self.components}

    def version_id(self) -> str:
        labels = sorted(f"{c.role}={c.label()}" for c in self.components)
        return hashlib.sha256("\n".join(labels).encode()).hexdigest()[:10]

    def activate(self, experiment_id: str) -> str:
        """Make this set of versions MLflow's active model, so every trace links to it; returns its model id.

        The application version is found or created in `experiment_id` explicitly: left to itself,
        `set_active_model(name=...)` creates it in whatever experiment is active, which can be the default one."""
        name = f"{self.app}-{self.version_id()}"
        found = mlflow.search_logged_models(
            experiment_ids=[experiment_id], filter_string=f"name = '{name}'", max_results=1, output_format="list"
        )
        model = found[0] if found else mlflow.create_external_model(name=name, experiment_id=experiment_id)
        mlflow.set_logged_model_tags(model.model_id, {f"component.{c.role}": c.label() for c in self.components})
        mlflow.set_active_model(model_id=model.model_id)
        return str(model.model_id)

    def _llm_for(self, served_name: str | None) -> ModelRef | None:
        llms = [c for c in self.components if c.role in LLM_ROLES]
        for c in llms:
            if served_name and served_name in (c.served_as, c.name):
                return c
        return self.by_role("chat")

    def span_processor(self) -> Callable[[Any], None]:
        def process(span: Any) -> None:
            if span.span_type == "CHAT_MODEL":
                ref = self._llm_for(_served_name(span))
                if ref is not None:
                    span.set_attributes(ref.span_attributes() | {"gen_ai.request.model": ref.served_as or ref.name})
            for role in self.tool_roles.get(span.name, []):
                ref = self.by_role(role)
                if ref is not None:
                    span.set_attributes(
                        {
                            f"tradeassist.{role}.model": ref.label(),
                            f"tradeassist.{role}.base_revision": ref.base_revision or "",
                        }
                    )

        return process


def _served_name(span: Any) -> str | None:
    """The model name LangChain recorded for a chat-model span, when there is one."""
    params = span.get_attribute("invocation_params") or {}
    meta = span.get_attribute("metadata") or {}
    for value in (params.get("model"), params.get("model_name"), meta.get("ls_model_name")):
        if isinstance(value, str) and value:
            return value
    return None
