# The sample files of the days · 每天用到的数据样本

Small pieces of the real runs, cut by [`scripts/days/make_samples.py`](../../scripts/days/make_samples.py). `.json` holds one object, `.jsonl` one record per line, `.gz` means compressed. In a notebook, `load("real_trace.json")` opens any of them. You can also look at them without code: each day has a page that shows its data up close, such as [the one of day 17](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/17_the_process_dies/data.html).

这些小文件是从真实的运行记录里剪下来的，剪的脚本是 [`scripts/days/make_samples.py`](../../scripts/days/make_samples.py)。`.json` 是一个对象，`.jsonl` 一行一条记录，`.gz` 是压缩过的。在 notebook 里用 `load("real_trace.json")` 就能打开。不想写代码也能看：每一天都有一页把数据摊开来讲，比如[第 17 天的](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/17_the_process_dies/data.html?lang=zh)。

| File | What is inside | Day | Comes from |
|---|---|---|---|
| `real_trace.json` | 14 recorded steps of one conversation with a real model | 1 | this project |
| `small_model.json` | how a small open model cuts text into tokens, which next words it finds likely, and its answers in the exam | 3 | this project |
| `day_of_traffic.jsonl.gz` | 120 conversations of simulated customers with a real model | 5 | this project |
| `amd_2022_annual_report.jsonl.gz` | the text of AMD's annual report for 2022, page by page | 6, 7 | SEC filing |
| `five_parsers.json` | one question with its evidence; one page read by five programs; scores for 168 pages | 6 | FinanceBench, SEC filings |
| `chunk_table.json` | six ways to cut the reports into pieces | 6 | this project |
| `forum_search.json.gz` | questions and posts of a finance forum, with search results | 7 | FiQA |
| `report_search.json` | where the right page landed for 150 questions, seven ways to search | 7 | FinanceBench, SEC filings |
| `research_answers.jsonl.gz` | 172 answers of a small model with everything its tools returned | 8 | Nemotron RL Agentic Finance; SEC filings |
| `source_checks.json` | scores of models that look for invented passages | 8 | this project, measured on RAGTruth |
| `search_setups.json.gz` | 520 search set-ups on 150 questions | 9 | FinanceBench |
| `memory_answers.jsonl.gz`, `memory_costs.json` | 1,120 answers from four memories; what each costs and what it keeps after a deletion | 10 | this project |
| `three_versions.jsonl.gz` | 531 research runs, shortened | 11 | Nemotron RL Agentic Finance; SEC filings |
| `two_against_the_key.json` | the deciding lines of five annual reports, for five questions with a doubtful key | 11 | SEC filings |
| `answers_to_label.json` | 50 answers with reference, verdict of a judge and answer key | 12 | Nemotron RL Agentic Finance |
| `run_signals.json.gz` | things code can count in 612 runs | 12 | this project |
| `judge_passes.json.gz` | 600 answers graded four times | 13 | this project |
| `smaller_model.json.gz` | one training conversation, five precisions on 640 questions, four shortened contexts | 2, 15 | this project; SEC filings |
| `customer_messages.jsonl.gz` | 2,771 messages a large model wrote in the role of customers | 16 | this project |
| `guard_results.json` | scores of three guards and of the router | 16 | this project |
| `two_weeks.csv.gz` | 24,000 log lines, invented, with a planted cause | 18 | this project |
| `small_and_large.json.gz` | 177 questions answered by a small and a large model | 19 | this project |
| `provider_days.json.gz`, `raw_markup.json`, `release.json.gz` | request logs of a normal day and of bad days; three versions of a model on the same 360 conversations | 19 | this project |
| `one_or_several.json.gz` | 240 questions, answered by one agent, by it twice more, and by two kinds of team; every lookup of the teams, and why each wrong figure was wrong | 20 | this project; SEC filings; Nemotron RL Agentic Finance |
| `december.txt.gz` | a week of conversations as they were exported, about 5,000 lines, some of them broken | 21, 22, 23 | this project |
| `december_truth.json.gz` | what was wrong in each of these conversations; only a simulator knows that | 21, 22, 23 | this project |
| `machine_readers.json.gz` | what two machine readers said about 300 of them, and the issues that MLflow made of it | 21 | this project |
| `exam.jsonl.gz` | 400 questions taken from that week, each with the account of the moment and what would have been right | 22, 23, 24, 25 | this project |
| `versions.json.gz` | the answers of twelve versions of the assistant to this exam, and what each was made from | 22, 23, 24, 25 | this project |
| `two_weeks_live.json.gz` | ten days of visits (five with two versions side by side, then five with version 2 alone), the fixed questions of the second week, and version 3 | 25 | this project |

Days 4, 14 and 17 make their own data while they run. 第 4、14、17 天的数据，是当场生成的。

## Licenses

The code of this project is under the [MIT license](../../LICENSE). Pieces of other people's data keep their own license, also here. 本项目的代码是 MIT 许可；别人的数据片段，在这里也仍然适用它们自己的许可。

| Source | License | What that means for you |
|---|---|---|
| [FinanceBench](https://huggingface.co/datasets/PatronusAI/financebench), Patronus AI (questions, answers, evidence) | [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) | name the source; **no commercial use** |
| [FiQA](https://huggingface.co/datasets/BeIR/fiqa) in the version of BEIR (questions, posts, relevance labels) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | name the source; share changed versions under the same license |
| [Nemotron-RL-Agentic-Finance-v1](https://huggingface.co/datasets/nvidia/Nemotron-RL-Agentic-Finance-v1), NVIDIA Corporation (questions, reference answers) | OpenMDW 1.1, copy in [OpenMDW-1.1.txt](OpenMDW-1.1.txt) | keep the notices and a copy of the license |
| [RAGTruth](https://github.com/ParticleMedia/RAGTruth), [prompt_injections_v2](https://huggingface.co/datasets/yanismiraoui/prompt_injections_v2) | MIT; Apache 2.0 | only scores measured on them are here, none of their texts |
| Annual and quarterly reports filed with the [SEC](https://www.sec.gov/search-filings), as text and as two pictures of pages (day 6) | public filings | [free to access and reuse](https://www.sec.gov/about/webmaster-frequently-asked-questions), says the SEC |

What was changed: records were selected, shortened and put into other fields; nothing was reworded.

Answers of models: Qwen3-0.6B, Qwen3.5-0.8B, Qwen3-4B, Qwen3.5-4B (also fine-tuned in this project), Muse Glimmer 1.5 and Gemma 4, all of them open models under the Apache 2.0 license that ran on rented hardware. Customers, accounts, firms and prices are invented. No record comes from a real customer.
