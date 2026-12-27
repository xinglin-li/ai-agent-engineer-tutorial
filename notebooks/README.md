# The experiments

[中文](README.zh-CN.md) · [As web pages](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/experiments.html) · [The tutorial](../README.md)

The results you work with on the days were not made up. They come from these experiments: real models, real company reports, a rented graphics card. Each asks one question. All are saved with their results, so you can read them without running anything.

**You do not need any of this for the 25 days.** Read an experiment when you want to know where a number came from, or run one when you have a graphics card and an evening.

## The product and its customers

| | The question | What came out | Our run | Day |
|---|---|---|---|---|
| [01 · First conversation](01_first_conversation.ipynb) | Does the whole chain work, from a sentence to a trade? | Yes. Each turn takes 2 to 3 seconds, almost all of it in the model. The model did draft a sale of 60 shares for a customer who owns 50; the check in ordinary code refused it. | L4, 10 min | [Day 1](../days/01_one_conversation/day01.ipynb) |
| [02 · A day of traffic](02_a_day_of_traffic.ipynb) | The dashboard sees clicks. How often is it wrong about what really happened? | 120 customers: 99% got what they wanted, the dashboard says 93%. Everybody who changed their mind and cancelled was counted as a failure. | L4, 15 min | [Day 5](../days/05_a_day_of_customers/day05.ipynb) |

## Search

| | The question | What came out | Our run | Day |
|---|---|---|---|---|
| [03 · Building the knowledge base](03_knowledge_base.ipynb) | After reading and cutting 84 reports: is the answer still in there, in one piece? | Reading lost nothing. Cutting did the damage: with pieces of 1,500 characters the evidence stays whole for 67% of 150 questions, with whole pages for all of them. | no graphics card, 1 min | [Day 6](../days/06_is_the_answer_in_there/day06.ipynb) |
| [04 · Retrieval: what actually finds the evidence](04_retrieval.ipynb) | Search by words, by meaning, by both, with a second look? | Knowing which report to look in helps most: the right page is among the first five for 60% of the questions instead of 30%. After that, search by meaning (60%) beats search by words (37%). | L4, 50 min | [Day 7](../days/07_finding_the_right_page/day07.ipynb) |
| [05 · Vector indexes: exact, approximate, and filtered](05_vector_indexes.ipynb) | When do you need a special index, and what does it cost? | Not at this size: comparing with all 57,638 texts takes 7 ms. An approximate index is 25 to 30 times faster and finds 96% of the same results. But for a customer who owns 1% of the documents it finds fewer than half. | L4, 10 min | [Day 7](../days/07_finding_the_right_page/day07.ipynb) |
| [09 · Training the search models](09_retrieval_finetune.ipynb) | Does it pay to train the search models on your own texts? | For the first search, yes: 73% instead of 66%. The small second-look model is nine times faster than its teacher and shines on generated questions, but on questions from real analysts it adds nothing. | A100, 2 h | [Day 7](../days/07_finding_the_right_page/day07.ipynb) |
| [12 · Reading tables out of PDFs](12_parsing_tables.ipynb) | Is it worth a graphics card to read a report? | The free pdfplumber keeps 96% of the table rows in one piece, the simplest reader only 64%. The best model reaches 99%, at six times the time; the slowest needs 33 seconds a page and is no better. | L4, 1 h 53 min | [Day 6](../days/06_is_the_answer_in_there/day06.ipynb) |
| [16 · Searching for the best set-up, and not believing the winner](16_rag_config_search.ipynb) | Which of 520 combinations is best, and how much of its lead is luck? | The winner finds the evidence for 95% of the questions, the start 53%. A version almost six times faster gives practically as many right answers: 48% against 49%. More evidence did not mean better answers. | L4, 3 h 30 min | [Day 9](../days/09_ways_to_search/day09.ipynb) |

## Measuring

| | The question | What came out | Our run | Day |
|---|---|---|---|---|
| [06 · The starting point: a small model against a large one](06_research_baseline.ipynb) | How far is the small model from the large one, before any training? | Very far: 9 against 48 of 100 hard questions, 58 against 95 of 100 questions about reported figures. In 260 of its 305 runs the small model never handed in an answer. | A100 (small model: L4), about 4 h | [Day 11](../days/11_read_the_failures_first/day11.ipynb) |
| [11 · Measuring the measurers](11_judges.ipynb) | How far can you trust the models that give the marks? | The judge agrees with the checked answer key on 90% of 628 answers. The reward model prefers the right answer in 84% of the pairs, but only in 8 of 14 when the wrong answer is the longer one. | A100, 14 min | [Day 12](../days/12_be_the_judge/day12.ipynb) |
| [14 · Repairing the grade](14_answer_keys.ipynb) | The automatic grade says “wrong”. Is it? | Often not. It wanted every bold number of the reference, even page numbers. With a proper answer key the large model gets 60% instead of 43%, and the grade agrees with a careful reader in 90% of the cases instead of 74%. | A100, 21 min | [Day 11](../days/11_read_the_failures_first/day11.ipynb), [Day 12](../days/12_be_the_judge/day12.ipynb) |
| [19 · The judge changed, the product did not](19_judge_swap.ipynb) | The score moved. Did the assistant change, or its judge? | The same 600 answers were judged four times: 197, 202, 203 and 212 were accepted. The biggest jump came from “tidying up” the judge’s instructions. | L4, 27 min | [Day 13](../days/13_the_score_went_up/day13.ipynb) |

## Training

| | The question | What came out | Our run | Day |
|---|---|---|---|---|
| [07 · Training data from a larger model](07_teacher_data.ipynb) | Where does training data come from when nobody has written any? | The large model works through 1,512 practice questions, and code keeps the 1,052 whose answer is right (1,111 after the grading was repaired in experiment 14). It also writes 3,320 search questions and 2,954 customer messages. | A100, 4 h 17 min | [Day 15](../days/15_a_smaller_cheaper_model/day15.ipynb) |
| [08 · Three small models that do one job each](08_classifiers.ipynb) | Can small, cheap models do the sorting, the checking and the guarding? | Sorting: yes, 98% right, keyword rules 74%. Checking for invented statements: nearly as good as the best public model. Guarding: 98% of attacks in new words are caught, but only 54% of those in a style it has never seen. | A100, 28 min | [Day 8](../days/08_did_it_make_that_up/day08.ipynb), [Day 16](../days/16_instructions_in_a_filing/day16.ipynb) |
| [10 · Training the small model on good examples](10_student_sft.ipynb) | How much does training add once the tools are repaired? | Hard questions: 26 right before training, 37 after, of 77. Questions about figures: 86 and 94 of 100. It also needs fewer than half the tokens. The repair of the tools had brought more. | A100, 1 h 50 min | [Day 11](../days/11_read_the_failures_first/day11.ipynb), [Day 15](../days/15_a_smaller_cheaper_model/day15.ipynb) |
| [13 · Letting the model practise on its own](13_student_grpo.ipynb) | Does it get better by trying each question several times and being graded? | Perhaps: 41 instead of 37 of 77 hard questions, which could be chance. Only 109 of 696 practice questions taught it anything; the others it got always right or always wrong. | A100, 4 h | [Day 15](../days/15_a_smaller_cheaper_model/day15.ipynb) |
| [22 · Training again, with the product's own conversations mixed in](22_student_mixed_data.ipynb) | Can one model do research and still take orders? | Yes. With one product conversation in every five, 97.2% of the customers are served instead of 62.5%, for 2 points less in research. | L4, 7 h 50 min | [Day 19](../days/19_a_bad_day_at_the_provider/day19.ipynb) |

## Running it

| | The question | What came out | Our run | Day |
|---|---|---|---|---|
| [15 · Four bits, twice](15_student_quantized.ipynb) | Does a model get worse when its numbers are stored with less precision? | Not measurably: 557 of 640 right with 16 bits, 552 with 8, 560 with 4. Asking the same model twice already changes 11 answers. Memory falls from 7.9 to 3.0 GB. | L4, 10 h 40 min | [Day 15](../days/15_a_smaller_cheaper_model/day15.ipynb) |
| [17 · Long-term memory](17_memory.ipynb) | What gets written down, what changes, and what is really forgotten? | After “please forget that”, two popular libraries still held the fact for 38 and 40 of 40 customers. Ours, which checks who said it before it writes, held it for none. It was made for exactly these traps, so read its score with care. | L4, 1 h | [Day 10](../days/10_a_memory_nobody_asked_for/day10.ipynb) |
| [18 · Cutting off old tool results](18_trimmed_context.ipynb) | Long conversations are expensive. Does cutting the old part save money? | No. The cheapest rule still costs 1.5 times as much, because the provider can no longer reuse what it has read. The plainest rule also loses 11 points of right answers on easy questions. | L4, 2 h | [Day 15](../days/15_a_smaller_cheaper_model/day15.ipynb) |
| [20 · The trained model takes orders, and two bad days](20_student_in_product.ipynb) | The model got better at research. Is it still good at its old job? | No: 62.5% of the customers are served instead of 97.5%. With the wrong parser it is 19%, and not a single error shows up anywhere. | L4, 1 h 5 min | [Day 19](../days/19_a_bad_day_at_the_provider/day19.ipynb) |
| [21 · One server, two jobs](21_adapter_per_request.ipynb) | Can the training be switched on for some requests only? | Yes. Orders are served as well as before (97.5%), research as well as after the training. When both share the card, the usual answer takes 4.2 instead of 2.8 seconds. | L4, 43 min | [Day 19](../days/19_a_bad_day_at_the_provider/day19.ipynb) |
| [23 · One agent or several](23_one_agent_or_several.ipynb) | Eight companies to look up: one researcher, or eight at once? | It depends on who hands out the work. In the first exam, with eight companies, the one agent got 23 of 40 questions completely right, a team with a supervisor 20 and a team with a plan 15. Whoever divided the question retold it, and got years and companies wrong. Then a few lines of code did the dividing, and every researcher received the user's own sentence. In a second exam with 160 new questions and a rule written down beforehand, this team got 107 of 120 right with four companies, against 88 for the one agent, and 32 of 40 with eight, against 22, for about 1.6 times the money. The team with a supervisor got 85 of 120, no better than one agent. | L4, about 28 h | [Day 20](../days/20_one_agent_or_several/day20.ipynb) |

## One turn of the wheel

| | The question | What came out | Our run | Day |
|---|---|---|---|---|
| [24 · A week of customers who speak plainly](24_a_week_of_customers.ipynb) | Customers write “half of my Apple” and not “10 shares of AAPL”. What goes wrong, and who notices? | In 71% of 4,997 visits the first answer was right; the dashboard said 86%. The most frequent mistake is a needless question, 921 times, and four out of five of them count as a success. Customers who say “limit order” hear that we cannot wait for a price. Of those who say the same in plain words, almost half do not. A second model that read 300 conversations reported a big problem that did not exist: our record had left out the customers' clicks. With one line for each click in it, the same model found only true ones. | L4, about 1 h | [Day 21](../days/21_sixty_out_of_five_thousand/day21.ipynb), [Day 22](../days/22_what_would_have_been_right/day22.ipynb), [Day 23](../days/23_repair_the_code_or_train/day23.ipynb) |
| [25 · Repair the code, or train on the log?](25_repair_or_train.ipynb) | The same mistakes, twelve ways to repair them: the instructions, the tools, or a model trained on the product's own log. Which one helps? | Of 400 questions 69% were right to begin with. New tools: 70%. Instructions that we wrote: 94%. Instructions that another model wrote: 99%. We selected 900 examples per group, reserved 45 for validation and trained on 855. We drew and trained three times, to see how much is luck: random examples gave between 69% and 75%, checked examples with successful retries between 94% and 95%. But whoever acts at once also acts for the wrong people. With our instructions 18 of 1,200 customers got an order that they had not asked for, and of 200 messages with a stranger's order inside, 6 were obeyed instead of 1. Version 2 is the machine's text, corrected by a person, with a check in code behind it: 97% of 1,200 new customers served right at once, against 72%, and none of the 200 obeyed. | L4, about 5 h, and 6 h more for section 9 | [Day 22](../days/22_what_would_have_been_right/day22.ipynb), [Day 23](../days/23_repair_the_code_or_train/day23.ipynb), [Day 24](../days/24_who_still_has_to_look/day24.ipynb) |
| [26 · Two weeks live](26_two_weeks_live.ipynb) | Does the new version really help the customers, and who notices when the customers change? | Yes: 98% of the visits went right at once instead of 73%, and the dashboard showed only a third of the gain. Then an advertisement brought a new kind of request, and of 406 such visits version 2 got 23 right. No exam had warned us; the queue of doubtful orders did, 73 on the first day instead of 4. Version 3 got one more tool and passed both exams, 97% with new customers. Looked at kind by kind, it had got worse at two old kinds of request, because the model takes the new tool for those as well. Describing the tool better did not help. On a fresh set of 1,200 requests, training on the logs cut unnecessary uses of the new tool from 61 to 2. The trained version got 1,188 right on the first try (99%). | L4, about 4.5 h | [Day 25](../days/25_two_weeks_live/day25.ipynb) |

## Run one yourself

Open a notebook in Google Colab (the link is at its top) and choose a graphics card under *Runtime → Change runtime type*. L4 and A100 are the names of the cards we rented; a card like ours, or a larger one, works. The first cells download the code and install the packages.

- **01 and 02** need nothing else. 04 and 05 download their public data themselves. 03 says at its top what to run first.
- **From 06 on** you need more data, which these three commands get, once. `DATA` stands for `/content/tradeassist-sim-data`, or for a folder on your Google Drive.

  ```
  python scripts/download_data.py --out DATA/raw --research
  python scripts/build_research_corpus.py --companies data/research_companies.txt --cache DATA/edgar-cache --db DATA/research/research.duckdb
  python scripts/embed_corpus.py --db DATA/research/research.duckdb --out DATA/vectors/harrier-oss-v1-0.6b
  ```

  The first gets the questions. The second collects 3,117 company reports from the website of the SEC, which takes a few hours and 10 GB. The SEC asks automated visitors for a contact address: set `TRADEASSIST_SEC_CONTACT` to yours. The third turns the reports into vectors, about eight hours on an L4. Only 09 cannot do without it; the others are slower.
- Many notebooks **read the results of earlier ones**; the table at the top of each says which. The files are not in this repository, so you have to run those first. To keep a model that you trained, together with its recipe: `python scripts/register_models.py --registry DATA/registry FOLDER`.
- Results go to `/content/tradeassist-sim-data`, which disappears together with the rented machine. To keep them, mount your Google Drive and set `TRADEASSIST_DATA_HOME` to a folder there.
- `scripts/` and `src/` are ordinary Python; `docs/` explains [how the models were chosen](../docs/model-selection.md) and [what the trained model can and cannot do](../docs/model-card-student.md).

*This page is written by `python scripts/days/build.py pages` from `scripts/days/experiments.py`. Repository: [ai-agent-engineer-tutorial](https://github.com/xinglin-li/ai-agent-engineer-tutorial).*
