"""TradeAssist: a brokerage trading assistant used as the product in a production-work simulation."""

import os

# bm25s runs a jax top_k when it is imported. Where JAX has CUDA (Colab), that preallocates 75% of the GPU
# in this process and the vLLM server started next cannot get memory. The product never needs JAX on a GPU;
# set JAX_PLATFORMS yourself before importing to override.
os.environ.setdefault("JAX_PLATFORMS", "cpu")
# MLflow logs a hint for coding assistants on first use. Readers of the tutorial would take it for an error.
os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")

__version__ = "0.0.1"
