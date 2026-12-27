"""An incident in which the measuring instrument had changed."""

from kit import Card, Day, Message, Review, code, exercise, md

DAY = Day(
    slug="the_score_went_up",
    title=("The score went up, and nothing had improved", "分数涨了，可什么都没变好"),
    goal=(
        "Investigate good news: on Monday the quality score is higher, and everybody wants to celebrate.",
        "查一个好消息：周一早上质量分涨了，大家都想庆祝。",
    ),
    topics="judge drift · regression set",
    asked=("Your quality score went up overnight. What do you do?", "质量分一夜之间涨了，你怎么办？"),
    minutes=45,
    real=("All 600 runs and the verdicts on submitted answers are real. The weekend story is invented", "600 次运行和已交答案的判分都是真的，周末的故事是编的"),
    words=["llm-judge", "judge-drift", "incident", "noise", "false-alarm", "paired"],
    inbox=[
        Message(
            "sofia",
            "8:45",
            (
                "The quality score went UP over the weekend! 33.7% → 35.3%! I am writing to the whole company. May I quote you?",
                "质量分周末涨了！33.7% → 35.3%！我正在给全公司写邮件，能引用你一句话吗？",
            ),
        ),
        Message("mei", "8:47", ("You have ten minutes before she presses “send”. What did we change on Friday?", "她按“发送”之前，你有十分钟。周五我们改过什么？")),
    ],
    cells=[
        md(
            """
## The situation

Monday morning. The dashboard divides the number of answers a {{llm-judge|model judge}} passed by **all 600 runs**. Unlike yesterday's rate among submitted answers, this score counts the 165 missing answers as failures. Over the weekend it went up.

Two things were changed on Friday:

- **(a)** a new release of the agent went live;
- **(b)** somebody “cleaned up” the instructions of the judge. The note says: *“shorter, no change in behaviour”*.

Which of the two made the number rise?
""",
            """
## 场景

周一早上，看板上的分数涨了。先看分母。昨天只看交上来的答案，今天把{{llm-judge|模型评委}}判对的次数除以**全部 600 次运行**。没交答案的 165 次也算失败。

周五改过两样东西：

- **(a)** agent 发了新版；
- **(b)** 有人把给评委的指令“精简了一下”。备注写着：*“更短了，行为不变”*。

让这个数涨起来的，是哪一个？
""",
        ),
        code("""
from tradeassist.notebook import load, table

answers = load("judge_passes.json.gz")                      # «600 saved runs, including 165 without an answer|600 次运行，其中 165 次没交答案»
print(answers[0]["right"])                                  # «four grading passes on one answer|同一条回答的四次评分结果»

def share(judge):
    return sum(answer["right"][judge] for answer in answers) / len(answers)

print(f"«last week|上周»: {share('judge'):.1%}    «this week|这周»: {share('judge, short prompt'):.1%}")
"""),
        md(
            """
Before you scroll: which of the two changes do you suspect, (a) or (b)? And which **single test** would tell them apart? Think for a minute.

<details><summary>The test</summary>

Take answers that have **not changed** and grade them again. If the score moves, the agent cannot be the reason, because the agent was not involved.

</details>

## Step 1 · Grade the same answers again

We have 435 submitted answers. The dashboard uses Gemma 4 12B (`judge`), and used to run Gemma 4 31B (`large judge`). Here are three comparisons on those same answers.
""",
            """
先别往下拉：两个改动里，你怀疑 (a) 还是 (b)？做**哪一个测试**，就能把它们分清楚？想一分钟。

<details><summary>就是这个测试</summary>

找一批**没有变过**的回答，重新判一遍。如果分数动了，原因就不可能在 agent，因为它根本没参与。

</details>

## 第 1 步 · 把同样的回答再判一遍

600 次运行里，只有 435 次交了答案。看板现在用 Gemma 4 12B（`judge`），之前用同系列的 Gemma 4 31B（`large judge`）。下面三次比较，评委看到的都是这 435 条答案。
""",
        ),
        code("""
filled = [answer for answer in answers if not answer["empty"]]               # «empty answers are never shown to a judge|没交答案的从来不给评委看»

def flips(before, after):
    \"\"\"«How many verdicts went from wrong to right, and how many the other way.|有几条从错变成对，有几条反过来。»\"\"\"
    up = down = 0
    for answer in filled:
        old, new = answer["right"][before], answer["right"][after]
        if new and not old:
            up += 1
        if old and not new:
            down += 1
    return up, down

tests = [
    ("«same judge, same instructions, asked again|同一个评委、同样的指令，再问一遍»", "judge", "judge, asked again"),
    ("«a judge less than half the size, same instructions|换成不到一半大的评委，指令不变»", "large judge", "judge"),
    ("«same judge, the “cleaned up” instructions|同一个评委，用“精简”过的指令»", "judge", "judge, short prompt"),
]
rows = []
for name, before, after in tests:
    up, down = flips(before, after)
    rows.append([name, up, down])
table(["", "«wrong → right|错变对»", "«right → wrong|对变错»"], rows, ["", "", "bad"])
"""),
        md(
            """
Read the first line first. It is the {{noise}}: nothing was changed, and one of 435 verdicts flipped. (Of the 600 stored answers 165 are empty, and those are never shown to a judge.)

Changing the model flipped 15 verdicts. Ten went from wrong to right and five the other way, a net gain of five. Shortening the instructions flipped 18 verdicts. Fourteen went up and four down, a net gain of ten. **Lopsided is worse than shaky**: flips in both directions cancel out, flips in one direction move the average.

So the {{judge-drift|judge drifted}}, and that alone explains the whole rise: these answers were old, and Friday's new agent had no part in them. Whether that agent is any better, this number cannot tell.

## Step 2 · Read some of the flips
""",
            """
先看第一行。那是{{noise|噪声}}：什么都没改，435 条判决里有 1 条变了。（600 条里有 165 条没交答案，那些从来不给评委看。）

换评委模型后，15 条改判。其中 10 条从错改成对，5 条从对改成错，净增 5 条。缩短指令后，18 条改判。其中 14 条从错改成对，4 条从对改成错，净增 10 条。**偏向一边，比来回晃更糟**：来回晃会互相抵消，偏向一边就会推动平均分。

所以是{{judge-drift|评委变了}}，光这一条就解释了全部的上涨：判的都是旧回答，周五那个新 agent 根本没参与。至于新 agent 到底有没有变好，这个数说明不了。

## 第 2 步 · 读几条变了的
""",
        ),
        code("""
changed = []
for answer in filled:
    if answer["right"]["judge, short prompt"] and not answer["right"]["judge"]:
        changed.append(answer)

rows = []
for answer in changed[:3]:
    rows.append(["«before: wrong|之前：错»", answer["reasons"]["judge"]])
    rows.append(["«after: right|之后：对»", answer["reasons"]["judge, short prompt"]])
table(["", "«the judge's reason|评委的理由»"], rows, ["bad", "good"] * 3)
"""),
        md(
            """
The longer instructions ended with: *“Does the answer to check reach the same final result as the reference answer? You grade the answer to check, never the reference.”* These two sentences had been removed as “obvious”. Without them the judge sometimes praises
the reference answer, or how sensible the working looks, instead of comparing two results.

## Step 3 · Does it matter?

Ten extra passes divided by 600 runs gives 1.67 percentage points, rounded to 1.7. Subtracting the dashboard's rounded values gives 35.3 − 33.7 = 1.6. Use the original counts to avoid this rounding discrepancy. Did the ranking change?
""",
            """
原来那份长一点的指令，结尾是：*“要检查的回答，和参考答案的最终结果一样吗？你判的是要检查的回答，永远不是参考答案。”* 有人觉得这两句是废话，删掉了。少了它们，评委有时候夸的是参考答案，或者夸推导看上去合理，而不是比较两个结果。

## 第 3 步 · 要紧吗？

用原始条数算，10 ÷ 600 ≈ 1.67%，也就是提高了约 1.7 个百分点。要是直接拿看板上的 35.3% 减去 33.7%，会得到 1.6 个百分点，因为显示时已经各自舍入过一次。再看看六个版本的排名有没有变。
""",
        ),
        code("""
from collections import Counter

old, new = Counter(), Counter()                             # «version of the agent -> right answers|agent 的版本 -> 答对几条»
for answer in answers:
    old[answer["version"]] += answer["right"]["judge"]      # «True counts as 1|True 算 1»
    new[answer["version"]] += answer["right"]["judge, short prompt"]

rows = [[version, old[version], new[version]] for version in old]
rows.sort(key=lambda row: row[1], reverse=True)             # «the best first|好的排前面»
table(["«version of the agent|agent 的版本»", "«old instructions|旧指令»", "«new instructions|新指令»"], rows)
"""),
        md(
            """
The ranking happens to stay the same here. A new judge could penalise one model more than another. The danger is comparing **last week's score under the old instructions with this week's under the new ones**. A shift of this size could hide a real decline.

So: stop the e-mail. Then either grade the old answers again with the new instructions, or draw a line in the chart and never compare across it.

## Step 4 · An alarm for next time

Keep a fixed batch of answers (an **anchor set**) and grade them again each week. A verdict that changes from right to wrong or back is a **flip**. We saw one flip in 435 answers with no deliberate change. For this exercise, suppose each answer flips independently with twice that probability. How many flips should trigger an alert?
""",
            """
这次六个版本的排名碰巧没变。评委换了标准，对不同版本的影响未必一样。拿**上周旧指令下的分数和这周新指令下的分数**直接比，评委放宽要求带来的涨幅就可能掩盖产品真正的退步。

所以：先拦下那封邮件。然后，要么把旧的回答用新指令全部重判，要么在图上画一条线，线两边永远不比。

## 第 4 步 · 给下次装个警报

留一批固定回答，每周重新打分，这批回答叫**锚点集**（anchor set）。同一条回答从对改判成错，或者从错改判成对，就算一次**翻转**。指令和模型都没换时，我们也观察到 435 条里有 1 条翻转。下面假设每条回答独立翻转，概率按这次观察值的两倍来算。翻转多少条才值得报警？
""",
        ),
        code("""
import math

n = len(filled)
rate = 2 / n                                                # «a cautious guess: twice the noise we saw|保守一点：按看到的噪声的两倍算»

def chance_of_exactly(k):
    \"\"\"«The chance that exactly k of the n verdicts flip by luck.|n 条里正好有 k 条碰巧翻过来，机会有多大。»\"\"\"
    return math.comb(n, k) * rate**k * (1 - rate) ** (n - k)

for limit in (3, 6, 9):
    fewer = sum(chance_of_exactly(k) for k in range(limit))
    print(f"«alarm at|报警线» {limit} «flips: a quiet week rings it with a chance of|条：平静的一周里误报» {1 - fewer:.1%}")
"""),
        md(
            """
Under those assumptions, an alert at 6 or more flips has a {{false-alarm|false alarm}} rate of about 1.6% per week. This weekend's 18 flips would trigger it.

## In a real company

| Here | In production |
|---|---|
| the judge's instructions were changed by hand | they are code: with a version number, a review, and a test on fixed answers before the change goes live |
| a verdict says right or wrong | it also stores **which judge, which instructions, which version of the agent, when**. Without that nobody can find out in March what happened in January |
| the model behind the judge is ours | with a hosted model the provider may change it without telling you. The fixed set notices that too |

## Change one thing

Grading all 435 every week costs money. Suppose you may keep only 50. Which 50? Compare a random choice with one that prefers *hard* cases, where the two judges had disagreed before:
""",
            """
按这些假设，一周有 6 条或更多翻转就报警，{{false-alarm|误报}}的概率约为 1.6%。这次有 18 条翻转，会触发报警。

## 真公司里是什么样

| 这里 | 生产环境 |
|---|---|
| 评委的指令是随手改的 | 它也是代码：有版本号、有人审、上线前先在固定的回答上考一遍 |
| 一条判决只写着对或错 | 还要记下**哪个评委、哪版指令、agent 的哪个版本、什么时候**。没有这些，三月份就没人查得出一月份发生了什么 |
| 评委背后的模型是自己的 | 用托管的模型，厂商可能悄悄换掉它。固定的那批回答，连这个也能发现 |

## 你来改一处

每周把 435 条全判一遍要花钱。假如只能留 50 条，留哪 50 条？比一比：随机挑，还是优先挑**难判的**，也就是两个评委以前意见不一致的那些：
""",
        ),
        code("""
import random

hard, easy = [], []                                         # «hard: the two judges do not agree|难判的：两个评委意见不同»
for answer in filled:
    if answer["right"]["large judge"] != answer["right"]["judge"]:
        hard.append(answer)
    else:
        easy.append(answer)

def moved(chosen):
    \"\"\"«How many of these answers get another verdict from the new instructions.|这些回答里，有几条在新指令下换了判决。»\"\"\"
    return sum(answer["right"]["judge"] != answer["right"]["judge, short prompt"] for answer in chosen)

rng = random.Random(1)
at_random = [moved(rng.sample(filled, 50)) for _ in range(2000)]
prefer_hard = [moved(hard + rng.sample(easy, 50 - len(hard))) for _ in range(2000)]

ways = {"«50 at random|随机 50 条»": at_random, f"«the {len(hard)} hard ones + {50 - len(hard)} at random|{len(hard)} 条难判的 + 随机 {50 - len(hard)} 条»": prefer_hard}
for name, found in ways.items():
    nothing = sum(f == 0 for f in found) / len(found)
    print(f"{name}: «changes noticed on average|平均发现» {sum(found) / len(found):.1f}, «none at all in|一条都没发现的» {nothing:.0%}")
"""),
        md(
            """
When a judge changes, the cases that were hard to decide are the first to flip. A small set that prefers them notices more. Keep some random ones too, because the next change may show up somewhere else. And never report the share of right answers in such a hand-picked set as the quality of the product: it is a smoke alarm, not a thermometer.

## Check yourself

1. The score rises by 1.7 points. Why is that worth ten minutes?
2. Which is the more dangerous change, a new judge model or new instructions for the same one? What do the numbers here say?
3. Someone proposes: “Let's always use the newest judge model, it is the most accurate.” What is the catch?
4. “Small rounding differences are fine. A wrong number, period or direction is not.” A colleague shortens this to “Small differences are fine. A wrong number or direction is not.” What can go wrong?

<details><summary>Answers</summary>

1. People decide by this number. This time the rise was entirely false. Next time a real loss of the same size would be hidden by it.
2. Here the instructions: 14 against 4, all the change on one side. The other model moved nearly as many verdicts, but in both directions.
3. Each change breaks the comparison with everything before. Change the judge rarely, on purpose, and grade the old answers again when you do.
4. “Small differences” allows much more than “small rounding differences”. And nobody asks about the period any more: the right figure of the wrong year may pass. Grade the fixed set with both versions before you believe that nothing has changed.

</details>
""",
            """
评委一变，最先翻过来的，就是那些本来就难判的。所以优先留它们，同样 50 条更容易发现变化。随机的也要留一些，因为下一次变化可能出在别处。还有一点：这样挑出来的一批，对了多少，**不能**当成产品的质量分去报。它是烟雾报警器，不是温度计。

## 自测

1. 分数只涨了 1.7 个点，为什么值得花十分钟？
2. 换一个评委模型，和给同一个评委换指令，哪个更危险？这里的数怎么说？
3. 有人提议：“评委永远用最新的模型吧，最准。”问题在哪？
4. 给评委的话原来是：“四舍五入的小差别没关系。数、期间、方向错了不行。”同事改短成：“小的差别没关系。数、方向错了不行。”会出什么事？

<details><summary>答案</summary>

1. 大家会照着这个数做决定。这次涨的全是假的，下次真的掉了这么多，会被它盖住。
2. 在这里是指令：14 对 4，几乎全往一边。换模型变的条数差不多，但两个方向都有。
3. 每换一次，和以前所有数的比较就断了。评委要少换、有计划地换，换的时候把旧回答重判一遍。
4. “小的差别”比“四舍五入的小差别”宽得多。而且没有人核对是哪一期的数了：去年的数拿来答今年的题，说不定也能过。先用两个版本把那批固定的回答各判一遍，再说“没有变化”。

</details>
""",
        ),
        *exercise(
            (
                """
The score moved by ten answers, but far more than ten verdicts changed: ups and downs cancel each other out in the total. So an alarm should count *flips*. Write `flipped(before, after)`: the positions at which two lists of verdicts differ.
""",
                """
总分只动了 10 条，可是换了结论的远不止 10 条：变好的和变差的在总数里互相抵消了。所以报警应该数**翻转**。写出 `flipped(before, after)`：两列判决里，不一样的位置有哪些。
""",
            ),
            """
def flipped(before, after):
    # «your lines go here|你的代码写在这里»
    return []
""",
            """
old = [answer["right"]["judge"] for answer in filled]
new = [answer["right"]["judge, short prompt"] for answer in filled]
places = flipped(old, new)
print("✓ «right|对了»:" if len(places) == 18 else "«not yet|还不对»:", len(places), "«flips, but the score moved by only|条翻转，分数却只动了»", sum(new) - sum(old))
""",
            """
def flipped(before, after):
    places = []
    for i, (a, b) in enumerate(zip(before, after)):
        if a != b:
            places.append(i)
    return places
""",
        ),
        md(
            """
## What you say in tomorrow's stand-up

> Our quality score rose after a weekend in which both the agent and the judge's instructions had been changed. Of 600 runs, 435 had answers. We graded those same answers again. Eighteen verdicts flipped, fourteen of them upwards; when I only repeated the old judge, one did. So the rise came from the judge and not from the agent: two sentences had been cut from the judge's instructions. Now we grade a fixed set each
> week, and the instructions of the judge go through the same tests as our code.
""",
            """
## 明天站会上怎么说

> 周末同时改了 agent 和评委的指令，周一质量分涨了。600 次运行有 435 次交了答案，我把这些原样重判了一遍：18 条判决变了，14 条是往上变；而旧评委只是再问一遍，只变 1 条。所以分数是评委抬上去的，不是 agent 挣来的：评委的指令里被删掉了两句话。现在我们每周都判一遍固定的那批回答，评委的指令也和代码一样，要过测试才能上线。
""",
        ),
    ],
    cards=[
        Card(
            ("The score moved. What is the first question?", "分数动了，第一个该问什么？"),
            (
                "Check the product, questions and grading method separately. Grade the same saved answers again. Compare the changes with the number of disagreements you get when you repeat the old grading procedure.",
                "分别查产品、考题和评分方法。让评委重判原来的回答，再和旧评委按原样重复打分时的波动比一比。",
            ),
        ),
        Card(
            ("What is an anchor set?", "什么是锚点集？"),
            ("A fixed set of stored answers that is graded again every week and after every change of the judge.", "一批固定的、存下来的回答，每周重新判一遍，评委每次改动以后也判一遍。"),
        ),
        Card(
            ("What belongs into the version of a judge?", "评委的“版本”包括什么？"),
            (
                "Model, instructions and settings together. The version is stored with every score, and scores of two versions are not compared.",
                "模型、指令、设置，合在一起算一个版本。每个分数都带着版本号，不同版本的分数不能拿来比。",
            ),
        ),
        Card(
            ("Why count flips and not the change of the total?", "为什么数翻转的条数，不看总分变了多少？"),
            ("Ups and downs cancel out. 18 verdicts had flipped, and the total had moved by 10.", "变好的和变差的会互相抵消。实际翻了 18 条，总数只动了 10。"),
        ),
    ],
    review=Review(
        title=("The score will fall by 1.7 points", "分数会掉 1.7 个点"),
        says=(
            "I have put the missing sentences back into the judge's instructions. Nobody will like the new number. The fixed set was graded with both versions: 18 of 435 verdicts flipped, 14 of them from right to wrong. The list is attached.",
            "评委指令里被删掉的那两句，我加回去了。新的数，谁看了都不会高兴。那批固定的回答，两个版本各判了一遍：435 条里翻了 18 条，其中 14 条从对变错，明细附上。",
        ),
        diff="""
-JUDGE_VERSION = 2
+JUDGE_VERSION = 3
 You grade answers to questions about company reports.
+Does the answer to check reach the same final result as the reference answer?
+You grade the answer to check, never the reference.
""",
        answer=(
            "The number falls, and the product is exactly as good as yesterday: the ruler was bent, and you have straightened it. Everything that a change of the judge needs is here: the reason, the fixed set graded with both versions, the number of flips, a new version number. Two things to do today: draw a line in the chart at this version, so that nobody compares across it, and tell Sofia *before* she sees the drop.",
            "数会掉，产品和昨天一样好：尺子弯了，你把它扳直了。改评委该有的东西，这里都齐了：为什么改、固定的那批用两个版本各判一遍、翻了几条、新的版本号。今天还有两件事要做：在图表上这个版本的地方画一条线，谁也别跨着它比；再就是，在 Sofia 看见下跌**之前**告诉她。",
        ),
        approve=True,
    ),
    source=(
        "600 runs of six versions of the research agent to the same 100 questions, graded on 2026-12-23 by Gemma 4 12B with two sets of instructions and earlier by Gemma 4 31B.",
        "研究 agent 的六个版本，各做同样 100 道题，共 600 次运行，435 次交了答案。2026-12-23 由 Gemma 4 12B 用两份指令判过，更早由 Gemma 4 31B 判过。",
    ),
    notebooks=["19_judge_swap"],
)
