"""Importing the package must not let JAX take the GPU away from vLLM."""

import os
import subprocess
import sys
from pathlib import Path

SRC = str(Path(__file__).resolve().parents[1] / "src")
PROBE = "import os, tradeassist.research.retrieve; print(os.environ.get('JAX_PLATFORMS'))"


def _run(env: dict[str, str]) -> str:
    env = {**env, "PYTHONPATH": SRC, "PYTHONDONTWRITEBYTECODE": "1"}
    out = subprocess.run([sys.executable, "-B", "-c", PROBE], env=env, capture_output=True, text=True, check=True)
    return out.stdout.strip()


def test_importing_the_package_keeps_jax_on_the_cpu() -> None:
    # bm25s runs a jax top_k when it is imported; on Colab, where JAX has CUDA, that preallocates
    # 75% of the GPU inside the notebook kernel and vLLM then fails to start (2026-12-21).
    env = {k: v for k, v in os.environ.items() if k != "JAX_PLATFORMS"}
    assert _run(env) == "cpu"


def test_an_explicit_jax_platform_is_kept() -> None:
    assert _run({**os.environ, "JAX_PLATFORMS": "cuda"}) == "cuda"


def test_mlflow_does_not_greet_a_reader_with_a_note_for_coding_tools() -> None:
    # MLflow 3.18 logs a hint for coding assistants when it is first used. In a notebook it looks like an error message.
    env = {k: v for k, v in os.environ.items() if k != "MLFLOW_DISABLE_AGENT_HINT"}
    env |= {"PYTHONPATH": SRC, "PYTHONDONTWRITEBYTECODE": "1"}
    probe = "import tradeassist.graph, tradeassist.tracing, mlflow; mlflow.set_tracking_uri('sqlite://')"
    out = subprocess.run([sys.executable, "-B", "-c", probe], env=env, capture_output=True, text=True, check=True)
    assert "agent.hint" not in out.stderr


def test_an_old_package_on_colab_does_not_look_like_a_problem_of_the_reader() -> None:
    env = {**os.environ, "PYTHONPATH": SRC, "PYTHONDONTWRITEBYTECODE": "1"}
    warn = "import warnings; warnings.warn(\"Pandas requires version '1.5.0' or newer of 'bottleneck' (version '1.4.2' currently installed).\")"
    out = subprocess.run(
        [sys.executable, "-B", "-c", f"import tradeassist; {warn}"], env=env, capture_output=True, text=True, check=True
    )
    assert out.stderr == ""
