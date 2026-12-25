"""21 right answers out of 177, and why the first remedy was not training."""

from kit import Card, Day, Message, Review, code, exercise, md

DAY = Day(
    slug="read_the_failures_first",
    title=("Read the failures first", "先读失败，再想办法"),
    goal=(
        "A model gets 21 of 177 questions right. Find out why before you try to make the model better.",
        "一个模型 177 道题只对 21 道。先查清楚为什么，再去想怎么让模型变强。",
    ),
    topics="error analysis · harness · tool errors · answer keys",
    asked=("Tell me about a time when you made an agent better.", "讲一次你把 agent 变好的经历。"),
    minutes=65,
    real=("Everything: 531 real runs of a real 4B model, shortened for reading", "全是真的：真的 4B 模型跑的 531 次，为了好读截短了"),
    words=["harness", "step-limit", "tool", "fine-tuning", "answer-key", "paired", "teacher-student"],
    inbox=[
        Message(
            "sofia",
            "8:58",
            (
                "The research agent gets **21 of 177** questions right. The supplier says: buy the bigger model. Their offer ends on Friday.",
                "研究 agent 的 **177 道题只对了 21 道**。供应商说：换更大的模型就好。优惠周五截止。",
            ),
        ),
        Message("mei", "9:04", ("Read twenty failures before lunch. After that we talk about models.", "午饭前先读二十个失败的例子。读完再谈模型。")),
    ],
    cells=[
        md(
            """
## The situation

The research assistant runs on a small model, Qwen3.5-4B. It gets 177 questions about companies and has five tools: search filings, save one, read in it, look up reported figures, calculate. When it knows the answer it must call `submit_final_result`.

The result of the first test: **21 right answers.** A large model with the same tools gets about 140.

The obvious conclusion is “the small model is too weak, let's {{fine-tuning|train}} it”. That takes days and a graphics card. Before you order one, spend an hour reading.
""",
            """
## 场景

研究助手用的是一个小模型，Qwen3.5-4B。给它 177 道关于公司的题，和五个工具：搜财报、存一份、在里面查、查公司上报的数据、计算。知道答案以后，它必须调用 `submit_final_result` 来提交。

第一次考试的结果：**答对 21 道。** 用同样工具的大模型，能对 140 道左右。

最容易得出的结论是：“小模型太弱，拿去{{fine-tuning|训练}}吧。”那要好几天，还要显卡。在下单租显卡之前，先花一个小时读一读。
""",
        ),
        md(
            """
## Step 1 · How did the runs end?

Not “right or wrong”, but *how they ended*. This is the first table to make for any agent.
""",
            """
## 第 1 步 · 每次是怎么结束的？

先不看“对还是错”，看**怎么结束的**。不管什么 agent，第一张该做的就是这张表。
""",
        ),
        code("""
from collections import Counter

from tradeassist.notebook import excerpt, load, table

runs = load("three_versions.jsonl.gz")                      # «531 dictionaries: version, id, question, end, tokens, steps|531 个字典：version 版本，question 问题，end 怎么结束的，steps 每一步»
names = {
    "right": "«right|答对»",
    "submitted, wrong": "«submitted, but wrong|交了，但是错»",
    "never submitted": "«stopped without submitting|没交就停了»",
    "ran out of steps": "«used up its 24 steps|24 步用完了»",
    "conversation too long": "«conversation too long for the model|对话太长，模型装不下»",
}

def endings(some_runs):
    \"\"\"«How many runs ended in each of the five ways.|五种结束方式，各有几次。»\"\"\"
    count = Counter(run["end"] for run in some_runs)
    return [count[end] for end in names]

first = [run for run in runs if run["version"] == "first tools"]
rows = list(zip(names.values(), endings(first)))
table(["«how it ended|怎么结束的»", "«runs|次数»"], rows, ["good", "", "look", "look", ""])
"""),
        md(
            """
Look at the two yellow rows. In 139 of 177 cases the model was not wrong. It **handed in nothing**. Only 12 times did it hand in a wrong answer. So the question is not “why does it know so little?” but “why does it not finish?”

## Step 2 · Read one that ran out of steps
""",
            """
看黄色的两行。177 次里有 139 次，不是答错了，而是**什么都没交上来**。真正交上来又错了的，只有 12 次。所以要问的不是“它为什么懂得这么少”，而是“它为什么做不完”。

## 第 2 步 · 读一次“步数用完”的
""",
        ),
        code("""
BAD = "must name a stored document"

def bad_messages(run):
    \"\"\"«How often this error message came back.|这条报错出现了几次。»\"\"\"
    return sum(step[0] == "result" and BAD in step[1] for step in run["steps"])

out_of_steps = [run for run in first if run["end"] == "ran out of steps"]
stuck = max(out_of_steps, key=bad_messages)                 # «the run that met the message most often|碰到这条报错最多的那一次»
print("Q:", stuck["question"][:300])
print("«the same error, times|同一条报错，次数»:", bad_messages(stuck))

def show(steps):
    rows, colors = [], []
    for step in steps:
        if step[0] == "call":                               # «["call", tool, arguments]|["call", 工具, 参数]»
            rows.append(["«model|模型»", f"{step[1]}  {step[2]}"])
        elif step[0] == "result":                           # «["result", text]|["result", 返回的文字]»
            rows.append(["«tool|工具»", step[1]])
        else:                                               # «["said", text]|["said", 说的话]»
            rows.append(["«model says|模型说»", step[1]])
        colors.append("bad" if BAD in rows[-1][1] else "")
    return table(["", ""], rows, colors)

begin = next(i for i, step in enumerate(stuck["steps"]) if step[0] == "result" and BAD in step[1])
show(stuck["steps"][begin - 1:begin + 7])
"""),
        md(
            """
The model wants to read in a document. The tool answers: *“the prompt must name a stored document as {{!key}}”*. The model tries again with the same words. The same message comes back. And again, until the steps are used up.

Read the message once more, as if you knew nothing. Which names are allowed? What would a correct call look like? It does not say. You know it, because you wrote the tool: each saved document has a short name, its *key*, and to read in it the prompt must contain that key in double curly brackets. The model can only guess.

Is that really the cause? There is a nice piece of evidence. In another run a *different* error happened to list the names. Look at what the model does right after it:
""",
            """
模型想在一份文件里查东西。工具回答：*“the prompt must name a stored document as {{!key}}”*（提示里必须以 {{!key}} 的形式写出一份已存文件的名字）。模型用同样的话又试了一次，还是同一条报错。再试，再错，直到步数用完。

再读一遍这条报错，假装自己什么都不知道。能用的名字有哪些？正确的写法长什么样？它没说。你知道，因为工具是你写的：每份存下来的文件都有一个短名字，叫 key；想在哪份里查，就得把它的 key 用双花括号括起来，写进提示里。模型只能靠猜。

真的是因为这个吗？有个很好的证据。在另一次运行里，碰巧出来了**另一条**报错，它把名字列了出来。看看模型紧接着做了什么：
""",
        ),
        code("""
other = next(run for run in first if run["id"] == "xbrl:lookup:HD:2025-02-02")
at = next(i for i, step in enumerate(other["steps"]) if step[0] == "result" and "saved keys" in step[1])
show(other["steps"][at - 3:at + 3])
"""),
        md(
            """
As soon as the message names the document, `hd_10k_2024`, the next call is right. Nothing was wrong with the model here. It was missing one piece of information, and the tool had it.

Two cases are still only stories. How common is it?
""",
            """
报错里一出现文件名 `hd_10k_2024`，下一次调用就对了。毛病不在模型身上：它只是少了一条信息，而这条信息就在工具手里。

两个例子还只是故事。它有多常见？
""",
        ),
        code("""
messages = Counter()
for run in first:
    for step in run["steps"]:
        if step[0] == "result":
            messages[step[1][:95]] += 1                     # «the first 95 characters are enough to recognise a message|前 95 个字符，足够认出是哪条了»
table(["«what the tools said most often|工具最常说的话»", "«times|次数»"], messages.most_common(4), ["bad", "bad", "bad", ""])
"""),
        md(
            """
More than a thousand times the same unhelpful sentence. And 690 times `[]`: an empty list, the tool's way of saying “I found nothing”, without a word about what there *is*.

## Step 3 · Read one that stopped without submitting
""",
            """
同一句没用的话，说了一千多次。还有 690 次 `[]`：一个空列表，意思是“什么都没找到”，至于库里**有什么**，一个字没提。

## 第 3 步 · 读一次“没交就停了”的
""",
        ),
        code("""
silent = [run for run in first if run["end"] == "never submitted"]
had_it = [run for run in silent if run["last words were right"]]
example = min(had_it, key=lambda run: len(run["steps"]))    # «the shortest of them|里面最短的一次»
print("Q:", example["question"])
print("«its last message|它最后说的话»:", example["last words"][:330])
"""),
        md(
            """
The answer is right! The model said it in plain text and stopped. But only `submit_final_result` counts, so it was marked as a failure. How often did that happen?
""",
            """
答案是对的！模型用普通的话说了出来，然后就停了。可是只有 `submit_final_result` 才算数，所以记成了失败。这种事有多少次？
""",
        ),
        code("""
print("«stopped without submitting|没交就停了»:", len(silent))
print("«and the right value was in the last message|最后那句话里其实有正确的数»:", len(had_it))
"""),
        md(
            """
**45 right answers were lost at the counter.** That is more than twice as many as were counted as right.

(One caution: an {{answer-key}} in code found the right value somewhere in those messages. A few may be there by accident.)

So far nobody has touched the model. Everything we have found is in the code around it, the {{harness}}:

| What we saw | Repair |
|---|---|
| an error message that does not say what to do | name the saved documents and show an example |
| `[]` | say what is there: “For HD there are: 10-K (7, filed 2019 to 2025) …” |
| the same call again and again | add a note: “you have made this exact call 3 times and the result does not change” |
| the answer in plain text | remind once: “call submit_final_result now” |

Here is the new error message in the code:
""",
            """
**45 个正确答案，丢在了交卷的那一步。** 是算作答对的两倍还多。

（提醒一句：这是代码拿{{answer-key|答案键}}在那些话里找到了正确的数，个别可能是碰巧。）

到现在为止，谁都没碰过模型。找到的几个毛病，全在它外面的代码里，也就是{{harness|外围代码}}：

| 看到的 | 怎么修 |
|---|---|
| 报错没说该怎么办 | 把已存文件的名字列出来，再给一个例子 |
| `[]` | 说清楚有什么：“For HD there are: 10-K (7, filed 2019 to 2025) …” |
| 同一个调用反复发 | 加一句提醒：“这个调用你已经发过 3 次，结果不会变” |
| 答案写成了普通的话 | 提醒一次：“现在请调用 submit_final_result” |

新的报错在代码里是这样的：
""",
        ),
        code("""
from tradeassist.research import tools

print(excerpt(tools, "if not keys:  # say what", "unknown = ["))
"""),
        md(
            """
## Step 4 · Run it again

Same model, not a single number in it changed. Same 177 questions. Only the tools are repaired.
""",
            """
## 第 4 步 · 再考一次

还是同一个模型，里面一个数字都没动。还是那 177 道题。只修了工具。
""",
        ),
        code("""
versions = {
    "first tools": "«first tools|最初的工具»",
    "repaired tools": "«repaired tools|修好的工具»",
    "repaired tools + training": "«repaired tools + training|修好的工具 + 训练»",
}
columns = []
for version in versions:
    columns.append(endings([run for run in runs if run["version"] == version]))

rows = []
for i, name in enumerate(names.values()):
    rows.append([name] + [column[i] for column in columns])
table(["«how it ended|怎么结束的»", *versions.values()], rows, ["good", "", "", "", ""])
"""),
        md(
            """
From 21 to **109**, by changing some sentences and adding a reminder.

Only after that was the model trained, on 1,111 good conversations of a large {{teacher-student|teacher model}}. Is the third column better than the second? Both answered the same questions, so compare them one by one:
""",
            """
从 21 到 **109**，只是改了几句话、加了一个提醒。

在这之后才训练模型，用的是大的{{teacher-student|老师模型}} 1,111 段做得好的对话。第三列比第二列好吗？答的是同一批题，那就一题一题比：
""",
        ),
        code("""
from statistics import mean

from tradeassist.rag.metrics import paired

def right(version):
    \"\"\"«{question: 1.0 if this version got it right, else 0.0}|{问题: 这个版本答对了就是 1.0，否则 0.0}»\"\"\"
    return {run["id"]: float(run["end"] == "right") for run in runs if run["version"] == version}

for after, before in [("repaired tools", "first tools"), ("repaired tools + training", "repaired tools")]:
    p = paired(right(after), right(before))
    points = f"{100 * p['mean_diff']:+.1f} [{100 * p['ci_low']:+.1f}, {100 * p['ci_high']:+.1f}]"
    print(f"{versions[after]} − {versions[before]}: {points}, «better|变好» {p['wins']}, «worse|变差» {p['losses']}")

for version, name in versions.items():
    tokens = [run["tokens"] for run in runs if run["version"] == version]
    print(f"{name}: {mean(tokens):,.0f} «tokens per question|个 token，每题»")
"""),
        md(
            """
- **Repairing the tools: +50 points.** No doubt possible.
- **Training on top: +4.5 points**, and the {{confidence-interval|interval}}, the range in which the true gain probably lies, still contains zero. Probably better, not proven. What training did clearly buy is in the last lines: less than half the {{token|tokens}}, because the model stopped wandering about.

Had we trained first, the model would have learned to live with a bad error message. And we would have written in the report: “training raised the result from 21 to 117”.
""",
            """
- **修工具：涨 50 个点。** 毫无疑问。
- **再加训练：涨 4.5 个点**，而且{{confidence-interval|区间}}（真正的涨幅多半落在这个范围里）还包含零。多半变好了，但不能下结论。训练真正换来的写在最后几行：{{token}} 不到一半，因为模型不再乱转了。

要是先去训练，模型学会的就是怎么和一句糟糕的报错共处。报告上还会写着：“训练让成绩从 21 升到了 117。”
""",
        ),
        md(
            """
## Step 5 · Is the key right?

In the third column, 55 answers were handed in and marked wrong. Before you read them as mistakes of the model, ask one quick question: **where do two versions give the same answer, and the {{answer-key}} says something else?** Two people who make a mistake seldom make the same one.

You can check that for 100 of the questions. Those we made ourselves, with a program: it takes figures that companies have filed, writes the question and works out the right answer.
""",
            """
## 第 5 步 · 答案键就一定对吗？

第三列里，有 55 个答案交了上来，却被判错。先别急着全算在模型头上，问一句：**有没有这样的题，两个版本答得一样，却和{{answer-key|答案键}}对不上？** 两个人各自做错，很少会错成一样。

有 100 道题可以这样查。它们是我们自己出的，用一个程序：拿公司上报的数字，写成题目，再算出正确答案。
""",
        ),
        code("""
import re

def figures(text):
    \"\"\"«The percentages and the billions in a text, each of them once.|一段话里的百分比和“多少 billion”，每个只留一次。»\"\"\"
    return sorted(set(re.findall(r"-?\\d+\\.\\d\\d%|\\$\\d+\\.\\d\\d billion", text)))

runs_of = {}                                                # «{question: {version: run}}|{题目: {版本: 运行}}»
for run in runs:
    if "key" in run:                                        # «our own 100 questions carry their key|我们自己出的 100 道题，带着答案键»
        runs_of.setdefault(run["id"], {})[run["version"]] = run

suspects = []
for by_version in runs_of.values():
    before, after = by_version["repaired tools"], by_version["repaired tools + training"]
    both_wrong = before["end"] == after["end"] == "submitted, wrong"
    if both_wrong and figures(before["answer"]) == figures(after["answer"]):
        suspects.append(after)

rows = [[run["question"], run["key"], ", ".join(figures(run["answer"]))] for run in suspects]
table(["«question|题目»", "«our key|我们的答案键»", "«both versions say|两个版本都说»"], rows)
"""),
        md(
            """
Five questions, and every time the two versions agree to the second decimal. Who is right, they or the key? There is only one way to find out: open the reports. These are the lines that decide it, copied from the five annual reports.
""",
            """
五道题，两个版本每次都一致到小数点后两位。到底谁对，是它们，还是答案键？只有一个办法：翻开年报。下面是从五份年报里抄下来的、能定案的几行。
""",
        ),
        code("""
reports = load("two_against_the_key.json")                  # «{question: lines of the annual report}|{题目: 年报里的几行}»
for run in suspects:
    print(run["question"])
    print("   «key|答案键»:", run["key"], "   «both versions|两个版本»:", ", ".join(figures(run["answer"])))
    for label, *numbers in reports[run["id"]]:
        print(f"      {label:52}" + "".join(f"{number:>13}" for number in numbers))
    print()
"""),
        md(
            """
Work out one or two of them by hand before you open this.

<details><summary>Who is right?</summary>

**Four times the key is wrong.** Berkshire (BRK-B), Walmart, Wyndham (WH) and American Water (AWK) file two figures: their *total* revenue, and the part of it that comes from contracts with customers. The question asks for the total. Our program took the first figure it found, and that was the part. The model was right.

**Once the model is wrong.** VSE (VSEC): “pro forma” means “as if”. That line imagines that VSE had bought another company two years earlier than it did. Both versions took it, although the right table stood just above it.

</details>

So agreement is a hint and not a proof. These two versions are the same small model, after all, and can stumble over the same table. But it tells you *where to look*: five questions out of 177, and four of them show a mistake in the exam itself.

The repair is one function. Of two figures for the same year, the larger one is the total:
""",
            """
先自己动手算一两道，再点开看。

<details><summary>到底谁对？</summary>

**四次是答案键错了。** 伯克希尔（BRK-B）、沃尔玛、温德姆（WH）和美国水务（AWK）都报了两个数：**总**营收，和其中来自客户合同的那一部分。题目问的是总数，我们的程序却拿了它碰到的第一个数，也就是那一部分。模型是对的。

**一次是模型错了。** VSE（VSEC）：“pro forma”的意思是“假设”。那一行假设 VSE 早两年就买下了另一家公司。两个版本都抄了这一行，而正确的那张表就在它上面。

</details>

所以，答得一致只是线索，不是证明：这两个版本毕竟是同一个小模型，会在同一张表上绊倒。但它告诉你**该看哪里**：177 道题里只看五道，就有四道露出了考卷自己的错。

要改的只有一个函数。同一年报了两个数，大的那个才是总数：
""",
        ),
        code("""
from tradeassist.research import xbrl_questions

print(excerpt(xbrl_questions, "def _revenue", "if _growth(found[1]) is None"))
"""),
        md(
            """
Now mark every version again. No model has to run; the answers are on file.
""",
            """
然后把每个版本重新判一遍。不用再跑模型，答案都存着。
""",
        ),
        code("""
right_now = {                                               # «question: the figure that a right answer must contain|题目：答对的话，里面一定有的那个数»
    "xbrl:lookup:BRK-B:2025-12-31": "$371.44 billion",
    "xbrl:compare:C:WMT:2025-04-07": "5.07%",
    "xbrl:yoy:WH:2024-12-31": "0.79%",
    "xbrl:yoy:AWK:2024-12-31": "10.63%",
}
for version, name in versions.items():
    mine = [run for run in runs if run["version"] == version]
    old = sum(run["end"] == "right" for run in mine)
    more = sum(right_now[run["id"]] in run.get("answer", "") for run in mine if run["id"] in right_now)
    print(f"{name}: {old} → {old + more}")
"""),
        md(
            """
All three go up, and the gaps between them stay almost as they were. That is what the *same questions* are good for: a mistake in the exam hits every version.

In a company you would now throw the old numbers away. This tutorial keeps them, because the later experiments were marked with the old key as well, and their results are saved that way. Where you read “117 of 177” on another day, it would be 121 with the repaired key.

## Step 6 · What is left?

The third column has a new problem: **55 submitted answers are marked wrong**, 51 without our own four, against 12 at the start. The trained model nearly always finishes. When it does not know, it hands in something anyway. {{^did_it_make_that_up}} and {{#be_the_judge}} are about that.

That is normal. You remove the largest cause, and the next one becomes visible. Then you read again.

## In a real company

| Here | In production |
|---|---|
| 177 questions with known answers | a list of a few hundred real cases that you keep and extend with each new kind of failure |
| we read a handful and counted the rest | the same. Read 20 to 50 failed runs a week, give each a short label, count the labels, repair the most frequent one |
| four of our own 100 keys were wrong | keys written by people have mistakes too. Read a sample of them before the first exam, and look again wherever versions agree with each other and not with the key |
| one model | when you change to another model, read again: it stumbles over other sentences |
""",
            """
三个版本都涨了，彼此的差距几乎没变。所以比较版本要用**同一批题**：考卷有错，大家一起吃亏。

在公司里，旧数字这时候就该作废了。这套教程里还留着，因为后面的实验也是用旧答案键判的，结果就是那样存下来的。以后哪天读到“177 道对了 117 道”，按修好的键算，是 121 道。

## 第 6 步 · 还剩什么？

第三列冒出了一个新问题：**交上来又被判错的有 55 条**（去掉我们自己的 4 条，是 51 条），一开始只有 12 条。训练过的模型几乎每次都会做完，不知道的时候也照样交一个。{{#did_it_make_that_up}}和{{#be_the_judge}}讲的就是这个。

这很正常。去掉了最大的原因，下一个才露出来，然后接着读。

## 真公司里是什么样

| 这里 | 生产环境 |
|---|---|
| 177 道有答案的题 | 留着几百个真实案例，每出现一种新的失败就加进去 |
| 读了几次，其余靠数 | 也一样。每周读 20 到 50 次失败的运行，每次贴一个短标签，数一数，先修最多的那种 |
| 自己出的 100 道题，4 道答案键是错的 | 人写的标准答案也会错。第一次考试之前先抽一些来读；以后只要几个版本答得一致、却和答案键对不上，就再回头查 |
| 一个模型 | 换了模型要重新读：它会在别的句子上绊倒 |
""",
        ),
        md(
            """
## Change one thing

Now you are the reader. The cell shows a failed run of the *repaired* version, chosen at random. Change the number and read five of them. Write down one short label for each, such as “wrong year” or “searches for a document that does not exist”.
""",
            """
## 你来改一处

轮到你来读了。下面这格从**修好工具**的那一版里随机挑一次失败的运行。换个数字，读五次。每次写一个短标签，比如“年份错了”“在找一份不存在的文件”。
""",
        ),
        code("""
import random

number = 1                                                  # «try 1 to 5|从 1 试到 5»
failed = [run for run in runs if run["version"] == "repaired tools" and run["end"] in ("ran out of steps", "submitted, wrong")]
run = random.Random(number).choice(failed)
print(names[run["end"]], "| Q:", run["question"][:250])
show(run["steps"][:12])
"""),
        md(
            """
## Check yourself

1. Why is “how did the runs end?” a better first question than “how many were right?”
2. A tool returns `[]`. Write a better answer for a search that found nothing.
3. The large model never stumbled over the bad error message. Was it still a fault of the tool?
4. Your team wants to train a model on conversations that were recorded with a broken tool. What do you say?
5. The key has been repaired. Why do you mark the *old* versions again too?

<details><summary>Answers</summary>

1. It points to a place in the code. “21 right” only tells you that something is wrong.
2. Say what was searched, what exists instead, and what to try: “No 8-K for HD. There are 7 annual reports (10-K) and 18 quarterly ones, filed 2019 to 2025.”
3. The large model hides the fault, the small one shows it. An error message that helps the weakest reader helps everybody, and it costs one line.
4. Repair the tool first and record again. Otherwise the model learns to work around our mistake, and that knowledge is worthless the day the tool is repaired.
5. Otherwise the next version gets four points for nothing, and you would take them for progress.

</details>
""",
            """
## 自测

1. 为什么先问“每次是怎么结束的”，比先问“对了多少”更好？
2. 一个工具返回 `[]`。替“什么都没搜到”写一条更好的回答。
3. 大模型从来没在那句糟糕的报错上绊倒过。这还算工具的毛病吗？
4. 团队想拿“工具坏着的时候”录下来的对话去训练模型。你怎么说？
5. 答案键修好了。为什么**旧**版本也要重新判一遍？

<details><summary>答案</summary>

1. 它指向代码里的某个地方。“对了 21 道”只告诉你有问题，没告诉你问题在哪。
2. 说清楚搜了什么、库里有什么、可以试什么：“HD 没有 8-K。有 7 份年报（10-K）和 18 份季报，提交日期从 2019 到 2025。”
3. 算。大模型替你把毛病盖住了，小模型让它露了出来。能帮到最弱的读者的报错，对谁都有好处，而且只要多写一行。
4. 先修工具，重新录。不然模型学会的是怎么绕过我们的错，工具一修好，这份本事就没用了。
5. 不然下一个版本白得四分，你还以为是进步。

</details>
""",
        ),
        *exercise(
            (
                """
A model that makes the same call again and again is going nowhere. Production systems watch for that. Write `longest_streak(run)`: how many times in a row did the model make *exactly* the same call?

Each step is a list. Calls look like `["call", "sec_filing_search", "{...}"]`; everything else you skip. Two lists are equal (`==`) when all their parts are.
""",
                """
同一个调用，模型一遍又一遍地发，说明它卡住了。线上系统会专门盯这个。写出 `longest_streak(run)`：**一模一样**的调用，最多连着出现了几次？

每一步是一个列表。调用长这样：`["call", "sec_filing_search", "{...}"]`，别的都跳过。两个列表里的东西全一样，用 `==` 比就是相等。
""",
            ),
            """
def longest_streak(run):
    longest = 0
    # «your lines go here|你的代码写在这里»
    return longest
""",
            """
streaks = [longest_streak(run) for run in first]
print("✓ «right: the longest is|对了，最长的是»" if max(streaks) == 25 else "«not yet|还不对»:", max(streaks))
print("«runs with five or more in a row|连着五次以上的有»:", sum(streak >= 5 for streak in streaks), "/", len(streaks))
""",
            """
def longest_streak(run):
    longest, current, last = 0, 0, None
    for step in run["steps"]:
        if step[0] != "call":
            continue
        current = current + 1 if step == last else 1
        last = step
        longest = max(longest, current)
    return longest
""",
        ),
        md(
            """
## What you say in tomorrow's stand-up

> A small model got 21 of 177 questions right. Before training it I looked at how the runs ended: in 139 nothing was handed in. I read a few. An error message didn't say what to do, so the model repeated the same call until its steps ran out. And in 45 runs it had the right answer and never pressed “submit”. I repaired the messages and added one
> reminder: 109 right, same model. Training after that added eight, but halved the cost. If I'd trained first, I would have given training the credit for all of it.
""",
            """
## 明天站会上怎么说

> 一个小模型，177 道题只对了 21 道。训练之前，我先看每次是怎么结束的：有 139 次什么都没交。挑了几次来读：有一句报错没说该怎么办，模型就反复发同一个调用，直到步数用完；还有 45 次，它明明写出了正确答案，却没有提交。
> 我改了几句提示，加了一次提醒：同一个模型，对了 109 道。之后再训练，只多了 8 道，不过花费减了一半。要是先训练，这些功劳就全记到训练头上了。
""",
        ),
    ],
    cards=[
        Card(
            ("How does an error analysis go?", "错误分析怎么做？"),
            (
                "Read 20 to 50 failed runs. Write one line on each, sort the lines into groups, count, repair the largest group. Then again.",
                "读 20 到 50 个失败的例子，每个写一句话，把这些话归类、数一数，先修最大的那一类。然后再来一遍。",
            ),
        ),
        Card(
            ("What do you repair first, the tools or the model?", "先修工具，还是先换模型？"),
            (
                "The tools. Repairing ours took the same model from 21 to 109 right answers out of 177; training it afterwards brought 117.",
                "先修工具。同一个模型，修好工具，177 题从对 21 道到 109 道；之后再训练，117 道。",
            ),
        ),
        Card(
            ("What does a good error message for a model look like?", "给模型看的报错，怎么写才好？"),
            (
                "It says what was wrong and shows a right call with values that exist: “saved keys: ['hd_10k_2024']”.",
                "说清楚错在哪，再给一个能照抄的正确写法，用的是现在真有的值：“saved keys: ['hd_10k_2024']”。",
            ),
        ),
        Card(
            ("Two versions give the same answer, and the answer key says something else. What do you do?", "两个版本答得一样，却和答案键对不上。怎么办？"),
            (
                "Open the source. We had five such questions of our own: four times the key was wrong, and once the model.",
                "去看原文。我们自己出的题里碰到过五道：四道是答案键错了，只有一道是模型错了。",
            ),
        ),
        Card(
            ("What ends an agent's run?", "agent 的一次运行，靠什么结束？"),
            (
                "An answer handed in, a limit on steps, time or money, or the same call repeated. Without such limits it can go round forever.",
                "交了答案；到了步数、时间或金额的上限；或者一直重复同一个调用。没有这些限制，它可以永远转下去。",
            ),
        ),
        Card(
            ("After a repair: what do you look at?", "修完以后看什么？"),
            (
                "The same questions again, one by one, and what has become *worse*. Ours now nearly always answers, and 55 instead of 12 submitted answers are wrong.",
                "同一批题再比一遍，尤其看**变差**的。我们这个模型现在几乎每次都交答案，交上来又错的，从 12 条变成了 55 条。",
            ),
        ),
    ],
    review=Review(
        title=("Give the agent more steps", "给 agent 多几步"),
        says=(
            "80 of 177 runs use up their steps. With 60 instead of 24 they can finish.",
            "177 次里有 80 次把步数用完了。从 24 步加到 60 步，它们就做得完了。",
        ),
        diff="""
-MAX_STEPS = 24
+MAX_STEPS = 60
""",
        answer=(
            "I looked at how those 80 end. In 62 of them the last five calls are one and the same, because the error message does not say what to do instead. With 60 steps they would only go on repeating it. That is a longer bill and not an answer. Repair the message first; then let us count again how many still run out.",
            "我看了这 80 次是怎么收尾的：有 62 次，最后五个调用一模一样，因为报错没说该怎么办。给它 60 步，它也只会接着重复。账单变长了，答案还是没有。先把报错改好，再数一数还有多少次步数不够。",
        ),
    ),
    source=(
        "The questions: 77 from NVIDIA's Nemotron-RL-Agentic-Finance (OpenMDW 1.1) and 100 built from XBRL data. Runs of 2026-12-21 and 12-22 on a rented graphics card. Long tool results were cut to 170 characters. “Right” means that an answer key in code and a judge model agreed.",
        "题目：77 道来自 NVIDIA 的 Nemotron-RL-Agentic-Finance（OpenMDW 1.1），100 道是用 XBRL 数据出的。2026-12-21 和 12-22 在租来的显卡上跑的。工具返回的长文字截到了 170 个字符。“答对”是指代码里的答案键和评委模型都说对。",
    ),
    python=["raise"],
    notebooks=["06_research_baseline", "10_student_sft", "14_answer_keys"],
)
