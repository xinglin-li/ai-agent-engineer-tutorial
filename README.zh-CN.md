# TradeAssist：把一个 AI agent 真的跑在线上，是什么体验

[English](README.md)

**一门在自己电脑上就能学的课。** 我们给一个券商的 app 做了一个 AI 助手，让模拟的客户来用，故意弄坏，再修好。每一段对话、每一行日志、每一个错误的回答、每一次实验，都留着。16 课里，你就拿这些记录来干活，像这种公司里的工程师，在一个普通的周一早上那样。

先看其中一条。客户打了 `px SPY`，这是交易员的简写，意思是“SPY 现在什么价？”

| 版本 | 平均成绩 | 客户得到什么 |
|---|---|---|
| 旧版 | 360 位客户，办成 351 位 | “The current price of SPY is $600.00.”（报了价格） |
| 新版 | 360 位客户，办成 350 位 | 一张买 1 股 SPY 的单子 |

平均分几乎没动，可对这位客户来说，新版次次都错。怎么才能抢在客户前面发现它？这是第 16 课。

![一段对话，拆成 14 个被记下来的步骤](docs/images/trace.zh-CN.png)

*第 1 课的数据网页：助手把一句话变成一张待确认的单子，这中间系统记下的全部东西。*

## 开始

你需要一台电脑，和一点基础的 Python（函数、列表、字典）。**不需要**显卡，不需要注册任何账号，也不需要懂机器学习。

1. 装好 [uv](https://docs.astral.sh/uv/getting-started/installation/)。它会替你下载合适的 Python 和所有的包。
2. 打开终端：

```
git clone https://github.com/xinglin-li/tradeassist-sim
cd tradeassist-sim
uv run --group lessons jupyter lab lessons/01_one_conversation/lesson.zh-CN.ipynb
```

第一次启动要下载包，得等几分钟。浏览器会打开第一课，按 **Shift + Enter** 运行一格，跳到下一格。

**只想先看看？** `git clone` 以后，双击打开 `lessons/index.html`。每一课有一页，直接给你看真实的数据，中英文都有；带虚线的词，点一下就有解释。这样看不用装任何东西。也可以直接在 GitHub 上读每一课，运行结果都存在里面。

## 课程

第 1 到 5 课按顺序来，后面的挑感兴趣的学。

<!-- days: written by scripts/days/build.py -->

### 第 1 周 · 产品跑起来

agent 是什么做的，一个真的产品怎么搭起来。

| 天 | | 做什么 | 分钟 |
|---|---|---|---|
| 1 | [一次对话：从一句话到一张单](days/01_one_conversation/day01.zh-CN.ipynb) | 跟着客户的一句话走完整个系统，看清楚为什么 AI 能起草订单，却永远下不了单。 | 45 |
| 2 | [自己手写一个 agent](days/02_write_the_loop_yourself/day02.zh-CN.ipynb) | 不用任何框架，用普通的 Python 写出一个能用的 agent，再想办法把它弄坏。 | 60 |
| 4 | [接上别的团队的工具：MCP](days/04_another_teams_tools/day04.zh-CN.ipynb) | 把你的 agent 接上另一个团队的工具服务器，看清楚线上来回的每一条消息，再看看这种工具怎么把你偷光。 | 60 |
| 5 | [一天的客户：看板看到的，和真正发生的](days/05_a_day_of_customers/day05.zh-CN.ipynb) | 从两边看同一个交易日，把看板数错的那些会话找出来。 | 50 |

### 第 2 周 · 找对资料

搜索、出处、记忆：把对的内容放到模型面前。

| 天 | | 做什么 | 分钟 |
|---|---|---|---|
| 6 | [答案到底在不在里面？从 PDF 到能搜的小块](days/06_is_the_answer_in_there/day06.zh-CN.ipynb) | 把一份真实的年报变成电脑能搜的小块，抓住答案最容易丢的两个地方。 | 50 |
| 7 | [找到对的那一页：怎么搜、怎么打分，以及一次泄露](days/07_finding_the_right_page/day07.zh-CN.ipynb) | 在一份真实的年报里搜索，量一量六种改进办法，再查清楚一家公司为什么看到了另一家的内部笔记。 | 70 |
| 8 | [这个数是模型编的吗？](days/08_did_it_make_that_up/day08.zh-CN.ipynb) | 把 172 条真实的研究回答一个数一个数地查，弄清哪些错代码抓得到，哪些抓不到。 | 55 |
| 9 | [520 种搜索配置，以及为什么别急着信冠军](days/09_ways_to_search/day09.zh-CN.ipynb) | 一次比 520 种配置，挑一种上线，再看看最高分里有多少是运气。 | 50 |
| 10 | [助手记住了客户没说过的事](days/10_a_memory_nobody_asked_for/day10.zh-CN.ipynb) | 比较四种记住客户的办法，再查一个投诉：“这话我从来没说过。” | 55 |

### 第 3 周 · 它到底行不行

量质量，又不骗自己。

| 天 | | 做什么 | 分钟 |
|---|---|---|---|
| 11 | [先读失败，再想办法](days/11_read_the_failures_first/day11.zh-CN.ipynb) | 一个模型 177 道题只对 21 道。先查清楚为什么，再去想怎么让模型变强。 | 55 |
| 12 | [你来当裁判：亲手标 50 条](days/12_be_the_judge/day12.zh-CN.ipynb) | 一个模型给另外两个模型打了分。你亲手判其中 50 条，看看它的分数能信几成。 | 70 |
| 13 | [分数涨了，可什么都没变好](days/13_the_score_went_up/day13.zh-CN.ipynb) | 查一个好消息：周一早上质量分涨了，大家都想庆祝。 | 45 |
| 14 | [新版真的更好吗？在真实客户身上做实验](days/14_is_the_new_version_better/day14.zh-CN.ipynb) | 做一个真实结果已知的实验，看看哪些读法会“发现”根本不存在的效果。 | 55 |
| 15 | [更便宜，又不变差](days/15_a_smaller_cheaper_model/day15.zh-CN.ipynb) | 弄清楚一个训练过的模型到底花多少钱，再检验三种省钱的办法。其中一种，反而更贵。 | 55 |

### 第 4 周 · 线上别出事

攻击、崩溃、报警、停机：有了客户以后，这份工作是什么样。

| 天 | | 做什么 | 分钟 |
|---|---|---|---|
| 16 | [有人在文件里藏了指令](days/16_instructions_in_a_filing/day16.zh-CN.ipynb) | 假设模型已经被彻底骗了，看看还有什么能保护客户。 | 55 |
| 17 | [下单下到一半，进程死了](days/17_the_process_dies/day17.zh-CN.ipynb) | 在最糟的时刻把程序弄死，再启动，数一数客户到底买了几次。 | 50 |
| 18 | [转人工的客户变多了](days/18_more_customers_want_a_person/day18.zh-CN.ipynb) | 报警响了，客服主管要求全部回滚。在谁动手之前，先查清楚到底发生了什么。 | 50 |
| 19 | [模型厂商出事的一天，和一次看着没问题的上线](days/19_a_bad_day_at_the_provider/day19.zh-CN.ipynb) | 跑模型的人迟早会碰上的三件事：账单、故障，和一个丢了东西却没人发现的新版本。 | 60 |

<!-- /days -->

每一课都是同样的走法：先给一个场景，认识会碰到的词，看真实的数据，用代码一步步解决，再说真公司里怎么做，留一处让你自己改，最后是几道带答案的题。

所有的技术词都在[名词表](docs/glossary.zh-CN.md)里，用大白话解释，各配一个这个项目里的例子。

## 这个产品做什么

TradeAssist 替券商的客户做两件事：

- **接单。** “买 10 股 NVDA”会变成一张草稿。客户看过、点了确认，普通的代码才去检查限额，然后买入。模型没有“买”这个工具，所以不管谁对它说什么，它都买不了。
- **查公司。** “Lowe's 2023 年收入涨了多少？”它去搜上市公司交给美国证监会（SEC）的报告，打开对的那份，找到那一段，算出来，连出处一起回答。

各个部分怎么配合，有一张图：[docs/how-it-works.zh-CN.md](docs/how-it-works.zh-CN.md)。

### 哪些是真的，哪些是编的

| 真的 | 编的 |
|---|---|
| 模型，和它们给出的每一个回答；公司的报告；理财论坛上大家问的问题；所有量出来的时间、分数和花费 | 客户、公司、账户和股价；出事的那几天，是故意弄出来的 |

每一课开头都写着，这一课的数据哪些是真的，哪些是编的。

## 做出来的结果

| 问题 | 答案 | 哪一课 |
|---|---|---|
| 先改工具，还是先换更好的模型？ | 先改工具。修好工具，一个小模型 177 道题从答对 21 道变成 109 道；之后再训练，117 道。 | [9](lessons/09_read_the_failures_first/lesson.zh-CN.ipynb) |
| 用哪个程序读 PDF，有关系吗？ | 有。最简单的那个，表格里只有 64% 的行还是完整的；好一点的，99%。 | [3](lessons/03_is_the_answer_in_there/lesson.zh-CN.ipynb) |
| 找到的证据更多，回答就更对吗？ | 几乎没有。找到证据的题从 81% 升到 95%，答对的从 48% 到 49%，时间却慢了将近六倍。 | [6](lessons/06_520_ways_to_search/lesson.zh-CN.ipynb) |
| 模型里每个数从 16 位压到 4 位，会变笨吗？ | 量不出来：640 道题答对 560，原来是 557。同一个模型问两遍，自己就有 11 道不一样。 | [12](lessons/12_a_smaller_cheaper_model/lesson.zh-CN.ipynb) |
| 把长对话的旧内容砍掉，能省钱吗？ | 不能。答对的更少，花的钱反而是 1.5 到 2.1 倍。 | [12](lessons/12_a_smaller_cheaper_model/lesson.zh-CN.ipynb) |
| 训练来做研究的模型，能不能也接单？ | 不能：360 位客户只办成 225 位，原来是 351 位。一台服务器做两份工作可以，只要每个请求用自己的那个版本。 | [16](lessons/16_a_bad_day_at_the_provider/lesson.zh-CN.ipynb) |
| 文件里的一句话，能混进助手的记忆吗？ | 有个很流行的现成记忆系统，后来对 40 位客户里的 30 位，把它当成客户自己的愿望说了出来。会检查“这是谁说的”的那种，一位都没有。 | [8](lessons/08_a_memory_nobody_asked_for/lesson.zh-CN.ipynb) |
| 只改了评委的说明，会怎样？ | 435 个一字未改的回答，18 个换了结论，其中 14 个变好。分数涨了，其实什么都没变好。 | [11](lessons/11_the_score_went_up/lesson.zh-CN.ipynb) |

这些数的误差有多大、怎么量的，都在下面那些大 notebook 里。

## 有显卡的话，再往下走

这些课用的数据，是 23 本更大的 [notebook](notebooks/README.zh-CN.md) 做出来的：给真实的报告建搜索、训练模型、跑实验。它们要租一块显卡（Google Colab 就行），一本要 15 分钟到 8 小时。学课程用不着它们。

## 东西都在哪

| 文件夹 | |
|---|---|
| [`lessons/`](lessons) | 16 课、数据网页，和剪好的[小份数据](lessons/data/README.md) |
| [`src/tradeassist/`](src/tradeassist) | 产品本身：对话流程、工具、券商、搜索、记忆、护栏，还有模拟器 |
| [`notebooks/`](notebooks/README.zh-CN.md) | 23 个大实验 |
| [`docs/`](docs) | [它是怎么工作的](docs/how-it-works.zh-CN.md)、[名词表](docs/glossary.zh-CN.md)、[模型是怎么选的](docs/model-selection.md)、[训练出来的模型的说明卡](docs/model-card-student.md)、[做完了什么，没做什么](docs/ROADMAP.md)（后三份是英文） |
| [`tests/`](tests) | 三百多个测试；`uv run pytest` 几分钟跑完，不用任何模型 |
| [`scripts/`](scripts) | 生成课程、下载数据、给训练好的模型登记版本 |

## 许可

代码是 [MIT 许可](LICENSE)。样本里有几份公开数据集的片段，它们有自己的许可，其中一份不许商用，见 [lessons/data](lessons/data/README.md#licenses)。没有一条记录来自真实的客户。
