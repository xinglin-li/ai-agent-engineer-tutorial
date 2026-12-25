<h1 align="center">Your first month as an AI agent engineer</h1>

<p align="center"><b>A tutorial that simulates the job.</b> 20 workdays with real data, real code and real models.</p>

<p align="center">
<a href="https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/index.html"><img src="docs/images/open.svg" height="62" alt="Open the website"></a>
</p>

<p align="center">Free, in your browser, also on a phone. Nothing to install, no account. &nbsp;·&nbsp; <a href="README.zh-CN.md">中文版</a></p>

<p align="center">
<a href="https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/index.html"><img src="docs/images/tour.gif" alt="Half a minute on the website: make a decision, see what real data looks like, write code and run it in the page, review a colleague's change, keep a card."></a>
</p>

You have just joined the team behind TradeAssist, an AI assistant in the app of a broker. Every day begins with messages from your colleagues: a customer has bought twice, the quality score jumped over the weekend, a supplier has an offer that ends on Friday. You look at the real data, write some code, review a colleague's pull request, and tell the team what you found.

You need basic Python and a laptop. No graphics card, no account, no API key, no machine learning.

You will meet: the agent loop, tool calling, LangGraph, MCP, RAG, long-term memory, evaluation and LLM judges, A/B tests, LoRA and 4-bit models, prompt injection and guardrails, crash recovery, and teams of agents. Each of them on the day you need it.

**20 workdays · 90+ cards to know by heart · 120 words explained · 23 experiments with all their results**

[![tests](https://github.com/xinglin-li/ai-agent-engineer-tutorial/actions/workflows/tests.yml/badge.svg)](https://github.com/xinglin-li/ai-agent-engineer-tutorial/actions/workflows/tests.yml) [![code: MIT](https://img.shields.io/badge/code-MIT-2f7bd0)](LICENSE) ![no graphics card needed](https://img.shields.io/badge/graphics_card-not_needed-2e8b57) ![English and Chinese](https://img.shields.io/badge/English-%E4%B8%AD%E6%96%87-5b6675)

## A taste of it

A customer types `px SPY`. That is traders' shorthand for “what is the price of SPY?”

| Version | Customers served | What this customer gets |
|---|---|---|
| old | 351 of 360 | “The current price of SPY is $600.00.” |
| new | 350 of 360 | an order to buy one share of SPY |

The average hardly moved, so the new version was about to go live. For this customer it is wrong every single time. How do you notice before your customers do? That is [day 19](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/19_a_bad_day_at_the_provider/index.html).

## What is on the website

| | |
|---|---|
| **[The 20 days](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/index.html)** | Each begins with messages from your colleagues and ends with what you say in the stand-up. In between: words explained when you click them, code, a pull request on which you decide. |
| **[The real data](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/real_data.html)** | A conversation as the log stores it, a page of an annual report and what five programs made of it, every step of a wrong answer. Each day has a page that lays its data out. |
| **[Code that runs in the page](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/01_one_conversation/index.html)** | Change it, press *Run*, see what happens. Python starts inside your browser; nothing is installed, and nothing you type leaves your computer. |
| **[The cards](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/cards.html)** | 93 things you should be able to say without looking them up. Turn them over one by one. |
| **[The interview questions](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/stories.html)** | One for each day, and the story that answers it. |
| **[The experiments](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/experiments.html)** | 23 long ones, on rented graphics cards, with everything they printed. |

[![The start page: three messages from colleagues, how a day goes, and the first week](docs/images/home.png)](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/index.html)

## Run it on your own computer

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), which fetches the right Python and all packages for you. Then:

```
git clone https://github.com/xinglin-li/ai-agent-engineer-tutorial
cd ai-agent-engineer-tutorial
uv run --group days jupyter lab days/01_one_conversation/day01.ipynb
```

The first start takes a few minutes. Your browser opens day 1; **Shift + Enter** runs a cell and goes to the next one. Each day also has a link to open it in Google Colab, where nothing has to be installed at all.

The notebooks can be read right here on GitHub too: they are saved with their results. And the website is among the files: to read it without a network, double-click `days/index.html`.

## The month

Take the first week in order. After that, follow your interest.

<!-- days: written by scripts/days/build.py -->

### Week 1 · The product works

What an agent is made of, and how a real one is put together.

| Day | | What you do | Look inside |
|---|---|---|---|
| 1 | [One conversation, from question to trade](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/01_one_conversation/index.html)<br><sub>LangGraph · tool calling · human in the loop</sub> | Follow one customer's sentence through the whole system, and see why the AI can suggest an order but can never place one. | [the&nbsp;data](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/01_one_conversation/data.html)<br>[notebook](days/01_one_conversation/day01.ipynb)<br><sub>45&nbsp;min</sub> |
| 2 | [Write the agent loop yourself](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/02_write_the_loop_yourself/index.html)<br><sub>agent loop · JSON Schema · step limits</sub> | Build a working agent in plain Python, without any framework, and then try to break it. | [the&nbsp;data](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/02_write_the_loop_yourself/data.html)<br>[notebook](days/02_write_the_loop_yourself/day02.ipynb)<br><sub>60&nbsp;min</sub> |
| 3 | [A real model on your own computer](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/03_a_real_model/index.html)<br><sub>tokens · temperature · chat template · model choice</sub> | Load a small open model, watch it choose word after word, put it into yesterday's loop, and let an exam decide whether a newer model is the better one. | [the&nbsp;data](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/03_a_real_model/data.html)<br>[notebook](days/03_a_real_model/day03.ipynb)<br><sub>70&nbsp;min</sub> |
| 4 | [Another team's tools: MCP](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/04_another_teams_tools/index.html)<br><sub>MCP · JSON-RPC · tool poisoning</sub> | Connect your agent to a tool server that another team runs, read every message that goes over the wire, and see how such a tool can rob you. | [the&nbsp;data](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/04_another_teams_tools/data.html)<br>[notebook](days/04_another_teams_tools/day04.ipynb)<br><sub>60&nbsp;min</sub> |
| 5 | [A day of customers: what the dashboard sees, and what really happened](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/05_a_day_of_customers/index.html)<br><sub>simulated users · success metrics</sub> | Watch one trading day from both sides, and find the sessions your dashboard gets wrong. | [the&nbsp;data](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/05_a_day_of_customers/data.html)<br>[notebook](days/05_a_day_of_customers/day05.ipynb)<br><sub>50&nbsp;min</sub> |

### Week 2 · Finding the facts

Search, sources and memory: getting the right text in front of the model.

| Day | | What you do | Look inside |
|---|---|---|---|
| 6 | [Is the answer in there at all? From a PDF to searchable pieces](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/06_is_the_answer_in_there/index.html)<br><sub>RAG · PDF parsing · chunking</sub> | Turn a real annual report into pieces a computer can search, and catch the two places where answers get lost. | [the&nbsp;data](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/06_is_the_answer_in_there/data.html)<br>[notebook](days/06_is_the_answer_in_there/day06.ipynb)<br><sub>50&nbsp;min</sub> |
| 7 | [Finding the right page: search, how to score it, and a leak](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/07_finding_the_right_page/index.html)<br><sub>BM25 · embeddings · reranking · nDCG</sub> | Search a real annual report, measure six ways to do it better, and find out how one firm got to see another firm's notes. | [the&nbsp;data](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/07_finding_the_right_page/data.html)<br>[notebook](days/07_finding_the_right_page/day07.ipynb)<br><sub>70&nbsp;min</sub> |
| 8 | [Did the model make that number up?](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/08_did_it_make_that_up/index.html)<br><sub>hallucination · grounding · layered checks</sub> | Check 172 real research answers figure by figure, and find out which mistakes code can catch and which it cannot. | [the&nbsp;data](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/08_did_it_make_that_up/data.html)<br>[notebook](days/08_did_it_make_that_up/day08.ipynb)<br><sub>55&nbsp;min</sub> |
| 9 | [520 ways to set up search, and why not to trust the winner](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/09_ways_to_search/index.html)<br><sub>RAG tuning · Pareto front · winner's curse</sub> | Compare 520 set-ups at once, pick one for the product, and find out how much of the top score was luck. | [the&nbsp;data](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/09_ways_to_search/data.html)<br>[notebook](days/09_ways_to_search/day09.ipynb)<br><sub>50&nbsp;min</sub> |
| 10 | [An assistant that remembers things nobody said](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/10_a_memory_nobody_asked_for/index.html)<br><sub>long-term memory · Mem0 · memory poisoning</sub> | Compare four ways to remember a customer, then investigate a complaint: “I never told you that.” | [the&nbsp;data](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/10_a_memory_nobody_asked_for/data.html)<br>[notebook](days/10_a_memory_nobody_asked_for/day10.ipynb)<br><sub>55&nbsp;min</sub> |

### Week 3 · Is it any good?

Measuring quality without fooling yourself.

| Day | | What you do | Look inside |
|---|---|---|---|
| 11 | [Read the failures first](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/11_read_the_failures_first/index.html)<br><sub>error analysis · harness · tool errors · answer keys</sub> | A model gets 21 of 177 questions right. Find out why before you try to make the model better. | [the&nbsp;data](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/11_read_the_failures_first/data.html)<br>[notebook](days/11_read_the_failures_first/day11.ipynb)<br><sub>65&nbsp;min</sub> |
| 12 | [Be the judge: label fifty answers](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/12_be_the_judge/index.html)<br><sub>LLM as a judge · labeling · kappa</sub> | A model graded two other models. Grade fifty of the same answers yourself, and find out how far its marks can be trusted. | [the&nbsp;data](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/12_be_the_judge/data.html)<br>[notebook](days/12_be_the_judge/day12.ipynb)<br><sub>70&nbsp;min</sub> |
| 13 | [The score went up, and nothing had improved](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/13_the_score_went_up/index.html)<br><sub>judge drift · regression set</sub> | Investigate good news: on Monday the quality score is higher, and everybody wants to celebrate. | [the&nbsp;data](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/13_the_score_went_up/data.html)<br>[notebook](days/13_the_score_went_up/day13.ipynb)<br><sub>45&nbsp;min</sub> |
| 14 | [Is the new version really better? Testing on live customers](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/14_is_the_new_version_better/index.html)<br><sub>A/B tests · CUPED · canary · fair queues</sub> | Run an experiment whose true result you know, and see which ways of reading it find effects that are not there. | [the&nbsp;data](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/14_is_the_new_version_better/data.html)<br>[notebook](days/14_is_the_new_version_better/day14.ipynb)<br><sub>55&nbsp;min</sub> |
| 15 | [Cheaper, without getting worse](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/15_a_smaller_cheaper_model/index.html)<br><sub>LoRA · quantization · prompt caching · GRPO</sub> | Find out what a trained model really costs, and test three savings. One of them turns out to be more expensive. | [the&nbsp;data](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/15_a_smaller_cheaper_model/data.html)<br>[notebook](days/15_a_smaller_cheaper_model/day15.ipynb)<br><sub>55&nbsp;min</sub> |

### Week 4 · Keeping it alive

Attacks, crashes, alarms, outages: what the job is like once customers are there.

| Day | | What you do | Look inside |
|---|---|---|---|
| 16 | [Somebody hid instructions in a document](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/16_instructions_in_a_filing/index.html)<br><sub>prompt injection · guardrails · least privilege</sub> | Assume the model has been completely fooled, and find out what still protects the customer. | [the&nbsp;data](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/16_instructions_in_a_filing/data.html)<br>[notebook](days/16_instructions_in_a_filing/day16.ipynb)<br><sub>55&nbsp;min</sub> |
| 17 | [The process dies in the middle of an order](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/17_the_process_dies/index.html)<br><sub>durable execution · idempotency · race conditions</sub> | Kill the program at the worst possible moment, start it again, and count how often the customer has bought. | [the&nbsp;data](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/17_the_process_dies/data.html)<br>[notebook](days/17_the_process_dies/day17.ipynb)<br><sub>50&nbsp;min</sub> |
| 18 | [More customers ask for a person](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/18_more_customers_want_a_person/index.html)<br><sub>monitoring · incident analysis · rollback</sub> | The alarm rings, and the support lead wants to roll everything back. Find out what really happened before anybody touches anything. | [the&nbsp;data](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/18_more_customers_want_a_person/data.html)<br>[notebook](days/18_more_customers_want_a_person/day18.ipynb)<br><sub>50&nbsp;min</sub> |
| 19 | [A bad day at the model provider, and a release that looked fine](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/19_a_bad_day_at_the_provider/index.html)<br><sub>cascades · rate limits · failover · release checks</sub> | Three things that happen to everybody who runs a model: the bill, the outage, and the new version that loses something nobody checked. | [the&nbsp;data](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/19_a_bad_day_at_the_provider/data.html)<br>[notebook](days/19_a_bad_day_at_the_provider/day19.ipynb)<br><sub>60&nbsp;min</sub> |
| 20 | One agent, or several? | being written | |

<!-- /days -->

### How a day goes

1. **The inbox.** What your colleagues want, in their words.
2. **The words you will meet**, in plain language, and any piece of Python that is new to you.
3. **The real data.** A conversation, a log, an annual report, a wrong answer. You look before you calculate.
4. **The code**, in small steps, with the result under each.
5. **In a real company.** What is different when it is not a tutorial.
6. **Your turn.** Change something; then write a piece yourself. A check tells you whether it is right, and a solution is folded away below.
7. **A pull request to review.** A colleague would like to merge something. Some of it is fine, and some only looks harmless. Approve it, or ask for changes?
8. **What you say in tomorrow's stand-up.** If you cannot say it in a few sentences, you have not understood it yet.
9. **Know by heart.** Three to six cards for each day. [All of them](docs/must-know.md) on one page.

## Twenty interview questions

After the month you can answer each of these with something you have seen yourself: what broke, how you noticed, what you changed, and how you knew that it helped. [One way to tell each story](docs/stories.md).

<!-- questions: written by scripts/days/build.py -->

- How do you keep a language model from doing something dangerous, such as placing an order on its own? [day 1](days/01_one_conversation/day01.ipynb)
- What is an agent, really? Could you build one without a framework? [day 2](days/02_write_the_loop_yourself/day02.ipynb)
- How do you decide which model to use? [day 3](days/03_a_real_model/day03.ipynb)
- What is MCP, and what can go wrong when you connect somebody else's tools? [day 4](days/04_another_teams_tools/day04.ipynb)
- How do you measure whether an agent is successful? [day 5](days/05_a_day_of_customers/day05.ipynb)
- Your RAG system gives poor answers. Where do you look first? [day 6](days/06_is_the_answer_in_there/day06.ipynb)
- How would you improve the search behind a RAG system, and how do you know that it got better? [day 7](days/07_finding_the_right_page/day07.ipynb)
- How do you catch hallucinations? [day 8](days/08_did_it_make_that_up/day08.ipynb)
- How do you choose between hundreds of configurations without fooling yourself? [day 9](days/09_ways_to_search/day09.ipynb)
- How would you give an agent long-term memory? [day 10](days/10_a_memory_nobody_asked_for/day10.ipynb)
- Tell me about a time when you made an agent better. [day 11](days/11_read_the_failures_first/day11.ipynb)
- Can you trust a model that grades another model? [day 12](days/12_be_the_judge/day12.ipynb)
- Your quality score went up overnight. What do you do? [day 13](days/13_the_score_went_up/day13.ipynb)
- How do you test a new version on real customers? [day 14](days/14_is_the_new_version_better/day14.ipynb)
- How do you make a model cheaper to train and to run? [day 15](days/15_a_smaller_cheaper_model/day15.ipynb)
- How do you protect an agent against prompt injection? [day 16](days/16_instructions_in_a_filing/day16.ipynb)
- How do you make sure that an order is never executed twice? [day 17](days/17_the_process_dies/day17.ipynb)
- An alarm goes off in production. Walk me through what you do. [day 18](days/18_more_customers_want_a_person/day18.ipynb)
- What do you do when your model provider goes down? [day 19](days/19_a_bad_day_at_the_provider/day19.ipynb)

<!-- /questions -->

## What is real, and what is not

| Real | Invented |
|---|---|
| the models, and every answer they gave | the customers, the firms, the accounts, your colleagues |
| the company reports, filed with the US securities regulator (SEC) | the share prices |
| the questions people asked in a finance forum | the bad days: we caused them on purpose |
| all measured times, scores and costs | |

Each day says at the top which of its data is which. We did not invent results: they come from [23 experiments](notebooks/README.md) on rented graphics cards, and those are here as well, with everything they printed.

## What came out

You will find these out yourself. If you only have a minute:

| Question | Answer | Day |
|---|---|---|
| Better tools, or a better model? | Tools first. Better error messages and one reminder took the same small model from 21 to 109 right answers out of 177. Training it afterwards: 117. | [11](days/11_read_the_failures_first/day11.ipynb) |
| Is the newer, bigger model better? | Not for us. The newer, bigger one from the same makers got 4 of our 12 test questions right, the old one 11. And a “clearer” instruction took the old one down to 9. | [3](days/03_a_real_model/day03.ipynb) |
| Does it matter which program reads the PDF? | Yes. The simplest keeps 64% of the table rows in one piece, a better one 99%. | [6](days/06_is_the_answer_in_there/day06.ipynb) |
| Does more evidence give better answers? | Hardly. The search found the evidence for 95% of the questions instead of 81%, and took almost six times as long. Right answers: 49% instead of 48%. | [9](days/09_ways_to_search/day09.ipynb) |
| Can a sentence in a document get into the assistant's memory? | Yes. A popular ready-made memory later repeated it to 28 of 40 customers as if it were their own wish. A memory that checks who said it did so for none. | [10](days/10_a_memory_nobody_asked_for/day10.ipynb) |
| The quality score rose. Is the product better? | Perhaps only the judge changed. A shorter instruction to the judge passed 14 of 435 *unchanged* answers that had failed before. | [13](days/13_the_score_went_up/day13.ipynb) |
| Two versions give the same “wrong” answer. Whose mistake is it? | Often the exam's. We found five such questions among 100 of our own: four times the answer key was wrong. | [11](days/11_read_the_failures_first/day11.ipynb) |
| Does a model get worse if its numbers are stored in 4 bits instead of 16? | Not measurably: 560 against 557 right of 640. Asking the same model twice already changes 11. | [15](days/15_a_smaller_cheaper_model/day15.ipynb) |
| Does cutting off the old part of a long conversation save money? | No. Fewer right answers, at 1.5 to 2.1 times the cost. | [15](days/15_a_smaller_cheaper_model/day15.ipynb) |
| Can a model trained for research also take orders? | It forgot how: 225 instead of 351 of 360 customers served. | [19](days/19_a_bad_day_at_the_provider/day19.ipynb) |

## Questions

**Is my Python good enough?** If you can read a loop, a function, a list and a dictionary, yes. Everything beyond that is explained on the day it first appears, and collected in the [Python notes](docs/python.md).

**How long does it take?** About an hour a day, 20 days. Nobody checks.

**Do I need a graphics card?** Not for the days. Only the [experiments](notebooks/README.md) need one, and those you can read.

**Do I need an OpenAI or Anthropic key?** No. Most days use recorded answers of real models or a small stand-in. On day 3 a real model runs on your own processor.

**Which framework does it teach?** You first write an agent without any. The product itself uses [LangGraph](https://github.com/langchain-ai/langgraph), and you will be able to say why.

**Will this get me the job?** Nobody can promise that. But you will have [twenty cases to talk about](docs/stories.md), and you will know every number in them. Do say that they come from a simulation.

## What is where

| Folder | |
|---|---|
| [`days/`](days) | the 20 days: a notebook in two languages, a web page, and a page with the data up close. Small [samples of the data](days/data/README.md) |
| [`docs/`](docs) | [how it works](docs/how-it-works.md) · [cards](docs/must-know.md) · [interview questions](docs/stories.md) · [glossary](docs/glossary.md) · [Python notes](docs/python.md) · [how the models were chosen](docs/model-selection.md) · [what is done and what is not](docs/ROADMAP.md) |
| [`src/tradeassist/`](src/tradeassist) | the product: conversation flow, tools, broker, search, memory, guards, and the simulated customers |
| [`notebooks/`](notebooks/README.md) | the 23 large experiments, with their results |
| [`tests/`](tests) | more than 450 tests; `uv run pytest` takes about two minutes and needs no model |

Found a mistake, or a sentence that you had to read twice? [Tell us](CONTRIBUTING.md). Both count as bugs here.

## Licenses

The code is under the [MIT license](LICENSE). The data samples contain pieces of public data sets with licenses of their own, one of them for non-commercial use only: see [days/data](days/data/README.md#licenses). No record comes from a real customer, and nothing here is investment advice.

## Author

Xinglin Li ([GitHub](https://github.com/xinglin-li) · [LinkedIn](https://www.linkedin.com/in/xinglin-li) · [xinglin789@outlook.com](mailto:xinglin789@outlook.com)). Questions, ideas, or something to build together? Write to me.
