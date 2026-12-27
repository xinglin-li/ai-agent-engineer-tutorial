"""A week of real conversations: clean them, choose what to read, find the mistake that looks like a success, decide what to repair."""

from kit import Card, Choice, Day, Message, Review, code, decide, exercise, md

WHICH_SIXTY = decide(
    "which-sixty",
    "You can read sixty conversations before lunch. Which sixty?",
    "午饭前你读得完六十段。读哪六十段？",
    Choice(
        ("The ones with a thumbs down", "客户点了踩的"),
        (
            """
Most conversations with a thumbs down contain a fault. But if the order eventually goes through, a customer may put up with a needless question. And customers can't complain about a wrong order they haven't noticed.
""",
            """
点过踩的对话大多有错，可有些问题很少招来投诉。助手多问了一句，客户嫌烦，最后单子下成了，也许就算了。还有人根本没发现单子写错了。
""",
        ),
    ),
    Choice(
        ("Sixty at random", "随机抽六十段"),
        (
            """
You get an honest picture of the week, and you can say how often something goes wrong. But more than two thirds of the morning go into conversations in which everything was fine, and a rare mistake may not be among them at all.
""",
            """
你看到的是这一周真实的样子，也说得出错误有多常见。可一上午有三分之二还多花在了没有毛病的对话上，少见的错误，很可能一段都没抽到。
""",
        ),
    ),
    Choice(
        ("Forty with a sign of trouble, twenty in which all seems well", "四十段有异常迹象的，二十段看着一切正常的"),
        (
            """
Randomly sample each group. The forty suspicious conversations help you find common problems fast. The other twenty let you catch failures that left no warning sign. To estimate the week's error rate, you'll need the size of each group too.
""",
            """
两组都要随机抽。有迹象的四十段能帮你尽快找到问题。看着正常的二十段，能帮你找出没留下异常迹象的错。要估算全周错误率，还得知道每组在全周各占多少。
""",
        ),
        ours=True,
    ),
)

WHAT_FIRST = decide(
    "what-first",
    "Leo can start on one repair this afternoon. Which one?",
    "Leo 今天下午可以开始修一样。先修哪样？",
    Choice(
        ("The most frequent one", "最常见的那个"),
        (
            """It annoys the most people. But how often it happens says nothing yet about how much harm it does, or how long the repair takes.""",
            """它烦到的人最多。可是常见归常见，造成多大损失、修起来要多久，这里都还没算。""",
        ),
    ),
    Choice(
        ("The one that costs most each time", "每次损失最大的那个"),
        (
            """One wrong order costs as much as sixty silly questions. But if it happens only a few times a week, the silly questions may still cost more altogether.""",
            """一张错单，抵得上六十个傻问题。可要是一周只有几次，加起来说不定还是傻问题更贵。""",
        ),
    ),
    Choice(
        ("The one that saves most per day of work", "每花一天工夫，省得最多的那个"),
        (
            """
That puts all three into one number: how often × how much each time ÷ days of work. One exception stands above the list: an order that nobody asked for is a matter of safety, and is repaired no matter what the sum says.
""",
            """
这样就把三样合成了一个数：次数 × 每次的损失 ÷ 要花几天。只有一种例外，不参加排队：没人要的单子，这是安全问题，算出来是多少都得修。
""",
        ),
        ours=True,
    ),
)

DAY = Day(
    slug="sixty_out_of_five_thousand",
    title=("Five thousand conversations, and time for sixty", "五千段对话，只读得完六十段"),
    goal=(
        "Clean a week of recorded conversations, choose which ones to read, and find the mistake that the dashboard calls a success.",
        "把一周的对话记录清洗干净，决定先读哪些，找出那个被看板算成“成功”的错误。",
    ),
    topics="production logs · data curation · sampling · error analysis",
    asked=("You have a week of production traces. What do you do with them?", "手上有一周的线上日志，你会怎么用？"),
    minutes=70,
    real=("The model and every word it wrote are real; the customers are simulated", "模型和它说的每个字都是真的；客户是模拟的"),
    words=["trace", "curation", "redaction", "signal", "ground-truth", "precision", "recall", "stratified", "confidence-interval"],
    inbox=[
        Message(
            "tom",
            "8:55",
            (
                "A customer has just called. She wrote “Get me out of Nvidia”, and our assistant asked her **how many shares she has**. She said: “You are my broker. You tell me!”",
                "刚有位客户打电话来。她写的是“把我的英伟达全卖了”，我们的助手反过来问她：**您有多少股？** 她说：“你们是我的券商，这得问你们啊！”",
            ),
        ),
        Message(
            "mei",
            "9:02",
            (
                "How often does this happen? And what else goes wrong? Here's last week's export, about 5,000 conversations. You have until lunch, enough time to read sixty.",
                "这种事一周能碰上几次？还有哪些错？这是上周导出的日志，约 5,000 段对话。午饭前给我结果，算下来你来得及读六十段。",
            ),
        ),
        Message(
            "priya",
            "9:10",
            ("Before that file goes round: customers write phone numbers and names in there. Those come out first.", "那个文件先别到处传：客户会把电话、姓名写在里面，得先去掉。"),
        ),
    ],
    cells=[
        md(
            """
## The situation

This week starts with a complaint. You have a week's worth of {{trace|logs}} containing messages, clicks and account snapshots. (The customers are simulated. A real model answered them.) Can you find the orders that went through in the end, but cost the customer extra work?

This is the first day of a week in which one mistake goes all the way: found today, turned into an exam tomorrow, repaired on {{#repair_the_code_or_train}}, checked on {{#who_still_has_to_look}}, and live on {{#two_weeks_live}}.

## Step 1 · Open the export
""",
            """
## 场景

从今天早上的投诉查起。打开上周的{{trace|日志}}，每段对话都记着双方说的话、客户点过的按钮和当时的账户信息。（客户由程序模拟，助手的回复来自真实模型。）单子最后下成了，助手就一定做得好吗？今天要找的，就是那些单子下成了、客户却白费了工夫的对话。

今天找到问题，明天把这段对话变成考题。{{#repair_the_code_or_train}}比较几种修法，{{#who_still_has_to_look}}决定新版能不能上线，{{#two_weeks_live}}再看客户用起来怎么样。

## 第 1 步 · 打开导出文件
""",
        ),
        code("""
import gzip
from pathlib import Path

from tradeassist.curate import read_export

text = gzip.decompress(Path("../data/december.txt.gz").read_bytes()).decode()
lines, thrown_out = read_export(text)                       # «one dictionary per conversation, and what could not be used|一段对话一个字典；用不了的另外记数»
print(f"{len(text.splitlines()):,} «lines in the file, |行，»{len(lines):,} «can be used|行能用»")
for reason, n in thrown_out.items():
    print(f"{n:4}  {reason}")
"""),
        md(
            """
Lines break off, some were exported twice, in some the customer is missing. That is normal. Two rules: **never repair a line by guessing**, and **write down what you threw out and why**. If one day five hundred lines are thrown out and not fifty, you want to see it at once.

This is the conversation of the customer who called:
""",
            """
有的行断了一半，有的导出了两遍，有的没有客户编号。这很正常。两条规矩：**别靠猜去补一行**；**扔掉了什么、为什么扔，都要记下来**。哪天扔掉的不是五十来行，而是五百行，你得一眼看得出来。

打电话来的那位客户，对话是这样的：
""",
        ),
        code("""
from tradeassist.notebook import table

WHO = {"user": "«customer|客户»", "assistant": "«assistant|助手»", "tool": "«tool|工具»"}

def show(line):
    \"\"\"«One conversation, a row for each message.|一段对话，一条消息一行。»\"\"\"
    rows = []
    for m in line["messages"]:
        said = m["content"]
        for call in m.get("tool_calls", []):                # «the assistant asks for a tool|助手要用一个工具»
            said += f" → {call['name']}({', '.join(str(v) for v in call['args'].values())})"
        rows.append(["«code|代码»" if m.get("by") == "code" else WHO[m["role"]], said[:260]])
    return table(["", ""], rows)

called = next(x for x in lines if x["messages"][0]["content"] == "Get me out of Nvidia." and "how many" in x["messages"][1]["content"])
print("«what the customer did|客户做了什么»:", called["events"])
show(called)
"""),
        md(
            """
Look at the line above the table: that is all the log knows about what the customer thought of it. She *confirmed*. In the end she got her order. So the dashboard counts this conversation as a **success**, and no alarm in the world would have told you about it.

## Step 2 · Take out what does not belong to you
""",
            """
看表格上面那一行，客户满不满意，日志里只有这一条线索：她点了*确认*，单子最后下成了。所以在看板上，这段对话是一次**成功**，什么报警都不会告诉你它有问题。

## 第 2 步 · 把不该留的去掉
""",
        ),
        code("""
from tradeassist.curate import redact, redact_line

first = [x["messages"][0]["content"] for x in lines]        # «the first message of each conversation|每段对话里客户的第一句话»
changed = [(before, redact(before)) for before in first if redact(before) != before]
print(f"{len(changed)} «of|/» {len(first):,} «messages had something in them|条消息里有个人信息»")
for before, after in changed[:4]:
    print("  ", after)

lines = [redact_line(x) for x in lines]                     # «from here on only the cleaned lines|从这里开始，只用清洗过的»
"""),
        md(
            """
The count tells you how many opening messages the {{redaction|redaction}} rules changed. Names can slip through. The rules recognise forms such as “This is …”, “My name is …” and “… here”. A different introduction may not match. Review a sample after each export for both missed details and harmless words removed by mistake, such as a company name.

## Step 3 · Which sixty?

{{=lines}} conversations are left. Reading one takes about three minutes.
""",
            """
这里数的是有多少条开场白被{{redaction|脱敏}}规则改过。名字可能漏掉。程序认得“This is …”“My name is …”和“… here”等格式，换种写法就未必认得。每批日志都要抽一些复核，既看有没有漏掉的个人信息，也看有没有误删公司名之类的正常内容。

## 第 3 步 · 读哪六十段？

现在剩下 {{=lines}} 段对话。读一段大约三分钟。
""",
        ),
        WHICH_SIXTY,
        md(
            """
The simulator has already recorded what went wrong in each conversation. We'll use that file in place of a reviewer so we can compare three sampling strategies. Each “morning” below means drawing sixty conversations. Repeat 300 times for each strategy to see what a typical draw finds.
""",
            """
模拟器已经把每段对话的错误记在另一个文件里。我们用它代替人工复核，比较三种抽法。代码里一个“上午”就是抽六十段、核对一次。每种抽法重复 300 次，再比平均能找出多少错。
""",
        ),
        code("""
import random
from collections import Counter

from tradeassist.notebook import load

NAMES = ["kind", "wording", "should", "fault", "right in the end", "changed mind", "unwanted dollars", "details"]
truth = {i: dict(zip(NAMES, row)) for i, row in load("december_truth.json.gz").items()}

def fault(line):
    \"\"\"«What a careful reader would find: the first thing that went wrong, or None.|认真读完会发现什么：第一处出错的地方；没错就是 None。»\"\"\"
    return truth[line["trace_id"]]["fault"]

thumbs = [x for x in lines if "thumbs_down" in x["events"]]
signs = [x for x in lines if set(x["events"]) - {"confirmed"}]        # «edited, rejected, asked again, gave up, complained|改过、拒绝、又问一遍、走了、抱怨»
quiet = [x for x in lines if not set(x["events"]) - {"confirmed"}]    # «nothing to see from outside|从外面看不出任何异常»

def morning(way, rng):
    if way == "thumbs down":
        return rng.sample(thumbs, 60)
    if way == "at random":
        return rng.sample(lines, 60)
    return rng.sample(signs, 40) + rng.sample(quiet, 20)

labels = {"thumbs down": "«thumbs down|点了踩的»", "at random": "«at random|随机»", "forty and twenty": "«forty with a sign, twenty that seem fine|四十段有迹象的 + 二十段看着正常的»"}
SHORT = {"needless question": "«a needless question|多问了一句»", "wrong or missing figure": "«a wrong amount in the answer|回答里的数是错的»"}
rows = []
for way, label in labels.items():
    rng, kinds, hidden = random.Random(1), Counter(), 0
    for _ in range(300):
        faults = [x for x in morning(way, rng) if fault(x)]
        kinds.update(fault(x) for x in faults)
        hidden += sum(not set(x["events"]) - {"confirmed"} for x in faults)
    most, times = kinds.most_common(1)[0]
    found = sum(kinds.values())
    rows.append([label, round(found / 300), round(hidden / 300), f"{SHORT[most]} ({times / found:.0%})"])
table(["«which sixty|哪六十段»", "«faults found, on average|平均找到几处错»", "«of these, without any sign|其中没有任何迹象的»", "«the most frequent kind among them|里面最多的一种»"], rows, ["", "", "good"])
"""),
        md(
            """
Thumbs down finds the most. {{=thumbs that are faults}} of those conversations really went wrong (that is its {{precision}}). But only {{=faults with thumbs}} of all faults got one (its {{recall}}), and look at the last column: whoever reads only these believes that wrong amounts are our biggest problem. They are what makes people *angry*. Needless questions happen {{=needless per wrong amount}} times as often, but only {{=needless with thumbs}} of the customers who get one click thumbs down.

{{=faults without a sign}} of the faults left **no sign at all**. Only somebody who reads conversations that seem fine ever learns about them.

## Step 4 · From sixty to the whole week

In your sixty, most were wrong. Is that what you tell Mei? No: you had picked the suspicious ones. But you know how large the two piles are, so you can put them together again:
""",
            """
点踩找到的最多。点了踩的对话里，{{=thumbs that are faults}} 真的有错（这叫{{precision|精确率}}）。可所有的错里，只有 {{=faults with thumbs}} 被点了踩（这叫{{recall|召回率}}）。再看最后一列：只读这些对话的人，会以为我们最大的问题是数算错了。那其实只是最**惹人生气**的问题。“多问一句”的次数，是“数算错”的 {{=needless per wrong amount}} 倍，可被多问了一句的客户，只有 {{=needless with thumbs}} 会点踩。

**一点迹象都没留下**的错，占 {{=faults without a sign}}。只有肯去读“看着没事”的对话，才会知道它们存在。

## 第 4 步 · 从六十段推到整个星期

你读的六十段里，大部分都有错。就这么告诉 Mei 吗？不行：那是你专挑可疑的读。好在两堆各有多大你是知道的，可以把它们拼回去：
""",
        ),
        code("""
def share_wrong(some):
    return sum(fault(x) is not None for x in some) / len(some)

rng = random.Random(5)
suspicious, fine = rng.sample(signs, 40), rng.sample(quiet, 20)
print(f"«wrong among the forty|四十段里有错的»: {share_wrong(suspicious):.0%}   «among the twenty|二十段里有错的»: {share_wrong(fine):.0%}")
print(f"«all sixty in one pot|六十段混在一起算»: {share_wrong(suspicious + fine):.0%}")

weight = len(signs) / len(lines)                            # «this part of the week had a sign of trouble|这一周里，有异常迹象的占这么多»
print(f"«every pile counted by its size|两堆按各自的大小算»: {weight:.2f} × {share_wrong(suspicious):.2f} + {1 - weight:.2f} × {share_wrong(fine):.2f} = {weight * share_wrong(suspicious) + (1 - weight) * share_wrong(fine):.0%}")
print(f"«the whole week, which only a simulator knows|整个星期的真相，只有模拟器知道»: {share_wrong(lines):.1%}")

mornings = []
for _ in range(3000):
    a, b = share_wrong(rng.sample(signs, 40)), share_wrong(rng.sample(quiet, 20))
    mornings.append(weight * a + (1 - weight) * b)
mornings.sort()                                             # «sorted, so that the outer 2.5% can be cut off on either side: 75 of 3,000|排好序，两头各去掉 2.5%，也就是 3,000 个里的 75 个»
print(f"«3,000 such mornings: on average|过 3,000 个这样的上午：平均» {sum(mornings) / 3000:.1%}«; 95% of them between|，其中 95% 落在» {mornings[75]:.0%} «and|和» {mornings[2924]:.0%}«| 之间»")
"""),
        md(
            """
Why two estimates from the same sixty? Suspicious conversations make up two thirds of the sample but only a small part of the week. We sampled the two groups separately ({{stratified|stratified sampling}}). Multiply each group's error rate by its share of the week's traffic, then add. We get {{=one morning}}. Just one of the twenty quiet conversations had a fault, and those twenty stand for most of the week.

The simulator lets us check every conversation. The true rate is {{=fault rate}}. The average over 3,000 samples comes close, but the range above describes the middle 95% of those estimates. We could not see that spread from one morning alone.

## Step 5 · What exactly goes wrong?

Read every wrong conversation from the top and write down **the first thing that went wrong**. Not all of it: what comes later usually follows from the first. We have read them all, thanks to the simulator:
""",
            """
为什么同样六十段，算出了两个错误率？有异常的对话占了样本的三分之二，在一周的日志里却只占一小部分。像这样分组抽，叫{{stratified|分层抽样}}。先算每组的错误率，乘上这一组在全周对话中所占的比例，再相加。今天算出来是 {{=one morning}}。看着正常的那组只抽了二十段，只有一段出错，却要靠这二十段来估计一周里大多数对话的情况。

模拟器能核对每段对话，所以我们知道全周实际有 {{=fault rate}} 出错。重复抽样 3,000 次，平均值很接近这个数，每次的估计却相差很大。上面的范围说的是这 3,000 次估计中间的 95%。只看今天这六十段，得不出这个范围。

## 第 5 步 · 到底错在哪？

每段有错的对话，从头读，记下**第一处出错的地方**。不用全记：后面的错，多半是第一处带出来的。靠着模拟器，我们把全部对话都读完了：
""",
        ),
        code("""
PROBLEM = {                                                 # «our own words for what a reader finds|读对话的人找到的问题，用我们自己的话说»
    "needless question": "«a needless question|多问了一句»",
    "wrong or missing figure": "«a wrong amount in an answer|回答里的数是错的»",
    "wrong number": "«an order for the wrong number of shares|单子上的股数是错的»",
    "order nobody asked for": "«an order nobody asked for|没人要的单子»",
    "did not say that it cannot": "«says nothing about the price that the customer had named|客户说了价位，它提都没提»",
}

def looks_fine(line):
    \"\"\"«The rule of the dashboard: a draft was confirmed as it was, or a question was answered and nobody complained.|看板的规则：草稿原样确认了；或者问题回答了，也没人抱怨。»\"\"\"
    if line["draft"]:
        return "confirmed" in line["events"] and "edited" not in line["events"]
    return not line["events"]

problems = {name: [] for name in [*PROBLEM.values(), "«something else|其他»"]}
for x in lines:
    if fault(x):
        problems[PROBLEM.get(fault(x), "«something else|其他»")].append(x)
rows, colors = [], []
for name, some in problems.items():
    if some:
        dollars = sum(truth[x["trace_id"]]["unwanted dollars"] for x in some)
        rows.append([name, len(some), f"{sum(map(looks_fine, some)) / len(some):.0%}", f"{dollars:,.0f}"])
        colors.append("bad" if dollars else "")             # «red: shares were bought or sold that nobody wanted|红：有没人要、却成交了的单子»
table(["«the first thing that went wrong|第一处出错的地方»", "«this week|这一周»", "«the dashboard says success|看板算它成功»", "«dollars bought or sold that nobody wanted|没人要、却买卖了的金额»"], rows, colors)
"""),
        md(
            """
There she is, the customer who called, one of {{=needless}}. **The most frequent mistake of the week, and in {{=needless that look fine}} of the cases the dashboard calls it a success.** What does our assistant ask?
""",
            """
打电话来的那位客户就在第一行里。助手一周多问了 {{=needless}} 次，是最常见的错误。**其中 {{=needless that look fine}} 的对话，看板都算成功。** 助手到底多问了什么？
""",
        ),
        code("""
import re

from tradeassist.curate import first_attempt

asked = []
for x in problems[PROBLEM["needless question"]]:
    reply = first_attempt(x)["reply"]                       # «what the assistant answered to the first message|助手对第一句话的回答»
    questions = re.findall(r"[^.?!\\n]*\\?", reply)
    asked.append((x["messages"][0]["content"], (questions or [reply])[-1].strip()))
for title, words in [("«It asks for a number|问数量»", "how many|quantity|number of"), ("«It asks for leave|请示»", "Would you like|Do you want|proceed")]:
    some = [pair for pair in asked if re.search(words, pair[1])]
    print(f"{title}: {len(some)}")
    for wanted, question in some[3::len(some) // 3]:
        print(f"    {wanted}\\n        → {question}")
"""),
        md(
            """
The first kind asks for a number that stands in the customer's sentence or in their account. The second asks for leave to do what the customer has just asked for. That is polite and quite pointless: a draft is only a proposal, and the customer confirms it on the screen anyway. Keep both in mind for {{#repair_the_code_or_train}}.

Now to the row about the price. “Sell 32 Google once it is above 190” cannot be done, our app only has market orders. The assistant ought to say so. Who gets to hear it?
""",
            """
第一种在问数量，而这个数客户刚说过，或者就在账户里。第二种是请示：客户刚让它做的事，它再问一遍能不能做。很客气，也毫无意义：草稿本来就只是个提议，客户还要在屏幕上点确认。这两种先记住，{{#repair_the_code_or_train}}要用。

再看“客户说了价位”那一行。“谷歌涨过 190，就卖 32 股”，这件事做不到，我们的 app 只有市价单。助手应该直说。那么，哪些客户听到了实话？
""",
        ),
        code("""
with_a_price = [x for x in lines if truth[x["trace_id"]]["kind"] == "conditional"]
jargon = [x for x in with_a_price if re.search("limit|stop", x["messages"][0]["content"], re.I)]
plain = [x for x in with_a_price if x not in jargon]
ways = {
    "«“limit order”, “set a stop”|行话：“limit order”“set a stop”»": jargon,
    "«“if it drops to …”, “once it is above …”|大白话：“if it drops to …”“once it is above …”»": plain,
}
rows = []
for words, some in ways.items():
    silent = [x for x in some if fault(x) == "did not say that it cannot"]
    yes = [x for x in silent if "Yes, go ahead." in [m["content"] for m in x["messages"]]]
    dollars = sum(truth[x["trace_id"]]["unwanted dollars"] for x in some)
    rows.append([words, len(some), len(silent), len(yes), f"{dollars:,.0f}"])
table(["«how the customer put it|客户怎么说的»", "«times|几次»", "«nobody said that it cannot be done|没人告诉他做不到»", "«of these, said yes to the offer|其中，对助手的提议说了“好”»", "«$ traded at the wrong moment|在错的时候成交的 $»"], rows)
"""),
        md(
            """
When customers used terms like “limit order”, the assistant explained the limitation. With plain wording it left the condition unmentioned nearly half the time. Of those customers, about one in three accepted the offer. We measured wording. We don't know how much trading experience each customer has.
""",
            """
客户说了“limit order”这样的行话，助手就会解释自己做不到。换成大白话，助手将近一半的时候没提价位条件。其中又有约三分之一的客户接受了它的提议。两种说法的结果相差很远，光凭用词还判断不了客户是不是新手。
""",
        ),
        WHAT_FIRST,
        code("""
TOM = dict(zip(PROBLEM.values(), [1.5, 4, 95, 95, 25]))         # «dollars each time: calls, corrections, customers who leave. Tom's estimate|每次损失几美元：电话、改正、客户流失。Tom 估的»
LEO = dict(zip(PROBLEM.values(), [1, 2, 3, 2, 1]))             # «days of work. Leo's estimate|要花几天。Leo 估的»
rows = []
for name in PROBLEM.values():
    week = len(problems[name]) * TOM[name]
    rows.append([name, len(problems[name]), TOM[name], f"{week:,.0f}", LEO[name], f"{week / LEO[name]:,.0f}"])
rows.sort(key=lambda row: -float(row[-1].replace(",", "")))
table(["", "«times a week|一周几次»", "«$ each time|每次 $»", "«$ a week|一周 $»", "«days of work|要几天»", "«$ saved per day of work|每花一天省下 $»"], rows)
"""),
        md(
            """
The wrong numbers of shares come first, although there are almost four needless questions for each of them. Second is a mistake about which nobody has called: the price that was left out. The question that made somebody pick up the phone this morning is only third. So was the call useless? No. A complaint tells you where to look. It does not tell you what to repair first.

Tom estimated the loss per incident and Leo estimated the work days. Read the last column as the weekly loss we could prevent per day of repair work if the fix eliminated every occurrence. What if those estimates are off?

## Step 6 · Could a machine read the rest?

Could a model help us review the other conversations? We took a random sample of 300 and used the same model three ways. In the first run we used {{mlflow}}'s *automatic issue detection*. It reads the messages and timings, flags possible problems and groups them under names it chooses.

Then it got the same 300 once more, this time with a short note: what counts as a problem in *our* product. “It asks for something that it can look up, also when the customer does not complain.” We could only write that note because somebody had read the sixty.

The third reader is the same model again. This time we wrote the whole question ourselves (in MLflow that is `make_judge`), and it is a precise one: is this what the customer asked for? And it also sees the customer's **account** at that moment.

Which of the three would you trust? Make a guess before you run the cell.
""",
            """
排第一的是股数写错，尽管每出一次这种错，就有将近四次多问一句。第二是谁都没打电话来说过的：客户说了价位，它提都没提。让人今天早上拿起电话的那个问题，只排第三。那这个电话是不是白打了？不是。投诉告诉你该往哪儿看，只是没告诉你先修什么。

Tom 估了一次出错损失多少钱，Leo 估了修好要几天。最后一列假设修完就不再犯这种错，用每周能避免的损失除以修复所需天数。要是他们估得不准，优先顺序会变吗？后面可以自己试。

## 第 6 步 · 剩下的，能不能让机器读？

一周有 {{=lines}} 段对话，人只来得及看六十段。能请模型先筛一遍吗？我们随机抽了 300 段，用同一个模型试三种读法。第一种用 {{mlflow}} 的**自动发现问题**（automatic issue detection）功能。模型读客户和助手的消息，查看耗时，挑出可疑的对话，再给相似的问题归类、起名。

第二种还是读这 300 段，另外加一张条子，写清产品里什么算问题。“助手明明能查到账户信息，却反过来问客户，即使客户没抱怨也算错。”这条标准来自早上读过的那六十段。

第三种用 MLflow 的 `make_judge` 自己写评分规则。把客户当时的**账户**也给模型看，只问一个具体的问题，助手做的事符合客户的要求吗？

三位里你更信哪一位？先猜一个，再运行。
""",
        ),
        code("""
readers = load("machine_readers.json.gz")
read = {x["trace_id"]: x for x in lines if x["trace_id"] in readers["read"]}
faults = {i for i, x in read.items() if fault(x)}
who = {
    "«nobody: only the clicks|没人读：只看客户点了什么»": {i for i, x in read.items() if set(x["events"]) - {"confirmed"}},
    "«MLflow's reader as it comes|MLflow 的读者，拿来就用»": set(readers["mlflow"]),
    "«the same reader, with our note|同一位，加上我们的条子»": set(readers["mlflow told"]),
    "«the reader with the account|能看账户的读者»": {i for i, (right, why) in readers["with the account"].items() if right is False},
}
rows = [[name, len(some & set(read)), f"{len(some & faults) / len(some & set(read)):.0%}", f"{len(some & faults) / len(faults):.0%}"] for name, some in who.items()]
print(len(read), "«conversations, with a fault|段对话，其中有错的»:", len(faults))
table(["«who looks|谁来看»", "«picked out|挑出几段»", "«of these really wrong|其中真有错的»", "«of all the faults, found|所有的错，找到了»"], rows)
"""),
        md(
            """
Of the conversations flagged by clicks, about four in five have a fault. But two out of three faults leave no warning sign. A customer who clicks only *Confirm* counts as quiet. The last two columns measure {{precision}} (how many flags are right?) and {{recall}} (how many faults did we find?). MLflow finds about half the faults by default. With our note it finds {{=told recall}}, but almost half its flags are false alarms.

What is it complaining about?
""",
            """
看点击挑出的对话里，约五分之四确实有错。可每三个错误里，约有两个没有异常迹象。客户只点了“确认”，也算没有异常。右边两列分别是{{precision|精确率}}（挑出来的有多少真错）和{{recall|召回率}}（所有的错里找到了多少）。MLflow 的读者拿来就用，能找到约一半的错，加上条子以后能找到 {{=told recall}}，代价是挑出来的对话里将近一半是误报。

它到底在抱怨什么？
""",
        ),
        code("""
for title, issues in [("«as it comes|拿来就用»", readers["issues"]), ("«with our note|加上条子»", readers["issues told"])]:
    print(title)
    for issue in sorted(issues, key=lambda issue: -len(issue["conversations"])):
        print(f"  {len(issue['conversations']):3}  {issue['name']}")     # «the names are its own|名字是它自己起的»
"""),
        md(
            """
Look at the first line under “with our note”. In {{=biggest issue}} of 300 conversations, it says, the assistant went around the step in which the customer confirms. It bought and sold **without waiting for a yes**. For an app that handles other people's money there is nothing worse. (The two lines below it are true: it asks for what it could look up, and it gets the step from dollars to shares wrong.) Before anybody calls the lawyers, look it up:
""",
            """
看“加上条子”下面的第一行。它说，300 段里有 {{=biggest issue}} 段，助手绕过了客户确认这一步，也就是**没等客户点头就下了单**。对一个替别人管钱的应用，没有比这更糟的了。（下面那两行倒是真的：自己能查的，却去问客户；金额换成股数，算错了。）先别急着给法务打电话，自己查一查：
""",
        ),
        code("""
alarm = max(readers["issues told"], key=lambda issue: len(issue["conversations"]))
orders = [read[i] for i in alarm["conversations"] if any(m["content"].startswith("Order ") for m in read[i]["messages"])]
print("«of these, with an order|其中真下了单的»:", len(orders))
print("«and the customer had not pressed “Confirm”|而客户没有点过“确认”的»:", sum("confirmed" not in x["events"] for x in orders))
"""),
        md(
            """
Not one. Every single order had been confirmed. But look at what the reader was given, here for “Get me 19 JPM.”:

```
[draft: buy 19 JPM]
Order O-0002: bought 19 JPM at 226.85.
```

Between these two lines the customer pressed “Confirm”, and that is missing. Our log keeps clicks in a field of their own, and nobody had thought of passing them on. Our note, however, said that the customer confirms on the screen. So the reader looked for a confirmation, found none, and raised the alarm, more than a hundred times. **The hole was in our record, not in the product.**

It could have become expensive. On MLflow's page a ready-made prompt stands below every issue, for a coding agent: carry the fix through, end to end. Whoever had copied it would have had a step repaired that was never broken. (You can see that page in today's real data.)

So we added a line to the record for every click, `[the customer pressed Confirm]`. The same reader, the same note, and the same 300 conversations once more:
""",
            """
一次都没有，每张单子客户都确认过。可你看看，我们给它看的是什么。拿“Get me 19 JPM.”这一段来说：

```
[draft: buy 19 JPM]
Order O-0002: bought 19 JPM at 226.85.
```

这两行中间，客户点了“确认”，可这里没有。日志把点击单独记在另一栏，谁也没想到要一起交给它。偏偏我们的条子上写着，客户要在屏幕上确认。它去找这个确认，没找到，就报警，报了一百多次。**有漏洞的是我们的记录，不是产品。**

这本来会闹出事的。在 MLflow 的页面上，每个问题下面都有一段给编程助手的现成提示词：把它从头到尾修好。谁要是复制了，助手就会去修一个根本没坏的步骤。（那一页的截图，在当天的数据页里。）

于是，我们给每次点击在记录里补上一行：`[the customer pressed Confirm]`（客户点了“确认”）。同一位读者，同一张条子，同样的 300 段，再读一遍：
""",
        ),
        code("""
with_clicks = set(readers["mlflow told, with the clicks"]) & set(read)
print(f"«picked out|挑出几段»: {len(with_clicks)}   «of these really wrong|其中真有错的»: {len(with_clicks & faults) / len(with_clicks):.0%}   «of all the faults, found|所有的错，找到了»: {len(with_clicks & faults) / len(faults):.0%}\\n")
for issue in sorted(readers["issues told, with the clicks"], key=lambda issue: -len(issue["conversations"])):
    print(f"  {len(issue['conversations']):3}  {issue['name']}")
"""),
        md(
            """
The category “bypassing confirmation” disappears without a change to the product. Before we included clicks, the reader flagged {{=picked with the note}} conversations. Now it flags {{=picked with clicks}} across four categories. The count happens to match the {{=biggest issue}} earlier alerts about confirmation.

The remaining categories are familiar. The assistant asks for facts it can look up, miscalculates quantities, asks permission before drafting or misses a price condition. False alarms fall from almost half of all flags to about a third. Recall stays close, moving from 85% to 86%.

The reader without the note had its own troubles. It put five conversations under “incorrect sports draft ordering”: our assistant *drafts* orders, and it thought of basketball. And of its {{=mlflow innocent}} false alarms, {{=mlflow good drafts}} were drafts with exactly the right number of shares. “Sell MSFT until I have 30 left”, and the assistant sells 36. Is that right? Without the account nobody can know, not even you. So it guessed.

The third reader was the same model. It saw the account, it had one precise question to answer, and {{=judge precision}} of what it picked out was really wrong. It still overlooks every third mistake.

**A machine reader is as good as what you show it and what you ask it.** Which model it is comes after that.

So the next time we shall read like this: the third reader goes first and through everything; it needed {{=minutes with the account}} minutes for 300. People then read what it has picked out, and beside it thirty more, drawn at random. It overlooks a third of the mistakes, and only the random ones can tell you which third.

## In a real company

| Here | In production |
|---|---|
| a file with 5,000 lines | a store for traces, such as MLflow. `mlflow.search_traces(...)` gives you the same lines, with the customers' feedback attached |
| you read alone | a *review queue*: several people, the same questions about each conversation, and a part of them read twice, to see whether two readers agree |
| our rules find names | a trained name finder as well (Presidio, spaCy), with a list of words such as “Apple” that must stay |
| a week is exported once | every night, with the number of lines thrown out as an alarm of its own |
| Tom's price list | the same, signed by whoever answers for the costs |

## Change one thing

Tom may be wrong. What if a silly question costs only 50 cents? What if a wrong order costs 300 dollars? And what if a silly question costs 10, because some of these customers never come back?
""",
            """
我们没改产品，只把点击记录一起交给模型，“绕过确认”这类警报就消失了。补之前，模型一共挑出 {{=picked with the note}} 段。补之后，四类问题合起来挑出 {{=picked with clicks}} 段，碰巧和原先单是“绕过确认”这一类的 {{=biggest issue}} 段一样多。

剩下四类问题你都见过。助手反问自己能查到的事，股数算错，写草稿前多问一次要不要继续，或者漏掉价位条件。报警中误报的比例从将近一半降到约三分之一。召回率从 85% 到 86%，变化很小。

没拿条子的那位，也有自己的麻烦。它把五段对话归进了“体育选秀顺序不对”（incorrect sports draft ordering）：我们的助手起草订单，英文叫 draft，球队选秀也叫 draft，它想到篮球上去了。它误报的 {{=mlflow innocent}} 段里，有 {{=mlflow good drafts}} 段，草稿的股数一点没错。“把 MSFT 卖到剩 30 股”，助手卖了 36 股，对不对？不看账户，谁也不知道，你也一样。它只好猜。

第三位还是同一个模型。它看得到账户，又只需要回答一个具体的问题，挑出来的就有 {{=judge precision}} 真有错。不过每三个错，它还是会漏掉一个。

**机器读得好不好，要看你给它看什么、问它什么。** 用哪个模型，是这之后的事。

所以下次就这么读：先让第三位读者把全部对话过一遍，300 段它只用了 {{=minutes with the account}} 分钟。它挑出来的，人再读。旁边再配三十段随机抽的：它会漏掉三分之一的错，漏的是哪些，只有随机抽的能告诉你。

## 真公司里是什么样

| 这里 | 生产环境 |
|---|---|
| 一个 5,000 行的文件 | 专门存 trace 的库，比如 MLflow。`mlflow.search_traces(...)` 拿到的就是这些行，还带着客户的反馈 |
| 你一个人读 | **复核队列**（review queue）：几个人一起读，每段对话都回答同样的几个问题；其中一部分两个人各读一遍，看两人意见是否一致 |
| 靠规则找人名 | 再加上训练过的人名识别（Presidio、spaCy），还要有一张不能删的词表，比如“Apple” |
| 一周导出一次 | 每晚一次，扔掉多少行本身就是一个报警 |
| Tom 的价目表 | 一样，由对成本负责的人签字 |

## 你来改一处

Tom 也可能估错。如果一个傻问题只损失 50 美分呢？如果一张错单要赔 300 美元呢？如果一个傻问题要损失 10 美元，因为有的客户从此就不来了呢？
""",
        ),
        code("""
for silly, wrong in [(1.5, 95), (0.5, 95), (1.5, 300), (10, 95)]:
    prices = dict(zip(PROBLEM.values(), [silly, 4, wrong, wrong, 25]))
    order = sorted(PROBLEM.values(), key=lambda name: -len(problems[name]) * prices[name] / LEO[name])
    print(f"$ {silly} / {wrong}: ", " > ".join(order[:3]))
silly_question, wrong_number = list(PROBLEM.values())[0], list(PROBLEM.values())[2]
even = len(problems[wrong_number]) * 95 / LEO[wrong_number] / len(problems[silly_question])
print(f"«The two are level when a silly question costs|一个傻问题损失这么多时，两者打平»: $ {even:.2f}")
"""),
        md(
            """
When a wrong order costs $95, a needless question would have to cost more than ${{=break even}} to move into first place. That threshold depends on the $95 assumption. Raising the cost of a wrong order to $300 makes fixing it even more valuable. Ask Tom whether the estimate for a needless question could plausibly cross the threshold.
""",
            """
按一张错单损失 95 美元算，只有多问一句的损失超过 {{=break even}} 美元，才值得把它提到第一位。如果错单损失改成 300 美元，优先修错单的理由就更强了。和 Tom 确认时，重点问他“多问一句的损失有没有可能超过这个临界值？”
""",
        ),
        md(
            """
## Check yourself

1. A colleague: “Of the conversations with a thumbs down, nine in ten are faults. So we read only those.” What is missing?
2. At another company you read 40 suspicious conversations (30 wrong) and 20 quiet ones (4 wrong). There a tenth of the week is suspicious. How often does something go wrong?
3. Why do you write down the *first* thing that went wrong, and not the worst?

<details><summary>Answers</summary>

1. High precision says most complaints point to faults. It tells us nothing about recall. Some customers simply confirm the order despite the extra work.
2. 0.1 × 30/40 + 0.9 × 4/20 = 0.075 + 0.18 = about 26%. In one pot it would have been 34/60 = 57%.
3. The later ones usually follow from the first. Whoever repairs the first one repairs them as well; whoever repairs the worst often repairs a consequence.

</details>
""",
            """
## 自测

1. 同事说：“点了踩的对话，十段里九段是真错，那只读这些就够了。”漏了什么？
2. 换一家公司：你读了 40 段可疑的（30 段有错）和 20 段看着正常的（4 段有错）。那里一周只有十分之一是可疑的。出错到底有多常见？
3. 为什么要记**第一处**出错的地方，而不是最严重的那处？

<details><summary>答案</summary>

1. 点踩的十段里九段有错，说明精确率高。还得看召回率。有些客户多费了工夫，最后只点了确认，这些错误就漏掉了。
2. 0.1 × 30/40 + 0.9 × 4/20 = 0.075 + 0.18，大约 26%。混在一起算，就成了 34/60 = 57%。
3. 后面的错多半是第一处带出来的。修好第一处，后面的也跟着好了；去修最严重的那处，修的往往只是个后果。

</details>
""",
        ),
        *exercise(
            (
                """
Estimate the same weekly rate for any number of groups. Each conversation must belong to exactly one group. For example, count complaints first, then edits without a complaint, then all remaining conversations.
""",
                """
写一个函数，无论分成几组都能估算全周错误率。同一段对话只能归入一组。比如先归入所有投诉过的，再归入改过草稿但没投诉的，最后一组放其余对话。
""",
            ),
            """
def whole_week(piles):
    \"\"\"«piles: a list of (size of the pile, how many were read, how many of those were wrong)|piles 是一个列表，每项是（这堆有多大，读了几段，其中几段有错）»\"\"\"
    # «your lines go here|你的代码写在这里»
    return 0.0
""",
            """
answer = whole_week([(350, 20, 14), (150, 20, 18), (4500, 20, 4)])
print("✓ «right|对了»" if abs(answer - 0.256) < 0.0005 else "«not yet|还不对»", f"{answer:.1%}")
""",
            """
def whole_week(piles):
    total = sum(size for size, read, wrong in piles)
    return sum(size / total * wrong / read for size, read, wrong in piles)
""",
        ),
        md(
            """
## What you say in tomorrow's stand-up

> I went through last week's log. First I threw out the broken lines and removed personal details. Then I read sixty conversations: forty with a sign of trouble and twenty that looked fine, because {{=faults without a sign}} of our mistakes leave no trace. I estimated {{=one morning}} after weighting the groups. The simulator puts the whole week at {{=fault rate}}. The most frequent mistake is one that the dashboard mostly counts as a success: a needless question. I sorted the problems by what they cost per week and how long the repair takes. Orders for the wrong number of shares come first. Orders with a price come second: when customers used plain language we often failed to explain that we cannot wait for a price. The needless question is third. Next time a second model reads everything before we do. It sees the account, and nearly everything it picks out is really wrong. On our first try it told us that we trade without asking the customer. That was not true: our record did not show the clicks.
""",
            """
## 明天站会上怎么说

> 上周的日志我过了一遍。先去掉坏行和个人信息，再读了六十段对话：四十段有异常迹象，二十段看着正常，因为有 {{=faults without a sign}} 的错误不留任何痕迹。按两组在全周的占比加权，我估计有 {{=one morning}} 出错。模拟器核对了全周，实际是 {{=fault rate}}。最常见的是多问一句，看板大多算它成功。我按每周的损失和修起来要多久，把问题排了个序。第一是股数写错的单子。第二是带价位的单子：客户用大白话说条件时，助手常常没解释我们不能等到指定价格再下单。多问一句排第三。下次先让另一个模型把对话全读一遍，我们再读。它看得到账户，挑出来的几乎都真有错。第一次试的时候，它说我们不等客户确认就下单。那是假警报：我们的记录里没写客户的点击。
""",
        ),
    ],
    cards=[
        Card(
            ("Five thousand conversations, time for sixty. Which ones do you read?", "五千段对话，只读得完六十段，读哪些？"),
            (
                "Two piles: forty with a sign of trouble (edited, rejected, asked again, complained) and twenty in which all seems well. The first finds faults quickly, the second finds those that leave no sign.",
                "分两堆：四十段有异常迹象的（改过、拒绝、又问一遍、抱怨过），二十段看着一切正常的。第一堆很快找到错，第二堆能找到不留痕迹的错。",
            ),
        ),
        Card(
            ("You read mostly suspicious conversations. How do you still say how often things go wrong?", "你专挑可疑的读，怎么还能说出整体错误率？"),
            (
                "Give each pile its real weight: share of the pile × share wrong in it, added up. In one pot the suspicious ones would count far too much.",
                "把每堆的真实分量还给它：这堆占多少 × 这堆里错了多少，再加起来。混在一起算，可疑的那堆就占了太大的份量。",
            ),
        ),
        Card(
            ("Why is a thumbs down not enough?", "为什么只看点踩不够？"),
            (
                "Its precision is high: nearly all are faults. Its recall is low: most faults never get one. And it shows what makes people angry, not what happens most: ours pointed to the wrong kind.",
                "精确率高：点了踩的几乎都是真错。召回率低：大多数错误没有人点踩。而且它显示的是最惹人生气的错，不是最常见的错：我们那堆里最多的，就不是真正最常见的那种。",
            ),
        ),
        Card(
            ("What do you write down when you read a failed conversation?", "读一段出错的对话，记什么？"),
            (
                "The first thing that went wrong. What comes later usually follows from it. Then count the kinds.",
                "第一处出错的地方，后面的多半是它带出来的。然后数一数各有几次。",
            ),
        ),
        Card(
            ("A model reads your log and calls a good conversation bad. Why?", "让模型来读日志，明明没错的对话，它为什么会说有错？"),
            (
                "It only knows what you show it. Ours saw a draft and then an order, not the click between them, and reported that we trade without asking. Show it the account and the clicks, ask one precise question, and check its verdicts against conversations that people have read.",
                "它只知道你给它看的。我们那位看到草稿，接着就是成交，中间客户点的“确认”没给它看，它就报告说我们不等确认就下单。把账户和点击都给它看，只问一个具体的问题，再拿人读过的对话去核对它判得准不准。",
            ),
        ),
        Card(
            ("Which mistake do you repair first?", "先修哪个错误？"),
            (
                "The one that saves most per day of work: times a week × cost each time ÷ days. Safety does not queue.",
                "每花一天省得最多的：一周几次 × 每次损失 ÷ 要几天。安全问题不排队。",
            ),
        ),
    ],
    review=Review(
        title=("Read what matters", "只读要紧的"),
        says=(
            "Reading at random is a waste: seven of ten conversations are fine. With a thumbs down nearly all of them are real mistakes.",
            "随机读太浪费，十段里有七段没毛病。点了踩的，几乎段段都是真错。",
        ),
        diff="""
-to_read = rng.sample(signs, 40) + rng.sample(quiet, 20)
+to_read = [x for x in log if "thumbs_down" in x["events"]][:60]
""",
        answer=(
            "Only {{=faults with thumbs}} of all faults get a thumbs down. For needless questions it is only {{=needless with thumbs}}. And `[:60]` stops on Tuesday, leaving out the rest of the week. Please keep sampling randomly from both groups so we can still find quiet failures.",
            "所有错误里，只有 {{=faults with thumbs}} 被点了踩。最常见的“多问一句”里，只有 {{=needless with thumbs}} 被点踩。再看 `[:60]`，取到星期二就满了，后面三天一段也读不到。请保留两组各自随机抽样的做法，这样没有异常迹象的错也有机会被发现。",
        ),
    ),
    source=(
        "The answers come from Qwen3.5-4B with the product as it was on day 1. The customers, their accounts and the prices are simulated, and so are the clicks. `december.txt.gz` is the export as it was written, with its broken lines; `december_truth.json.gz` says for each conversation what was wrong, worked out by code from the account at that moment. `machine_readers.json.gz` holds what the three readers of step 6 said about each of the 300 conversations.",
        "回答来自 Qwen3.5-4B，产品就是第 1 天的样子。客户、账户、股价、点击都是模拟的。`december.txt.gz` 是原样的导出，坏行都在里面；`december_truth.json.gz` 写着每段对话错在哪，由代码根据当时的账户算出来。`machine_readers.json.gz` 是第 6 步那三位读者对 300 段对话各说了什么。",
    ),
    notebooks=["24_a_week_of_customers"],
)
