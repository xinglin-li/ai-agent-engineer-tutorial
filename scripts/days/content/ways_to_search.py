"""Choosing a set-up out of 520, and how much of the best score is luck."""

from kit import Card, Day, Message, Review, code, exercise, md

DAY = Day(
    slug="ways_to_search",
    title=("520 ways to set up search, and why not to trust the winner", "520 种搜索配置，以及为什么别急着信冠军"),
    goal=(
        "Compare 520 set-ups at once, pick one for the product, and find out how much of the top score was luck.",
        "一次比 520 种配置，挑一种上线，再看看最高分里有多少是运气。",
    ),
    topics="RAG tuning · Pareto front · winner's curse",
    asked=("How do you choose between hundreds of configurations without fooling yourself?", "几百种配置里怎么挑，才不会自己骗自己？"),
    minutes=50,
    real=("Everything: 150 real questions, and results computed on a graphics card", "全是真的：150 道真实的考题，结果是在显卡上算出来的"),
    words=["reranker", "pareto", "winners-curse", "dev-test", "evidence", "llm-judge", "noise"],
    inbox=[
        Message(
            "jonas",
            "8:40",
            (
                "I tried 520 search configurations overnight. One found the evidence for **every question** I used to choose it. Can we ship it?",
                "昨晚试了 520 种搜索配置。有一种特别厉害，用来挑配置的那批题，它**每道都找到了证据**。能上线吗？",
            ),
        ),
        Message(
            "mei",
            "9:00",
            (
                "Great work. Please don't switch on anything yet. I'd like to know how much of that is luck, and what it costs per question.",
                "干得漂亮。先别上线。我想知道，这里面有多少是运气，还有，每道题要多花多少时间。",
            ),
        ),
    ],
    cells=[
        md(
            """
## The situation

By now there are five things to decide about the search:

| Knob | Choices | From |
|---|---|---|
| how the reports are read and cut | `pypdf-1500`, `plumber-1500`, `plumber-800`, `plumber-page`: the parser, and 1,500 characters, 800 characters or a whole page | {{#is_the_answer_in_there}} |
| how much weight search by words gets | 0 to 0.5; the rest goes to search by meaning | {{#finding_the_right_page}} |
| which {{reranker}} | none, small (0.6B) or large (4B, 4 billion numbers) | {{#finding_the_right_page}} |
| how many results it re-reads | 10, 20, ... | {{#finding_the_right_page}} |
| how many passages the model gets | 3, 5, 8 or 12 | |

So far each was set by itself. Together they make 520 set-ups. All of them were run on the 150 questions about real reports. Now someone has to choose.
""",
            """
## 场景

到现在为止，搜索这件事有五样要定：

| 旋钮 | 可选 | 出自 |
|---|---|---|
| 财报用什么读、怎么切 | `pypdf-1500`、`plumber-1500`、`plumber-800`、`plumber-page`：前面是解析器，后面是 1,500 个字符、800 个字符或者整页一块 | {{#is_the_answer_in_there}} |
| 按词搜占多少分量 | 0 到 0.5，剩下的归按意思搜 | {{#finding_the_right_page}} |
| 用哪个{{reranker|重排器}} | 不用、小的（0.6B）、大的（4B，40 亿个数字） | {{#finding_the_right_page}} |
| 让它重读几条 | 10、20…… | {{#finding_the_right_page}} |
| 给模型看几段 | 3、5、8 或 12 段 | |

之前都是一样一样单独定的。放在一起，一共 520 种配置，每一种都在那 150 道真实财报题上跑过了。现在得有人来挑。
""",
        ),
        code("""
from statistics import mean

from tradeassist.notebook import load, table

data = load("search_setups.json.gz")
print(data["columns"])
print(data["setups"][0][:6], "...")

setups = []
for values in data["setups"]:
    setup = dict(zip(data["columns"], values))              # «zip pairs each column name with its value|zip 把列名和值一对一配起来»
    setup["found"] = [int(bit) for bit in setup["found"]]   # «"0100..." becomes [0, 1, 0, 0, ...]: was the evidence shown, question by question?|"0100……" 变成 [0, 1, 0, 0, ……]：一题一题地看，证据给到了没有»
    setup["share"] = mean(setup["found"])
    setups.append(setup)

rows = []
for s in (setups[0], setups[137], setups[-1]):
    rows.append([s["chunks"], s["w"], s["reranker"], s["depth"], s["k"], f"{s['seconds']:.2f}", f"{s['share']:.0%}"])
print(len(setups), "«set-ups; three of them|种配置，看其中三种»:")
table(["«cut|怎么切»", "«weight of words|按词的分量»", "«reranker|重排器»", "«re-reads|重读»", "«shows|给几段»", "«seconds|秒»", "«evidence found|找到证据»"], rows)
"""),
        md(
            """
For one question, “evidence found” means: at least 80% of the text that proves the answer is in the passages handed to the model. The percentages count the questions for which that is true. “Seconds” is the time for one question: the search, the reranker, and the model reading the passages, on a small graphics card. Writing the answer comes on top.

## Step 1 · One knob at a time

Start from where the product began, and turn a single knob:
""",
            """
对一道题来说，“找到证据”是指：能证明答案的那段原文，至少有八成在交给模型的几段里。表里的百分数，说的是有几成的题做到了。“秒”是一道题要花的时间：搜索、重排，加上模型把那几段读一遍，在一块小显卡上量的；写答案的时间另算。

## 第 1 步 · 一次只拧一个旋钮

从产品最初的样子出发，每次只改一样：
""",
        ),
        code("""
start = {"chunks": "pypdf-1500", "w": 0.0, "reranker": "none", "depth": 10, "k": 5}

def find(**change):
    \"\"\"«The set-up that differs from `start` only in what is named.|和 start 只差指明的那几项的配置。»\"\"\"
    want = {**start, **change}                              # «copy `start`, then overwrite what was given|先抄一份 start，再用传进来的盖掉»
    for setup in setups:
        if all(setup[knob] == value for knob, value in want.items()):
            return setup

tries = [
    ("«as it was|原来的样子»", find()),
    ("«cut by whole pages|改成整页一块»", find(chunks="plumber-page")),
    ("«show 12 passages instead of 5|给 12 段，不是 5 段»", find(k=12)),
    ("«large reranker|加大重排器»", find(reranker="4B", depth=20)),
    ("«a little search by words|加一点按词搜»", find(w=0.1)),
]
rows = [[name, f"{s['share']:.0%}", f"{s['seconds']:.2f}"] for name, s in tries]
table(["«change|改动»", "«evidence found|找到证据»", "«seconds|秒»"], rows, ["", "good", "", "", ""])
"""),
        md(
            """
Cutting by whole pages brings the most: 26 points for half a second. (Showing 12 passages instead of 5 brings as much for a little more time.) The large reranker, which most people would reach for first, brings half of that, and each question takes almost eight times as long as before. (On {{#finding_the_right_page}} it needed only half a second more. That was measured on a graphics card that costs several times as much.) If you have a day, spend it on how the documents are cut.

## Step 2 · All at once

The highest score costs 5.8 seconds per question. We can drop an option if another is at least as fast, finds at least as much evidence and does better on at least one of these measures.
That leaves the {{pareto|Pareto front}}. Moving to a slower option on this list buys you a higher score.
""",
            """
改成整页一块，涨得最多：多花半秒，涨 26 个点。（一次给 12 段而不是 5 段，涨得一样多，时间再多一点。）多数人会先去加的大重排器，涨的只有它的一半，一道题花的时间却差不多是原来的八倍。（{{#finding_the_right_page}}里它只多花半秒，那是在一块贵好几倍的显卡上量的。）要是只有一天时间，花在“怎么切”上。

## 第 2 步 · 全部一起看

得分最高的配置每题要 5.8 秒，值得吗？先排除一批肯定不用选的。假如另一种配置用时不更长、找到证据的比例不更低，而且至少一项更好，就淘汰当前配置。剩下的选择构成{{pareto|帕累托前沿（Pareto front）}}。
""",
        ),
        code("""
def front(setups, score):
    \"\"\"«Walk from fast to slow, and keep a set-up only when it finds more than every faster one.|从快到慢走一遍，只有比所有更快的都找得多，才留下。»\"\"\"
    kept, best = [], -1
    for setup in sorted(setups, key=lambda s: (s["seconds"], -score(s))):
        if score(setup) > best:
            kept.append(setup)
            best = score(setup)
    return kept

# «Choose on the questions of one half of the companies. Keep the other half for an honest check.|用一半公司的题来挑，另一半留着，最后老实地考一次。»
search_on = set(data["companies to search on"])
mine, others = [], []                                       # «numbers of the questions|题目的编号»
for i, company in enumerate(data["company of each question"]):
    if company in search_on:
        mine.append(i)
    else:
        others.append(i)

def on_mine(setup):
    return mean(setup["found"][i] for i in mine)

def on_others(setup):
    return mean(setup["found"][i] for i in others)

kept = front(setups, on_mine)
print(len(setups), "->", len(kept))

rows = []
for s in kept:
    rows.append([s["chunks"], s["w"], s["reranker"], s["k"], f"{s['seconds']:.2f}", f"{on_mine(s):.0%}", f"{on_others(s):.0%}"])
head = ["«cut|怎么切»", "«words|按词»", "«reranker|重排器»", "«shows|给几段»", "«seconds|秒»", "«found|找到»", "«found, other companies|找到（另一半公司）»"]
table(head, rows, [""] * (len(rows) - 2) + ["look", "bad"])
"""),
        md(
            """
520 set-ups shrink to 16. Read them from top to bottom: each line tells you what the next bit of time buys.

We chose configurations using 81 questions about half the companies (the development set). The other companies provided 69 questions for the test set. Keeping them apart lets us check whether a configuration works on unfamiliar companies. That's the {{dev-test|development and test split}}. For five whole pages with no keyword search, we get 85% and 72% respectively. Step 1 reported 79% across both groups.
Compare the last two rows. The winner got a perfect development score. On the test companies it does no better than the option just above it, which takes less than half the time and needs no reranker.

## Step 3 · How much of a top score is luck?

The winner fell from 100% to 90%. When you pick the best of 520, you pick a set-up that is good *and* one that happened to suit your questions. The second part does not come back with new questions. This is the {{winners-curse}}.

Could the other companies simply have harder questions? Compare the average drop for the other whole-page configurations. Their scores vary by sample too, but we didn't select them for scoring highest.
""",
            """
520 种缩到 16 种。从上往下读，每一行都在说：再多花一点时间，能换来什么。

我们按公司分成两组。一组有 81 道题，用来挑配置，叫开发集。另一组有 69 道题，挑选时先放在一边，叫测试集。这样分成{{dev-test|开发集和测试集}}，是想知道换一批公司以后效果怎么样。只按意思搜、给模型 5 个整页，开发集得 85%，测试集得 72%。第 1 步的 79% 是合起来算的。

再比最后两行。冠军在开发集拿了满分，在测试集却没有超过上一行。上一行连重排器都没用，耗时还不到它的一半。

## 第 3 步 · 最高分里，有多少是运气？

冠军从 100% 掉到 90%。从 520 个里挑最好的，挑中的既是“本来就好”的，也是“碰巧合这批题”的。后一半换了题就没了。这叫{{winners-curse|赢家诅咒}}。

会不会是另一半公司的题本来就更难？看看其他整页配置平均掉了多少分。它们的成绩也会随抽到的题波动，但我们没有专挑其中得分最高的来比较。
""",
        ),
        code("""
winner = kept[-1]
same_kind = [s for s in setups if s["chunks"] == "plumber-page" and s is not winner]
print(f"«winner|冠军»: {on_mine(winner):.0%} -> {on_others(winner):.0%}")

before = mean(on_mine(s) for s in same_kind)
after = mean(on_others(s) for s in same_kind)
print(f"«{len(same_kind)} other whole-page set-ups, on average|其他 {len(same_kind)} 种整页配置，平均»: {before:.0%} -> {after:.0%}")
"""),
        md(
            """
The other configurations dropped by a similar amount. The test companies may simply have harder questions. To see how much choosing a winner typically inflates its score, repeat the split many times, choose on one side and measure on the other.
""",
            """
其他配置的分数也掉了差不多这么多，说明测试集那批公司可能确实更难。想知道挑冠军通常会让分数虚高多少，就把公司随机分成两组，在一组上挑冠军，到另一组上看成绩。重复多次，再算平均差。
""",
        ),
        code("""
import random

import numpy as np

found = np.array([s["found"] for s in setups])              # «a table of 0 and 1: 520 rows (set-ups), 150 columns (questions)|一张 0 和 1 的表：520 行（配置），150 列（题）»
company = np.array(data["company of each question"])
names = sorted(set(company))
rng = random.Random(0)

drops = []
for _ in range(500):
    rng.shuffle(names)
    left = np.isin(company, names[: len(names) // 2])       # «True for the questions about half of the companies|问的是其中一半公司的题，就是 True»
    averages = found[:, left].mean(axis=1)                  # «one average per row, so one per set-up|每行算一个平均，也就是每种配置一个»
    champion = averages.argmax()                            # «the number of the row with the highest average|平均最高的是第几行»
    drops.append(found[champion, left].mean() - found[champion, ~left].mean())       # «~left: the other half|~left：另外那一半»
print(f"«500 random splits: the winner loses|500 次随机对半分：冠军平均掉» {100 * np.mean(drops):.1f} «points|个点»")

too_high = []
for _ in range(500):
    few = rng.sample(range(150), 15)                        # «choose with only 15 questions|只用 15 道题来挑»
    champion = found[:, few].mean(axis=1).argmax()
    too_high.append(found[champion, few].mean() - found[champion].mean())
print(f"«the same choice made on only 15 questions: the score is|只用 15 道题来挑：分数虚高» {100 * np.mean(too_high):.1f} «points too high|个点»")
"""),
        md(
            """
Chosen on half of the questions, the winner is only 1.4 points too good. Chosen on 15 questions, it is seven. **The fewer the questions and the more the set-ups, the less the top score means.**

## Step 4 · Does more evidence mean better answers?

Finding evidence is not the goal. The answer is. So four of the set-ups were used for real: a 4B model answered all 150 questions with the passages it was given, and a {{llm-judge|judge}} marked the answers.
""",
            """
拿一半的题来挑，冠军的分数里只有 1.4 个点是运气；只拿 15 道题来挑，就有 7 个点。**题越少、试的配置越多，最高分就越不可信。**

## 第 4 步 · 证据多了，答案就更好吗？

找到证据不是目的，答对才是。所以拿其中四种配置真的去答题：一个 4B 模型看着给它的那几段，把 150 道题全答一遍，再由{{llm-judge|评委}}判对错。
""",
        ),
        code("""
label = {"fastest": "«the fastest|最快的»", "where we started": "«where we started|原来的样子»", "whole pages": "«whole pages|整页»", "top score": "«top score|冠军»"}
knobs = ("chunks", "w", "reranker", "depth", "k")

rows = []
for name, result in data["answered"].items():
    setup = next(s for s in setups if [s[knob] for knob in knobs] == result["setup"])
    right = [bit == "1" for bit in result["right"]]
    silent = [bit == "1" for bit in result["said not found"]]
    wrong = sum(not r and not q for r, q in zip(right, silent))              # «neither right nor silent|既没答对，也没说“没找到”»
    rows.append([label[name], f"{setup['share']:.0%}", f"{mean(right):.1%}", sum(silent), wrong, f"{result['seconds']:.1f}"])

head = ["", "«evidence found|找到证据»", "«right|答对»", "«said “not found”|说“没找到”»", "«answered, but wrong|答了，但是错»", "«seconds|秒»"]
table(head, rows, ["", "", "good", "bad"])
"""),
        md(
            """
This is the table to remember. (A few answers stand in two columns: asked for the companies Ulta Beauty bought in 2023, “none” is the right answer.)

- “Whole pages” here uses 10% keyword weight, so it finds evidence for 81% of questions. Step 1 used no keyword weight and got 79%. The top configuration reaches 95%, but gets just **one** more answer right (73 versus 72 out of 150) in nearly six times the time.
- Even with the proof in front of it, the model gets only about half of the questions right. **The bottleneck is no longer the search. It is the reading.**
- Look at the last columns from top to bottom. The more text the model gets, the less often it says “I did not find it”, and the more often it is wrong. More text makes it bolder, not better.

An example of the last point. The proof was in front of the model both times:
""",
            """
这是最值得记住的一张表。（有几个回答同时算在两列里：问 Ulta Beauty 在 2023 年收购了哪些公司，“没有”就是正确答案。）

- 这里的“整页”给按词搜索分了 10% 的权重，能找到 81% 的证据。第 1 步只按意思搜，所以是 79%。冠军找到了 95%，但 150 道题里只多答对**一道**（73 道对 72 道），每题用时却接近六倍。
- 证明就摆在眼前，模型也只有大约一半答对。**瓶颈已经不在搜索了，在阅读。**
- 从上往下看后面几列：给的文字越多，它越少说“没找到”，答错的也越多。文字多了，它只是更敢说，并没有更准。

最后这一点，看一个例子。两次，证明都摆在模型面前：
""",
        ),
        code("""
example = data["examples"]["more evidence hurt"]
print("Q:", example["question"])
print("«reference|参考答案»:", example["reference"])

rows = []
for name in ("whole pages", "top score"):
    a = example["answers"][name]
    shown = "«yes|在»" if a["evidence was shown"] else "«no|不在»"
    verdict = "«right|对»" if a["right"] else "«wrong|错»"
    rows.append([label[name], shown, verdict, a["text"][:230]])
table(["", "«proof shown?|证明给到了吗»", "", "«answer|回答»"], rows, ["good", "bad"])
"""),
        md(
            """
The winner's twelve pages also held the dividend of another year, $0.50, and the model picked that one.

**So the product got “whole pages”**, not the top score.

## In a real company

| Here | In production |
|---|---|
| trying all 520, because every score was saved | each try costs money; you try 60 at random and usually get close, or use a program that chooses the next try, such as Optuna |
| time measured on one quiet machine | measure under real load; the slow set-ups suffer most when many people ask at once |
| one choice for everybody | often two: a fast one for the chat, a slow one for reports |
""",
            """
冠军给了十二页，里面也有另一年的分红 0.50 美元，模型挑中了那个。

**所以产品用的是“整页”那种**，不是最高分的那种。

## 真公司里是什么样

| 这里 | 生产环境 |
|---|---|
| 520 种全试，因为每个分数都存下来了 | 每试一种都要花钱；随机试 60 种，通常就很接近了，或者用程序来决定下一次试哪种，比如 Optuna |
| 时间是在一台没人用的机器上量的 | 要在真实的压力下量；很多人同时来问的时候，慢的配置最吃亏 |
| 大家用同一种 | 常常备两种：聊天用快的，写报告用慢的 |
""",
        ),
        md(
            """
## Change one thing

Your product manager gives you a limit: search may take at most `limit` seconds. Which set-up do you take, judged by companies it has not seen? Try 0.6, 1.0 and 2.5.
""",
            """
## 你来改一处

产品经理给了一个上限：搜索最多花 `limit` 秒。你选哪一种？拿它没见过的公司来看成绩。试试 0.6、1.0 和 2.5。
""",
        ),
        code("""
limit = 1.0                                                 # «seconds per question|每题几秒»

allowed = [s for s in kept if s["seconds"] <= limit]
choice = allowed[-1]                                        # «the front is sorted, so the last one finds the most|前沿是排好序的，最后一个找得最多»
print({knob: choice[knob] for knob in ("chunks", "w", "reranker", "k")})
print(f"{choice['seconds']:.2f} s, «found on companies it never saw|在没见过的公司上找到» {on_others(choice):.0%}")
"""),
        md(
            """
With 0.6 seconds you get 52% (three whole pages), with 1.0 you get 72% (five) and with 2.5 you get 91% (twelve, no reranker). Would you pay for the extra time? In step 4, a big gain in evidence found meant just one extra correct answer. Test the answers before committing to a slower configuration.

## Check yourself

1. The winner finds 95% of the evidence, and only half of the answers are right. What do you work on next?
2. A blog post says: “We tried 200 prompts on 20 examples, and the best reached 95%.” What do you think?
3. Why were the questions split by *company* and not simply at random?

<details><summary>Answers</summary>

1. Not the search. Read 20 questions where the proof was shown and the answer was wrong. Often it helps to let the model copy the lines it uses first and leave the arithmetic to a calculator, or to use a larger model for reading.
2. With 200 tries on 20 examples, a good part of the 95% is luck. Ask for the result on examples that were not used for choosing.
3. Questions about one company resemble each other. If some land on each side, the test half is not really new, and the result looks better than it will be with a new customer's documents.

</details>
""",
            """
每题限时 0.6 秒，给模型 3 个整页，52% 的题能找到证据。限时 1 秒，给 5 页，能找到 72%。限时 2.5 秒，不用重排器，给 12 页，能找到 91%。多等这 1.5 秒值吗？第 4 步里，证据多找到了不少，却只多答对一道题。先看实际回答，再决定要不要换。

## 自测

1. 冠军能找到 95% 的证据，答对的却只有一半。接下来改哪里？
2. 有篇博客说：“我们拿 20 个例子试了 200 种提示词，最好的到了 95%。”你怎么看？
3. 分两半的时候，为什么按**公司**分，不直接按题目随机分？

<details><summary>答案</summary>

1. 不是搜索。挑 20 道“证明给到了、还是答错”的来读。常见的办法：让模型先把要用的那几行抄出来，算术交给计算器；或者换大一点的模型来读。
2. 20 个例子试 200 种，95% 里有不少是运气。问他：在没拿来挑的例子上是多少？
3. 同一家公司的题彼此很像。要是两边都有，测试那一半就不算真的“没见过”，成绩会比遇到新客户的文件时好看。

</details>
""",
        ),
        *exercise(
            (
                """
Another way to say what the front is: *nobody beats these set-ups*. One set-up beats another when it is at least as fast **and** finds at least as much, and is better in one of the two.

Write `beats(a, b)`. Each set-up has `["seconds"]` and `["share"]`. The check then counts the set-ups that nobody beats. It uses all 150 questions, so there are a few more of them than in step 2.
""",
                """
“前沿”还可以换个说法：**没有谁能赢过它们**。一种配置赢过另一种，意思是：至少一样快，**而且**找到的至少一样多，并且其中有一样更好。

写出 `beats(a, b)`。每种配置都有 `["seconds"]`（几秒）和 `["share"]`（找到证据的比例）。下面的检查会用它数一数，有几种配置谁都赢不了。这次用的是全部 150 道题，所以比第 2 步多几种。
""",
            ),
            """
def beats(a, b):
    # «your lines go here|你的代码写在这里»
    return False
""",
            """
unbeaten = [s for s in setups if not any(beats(other, s) for other in setups)]
print("✓ «right|对了»:" if len(unbeaten) == 21 else "«not yet|还不对»:", len(unbeaten), "«of|/» 520")
""",
            """
def beats(a, b):
    as_good = a["seconds"] <= b["seconds"] and a["share"] >= b["share"]
    better = a["seconds"] < b["seconds"] or a["share"] > b["share"]
    return as_good and better
""",
        ),
        md(
            """
## What you say in tomorrow's stand-up

> I compared 520 set-ups on 150 questions, and looked at the trade between evidence found and time instead of one winner. The cheapest gain was cutting reports by page: from 53% to 79% for half a second more per question. The top score found 95%, but it took six times as long as the one we shipped, and when both answered all the questions they
> differed by just one correct answer. I also measured the luck: chosen on half of the questions, the winner's score was 1.4 points too high; chosen on 15, it would have been seven.
""",
            """
## 明天站会上怎么说

> 我拿 150 道题比了 520 种配置，看的是“找到多少证据”和“花多少时间”之间的取舍，不是只看一个冠军。最划算的一步，是把财报改成整页一块：证据从 53% 到 79%，每道题只多花半秒。最高分的那种能找到 95%，可时间是我们上线那种的六倍，两种都真去答题，只差一道答对的题。
> 我还量了运气的成分：拿一半的题来挑，冠军的分数虚高 1.4 个点；要是只拿 15 道题来挑，就是 7 个点。
""",
        ),
    ],
    cards=[
        Card(
            ("What is the winner's curse?", "什么是赢家诅咒？"),
            (
                "The best of many is partly the luckiest. On new data its score falls. So choose on one half of the questions and report the score on the other.",
                "很多个里最好的那个，有一部分是运气最好。换一批新题，分数就掉。所以用一半题来挑，用另一半题的成绩来汇报。",
            ),
        ),
        Card(
            ("What is a Pareto front?", "什么是 Pareto 前沿？"),
            (
                "Keep a setup if no alternative is at least as good on both speed and quality and strictly better on one of them.",
                "如果另一种配置速度和质量都不差，而且至少有一项更好，就淘汰当前配置。留下的配置组成帕累托前沿。",
            ),
        ),
        Card(
            ("Dev set and test set?", "开发集和测试集有什么区别？"),
            (
                "The dev set is for choosing, as often as you like. The test set is opened once, at the end, for the number you report.",
                "开发集用来挑，看多少遍都行。测试集只在最后打开一次，汇报的就是那个数。",
            ),
        ),
        Card(
            ("Does more evidence give better answers?", "证据找得更多，回答就更好吗？"),
            (
                "Not by itself. Evidence rose from 81% to 95%, right answers from 48.0% to 48.7%. From some point on the model is the bottleneck, not the search.",
                "不一定。找到的证据从 81% 升到 95%，答对的只从 48.0% 到 48.7%。过了某一点，卡住的是模型，不是搜索。",
            ),
        ),
    ],
    review=Review(
        title=("Switch on the winner", "用冠军配置"),
        says=(
            "It found the evidence for every single question we chose it on. Why wait?",
            "拿来挑它的那些题，它每一道都找到了证据。还等什么？",
        ),
        diff="""
-search = {"cut": "page", "weight of words": 0.1, "reranker": None, "passages": 5}
+search = {"cut": "page", "weight of words": 0.2, "reranker": "4B", "passages": 12}
""",
        answer=(
            "On the questions it was *chosen* on, yes. On the other companies it finds 90%, which twelve passages without any reranker do as well. It needs almost six seconds for each question instead of one. And when both set-ups really answered all 150 questions, 48.7% were right against 48.0%. I will gladly approve it when the description shows better *answers*.",
            "在拿来**挑**它的题上，确实如此。换到别的公司是 90%，而同样给 12 段、根本不用重排器，也有这个数。它每道题要将近六秒，不是一秒。两种配置真去答完 150 道题，一个对 48.7%，一个对 48.0%。哪天说明里写的是**答对的**变多了，我很乐意批准。",
        ),
    ),
    source=(
        "FinanceBench's 150 questions (CC BY-NC 4.0), scored and answered on a graphics card on 2026-12-23. The answers were written by Qwen3.5-4B without further training on this task and judged by Gemma 4 31B.",
        "FinanceBench 的 150 道题（CC BY-NC 4.0），2026-12-23 在显卡上打分、作答。回答由没有针对这项任务微调的 Qwen3.5-4B 写，Gemma 4 31B 来判。",
    ),
    notebooks=["16_rag_config_search"],
)
