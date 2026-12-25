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
                "Nobody has time to read 200 long answers, so a model graded them. It says 33% right for our small model and 87% for the large one. Before that goes into a decision I want to know how far we can trust it. Could you grade fifty of them yourself?",
                "200 个长回答没人有空读，所以让一个模型来判。它说，我们的小模型对了 33%，大模型 87%。拿它做决定之前，我想知道能信几成。你能亲手判其中 50 条吗？",
            ),
        ),
        Message("priya", "9:30", ("If a model checks a model, who checks the checker? I need that in writing.", "模型检查模型，那谁来检查检查的人？这一条我要书面的。")),
    ],
    cells=[
        md(
            """
## The situation

Two models answered 100 hard research questions. Reading 200 long answers takes days, so a third model did the grading: an {{llm-judge}}. It says that the small model got 33% right and the large one 87%.

(The small one is the trained model from {{#read_the_failures_first}}. There it had 117 of 177 right, but 93 of those 117 were questions that only ask for one reported figure. The 100 here are all of the hard kind.)

You are asked to put these numbers into a report. But the judge is a model too. Has anyone ever checked **the judge**?

There is only one way: a person reads some of the answers. That is slow work, so it matters which ones you read and what you do with the result.

## Step 1 · What is worth reading?

First a different question: how do you find mistakes quickly? Here are 612 runs of the small model from before its training, and you have time to read 100. Read at random, or pick the suspicious ones? The outcome of all 612 is known, so both ways can be compared. A program can see some warning signs without understanding anything:
""",
            """
## 场景

两个模型答了 100 道难的研究题。200 条长长的回答，读完要好几天，所以让第三个模型来判：一个{{llm-judge|模型评委}}。它说，小模型对了 33%，大模型对了 87%。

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

Fifty answers take about an hour. The first 20 are enough to continue; the ranges will just be wider.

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

50 条大约一小时。标完前 20 条就可以往下走，只是后面的区间会宽一些。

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
Until you have labelled, the notebook uses an {{answer-key}} as a stand-in. It is not a person, but it does not depend on the judge either, and it exists for 36 of the 50. Come back with your own labels and run the cells again: all numbers below will change.

## Step 3 · The judge against you
""",
            """
在你标完之前，notebook 先拿{{answer-key|答案键}}代替。它不是人，但和评委互不相干，50 条里有 36 条能用。等你标完，把下面几格重新运行一遍，数字全都会变。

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
agree = (both[True, True] + both[False, False]) / n

# «Two people who only toss coins also agree now and then. Kappa takes that part away.|两个只会抛硬币的人，也有碰巧一致的时候。kappa 把这部分去掉。»
you_say_right = sum(used.values()) / n
judge_says_right = sum(items[i]["judge"] for i in used) / n
by_luck = you_say_right * judge_says_right + (1 - you_say_right) * (1 - judge_says_right)
kappa = (agree - by_luck) / (1 - by_luck)
print(f"\\n«agreement|一致率»: {agree:.0%}   kappa: {kappa:.2f}")
"""),
        md(
            """
{{agreement-kappa}} takes out what would happen by luck. Two graders who both say “right” most of the time agree often without reading anything.

**Do not write this agreement into the report.** The sample was mixed on purpose, half passed and half failed, and real traffic is not. What can be carried over is agreement *within each group*:
""",
            """
{{agreement-kappa|kappa}} 把碰巧一致的部分扣掉了。两个判分的人，要是都习惯多说“对”，什么都不读也会经常一致。

**别把这个一致率写进报告。** 这个样本是故意调成一半对、一半错的，真实的流量不是这样。能带走的，是**每一堆里面**的一致率：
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

For the small model, 31 of 95 answers were passed and 64 failed. If you call 9 of 9 passed ones right, and 2 of 9 failed ones:

$$\\frac{31}{95} \\times \\frac{9}{9} + \\frac{64}{95} \\times \\frac{2}{9} = 0.33 + 0.15 = 48\\%$$

Two answers changed the result by 15 points, because they stand for a group of 64. That is also why the range is so wide.
""",
            """
看评委判错的那几堆。照标签来看，里面有些其实是对的。真是这样的话，评委就偏严，而且对两个模型严得不一样。（是不是真的这样，第 5 步见分晓。）

## 第 4 步 · 把数字改正过来

真正有用的在这里。评委便宜，**全部**回答都判过了。你仔细，但只判了一小部分。两样合在一起：

$$\\text{share right} = \\sum_{\\text{verdict}} (\\text{share of answers with this verdict}) \\times (\\text{how often you call them right})$$

也就是：每一堆占多少，乘上这一堆里你判对的比例，再加起来。小模型的 95 条里，评委判对 31 条、判错 64 条。假如判对的 9 条你全认可，判错的 9 条里你平反了 2 条：

$$\\frac{31}{95} \\times \\frac{9}{9} + \\frac{64}{95} \\times \\frac{2}{9} = 0.33 + 0.15 = 48\\%$$

两条回答就让结果变了 15 个点，因为它们代表的是 64 条那一堆。区间那么宽，也是这个原因。
""",
        ),
        code("""
import math

result = {}                                                 # «model -> (corrected share, how far it may be off)|模型 -> （改正后的比例，可能差多少）»
for model in ("small model", "large model"):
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
The two lines with `variance` and `error` say how far the number may be off. When a share p is measured on n labels, `p * (1 - p) / n` is the square of the usual miss. Take the root, multiply it by 1.96, and in 95 of 100 cases the miss is smaller than that. You need not remember the formula, only what stands in it: the number of answers that *you* have read.

A cheap grader for everything, a careful one for a few, and the careful one's findings used to correct the cheap one: statisticians have done this for a long time and call it a *stratified estimate*. In talk about AI you will hear a newer name for the wider idea, *prediction-powered inference*.

**What goes into the report is the corrected number with its range.** The range depends on how many answers *you* read. The judge may grade ten thousand more; it will not get narrower.

## Step 5 · Read every disagreement

They are the most valuable part of the whole exercise.
""",
            """
带 `variance` 和 `error` 的那两行，算的是这个数可能偏多远。用 n 条标签去量一个比例 p，通常会偏一点，偏的平方大约是 `p * (1 - p) / n`；开方，再乘 1.96，100 次里有 95 次偏不出这个范围。公式不用背，记住里面有什么就行：**你**读过的条数。

便宜的判全部，仔细的判一小部分，再用仔细的那份去纠正便宜的那份：统计学里早就这么做了，叫**分层估计**。做 AI 评测的人说起这一类办法，常用一个新一点的名字：prediction-powered inference。

**写进报告的，是改正以后的数，带上区间。** 区间多宽，看**你**读了多少条。评委再多判一万条，它也不会变窄。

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

What if you had read twice as many? Pretend that every label counts double, and look at the range. By how much does it shrink?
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

要是多读一倍呢？假装每条标签都算两条，看看区间。它会窄多少？
""",
        ),
        code("""
value, error = result["small model"]
for times in (1, 2, 4):
    print(f"«labels|标签» × {times}: ± {100 * error / math.sqrt(times):.0f} «points|个点»")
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
            "To know a share, it matters how many answers are read, and hardly how many there are. With 400 drawn *at random*, chance moves the result by about 5 points at most, up or down. Over a week that makes 2,800, and less than 2 points: enough to see whether we are getting better or worse. Two remarks. The word that counts is *random*; the first 400 of a day would only be the early birds. And the checks that are plain code cost nothing, so they go on reading every answer, because a rare disaster is seldom in a sample.",
            "想知道一个比例，要紧的是读了多少条，一共有多少条几乎没关系。**随机**抽 400 条，运气最多让结果上下差 5 个点左右；一个星期攒到 2,800 条，就不到 2 个点了，够看出我们是在变好还是变差。两点提醒：要紧的是“随机”，要是只取每天最早的 400 条，评到的就全是早起的客户；另外，纯代码做的检查不花钱，还是每一条都要过，因为罕见的大祸多半抽不到。",
        ),
        approve=True,
    ),
    source=(
        "Questions and reference answers: NVIDIA Nemotron-RL-Agentic-Finance (OpenMDW 1.1), 100 held-out tasks. Answers of the fine-tuned Qwen3.5-4B and of Muse Glimmer 1.5 30B, graded by Gemma 4 31B on 2026-12-22. The 612 runs of step 1 are those of the untrained small model.",
        "题目和参考答案来自 NVIDIA 的 Nemotron-RL-Agentic-Finance（OpenMDW 1.1），留出的 100 道。回答来自微调后的 Qwen3.5-4B 和 30B 的 Muse Glimmer 1.5，2026-12-22 由 Gemma 4 31B 判分。第 1 步的 612 次运行是没训练过的小模型跑的。",
    ),
    notebooks=["11_judges", "14_answer_keys"],
)
