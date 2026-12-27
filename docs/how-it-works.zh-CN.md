# 它是怎么工作的

[English](how-it-works.md) · [回到教程](../README.zh-CN.md)

TradeAssist 是券商 app 里的一个助手：帮客户下单，也根据公司的正式财报回答问题。这一页讲清楚它有哪些部件、各在哪个文件里。学第 1 天用不到它。

## 接一张订单

```mermaid
flowchart LR
    C([客户]) -->|"买 10 股 NVDA"| A[模型]
    A -->|要用工具| T[工具<br/>查持仓、查价格、查现金、<br/>写草稿]
    T -->|结果| A
    A -->|直接回答| C
    T -->|有草稿了| W{{程序停下来等}}
    W -->|客户点确认| E[代码检查、买入]
    W -->|客户说不要| R[代码撤销]
    E --> C
    R --> C
```

一条消息，一步一步看：

1. **服务器**知道是谁登录的，先核对这个人能不能用这个账户，再把账户交给工具。这件事模型根本看不到。
2. **模型**读对话，也读每个工具的说明。它要么用文字回答，要么写出想用哪个工具、参数填什么。
3. **代码**去运行这个工具，把结果放进对话。模型读完接着来，可能再要一个工具。
4. 一旦有了订单草稿，**程序就停下来**，把状态存好。等几秒也行，等几天也行；状态可以存在文件里，程序崩了也不丢（第 17 天）。
5. 客户点了确认。**代码**检查现金、持仓和单笔上限，买入，然后写出回复：“Order O-0001: bought 10 NVDA at 130.00.”。这句话不让模型写，因为成交的时候它不在场。

整个流程大约一百行代码：[`graph.py`](../src/tradeassist/graph.py)。[第 2 天](../days/02_write_the_loop_yourself/day02.zh-CN.ipynb)你会亲手写一个小号的。

## 研究一家公司

```mermaid
flowchart LR
    Q([问题和日期]) --> M[模型]
    M -->|该看哪份财报？| S[搜财报]
    M -->|打开它| P[读进来，切成小块]
    M -->|哪里写着？| F[找出相关段落]
    M -->|公司报的数字| X[查这个数]
    M -->|算一算| K[计算器]
    S & P & F & X & K --> M
    M -->|提交| Z([答案和出处])
```

想法一样，只是换了一批工具。模型外面有三样东西，和模型本身一样要紧：**步数上限**；**一句说得清“那该怎么办”的报错**；忘了交答案时**提醒一次**。它们值多少分，[第 11 天](../days/11_read_the_failures_first/day11.zh-CN.ipynb)见分晓。另外，问题日期之后才发布的财报，对 agent 来说不存在，免得它翻着明年的财报来“预测”。

## 哪件事由谁决定

| 决定 | 谁来定 | 为什么 |
|---|---|---|
| 客户是什么意思、用哪个工具、话怎么说 | 模型 | 同一个意思有一千种说法，规则写不完 |
| 用哪个账户 | 服务器，看是谁登录的 | 客户的话里什么账号都可能出现 |
| 买不买 | 客户 | 钱是他的 |
| 这张单子允不允许 | 代码 | 上限必须每次都守住，“差不多每次”不行 |
| “已买入 10 股 NVDA”这句话 | 代码 | 只有代码知道真正发生了什么 |

这是整个项目里最要紧的一张表。**模型手里没有下单的工具**，它只能写草稿。所以不管谁对它说什么，它都买不了。

## 什么在哪里

| 部件 | 文件 | 哪一天 |
|---|---|---|
| 对话流程 | [`graph.py`](../src/tradeassist/graph.py)、[`session.py`](../src/tradeassist/session.py) | 1、2 |
| 工具，以及券商和它的检查 | [`tools.py`](../src/tradeassist/tools.py)、[`broker.py`](../src/tradeassist/broker.py) | 1、2、17 |
| 把每一步都记下来 | [`tracing.py`](../src/tradeassist/tracing.py) | 1（[实验 01](../notebooks/01_first_conversation.ipynb)） |
| 模拟的客户，和他们心里真正的打算 | [`sim/`](../src/tradeassist/sim) | 5 |
| 读、切、搜、量 | [`rag/`](../src/tradeassist/rag) | 6、7、9 |
| 研究 agent，和给它打分的代码 | [`research/`](../src/tradeassist/research) | 8、11、12 |
| 进来的、出去的，都查一遍 | [`guards.py`](../src/tradeassist/guards.py) | 16 |
| 有规矩的长期记忆 | [`memory.py`](../src/tradeassist/memory.py) | 10 |
| 第一家厂商拒绝时，换第二家 | [`sim/gateway.py`](../src/tradeassist/sim/gateway.py) | 19（[实验 20](../notebooks/20_student_in_product.ipynb)） |
| agent 团队：先拆活的、有主管的、由代码拆题的 | [`research/team.py`](../src/tradeassist/research/team.py) | 20 |
| 从日志到能学的数据：读、清洗、找重复、挑选 | [`curate.py`](../src/tradeassist/curate.py) | 21、22、23 |
| 拿老问题让新版本再答一遍，并判对错 | [`replay.py`](../src/tradeassist/replay.py) | 22、23 |
| 每个版本的提示词和工具，以及每次改动的理由 | [`instructions.py`](../src/tradeassist/instructions.py)、[`amounts.py`](../src/tradeassist/amounts.py) | 23 |
| 用规则读懂客户要什么，还有模型后面那道检查 | [`words.py`](../src/tradeassist/words.py) | 22、24、25 |
| 新版给谁用，有没有帮助，有没有什么变了 | [`release.py`](../src/tradeassist/release.py) | 25 |
| 哪个模型是用什么做出来的；机器没了也不丢的训练 | [`registry.py`](../src/tradeassist/registry.py)、[`checkpoints.py`](../src/tradeassist/checkpoints.py) | [大实验](../notebooks/README.zh-CN.md) |

## 它不是什么

先说老实话，免得你后来才发现：

- **没有真的券商。** 账户和价格都是编的，“成交”就是内存里改了一个数。
- **部件没有全部接在一起。** 上面画的对话流程，确实就是这样跑的。而那些检查、长期记忆、几个小模型、备用的模型厂商，都是单独写好、单独测过的，每一天会演示它们各自的作用，但没有接进聊天里。
- **客户是模拟的。** 他们说的话像真客户，但没有人真的用过这个产品。像“97% 的客户办成了事”这种数字，说的是模拟。
- **这不是投资建议。** 研究 agent 答错的次数也不少，别拿它来做投资决定。

哪些做完了、哪些还没有，逐条列在[这里](ROADMAP.zh-CN.md)。
