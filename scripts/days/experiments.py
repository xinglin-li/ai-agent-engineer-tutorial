"""The large experiments in notebooks/: what each asked, what came out, and what it takes to run it.

This list is the only source for notebooks/README.md, notebooks/README.zh-CN.md, the web page of the experiments, and the first
lines of each notebook. `python scripts/days/build.py pages` writes the first three; tests/test_notebooks.py checks the last.
"""

from __future__ import annotations

from dataclasses import dataclass

Pair = tuple[str, str]


@dataclass(frozen=True)
class Experiment:
    """One notebook. `after` names the notebooks whose results it reads; `days` the days that use its results."""

    file: str
    title: Pair
    question: Pair
    answer: Pair
    machine: str  # the graphics card our run had, or "none"
    time: Pair
    after: tuple[str, ...] = ()
    days: tuple[str, ...] = ()

    @property
    def number(self) -> str:
        return self.file[:2]


GROUPS: list[tuple[Pair, list[Experiment]]] = [
    (
        ("The product and its customers", "产品和它的客户"),
        [
            Experiment(
                "01_first_conversation",
                ("First conversation", "第一次对话"),
                ("Does the whole chain work, from a sentence to a trade?", "从一句话到一笔成交，整条链路通不通？"),
                (
                    "Yes. Each turn takes 2 to 3 seconds, almost all of it in the model. The model did draft a sale of 60 shares for a customer who owns 50; the check in ordinary code refused it.",
                    "通。每一轮 2 到 3 秒，几乎全花在模型上。客户只有 50 股，模型却真的起草了一张卖 60 股的订单，是普通代码写的检查把它拦下的。",
                ),
                "L4",
                ("10 min", "10 分钟"),
                days=("one_conversation",),
            ),
            Experiment(
                "02_a_day_of_traffic",
                ("A day of traffic", "一天的客流"),
                ("The dashboard sees clicks. How often is it wrong about what really happened?", "仪表盘只看得见点击。它有多少次把真相看错了？"),
                (
                    "120 customers: 97% got what they wanted, the dashboard says 91%. Everybody who changed their mind and cancelled was counted as a failure.",
                    "120 位客户，97% 办成了事，仪表盘却说只有 91%：凡是自己改了主意、取消订单的，全被算成了失败。",
                ),
                "L4",
                ("15 min", "15 分钟"),
                days=("a_day_of_customers",),
            ),
        ],
    ),
    (
        ("Search", "搜索"),
        [
            Experiment(
                "03_knowledge_base",
                ("Building the knowledge base", "建知识库"),
                ("After reading and cutting 84 reports: is the answer still in there, in one piece?", "84 份财报读进来、切成块以后，答案还在吗？还是完整的一块吗？"),
                (
                    "Reading lost nothing. Cutting did the damage: with pieces of 1,500 characters the evidence stays whole for 67% of 150 questions, with whole pages for all of them.",
                    "读的时候什么都没丢，坏在切上：每 1,500 个字符切一块，150 道题里只有 67% 的证据还是完整的；整页整页地切，全部完整。",
                ),
                "none",
                ("1 min", "1 分钟"),
                days=("is_the_answer_in_there",),
            ),
            Experiment(
                "04_retrieval",
                ("Retrieval: what actually finds the evidence", "检索：到底什么方法找得到证据"),
                ("Search by words, by meaning, by both, with a second look?", "按字面搜，按意思搜，两样都用，还是再加一次复查？"),
                (
                    "Knowing which report to look in helps most: the right page is among the first five for 60% of the questions instead of 30%. After that, search by meaning (60%) beats search by words (37%).",
                    "最管用的是先知道该看哪份财报：前五条里有正确那一页的题，从 30% 升到 60%。其次，按意思搜（60%）胜过按字面搜（37%）。",
                ),
                "L4",
                ("50 min", "50 分钟"),
                days=("finding_the_right_page",),
            ),
            Experiment(
                "05_vector_indexes",
                ("Vector indexes: exact, approximate, and filtered", "向量索引：精确的、近似的、带筛选的"),
                ("When do you need a special index, and what does it cost?", "什么时候才需要专门的索引？代价是什么？"),
                (
                    "Not at this size: comparing with all 57,638 texts takes 7 ms. An approximate index is 25 to 30 times faster and finds 96% of the same results. But for a customer who owns 1% of the documents it finds fewer than half.",
                    "这个规模用不着：和全部 57,638 段文字逐一比较，也只要 7 毫秒。近似索引快 25 到 30 倍，结果有 96% 相同；可是碰上只拥有 1% 文档的客户，它找到的还不到一半。",
                ),
                "L4",
                ("10 min", "10 分钟"),
                days=("finding_the_right_page",),
            ),
            Experiment(
                "09_retrieval_finetune",
                ("Training the search models", "训练搜索用的模型"),
                ("Does it pay to train the search models on your own texts?", "拿自己的文档训练搜索模型，值不值？"),
                (
                    "For the first search, yes: 73% instead of 66%. The small second-look model is nine times faster than its teacher and shines on generated questions, but on questions from real analysts it adds nothing.",
                    "第一轮搜索值得：从 66% 升到 73%。训练出来的小复查模型比老师快九倍，在生成的题上表现极好，可是换成真实分析师提的问题，一点忙都没帮上。",
                ),
                "A100",
                ("2 h", "2 小时"),
                ("07",),
                ("finding_the_right_page",),
            ),
            Experiment(
                "12_parsing_tables",
                ("Reading tables out of PDFs", "从 PDF 里读表格"),
                ("Is it worth a graphics card to read a report?", "读一份财报，值得动用显卡吗？"),
                (
                    "The free pdfplumber keeps 96% of the table rows in one piece, the simplest reader only 64%. The best model reaches 99%, at six times the time; the slowest needs 33 seconds a page and is no better.",
                    "免费的 pdfplumber 就能让 96% 的表格行保持完整，最简单的那个只有 64%。最好的模型 99%，时间要六倍；最慢的一页要 33 秒，也没更好。",
                ),
                "L4",
                ("1 h 53 min", "1 小时 53 分"),
                days=("is_the_answer_in_there",),
            ),
            Experiment(
                "16_rag_config_search",
                ("Searching for the best set-up, and not believing the winner", "找最好的配置，但别轻信冠军"),
                ("Which of 520 combinations is best, and how much of its lead is luck?", "520 种搭配哪种最好？它的领先有多少是运气？"),
                (
                    "The winner finds the evidence for 95% of the questions, the start 53%. A version almost six times faster gives practically as many right answers: 48% against 49%. More evidence did not mean better answers.",
                    "冠军能为 95% 的题找到证据，起点只有 53%。可是另一种快将近六倍的配置，答对的几乎一样多：48% 对 49%。证据更多，答案并没有更好。",
                ),
                "L4",
                ("3 h 30 min", "3 小时 30 分"),
                days=("ways_to_search",),
            ),
        ],
    ),
    (
        ("Measuring", "怎么量好坏"),
        [
            Experiment(
                "06_research_baseline",
                ("The starting point: a small model against a large one", "起点：小模型和大模型差多远"),
                ("How far is the small model from the large one, before any training?", "训练之前，小模型离大模型有多远？"),
                (
                    "Very far: 9 against 48 of 100 hard questions, 58 against 95 of 100 questions about reported figures. In 260 of its 305 runs the small model never handed in an answer.",
                    "差得很远：100 道难题，9 对 48；100 道查财报数字的题，58 对 95。小模型的 305 次尝试里，有 260 次根本没交答案。",
                ),
                "A100 (small model: L4)",
                ("about 4 h", "约 4 小时"),
                days=("read_the_failures_first",),
            ),
            Experiment(
                "11_judges",
                ("Measuring the measurers", "给评分的打分"),
                ("How far can you trust the models that give the marks?", "那些负责打分的模型，自己靠得住吗？"),
                (
                    "The judge agrees with the checked answer key on 90% of 628 answers. The reward model prefers the right answer in 84% of the pairs, but only in 8 of 14 when the wrong answer is the longer one.",
                    "628 个答案里，大模型评委有 90% 和核对过的标准答案一致。奖励模型在 84% 的配对里挑对了；可是当错的那个写得更长时，14 对里只挑对 8 对。",
                ),
                "A100",
                ("14 min", "14 分钟"),
                ("06", "07", "10", "14"),
                ("be_the_judge",),
            ),
            Experiment(
                "14_answer_keys",
                ("Repairing the grade", "修好评分标准"),
                ("The automatic grade says “wrong”. Is it?", "自动评分说“错”。真的错了吗？"),
                (
                    "Often not. It wanted every bold number of the reference, even page numbers. With a proper answer key the large model gets 60% instead of 43%, and the grade agrees with a careful reader in 90% of the cases instead of 74%.",
                    "很多其实没错。它要求参考答案里每个加粗的数字都出现，连页码都算。换成像样的标准答案以后，大模型的得分从 43% 变成 60%；评分和认真读过的人（大模型评委）一致的比例，从 74% 升到 90%。",
                ),
                "A100",
                ("21 min", "21 分钟"),
                ("06", "07"),
                ("read_the_failures_first", "be_the_judge"),
            ),
            Experiment(
                "19_judge_swap",
                ("The judge changed, the product did not", "变的是评委，不是产品"),
                ("The score moved. Did the assistant change, or its judge?", "分数动了。是助手变了，还是评委变了？"),
                (
                    "The same 600 answers were judged four times: 197, 202, 203 and 212 were accepted. The biggest jump came from “tidying up” the judge’s instructions.",
                    "同样 600 个答案，评了四遍：分别有 197、202、203、212 个过关。跳得最多的那一次，只是把评委的说明“精简”了一下。",
                ),
                "L4",
                ("27 min", "27 分钟"),
                ("06", "10", "13", "14"),
                ("the_score_went_up",),
            ),
        ],
    ),
    (
        ("Training", "训练"),
        [
            Experiment(
                "07_teacher_data",
                ("Training data from a larger model", "让大模型写训练数据"),
                ("Where does training data come from when nobody has written any?", "没人写过训练数据，那从哪儿来？"),
                (
                    "The large model works through 1,512 practice questions, and code keeps the 1,052 whose answer is right (1,111 after the grading was repaired in experiment 14). It also writes 3,320 search questions and 2,954 customer messages.",
                    "让大模型做 1,512 道练习题，代码只留下答案正确的 1,052 份（实验 14 修好评分以后，是 1,111 份）。它还顺手写了 3,320 个搜索问题和 2,954 条客户留言。",
                ),
                "A100",
                ("4 h 17 min", "4 小时 17 分"),
                ("06",),
                ("a_smaller_cheaper_model",),
            ),
            Experiment(
                "08_classifiers",
                ("Three small models that do one job each", "三个各干一件事的小模型"),
                ("Can small, cheap models do the sorting, the checking and the guarding?", "分拣、核对、站岗，小而便宜的模型干得了吗？"),
                (
                    "Sorting: yes, 98% right, keyword rules 74%. Checking for invented statements: nearly as good as the best public model. Guarding: 98% of attacks in new words are caught, but only 54% of those in a style it has never seen.",
                    "分拣可以：98% 正确，关键词规则只有 74%。找编造的句子：快赶上最好的公开模型。站岗：换了说法的攻击能抓住 98%，可要是换一种从没见过的花样，只抓得住 54%。",
                ),
                "A100",
                ("28 min", "28 分钟"),
                ("07",),
                ("did_it_make_that_up", "instructions_in_a_filing"),
            ),
            Experiment(
                "10_student_sft",
                ("Training the small model on good examples", "用好例子训练小模型"),
                ("How much does training add once the tools are repaired?", "工具修好以后，训练还能加多少？"),
                (
                    "Hard questions: 26 right before training, 37 after, of 77. Questions about figures: 86 and 94 of 100. It also needs fewer than half the tokens. The repair of the tools had brought more.",
                    "77 道难题，训练前对 26 道，训练后 37 道；100 道数字题，86 道和 94 道。用的 token 还不到原来的一半。不过，修工具带来的提升更大。",
                ),
                "A100",
                ("1 h 50 min", "1 小时 50 分"),
                ("06", "07", "14"),
                ("read_the_failures_first", "a_smaller_cheaper_model"),
            ),
            Experiment(
                "13_student_grpo",
                ("Letting the model practise on its own", "让模型自己练"),
                ("Does it get better by trying each question several times and being graded?", "同一道题试几遍、每遍都打分，它会变强吗？"),
                (
                    "Perhaps: 41 instead of 37 of 77 hard questions, which could be chance. Only 109 of 696 practice questions taught it anything; the others it got always right or always wrong.",
                    "也许：77 道难题从 37 道到 41 道，这可能只是碰巧。696 道练习题里，只有 109 道教得了它东西，其余的不是全对就是全错。",
                ),
                "A100",
                ("4 h", "4 小时"),
                ("07", "10", "14"),
                ("a_smaller_cheaper_model",),
            ),
            Experiment(
                "22_student_mixed_data",
                ("Training again, with the product's own conversations mixed in", "再训练一次，掺进产品自己的对话"),
                ("Can one model do research and still take orders?", "一个模型，能不能既会做研究，又会接单？"),
                (
                    "Yes. With one product conversation in every five, 97.2% of the customers are served instead of 62.5%, for 2 points less in research.",
                    "能。每五段训练对话里掺一段产品自己的，客户办成事的比例就从 62.5% 回到 97.2%，研究题只少对 2 个百分点。",
                ),
                "L4",
                ("7 h 50 min", "7 小时 50 分"),
                ("07", "10", "14", "15", "20"),
                ("a_bad_day_at_the_provider",),
            ),
        ],
    ),
    (
        ("Running it", "上线运行"),
        [
            Experiment(
                "15_student_quantized",
                ("Four bits, twice", "两次用上 4 位"),
                ("Does a model get worse when its numbers are stored with less precision?", "模型的数字存得粗一点，会变笨吗？"),
                (
                    "Not measurably: 557 of 640 right with 16 bits, 552 with 8, 560 with 4. Asking the same model twice already changes 11 answers. Memory falls from 7.9 to 3.0 GB.",
                    "量不出来：640 道题，16 位对 557 道，8 位 552 道，4 位 560 道；而同一个模型问两遍，本来就有 11 道不一样。显存从 7.9 GB 降到 3.0 GB。",
                ),
                "L4",
                ("10 h 40 min", "10 小时 40 分"),
                ("06", "07", "10", "14"),
                ("a_smaller_cheaper_model",),
            ),
            Experiment(
                "17_memory",
                ("Long-term memory", "长期记忆"),
                ("What gets written down, what changes, and what is really forgotten?", "记下了什么，改了什么，真正忘掉了什么？"),
                (
                    "After “please forget that”, two popular libraries still held the fact for 38 and 40 of 40 customers. Ours, which checks who said it before it writes, held it for none. It was made for exactly these traps, so read its score with care.",
                    "客户说了“请忘掉”，两个流行的记忆库里，40 位客户分别还有 38 位和 40 位的信息查得到。我们自己的先核对是谁说的再写，一位都没有。不过它就是照着这些陷阱写的，分数要打折看。",
                ),
                "L4",
                ("1 h", "1 小时"),
                (),
                ("a_memory_nobody_asked_for",),
            ),
            Experiment(
                "18_trimmed_context",
                ("Cutting off old tool results", "删掉旧的工具结果"),
                ("Long conversations are expensive. Does cutting the old part save money?", "对话一长就贵。把旧的部分删掉，省钱吗？"),
                (
                    "No. The cheapest rule still costs 1.5 times as much, because the provider can no longer reuse what it has read. The plainest rule also loses 11 points of right answers on easy questions.",
                    "不省。最便宜的删法也要 1.5 倍的钱，因为读过的内容没法再复用了。最省事的那种删法，连简单题都少对 11 个百分点。",
                ),
                "L4",
                ("2 h", "2 小时"),
                ("06", "07", "10", "14", "15"),
                ("a_smaller_cheaper_model",),
            ),
            Experiment(
                "20_student_in_product",
                ("The trained model takes orders, and two bad days", "训练过的模型去接单，外加两个倒霉日子"),
                ("The model got better at research. Is it still good at its old job?", "模型做研究变强了。老本行还行吗？"),
                (
                    "No: 62.5% of the customers are served instead of 97.5%. With the wrong parser it is 19%, and not a single error shows up anywhere.",
                    "不行了：办成事的客户从 97.5% 掉到 62.5%。要是再配错解析器，只剩 19%，而且哪儿都看不到一条报错。",
                ),
                "L4",
                ("1 h 5 min", "1 小时 5 分"),
                ("10", "15"),
                ("a_bad_day_at_the_provider",),
            ),
            Experiment(
                "21_adapter_per_request",
                ("One server, two jobs", "一台服务器，两份工作"),
                ("Can the training be switched on for some requests only?", "训练的成果，能不能只对一部分请求生效？"),
                (
                    "Yes. Orders are served as well as before (97.5%), research as well as after the training. When both share the card, the usual answer takes 4.2 instead of 2.8 seconds.",
                    "能。接单和训练前一样好（97.5%），研究和训练后一样好。两边同时用一块显卡时，一段会话通常要 4.2 秒，原来是 2.8 秒。",
                ),
                "L4",
                ("43 min", "43 分钟"),
                ("06", "10", "14", "20"),
                ("a_bad_day_at_the_provider",),
            ),
            Experiment(
                "23_one_agent_or_several",
                ("One agent or several", "一个 agent，还是好几个"),
                ("Eight companies to look up: one researcher, or eight at once?", "要查八家公司：一个人查，还是八个人同时查？"),
                ("Our run is not finished yet.", "我们还没跑完。"),
                "L4",
                ("about 6 h", "约 6 小时"),
                ("06",),
                ("one_agent_or_several",),
            ),
        ],
    ),
]

EXPERIMENTS = sorted((e for _, group in GROUPS for e in group), key=lambda e: e.file)
