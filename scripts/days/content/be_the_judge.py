"""Choose what to read, label fifty answers, and correct a model that grades models."""

from kit import Card, Day, Message, Review, code, exercise, md

DAY = Day(
    slug="be_the_judge",
    title=("Be the judge: label fifty answers", "你来当裁判：亲手标 50 条"),
    goal=(
        "A model graded two other models. Grade fifty of the same answers yourself, and find out how far its marks can be trusted.",
        "一个模型给另外两个模型打了分。你亲手判其中 50 条，看看它的分数能信几成。",
    ),
    topics="LLM as a judge · labeling · kappa",
    asked=("Can you trust a model that grades another model?", "让一个模型给另一个模型打分，信得过吗？"),
    minutes=70,
    real=("Everything: real answers of two models, real verdicts of a third. The labels are yours", "全是真的：两个模型真的回答，第三个模型真的判决。标签由你来打"),
    words=["llm-judge", "label", "reference-answer", "answer-key", "stratified", "agreement-kappa", "confidence-interval"],
    inbox=[
        Message(
            "mei",
            "9:00",
            (
                "We ran two models on 100 questions each. Of the answers they submitted, the judge passed 33% for the small model and 87% for the large one. Could you check fifty answers before we use those scores?",
                "两个模型各做了 100 道题。只看交上来的答案，评委给小模型的通过率是 33%，大模型是 87%。用这两个数做决定之前，你能亲手核对 50 条吗？",
            ),
        ),
        Message(
            "priya",
            "9:30",
            ("If a model checks a model, how do we know the judge got it right? Put the evidence in the report.", "拿一个模型给另一个模型打分，怎么知道评委判得准不准？请把依据写进报告。"),
        ),
    ],
    cells=[
        md(
            """
## The situation

The two models each got the same 100 questions. The small model submitted 95 answers and the large one 75. We asked a third model to grade the 170 answers (an {{llm-judge}}). It passed 31 of 95 (33%) and 65 of 75 (87%). Count missing answers as failures and the scores on the full exam are 31% and 65%.

(The small one is the trained model from {{#read_the_failures_first}}. There it had 117 of 177 right, but 93 of those 117 were questions that only ask for one reported figure. The 100 here are all of the hard kind.)

You are asked to put these numbers into a report. But the judge is a model too. Has anyone ever checked **the judge**?

There is only one way: a person reads some of the answers. That is slow work, so it matters which ones you read and what you do with the result.

## Step 1 · What is worth reading?

First a different question: how do you find mistakes quickly? Here are 612 runs of the small model from before its training, and you have time to read 100. Read at random, or pick the suspicious ones? The outcome of all 612 is known, so both ways can be compared. A program can see some warning signs without understanding anything:
""",
            """
## 场景

两个模型各做同样的 100 道题，小模型交了 95 份答案，大模型交了 75 份。我们请第三个模型给这 170 份答案打分，这就是{{llm-judge|大模型评委}}。只看交卷的，评委判对了 31/95（33%）和 65/75（87%）。要是没交的也算错，整张卷子的得分就是 31% 和 65%。

（这个小模型就是{{#read_the_failures_first}}训练过的那个。那时它 177 道对了 117 道，可这 117 道里有 93 道只是问一个现成的数；这里的 100 道全是难的那种。）

现在要你把这两个数写进报告。可评委自己也是个模型。有谁检查过**评委**吗？

办法只有一个：人来读一部分。这活很慢，所以读哪些、读完怎么用，都很要紧。

## 第 1 步 · 哪些值得读？

先说另一件事：怎么尽快找到错误？这里有小模型训练之前的 612 次运行，你只有时间读 100 次。随机读，还是挑可疑的读？这 612 次的对错都已经知道，所以两种办法可以比。有些警报，程序不用看懂内容就能发现：
""",
        ),
        code("""
from tradeassist.notebook import load, table

signals = load("run_signals.json.gz")
print(signals["columns"])
print(signals["runs"][0])

runs = []
for values in signals["runs"]:
    runs.append(dict(zip(signals["columns"], values)))      # {"submitted": True, "steps": 2, ...}

# «Each warning sign is a small function: give it a run, and it answers yes or no.|每个警报是一个小函数：给它一次运行，它回答是或不是。»
warnings = {
    "«never submitted|没交答案»": lambda run: not run["submitted"],
    "«the same call three times|同一个调用发了三次»": lambda run: run["most repeats of one call"] >= 3,
    "«three nearly empty results|三次几乎是空的结果»": lambda run: run["nearly empty results"] >= 3,
    "«15 steps or more|走了 15 步以上»": lambda run: run["steps"] >= 15,
}

def share_wrong(some_runs):
    wrong = sum(not run["right"] for run in some_runs)
    return f"{wrong / len(some_runs):.0%}"

rows = []
for name, sign in warnings.items():
    group = [run for run in runs if sign(run)]
    rows.append([name, len(group), share_wrong(group)])

quiet = [run for run in runs if not any(sign(run) for sign in warnings.values())]
rows.append(["«no warning at all|什么警报都没有»", len(quiet), share_wrong(quiet)])
table(["«warning sign|警报»", "«runs|次数»", "«wrong|其中答错»"], rows, ["", "", "", "", "look"])
"""),
        md(
            """
The signs work: nearly every run with one of them is wrong. If you want to collect failures, read those.

But look at the last line. Among the quiet runs, which look perfectly normal, more than half are wrong too. **Those are the ones a customer would believe.** So split your time: one part for the suspicious, one part drawn at random from the quiet ones.

## Step 2 · Label fifty answers

Open **[the page for labelling](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/12_be_the_judge/label.html)**. It shows a question, a reference answer and the answer to check. It does not tell you which model wrote it or what the judge said, so that you are not influenced.

- Keys: **1** right, **2** wrong, **3** cannot tell. Your progress is saved in the browser.
- One rule: *right* means that the final value **and** the conclusion are right. Rounding does not matter.
- Write a few words when you choose “wrong”. You will need them.
- At the end press “save labels.json”. The file goes to your Downloads, and the notebook finds it there. If your browser saves elsewhere, put it into the folder `days/12_be_the_judge`. In Google Colab, click the folder icon on the left and drop the file there.

Allow about an hour for all fifty. You can pause after twenty. To estimate a model's score, you need at least one definite label among the answers the judge passed and one among those it failed. A browser tab cannot read your Downloads folder. Use the notebook to analyse your own file. The web example uses saved labels.

Step 1 was about finding mistakes. This time we want to check the judge, so the fifty were drawn in another way. They are a {{stratified}}: about the same number from each of four groups, so that no group is missed.
""",
            """
警报很管用：带着警报的，几乎都是错的。想收集失败的例子，就读它们。

可是看最后一行。那些看上去一切正常的，也有一半以上是错的。**客户会相信的，正是这些。** 所以时间要分两份：一份给可疑的，一份从安静的里面随机抽。

## 第 2 步 · 标 50 条

打开**[标注页面](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/12_be_the_judge/label.html?lang=zh)**，上面有问题、参考答案、要你判的回答。它不说是哪个模型写的，也不说评委怎么判，免得影响你。

- 按键：**1** 对，**2** 错，**3** 说不准。进度存在浏览器里。
- 规则只有一条：最后的数值**和**结论都对，才算对。四舍五入的差别不管。
- 判“错”的时候写几个字，后面要用。
- 标完点“保存 labels.json”。文件会存进“下载”文件夹，notebook 会去那里找。要是你的浏览器存到了别处，就把它放进 `days/12_be_the_judge` 文件夹。在 Google Colab 里，点左边的文件夹图标，把文件拖进去。

全部标完约一小时，也可以先标二十条。想估算某个模型的分数，评委判对和判错的两组里，都得至少有一条你能明确判断。网页里的 Python 读不到电脑的下载目录。要分析自己的文件，请用笔记本。网页示范用的是现成的标签。

第 1 步是为了找错。这一次是要查评委，所以这 50 条用的是另一种抽法，叫{{stratified|分层抽样}}：四堆里各抽差不多的数量，免得哪一堆漏掉。
""",
        ),
        code("""
sample = load("answers_to_label.json")

size = {}                                                   # «(model, what the judge said) -> how many answers there are|（模型，评委怎么判）-> 一共有几个回答»
for model, verdict, n in sample["answers per model and verdict"]:
    size[model, verdict] = n

model_name = {"small model": "«small|小»", "large model": "«large|大»"}
verdict_name = {True: "«right|对»", False: "«wrong|错»"}

rows = []
for (model, verdict), n in size.items():
    drawn = sum(item["model"] == model and item["judge"] == verdict for item in sample["items"])
    rows.append([model_name[model], verdict_name[verdict], n, drawn])
table(["«model|模型»", "«the judge said|评委判»", "«answers|一共»", "«drawn for you|抽给你»"], rows)
"""),
        md(
            """
Each model got 100 questions. The small one left 5 without an answer, the large one 25, and a judge is never asked about those: 95 and 75 remain. The judge failed only ten answers of the large model, so all ten are among your fifty.
""",
            """
每个模型都是 100 道题。小模型有 5 道没交答案，大模型有 25 道，没答案的不拿去问评委，所以剩下 95 条和 75 条。大模型被判错的一共只有十条，所以这十条全在你的五十条里。
""",
        ),
        code("""
import json
from pathlib import Path

mine = None                                                 # «your own labels, if there are any|你自己的标签，有的话»
for place in (Path("labels.json"), Path.home() / "Downloads" / "labels.json", Path("/content/labels.json")):
    if place.exists():
        mine = json.loads(place.read_text(encoding="utf-8"))
        break

labels = {}                                                 # «"L01" -> True (right), False (wrong) or None (cannot tell)|"L01" -> True 对，False 错，None 说不准»
for item in sample["items"]:
    if mine is not None:
        verdict = mine.get(item["id"], {}).get("v")
        labels[item["id"]] = {"right": True, "wrong": False}.get(verdict)
    else:
        labels[item["id"]] = item["answer key"]             # «a stand-in until you have labelled: what an answer key in code says|你还没标之前的替身：代码里的答案键怎么说»

used = {number: label for number, label in labels.items() if label is not None}
me = "«answer key|答案键»" if mine is None else "«you|你»"
if mine is None:
    print("«no labels.json yet: using the answer key as a stand-in|还没有 labels.json：先用答案键代替»", len(used))
else:
    print("«your own labels|你自己的标签»", len(used))
"""),
        md(
            """
Until then, a rule compares the answer with the reference (the {{answer-key}}). It can label 36 of the 50. Use those labels to practise the calculation. The rule can miss a wrong conclusion, as we'll see in step 5.

## Step 3 · The judge against you
""",
            """
没有自己的文件时，先用程序把回答和参考答案比一遍，这套规则叫{{answer-key|答案键}}。50 条里它能判 36 条，够用来练习计算。不过它可能漏掉结论说反的情况，第 5 步就有一例。

## 第 3 步 · 评委和你对一对
""",
        ),
        code("""
from collections import Counter

items = {item["id"]: item for item in sample["items"]}
both = Counter((used[i], items[i]["judge"]) for i in used)  # «pairs: (your label, the judge's verdict)|一对一对的：（你的标签，评委的判决）»
print(table(["", "«judge: right|评委：对»", "«judge: wrong|评委：错»"], [
    [f"{me}: «right|对»", both[True, True], both[True, False]],
    [f"{me}: «wrong|错»", both[False, True], both[False, False]],
]))

n = len(used)
if not n:
    print("«No definite labels yet. Mark some answers right or wrong, then reload the file.|还没有明确的判断。请先标几条对或错，再重新读入文件。»")
else:
    agree = (both[True, True] + both[False, False]) / n

    # «Estimate chance agreement from how often each of you says “right”.|根据双方各自判对的比例，估算碰巧一致的概率。»
    you_say_right = sum(used.values()) / n
    judge_says_right = sum(items[i]["judge"] for i in used) / n
    by_luck = you_say_right * judge_says_right + (1 - you_say_right) * (1 - judge_says_right)
    kappa_text = "«undefined|无法计算»" if by_luck == 1 else f"{(agree - by_luck) / (1 - by_luck):.2f}"
    print(f"\\n«agreement|一致率»: {agree:.0%}   kappa: {kappa_text}")
"""),
        md(
            """
In the worked example, the rule and the judge agree on 19 correct and 10 incorrect verdicts. That's 29 out of 36, about 81%. Even independent graders can agree often if both tend to say “right”. {{agreement-kappa|Cohen’s kappa}} adjusts for that baseline. Here it is 0.60.

**Don't report 81% as agreement on all answers.** We deliberately sampled both passes and failures from each model. The next table shows how often the second grader said “right” within each group. For the groups the judge failed, those are disagreements.
""",
            """
看示范结果。程序和评委都判对的有 19 条，都判错的有 10 条，合起来是 29/36，约 81%。假如双方都习惯判“对”，哪怕各判各的，也会经常碰巧一致。把这部分影响扣掉再比较，得到的就是{{agreement-kappa|科恩 κ 系数（Cohen’s kappa）}}，这里是 0.60。

**不能把 81% 当成全部回答的一致率。** 抽样时，我们特意从两种模型各自的“判对”和“判错”两组里都抽了一批。下一张表按组列出复核时判“对”的比例。原先被评委判错的两组里，这个比例恰好反映了有多少分歧。
""",
        ),
        code("""
def group(model, verdict):
    \"\"\"«Your labels for the answers of one model that the judge called right (or wrong).|某个模型的回答里，评委判对（或判错）的那些，你是怎么标的。»\"\"\"
    return [used[i] for i in used if items[i]["model"] == model and items[i]["judge"] == verdict]

rows = []
for model, verdict in size:
    yours = group(model, verdict)
    rows.append([model_name[model], verdict_name[verdict], f"{sum(yours)} / {len(yours)}"])
table(["«model|模型»", "«the judge said|评委判»", f"{me}: «right|对»"], rows)
"""),
        md(
            """
Look at the answers which the judge failed. According to the labels, some of them are right. If that is so, the judge is too strict, and not equally strict with both models. (Whether it is so, you find out in step 5.)

## Step 4 · Correct the numbers

Now the useful part. The judge has graded **all** answers, cheaply. You have graded a few, carefully. Put together:

$$\\text{share right} = \\sum_{\\text{verdict}} (\\text{share of answers with this verdict}) \\times (\\text{how often you call them right})$$

In the example the judge passed 31 of 95 answers from the small model and failed 64. The stand-in rule agrees on all 9 sampled passes and overturns 2 of the 9 sampled failures. Multiply each group's share of the 95 by the fraction the rule calls right, then add.

$$\\frac{31}{95} \\times \\frac{9}{9} + \\frac{64}{95} \\times \\frac{2}{9} = 0.33 + 0.15 = 48\\%$$

Two answers changed the result by 15 points, because they stand for a group of 64. That is also why the range is so wide.
""",
            """
看评委判错的那几堆。照标签来看，里面有些其实是对的。真是这样的话，评委就偏严，而且对两个模型严得不一样。（是不是真的这样，第 5 步见分晓。）

## 第 4 步 · 把数字改正过来

真正有用的在这里。评委便宜，**全部**回答都判过了。你仔细，但只判了一小部分。两样合在一起：

$$\\text{share right} = \\sum_{\\text{verdict}} (\\text{share of answers with this verdict}) \\times (\\text{how often you call them right})$$

拿小模型的 95 条回答举例。评委判对 31 条，判错 64 条。示范中，从判对的组里抽出的 9 条，程序也全判对。从判错的组里抽出的 9 条，程序认为有 2 条是对的。两组各占 95 条里的多少，就给这一组的复核正确率多大权重。把两项相加。

$$\\frac{31}{95} \\times \\frac{9}{9} + \\frac{64}{95} \\times \\frac{2}{9} = 0.33 + 0.15 = 48\\%$$

两条回答就让结果变了 15 个点，因为它们代表的是 64 条那一堆。区间那么宽，也是这个原因。
""",
        ),
        code("""
import math

result = {}                                                 # «model -> (corrected share, how far it may be off)|模型 -> （改正后的比例，可能差多少）»
for model in ("small model", "large model"):
    missing = [verdict_name[v] for v in (True, False) if not group(model, v)]
    if missing:
        print(model_name[model], "«still need labels for the following verdicts|还需要给以下判决补标签»", missing)
        continue
    total = size[model, True] + size[model, False]
    value = variance = 0.0
    for verdict in (True, False):
        weight = size[model, verdict] / total               # «how many of all answers this group stands for|这一组代表了多少回答»
        yours = group(model, verdict)
        value += weight * sum(yours) / len(yours)
        p = (sum(yours) + 1) / (len(yours) + 2)             # «never quite 0 or 1: a few labels cannot prove “always”|不让它正好是 0 或 1：几条标签证明不了“总是”»
        variance += weight**2 * p * (1 - p) / len(yours)
    error = 1.96 * math.sqrt(variance)
    result[model] = (value, error)

    alone = size[model, True] / total
    low, high = max(0, value - error), min(1, value + error)
    print(f"{model_name[model]}: «judge alone|只听评委» {alone:.0%}   «corrected|改正以后» {value:.0%} [{low:.0%}, {high:.0%}]")
"""),
        md(
            """
The score uses the fraction you marked right in each group. To estimate uncertainty (`variance`), the code adds one imaginary right and one wrong to each group so that a handful of unanimous labels won't give zero uncertainty. This adjustment affects the range only. The 1.96 multiplier gives a rough 95% range. Small groups and missing labels limit how much we can trust it.

With this calculation, if the group weights stay the same, extra machine verdicts alone won't reduce the uncertainty in your review. That takes more independent checks within the groups.

Estimating a rate in each group and combining them with their population weights is **stratified estimation**. A related idea in AI evaluation is *prediction-powered inference* (PPI). It uses a sample of trusted labels to estimate and correct errors in predictions made on a much larger set.

Report the estimate, its uncertainty and where the labels came from. Scores based on the stand-in illustrate the calculation. They do not establish how often a human agrees with the judge.

## Step 5 · Read every disagreement

They are the most valuable part of the whole exercise.
""",
            """
分数用每组实际判对的比例。估计波动大小（`variance`，方差）时，代码在每组的分子加 1、分母加 2，相当于多算一对一错。这样即使几条标签恰好全对，也不会算出“毫无误差”。这一步只影响区间，不改分数。乘 1.96 得到的是粗略的 95% 区间。每组条数很少，或难判的题都被跳过时，要格外谨慎。

按上面的公式，如果各组占比不变，只让评委多判一些回答，并不会让区间变窄。想让估计更精确，得在各组里独立复核更多回答。

分组估计正确率，再按各组的实际占比合起来，叫**分层估计**。AI 评测里还有个相关术语 *prediction-powered inference*（PPI，预测辅助推断）。它用一小批可靠的标签估计机器预测偏了多少，再用来校正大批预测得出的结果。

汇报时写清估计值、误差范围和标签来源。拿程序代判的 36 条能演示算法，不能用来声称人工复核过了。

## 第 5 步 · 把每条不一致都读一遍

整个练习里，最值钱的就是这一步。
""",
        ),
        code("""
for i, label in used.items():
    item = items[i]
    if label != item["judge"]:
        print(i, "-", item["question"][:170])
        print(f"   {me}:", verdict_name[label], "  «judge|评委»:", item["judge said"][:260])
        print()
"""),
        md(
            """
With the stand-in labels, look at **L14**. You know this answer from {{#did_it_make_that_up}}: “Yes, Marriott met its target”, with 65% of the target reached. The answer key says “right”, because it only looks for the number 65. The judge read the sentence and says “wrong”. This time the judge is right, and the key is blind.

Each disagreement falls into one of three kinds, and each kind has another remedy:

| Who was wrong? | What to do |
|---|---|
| the judge | look at what it was shown and how it was asked. Often it lacks a rule, such as “rounding does not matter” |
| the {{reference-answer}} | repair the test set, and give it a new version number |
| you, or the key | your rule was unclear. Write it down better and label that case again |

The third kind happens to everybody. It is no disgrace, it is the reason for writing the rule down.

## In a real company

| Here | In production |
|---|---|
| one hour, one person | two people label the same 50; if they disagree often, the rule is not clear yet |
| 50 labels once | 50 every few weeks, and always after the judge or its instructions have changed ({{#the_score_went_up}}) |
| you know who wrote the report | the numbers get used by people who never saw the data. Always give the range |

## Change one thing

What if we collected twice as many independent labels in the same proportions? Estimate the effect below. Copying existing labels would add no information.
""",
            """
用替身标签的时候，看 **L14**。这条你在{{#did_it_make_that_up}}见过：“是的，Marriott 达到了目标”，其实只完成了 65%。答案键说“对”，因为它只找 65 这个数；评委读了那句话，说“错”。这一次评委是对的，看不见的是答案键。

每条不一致都属于下面三种里的一种，每一种的补救办法都不同：

| 谁错了？ | 怎么办 |
|---|---|
| 评委 | 看给它的是什么材料、怎么问的。常常是少了一条规则，比如“四舍五入不算错” |
| {{reference-answer|参考答案}} | 改考题，给它一个新的版本号 |
| 你，或者答案键 | 标准写得不清楚。写清楚，把那条重新标 |

第三种谁都会碰到，不丢人。标准要写下来，就是为了这个。

## 真公司里是什么样

| 这里 | 生产环境 |
|---|---|
| 一个人，一小时 | 两个人各标同样的 50 条；要是经常不一致，说明标准还没写清楚 |
| 标一次 50 条 | 每隔几周标 50 条；评委或者给它的指令改过以后，一定要重标（{{#the_score_went_up}}） |
| 写报告的人看过数据 | 用这些数的人从没见过数据，所以永远要带上区间 |

## 你来改一处

如果按同样的比例，再独立标一批新回答，区间能窄多少？下面只估算这个变化。把原有标签复制一遍不会增加信息。
""",
        ),
        code("""
if "small model" in result:
    value, error = result["small model"]
    for times in (1, 2, 4):
        print(f"«labels|标签» × {times}: ± {100 * error / math.sqrt(times):.0f} «points|个点»")
else:
    print("«Finish both groups for the small model first.|先给小模型的两组都补上标签。»")
"""),
        md(
            """
Twice the work makes the range narrower by about 30%. For half the width you need four times as many labels. So before you start, ask how precise the answer has to be.

## Check yourself

1. Why were the 50 answers not simply drawn at random?
2. “The judge agrees with people in 80% of cases.” What do you have to ask?
3. The judge is too strict with the large model. Is the real difference between the two models larger or smaller than it says?
4. “The model that answers can also be the judge. That saves us a server.” What do you say?

<details><summary>Answers</summary>

1. The large model has only 10 answers that the judge failed. In a random draw you might see two of them and could say nothing about that group.
2. On which mixture of answers? If 95% are right, a judge that always says “right” reaches 95%. Ask for agreement on the passed ones and on the failed ones separately.
3. You cannot tell without calculating. Of the large model's failed answers a bigger part was right (5 of 8, against 2 of 9), but the small model has many more failed answers (64 against 10). With the stand-in labels the small one gains 15 points and the large one 8, so the gap shrinks from 54 points to 47.
4. Nobody should mark their own homework. A model likes its own way of writing, and what it did not know while answering, it does not know while judging. A smaller judge from another family costs little. Whichever you take, first compare it with labels from people.

</details>
""",
            """
多干一倍的活，区间只窄三成。想窄一半，标签要四倍。所以动手之前先问清楚：答案要精确到什么程度？

## 自测

1. 这 50 条为什么不直接随机抽？
2. “评委和人有 80% 的时候一致。”你得追问什么？
3. 评委对大模型偏严。两个模型真正的差距，比它说的大还是小？
4. “答题的模型自己也能当评委，省一台服务器。”你怎么说？

<details><summary>答案</summary>

1. 大模型被判错的只有 10 条。随机抽可能只碰到两条，这一堆就什么也说不了。
2. 在什么样的样本上？要是 95% 的回答本来就对，一个永远说“对”的评委也有 95%。要分开问：它判对的里面有几成一致，它判错的里面有几成一致。
3. 不算不知道。大模型被判错的那些里，其实答对的占比更大（8 条里 5 条，小模型是 9 条里 2 条）；可是小模型被判错的条数多得多（64 条对 10 条）。用这里的替身标签来算，小模型提了 15 个点，大模型提了 8 个点，差距从 54 个点缩到 47 个点。
4. 自己的作业不能自己批。模型偏爱自己的写法；答题时不知道的事，判分时照样不知道。换一个别家的小评委，花不了多少钱。不管用哪个，都得先和人标的结果对一遍。

</details>
""",
        ),
        *exercise(
            (
                """
Why does everybody quote kappa and not simply the agreement? Write it yourself and see. `kappa(yours, judges)` gets two lists of `True` and `False`, one entry for each answer.

1. `agree`: the share of places where both lists say the same
2. `by_luck`: how often two people with these habits agree by accident: both say “right” (share of `True` in one list times the share in the other), or both say “wrong”
3. kappa = (agree − by_luck) / (1 − by_luck)
""",
                """
为什么大家报的都是 kappa，而不直接说一致率？自己写一遍就明白了。`kappa(yours, judges)` 收到两个列表，里面都是 `True` 和 `False`，一条回答一个。

1. `agree`：两个列表说法相同的位置，占多少
2. `by_luck`：两个人各按自己的习惯瞎猜，碰巧一致的比例：都说“对”（一边 `True` 的比例乘以另一边的），或者都说“错”
3. kappa =（agree − by_luck）/（1 − by_luck）
""",
            ),
            """
def kappa(yours, judges):
    # «your lines go here|你的代码写在这里»
    return 0.0
""",
            """
careful = [True] * 5 + [False] * 5
lazy = [True] * 10                                          # «a judge who always says “right”|一个永远说“对”的评委»
mostly_right = [True] * 9 + [False]
print("✓" if kappa(careful, careful) == 1 else "✗", "«the same list twice|同一个列表比自己»:", kappa(careful, careful))
one_different = [True] * 4 + [False] * 6
print("✓" if abs(kappa(careful, one_different) - 0.8) < 0.01 else "✗", "«one different of ten|十条里差一条»:", round(kappa(careful, one_different), 2))
print("«the lazy judge agrees in 90% of cases, and its kappa is|懒评委有 90% 判得一样，它的 kappa 是»", round(kappa(mostly_right, lazy), 2))
""",
            """
def kappa(yours, judges):
    n = len(yours)
    agree = sum(a == b for a, b in zip(yours, judges)) / n
    you_right, judge_right = sum(yours) / n, sum(judges) / n
    by_luck = you_right * judge_right + (1 - you_right) * (1 - judge_right)
    return (agree - by_luck) / (1 - by_luck)
""",
        ),
        md(
            """
## What you say in tomorrow's stand-up

> A model had graded our two agents, 33% against 87%. Before reporting that, I graded fifty of the answers myself, without knowing who wrote them or what the judge had said. I drew them evenly from four groups: each model, passed and failed. Then I used my labels to correct the judge's numbers. The corrected ones come with a range, and its width depends on how many answers a *person* read.
> I also read each disagreement. Sometimes the judge was wrong, sometimes the reference answer, and sometimes my own rule was unclear.
""",
            """
## 明天站会上怎么说

> 一个模型给我们的两个 agent 打了分，33% 对 87%。写进报告之前，我自己判了其中 50 条，不知道是谁写的，也不知道评委怎么判。这 50 条是从四堆里平均抽的：两个模型，各分判对和判错。然后用我的标签去改正评委的数。
> 改正以后的数带着区间，区间多宽，看**人**读了多少条。每条不一致我都读了：有的是评委错，有的是参考答案错，还有的是我自己的标准没写清楚。
""",
        ),
    ],
    cards=[
        Card(
            ("What is an LLM judge, and what is it bad at?", "什么是大模型评委？它有什么毛病？"),
            (
                "A model that grades another model's answers. Cheap and tireless, but it likes long answers and its own style, and it makes mistakes in one direction. So compare it with people first.",
                "用一个模型给另一个模型的回答打分。便宜，不会累；可是偏爱长回答、偏爱自己的风格，而且错得有偏向。所以先和人比一比。",
            ),
        ),
        Card(
            ("What does kappa say that agreement does not?", "kappa 比一致率多说明了什么？"),
            (
                "It removes luck: (agreement − luck) / (1 − luck). A judge who always says “right” can agree in 90% of cases and have a kappa of 0.",
                "它去掉了碰巧：（一致率 − 碰巧）/（1 − 碰巧）。一个永远说“对”的评委，一致率可以有 90%，kappa 却是 0。",
            ),
        ),
        Card(
            ("How do you correct the score of a judge?", "评委的分数怎么改正？"),
            (
                "Label a sample from each group it made (“right”, “wrong”), and weight the groups back to their real size. Report the corrected number with its range.",
                "从它判“对”和判“错”的两堆里各抽一些来标，再按两堆真实的大小加权。汇报改正后的数，连同区间。",
            ),
        ),
        Card(
            ("You want half the uncertainty. How many labels more?", "想让误差减半，要多标多少？"),
            ("Four times as many. Uncertainty shrinks with the square root of the number of labels.", "四倍。误差随标签数的平方根缩小。"),
        ),
        Card(
            ("What comes before the first label?", "标第一条之前，先做什么？"),
            (
                "A written rule with examples. When two people disagree, usually the rule is unclear and not the people.",
                "先把规则写下来，配上例子。两个人标得不一样，多半是规则没写清楚，不是人的问题。",
            ),
        ),
    ],
    review=Review(
        title=("Judge 400 answers a day, not all of them", "评委每天只评 400 条"),
        says=(
            "The judge costs nearly as much as the agent. Of about 5,000 answers a day it now reads 400, drawn at random.",
            "评委花的钱快赶上 agent 了。每天大约 5,000 条回答，以后随机抽 400 条给它评。",
        ),
        diff="""
-for answer in answers_of_today:
+for answer in random.sample(answers_of_today, 400):
     grade(answer)
""",
        answer=(
            "Randomly sampling 400 answers gives a rough 95% margin of about five percentage points for one rate. For 2,800 independent answers it's about two points. Neither number guarantees we can detect a small change between weeks. Sample across the day and keep running cheap safety checks on every answer. Rare failures are easy to miss in a sample.",
            "每天随机抽 400 条，估计一个比例时，95% 误差范围粗略算是上下 5 个百分点。一周 2,800 条如果相互独立，约为上下 2 个百分点。这两个数都不能保证看得出相邻两周的小变化。抽样得覆盖全天，不能只取最早的 400 条。低成本的安全检查还要每条都做，罕见问题很容易抽不到。",
        ),
        approve=True,
    ),
    source=(
        "Questions and reference answers: NVIDIA Nemotron-RL-Agentic-Finance (OpenMDW 1.1), 100 held-out tasks. Answers of the fine-tuned Qwen3.5-4B and of Muse Glimmer 1.5 30B, graded by Gemma 4 31B on 2026-12-22. The 612 runs of step 1 are those of the untrained small model.",
        "题目和参考答案来自 NVIDIA 的 Nemotron-RL-Agentic-Finance（OpenMDW 1.1），留出的 100 道。回答来自微调后的 Qwen3.5-4B 和 30B 的 Muse Glimmer 1.5，2026-12-22 由 Gemma 4 31B 判分。第 1 步的 612 次运行是没训练过的小模型跑的。",
    ),
    notebooks=["11_judges", "14_answer_keys"],
)
