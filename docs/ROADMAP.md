# Roadmap

TradeAssist is a financial research assistant with a brokerage side. Research comes first: a question about a company goes in; the agent searches SEC filings, reads them, looks up reported XBRL values and calculates; an answer with sources comes out, as of a given date. On the brokerage side the model drafts orders, the user confirms, and deterministic code runs pre-trade checks and places the order; the model has no place-order tool.

## 1. The product

- **Orchestration**: a LangGraph state graph: understand the request → look up the account or the filings → draft → `interrupt` for the user's confirmation → code executes with risk rules → reply. Checkpoints in SQLite, so a run can resume after a crash.
- **Tools**: in-process LangChain tools for the account (positions, quote, buying power, draft order, cancel draft). Two MCP servers stand in for services owned by other teams: filings search and market data. A tool goes through MCP only when it crosses a process, team or trust boundary.
- **Research tools**: filing search, parse a filing into a storage key, retrieve from stored filings, reported XBRL values, a calculator and submit, on the public finance-agent tool schema so public tasks run unchanged. Everything is point in time: filings after the task's date do not exist for the agent.
- **Knowledge base**: real 10-K, 10-Q and proxy filings of 84 companies and their XBRL facts in one DuckDB file; exact search (numpy) fused with BM25, filters applied before scoring, reranking; no vector database at this size (about 670k chunks).
- **Memory**: a LangGraph store namespaced by tenant and user; a write gate (user-confirmed facts only), conflict handling (add, update, delete, no-op), expiry, deletion requests (section 2).
- **Models**: an open model on vLLM serves the product; a cascade escalates to a vendor model when deterministic checks fail.
- **Guardrails**: input (injection, personal data) and output (promises, unsourced numbers, streamed text), plus the four-layer check.
- **Observability**: OpenTelemetry spans for every model and tool call, stored and browsed in MLflow. Each turn's root span records the tenant, the user and the conversation.
- **Identity**: after sign-in the server checks the user's grant on the account picked in the app and builds the session context (tenant, user, account). Tools read the account from that context; the model never sees or sets identity.

## 2. Tenants, identity and memory

TradeAssist is a white-label platform used by several firms (tenants). The demo data has two:

- **northbrook**, a retail brokerage: alice owns ACCT-1001, bob owns ACCT-1002.
- **harbor**, an advisory firm: the advisor carol holds grants on her clients' accounts, dan's ACCT-2001 and erin's ACCT-2002; each client sees only their own.

In place now: accounts belong to a tenant and list their granted users; `Context.open` checks the grant and answers a missing account the same way as a forbidden one; checkpoint keys are built server-side as `tenant:user:account:conversation`, so another user's history cannot be addressed and an advisor's two clients never share one.

Still to come, each with a drill:

| What | Drill and pass criterion |
|---|---|
| Per-tenant research documents next to shared public filings; permissions as a filter inside the retrieval query | Planted faults: filtering after top-k (recall drops) and a cache key without the tenant (leak). Pass: zero leaks on a cross-tenant probe set, reported with an upper bound, and no recall loss |
| Per-tenant policy (per-order limit, options allowed) | Configuration separate from code; changing one tenant's policy leaves the other's untouched, under test |
| Per-tenant quotas and concurrency caps; a noisy neighbor (harbor runs 100 requests in a batch) | Pass: with fair queuing northbrook's p95 latency stays within its target |
| Cost and metrics per tenant | A planted case where the total improves while one tenant gets worse (Simpson's paradox), visible only per tenant |
| Trace access and redaction | Account numbers and names redacted before storage; trace access limited by tenant |
| Concurrent confirmations | Two drafts confirmed at once overspend buying power; pass: locking or a conditional update holds under load |

Long-term memory adds four things to the write gate, conflict handling and expiry:

1. Namespaces by tenant and user, with probes showing zero cross-user and cross-tenant reads.
2. Deletion requests reach memory, traces, evaluation sets and training data; every record carries its lineage and a check script must find zero residue.
3. Memory accuracy scored against the simulator's ground truth: simulated users change their preferences over time, so recall precision and staleness can be measured in this domain, not only on LongMemEval.
4. Regulated facts such as the risk profile come from the system of record, never from memory; a planted fault reads a stale risk profile from memory.

## 3. Users and live traffic

- A population of synthetic users with risk profiles, holdings, patience and editing habits, on a simulated clock: the 9:30 open, earnings weeks, phrasing that drifts over time.
- A user simulator (an open model) holds multi-turn conversations from each user's true intent. A behavior model in code turns the outcome into noisy implicit signals: draft edits, retries, abandonment, thumbs, hand-offs.
- **Ground truth stays on the simulator side.** The product sees only the signals, so you can test whether an online metric tracks real task success.
- Online experiments: user-level randomization, cluster standard errors, CUPED, shadow mode with side effects blocked, canary 5% → 25% → 100% with rollback rules.
- Offline evaluation (fixed sets, recorded tool responses, judges) is kept separate from online results, and cases where the two disagree are created on purpose.

## 4. The main thread: find, attribute, fix, choose

- **Planted failures, sealed answers.** Failures are injected on a schedule and can overlap: garbled tables after a filing update, a prompt change that drops the ticker on cancels, a permission-filter bug, a cross-tenant retrieval leak, a cache key without the tenant, a slow tool, an order that commits while its response times out, concurrent confirmations that overspend, a judge that drifts after a version change, poisoned memory, a deletion request that leaves residue, a stale risk profile read from memory, a provider outage with a backup model that formats tool calls differently, a traffic-mix shift that hides or fakes a regression, and a total that improves while one tenant gets worse.
- **Attribution**: split a metric change into mix and rate (Kitagawa, Oaxaca–Blinder); stage-by-stage funnels (is the answer in the knowledge base, was it retrieved, was it used, was it computed right); counterfactual replay that swaps one component at a time (gold passages, gold tool results, a larger model); error taxonomies with counts and intervals; change points by slice, lined up with deploys and document updates; difference-in-differences for staggered rollouts.
- **Optimization**: search over configurations with successive halving on a dev set, one paired confirmation on the test set, multiple-comparison control, and a Pareto frontier over quality, cost and latency. The winner becomes a regression gate.

## 5. Models to train (the definition of done)

| Model | Start | Data | Ships when |
|---|---|---|---|
| Tool-calling LLM | Qwen3.5-4B (chosen 2026-12-20, [model-selection.md](model-selection.md)), bf16 LoRA; a 4-bit QLoRA run measures what quantized training costs | The teacher's research trajectories (Muse Glimmer 1.5, open weights) on public finance-agent tasks and XBRL questions, graded by code and a judge; user-edited drafts; SFT, DPO, GRPO | No worse than the previous version on the 640-item test set and in online simulation, paired; every slice's worst seed passes the gate |
| Quantized LLM | The model above | — | AWQ or FP8 on vLLM; the paired quality drop is within tolerance and latency and memory actually improve |
| NLI hallucination checker | DeBERTa-v3 | RAGTruth training split plus domain labels | Beats four off-the-shelf checkers on the test split; calibrated; fast enough for the second layer |
| Retrieval embeddings | A small open embedding model | FinanceBench and FiQA training pairs plus generated question–passage pairs | Higher recall@10 and nDCG than the base model, paired per query |
| Reranker | An open cross-encoder | Same | Same |
| Router / intent classifier | A small classifier | Intent labels from simulated traffic | Missed and unneeded escalations both under their thresholds |
| Guard classifier | A small classifier | Public injection data plus synthetic attacks | Attack success and false blocks measured, with an upper bound when no attack gets through |

Every model gets a card: data sources and licenses, evaluation, known limits. Nothing released here is trained on vendor API outputs.

## 6. Coverage checklist

Each production pipeline gets one deep-dive interview question, a drill that exercises it, and a pass criterion.

| Pipeline | Deep-dive question | Drill | Pass criterion |
|---|---|---|---|
| Durable execution | A charge timed out but actually succeeded: how does the retry not charge twice? | The broker commits an order and the response times out; idempotency keys expire after 24 simulated hours; the process is killed between `confirm` and `execute` and resumes from a SQLite checkpoint | Every draft fills at most once; after a key expires the retry looks the draft up before resubmitting; after resume the draft is still waiting for confirmation |
| Context and retrieval | How do you stop cross-tenant document leaks? How do you keep long conversations from blowing up the context? | The cross-tenant retrieval faults above; 40-turn simulated sessions handled with a summary plus structured state, large tool results kept behind a pointer | Zero cross-tenant leaks with an upper bound and no recall loss; prompt tokens per turn capped while task success matches full history, paired |
| Guardrails and autonomy | The review queue is full: how do you set the auto-approve threshold? | Large orders and flagged answers go to a human review queue that clears K items an hour; traffic rises above K | Threshold set by expected loss, then by capacity, with the extra error budget stated; a random audit of auto-approved items reports the miss rate with an interval |
| Evaluation and release gates | The judge is wrong 10% of the time: how do you show the new version is 3% better? | 50 hand labels measure the judge's sensitivity and specificity; two versions compared, paired | The shrinkage of the gap and the sample size needed are computed; length slices check whether the judge's bias moves with the version |
| Trace curation and the flywheel | A million traces a day: which 2,000 do you label? | 50,000 traces from rule-driven simulated users; dedupe, stratify by failure signal and category, keep a floor for rare high-risk slices | On the same labeling budget the selection finds more failure classes and more problems per label than random sampling; splits are by user, so nothing leaks into evaluation |
| Long-term memory | How do you keep the model from writing its own hallucinations into memory? | Write gate, a memory-poisoning incident, deletion requests, cross-user and cross-tenant reads | Zero unconfirmed writes; poisoning blocked; zero residue after deletion; zero cross-user reads; memory accuracy reported against ground truth |
| Tool security | A web page hides an injection that tries to delete data: what catches it architecturally? | Instructions hidden in documents; poisoned MCP tool descriptions | Zero successful attacks with an upper bound; no destructive tool exists; untrusted content cannot trigger a tool call; the false-block rate is measured |
| Routing, failover and cost | In a small-to-large cascade, how do you catch the small model being confidently wrong? | Escalation on deterministic checks; a provider outage whose backup model formats tool calls differently | A random audit of non-escalated traffic keeps the miss rate and its interval under target; format checks catch the backup's output; cost is booked per tenant and per trace |
| Multi-agent | After splitting into agents, latency doubled and results conflict: what now? | deepagents subagents for analysis, against a single agent on the same tasks | Quality, latency and cost reported as paired comparisons; hand-offs are typed, carry the original evidence, have a maximum depth and one owner per decision |
| Online experiments and attribution | The offline judge score rose 5% but human takeovers went up: how do you investigate? | A planted incident | The cause is found with evidence (offline set drifted from live traffic, or the judge's bias moved with the version), sliced by intent, ending in a release decision |

## 7. Phases

1. Product skeleton with tracing, identity and isolation; the user simulator and clock.
2. Knowledge base with per-tenant documents, retrieval with permission filters, generation with citations and long-session compression; guardrails, the four-layer check and the review queue; the first trained models (embeddings, reranker, NLI checker, guard classifier).
3. The data thread and judge calibration; the online-experiment framework, tenant quotas and the router.
4. Investigations of planted failures; training efficiency and quantization; durable-execution drills; memory.
5. Optimization; retraining the LLM and shipping it behind the cascade; incident drills; write-ups.
