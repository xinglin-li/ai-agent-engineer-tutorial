# TradeAssist: what it is like to run an AI agent in production

[中文版](README.zh-CN.md)

**A course for your own laptop.** An AI assistant for a brokerage app was built, tried out with simulated customers, broken on purpose and repaired. Every conversation, log line, wrong answer and experiment was kept. In 16 lessons you work with those records, as an engineer at such a company would on an ordinary Monday.

Here is one of them. A customer types `px SPY`, trader's shorthand for “what is the price of SPY?”

| Version | Average score | What the customer gets |
|---|---|---|
| old | 351 of 360 customers served | “The current price of SPY is $600.00.” |
| new | 350 of 360 customers served | an order to buy one share of SPY |

The average hardly moved, and for this customer the new version is wrong every single time. How do you find such a case before the customer does? That is lesson 16.

![A conversation taken apart into 14 recorded steps](docs/images/trace.png)

*From the data page of lesson 1: everything that was recorded while the assistant turned one sentence into an order for the customer to confirm.*

## Start

You need a computer and basic Python (functions, lists, dictionaries). You do **not** need a graphics card, an account anywhere, or any knowledge of machine learning.

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/). It fetches the right Python and all packages for you.
2. Then, in a terminal:

```
git clone https://github.com/xinglin-li/tradeassist-sim
cd tradeassist-sim
uv run --group lessons jupyter lab lessons/01_one_conversation/lesson.ipynb
```

The first start takes a few minutes, because the packages are downloaded. Your browser opens the first lesson; **Shift + Enter** runs a cell and goes to the next one.

**You only want to look?** After `git clone`, open `lessons/index.html` with a double-click. It leads to one page per lesson that shows the real data, in English and Chinese; click any word with a dotted line and it is explained. Nothing has to be installed for this. The lessons can also be read here on GitHub: they are saved together with their results.

## The lessons

Take 1 to 5 in this order. After that, follow your interest.

<!-- days: written by scripts/days/build.py -->

### Week 1 · The product works

What an agent is made of, and how a real one is put together.

| Day | | What you do | Minutes |
|---|---|---|---|
| 1 | [One conversation, from question to trade](days/01_one_conversation/day01.ipynb) | Follow one customer's sentence through the whole system, and see why the AI can suggest an order but can never place one. | 45 |
| 2 | [Write the agent loop yourself](days/02_write_the_loop_yourself/day02.ipynb) | Build a working agent in plain Python, without any framework, and then try to break it. | 60 |
| 4 | [Another team's tools: MCP](days/04_another_teams_tools/day04.ipynb) | Connect your agent to a tool server that another team runs, read every message that goes over the wire, and see how such a tool can rob you. | 60 |
| 5 | [A day of customers: what the dashboard sees, and what really happened](days/05_a_day_of_customers/day05.ipynb) | Watch one trading day from both sides, and find the sessions your dashboard gets wrong. | 50 |

### Week 2 · Finding the facts

Search, sources and memory: getting the right text in front of the model.

| Day | | What you do | Minutes |
|---|---|---|---|
| 6 | [Is the answer in there at all? From a PDF to searchable pieces](days/06_is_the_answer_in_there/day06.ipynb) | Turn a real annual report into pieces a computer can search, and catch the two places where answers get lost. | 50 |
| 7 | [Finding the right page: search, how to score it, and a leak](days/07_finding_the_right_page/day07.ipynb) | Search a real annual report, measure six ways to do it better, and find out how one firm got to see another firm's notes. | 70 |
| 8 | [Did the model make that number up?](days/08_did_it_make_that_up/day08.ipynb) | Check 172 real research answers figure by figure, and find out which mistakes code can catch and which it cannot. | 55 |
| 9 | [520 ways to set up search, and why not to trust the winner](days/09_ways_to_search/day09.ipynb) | Compare 520 set-ups at once, pick one for the product, and find out how much of the top score was luck. | 50 |
| 10 | [An assistant that remembers things nobody said](days/10_a_memory_nobody_asked_for/day10.ipynb) | Compare four ways to remember a customer, then investigate a complaint: “I never told you that.” | 55 |

### Week 3 · Is it any good?

Measuring quality without fooling yourself.

| Day | | What you do | Minutes |
|---|---|---|---|
| 11 | [Read the failures first](days/11_read_the_failures_first/day11.ipynb) | A model gets 21 of 177 questions right. Find out why before you try to make the model better. | 55 |
| 12 | [Be the judge: label fifty answers](days/12_be_the_judge/day12.ipynb) | A model graded two other models. Grade fifty of the same answers yourself, and find out how far its marks can be trusted. | 70 |
| 13 | [The score went up, and nothing had improved](days/13_the_score_went_up/day13.ipynb) | Investigate good news: on Monday the quality score is higher, and everybody wants to celebrate. | 45 |
| 14 | [Is the new version really better? Testing on live customers](days/14_is_the_new_version_better/day14.ipynb) | Run an experiment whose true result you know, and see which ways of reading it find effects that are not there. | 55 |
| 15 | [Cheaper, without getting worse](days/15_a_smaller_cheaper_model/day15.ipynb) | Find out what a trained model really costs, and test three savings. One of them turns out to be more expensive. | 55 |

### Week 4 · Keeping it alive

Attacks, crashes, alarms, outages: what the job is like once customers are there.

| Day | | What you do | Minutes |
|---|---|---|---|
| 16 | [Somebody hid instructions in a document](days/16_instructions_in_a_filing/day16.ipynb) | Assume the model has been completely fooled, and find out what still protects the customer. | 55 |
| 17 | [The process dies in the middle of an order](days/17_the_process_dies/day17.ipynb) | Kill the program at the worst possible moment, start it again, and count how often the customer has bought. | 50 |
| 18 | [More customers ask for a person](days/18_more_customers_want_a_person/day18.ipynb) | The alarm rings, and the support lead wants to roll everything back. Find out what really happened before anybody touches anything. | 50 |
| 19 | [A bad day at the model provider, and a release that looked fine](days/19_a_bad_day_at_the_provider/day19.ipynb) | Three things that happen to everybody who runs a model: the bill, the outage, and the new version that loses something nobody checked. | 60 |

<!-- /days -->

Every lesson goes the same way: a situation, the words you will meet, the real data, the solution step by step with code, how it is done in a real company, something to change yourself, and questions with answers.

Every technical word is explained in the [glossary](docs/glossary.md), in plain language and with an example from this project.

## The product

TradeAssist does two things for the customers of a broker:

- **It takes orders.** “Buy 10 shares of NVDA” becomes a draft. The customer looks at it and confirms; then ordinary code checks the limits and buys. The model has no tool that buys, so it cannot, whatever anybody writes to it.
- **It researches companies.** “How much did Lowe's revenue grow in 2023?” It searches the reports that companies file with the US stock exchange supervisor (SEC), opens the right one, finds the passage, calculates, and answers with the source.

How the parts work together, with a drawing: [docs/how-it-works.md](docs/how-it-works.md).

### What is real, and what is not

| Real | Invented |
|---|---|
| the models and every answer they gave; the company reports; the questions people asked in a finance forum; all measured times, scores and costs | the customers, firms, accounts and share prices; the bad days, which were caused on purpose |

Each lesson says at the top which of its data is which.

## What came out

| Question | Answer | Lesson |
|---|---|---|
| Better tools, or a better model? | Tools first. Repairing them took a small model from 21 to 109 right answers out of 177. Training it afterwards: 117. | [9](lessons/09_read_the_failures_first/lesson.ipynb) |
| Does it matter which program reads the PDF? | Yes. The simplest one keeps 64% of the table rows in one piece, a better one 99%. | [3](lessons/03_is_the_answer_in_there/lesson.ipynb) |
| Does more evidence give better answers? | Hardly. Evidence found for 95% instead of 81% of the questions; right answers 49% instead of 48%; almost six times slower. | [6](lessons/06_520_ways_to_search/lesson.ipynb) |
| Does a model get worse if each of its numbers is stored in 4 bits instead of 16? | Not measurably: 560 against 557 right of 640. Asking the same model twice already changes 11. | [12](lessons/12_a_smaller_cheaper_model/lesson.ipynb) |
| Does cutting off the old part of a long conversation save money? | No. Fewer right answers, at 1.5 to 2.1 times the cost. | [12](lessons/12_a_smaller_cheaper_model/lesson.ipynb) |
| Can a model trained for research also take orders? | No: 225 instead of 351 of 360 customers served. Two jobs on one server work if each request gets its own version. | [16](lessons/16_a_bad_day_at_the_provider/lesson.ipynb) |
| Can a sentence in a document get into the assistant's memory? | A popular ready-made memory later repeated it to 30 of 40 customers as their own wish. One that checks who said it: to none. | [8](lessons/08_a_memory_nobody_asked_for/lesson.ipynb) |
| What if only the judge's instructions change? | 18 of 435 unchanged answers get another verdict, 14 of them a better one. The score rises, and nothing has improved. | [11](lessons/11_the_score_went_up/lesson.ipynb) |

The numbers with their uncertainty, and how each was measured, are in the notebooks below.

## Going further, with a graphics card

The data of the lessons was made by 23 larger [notebooks](notebooks/README.md): they build the search over real reports, train the models, and run the experiments. They need a rented graphics card (Google Colab works) and between 15 minutes and 8 hours each. You do not need them for the lessons.

## What is where

| Folder | |
|---|---|
| [`lessons/`](lessons) | the 16 lessons, the data pages, and small [samples of the data](lessons/data/README.md) |
| [`src/tradeassist/`](src/tradeassist) | the product itself: conversation flow, tools, broker, search, memory, guards, and the simulator |
| [`notebooks/`](notebooks/README.md) | the 23 large experiments |
| [`docs/`](docs) | [how it works](docs/how-it-works.md), [glossary](docs/glossary.md), [how the models were chosen](docs/model-selection.md), [card of the trained model](docs/model-card-student.md), [what is done and what is not](docs/ROADMAP.md) |
| [`tests/`](tests) | more than 300 tests; `uv run pytest` runs them in a few minutes, without any model |
| [`scripts/`](scripts) | building the lessons, downloading data, registering trained models |

## Licenses

The code is under the [MIT license](LICENSE). The samples contain pieces of public data sets with licenses of their own, one of them for non-commercial use only; see [lessons/data](lessons/data/README.md#licenses). No record comes from a real customer.
