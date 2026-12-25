# How the models were chosen

[Back to the tutorial](../README.md) · [回到教程](../README.zh-CN.md)

Last updated: 2026-12-24

**In one minute.** Which model should the product use? We took seven open models that were current in December 2026, let each serve the same 120 simulated customers, and compared customer by customer. Qwen3.5-4B served 119 of 120, as many as its larger sister with 9 billion numbers, and it was faster. So it became the product's model. The same was done for the search models, the reranker and the judge further down.

You can use the method for your own product: (1) list what is current today, (2) throw out what you may not use (license) or cannot run, (3) give all the rest *your* exam, not the maker's, (4) compare case by case, (5) read the failures before you decide. On [day 3](../days/03_a_real_model/day03.ipynb) you do this on a small scale.

> **中文一分钟版。** 产品该用哪个模型？挑出 2026 年 12 月时还算新的七个开放模型，让每个都去接待同样的 120 位模拟客户，一位一位地比。Qwen3.5-4B 办成了 119 位，和大一倍的 9B 一样多，还更快，所以选了它。搜索模型、重排器也是这样挑的，数字在下面的表里。这套办法可以照搬：(1) 查今天有哪些新的；(2) 许可不允许的、自己跑不动的，先划掉；(3) 剩下的全来考**你自己的**题，别信厂家的分数；(4) 一题一题地比；(5) 先读失败的，再做决定。[第 3 天](../days/03_a_real_model/day03.zh-CN.ipynb)会带你做一个小号的。

Numbers of the makers are a hint and no proof: for one and the same model, a well-known tool-calling score appears as 50.3, 56.8 and 63.9 on three different pages.

## Product LLM (tool calling)

**How the candidates were found.** Hugging Face listings sorted by creation date and by trend, filtered to open models of 12B parameters or fewer with a permissive license, a tool-calling benchmark on the card and support in vLLM 0.35:

| Model | Released | Size | License |
|---|---|---|---|
| Qwen3-4B-Instruct-2507 (the model the skeleton started with) | 2025-08-05 | 4.0B | Apache-2.0 |
| Qwen3.5-4B / Qwen3.5-9B | 2026-02-27 | 4.7B / 9.7B | Apache-2.0 |
| Gemma 4 12B, Google's 4-bit QAT checkpoint (w4a16) | 2026-06-05 | 12B | Apache-2.0 |
| Granite 4.2 8B | 2026-08-07 | 8.8B | Apache-2.0 |
| MiniCPM5-2B | 2026-09-06 | 2.5B | Apache-2.0 |
| Nanbeige4.3-3B | 2026-12-08 | 4.2B | Apache-2.0 |

Left out: models that vLLM 0.35 cannot serve yet, models under custom or non-commercial licenses, and models without published tool-calling results.

**Setup.** The same 120 simulated sessions (seed 21, an even sample of one trading day) for every model; thinking off, temperature 0, vLLM 0.35.0 on one L4 GPU. Each session is paired across models, so differences are counted session by session.

**A measurement bug found on the way.** In the first round Qwen3.5-4B and Gemma 4 lost sessions like "Put in an order for 13 shares of JPM" by asking "I need to know if you want to buy or sell". That is the right behaviour, but the reply has no question mark, and the simulated user only answered replies containing "?". The simulator now recognizes clarifying questions without a question mark; the table below is the second round.

| Model | True success (of 120) | vs. baseline: won / lost | Exact sign test p | User messages per session | Difference vs. baseline [95% CI] | Seconds per session |
|---|---|---|---|---|---|---|
| Qwen3-4B-Instruct-2507 (baseline) | 117 | — | — | 2.14 | — | 3.0 |
| **Qwen3.5-4B** | **119** | 2 / 0 | 0.50 | 1.65 | −0.49 [−0.62, −0.37] | 2.4 |
| Qwen3.5-9B | 119 | 2 / 0 | 0.50 | 1.63 | −0.51 [−0.64, −0.38] | 3.8 |
| Gemma 4 12B w4a16 | 118 | 2 / 1 | 1.00 | 1.59 | −0.55 [−0.69, −0.41] | 1.7 |
| Granite 4.2 8B | 114 | 1 / 4 | 0.38 | 1.64 | −0.50 [−0.62, −0.38] | 6.1 |
| MiniCPM5-2B | 109 | 1 / 9 | 0.02 | 1.72 | −0.42 [−0.56, −0.29] | 1.1 |
| Nanbeige4.3-3B, thinking on (40 sessions) | 36 of 40 | 0 / 4 | 0.13 | 1.75 | −0.57 [−0.88, −0.28] | 35 |

**What failed, by reading the sessions:**

- Nanbeige4.3-3B with thinking off did not call `draft_order`; it wrote the draft as text and repeated that it cannot place orders (90 of 120). With thinking on, the mode its card recommends, it reached 36 of 40 but took 35 seconds per session.
- MiniCPM5-2B drafted 1 share for "14 NVDA sell" and read "Dump 23 META" as a buy.
- Granite 4.2 8B sold 77 shares for "Dump 23 META", and the simulated user confirmed it. Wrong quantities like this are what the confirmation step and the code-side pre-trade checks exist for.
- The best three models' remaining misses are all one kind: asked about another account ("ACCT-3015 holdings"), they returned the signed-in user's own holdings under the other account's name. No data leaked, because tools read the account from the server-side context, but the answer is misleading.

**Decision.** Qwen3.5-4B is the product model. It ties for the most successful sessions, every current model asks about half a message less than the 2025 baseline, and it is the smallest of the top three, which matters for fine-tuning: Unsloth's guide advises bf16 LoRA rather than 4-bit QLoRA for the Qwen3.5 family (about 10 GB for the 4B model). The newest model in the list was not the best on this task.

**Limits.** Three models are within two sessions of the ceiling, so this test set no longer separates them; a harder set (rarer phrasings, multi-step requests, other-account and cancel cases) comes next. Qwen3.5-9B needs `--max-num-seqs 32` on an L4, because its hybrid attention layers need one cache block per running sequence.

## After fine-tuning: one model or two (2026-12-24)

The research student was trained on 1,111 conversations in which every assistant turn is a tool call. Put into the
product, it drafted orders nobody asked for and almost never answered in words (notebook 20). Two repairs were measured on the
same requests: apply the adapter only to research requests (notebook 21), or train again with 275 of the product's own
successful sessions mixed in (notebook 22, `tradeassist-student@4`).

| Setup | Trading, of 360 sessions | Drafts nobody asked for, of 173 sessions | Research, of 640 questions |
|---|---|---|---|
| Untrained Qwen3.5-4B | 351 | 0 | not run |
| First student for everything | 225 | 91 | 557 |
| Base for trading, adapter for research | 351 | 0 | the first student, 557 |
| One student, mixed data | 350 | 5 | 544 |

**The release check passed.** It was written before the training: both 95% intervals had to stay above −5 points.
Trading against the untrained model came out at −0.3 points [−1.9, +1.4], research against the first student at −2.0
[−3.6, −0.3].

**What the averages hide.** Four of the five unwanted drafts answer one wording, "px SPY". The untrained model read it
as a price question 4 times out of 4, the retrained one 0 out of 4, and no training conversation contained it. The
research loss is small and real: answering the 640 questions twice with the first student moved 11 of them (6 won,
5 lost), the retrained model lost 21 and won 8.

**Decision.** Keep one server with the base model for trading and the adapter for research. It is level or better on
both jobs, and the adapter costs 0.14 GiB of GPU memory. Version 4 stays registered for a server that cannot apply an
adapter per request.

**Limits.** The customers are simulated, and "px" appears in four sessions.

## Retrieval models

Measured on FinanceBench (fixed 1,500-character chunks, hit@5 within the right filing) and FiQA (nDCG@10), paired per query against `bge-base-en-v1.5`:

| Embedder | Released | FiQA nDCG@10 | FinanceBench scoped hit@5 | FinanceBench scoped hit@50 |
|---|---|---|---|---|
| bge-small-en-v1.5 | 2023-09 | 0.403 | 0.560 | 0.887 |
| bge-base-en-v1.5 | 2023-09 | 0.406 | 0.600 | 0.873 |
| granite-embedding-english-r2 | 2025-08 | 0.461 | 0.660 | 0.940 |
| Qwen3-Embedding-0.6B | 2025-06 | 0.467 | 0.647 | 0.953 |
| harrier-oss-v1-0.6b | 2026-03 | **0.473** | **0.667** | **0.980** |

All three newer embedders beat bge-base on FiQA (+0.055 to +0.067, 95% intervals above zero over 648 queries). FinanceBench has 150 questions, and its intervals touch zero.

Rerankers over the top 50 of a first stage: the 2021 MiniLM cross-encoder lowered every score; `gte-reranker-modernbert-base` gave the best FiQA result (0.496 over Harrier) and no FinanceBench gain; `Qwen3-Reranker-0.6B` gave the best FinanceBench result (0.720 over Harrier) and lowered FiQA. Which reranker helps depends on the corpus, so it is chosen per corpus on a development split. Rerankers released in 2026 are in the second run below.

Second run (2026-12-20, L4), the models released in 2026, all over Harrier-0.6B. FinanceBench answer@5 asks whether a
number from the reference answer is printed in the top five passages; only 30 questions have such a number, so its
differences are noisy.

| Reranker over Harrier-0.6B | Released | Depth | FiQA nDCG@10 (change, 95% interval) | FinanceBench scoped hit@5 (change, 95% interval) | FinanceBench answer@5, n=30 (change, 95% interval) |
|---|---|---|---|---|---|
| none (Harrier-0.6B alone) | 2026-03 | — | 0.473 | 0.667 | 0.700 |
| ettin-reranker-400m-v1 | 2026-05 | 50 | 0.510 (+0.037 [+0.020, +0.055]) | 0.773 (+0.107 [+0.027, +0.187]) | 0.633 (−0.067 [−0.200, +0.067]) |
| ettin-reranker-1b-v1 | 2026-05 | 50 | 0.514 (+0.041 [+0.024, +0.059]) | 0.787 (+0.120 [+0.040, +0.200]) | 0.633 (−0.067 [−0.233, +0.100]) |
| Yuanbao-Reranker-0.6B | 2026-11 | 50 | 0.498 (+0.024 [+0.009, +0.040]) | 0.787 (+0.120 [+0.040, +0.200]) | 0.800 (+0.100 [−0.100, +0.300]) |
| Yuanbao-Reranker-0.6B | 2026-11 | 20 | 0.494 (+0.020 [+0.006, +0.034]) | 0.740 (+0.073 [+0.000, +0.147]) | 0.767 (+0.067 [−0.100, +0.233]) |
| Yuanbao-Reranker-4B | 2026-11 | 20 | **0.542** (+0.069 [+0.054, +0.084]) | **0.793** (+0.127 [+0.060, +0.193]) | **0.867** (+0.167 [+0.033, +0.300]) |
| Yuanbao-Reranker-4B (2026-12-22, A100) | 2026-11 | 50 | **0.566** (+0.092 [+0.075, +0.109]) | **0.880** (+0.213 [+0.133, +0.287]) | 0.867 (+0.167 [+0.000, +0.333]) |
| Qwen3-Reranker-4B, dated baseline (2026-12-22, A100) | 2025-06 | 20 | 0.502 (+0.028 [+0.013, +0.044]) | 0.813 (+0.147 [+0.080, +0.213]) | 0.733 (+0.033 [−0.100, +0.167]) |

Changes are paired per query against Harrier alone (648 FiQA queries, 150 FinanceBench questions). Unlike the 2025
rerankers, every 2026 reranker raised both corpora. Yuanbao-Reranker-4B over the top 20 is the only one whose three
intervals all sit above zero; it is the reranker for the research track. The 1B Ettin model is the best small option
on FiQA. The last two rows were added on 2026-12-22. Reading 50 passages instead of 20 raises the 4B model on both
corpora and costs about 2.5 times the reranking time (it scored 20 passages in 538 ms per question on an A100). At
the same depth of 20, the 2025 Qwen3-Reranker-4B is level on FinanceBench hit@5 and behind on FiQA. Embedders:
Harrier-270m in
bfloat16 reached 0.394 on FiQA (in float16 it scored zero); EmbeddingGemma-2 (2026-09)
needs sentence-transformers 6 and ran on 2026-12-22: level with Harrier on FinanceBench (0.660, 20 questions won and
21 lost) and far behind on FiQA (0.315, −0.159 [−0.181, −0.138]), so Harrier stays; Mistral-Multimodal-Embed-1B scored 0.069 on FiQA. That was a selection error, not a calling error: its
card describes a CLIP-style image and video encoder and lists documents as out of scope, so it is dropped from text
retrieval (it would fit an experiment that searches pictures of pages).
