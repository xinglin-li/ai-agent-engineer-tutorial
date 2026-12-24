# The sample files of the lessons

Small pieces of the real runs, cut by [`scripts/lessons/make_samples.py`](../../scripts/lessons/make_samples.py). `.json` holds one object, `.jsonl` one record per line, `.gz` means compressed. In a notebook, `load("real_trace.json")` opens any of them.

这些小文件是从真实的运行记录里剪下来的，剪的脚本是 [`scripts/lessons/make_samples.py`](../../scripts/lessons/make_samples.py)。`.json` 是一个对象，`.jsonl` 一行一条记录，`.gz` 是压缩过的。在 notebook 里用 `load("real_trace.json")` 就能打开。

| File | What is inside | Lesson | Comes from |
|---|---|---|---|
| `real_trace.json` | 14 recorded steps of one conversation with a real model | 1 | this project |
| `day_of_traffic.jsonl.gz` | 120 conversations of simulated customers with a real model | 2 | this project |
| `amd_2022_annual_report.jsonl.gz` | the text of AMD's annual report for 2022, page by page | 3 | SEC filing |
| `five_parsers.json` | one question with its evidence; one page read by five programs; scores for 168 pages | 3 | FinanceBench, SEC filings |
| `chunk_table.json` | six ways to cut the reports into pieces | 3 | this project |
| `forum_search.json.gz` | questions and posts of a finance forum, with search results | 4 | FiQA |
| `report_search.json` | where the right page landed for 150 questions, seven ways to search | 4 | FinanceBench, SEC filings |
| `research_answers.jsonl.gz` | 172 answers of a small model with everything its tools returned | 5 | Nemotron RL Agentic Finance; SEC filings |
| `source_checks.json` | scores of models that look for invented passages | 5 | this project, measured on RAGTruth |
| `search_setups.json.gz` | 520 search setups on 150 questions | 6 | FinanceBench |
| `customer_messages.jsonl.gz` | 2,771 messages a large model wrote in the role of customers | 7 | this project |
| `guard_results.json` | scores of three guards and of the router | 7 | this project |
| `memory_answers.jsonl.gz`, `memory_costs.json` | 1,120 answers from four memories; what each costs and what it keeps after a deletion | 8 | this project |
| `three_versions.jsonl.gz` | 531 research runs, shortened | 9 | Nemotron RL Agentic Finance; SEC filings |
| `answers_to_label.json` | 50 answers with reference, verdict of a judge and answer key | 10 | Nemotron RL Agentic Finance |
| `run_signals.json.gz` | things code can count in 612 runs | 10 | this project |
| `judge_passes.json.gz` | 600 answers graded four times | 11 | this project |
| `smaller_model.json.gz` | one training conversation, five precisions on 640 questions, four trimmed contexts | 12 | this project; SEC filings |
| `two_weeks.csv.gz` | 24,000 log lines, invented, with a planted cause | 15 | this project |
| `small_and_large.json.gz` | 177 questions answered by a small and a large model | 16 | this project |
| `provider_days.json.gz`, `raw_markup.json`, `release.json.gz` | request logs of a normal day and of bad days; three versions of a model on the same 360 conversations | 16 | this project |

Lessons 13 and 14 make their own data while they run.

## Licenses

The code of this project is under the [MIT license](../../LICENSE). Pieces of other people's data keep their own license, also here:

| Source | License | What that means for you |
|---|---|---|
| [FinanceBench](https://huggingface.co/datasets/PatronusAI/financebench), Patronus AI (questions, answers, evidence) | [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) | name the source; **no commercial use** |
| [FiQA](https://huggingface.co/datasets/BeIR/fiqa) in the version of BEIR (questions, posts, relevance labels) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | name the source; share changed versions under the same license |
| [Nemotron-RL-Agentic-Finance-v1](https://huggingface.co/datasets/nvidia/Nemotron-RL-Agentic-Finance-v1), NVIDIA Corporation (questions, reference answers) | OpenMDW 1.1, copy in [OpenMDW-1.1.txt](OpenMDW-1.1.txt) | keep the notices and a copy of the license |
| [RAGTruth](https://github.com/ParticleMedia/RAGTruth) (used for the scores only) | MIT | |
| Annual and quarterly reports filed with the [SEC](https://www.sec.gov/search-filings) | public records | |

What was changed: records were selected, shortened and put into other fields; nothing was reworded.

Answers of models: Qwen3-4B, Qwen3.5-4B (also fine-tuned in this project), Muse Glimmer 1.5 and Gemma 4, all open models that ran on rented hardware. Customers, accounts, firms and prices are invented. No record comes from a real customer.
