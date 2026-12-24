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
| 07 | Training data from the teacher: rejection sampling on 1,512 graded research tasks, with the evaluation sets held out; retrieval pairs, router messages and hard negatives for the injection guard | [07_teacher_data.ipynb](notebooks/07_teacher_data.ipynb) |
| 08 | Three small classifiers on UltraBERT: a hallucination checker (RAGTruth without its GPT responses), an injection guard and a router, each against the best public model at the same operating point | [08_classifiers.ipynb](notebooks/08_classifiers.ipynb) |
| 09 | Retrieval fine-tuning: hard negatives filtered by a large reranker, a fine-tuned embedder, and a small reranker distilled from the large one; paired on unseen companies, FinanceBench and FiQA | [09_retrieval_finetune.ipynb](notebooks/09_retrieval_finetune.ipynb) |
| 10 | Fine-tuning the student with LoRA on the teacher's graded runs; paired against its untrained self and the teacher on held-out tasks | [10_student_sft.ipynb](notebooks/10_student_sft.ipynb) |
| 11 | Checking the instruments: a groundedness checker against human span labels, an LLM judge against the code grade, a reward model on pairs | [11_judges.ipynb](notebooks/11_judges.ipynb) |
| 12 | Parsing tables: pypdf and pdfplumber against Docling, granite-docling-v2 and PaddleOCR-VL-1.8 on 168 filing pages; rows and values kept, paired, and what a re-parse would cost | [12_parsing_tables.ipynb](notebooks/12_parsing_tables.ipynb) |
| 13 | Reinforcement learning: the fine-tuned student practices research tasks with the real tools; the code grade is the only reward (GRPO), and only tasks solved in some attempts but not all are used | [13_student_grpo.ipynb](notebooks/13_student_grpo.ipynb) |
| 14 | Repairing the grade: half of the answers the code grade had failed were right; a judge model copies the final values out of each reference once, code grades against that key, and the training data gets a second version. Runs after 07, before 10 and 13 | [14_answer_keys.ipynb](notebooks/14_answer_keys.ipynb) |
| 15 | Four bits, twice: training in 4-bit (QLoRA) and serving in FP8 and W4A16, paired on 640 questions, with the unchanged model run twice to show the noise | [15_student_quantized.ipynb](notebooks/15_student_quantized.ipynb) |
| 16 | Searching 520 RAG configurations: a Pareto front of evidence found against seconds, half the companies held back for the winner, and whether more evidence gives more right answers | [16_rag_config_search.ipynb](notebooks/16_rag_config_search.ipynb) |
| 17 | Long-term memory: the project's own store with write rules against Mem0 and Graphiti, on conversations whose truth is known, with deletion requests and planted text | [17_memory.ipynb](notebooks/17_memory.ipynb) |
| 18 | Trimming old tool results: the runs repeated with a shorter context, graded, and the prompt cache it breaks | [18_trimmed_context.ipynb](notebooks/18_trimmed_context.ipynb) |
| 19 | The judge changed, the product did not: 600 unchanged answers graded again by a smaller judge and by a shortened prompt | [19_judge_swap.ipynb](notebooks/19_judge_swap.ipynb) |
| 20 | The fine-tuned student takes orders, and two incident drills: a vendor's rate limit with and without a backup, and a changed tool-call format | [20_student_in_product.ipynb](notebooks/20_student_in_product.ipynb) |
| 21 | One server, two jobs: research requests carry the LoRA adapter, trading requests use the base model; the adapter checked against the merged weights, and trading speed while research runs | [21_adapter_per_request.ipynb](notebooks/21_adapter_per_request.ipynb) |
| 22 | The student trained again with the product's own successful sessions mixed in, and a release check that covers research and the product | [22_student_mixed_data.ipynb](notebooks/22_student_mixed_data.ipynb) |

## What the experiments found

Every row is a paired comparison on the same questions or sessions, with a 95% interval in brackets. The notebooks hold the rest.

| Question | Result | Notebook |
|---|---|---|
| Fix the tools or fine-tune first? | Repairing the tools: 21 → 109 of 177 research tasks right. Fine-tuning after that: 109 → 117, with 56% fewer tokens | 06, 10 |
| Which parser keeps a table's rows whole? | pypdf 64%, pdfplumber 96%, Docling 99% of rows on 168 filing pages | 12 |
| Does fusing BM25 with embeddings help? | On this data equal-weight rank fusion lost 11 points of nDCG@10 [8, 14] against embeddings alone | 04, 09 |
| Does more evidence mean better answers? | Evidence found 81% → 95%, right answers 48.0% → 48.7%, six times slower | 16 |
| Does 4-bit serving cost accuracy? | 560 against 557 of 640; asking the same model twice already changes 11 | 15 |
| Can the research model also take orders? | 225 against 351 of 360 sessions; one server with an adapter per request keeps both | 20, 21 |
| Does trimming old tool results save money? | No: up to 8 points fewer right, and 1.5 to 2.1 times the cost once the prompt cache is counted | 18 |
| What does a changed judge prompt do? | 18 of 435 unchanged answers flipped, 14 of them upward; the judge alone flips 1 | 19 |
| Can planted text get into long-term memory? | Into Mem0 for 39 of 40 customers, into a store with write rules for none | 17 |

Model card: [docs/model-card-student.md](docs/model-card-student.md).

## Model versions and traces

Every trained model keeps its recipe and gets a version, as a production team would keep it:

- **Recipe beside the weights.** Training writes `recipe.json` into the model folder: the base model and the exact Hugging Face commit it started from, each data file with its SHA-256 and row count (and the manifest of the run that generated it), the code commit, the notebook and a hash of its cells, every hyperparameter and the seed, the GPU and library versions, and the held-out results. Runs that only generate data or evaluate write a manifest of the same kind.
- **A registry with numbered versions.** `python scripts/register_models.py --registry DATA/registry PATH...` stores each folder in an MLflow model registry: parameters, metrics and files under a logged model, and a new version of its registered name (`tradeassist-student`, `tradeassist-guard`, ...), aliased `candidate`. The same recipe is never registered twice.
- **Traces that name their models.** A `Deployment` lists the model version behind each role (chat, embedder, reranker, guard, checker, router, judge). With `enable_tracing(..., deployment=...)`, every trace is tagged `model.<role> = name@version`, chat-model spans and the tool spans that use a model carry its name, version, base model and base revision, and all traces link to the deployment's application version in MLflow.

## Data and licenses

Datasets are downloaded by scripts and never committed; see [data/README.md](data/README.md) for each source and its license. Training data comes only from open-weight models whose licenses allow it, code graders and human labels; vendor APIs are used for evaluation only.

## License

Code: [MIT](LICENSE). Datasets and models keep their own licenses.
