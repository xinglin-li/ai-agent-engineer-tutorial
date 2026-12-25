# 大实验

[English](README.md) · [网页版](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/experiments.html?lang=zh) · [教程首页](../README.zh-CN.md)

每一天用到的结果都不是编的，它们来自下面这些实验：真模型、真财报、租来的显卡。每个实验只问一个问题。结果都存在里面了，不用运行就能读。

**走完那 20 天，完全用不到这里。** 想知道某个数字是怎么来的，就来读一读；手边有显卡、又有一个晚上，就挑一个跑跑看。

## 产品和它的客户

| | 问题 | 结果 | 我们跑的 | 哪一天用到 |
|---|---|---|---|---|
| [01 · 第一次对话](01_first_conversation.ipynb) | 从一句话到一笔成交，整条链路通不通？ | 通。每一轮 2 到 3 秒，几乎全花在模型上。客户只有 50 股，模型却真的起草了一张卖 60 股的订单，是普通代码写的检查把它拦下的。 | L4, 10 分钟 | [第 1 天](../days/01_one_conversation/day01.zh-CN.ipynb) |
| [02 · 一天的客流](02_a_day_of_traffic.ipynb) | 看板只看得见点击。它有多少次把真相看错了？ | 120 位客户，97% 办成了事，看板却说只有 91%：凡是自己改了主意、取消订单的，全被算成了失败。 | L4, 15 分钟 | [第 5 天](../days/05_a_day_of_customers/day05.zh-CN.ipynb) |

## 搜索

| | 问题 | 结果 | 我们跑的 | 哪一天用到 |
|---|---|---|---|---|
| [03 · 建知识库](03_knowledge_base.ipynb) | 84 份财报读进来、切成块以后，答案还在吗？还是完整的一块吗？ | 读的时候什么都没丢，坏在切上：每 1,500 个字符切一块，150 道题里只有 67% 的证据还是完整的；整页整页地切，全部完整。 | 不用显卡, 1 分钟 | [第 6 天](../days/06_is_the_answer_in_there/day06.zh-CN.ipynb) |
| [04 · 检索：到底什么方法找得到证据](04_retrieval.ipynb) | 按字面搜，按意思搜，两样都用，还是再加一次复查？ | 最管用的是先知道该看哪份财报：前五条里有正确那一页的题，从 30% 升到 60%。其次，按意思搜（60%）胜过按字面搜（37%）。 | L4, 50 分钟 | [第 7 天](../days/07_finding_the_right_page/day07.zh-CN.ipynb) |
| [05 · 向量索引：精确的、近似的、带筛选的](05_vector_indexes.ipynb) | 什么时候才需要专门的索引？代价是什么？ | 这个规模用不着：和全部 57,638 段文字逐一比较，也只要 7 毫秒。近似索引快 25 到 30 倍，结果有 96% 相同；可是碰上只拥有 1% 文档的客户，它找到的还不到一半。 | L4, 10 分钟 | [第 7 天](../days/07_finding_the_right_page/day07.zh-CN.ipynb) |
| [09 · 训练搜索用的模型](09_retrieval_finetune.ipynb) | 拿自己的文档训练搜索模型，值不值？ | 第一轮搜索值得：从 66% 升到 73%。训练出来的小复查模型比老师快九倍，在生成的题上表现极好，可是换成真实分析师提的问题，一点忙都没帮上。 | A100, 2 小时 | [第 7 天](../days/07_finding_the_right_page/day07.zh-CN.ipynb) |
| [12 · 从 PDF 里读表格](12_parsing_tables.ipynb) | 读一份财报，值得动用显卡吗？ | 免费的 pdfplumber 就能让 96% 的表格行保持完整，最简单的那个只有 64%。最好的模型 99%，时间要六倍；最慢的一页要 33 秒，也没更好。 | L4, 1 小时 53 分 | [第 6 天](../days/06_is_the_answer_in_there/day06.zh-CN.ipynb) |
| [16 · 找最好的配置，但别轻信冠军](16_rag_config_search.ipynb) | 520 种搭配哪种最好？它的领先有多少是运气？ | 冠军能为 95% 的题找到证据，起点只有 53%。可是另一种快将近六倍的配置，答对的几乎一样多：48% 对 49%。证据更多，答案并没有更好。 | L4, 3 小时 30 分 | [第 9 天](../days/09_ways_to_search/day09.zh-CN.ipynb) |

## 怎么量好坏

| | 问题 | 结果 | 我们跑的 | 哪一天用到 |
|---|---|---|---|---|
| [06 · 起点：小模型和大模型差多远](06_research_baseline.ipynb) | 训练之前，小模型离大模型有多远？ | 差得很远：100 道难题，9 对 48；100 道查财报数字的题，58 对 95。小模型的 305 次尝试里，有 260 次根本没交答案。 | A100 (小模型： L4), 约 4 小时 | [第 11 天](../days/11_read_the_failures_first/day11.zh-CN.ipynb) |
| [11 · 给评分的打分](11_judges.ipynb) | 那些负责打分的模型，自己靠得住吗？ | 628 个答案里，大模型评委有 90% 和核对过的标准答案一致。奖励模型在 84% 的配对里挑对了；可是当错的那个写得更长时，14 对里只挑对 8 对。 | A100, 14 分钟 | [第 12 天](../days/12_be_the_judge/day12.zh-CN.ipynb) |
| [14 · 修好评分标准](14_answer_keys.ipynb) | 自动评分说“错”。真的错了吗？ | 很多其实没错。它要求参考答案里每个加粗的数字都出现，连页码都算。换成像样的标准答案以后，大模型的得分从 43% 变成 60%；评分和认真读过的人（大模型评委）一致的比例，从 74% 升到 90%。 | A100, 21 分钟 | [第 11 天](../days/11_read_the_failures_first/day11.zh-CN.ipynb), [第 12 天](../days/12_be_the_judge/day12.zh-CN.ipynb) |
| [19 · 变的是评委，不是产品](19_judge_swap.ipynb) | 分数动了。是助手变了，还是评委变了？ | 同样 600 个答案，评了四遍：分别有 197、202、203、212 个过关。跳得最多的那一次，只是把评委的说明“精简”了一下。 | L4, 27 分钟 | [第 13 天](../days/13_the_score_went_up/day13.zh-CN.ipynb) |

## 训练

| | 问题 | 结果 | 我们跑的 | 哪一天用到 |
|---|---|---|---|---|
| [07 · 让大模型写训练数据](07_teacher_data.ipynb) | 没人写过训练数据，那从哪儿来？ | 让大模型做 1,512 道练习题，代码只留下答案正确的 1,052 份（实验 14 修好评分以后，是 1,111 份）。它还顺手写了 3,320 个搜索问题和 2,954 条客户留言。 | A100, 4 小时 17 分 | [第 15 天](../days/15_a_smaller_cheaper_model/day15.zh-CN.ipynb) |
| [08 · 三个各干一件事的小模型](08_classifiers.ipynb) | 分拣、核对、站岗，小而便宜的模型干得了吗？ | 分拣可以：98% 正确，关键词规则只有 74%。找编造的句子：快赶上最好的公开模型。站岗：换了说法的攻击能抓住 98%，可要是换一种从没见过的花样，只抓得住 54%。 | A100, 28 分钟 | [第 8 天](../days/08_did_it_make_that_up/day08.zh-CN.ipynb), [第 16 天](../days/16_instructions_in_a_filing/day16.zh-CN.ipynb) |
| [10 · 用好例子训练小模型](10_student_sft.ipynb) | 工具修好以后，训练还能加多少？ | 77 道难题，训练前对 26 道，训练后 37 道；100 道数字题，86 道和 94 道。用的 token 还不到原来的一半。不过，修工具带来的提升更大。 | A100, 1 小时 50 分 | [第 11 天](../days/11_read_the_failures_first/day11.zh-CN.ipynb), [第 15 天](../days/15_a_smaller_cheaper_model/day15.zh-CN.ipynb) |
| [13 · 让模型自己练](13_student_grpo.ipynb) | 同一道题试几遍、每遍都打分，它会变强吗？ | 也许：77 道难题从 37 道到 41 道，这可能只是碰巧。696 道练习题里，只有 109 道教得了它东西，其余的不是全对就是全错。 | A100, 4 小时 | [第 15 天](../days/15_a_smaller_cheaper_model/day15.zh-CN.ipynb) |
| [22 · 再训练一次，掺进产品自己的对话](22_student_mixed_data.ipynb) | 一个模型，能不能既会做研究，又会接单？ | 能。每五段训练对话里掺一段产品自己的，客户办成事的比例就从 62.5% 回到 97.2%，研究题只少对 2 个百分点。 | L4, 7 小时 50 分 | [第 19 天](../days/19_a_bad_day_at_the_provider/day19.zh-CN.ipynb) |

## 上线运行

| | 问题 | 结果 | 我们跑的 | 哪一天用到 |
|---|---|---|---|---|
| [15 · 两次用上 4 位](15_student_quantized.ipynb) | 模型的数字存得粗一点，会变笨吗？ | 量不出来：640 道题，16 位对 557 道，8 位 552 道，4 位 560 道；而同一个模型问两遍，本来就有 11 道不一样。显存从 7.9 GB 降到 3.0 GB。 | L4, 10 小时 40 分 | [第 15 天](../days/15_a_smaller_cheaper_model/day15.zh-CN.ipynb) |
| [17 · 长期记忆](17_memory.ipynb) | 记下了什么，改了什么，真正忘掉了什么？ | 客户说了“请忘掉”，两个流行的记忆库里，40 位客户分别还有 38 位和 40 位的信息查得到。我们自己的先核对是谁说的再写，一位都没有。不过它就是照着这些陷阱写的，分数要打折看。 | L4, 1 小时 | [第 10 天](../days/10_a_memory_nobody_asked_for/day10.zh-CN.ipynb) |
| [18 · 删掉旧的工具结果](18_trimmed_context.ipynb) | 对话一长就贵。把旧的部分删掉，省钱吗？ | 不省。最便宜的删法也要 1.5 倍的钱，因为读过的内容没法再复用了。最省事的那种删法，连简单题都少对 11 个百分点。 | L4, 2 小时 | [第 15 天](../days/15_a_smaller_cheaper_model/day15.zh-CN.ipynb) |
| [20 · 训练过的模型去接单，外加两个倒霉日子](20_student_in_product.ipynb) | 模型做研究变强了。老本行还行吗？ | 不行了：办成事的客户从 97.5% 掉到 62.5%。要是再配错解析器，只剩 19%，而且哪儿都看不到一条报错。 | L4, 1 小时 5 分 | [第 19 天](../days/19_a_bad_day_at_the_provider/day19.zh-CN.ipynb) |
| [21 · 一台服务器，两份工作](21_adapter_per_request.ipynb) | 训练的成果，能不能只对一部分请求生效？ | 能。接单和训练前一样好（97.5%），研究和训练后一样好。两边同时用一块显卡时，一段会话通常要 4.2 秒，原来是 2.8 秒。 | L4, 43 分钟 | [第 19 天](../days/19_a_bad_day_at_the_provider/day19.zh-CN.ipynb) |
| [23 · 一个 agent，还是好几个](23_one_agent_or_several.ipynb) | 要查八家公司：一个人查，还是八个人同时查？ | 我们还没跑完。 | L4, 约 6 小时 |  |

## 自己跑一个

在 Google Colab 里打开（链接在每本的开头），在“代码执行程序 → 更改运行时类型”里选一块显卡。L4、A100 是我们租的显卡型号，用同样的或更大的都行。前几格会下载代码、装好需要的包。

- **01 和 02** 什么都不用另外准备。04 和 05 会自己下载公开数据。03 开头写着要先跑什么。
- **从 06 开始**，要的数据多一些，下面三条命令各跑一次就齐了。`DATA` 是 `/content/tradeassist-sim-data`，或者你 Google Drive 上的一个文件夹。

  ```
  python scripts/download_data.py --out DATA/raw --research
  python scripts/build_research_corpus.py --companies data/research_companies.txt --cache DATA/edgar-cache --db DATA/research/research.duckdb
  python scripts/embed_corpus.py --db DATA/research/research.duckdb --out DATA/vectors/harrier-oss-v1-0.6b
  ```

  第一条下载考题。第二条从 SEC 网站收集 3,117 份公司财报，要几个小时，占 10 GB；SEC 要求自动访问者留下联系方式，把 `TRADEASSIST_SEC_CONTACT` 设成你自己的。第三条把财报变成向量，在 L4 上大约八小时。只有 09 离不开它，别的实验没有它只是慢一些。
- 很多实验要**读前面实验的结果**，每本开头的表里写着是哪几本。这些文件不在仓库里，得先把前面的跑出来。自己训练出来的模型想连同配方一起留着：`python scripts/register_models.py --registry DATA/registry 模型文件夹`。
- 结果写在 `/content/tradeassist-sim-data`，租来的机器一关就没了。想留下来，就挂上你的 Google Drive，把 `TRADEASSIST_DATA_HOME` 设成那里的一个文件夹。
- 实验里的解说是英文的。[模型是怎么选的](../docs/model-selection.md)、[训练出来的模型能做什么、不能做什么](../docs/model-card-student.md)，见 `docs/`。

*本页由 `python scripts/days/build.py pages` 根据 `scripts/days/experiments.py` 生成。仓库：[ai-agent-engineer-tutorial](https://github.com/xinglin-li/ai-agent-engineer-tutorial)。*
