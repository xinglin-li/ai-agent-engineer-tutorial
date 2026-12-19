# Roadmap

TradeAssist is a brokerage trading assistant. The model drafts orders; the user confirms; deterministic code runs pre-trade checks and places the order. The model has no place-order tool. It also answers research questions from filings, with citations.

## 1. The product

- **Orchestration**: a LangGraph state graph: understand the request → look up the account or the filings → draft → `interrupt` for the user's confirmation → code executes with risk rules → reply. Checkpoints in SQLite, so a run can resume after a crash.
- **Tools**: in-process LangChain tools for the account (positions, quote, buying power, draft order, cancel draft). Two MCP servers stand in for services owned by other teams: filings search and market data. A tool goes through MCP only when it crosses a process, team or trust boundary.
- **Knowledge base**: real 10-K and 10-Q filings; vector and BM25 indexes; hybrid retrieval and reranking.
- **Memory**: a LangGraph store keyed by user; a write gate (user-confirmed facts only), conflict handling (add, update, delete, no-op), expiry.
- **Models**: an open model on vLLM serves the product; a cascade escalates to a vendor model when deterministic checks fail.
- **Guardrails**: input (injection, personal data) and output (promises, unsourced numbers, streamed text), plus the four-layer check.
- **Observability**: OpenTelemetry spans for every model and tool call, stored and browsed in MLflow.

## 2. Users and live traffic

- A population of synthetic users with risk profiles, holdings, patience and editing habits, on a simulated clock: the 9:30 open, earnings weeks, phrasing that drifts over time.
- A user simulator (an open model) holds multi-turn conversations from each user's true intent. A behavior model in code turns the outcome into noisy implicit signals: draft edits, retries, abandonment, thumbs, hand-offs.
- **Ground truth stays on the simulator side.** The product sees only the signals, so you can test whether an online metric tracks real task success.
- Online experiments: user-level randomization, cluster standard errors, CUPED, shadow mode with side effects blocked, canary 5% → 25% → 100% with rollback rules.
- Offline evaluation (fixed sets, recorded tool responses, judges) is kept separate from online results, and cases where the two disagree are created on purpose.

## 3. The main thread: find, attribute, fix, choose

- **Planted failures, sealed answers.** Failures are injected on a schedule and can overlap: garbled tables after a filing update, a prompt change that drops the ticker on cancels, a permission-filter bug, a slow tool, a judge that drifts after a version change, poisoned memory, a provider outage with a backup model that formats tool calls differently, and a traffic-mix shift that hides or fakes a regression.
- **Attribution**: split a metric change into mix and rate (Kitagawa, Oaxaca–Blinder); stage-by-stage funnels (is the answer in the knowledge base, was it retrieved, was it used, was it computed right); counterfactual replay that swaps one component at a time (gold passages, gold tool results, a larger model); error taxonomies with counts and intervals; change points by slice, lined up with deploys and document updates; difference-in-differences for staggered rollouts.
- **Optimization**: search over configurations with successive halving on a dev set, one paired confirmation on the test set, multiple-comparison control, and a Pareto frontier over quality, cost and latency. The winner becomes a regression gate.

## 4. Models to train (the definition of done)

| Model | Start | Data | Ships when |
|---|---|---|---|
| Tool-calling LLM | Qwen3-4B, QLoRA | Curated traces, code-graded answers, user-edited drafts; SFT, DPO, GRPO | No worse than the previous version on the 640-item test set and in online simulation, paired; every slice's worst seed passes the gate |
| Quantized LLM | The model above | — | AWQ or FP8 on vLLM; the paired quality drop is within tolerance and latency and memory actually improve |
| NLI hallucination checker | DeBERTa-v3 | RAGTruth training split plus domain labels | Beats four off-the-shelf checkers on the test split; calibrated; fast enough for the second layer |
| Retrieval embeddings | A small open embedding model | FinanceBench and FiQA training pairs plus generated question–passage pairs | Higher recall@10 and nDCG than the base model, paired per query |
| Reranker | An open cross-encoder | Same | Same |
| Router / intent classifier | A small classifier | Intent labels from simulated traffic | Missed and unneeded escalations both under their thresholds |
| Guard classifier | A small classifier | Public injection data plus synthetic attacks | Attack success and false blocks measured, with an upper bound when no attack gets through |

Every model gets a card: data sources and licenses, evaluation, known limits. Nothing released here is trained on vendor API outputs.

## 5. Coverage checklist

| Production pipeline | Where it is practiced |
|---|---|
| Durable execution | Checkpoints, human confirmation with `interrupt`, idempotency keys, retries, step and budget caps, a crash-and-resume drill |
| Context and retrieval | The knowledge base and retrieval tasks; large tool results written to files with only a path in context; vLLM prefix caching |
| Guardrails and autonomy | Input and output guardrails; which actions may skip confirmation, set by cost and reviewer capacity; random audits after launch |
| Evaluation and release gates | The harness, judge calibration, paired tests, regression gates |
| Trace curation and the data flywheel | The data thread, from raw traces to retraining |
| Long-term memory | The memory store, LongMemEval, a memory-poisoning incident |
| Tool security | MCP tool poisoning, injected documents, least privilege |
| Routing, failover and cost | The vendor cascade, an outage drill, cost per trace, a semantic-cache false-hit test |
| Multi-agent | deepagents subagents for analysis, compared once against a single agent |
| Online experiments | The user population, A/B tests, shadow mode, canary and rollback |

## 6. Phases

1. Product skeleton with tracing; the user simulator and clock.
2. Knowledge base, retrieval, generation with citations; guardrails and the four-layer check; the first trained models (embeddings, reranker, NLI checker, guard classifier).
3. The data thread and judge calibration; the online-experiment framework and the router.
4. Investigations of planted failures; training efficiency and quantization; memory.
5. Optimization; retraining the LLM and shipping it behind the cascade; incident drills; write-ups.
