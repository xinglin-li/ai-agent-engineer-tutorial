<h1 align="center">当 AI Agent 工程师的第一个月</h1>

<p align="center"><b>一门模拟上班的教程。</b>20 个工作日，真实的数据，真实的代码，真实的模型。</p>

<p align="center">
<a href="https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/index.html?lang=zh"><img src="docs/images/open.zh-CN.svg" height="62" alt="打开网页版"></a>
</p>

<p align="center">免费，浏览器里就能看，手机也行。不用装东西，不用注册。&nbsp;·&nbsp;<a href="README.md">English</a></p>

<p align="center">
<a href="https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/17_the_process_dies/index.html?lang=zh"><img src="docs/images/day.zh-CN.gif" alt="第 17 天：客户的单子成交了两次。你找到错在哪，改好它，故意把程序杀掉，看留下的数据，讲给团队听，把要点留在卡片上。"></a>
</p>

<p align="center"><i>半分钟看完<a href="https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/17_the_process_dies/index.html?lang=zh">第 17 天</a>。画面里的内容全部来自网页版。</i></p>

你刚加入 TradeAssist 团队，产品是券商 app 里的一个 AI 助手。每一天都从同事发来的消息开始：有客户的单子成交了两次；质量分过了个周末突然涨了；供应商来推销，优惠周五截止。你去看真实的数据，写一点代码，审一审同事的 PR，然后告诉团队你发现了什么。

会基础的 Python，有台笔记本就行。不需要显卡，不用注册账号，不用 API key，也不用懂机器学习。

一路上会碰到：agent 循环、工具调用、LangGraph、MCP、RAG、长期记忆、评估和 LLM 评委、A/B 实验、LoRA 和 4 位模型、提示词注入和护栏、崩溃恢复、多 agent 团队。每一样，都在你用得着它的那天才登场。

**20 个工作日 · 90 多张必背卡片 · 120 个名词的大白话解释 · 23 个大实验，结果全在**

[![tests](https://github.com/xinglin-li/ai-agent-engineer-tutorial/actions/workflows/tests.yml/badge.svg)](https://github.com/xinglin-li/ai-agent-engineer-tutorial/actions/workflows/tests.yml) [![code: MIT](https://img.shields.io/badge/code-MIT-2f7bd0)](LICENSE) ![no graphics card needed](https://img.shields.io/badge/graphics_card-not_needed-2e8b57) ![English and Chinese](https://img.shields.io/badge/English-%E4%B8%AD%E6%96%87-5b6675)

## 先尝一口

客户打了 `px SPY`。这是交易员的简写，意思是“SPY 现在什么价？”

| 版本 | 办成事的客户 | 这位客户得到什么 |
|---|---|---|
| 旧版 | 360 位里 351 位 | “The current price of SPY is $600.00.”（报了价格） |
| 新版 | 360 位里 350 位 | 一张买 1 股 SPY 的单子 |

平均分几乎没动，新版眼看就要上线。可对这位客户来说，它次次都错。怎样才能抢在客户找上门之前，自己先发现？这是[第 19 天](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/19_a_bad_day_at_the_provider/index.html?lang=zh)的事。

## 网页版里有什么

| | |
|---|---|
| **[20 天](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/index.html?lang=zh)** | 同事发来的消息、带着结果的代码、等你审的 PR、站会上要说的话。点一下带虚线的词就有解释。 |
| **[每一天的真实数据](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/01_one_conversation/data.html?lang=zh)** | 把当天的数据摊开来给你看：一次对话在日志里长什么样，一页年报被五个程序读成了什么，一个错误答案的每一步。每天都有这么一页。 |
| **[必背卡片](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/cards.html?lang=zh)** | 93 件张口就该说得出来的事，一张张翻。 |
| **[面试问题](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/stories.html?lang=zh)** | 每天一个，配上能回答它的故事。 |
| **[大实验](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/experiments.html?lang=zh)** | 23 个，用租来的显卡跑的，打印出来的结果全在。 |

[![首页：三条同事的消息、一天怎么过、第一周的日程](docs/images/home.zh-CN.png)](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/index.html?lang=zh)

## 在自己电脑上跑

装好 [uv](https://docs.astral.sh/uv/getting-started/installation/)，它会替你下载合适的 Python 和所有的包。然后：

```
git clone https://github.com/xinglin-li/ai-agent-engineer-tutorial
cd ai-agent-engineer-tutorial
uv run --group days jupyter lab days/01_one_conversation/day01.zh-CN.ipynb
```

第一次启动要等几分钟。浏览器会打开第 1 天，按 **Shift + Enter** 运行一格，跳到下一格。每一天也有链接，可以直接在 Google Colab 里打开，那就连装都不用装了。

notebook 都是带着运行结果存的，在 GitHub 上直接打开也能读。网页版也在这些文件里：想离线看，双击 `days/index.html`。

**在国内下载慢？** 先让 uv 走清华的镜像，再运行上面的命令：

```
# Windows PowerShell
$env:UV_DEFAULT_INDEX = "https://pypi.tuna.tsinghua.edu.cn/simple"
# macOS、Linux
export UV_DEFAULT_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple
```

`uv.lock` 会跟着变，不用管。第 3 天要从 Hugging Face 下载模型，连不上的话，用同样的办法先设好 `HF_ENDPOINT=https://hf-mirror.com`，这是一个社区维护的镜像。

## 这一个月

第一周按顺序来，后面的挑感兴趣的学。

<!-- days: written by scripts/days/build.py -->

### 第 1 周 · 产品跑起来

agent 是什么做的，一个真的产品怎么搭起来。

| 天 | | 做什么 | 打开看看 |
|---|---|---|---|
| 1 | [一次对话：从一句话到一张单](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/01_one_conversation/index.html?lang=zh)<br><sub>LangGraph · tool calling · human in the loop</sub> | 跟着客户的一句话走完整个系统，看清楚为什么 AI 能起草订单，却永远下不了单。 | [真实数据](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/01_one_conversation/data.html?lang=zh)<br>[notebook](days/01_one_conversation/day01.zh-CN.ipynb)<br><sub>45&nbsp;分钟</sub> |
| 2 | [自己手写一个 agent](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/02_write_the_loop_yourself/index.html?lang=zh)<br><sub>agent loop · JSON Schema · step limits</sub> | 不用任何框架，用普通的 Python 写出一个能用的 agent，再想办法把它弄坏。 | [真实数据](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/02_write_the_loop_yourself/data.html?lang=zh)<br>[notebook](days/02_write_the_loop_yourself/day02.zh-CN.ipynb)<br><sub>60&nbsp;分钟</sub> |
| 3 | [在自己电脑上跑一个真模型](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/03_a_real_model/index.html?lang=zh)<br><sub>tokens · temperature · chat template · model choice</sub> | 加载一个小的开源模型，看它怎么一个字一个字地选，把它放进昨天写的循环里；再用一场考试决定，要不要换成更新的模型。 | [真实数据](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/03_a_real_model/data.html?lang=zh)<br>[notebook](days/03_a_real_model/day03.zh-CN.ipynb)<br><sub>70&nbsp;分钟</sub> |
| 4 | [接上别的团队的工具：MCP](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/04_another_teams_tools/index.html?lang=zh)<br><sub>MCP · JSON-RPC · tool poisoning</sub> | 把你的 agent 接上另一个团队的工具服务器，看清楚线上来回的每一条消息，再看看这种工具怎么把你偷光。 | [真实数据](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/04_another_teams_tools/data.html?lang=zh)<br>[notebook](days/04_another_teams_tools/day04.zh-CN.ipynb)<br><sub>60&nbsp;分钟</sub> |
| 5 | [一天的客户：看板看到的，和真正发生的](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/05_a_day_of_customers/index.html?lang=zh)<br><sub>simulated users · success metrics</sub> | 从两边看同一个交易日，把看板数错的那些会话找出来。 | [真实数据](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/05_a_day_of_customers/data.html?lang=zh)<br>[notebook](days/05_a_day_of_customers/day05.zh-CN.ipynb)<br><sub>50&nbsp;分钟</sub> |

### 第 2 周 · 找对资料

搜索、出处、记忆：把对的内容放到模型面前。

| 天 | | 做什么 | 打开看看 |
|---|---|---|---|
| 6 | [答案到底在不在里面？从 PDF 到能搜的小块](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/06_is_the_answer_in_there/index.html?lang=zh)<br><sub>RAG · PDF parsing · chunking</sub> | 把一份真实的年报变成电脑能搜的小块，抓住答案最容易丢的两个地方。 | [真实数据](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/06_is_the_answer_in_there/data.html?lang=zh)<br>[notebook](days/06_is_the_answer_in_there/day06.zh-CN.ipynb)<br><sub>50&nbsp;分钟</sub> |
| 7 | [找到对的那一页：怎么搜、怎么打分，以及一次泄露](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/07_finding_the_right_page/index.html?lang=zh)<br><sub>BM25 · embeddings · reranking · nDCG</sub> | 在一份真实的年报里搜索，量一量六种改进办法，再查清楚一家公司为什么看到了另一家的内部笔记。 | [真实数据](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/07_finding_the_right_page/data.html?lang=zh)<br>[notebook](days/07_finding_the_right_page/day07.zh-CN.ipynb)<br><sub>70&nbsp;分钟</sub> |
| 8 | [这个数是模型编的吗？](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/08_did_it_make_that_up/index.html?lang=zh)<br><sub>hallucination · grounding · layered checks</sub> | 把 172 条真实的研究回答一个数一个数地查，弄清哪些错代码抓得到，哪些抓不到。 | [真实数据](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/08_did_it_make_that_up/data.html?lang=zh)<br>[notebook](days/08_did_it_make_that_up/day08.zh-CN.ipynb)<br><sub>55&nbsp;分钟</sub> |
| 9 | [520 种搜索配置，以及为什么别急着信冠军](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/09_ways_to_search/index.html?lang=zh)<br><sub>RAG tuning · Pareto front · winner's curse</sub> | 一次比 520 种配置，挑一种上线，再看看最高分里有多少是运气。 | [真实数据](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/09_ways_to_search/data.html?lang=zh)<br>[notebook](days/09_ways_to_search/day09.zh-CN.ipynb)<br><sub>50&nbsp;分钟</sub> |
| 10 | [助手记住了客户没说过的事](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/10_a_memory_nobody_asked_for/index.html?lang=zh)<br><sub>long-term memory · Mem0 · memory poisoning</sub> | 比较四种记住客户的办法，再查一个投诉：“这话我从来没说过。” | [真实数据](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/10_a_memory_nobody_asked_for/data.html?lang=zh)<br>[notebook](days/10_a_memory_nobody_asked_for/day10.zh-CN.ipynb)<br><sub>55&nbsp;分钟</sub> |

### 第 3 周 · 它到底行不行

量质量，又不骗自己。

| 天 | | 做什么 | 打开看看 |
|---|---|---|---|
| 11 | [先读失败，再想办法](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/11_read_the_failures_first/index.html?lang=zh)<br><sub>error analysis · harness · tool errors · answer keys</sub> | 一个模型 177 道题只对 21 道。先查清楚为什么，再去想怎么让模型变强。 | [真实数据](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/11_read_the_failures_first/data.html?lang=zh)<br>[notebook](days/11_read_the_failures_first/day11.zh-CN.ipynb)<br><sub>65&nbsp;分钟</sub> |
| 12 | [你来当裁判：亲手标 50 条](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/12_be_the_judge/index.html?lang=zh)<br><sub>LLM as a judge · labeling · kappa</sub> | 一个模型给另外两个模型打了分。你亲手判其中 50 条，看看它的分数能信几成。 | [真实数据](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/12_be_the_judge/data.html?lang=zh)<br>[notebook](days/12_be_the_judge/day12.zh-CN.ipynb)<br><sub>70&nbsp;分钟</sub> |
| 13 | [分数涨了，可什么都没变好](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/13_the_score_went_up/index.html?lang=zh)<br><sub>judge drift · regression set</sub> | 查一个好消息：周一早上质量分涨了，大家都想庆祝。 | [真实数据](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/13_the_score_went_up/data.html?lang=zh)<br>[notebook](days/13_the_score_went_up/day13.zh-CN.ipynb)<br><sub>45&nbsp;分钟</sub> |
| 14 | [新版真的更好吗？在真实客户身上做实验](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/14_is_the_new_version_better/index.html?lang=zh)<br><sub>A/B tests · CUPED · canary · fair queues</sub> | 做一个真实结果已知的实验，看看哪些读法会“发现”根本不存在的效果。 | [真实数据](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/14_is_the_new_version_better/data.html?lang=zh)<br>[notebook](days/14_is_the_new_version_better/day14.zh-CN.ipynb)<br><sub>55&nbsp;分钟</sub> |
| 15 | [更便宜，又不变差](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/15_a_smaller_cheaper_model/index.html?lang=zh)<br><sub>LoRA · quantization · prompt caching · GRPO</sub> | 弄清楚一个训练过的模型到底花多少钱，再检验三种省钱的办法。其中一种，反而更贵。 | [真实数据](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/15_a_smaller_cheaper_model/data.html?lang=zh)<br>[notebook](days/15_a_smaller_cheaper_model/day15.zh-CN.ipynb)<br><sub>55&nbsp;分钟</sub> |

### 第 4 周 · 线上别出事

攻击、崩溃、报警、停机：有了客户以后，这份工作是什么样。

| 天 | | 做什么 | 打开看看 |
|---|---|---|---|
| 16 | [有人在文件里藏了指令](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/16_instructions_in_a_filing/index.html?lang=zh)<br><sub>prompt injection · guardrails · least privilege</sub> | 假设模型已经被彻底骗了，看看还有什么能保护客户。 | [真实数据](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/16_instructions_in_a_filing/data.html?lang=zh)<br>[notebook](days/16_instructions_in_a_filing/day16.zh-CN.ipynb)<br><sub>55&nbsp;分钟</sub> |
| 17 | [下单下到一半，程序死了](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/17_the_process_dies/index.html?lang=zh)<br><sub>durable execution · idempotency · race conditions</sub> | 在最糟的时刻把程序弄死，再启动，数一数客户到底买了几次。 | [真实数据](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/17_the_process_dies/data.html?lang=zh)<br>[notebook](days/17_the_process_dies/day17.zh-CN.ipynb)<br><sub>50&nbsp;分钟</sub> |
| 18 | [转人工的客户变多了](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/18_more_customers_want_a_person/index.html?lang=zh)<br><sub>monitoring · incident analysis · rollback</sub> | 报警响了，客服主管要求全部回滚。在谁动手之前，先查清楚到底发生了什么。 | [真实数据](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/18_more_customers_want_a_person/data.html?lang=zh)<br>[notebook](days/18_more_customers_want_a_person/day18.zh-CN.ipynb)<br><sub>50&nbsp;分钟</sub> |
| 19 | [模型厂商出事的一天，和一次看着没问题的上线](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/19_a_bad_day_at_the_provider/index.html?lang=zh)<br><sub>cascades · rate limits · failover · release checks</sub> | 跑模型的人迟早会碰上的三件事：账单、故障，和一个丢了东西却没人发现的新版本。 | [真实数据](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/19_a_bad_day_at_the_provider/data.html?lang=zh)<br>[notebook](days/19_a_bad_day_at_the_provider/day19.zh-CN.ipynb)<br><sub>60&nbsp;分钟</sub> |
| 20 | 一个 agent，还是好几个？ | 正在写 | |

<!-- /days -->

### 每一天是这样过的

1. **收件箱。** 同事想要什么，用他们自己的话说。
2. **今天会遇到的词**，用大白话解释；还有你没见过的 Python 写法。
3. **真实的数据。** 一段对话、一份日志、一份年报、一个错误的答案。先看，再算。
4. **代码**，一小步一小步来，每一步下面就是结果。
5. **真公司里是什么样。** 不是教程的时候，有哪些不同。
6. **轮到你了。** 先改一处，再自己写一段。有个小检查会告诉你写对没有，参考答案折叠在下面。
7. **同事的一个 PR。** 同事想合进来一处改动。有的确实没问题，有的只是看着没问题。批准，还是要求修改？
8. **明天站会上怎么说。** 几句话说不清楚，就是还没弄懂。
9. **必背。** 每天三到六张卡片，[全部卡片](docs/must-know.zh-CN.md)在一页上。

## 二十个面试问题

学完这一个月，下面每个问题你都能拿亲眼见过的事来回答：什么坏了，你怎么发现的，改了什么，又怎么知道真的变好了。[每个故事可以这样讲](docs/stories.zh-CN.md)。

<!-- questions: written by scripts/days/build.py -->

- 怎么保证大模型不会自己闯祸，比如擅自下单？ [第 1 天](days/01_one_conversation/day01.zh-CN.ipynb)
- agent 到底是什么？不用框架，你写得出来吗？ [第 2 天](days/02_write_the_loop_yourself/day02.zh-CN.ipynb)
- 你怎么决定用哪个模型？ [第 3 天](days/03_a_real_model/day03.zh-CN.ipynb)
- MCP 是什么？接别人的工具，会出什么问题？ [第 4 天](days/04_another_teams_tools/day04.zh-CN.ipynb)
- 怎么衡量一个 agent 做得好不好？ [第 5 天](days/05_a_day_of_customers/day05.zh-CN.ipynb)
- RAG 的答案很差，你先查哪里？ [第 6 天](days/06_is_the_answer_in_there/day06.zh-CN.ipynb)
- RAG 的检索怎么改进？又怎么知道真的变好了？ [第 7 天](days/07_finding_the_right_page/day07.zh-CN.ipynb)
- 怎么抓住模型编出来的东西？ [第 8 天](days/08_did_it_make_that_up/day08.zh-CN.ipynb)
- 几百种配置里怎么挑，才不会自己骗自己？ [第 9 天](days/09_ways_to_search/day09.zh-CN.ipynb)
- 怎么给 agent 加长期记忆？ [第 10 天](days/10_a_memory_nobody_asked_for/day10.zh-CN.ipynb)
- 讲一次你把 agent 变好的经历。 [第 11 天](days/11_read_the_failures_first/day11.zh-CN.ipynb)
- 让一个模型给另一个模型打分，信得过吗？ [第 12 天](days/12_be_the_judge/day12.zh-CN.ipynb)
- 质量分一夜之间涨了，你怎么办？ [第 13 天](days/13_the_score_went_up/day13.zh-CN.ipynb)
- 新版本怎么在真实客户身上做实验？ [第 14 天](days/14_is_the_new_version_better/day14.zh-CN.ipynb)
- 怎么让模型训练和运行都更便宜？ [第 15 天](days/15_a_smaller_cheaper_model/day15.zh-CN.ipynb)
- 怎么保护 agent 不被提示注入骗到？ [第 16 天](days/16_instructions_in_a_filing/day16.zh-CN.ipynb)
- 怎么保证一张单绝不会成交两次？ [第 17 天](days/17_the_process_dies/day17.zh-CN.ipynb)
- 线上报警响了，你一步步怎么查？ [第 18 天](days/18_more_customers_want_a_person/day18.zh-CN.ipynb)
- 模型厂商出故障了，你怎么办？ [第 19 天](days/19_a_bad_day_at_the_provider/day19.zh-CN.ipynb)

<!-- /questions -->

## 哪些是真的，哪些是编的

| 真的 | 编的 |
|---|---|
| 模型，以及它们给出的每一个回答 | 客户、公司、账户，还有你的同事 |
| 公司财报，都是正式提交给美国证监会（SEC）的 | 股价 |
| 财经论坛上真人提的问题 | 那些倒霉的日子：是我们故意弄出来的 |
| 所有量出来的时间、分数、费用 | |

每一天的开头都写明，当天的数据哪些是真、哪些是编。结果都不是编的：它们来自 [23 个大实验](notebooks/README.zh-CN.md)，在租来的显卡上跑的。那些实验也都在这里，连打印出来的东西一起。

## 都发现了什么

这些你会自己发现。要是现在只有一分钟：

| 问题 | 答案 | 哪一天 |
|---|---|---|
| 该换工具，还是换模型？ | 先修工具。把报错写清楚、加一次提醒，同一个小模型 177 道题就从答对 21 道升到 109 道；之后再训练，117 道。 | [11](days/11_read_the_failures_first/day11.zh-CN.ipynb) |
| 更新、更大的模型，就更好吗？ | 对我们来说不是。同一家公司出的，更新更大的那个，我们 12 道考题只对 4 道，旧的对 11 道。把说明写得“更清楚”，旧的反而掉到 9 道。 | [3](days/03_a_real_model/day03.zh-CN.ipynb) |
| 用哪个程序读 PDF，有区别吗？ | 有。最简单的那个，只有 64% 的表格行保持完整；好一点的，99%。 | [6](days/06_is_the_answer_in_there/day06.zh-CN.ipynb) |
| 证据给得越多，答案就越好吗？ | 几乎没有。找到证据的题从 81% 升到 95%，时间要将近六倍，答对的只从 48% 升到 49%。 | [9](days/09_ways_to_search/day09.zh-CN.ipynb) |
| 文档里的一句话，会不会溜进助手的记忆？ | 会。一个流行的现成记忆库，回答 40 位客户里的 28 位时，把那句话说成了客户自己的愿望。会核对“这话是谁说的”的那一个，一次都没上当。 | [10](days/10_a_memory_nobody_asked_for/day10.zh-CN.ipynb) |
| 质量分涨了，产品变好了吗？ | 也许只是评委变了。给评委的说明缩短以后，435 个**一字未改**的答案里，有 14 个从不过关变成了过关。 | [13](days/13_the_score_went_up/day13.zh-CN.ipynb) |
| 两个版本给出同一个“错误”答案，错在谁？ | 多半错在考卷。我们自己出的 100 道题里有五道这样的：四道是答案键错了。 | [11](days/11_read_the_failures_first/day11.zh-CN.ipynb) |
| 模型的数字从 16 位存成 4 位，会变笨吗？ | 量不出来：640 道题，对 560 道和 557 道。同一个模型问两遍，本来就有 11 道不一样。 | [15](days/15_a_smaller_cheaper_model/day15.zh-CN.ipynb) |
| 把长对话的旧内容删掉，省钱吗？ | 不省。答对的变少，花费是 1.5 到 2.1 倍。 | [15](days/15_a_smaller_cheaper_model/day15.zh-CN.ipynb) |
| 为做研究训练过的模型，还会接单吗？ | 它忘了：360 位客户，办成事的从 351 位掉到 225 位。 | [19](days/19_a_bad_day_at_the_provider/day19.zh-CN.ipynb) |

## 你可能想问

**我的 Python 够用吗？** 看得懂循环、函数、列表、字典，就够了。超出这些的写法，第一次出现的那天会讲，也都收在 [Python 小抄](docs/python.zh-CN.md)里。

**要多久？** 一天一小时左右，20 天。没人催你。

**要显卡吗？** 这 20 天不用。只有那些[大实验](notebooks/README.zh-CN.md)要，而实验是可以只读不跑的。

**要 OpenAI 或 Anthropic 的 key 吗？** 不要。多数日子用的是真模型留下的回答，或者一个小替身。第 3 天，会有一个真模型在你自己的处理器上跑起来。

**教的是哪个框架？** 先不用框架，手写一个 agent。产品本身用的是 [LangGraph](https://github.com/langchain-ai/langgraph)，到时候你说得出为什么。

**学完能找到工作吗？** 这个谁也不敢保证。但你会有[二十个讲得清楚的案例](docs/stories.zh-CN.md)，里面每个数你都说得出来历。讲的时候别忘了说明：这是一个模拟项目。

## 什么在哪里

| 文件夹 | |
|---|---|
| [`days/`](days) | 20 天：每天一本 notebook（中英文各一）、一个网页，还有一页放大看数据。小份的[数据样本](days/data/README.md) |
| [`docs/`](docs) | [它是怎么工作的](docs/how-it-works.zh-CN.md) · [必背卡片](docs/must-know.zh-CN.md) · [面试问题](docs/stories.zh-CN.md) · [名词表](docs/glossary.zh-CN.md) · [Python 小抄](docs/python.zh-CN.md) · [模型是怎么选的](docs/model-selection.md) · [做完了什么，还没做什么](docs/ROADMAP.zh-CN.md) |
| [`src/tradeassist/`](src/tradeassist) | 产品本身：对话流程、工具、券商、搜索、记忆、防护，还有模拟的客户 |
| [`notebooks/`](notebooks/README.zh-CN.md) | 23 个大实验，带着结果 |
| [`tests/`](tests) | 四百五十多个测试；`uv run pytest` 两分钟左右跑完，不需要模型 |

发现错误，或者有哪句话要读两遍才懂？请[告诉我们](CONTRIBUTING.md)。在这里，这两种都算 bug。

## 许可

代码用 [MIT 许可](LICENSE)。数据样本里有几份公开数据集的片段，它们有各自的许可，其中一份只允许非商业用途：见 [days/data](days/data/README.md#licenses)。没有任何一条记录来自真实客户，这里的内容也都不是投资建议。

## 作者

Xinglin Li（[GitHub](https://github.com/xinglin-li) · [领英](https://www.linkedin.com/in/xinglin-li) · [xinglin789@outlook.com](mailto:xinglin789@outlook.com)）。有问题、想聊聊、想合作，都欢迎写信。
