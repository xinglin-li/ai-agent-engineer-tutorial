"""Every figure of an answer, looked up in what the tools returned."""

from kit import Card, Day, Message, Review, code, exercise, md

DAY = Day(
    slug="did_it_make_that_up",
    title=("Did the model make that number up?", "这个数是模型编的吗？"),
    goal=(
        "Check 172 real research answers figure by figure, and find out which mistakes code can catch and which it cannot.",
        "把 172 条真实的研究回答一个数一个数地查，弄清哪些错代码抓得到，哪些抓不到。",
    ),
    topics="hallucination · grounding · layered checks",
    asked=("How do you catch hallucinations?", "怎么抓住模型编出来的东西？"),
    minutes=55,
    real=(
        "Everything: real company reports, and real answers of a real model (4 billion numbers, so it is called a 4B model) with every step it took",
        "全是真的：真的公司财报，真的模型写的回答（它有 40 亿个数字，所以叫 4B 模型），每一步都留着",
    ),
    words=["hallucination", "grounding", "sec-edgar", "xbrl", "point-in-time", "llm-judge", "classifier"],
    inbox=[
        Message(
            "tom",
            "9:03",
            (
                "A customer says that our answer about the new FedEx bond (that is how a company borrows money from the public) contains a price that he cannot find anywhere. Did the AI make it up?",
                "有位客户说，我们关于联邦快递新债券（公司向大家借钱的一种办法）的回答里有个价格，他哪儿都查不到。是 AI 编的吗？",
            ),
        ),
        Message(
            "mei",
            "9:08",
            (
                "Probably. The better question is how many more there are. We have 172 answers together with everything the tools returned. Can plain code find the invented figures?",
                "多半是。更该问的是：这种还有多少？我们存着 172 个回答，连同工具当时返回的全部内容。普通代码能不能把编的数找出来？",
            ),
        ),
    ],
    cells=[
        md(
            """
## The situation

Customers sometimes ask TradeAssist to research a company. The agent searches filings on {{sec-edgar|EDGAR}}, the US securities regulator's public database.
It reads the filings, calculates an answer and cites its sources.

An invented figure looks exactly the same. That is what makes a {{hallucination}} dangerous: nothing about it looks wrong. So before this goes to customers you want to know **which wrong answers a program can recognise by itself**, and what
is left for something more expensive.

The program has one great advantage: it was there. It has kept every text the tools returned.

## Step 1 · A good answer
""",
            """
## 场景

客户有时会请 TradeAssist 查一家公司的情况。助手会去美国证监会的公开资料库 {{sec-edgar|EDGAR}} 搜索公司提交的文件，读完再计算、作答，并列出出处。

编出来的数，看上去也是一模一样的。{{hallucination|幻觉}}危险就危险在这里：看不出哪里不对。所以在交给客户之前，你想知道：**哪些错误的回答，程序自己就能认出来**，剩下的要留给更贵的办法。

程序有一个很大的优势：它全程在场。工具返回过的每一段文字，它都存着。

## 第 1 步 · 一条好的回答
""",
        ),
        code("""
from tradeassist.notebook import excerpt, load, table
from tradeassist.research.sources import figures, untraced

answers = load("research_answers.jsonl.gz")                 # «172 dictionaries: question, answer, steps, right|172 个字典：question 问题，answer 回答，steps 步骤，right 对不对»

def seen_by(run):
    \"\"\"«Everything the tools returned during this run.|这一次运行里，工具返回过的所有内容。»\"\"\"
    return [step[1] for step in run["steps"] if step[0] == "result"]

def check(run):
    \"\"\"«Each figure of the answer, and whether a tool had returned it.|回答里的每个数，以及工具有没有返回过它。»\"\"\"
    missing = [abs(number.value) for number in untraced(run["answer"], seen_by(run), run["question"])]
    rows, colors, done = [], [], set()
    for number in figures(run["answer"]):
        value = abs(number.value)
        if value in done:                                   # «list each figure only once|同一个数只列一次»
            continue
        done.add(value)
        ok = value not in missing
        rows.append([f"{value:,.10g} {number.unit}", "«found|找得到»" if ok else "«nowhere|哪里都没有»"])
        colors.append("good" if ok else "bad")
    return table(["«figure in the answer|回答里的数»", "«in what the tools returned?|工具返回过吗？»"], rows, colors)

good = next(run for run in answers if run["id"] == "xbrl:margin:HUBS:2025-12-31")
print("Q:", good["question"])
print()
print(good["answer"])
check(good)
"""),
        md(
            """
Every figure of the answer also stands in a text that a tool returned. This is {{grounding}} in its simplest form.

It sounds like plain text search, but the same amount can be written in many ways: `45,911` in a table headed “in thousands”, “$45.9 million” in a sentence. So the check compares digits after rounding, and tries thousands, millions and billions:
""",
            """
回答里的每个数，在工具返回的文字里都找得到。这就是最简单的一种{{grounding|“有来源”}}。

听上去就是搜一搜文字，其实没那么简单，同一笔钱有好多种写法：表里是 `45,911`，表头写着“单位：千”；句子里写成 “$45.9 million”。所以要先四舍五入再比，还要把千、百万、十亿都试一遍：
""",
        ),
        code("""
from tradeassist.research import sources

print(excerpt(sources, "def _traced(", "def untraced("))
"""),
        md(
            """
## Step 2 · An answer with an invented price
""",
            """
## 第 2 步 · 一条编了价格的回答
""",
        ),
        code("""
bond = next(run for run in answers if "FedEx" in run["question"] and "2037" in run["question"])
print("Q:", bond["question"])
print()
print(bond["answer"][:420])
check(bond)
"""),
        md(
            """
The bond has a face value of €500 million. The reference answer quotes an issue price of 99.916% of face value. So the proceeds before fees are €500 million × 0.99916 = €499.58 million. The model used 105.00% instead. Where did that come from?
""",
            """
这批债券的面值合计 5 亿欧元。参考答案给出的发行价是面值的 99.916%。还没扣费用，能筹到的钱就是 5 亿 × 0.99916 = 4.9958 亿欧元。模型却用了 105.00%。这个数是从哪来的？
""",
        ),
        code("""
rows, colors = [], []
for step in bond["steps"]:
    if step[0] == "call":                                   # «["call", name of the tool, its arguments]|["call", 工具名, 参数]»
        who, text = "«model|模型»", f"{step[1]}({step[2]})"
    else:                                                   # «["result", what the tool returned]|["result", 工具返回的内容]»
        who, text = "«tool|工具»", step[1]
    text = " ".join(text.split())[:150]
    rows.append([len(rows) + 1, who, text])

    if "No filings match" in text:
        colors.append("bad")
    elif step[0] == "call" and "1.05" in text:
        colors.append("look")
    else:
        colors.append("")
table(["", "", ""], rows, colors)
"""),
        md(
            """
Four times the tool said that there is no such filing (red): the document from July is not in our collection. The honest answer would have been “I cannot find it”. Instead, the model typed `500000000 * 1.05` into the calculator (yellow). Nobody had ever told it 1.05.

And now look at the check again. `105` is reported, good. But 525,000,000 counts as **found**, because the calculator returned it. **An invented number that goes through a calculator comes out with a source.**

## Step 3 · Does the check find wrong answers?

The file contains 172 answers. The function `figures` skips years, small counts and numbers in links, among other things. Two answers have nothing left to check. Of the remaining 170, how often is an answer marked wrong when the check flags it?
""",
            """
工具四次说“没有这样的文件”（红色）：7 月那份文件根本不在我们的库里。老实的回答是“我找不到”。可模型把 `500000000 * 1.05` 打进了计算器（黄色）。从来没有谁告诉过它 1.05。

再看一眼刚才的检查。`105` 被报出来了，很好。可是 525,000,000 算**找得到**，因为计算器返回过它。**编的数，过一遍计算器，出来就有了“来源”。**

## 第 3 步 · 这个检查真能找出错误的回答吗？

文件里有 172 条回答。`figures` 会跳过年份、很小的计数和链接中的数字等。有两条回答经过筛选后没有需要检查的数字。剩下 170 条里，程序报警的那些有多少被判错？
""",
        ),
        code("""
with_figures = [run for run in answers if figures(run["answer"])]
flagged, clean = [], []
for run in with_figures:
    from_nowhere = untraced(run["answer"], seen_by(run), run["question"])
    if from_nowhere:
        flagged.append(run)
    else:
        clean.append(run)

for name, group in (("«has a figure from nowhere|有哪里都找不到的数»", flagged), ("«every figure found|每个数都找得到»", clean)):
    wrong = sum(not run["right"] for run in group)
    print(f"{name}: {wrong} / {len(group)} «wrong|答错» = {wrong / len(group):.0%}")

all_wrong = sum(not run["right"] for run in with_figures)
caught = sum(not run["right"] for run in flagged)
print(f"«of all wrong answers the check catches|所有答错的里面，这个检查抓到了»: {caught} / {all_wrong} = {caught / all_wrong:.0%}")
"""),
        md(
            """
Read both results:

- **When it flags an answer, how often is it right?** Of 34 flagged answers, 22 were marked wrong. That's 22/34, about 65% {{precision}}.
- **How much does it catch?** Of 54 answers marked wrong, it caught 22. That's 22/54, about 41% {{recall}}. The other 32 passed the number check.

(Four of the “wrong” answers are in truth right; what was wrong is our own answer key. On {{#read_the_failures_first}} you will see how one notices that.)

How can every number pass the check and the answer still be wrong?

## Step 4 · The figures match, the conclusion is wrong

Read this one slowly before you go on.
""",
            """
两个结果都要看：

- **报警准不准？** 报警的 34 条里，有 22 条被判错。22/34 ≈ 65%，这叫{{precision|精确率}}。
- **漏掉多少？** 被判错的 54 条里，程序找出了 22 条。22/54 ≈ 41%，这叫{{recall|召回率}}。剩下的 32 条通过了数字检查。

（“答错”的里面，有四条其实是对的，错的是我们自己的答案键。这种事怎么发现，{{#read_the_failures_first}}会讲。）

每个数都能匹配上，答案怎么还会错？

## 第 4 步 · 数字对得上，结论却相反

先慢慢读完这一条，再往下看。
""",
        ),
        code("""
target = next(run for run in answers if "Global Gross Room Openings" in run["question"])
print("Q:", target["question"])
print()
print(target["answer"][:900])
"""),
        md(
            """
<details><summary>What is wrong with it?</summary>

It says “Yes, Marriott met its target”, and a few lines later “65% of target achieved”. 65% of the target means that the target was **missed**. The number is right, it was copied faithfully, it has a source, and the conclusion is the opposite of the truth.

</details>

The other mistakes in which every figure is real belong to the same family: the right line from the wrong year, operating profit instead of net profit, a quarter instead of a full year. To see such a mistake, something has to *read* the passage and compare it with the sentence. Code that compares digits cannot.

## Step 5 · The next, more expensive check

There are small models trained for exactly this: given a text and an answer, mark what the text does not support. Three of them were tested on 2,700 answers which people had checked word by word:
""",
            """
<details><summary>它错在哪？</summary>

它先说“达到了目标”，几行以后又写着“完成目标的 65%”。只完成 65%，就是**没达到**。数是对的，照抄的，有出处，结论却正好相反。

</details>

别的“数都是真的”的错，都是这一类：科目对、年份错；拿营业利润当净利润；拿一个季度当全年。要看出这种错，得有谁把那段原文**读一遍**，再和这句话对照。只会比数字的代码做不到。

## 第 5 步 · 再往后，更贵的一层

有些小模型专门干这个：给它一段原文和一个回答，它标出原文没有支持的地方。拿 2,700 条人工逐字检查过的回答，考了其中三个：
""",
        ),
        code("""
checkers = load("source_checks.json")["trained checkers"]
rows = []
for c in checkers:
    if c["subset"] == "all six generators":                 # «all kinds of text together|所有种类的文字合在一起»
        name = c["model"].replace("ours (no OpenAI rows)", "«trained in this project|这个项目自己训的»")
        rows.append([name, f"{c['recall']:.0%}", f"{c['precision']:.0%}"])
table(["«checker|检查器»", "«finds this share of the bad answers|有问题的回答，找出了几成»", "«when it complains, it is right|它报警的时候，几成是对的»"], rows)
"""),
        code("""
kinds = {"task: QA": "«answering questions|回答问题»", "task: Summary": "«summaries|写摘要»", "task: Data2txt": "«describing a table in words|把表格写成文字»"}
rows = []
for c in checkers:
    if c["model"].startswith("LettuceDetect") and c["subset"] in kinds:
        rows.append([kinds[c["subset"]], f"{c['recall']:.0%}"])
table(["«the best one, by kind of text|最好的那个，按文字种类看»", "«finds|找出»"], rows)
"""),
        md(
            """
Even the best one misses a fifth, and on summaries it misses four of ten. So its name and its average tell you little. Test it on *your* kind of answer.

This is why checks are stacked, cheapest first:

| Layer | What it does here | Cost |
|---|---|---|
| 1. Code | is every figure and link from a tool? are the dates allowed? | nothing |
| 2. A small trained model | does the passage support the sentence? | milliseconds |
| 3. A large model as {{llm-judge|judge}} | is the reasoning sound? | seconds, money |
| 4. A person | the few cases where the others disagree or much is at stake | minutes |

## In a real company

| Here | In production |
|---|---|
| we know which answers were right | nobody does; a person reads a small random sample every week, and that is how you know that the layers still work |
| checking after the fact | checking before the customer sees it. First let the model try again, telling it which figure has no source. If that fails, remove the sentence or mark it “not verified” |
| one model | change the model and measure again. With a much larger one (30 billion numbers instead of 4) the same check says little: of the answers with an alarm 12% are wrong, of the others 9%. It rarely invents figures |
""",
            """
最好的那个也漏掉两成，摘要更是漏掉四成。所以名气和平均分说明不了多少，要拿**你自己那类**回答去考它。

这就是为什么检查要一层一层叠起来，便宜的放前面：

| 层 | 在这里做什么 | 代价 |
|---|---|---|
| 1. 代码 | 每个数、每个链接都来自工具吗？日期越界了吗？ | 几乎为零 |
| 2. 专门训练的小模型 | 这段原文支持这句话吗？ | 毫秒 |
| 3. 大模型当{{llm-judge|评委}} | 推理站得住吗？ | 几秒，要花钱 |
| 4. 人 | 前面几层意见不一致的，或者事关重大的那几条 | 几分钟 |

## 真公司里是什么样

| 这里 | 生产环境 |
|---|---|
| 哪些回答是对的，我们知道 | 没有人知道；每周请人随机读一小批，靠它才知道这几层还管不管用 |
| 事后检查 | 客户看到之前就查。先告诉模型哪个数没有来源，让它重写一次；还不行，就删掉那句，或者标上“未核实” |
| 一个模型 | 换了模型要重新量。同样的检查，放在一个大得多的模型上（300 亿个数字，不是 40 亿）就没什么用：报警的回答里 12% 是错的，没报警的里也有 9%，因为它很少编数 |
""",
        ),
        md(
            """
## Change one thing

Close the calculator's loophole: a number that goes *into* the calculator must come from somewhere too. The cell checks every input against what had been seen **up to that moment**. How many more wrong answers does it catch?
""",
            """
## 你来改一处

把计算器那个漏洞堵上：**进**计算器的数，也得有来处。下面这格把每个输入，都拿去和**到那一刻为止**见过的文字对。多抓到几条错误的回答？
""",
        ),
        code("""
import json
import re

def invented_inputs(run):
    \"\"\"«Numbers typed into the calculator that stood neither in the question nor in an earlier result.|喂给计算器、但问题里和之前的结果里都没有的数。»\"\"\"
    known, invented = [run["question"]], []
    for step in run["steps"]:
        if step[0] == "result":
            known.append(step[1])
        elif step[1] == "calculate":
            expression = json.loads(step[2])["expression"]                  # «for example "500*1.05"|比如 "500*1.05"»
            spaced = re.sub(r"([*/+()-])", r" \\1 ", expression)             # «"500 * 1.05"; \\1 is the sign that was found|"500 * 1.05"；\\1 就是找到的那个符号»
            invented += untraced(spaced, known)             # «the question is in `known` already, so no third argument|问题已经在 known 里了，不用再给第三个参数»
    return invented

loose = [run for run in clean if invented_inputs(run)]
print("«passed the first check, but fed the calculator a number from nowhere|过了第一道检查，却喂给计算器一个来历不明的数»:", len(loose))
for run in loose:
    print("  «right|答对»" if run["right"] else "  «wrong|答错»", "-", run["question"][:120])
"""),
        md(
            """
One more. The hole was real, and closing it is right, because it costs nothing. But it was not where most of the wrong answers came from. You only know that after measuring.

## Check yourself

1. Your manager reads “every link in our answers is real” and says: “So we have no hallucinations.” What do you say?
2. The check helps a lot with the small model and hardly at all with the large one. What does that mean for the day you change models?
3. An answer contains a figure without a source. Block it, rewrite it, or show it with a warning?

<details><summary>Answers</summary>

1. A real link proves that the page exists. Whether the page says what the sentence claims is another question; the answer about Marriott (step 4) names a real source as well.
2. The value of a check belongs to the model it was measured on. After a change, measure again, and set the limits again.
3. It depends on the damage. Research: send it back once with the figure named, then remove or mark it. An amount of money that will be traded: block it. Report how often you block *and* how often you blocked something that was fine.

</details>
""",
            """
只多抓到一条。漏洞是真的，堵上它也对，因为不花钱。可是多数错误的回答并不是从这里来的。这一点，量过才知道。

## 自测

1. 老板看到“我们回答里的链接全是真的”，说：“那就没有幻觉了。”你怎么说？
2. 这个检查对小模型很管用，对大模型几乎没用。换模型那天，这意味着什么？
3. 一条回答里有个没有来源的数。拦下、重写，还是带着警告给客户看？

<details><summary>答案</summary>

1. 链接是真的，只说明那个网页存在。网页上是不是这么写的，是另一回事；第 4 步万豪（Marriott）那条，出处也是真的。
2. 一个检查管不管用，是对着某个模型量出来的。换了模型要重新量，门槛也要重新定。
3. 看代价。研究类：指明是哪个数，退回去重写一次；还不行就删掉或者标出来。要拿去交易的金额：直接拦。还要报两个数：拦了多少，**其中多少是冤枉的**。

</details>
""",
        ),
        *exercise(
            (
                """
The check can only compare figures when they are written in the same way. In a filing you find “$1,798 million”, in an answer “1.798 billion”. Write a function that turns both into the same number.

Useful: `text.replace("$", "")`, `text.split()`, `float("1798")`, and the dictionary `SCALE`.
""",
                """
只有写法一样，两个数才比得了。财报里写着 “$1,798 million”，回答里写的是 “1.798 billion”。写一个函数，把它们变成同一个数。

用得上的：`text.replace("$", "")`、`text.split()`、`float("1798")`，还有字典 `SCALE`。
""",
            ),
            """
SCALE = {"thousand": 1e3, "million": 1e6, "billion": 1e9}

def as_number(text):
    # «your lines go here|你的代码写在这里»
    return 0.0
""",
            """
tests = {"$1,798 million": 1_798_000_000, "1.798 billion": 1_798_000_000, "$850": 850, "12,000 thousand": 12_000_000}
for text, right in tests.items():
    print("✓" if abs(as_number(text) - right) < 1 else "✗", text, "->", as_number(text))
""",
            """
SCALE = {"thousand": 1e3, "million": 1e6, "billion": 1e9}

def as_number(text):
    parts = text.replace("$", "").replace(",", "").split()        # «"$1,798 million" -> ["1798", "million"]|"$1,798 million" 变成 ["1798", "million"]»
    number = float(parts[0])
    if len(parts) > 1:
        number *= SCALE[parts[1]]
    return number
""",
        ),
        md(
            """
## What you say in tomorrow's stand-up

> The program keeps everything the tools returned, so it can look up every figure of an answer. Of our 172 answers, 170 had figures the check could test. The check flagged 34 of them, and 22 of those were wrong: a good alarm that costs nothing. But it caught only about four in ten errors. A number that matches can still belong to the wrong year or support
> the opposite conclusion. For those something has to read the passage: a small trained model first, a large one for hard cases, a person for the few that matter most.
""",
            """
## 明天站会上怎么说

> 工具返回过什么，程序都存着，所以回答里的每个数都能去查。172 条回答里，170 条有符合筛选条件的数字。程序对 34 条报了警，其中 22 条确实答错了，这个警报不错，又不花钱。可它只抓到四成左右的错。数字对得上，年份、科目还是可能不对，结论也可能说反。
> 这些得有谁把原文读一遍才看得出来：先让专门训练的小模型读，难的交给大模型，最要紧的几条给人看。
""",
        ),
    ],
    cards=[
        Card(
            ("Two kinds of hallucination?", "幻觉有哪两种？"),
            (
                "**Invented**: it stands in no source. **Misread**: a real figure from the wrong year, row or company. The first is easy to catch with code, the second is not.",
                "**编的**：哪份资料里都没有。**读错的**：数是真的，可是年份、行或者公司不对。第一种代码好抓，第二种不好抓。",
            ),
        ),
        Card(
            ("The cheapest check for invented figures?", "查编造的数，最便宜的办法是什么？"),
            (
                "Take every figure of the answer and look for it in what the tools returned and in the question. Plain code, milliseconds, no model.",
                "把回答里的每个数，拿到工具返回的内容和问题里去找。普通代码，几毫秒，不用模型。",
            ),
        ),
        Card(
            ("In which order do you stack checks?", "几道检查按什么顺序叠？"),
            (
                "Cheap and certain first: rules in code, then small models, then an LLM as judge, then people. Each layer only gets what the one before could not decide.",
                "便宜又确定的放前面：先是代码规则，再是小模型，然后是大模型当评委，最后才是人。每一层只看上一层定不下来的。",
            ),
        ),
        Card(
            ("Precision and recall of a checker?", "检查器的精确率和召回率？"),
            (
                "**Precision**: how many of its alarms are justified. **Recall**: how much of what is wrong it finds. Moving the threshold trades one for the other.",
                "**精确率**：报警里有多少是对的。**召回率**：真有问题的，找出了多少。调门槛，就是拿一个换另一个。",
            ),
        ),
        Card(
            ("The model has a calculator. What do you still have to check?", "模型有计算器了，还要查什么？"),
            (
                "What goes *in*. A figure typed into the calculator must come from the question or from a tool result, or a wrong input comes out as a precise answer.",
                "查**喂进去**的东西。输进计算器的数，必须来自问题或工具结果，否则编的输入会变成一个很精确的错答案。",
            ),
        ),
    ],
    review=Review(
        title=("Fewer false alarms", "少报几次假警"),
        says=(
            "The check keeps complaining about rounding. With a tolerance of 10% it is quiet at last.",
            "检查老是因为四舍五入报警。放宽到 10% 的误差，总算清静了。",
        ),
        diff="""
-    return any(math.isclose(v * unit, want, rel_tol=1e-9) for v in known for unit in UNITS)
+    return any(math.isclose(v * unit, want, rel_tol=0.10) for v in known for unit in UNITS)
""",
        answer=(
            "It is quiet because it has stopped seeing. With a 10% tolerance, even an unrelated figure in a long report may count as a match. I ran it on our 172 answers: the alarms go down from 34 to 5, and of the 22 wrong answers it used to catch, 4 are left. The invented price of the FedEx bond passes. Rounding is taken care of already: both sides are rounded to the digits of the answer before they are compared.",
            "它清静，是因为瞎了。一份年报里有好几百个数，误差放到 10%，无关的数字也很容易被当成匹配。我拿那 172 条回答跑了一遍：报警从 34 条降到 5 条；原来能抓到 22 条错答，现在只抓得到 4 条，连编出来的那个联邦快递债券价格也放过去了。四舍五入其实早就处理好了：比对的时候，两边都先舍入到回答里的位数。",
        ),
    ),
    source=(
        "The 177 held-out questions come from NVIDIA's Nemotron-RL-Agentic-Finance (OpenMDW 1.1) and from this project's own questions built on XBRL data; 172 answers were submitted. The fine-tuned Qwen3.5-4B answered them on "
        "2026-12-22. Right or wrong: an answer key in code and a judge model had to agree. The trained checkers were tested on RAGTruth (MIT).",
        "177 道留出题，一部分来自 NVIDIA 的 Nemotron-RL-Agentic-Finance（OpenMDW 1.1），一部分是这个项目用 XBRL 数据自己出的；其中 172 道交了答案。回答由微调后的 Qwen3.5-4B 在 2026-12-22 写出。对错由代码里的答案键和评委模型一起判，两边都同意才算。几个检查器是在 RAGTruth（MIT）上考的。",
    ),
    notebooks=["08_classifiers", "10_student_sft", "11_judges"],
)
