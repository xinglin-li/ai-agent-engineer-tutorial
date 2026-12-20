# tradeassist-sim

A hands-on simulation of an AI agent engineer's production work, built around one realistic product: **TradeAssist**, a financial research assistant that answers questions about companies from SEC filings and reported financials, with sources, and drafts orders for the user to confirm.

> Status: under construction. The roadmap below is the plan; each part lands with its notebook, tests and real numbers.

## What makes it a simulation, not a tutorial

- **A running product.** A LangGraph agent with tools, a knowledge base over real SEC filings, long-term memory, guardrails and full tracing, served by open models on vLLM. How each model was chosen, and against what: [docs/model-selection.md](docs/model-selection.md).
- **Simulated users and live traffic.** Hundreds of synthetic users with their own goals, holdings and habits, over several simulated trading days. The simulator knows whether each session truly succeeded; the product only sees noisy implicit signals (edits, retries, thumbs, hand-offs), as in real life. That makes it possible to check whether online metrics can be trusted.
- **Planted failures with sealed answers.** Problems are injected on a schedule (a parser that garbles tables after a filing update, a prompt change that drops a ticker, a judge that drifts, poisoned memory, a provider outage) and the cause stays hidden until you have investigated it.
- **Models you actually train.** Every stage ends with a model that ships into the product and is evaluated with paired comparisons across seeds: the tool-calling LLM (SFT, DPO, GRPO with LoRA), its quantized deployment, an NLI hallucination checker, a retrieval embedding model, a reranker, a router and a guard classifier.

## What you practice

| Area | In this repo |
|---|---|
| Knowledge base and retrieval | PDF parsing, tables, chunking, metadata, vector and BM25 indexes, hybrid retrieval with RRF, reranking, recall@k, MRR, nDCG |
| Generation you can trust | Citations, a four-layer check (rules → NLI → LLM judge → human) and hallucination detection measured against human labels |
| Data | Validation, redaction, exact and near-duplicate removal, labeling and agreement, stratified sampling, user-level splits, dataset cards with provenance and licenses, drift |
| Evaluation | A home-built harness: versioned datasets, code graders, judge calibration, paired tests with intervals, release gates |
| Online experiments | User-level randomization, cluster standard errors, CUPED, shadow mode, canary rollout with rollback rules |
| Attribution and optimization | Decomposing a metric change into mix and rate, stage-by-stage funnels, counterfactual replay, error taxonomies, Pareto choices under cost and latency |
| Training and serving | QLoRA memory math, LoRA rank, packing, SFT, DPO, GRPO with a verifiable reward, quantization (AWQ, FP8) on vLLM |
| Safety | Prompt injection through documents and MCP tools, least privilege, human confirmation for side effects |
| Tenants and identity | Grants checked server-side, checkpoint keys built from tenant, user and account, per-tenant documents, quotas and policy, identity on every trace, deletion requests that reach every copy |
| Reliability | Checkpoints and resume, idempotency keys, retries, step budgets, model fallback |

The full plan and the coverage checklist are in [docs/ROADMAP.md](docs/ROADMAP.md).

## Stack

LangGraph, LangChain and deepagents for the agent; MCP for tools that cross a service boundary; vLLM for open models; OpenTelemetry instrumentation with MLflow for traces; a home-built evaluation harness; TRL and PEFT for training. Notebooks run on Google Colab.

## Quickstart

Run the tests on any machine, no GPU or model needed (a scripted model stands in):

```
uv sync
uv run pytest
```

Run it with a real model on Google Colab: put a copy of this repository in `MyDrive/tradeassist-sim`, open a notebook below with an L4 GPU, and run all cells.

| # | Lesson | Notebook |
|---|---|---|
| 01 | First conversation: answer, draft, confirm, execute; read the traces | [01_first_conversation.ipynb](notebooks/01_first_conversation.ipynb) |
| 02 | A day of traffic: simulated users with hidden intents; observed success against true success | [02_a_day_of_traffic.ipynb](notebooks/02_a_day_of_traffic.ipynb) |
| 03 | Building the knowledge base: two parsers, three chunkers, is the answer in it and in one piece; per-tenant search | [03_knowledge_base.ipynb](notebooks/03_knowledge_base.ipynb) |
| 04 | Retrieval: BM25, embeddings, fusion and rerankers on FinanceBench and FiQA, paired; scoping by metadata; fine-tuning the embedding model | [04_retrieval.ipynb](notebooks/04_retrieval.ipynb) |
| 05 | Vector indexes: exact against HNSW, IVF and IVF-PQ (FAISS, USearch), the recall–latency–memory trade-off, and filtered search for a small tenant | [05_vector_indexes.ipynb](notebooks/05_vector_indexes.ipynb) |
| 06 | Research baseline: the student (Qwen3.5-4B) against the teacher (Muse Glimmer 1.5) on public finance-agent tasks and questions generated from XBRL facts; a judge from a third model family, checked against expert labels first | [06_research_baseline.ipynb](notebooks/06_research_baseline.ipynb) |

## Data and licenses

Datasets are downloaded by scripts and never committed; see [data/README.md](data/README.md) for each source and its license. Training data comes only from open-weight models whose licenses allow it, code graders and human labels; vendor APIs are used for evaluation only.

## License

Code: [MIT](LICENSE). Datasets and models keep their own licenses.
