# How it works

[中文](how-it-works.zh-CN.md) · [Back to the tutorial](../README.md)

TradeAssist is an assistant inside the app of a broker. It takes orders, and it answers questions about companies from their official reports. This page shows the parts and where to find them. You do not need it for day 1.

## Taking an order

```mermaid
flowchart LR
    C([customer]) -->|"Buy 10 shares of NVDA"| A[model]
    A -->|asks for a tool| T[tools<br/>holdings, price, cash,<br/>write a draft]
    T -->|result| A
    A -->|answers a question| C
    T -->|there is a draft| W{{the program stops<br/>and waits}}
    W -->|customer confirms| E[code checks and buys]
    W -->|customer says no| R[code cancels]
    E --> C
    R --> C
```

One message, step by step:

1. **The server** knows who signed in, and checks that this person may use this account. The account goes to the tools. The model never sees that decision.
2. **The model** reads the conversation and the descriptions of its tools. It answers in words, or it writes the name of a tool and what to fill in.
3. **Code** runs the tool and puts the result into the conversation. The model reads it and goes on: it may ask for another tool.
4. As soon as a draft order exists, **the program stops** and saves its state. It may wait for seconds or for days, and the state can live in a file, so that even a crash does not lose it (day 17).
5. The customer confirms. **Code** checks the cash, the holdings and the upper limit for one order, buys, and writes the reply “Order O-0001: bought 10 NVDA at 130.00.” The model does not write it, because it was not there.

The whole flow is about a hundred lines: [`graph.py`](../src/tradeassist/graph.py). On [day 2](../days/02_write_the_loop_yourself/day02.ipynb) you write a smaller one yourself.

## Researching a company

```mermaid
flowchart LR
    Q([question and date]) --> M[model]
    M -->|which report?| S[search the filings]
    M -->|open it| P[read it, cut it into pieces]
    M -->|where does it say so?| F[find the passages]
    M -->|reported figure| X[look up the figure]
    M -->|calculate| K[calculator]
    S & P & F & X & K --> M
    M -->|submit| Z([answer with its source])
```

The same idea with other tools. Three things around the model matter as much as the model itself: a **limit** on the number of steps, an **error message that says what to do instead**, and **one reminder** if it forgets to hand in its answer. On [day 11](../days/11_read_the_failures_first/day11.ipynb) you see what they are worth. Reports published after the date of the question do not exist for the agent, so it cannot “predict” from next year's report.

## Who decides what

| Decision | Who | Why |
|---|---|---|
| what the customer means, which tool to use, how to say it | the model | there are a thousand ways to say it, and no rule covers them |
| which account | the server, from the sign-in | the customer's text could contain any account number |
| whether to buy | the customer | it is their money |
| whether the order is allowed | code | the limits must hold every time, not almost every time |
| the message “bought 10 NVDA” | code | only code knows what really happened |

This is the most important table of the project. **The model has no tool that buys.** So whatever anybody writes to it, it cannot.

## Where to find what

| Part | File | Day |
|---|---|---|
| the conversation flow | [`graph.py`](../src/tradeassist/graph.py), [`session.py`](../src/tradeassist/session.py) | 1, 2 |
| the tools, and the broker with its checks | [`tools.py`](../src/tradeassist/tools.py), [`broker.py`](../src/tradeassist/broker.py) | 1, 2, 17 |
| the recording of every step | [`tracing.py`](../src/tradeassist/tracing.py) | 1 ([experiment 01](../notebooks/01_first_conversation.ipynb)) |
| simulated customers and their secret intentions | [`sim/`](../src/tradeassist/sim) | 5 |
| reading, cutting, searching, measuring | [`rag/`](../src/tradeassist/rag) | 6, 7, 9 |
| the research agent and its marks | [`research/`](../src/tradeassist/research) | 8, 11, 12 |
| checks on what goes in and out | [`guards.py`](../src/tradeassist/guards.py) | 16 |
| long-term memory with rules | [`memory.py`](../src/tradeassist/memory.py) | 10 |
| a second provider when the first one refuses | [`sim/gateway.py`](../src/tradeassist/sim/gateway.py) | 19 ([experiment 20](../notebooks/20_student_in_product.ipynb)) |
| teams of agents: with a plan, with a supervisor, split by code | [`research/team.py`](../src/tradeassist/research/team.py) | 20 |
| from the log to data one can learn from: read, clean, find doubles, choose | [`curate.py`](../src/tradeassist/curate.py) | 21, 22, 23 |
| playing an old question again with a new version, and marking it | [`replay.py`](../src/tradeassist/replay.py) | 22, 23 |
| the instructions and the tools of every version, with the reasons for each change | [`instructions.py`](../src/tradeassist/instructions.py), [`amounts.py`](../src/tradeassist/amounts.py) | 23 |
| rules that read what a customer asked for, and the check behind the model | [`words.py`](../src/tradeassist/words.py) | 22, 24, 25 |
| who gets the new version, whether it helps, and whether something has changed | [`release.py`](../src/tradeassist/release.py) | 25 |
| which model was made from what, and training that survives a lost machine | [`registry.py`](../src/tradeassist/registry.py), [`checkpoints.py`](../src/tradeassist/checkpoints.py) | [the experiments](../notebooks/README.md) |

## What this is not

An honest list, so that nobody is surprised:

- **There is no real broker.** Accounts and prices are invented; an order changes a number in memory.
- **The parts are not all plugged together.** The conversation flow above runs as described. The guards, the memory, the small models and the second provider are written and tested on their own, and the days show what each one does. They are not switched on in the chat.
- **The customers are simulated.** They say things that real customers say, but nobody has ever used this product. Numbers such as “97% of the customers were served” are about the simulation.
- **It is no investment advice**, and the research agent is wrong often enough that you should not use it for that.

What is finished and what is missing, item by item: [ROADMAP.md](ROADMAP.md).
