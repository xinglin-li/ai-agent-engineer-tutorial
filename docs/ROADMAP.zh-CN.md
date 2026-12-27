# 做完了什么，还没做什么

[English](ROADMAP.md) · [回到教程](../README.zh-CN.md)

一门教人老实测量的教程，对自己也得老实。“做完了”的意思是：代码在这里，有测试查着，也有某一天或某个实验演示它。

## 做完了

| 内容 | 在哪里看 |
|---|---|
| 会接单的助手：模型起草，客户确认，代码检查并买入 | [第 1 天](../days/01_one_conversation/day01.zh-CN.ipynb)、[它是怎么工作的](how-it-works.zh-CN.md) |
| 一套系统给两家公司用，每家好几个用户，还有一位顾问管着两位客户；谁都打不开别人的账户和对话 | [第 1 天](../days/01_one_conversation/day01.zh-CN.ipynb)、`tests/test_graph.py` |
| 确认两次只买一次；两下点击同时到，或者程序中途死掉，也一样 | [第 17 天](../days/17_the_process_dies/day17.zh-CN.ipynb) |
| 200 位模拟客户，各有各的真实打算，所以“真相”是已知的 | [第 5 天](../days/05_a_day_of_customers/day05.zh-CN.ipynb) |
| 在 84 份真财报里搜索，“谁能看哪份”的过滤放在搜索**里面** | [第 6、7 天](../days/06_is_the_answer_in_there/day06.zh-CN.ipynb) |
| 在 3,117 份财报上做研究的 agent，只用问题当天已经发布的资料 | [第 11 天](../days/11_read_the_failures_first/day11.zh-CN.ipynb)、[实验 06](../notebooks/06_research_baseline.ipynb) |
| 查出编造的数字，以及这种检查的极限 | [第 8 天](../days/08_did_it_make_that_up/day08.zh-CN.ipynb) |
| 长期记忆：只记客户说自己的话，说删就真的删掉 | [第 10 天](../days/10_a_memory_nobody_asked_for/day10.zh-CN.ipynb) |
| 防护：用 1,071 条自编的攻击试过，也试过“模型已经完全被骗”的情况 | [第 16 天](../days/16_instructions_in_a_filing/day16.zh-CN.ipynb) |
| 大模型评委：先考它自己，再让它去评别人 | [第 12、13 天](../days/12_be_the_judge/day12.zh-CN.ipynb) |
| 训练过的模型：会做研究的小模型、搜索模型、三个小帮手，每个都留着配方 | [大实验](../notebooks/README.zh-CN.md)、[模型说明](model-card-student.md) |
| 省钱的跑法：4 位存储、一台服务器干两份活、备用厂商 | [第 15 天](../days/15_a_smaller_cheaper_model/day15.zh-CN.ipynb)、[第 19 天](../days/19_a_bad_day_at_the_provider/day19.zh-CN.ipynb) |
| agent 团队和单个 agent 考同一张卷子：先拆活的、有主管的，还有由代码派活的 | [第 20 天](../days/20_one_agent_or_several/day20.zh-CN.ipynb)、[实验 23](../notebooks/23_one_agent_or_several.ipynb) |
| 飞轮转一圈：读一周的日志，做成考题，分别从提示词、工具、模型三处去修，再上线盯两个星期 | [第 21 到 25 天](../days/21_sixty_out_of_five_thousand/day21.zh-CN.ipynb) |

## 还没做

想自己动手做点东西的话，这些是不错的起点。每一条都写了怎样才算做成。

| 缺什么 | 怎样算做成 |
|---|---|
| 防护和记忆还没有接进聊天 | 两样都打开以后，交易日（实验 02）的结果和原来一样 |
| 每家公司的用量上限：一家一口气发 100 个请求，别人都得等 | 另一家的等待时间和平时一样 |
| 大额订单要人工批准，可那个人一小时只看得了 20 张 | 门槛由“出错的代价”和“看得过来多少”算出来，其余的随机抽查 |
| 特别长的对话，现在是整段留着 | 在固定的位置做一次总结，花得更少，办成事的客户一样多 |
| “忘掉它”还管不到运行记录和训练数据 | 到处搜那个值，哪儿都搜不到 |
| 每家公司各自的价目和账单 | 所有公司加起来，等于厂商的账单 |
| 用真人的问题，代替编出来的客户 | |

发现错误，或者有哪里没看懂？请[提一个 issue](https://github.com/xinglin-li/ai-agent-engineer-tutorial/issues)。你没看懂的地方，别人多半也没看懂。
