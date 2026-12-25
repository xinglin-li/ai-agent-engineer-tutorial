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
    real=("The 600 answers and every verdict on them are real. The weekend story around them is invented", "600 条回答和每一次判决都是真的，周末那段故事是编的"),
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

Monday morning. The dashboard shows the share of research answers that a {{llm-judge|judge model}} marks as right. It went up over the weekend.

Two things were changed on Friday:

- **(a)** a new release of the agent went live;
- **(b)** somebody “cleaned up” the instructions of the judge. The note says: *“shorter, no change in behaviour”*.

Which of the two made the number rise?
""",
            """
## 场景

周一早上。看板上有一个数：研究回答里，被{{llm-judge|模型评委}}判对的占多少。过了一个周末，它涨了。

周五改过两样东西：

- **(a)** agent 发了新版；
- **(b)** 有人把给评委的指令“精简了一下”。备注写着：*“更短了，行为不变”*。

让这个数涨起来的，是哪一个？
""",
        ),
        code("""
from tradeassist.notebook import load, table

answers = load("judge_passes.json.gz")                      # «600 stored answers; the texts never changed|存下来的 600 条回答，文字从来没变过»
print(answers[0]["right"])                                  # «the verdicts of four judges on one and the same answer|四个评委对同一条回答的判决»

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

600 answers from earlier weeks are stored. The “judge” behind our dashboard is Gemma 4 with 12 billion numbers; before that it was a larger one of the same family with 31 billion, the “large judge”. Now the same answers are graded three times more:
""",
            """
先别往下拉：两个改动里，你怀疑 (a) 还是 (b)？做**哪一个测试**，就能把它们分清楚？想一分钟。

<details><summary>就是这个测试</summary>

找一批**没有变过**的回答，重新判一遍。如果分数动了，原因就不可能在 agent，因为它根本没参与。

</details>

## 第 1 步 · 把同样的回答再判一遍

以前几周的 600 条回答都存着。看板现在用的评委是 120 亿个数字的 Gemma 4（judge），更早用的是同一系列里更大的那个，310 亿（large judge）。把同样的回答再判三遍：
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

Then compare the other two. Most people would expect a different *model* to be the bigger risk. It flipped 15 verdicts, 10 up and 5 down, so part of them cancel out. The new *instructions* flipped 18, and 14 of them in the same direction. **Lopsided is worse than shaky**, because it moves the average.

So the {{judge-drift|judge drifted}}, and that alone explains the whole rise: these answers were old, and Friday's new agent had no part in them. Whether that agent is any better, this number cannot tell.

## Step 2 · Read some of the flips
""",
            """
先看第一行。那是{{noise|噪声}}：什么都没改，435 条判决里有 1 条变了。（600 条里有 165 条没交答案，那些从来不给评委看。）

再比另外两行。多数人以为换**模型**风险更大。它变了 15 条，10 条往上、5 条往下，抵消掉了一部分。新**指令**变了 18 条，其中 14 条往同一个方向。**偏向一边，比来回晃更糟**，因为它会推动平均分。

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

It is only 1.7 points: ten more of 600 answers. And the six versions of the agent keep their order:
""",
            """
原来那份长一点的指令，结尾是：*“要检查的回答，和参考答案的最终结果一样吗？你判的是要检查的回答，永远不是参考答案。”* 有人觉得这两句是废话，删掉了。少了它们，评委有时候夸的是参考答案，或者夸推导看上去合理，而不是比较两个结果。

## 第 3 步 · 要紧吗？

只有 1.7 个点：600 条里多判对了 10 条。而且 agent 六个版本的排名没变：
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
The order stays, because all six were graded by the *same* judge. The harm is done when you compare **last week's number, from the old judge, with this week's, from the new one**. That is precisely what a dashboard does every Monday. And next time the agent may really get two points worse, and the judge will hide it.

So: stop the e-mail. Then either grade the old answers again with the new instructions, or draw a line in the chart and never compare across it.

## Step 4 · An alarm for next time

Keep a fixed set of answers and grade it every week. If the verdicts change, the judge has changed. How many flips are worth an alarm? The judge disagrees with itself once in 435, so two or three may be chance. To be careful, let us calculate with twice that rate, and suppose that each verdict flips on its own, by luck:
""",
            """
排名没变，是因为六个版本都由**同一个**评委来判。真正出错的，是拿**上周旧评委的数，和这周新评委的数**去比。而看板每周一干的正好就是这件事。下次 agent 要是真的变差了 2 个点，评委会替它盖住。

所以：先拦下那封邮件。然后，要么把旧的回答用新指令全部重判，要么在图上画一条线，线两边永远不比。

## 第 4 步 · 给下次装个警报

留一批固定的回答，每周判一遍。判决变了，就说明评委变了。变几条才值得报警？评委什么都没改、再判一遍，435 条里也会有 1 条和自己不一样，所以两三条可能只是碰巧。保守一点，按两倍的机会来算，并且假设每条判决都是各自碰运气翻过来的：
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
With the line at 6, a quiet week almost never raises a {{false-alarm}}, and the 18 flips of this weekend would have rung at once.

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
报警线设在 6，平静的一周几乎不会{{false-alarm|误报}}，而这个周末的 18 条，当场就会响。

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

> Our quality score rose after a weekend in which both the agent and the judge's instructions had been changed. I took 600 stored answers that had never changed and graded them again. Eighteen verdicts flipped, fourteen of them upwards; when I only repeated the old judge, one did. So the rise came from the judge and not from the agent: two sentences had been cut from the judge's instructions. Now we grade a fixed set each
> week, and the instructions of the judge go through the same tests as our code.
""",
            """
## 明天站会上怎么说

> 周末同时改了 agent 和评委的指令，周一质量分涨了。我拿 600 条从没变过的回答重新判了一遍：18 条判决变了，14 条是往上变；而旧评委只是再问一遍，只变 1 条。所以分数是评委抬上去的，不是 agent 挣来的：评委的指令里被删掉了两句话。现在我们每周都判一遍固定的那批回答，评委的指令也和代码一样，要过测试才能上线。
""",
        ),
    ],
    cards=[
        Card(
            ("The score moved. What is the first question?", "分数动了，第一个该问什么？"),
            (
                "What changed: the product, the questions, or the ruler? Let the new judge grade old, unchanged answers. Every change there comes from the ruler.",
                "变的是产品、是考题，还是尺子？让现在的评委，把以前存下来、一字未改的回答再判一遍。那里出现的变化，全是尺子的。",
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
        "600 answers of six versions of the research agent to the same 100 questions, graded on 2026-12-23 by Gemma 4 12B with two sets of instructions and earlier by Gemma 4 31B.",
        "研究 agent 的六个版本，各答同样 100 道题，一共 600 条。2026-12-23 由 Gemma 4 12B 用两份指令判过，更早由 Gemma 4 31B 判过。",
    ),
    notebooks=["19_judge_swap"],
)
