"""One agent against a team of agents: a team that fails in its own way, its repair, and an exam whose rule was written before the numbers."""

from kit import Card, Day, Message, Review, code, exercise, md

DAY = Day(
    slug="one_agent_or_several",
    title=("One agent, or several?", "一个 agent，还是好几个？"),
    goal=(
        "Build a team of agents and find out why all four researchers looked up the wrong company. Test when a team does better than a single agent.",
        "搭一个 agent 团队，查清为什么四名研究员都找错了公司。再用同一批题比较，什么情况下团队比单个 agent 更合适？",
    ),
    topics="multi-agent · supervisor · hand-offs · cost",
    asked=("When do you need several agents, and when is one enough?", "什么时候要用多个 agent，什么时候一个就够？"),
    minutes=75,
    real=(
        "Real models gave every answer, and the figures come from reports filed with the US regulator. The competitor is invented",
        "每个回答都是真模型给的，数字来自提交给美国监管机构的财报。竞争对手是编的",
    ),
    words=["multi-agent", "planner", "supervisor", "fan-out", "prefix-cache", "paired", "confidence-interval", "best-of-three"],
    inbox=[
        Message(
            "sofia",
            "9:00",
            (
                "Have you seen this? A competitor advertises “a team of **eight AI analysts** working for you”. We have one. Do we need a team as well?",
                "看到了吗？竞争对手打广告：“**八位 AI 分析师**组成的团队为您服务”。我们只有一个。是不是也得弄个团队？",
            ),
        ),
        Message("jonas", "9:08", ("Eight analysts, eight bills. Just saying.", "八个分析师，八份账单。我就说这一句。")),
        Message(
            "mei",
            "9:15",
            (
                "Fair question, so give it a fair test. Try a dozen questions first and *read* them. And write down **now** which result would make us say yes; once the numbers are on the table, everybody finds reasons for what they wanted anyway.",
                "问得好，那就公平地考一场。先拿十来道题试跑，一条条**读**。还有，什么样的结果算“要”，**现在**就写下来。等数字摆上桌，谁都能替自己本来就想要的找出理由。",
            ),
        ),
    ],
    cells=[
        md(
            """
## The situation

Customers ask TradeAssist about companies. Some want one figure about one company. Others want to compare eight. So far one {{agent}} does all of it, in a conversation that grows with every report it opens.

In a {{multi-agent|team of agents}}, one agent can look up a company while another checks a different one. But what if the message assigning the work leaves out the company name? We'll trace that mistake, fix it and run a comparison. Each approach gets the same model, tools, questions and total allowance of model calls.

## Step 1 · A team is three functions

Behind the advertisement there is this:

- A **{{planner}}** asks the model once: which lookups does this question need?
- A **researcher** is an agent like yours, with an empty conversation and one lookup to do. There can be many, all at work {{fan-out|at the same time}}.
- A **writer** asks the model once more: here is the question, here is what was found, write the answer.

This is one of the first questions we gave to our team, and the plan it made:
""",
            """
## 场景

客户会向 TradeAssist 打听公司。有的只问一家公司的一个数，有的要把八家放在一起比。到现在为止，都是一个 {{agent}} 从头做到尾，在同一段对话里，每打开一份财报，对话就长一截。

如果把任务分给多个 agent，每个研究员就可以同时查一家公司。这样的系统叫{{multi-agent|多 agent 团队}}。可要是分配任务时漏传了公司名呢？先把这次失误查清楚，再和单个 agent 比一比。两边用同样的模型、工具和考题，模型调用的总次数上限也相同。

## 第 1 步 · 团队就是三个函数

广告背后，其实是这么回事：

- **{{planner|拆活的}}**（planner）调用一次模型：这道题要查哪几样？
- **研究员**（researcher）就是你那种 agent，对话是空的，手里只有一件要查的事。可以有很多个，{{fan-out|同时开工}}。
- **写答案的**（writer）再调用一次模型：这是问题，这是查到的东西，写出回答。

下面是我们最早交给团队的几道题之一，和它拆出来的活：
""",
        ),
        code("""
from tradeassist.notebook import load, table

data = load("one_or_several.json.gz")
trial = data["first trial"]["four researchers"]             # «a real run of our team; every message was recorded|我们的团队真跑过的一次，每条消息都录下来了»
first = trial["first"]
print(trial["question"])
table(["subject", "request"], [[lookup["subject"], lookup["request"]] for lookup in first["plan"]])
"""),
        md(
            """
The plan has one lookup per company. `subject` identifies the company and `request` says what to find. Watch which fields the code actually passes on. This exercise replays recorded responses, using the exact message to look up each researcher's reply.
""",
            """
计划里每家公司对应一次查询。`subject` 写查哪家公司，`request` 写要查什么。留意下面的代码把哪几栏传给了研究员。这里用的是实际运行记录，程序根据发给研究员的原文，找出当时收到的回复。
""",
        ),
        code("""
from concurrent.futures import ThreadPoolExecutor

def planner(question, recording):
    \"\"\"«One call to the model: the question goes in, a list of lookups comes out.|调用一次模型：进去一个问题，出来一串要查的事。»\"\"\"
    return recording["plan"]

def researcher(message, recording):
    \"\"\"«An agent with an empty conversation. This message is all it knows.|一个对话空白的 agent。它知道的，就只有这条消息。»\"\"\"
    return recording["heard"][message]

def team(question, recording, message_for):
    lookups = planner(question, recording)
    messages = [message_for(lookup, question) for lookup in lookups]
    with ThreadPoolExecutor(len(messages)) as pool:         # «all researchers start at the same time|所有研究员同时开工»
        findings = list(pool.map(lambda message: researcher(message, recording), messages))
    return messages, findings

def only_the_request(lookup, question):
    \"\"\"«What our code said to a researcher.|我们的代码对研究员说的话。»\"\"\"
    return lookup["request"]

def show(recording, findings):
    rows = []
    for lookup, finding in zip(recording["plan"], findings):
        handed_over = "; ".join(finding["figures"]) or finding["said"][:420] or "«nothing|什么都没有»"
        rows.append([lookup["subject"], handed_over, finding["source"], finding["reports opened"], finding["steps"]])
    return table(["«researcher for|负责»", "«hands over|交回来的»", "«found in|出处»", "«reports opened|打开了几份年报»", "«steps|步数»"], rows)

messages, findings = team(trial["question"], first, only_the_request)
show(first, findings)
"""),
        md(
            """
Four companies, and four times 0.88. Look at the column “found in” before you read on. Whose report is that?

<details><summary>Answer</summary>

`aapl` is the ticker of **Apple**. Nobody had asked about Apple.

</details>

One of the researchers even said so. And the writer?
""",
            """
四家公司，四个 0.88。先别往下读，看看“出处”那一列：那是谁家的年报？

<details><summary>答案</summary>

`aapl` 是**苹果**的股票代码。根本没有人问过苹果。

</details>

研究员自己其实写明了。那写答案的呢？
""",
        ),
        code("""
print("«a researcher:|一位研究员：»", findings[0]["said"])
print()
print("«the writer:|写答案的：»")
print(first["answer"])
"""),
        md(
            """
The writer had been asked for four figures, and it wrote four figures. The answer looks proper, with a winner and a source, and 0.88 (it made “88.00%” of it) does stand in a real report. It is only the wrong company, four times.

Why did they all go to Apple? Do what you would do with people: look at what the four were told.
""",
            """
问它要四个数，它就写了四个数。看上去很像样，有第一名，有出处，0.88（它写成了 88.00%）也确实在一份真实的年报里。只是公司错了，四个全错。

为什么四个人都跑去查苹果？换成是人，你会怎么查，现在就怎么查：看看当时对那四位说了什么。
""",
        ),
        code("""
for message in messages:
    print("-", message)
"""),
        md(
            """
Four times the same sentence, and no company in it. The planner had written the company into the field `subject`. Our code passed on only the field `request`. A person would have asked “which company?”. A model takes one.

One agent cannot make this mistake: it has the customer's question in front of it all the time. A team adds a **hand-off**. **Every hand-off can lose something, and nobody notices, because everyone has done exactly what they were told.** So checking the plan is not enough. Read what the researcher received.

The obvious repair: give every researcher the customer's whole question. Then nothing can get lost on the way.
""",
            """
一模一样的一句话说了四遍，里面没有公司名。拆活的把公司写在了 `subject` 这一栏，而我们的代码只把 `request` 这一栏交了出去。换成人，会回头问一句“哪家公司？”；模型不问，自己挑一家。

单个 agent 不可能犯这种错：客户的问题一直摆在它眼前。团队多了一道**任务交接**（hand-off）。**每交接一次，都可能丢点什么，而且没有人会发现，因为每个人都照着吩咐做了。**所以只检查计划还不够，还得看研究员实际收到了什么。

最容易想到的改法：把客户的整个问题给每个研究员，路上就什么都丢不了。
""",
        ),
        code("""
def the_whole_question(lookup, question):
    return f"{lookup['subject']}: {lookup['request']}\\n\\nThe customer's question: {question}"

second = trial["second"]                                    # «the same question, asked again with this change|同一道题，改了这一处以后又跑了一遍»
messages, findings = team(trial["question"], second, the_whole_question)
print("«the answer in the end|最后的回答»:", " ".join(second["answer"].split())[:160], "\\n")
show(second, findings)
"""),
        md(
            """
Read it slowly. Three of the four came back with nothing. The fourth, sent out for GIS, brought the figures of **all four** companies. And look at the reports they opened.

Every researcher had looked up every company: four searches, four reports, four calculations, until its steps were used up. Each of them tried to do the whole job, and three did not finish. The final answer is right all the same, by luck: one of them got through with its very last step. It cost 946,000 {{token|tokens}}; the first attempt had needed 82,000. The words “the customer's question” were stronger than the words “your part”.

So: not the whole question, but not without the company either.
""",
            """
慢慢读。四个里有三个空手而归；派去查 GIS 的那位，交回来的是**四家**公司的数。再看看每个人打开了几份年报。

原来每个研究员都把四家公司查了一遍：搜四次，开四份年报，算四次，直到步数用光。每个人都想一个人干完全部的活，三个没干完。最后的回答还是对的，那是运气好：有一位刚好在最后一步做完了。这一次花了 94.6 万个 {{token}}，第一次只要 8.2 万。“客户的问题”这几个字，比“你这一份”分量更重。

所以：整个问题不能给，公司名又不能少。
""",
        ),
        code("""
def the_company_and_the_request(lookup, question):
    return f"{lookup['subject']}: {lookup['request']}"

third = trial["third"]
messages, findings = team(trial["question"], third, the_company_and_the_request)
show(third, findings)
"""),
        md(
            """
Four right figures, and each researcher did its own part and nothing else.

Compare the three attempts. Leaving out the company sent everyone to Apple. Including the full question sent everyone after all four companies. Sending just the assigned company and the request worked here. That is the difficulty of handing out work: **tell a researcher too little, and it works on the wrong thing. Tell it too much, and it does everything.**

You find such failures by reading, and in no other way. Both times the program ended without an error, and a dashboard would have counted one more finished conversation.

## Step 2 · “Did not finish”

A second design assigns work as it goes. A {{supervisor}} uses a tool called `task` to start a researcher. It can read a result before deciding what to ask next. Here the customer needs a single figure for one company.
""",
            """
四个数全对，而且每个研究员只做了自己那一份。

对比三次尝试。漏掉公司名，所有人都跑去查苹果。附上完整问题，每个人又把四家公司全查了一遍。这次传给每人的只有他负责的公司和要查的内容，刚好够用。给 agent 派活，难就难在这里：**说得太少，它去干不相干的事；说得太多，它把所有的事都干了。**

这种错只有读了才找得到，没有别的办法：两次程序都没有报错，看板上都只会多记一次“顺利完成”。

## 第 2 步 · “Did not finish”

还有一种办法，先派一项任务，收到结果后再决定下一步。负责这样分派工作的 agent 叫{{supervisor|主管（supervisor）}}。它每调用一次 `task` 工具，就派出一名研究员。下面这道题只需要查一家公司的一项数字。
""",
        ),
        code("""
stuck = data["first trial"]["stuck"]
print(stuck["question"])

def conversation(steps):
    rows, colors = [], []
    for step in steps:
        if step[0] == "call":                               # ["call", tool, arguments]
            rows.append(["«supervisor|主管»", f"{step[1]}({step[2]})"])
        else:                                               # ["result", text]
            rows.append(["«what came back|回来的»", step[1]])
        colors.append("bad" if "did not finish" in rows[-1][1] else "")
    return table(["", ""], rows, colors)

conversation(stuck["before"])
"""),
        md(
            """
Read it from top to bottom. Two things went wrong.

- The customer had written “CB”. The supervisor wanted to be helpful and added “(Coinbase)”. But CB is **Chubb**, an insurance company. So a researcher searched for the wrong company for 17 steps and found nothing.
- What came back was “This lookup did not finish”. You know this kind of message from {{#read_the_failures_first}}: it says neither what was tried nor what to do instead. So the supervisor asked again, word for word, and once more, until all 48 model calls allowed for this question, those of the researchers included, were used up. The customer got nothing at all.

We changed four things, for the single agent and for the teams alike:

| Rule | Who sees to it |
|---|---|
| the company is the one the customer wrote, letter by letter | code finds the ticker in the question and adds it to the message |
| whoever has one step left hands in what it has | code says so at the last step |
| a lookup without a result says what it tried and what it saw last | code writes that message |
| the last three calls belong to whoever writes the answer | code counts |

The same question after the repairs:
""",
            """
从上往下读。出了两个错：

- 客户写的是“CB”。主管想帮忙，自己加了一句“(Coinbase)”。可 CB 是**安达保险**（Chubb）。于是研究员替一家不相干的公司查了 17 步，什么也没找到。
- 交回来的话是“This lookup did not finish”（这次查询没做完）。这种报错你在{{#read_the_failures_first}}见过：既不说试过什么，也不说该怎么办。于是主管一字不差地又派了一遍，再一遍，直到这道题的 48 次模型调用（研究员的也算在内）全部用光。客户什么都没等到。

我们改了四处，单个 agent 和团队一视同仁：

| 规矩 | 由谁来保证 |
|---|---|
| 查哪家公司，以客户写的为准，一个字母都不改 | 代码从问题里认出股票代码，加进消息 |
| 只剩一步的时候，有什么先交什么 | 最后一步由代码提醒 |
| 查询没有结果，要说清楚试过什么、最后看到了什么 | 这句话由代码来写 |
| 最后三次调用，留给写答案的那位 | 代码来数 |

修好以后，同一道题：
""",
        ),
        code("""
print("«What the researcher read:|研究员读到的消息：»")
print(stuck["the researcher was told"])
conversation(stuck["after"])
"""),
        md(
            """
Look at the supervisor: it makes the **same mistake again** and writes “Coinbase”. The researcher even repeats the wrong name. But below the supervisor's words stands the line that code has added, “Company: CB, as the user wrote it”, and so the researcher opened `cb-20211231.htm`, the report of Chubb. 20.85% is right, and it took 10 model calls in all, where 48 had not been enough.

We did not teach the model to know better. We made sure that its slip does no harm. It is the same idea as on {{#instructions_in_a_filing}}: there the model may be fooled, and code still compares the draft with the customer's own words.

## Step 3 · All at the same time

If four researchers are at work together, how long does the customer wait? Here are the four lookups of one question, with the seconds each of them really took:
""",
            """
看主管：它**又犯了同一个错**，写的还是“Coinbase”，连研究员的回话里也跟着叫错了名字。可是在主管的话下面，多了代码加上去的一行：“Company: CB, as the user wrote it”（公司：CB，以客户写的为准）。所以研究员打开的是 `cb-20211231.htm`，安达保险的年报。20.85% 是对的，前后一共调用了 10 次模型；之前 48 次都不够。

我们没有把模型教得更懂事，只是让它的失误闯不了祸。和{{#instructions_in_a_filing}}是同一招：模型可能会上当，可代码还会拿草稿去对一遍客户的原话。

## 第 3 步 · 同时开工

四个研究员一起干活，客户要等多久？下面是一道题的四次查询，每次实际花了多少秒：
""",
        ),
        code("""
import time

example = data["example"]                                   # «a question from the exam, with every step of the team|考卷里的一道题，团队的每一步都在»
seconds = {name: found["seconds"] for name, found in example["found"].items()}
print(seconds)

SPEED = 50                                                  # «played 50 times as fast|按 50 倍速播放»

def look_up(name):
    time.sleep(seconds[name] / SPEED)

for at_once in (1, 2, 4):
    start = time.perf_counter()
    with ThreadPoolExecutor(at_once) as pool:
        list(pool.map(look_up, seconds))
    waited = (time.perf_counter() - start) * SPEED
    print(f"«{at_once} at a time: about {waited:.0f} seconds|同时 {at_once} 个：大约 {waited:.0f} 秒»")
"""),
        md(
            """
If all four lookups start together, you wait for the slowest. Here `sleep` replays recorded durations at 50 times normal speed. Planning, writing and competition for the same hardware can make a real team slower. We'll measure the whole job in step 5.

## Step 4 · The rule comes before the numbers

A team can be better, cheaper or faster, and it can be two of those and not the third. What is worth what? Mei wants the answer *before* anybody has seen a result. This is what we wrote down:
""",
            """
四次查询同时开始，等最慢的那次查完就行。这里用 `sleep` 把录下的时长按 50 倍速回放。真跑起来，还要花时间拆题、汇总，几个研究员也可能共用一块显卡。第 5 步再看客户从提问到拿到答案等了多久。

## 第 4 步 · 先有规则，再看数字

团队可能答得更好、更便宜，或者更快，也可能占了两样、丢了第三样。哪样值多少？Mei 要在任何人看到结果**之前**就有答案。我们当时写下的是：
""",
        ),
        code("""
def split_it(low, price, seconds):
    \"\"\"«Give this kind of question to a team? low: the bad end of the 95% interval of the points gained.|这一类题要不要交给团队？low：多对的点数，95% 区间里最差的那头。»
    «price and seconds: compared with one agent; 1 means the same.|price、seconds：和一个 agent 相比，1 表示一样。»\"\"\"
    surely_better = low > 0
    hardly_worse = low >= -0.05                             # «at worst five points|最坏差五个点»
    saves_a_lot = price <= 0.7 or seconds <= 0.7            # «at least three tenths off|至少省三成»
    return surely_better or (hardly_worse and saves_a_lot)
"""),
        md(
            """
Read `low` as the lower end of the confidence interval for the team's accuracy minus the single agent's accuracy. A positive lower end is enough to pick the team. The other route allows a small drop only if the team saves enough money or time. We set these criteria before seeing scores.

## Step 5 · The exam

240 questions about real companies, 40 of each kind. The figures were calculated from what the companies filed, so there is a right answer for each one. A question counts only if **every** figure in the answer is right and stands next to the right company. The twelve questions of our first trial are not among them; an exam must not contain the questions you repaired things with.
""",
            """
先读懂 `low`。用团队正确率减单个 agent 的正确率，算出的差值有一个置信区间，`low` 就是它的下限。下限大于零，团队凭正确率胜出。否则，只有可能的降幅在允许范围内，且成本或时间节省得够多，才选团队。条件要在看成绩之前定好。

## 第 5 步 · 考试

240 道题，问的都是真实的公司，每类 40 道。数字是照着公司提交的财报算出来的，所以每一个都有正确答案。一道题里**每个**数都对，而且都写在对的公司旁边，才算答对。我们最早试跑的那十二道不在里面：拿来修过东西的题，不能再拿来考试。
""",
        ),
        code("""
from statistics import mean, median

groups = {
    "wide-1": "«1 company|1 家公司»",
    "wide-2": "«2 companies|2 家公司»",
    "wide-4": "«4 companies|4 家公司»",
    "wide-8": "«8 companies|8 家公司»",
    "steps": "«1 company, two steps in a row|1 家公司，两步，后一步要等前一步»",
    "hard": "«hard questions|难题»",
}
ways = {"one agent": "«one agent|一个 agent»", "team with a plan": "«team with a plan|先拆活的团队»", "team with a supervisor": "«team with a supervisor|有主管的团队»"}
group_of = {question["id"]: question["group"] for question in data["questions"]}

def runs(way, group):
    \"\"\"{question: run}\"\"\"
    return {run["question"]: run for run in data["runs"] if run["way"] == way and group_of[run["question"]] == group}

rows = []
for group, name in groups.items():
    rows.append([name] + [f"{sum(run['right'] for run in runs(way, group).values())} / {len(runs(way, group))}" for way in ways])
table(["«questions about|问的是»", *ways.values()], rows)
"""),
        md(
            """
Read it line by line. With one company there is nothing to divide, and nobody had expected much of a difference. *Two steps in a row* was bound to go badly for a plan: “In which year did revenue grow fastest? And what was the current ratio **in that year**?” The second lookup needs the result of the first, but a plan is written before anything is known. So one researcher went looking for the year while another set out, at the same moment, for the ratio of whatever year the plan had guessed.

With four companies the team with a supervisor comes first: {{=lead wide-4 n}} of the 40 questions right, against {{=one wide-4 n}}. Remember this line, our rule will come back to it.

But eight companies, that is what the advertisement is about. And there the one agent is ahead again, with {{=one wide-8 n}} of 40. The team with a supervisor gets {{=lead wide-8 n}}, the team with a plan {{=plan wide-8 n}}.

Are the researchers so much worse than our agent? For once, count single figures and not whole questions:
""",
            """
一行一行看。只问一家公司，没什么可分的，谁也没指望差多少。“前后两步”那一类，先拆活的团队本来就凶多吉少：“哪一年营收增长最快？**那一年**的流动比率是多少？”第二次查询要用第一次的结果，可计划是在什么都还不知道的时候写的。于是一位研究员去找是哪一年，另一位同时出发去查比率，查的却是计划瞎猜的那一年。

四家公司，有主管的团队第一：40 道题对了 {{=lead wide-4 n}} 道，一个 agent 对了 {{=one wide-4 n}} 道。记住这一行，后面按规则做决定时还会回来看它。

可是八家公司，那才是广告里吹的。结果又是一个 agent 领先，40 道对了 {{=one wide-8 n}} 道；有主管的团队 {{=lead wide-8 n}} 道，先拆活的团队 {{=plan wide-8 n}} 道。

难道研究员比我们那个 agent 差这么多？这回不数整道题，数单个的数：
""",
        ),
        code("""
rows = []
for group in ("wide-2", "wide-4", "wide-8"):
    companies = int(group.split("-")[1])
    for way, name in ways.items():
        wrong = [len(run["why"]) for run in runs(way, group).values()]      # «wrong figures, question by question|一道题一道题地数，错了几个数»
        right = 1 - sum(wrong) / (companies * len(wrong))
        rows.append([groups[group], name, f"{right:.0%}", f"{wrong.count(0) / len(wrong):.0%}", f"{right ** companies:.0%}"])
head = ["", "", "«single figures right|单个的数答对了多少»", "«whole questions right|整道题全对»", "«expected, if every slip comes by itself|如果各错各的，应该是»"]
table(head, rows)
"""),
        md(
            """
On eight-company questions the one agent gets {{=figures one}} of individual figures right, the planned team {{=figures plan}} and the supervised team {{=figures lead}}. Those rates are close. Why do the teams get fewer whole answers right?

Start with a simplified example. Suppose each of eight figures has an 88% chance of being right and the eight results are independent. The chance of getting all eight right is about 36%.

$$0.88^8 ≈ 0.36$$

The last column gives this estimate for each row. The team with a plan comes close. The same reasoning works for ten independent steps with a 90% success rate each. Only about 35 runs in 100 will get through all ten.

The one agent does better than the formula, because its mistakes come in bundles. What it has learned with the first company (where the figure stands, and what it is called there) helps with the other seven. And when it does go wrong, it can go wrong completely: {{=too long questions}} times it kept searching until the conversation was longer than the model can read, 131,072 {{token|tokens}}, and everything it had found by then was gone, {{=one too long}} figures in all. And once it had seven of the eight ratios and wrote all of them a hundred times too large, 72.58 instead of 0.73. (The supervisor is somewhere in between: it words all its orders alike, so one misunderstanding hits every company at once.)

So what went wrong? We read every single wrong figure and wrote down the reason:
""",
            """
八家公司的题，单看每个数字，单个 agent 的正确率是 {{=figures one}}，先拆活的团队是 {{=figures plan}}，有主管的团队是 {{=figures lead}}。三个数很接近，为什么按整道题算，两种团队答对的都更少？

先算一个简化的例子。假设每个数字答对的概率都是 88%，而且八个结果**相互独立**，也就是知道其中一个对不对，并不会改变其余七个答对的概率。八个都对的概率就只有约 36%。

$$0.88^8 ≈ 0.36$$

最后一列就是按这个假设算出的整题正确率，先拆活的团队和估计值很接近。同样，如果一个流程有十步，每步成功率都是九成，而且各步相互独立，连做十步全成功的概率也只有约 35%。

一个 agent 的成绩比公式好，因为它的错误是扎堆的。查第一家公司学到的东西（这个数在哪、在财报里叫什么），查后面七家时都用得上。而一旦出错，也可能全军覆没：有 {{=too long questions}} 道题，它一直找、一直找，直到对话长过了模型读得下的长度，131,072 个 {{token}}，之前找到的也全没了，一共丢了 {{=one too long}} 个数。还有一次，八个比率它查对了七个，写答案时却统统写大了一百倍，0.73 写成 72.58。（主管介于两者之间：它派的活句句一个样，理解错一次，每家公司一起错。）

那到底错在哪？每一个错了的数我们都读了，记下了原因：
""",
        ),
        code("""
from collections import Counter

REASONS = {
    "period": "«the order named another year than the customer|派活时写的年份，和客户问的不一样»",
    "company": "«the order was about another company|派活时把公司认成了别家»",
    "rounded": "«rounded before it was handed over|交回来之前先四舍五入了»",
    "nothing": "«the researcher found nothing|研究员没查到»",
    "answer": "«lost in the answer: miswritten, recalculated, forgotten|写答案时弄丢的：抄错、重算、漏掉»",
    "too long": "«the conversation was full, all was lost|对话装不下了，全部作废»",
    "figure": "«a wrong figure taken out of the report|从财报里拿错了数»",
}
why = {way: Counter() for way in ways}
for group in ("wide-2", "wide-4", "wide-8"):
    for way in ways:
        for run in runs(way, group).values():
            why[way].update(run["why"].values())            # «one reason for each wrong figure|每个错了的数，记一个原因»
table(["«wrong figures|错了的数»", *ways.values()], [[text, *(why[way][reason] for way in ways)] for reason, text in REASONS.items()])
"""),
        md(
            """
The last line is nothing special: taking a wrong figure out of a report is something this model does, alone or in company.

The first two lines are. {{=retold}} figures of the team with a plan, and {{=lead retold}} of the team with a supervisor, were lost in the order already, before anybody had opened a report. One agent never loses a figure this way. Here are two that the plan lost:
""",
            """
最后一行不稀奇：从财报里拿错数，这个模型独自干活会犯，在团队里也会犯。

稀奇的是头两行。先拆活的团队有 {{=retold}} 个数，有主管的团队有 {{=lead retold}} 个，在派活的那句话里就已经丢了，那时候谁都还没打开财报。单个 agent 一个都没这样丢过。看计划弄丢的两个：
""",
        ),
        code("""
asked = {question["id"]: question["question"] for question in data["questions"]}
for question, ticker in [("wide-4:ratio:ATVI-PEP-VSEC-WYNN:2025-04-07", "WYNN"), ("wide-4:growth:AMZN-BROS-CB-GTLS:2026-12-20", "CB")]:
    lookup = next(x for x in data["lookups"] if (x["question"], x["about"], x["way"]) == (question, ticker, "team with a plan"))
    print("«the customer|客户»: ", asked[question][:200], "…")
    print("«the plan|计划»:     ", lookup["asked"])
    print("«came back|回来的»:  ", lookup["said"], "\\n")
"""),
        md(
            """
You know this from the children's game in which a sentence is whispered from ear to ear. The customer said “as of April 7, 2025”. The plan turned it into “ended before or on December 31, 2024”. A reporting period can end in December and the company can file the report months later. The two dates answer different questions. But three of the four researchers, who see nothing except the plan, opened the report of the year before. In the second example the plan believes it knows what CB stands for, and out comes Citigroup.

**Every time a model rephrases a request, it can change what the next agent looks for.** A single agent keeps the original question in view.

A supervisor sees what comes back, so it could notice such a thing. Does it? This is one of its orders, with everything that followed:
""",
            """
小时候玩过传话游戏吧，一句话一个人一个人地往下传。客户说的是“截至 2025 年 4 月 7 日”，计划改成了“2024 年 12 月 31 日或之前结束的”。前一个日期限定的是当时已经公开了什么，后一个日期限定的是财年何时结束。一家公司可以在年底结账，几个月后才公布年报。可研究员只看得到计划，四个里有三个打开了前一年的年报。第二个例子里，计划自以为知道 CB 是谁，结果查出来的是花旗。

**模型转述问题时，一处改动就可能让下一位研究员查错对象。** 单个 agent 没有这道交接，始终能看到客户原话。

主管能看到交回来的东西，按说该发现得了。它发现了吗？下面是它派的一次活，和后来发生的一切：
""",
        ),
        code("""
way, question = "team with a supervisor", "wide-8:growth:ADBE-AMD-CRM-CVS-EA-GOOGL-WSC-XYZ:2021-04-07"
lookup = next(x for x in data["lookups"] if (x["question"], x["about"], x["way"]) == (question, "GOOGL", way))
print("«the customer|客户»: ", asked[question][:190], "…\\n")
print("«the order|派的活»:    ", lookup["asked"], "\\n")
print("«came back|回来的»:    ", lookup["said"].split(" Sources")[0], "\\n")
print("«the answer|最后的回答»:   ", runs(way, "wide-8")[question]["answer"])
"""),
        md(
            """
Read the last sentence of the researcher again. **It had the right figure, 12.77%, and remarked that nobody had asked for it.** The customer had asked for exactly that. But the supervisor had made “fiscal year 2021” out of “its most recent fiscal year”, and in April 2021 hardly any company had finished that year. The researcher knew better, and obeyed. In the answer seven companies of eight are missing, although two researchers had sent the right figure along.

Obeying was not even the worst. In another question the researcher for Tesla got the same impossible order. It had already calculated the right figure, 28.31%. Then it handed over a revenue for 2021, exact to the million, nine months before that year was over.

The supervisor has one more habit. Its instructions say: *“Write tickers and names exactly as the question does, and do not add a company name yourself.”* See how it kept to that:
""",
            """
把研究员的最后一句再读一遍。**正确的数 12.77% 就在它手里，它却特地注明：这不是用户要的。** 客户要的恰恰就是这个。只是主管把“最近的一个财年”写成了“2021 财年”，而在 2021 年 4 月，几乎没有哪家公司的 2021 财年已经结束。研究员明明知道，还是照着吩咐做了。最后的回答里，八家公司缺了七家，其中有两家的正确数字，研究员其实一起交上来了。

照着吩咐做，还不是最糟的。另一道题里，查特斯拉的研究员也接到这样一件不可能的活。它已经把正确的数算出来了，28.31%，最后却交上来一个 2021 年的营收，精确到百万，而那一年还有九个月才过完。

主管还有一个习惯。给它的指令里写着：*“股票代码和公司名，客户怎么写就怎么写，不要自己加公司名。”*看看它听了多少：
""",
        ),
        code("""
several = ("wide-2", "wide-4", "wide-8")
orders = [x for x in data["lookups"] if x["way"] == way and group_of[x["question"]] in several]
named = [x for x in orders if x["named"]]
print(f"«orders|派了几次活»: {len(orders)}    «with a name added|自己加了公司名的»: {len(named)}    «with a wrong name|加错的»: {sum(not x['right name'] for x in named)}")

made_up = {}
for x in named:
    if not x["right name"]:
        made_up.setdefault(x["about"], []).append(x["named"])
most = sorted(made_up, key=lambda ticker: -len(set(made_up[ticker])))[:9]
table(["«ticker|股票代码»", "«the company|其实是»", "«the supervisor called it|主管管它叫»"], [[t, data["companies"][t], "; ".join(dict.fromkeys(made_up[t]))] for t in most])
"""),
        md(
            """
It added a name all the same, more often than not, and {{=lead misnamed}} times the name belonged to somebody else, or to nobody. How many figures were lost because of that? You have seen the number already.

<details><summary>Answer</summary>

{{=lead company}}: second line of the table of reasons. Below every one of these orders stood the line from step 2, the one that code adds: “Company: AWK, as the user wrote it. If the text above names another company, that name is wrong.” So the researcher opened the reports of American Water Works, and handed them over under the name of “Awkward Solutions”.

</details>

**Code can make sure the ticker reaches the researcher.** The researcher's reply still needs checking. We'll see why on the second exam.

The teams have a strength as well, and it stands in the table of reasons. When a researcher finds nothing, one figure is missing. When our one agent found nothing and went on searching, the whole answer was missing. A team limits the damage. What that is worth depends on your customers: can they use seven right figures out of eight?

And what does it all cost?
""",
            """
它照样加，加的比不加的还多，其中 {{=lead misnamed}} 次加的是别人家的名字，或者根本没有这家公司。因为这个查错了公司、丢掉的数，有几个？这个数你其实已经见过了。

<details><summary>答案</summary>

{{=lead company}} 个，就是原因表里的第二行。每次派活的话下面，都有第 2 步里代码加的那一行：“Company: AWK, as the user wrote it. If the text above names another company, that name is wrong.”（公司：AWK，以客户写的为准。上面要是写了别的公司，那个名字是错的。）所以研究员打开的是美国水务（American Water Works）的年报，交上来时用的名字却是“Awkward Solutions”。

</details>

**代码能保证把原始股票代码传给研究员。** 研究员最终查的是不是这家公司，还得看它交回来的证据。第二场考试里就有这样的例子。

团队也有长处，就在刚才那张原因表里。研究员没查到，少的只是一个数；单个 agent 没查到还一直找下去，丢的是整个答案。团队能把损失关在一个小格子里。这值不值钱，要看你的客户：八个数里对了七个，他用得上吗？

那么，这一切要花多少钱？
""",
        ),
        code("""
def price(run, cached=0.1, written=5):
    \"\"\"«In units of one new token: a token from the cache costs a tenth, a written one five times as much.|以“新算一个 token”为单位：缓存里取的只要十分之一，写出来的要五倍。»\"\"\"
    from_cache = run["sent"] - run["computed"]
    return run["computed"] + cached * from_cache + written * run["written"]

teams = list(ways)[1:]
waits = data["alone seconds"]                               # «a few questions of three groups, one at a time|三类题里各挑几道，一次只跑一道»
rows = []
for group, name in groups.items():
    one = mean(price(run) for run in runs("one agent", group).values())
    row = [name] + [f"{mean(price(run) for run in runs(way, group).values()) / one:.1f} ×" for way in teams]
    row += [f"{median(waits[way][group]):.0f}" if group in waits[way] else "" for way in ways]
    rows.append(row)
head = ["", *(f"«price|价钱»: {ways[way]}" for way in teams), *(f"«seconds|秒»: {name}" for name in ways.values())]
table(head, rows)
"""),
        md(
            """
Not eight bills, then. For eight companies a team costs {{=price plan wide-8}} or {{=price lead wide-8}} times as much as the one agent, for four companies about the same.

How can eight agents be so cheap? A model has no memory, so with every step the whole conversation is sent again. When the one agent reaches the eighth company, it still carries the first seven along, step after step. The researchers have short conversations, and each of them is thrown away in the end. All together the teams send no more than the one agent does. But they *write* {{=written plan}} and {{=written lead}} times as much (a plan, orders, reports from everybody), and writing is the dear part.

And the time? Eight researchers at once, and the customer still waits {{=seconds plan wide-8}} or {{=seconds lead wide-8}} seconds where it was {{=seconds one wide-8}}. The writer has to wait for the slowest of them, and here all eight share one graphics card and slow each other down. With more cards there is more to gain; how much, we have not measured. Four researchers get along better on one card: under the supervisor {{=seconds lead wide-4}} seconds instead of {{=seconds one wide-4}}.

What if we spend more on the single agent? Ask it three times and choose {{best-of-three|the answer that agrees most with the other two}}. The code never sees the answer key. Watch the cost column. Three attempts may cost more than either team. We also changed the sampling setting. The first attempt and the teams used {{temperature}} 0, the second and third attempts used 0.7.
""",
            """
所以不是八份账单。八家公司的题，团队的价钱是单个 agent 的 {{=price plan wide-8}} 倍和 {{=price lead wide-8}} 倍；四家公司的题，两边差不多。

八个 agent 怎么会这么便宜？模型没有记忆，每走一步，都要把整段对话重新发一遍。单个 agent 查到第八家公司时，前七家的内容还背在身上，一步一步地背着走。研究员的对话都很短，用完就扔。加起来，团队发出去的并不比单个 agent 多。可它们**写**得多，是 {{=written plan}} 倍和 {{=written lead}} 倍（计划、派活的话、每个人的汇报），而写出来的 token 最贵。

时间呢？八个研究员同时开工，客户还是要等 {{=seconds plan wide-8}} 秒或 {{=seconds lead wide-8}} 秒，单个 agent 是 {{=seconds one wide-8}} 秒。写答案的得等最慢的那一位，而且在我们这里，八个人挤在同一块显卡上，互相拖慢。显卡多了会快一些，快多少我们没量过。四个人挤一块卡就好得多：有主管的团队 {{=seconds lead wide-4}} 秒，单个 agent {{=seconds one wide-4}} 秒。

如果愿意多花点钱，单个 agent 还能怎么做？让它答三遍，由代码挑出{{best-of-three|和另外两遍最一致的那个回答}}，不看标准答案。留意表里的价钱，答三遍可能比请团队还贵。这次还改了抽样设置。第一遍和两个团队的{{temperature|温度}}都是 0，第二遍和第三遍是 0.7。
""",
        ),
        code("""
from tradeassist.research.team import most_agreed

tries = ("one agent", "one agent, second try", "one agent, third try")
rows = []
for group, name in groups.items():
    three = [runs(way, group) for way in tries]
    if not three[1]:                                        # «hard questions: there no team cost more than the one agent|难题没有再答：在那里，没有哪个团队比单个 agent 贵»
        continue
    chosen, paid = [], []
    for question in three[0]:
        answers = [run[question]["answer"] for run in three]
        chosen.append(three[most_agreed(answers)][question]["right"])        # «the answer the other two agree with most|和另外两个最一致的那个回答»
        paid.append(sum(price(run[question]) for run in three))
    one = mean(price(run) for run in three[0].values())
    row = [name] + [sum(run["right"] for run in one_try.values()) for one_try in three]
    row += [sum(chosen), f"{mean(paid) / one:.1f} ×"]
    best = max(teams, key=lambda way: sum(run["right"] for run in runs(way, group).values()))
    row += [sum(run["right"] for run in runs(best, group).values()), f"{mean(price(run) for run in runs(best, group).values()) / one:.1f} ×"]
    rows.append(row)
print("«questions right, of 40|40 道题里对了几道»")
head = ["", "«one agent: 1st try|一个 agent：第 1 遍»", "«2nd|第 2 遍»", "«3rd|第 3 遍»", "«best of three|三遍取一»", "«price|价钱»", "«the better team|较好的团队»", "«price|价钱»"]
table(head, rows)
"""),
        md(
            """
For four companies the single agent got {{=one wide-4 n}}, {{=second wide-4}} and {{=third wide-4}} questions right on successive tries. The second run alone overtook the supervisor's {{=lead wide-4 n}}. But we changed the temperature as well as repeating the run.

What had changed? On its second try it won back {{=won back}} questions and lost {{=lost again}} that had been right. In {{=out of circles}} of those it won back, the first try had searched in circles until the conversation was full; with a little chance it found the way out. In the others it had misread a single figure, and this time it did not. That works both ways: with the questions in two steps the third try was worse than the first.

This shows how sensitive the ranking is to the run we choose. To measure variation at a fixed setting we would have to repeat **each** approach at the same temperature. Neither team got a second run here.

On the eight-company questions, selecting by agreement raises the score from {{=one wide-8 n}} to {{=three wide-8}} out of 40. It costs 3.2 times as much as one attempt. The supervised team costs {{=price lead wide-8}} times as much. We have measured a more expensive option, not a win at equal cost.

Now the decision, with the rule from step 4. The rule looks at the first try only, as we had agreed:
""",
            """
看四家公司那一行。单个 agent 三次分别答对 {{=one wide-4 n}}、{{=second wide-4}}、{{=third wide-4}} 道。第二次就超过了主管团队的 {{=lead wide-4 n}} 道。不过，第二次除了重新作答，还改了温度。

是什么变了？第二遍里，它扳回 {{=won back}} 道，又丢了原来答对的 {{=lost again}} 道。扳回来的里面，有 {{=out of circles}} 道是第一遍一直绕圈子找、直到对话装不下的，放进一点随机以后，它自己走出来了。其余的都是第一遍看错了一个数，这回没看错。反过来也一样：“前后两步”那类题，第三遍就比第一遍差。

这说明用哪一遍成绩来比，会影响排名。要量出同一设置下重跑会波动多大，得固定温度，让**每种方案**都多跑几次。这里两个团队都只考了一遍。

八家公司的题，三遍取一让答对的题数从 {{=one wide-8 n}} 道涨到 {{=three wide-8}} 道。代价是单次作答的 3.2 倍，有主管的团队只要 {{=price lead wide-8}} 倍。这个实验能告诉我们多花钱能换来什么。预算相同时谁更好，还得另测。

现在按第 4 步的规则来做决定。照事先说好的，规则只看第一遍的成绩：
""",
        ),
        code("""
from tradeassist.rag.metrics import paired

rows, colors = [], []
for group, name in groups.items():
    one = runs("one agent", group)
    for way in teams:
        many = runs(way, group)
        p = paired({q: run["right"] for q, run in many.items()}, {q: run["right"] for q, run in one.items()})
        cost = mean(price(run) for run in many.values()) / mean(price(run) for run in one.values())
        timed = group in waits[way]                         # «three kinds of questions were timed one at a time; without a measured time nothing is saved|三类题单独计过时；没计时的，就不能说省了时间»
        clock = median(waits[way][group]) / median(waits["one agent"][group]) if timed else 1.0
        yes = split_it(p["ci_low"], cost, clock)
        points = f"{100 * p['mean_diff']:+.0f} [{100 * p['ci_low']:+.0f}, {100 * p['ci_high']:+.0f}]"
        rows.append([name, ways[way], points, f"{cost:.2f} ×", f"{clock:.2f} ×" if timed else "", "«team|团队»" if yes else "«one agent|一个 agent»"])
        colors.append("good" if yes else "")
table(["", "", "«points gained|多对几个点»", "«price|价钱»", "«time|时间»", "«our rule says|按规则»"], rows, colors)
"""),
        md(
            """
Eleven times “one agent”, and once “team”: four companies, with a supervisor. Look at how thin this yes is. At worst five points fewer were allowed, and the bad end of the interval stands at five points to the dot. At most 0.70 of the time was allowed, and it took {{=time lead wide-4}}. Two right answers fewer, or four seconds more, and it would have been a no. Twelve questions were timed; if we had stopped after the first four, it would have been {{=time after four}}, and a no.

Now you see what a rule is good for. Three ways out are open, and each of them sounds sensible:

- *“The rule has said yes. So build the team.”* But you have just watched its lead melt away when the same agent sat the exam once more.
- *“Then forget the rule, we know better now.”* If it had said no, would you have been just as eager to look for a second try? This is what Mei had warned you about.
- *“Make it 0.65 instead of 0.70, and everything is clear.”* A rule that is changed after the numbers are known is no rule.

There's a fourth option. Keep the rule, but test the close result on new questions. Before that second exam we'll fix the way the planned team splits a question, so we can test that change too.

## Step 6 · One more chance for the team

{{=retold}} figures were lost because the plan told the customer's question in its own words. Then let nobody retell it. For a question like ours, code can do the splitting: take the customer's own sentence, and cut the list of companies down to one.
""",
            """
十一行是“一个 agent”，只有一行是“团队”：四家公司，有主管。看看这个“要”有多悬。最多允许少五个点，区间最差的那头，不多不少正好是少五个点；时间最多允许用到 0.70，它用了 {{=time lead wide-4}}。少对两道题，或者多花四秒，就成了“不要”。计时的题一共十二道，要是只量最早的四道，这个数是 {{=time after four}}，也是“不要”。

现在看得出规则有什么用了。眼前有三条路，每一条听上去都有道理：

- *“规则说要，那就建团队。”* 可你刚刚亲眼看到，同一个 agent 再考一遍，它的领先就没了。
- *“那就别管规则了，我们现在更清楚。”* 要是规则说的是“不要”，你还会这么起劲地去看第二遍的成绩吗？Mei 提醒的就是这个。
- *“把 0.70 改成 0.65，不就清楚了？”* 看过数字再改的规则，就不是规则了。

还有第四种选择。规则不变，另找新题，看看主管团队这次勉强通过的结果能不能重复出来。在第二场考试前，我们还要修一下另一个团队拆题的方式，好让新题也能检验这处改动。

## 第 6 步 · 再给团队一次机会

有 {{=retold}} 个数，是因为计划用自己的话转述了客户的问题才丢的。那就谁也别转述。像这样的问题，拆题用代码就能做：拿客户的原话，把公司名单删到只剩一家。
""",
        ),
        code("""
from tradeassist.research.team import for_one_company

question = asked["wide-4:ratio:ATVI-PEP-VSEC-WYNN:2025-04-07"]
print(for_one_company(question, "WYNN", ["ATVI", "PEP", "VSEC", "WYNN"]))
"""),
        md(
            """
The function `for_one_company` does the splitting without a model call. Each researcher gets the original wording with just its own company on the list. The researchers and writer still use the model.

One thing must be said honestly: this is no exam any more. We have read the questions, and the change comes from reading them. It can only show whether the repair does what it should:
""",
            """
函数 `for_one_company` 直接从原问题里删掉其他公司，只保留这名研究员负责的那一家。省掉的是拆题时的模型调用。研究员查资料、最后汇总答案，照样要用模型。

有一点要老实说：这已经不算考试了。题我们都读过，这个改法就是读出来的。它只能告诉我们，修过以后是不是真的修好了：
""",
        ),
        code("""
repaired = {"one agent": ways["one agent"], "team with a plan": ways["team with a plan"], "team, split by code": "«team, split by code|由代码拆题的团队»"}
rows = []
for group in ("wide-2", "wide-4", "wide-8"):
    companies = int(group.split("-")[1])
    for way, name in repaired.items():
        wrong = [len(run["why"]) for run in runs(way, group).values()]
        rows.append([groups[group], name, f"{1 - sum(wrong) / (companies * len(wrong)):.0%}", f"{wrong.count(0) / len(wrong):.0%}"])
table(["", "", "«single figures right|单个的数答对了多少»", "«whole questions right|整道题全对»"], rows, ["", "", "good"] * 3)
"""),
        md(
            """
It does what it should. Not one figure gets lost on the way to a researcher any more. Of the {{=code wrong}} that are still wrong, {{=code figure}} were taken wrongly out of a report, and that happens to everybody.

And look at the last lines, eight companies. The single figures went up from {{=figures plan}} to {{=figures code}}, and the whole answers almost doubled, from {{=plan wide-8 n}} of 40 to {{=code wide-8 n}}. It is the formula from step 5 again, this time in your favor:

$$0.96^8 = 0.72$$

{{=code wide-8 n}}, and the one agent had {{=one wide-8 n}}. So the advertisement is right after all? By now you know what to ask. We repaired this team with these very questions in our hands. And on its second try the one agent had {{=second wide-8}}.

## Step 7 · The second exam

The second exam has 160 new questions, 120 about four companies and 40 about eight. None asks for a figure from the first exam. We planned exactly three comparisons, all against the single agent.

- **Four companies, supervisor.** Does the narrow win from the first exam hold up?
- **Four companies, split by code.** Does the repair work on new questions?
- **Eight companies, split by code.** Does it still work when each answer needs twice as many figures?

Each comparison uses the rule from step 4 unchanged. We also agreed on the action in advance. If the team passes, it gets that kind of question. Otherwise the single agent keeps it.

What do you expect?
""",
            """
修好了。再也没有一个数丢在去研究员的路上。还错着的 {{=code wrong}} 个里，有 {{=code figure}} 个是从财报里拿错了数，这种错谁都会犯。

再看最后几行，八家公司。单个的数，从 {{=figures plan}} 提高到 {{=figures code}}；整道全对的，差不多翻了一倍，40 道里从 {{=plan wide-8 n}} 道到 {{=code wide-8 n}} 道。还是第 5 步那个公式，这回站在你这边：

$$0.96^8 = 0.72$$

它对了 {{=code wide-8 n}} 道，单个 agent 是 {{=one wide-8 n}} 道。那广告到底还是说对了？现在你知道该怎么问了。这个团队，是我们拿着这些题修出来的。而单个 agent 第二遍就有 {{=second wide-8}} 道。

## 第 7 步 · 第二场考试

第二场有 160 道新题，120 道问四家公司，40 道问八家。要查的数字都是第一场没问过的。考前只安排了三次比较，每次都和单个 agent 比。

- **四家公司，主管派任务。** 第一场刚好过线，这次还能过吗？
- **四家公司，代码拆题。** 改完以后，换成新题还管用吗？
- **八家公司，代码拆题。** 每道题要查的数字翻倍，还管用吗？

三次都沿用第 4 步的判断规则，一个字没改。结果怎么用也事先定好。通过的团队接手这类题，没通过就继续用单个 agent。

你猜会怎样？
""",
        ),
        code("""
again = data["second exam"]
rows, colors = [], []
for way, group in (("team with a supervisor", "wide-4"), ("team, split by code", "wide-4"), ("team, split by code", "wide-8")):
    one, many = ({run["question"]: run for run in again["runs"] if (run["way"], run["group"]) == (who, group)} for who in ("one agent", way))
    p = paired({q: run["right"] for q, run in many.items()}, {q: run["right"] for q, run in one.items()})
    cost = mean(price(run) for run in many.values()) / mean(price(run) for run in one.values())
    clock = median(again["alone seconds"][way][group]) / median(again["alone seconds"]["one agent"][group])
    yes = split_it(p["ci_low"], cost, clock)
    points = f"{100 * p['mean_diff']:+.0f} [{100 * p['ci_low']:+.0f}, {100 * p['ci_high']:+.0f}]"
    score = [f"{sum(run['right'] for run in runs_of.values())} / {len(runs_of)}" for runs_of in (one, many)]
    rows.append([groups[group], (ways | repaired)[way], *score, points, f"{cost:.2f} ×", f"{clock:.2f} ×", "«team|团队»" if yes else "«one agent|一个 agent»"])
    colors.append("good" if yes else "")
table(["", "", "«one agent, right|一个 agent 答对»", "«team, right|团队答对»", "«points gained|多对几个点»", "«price|价钱»", "«time|时间»", "«our rule says|按规则»"], rows, colors)
"""),
        md(
            """
The supervisor's team got {{=new lead wide-4}} right on the four-company questions, three fewer than the single agent. It didn't save enough time or money to pass the rule either. Its narrow win in the first exam didn't repeat.

**Splitting by code passed both comparisons.** For four companies, the team got {{=new code wide-4}} of 120 right against {{=new one wide-4}}. For eight, it got {{=new code wide-8}} of 40 against {{=new one wide-8}}. In both rows the lower end of the interval is above zero. The team costs about 1.6 times as much. On eight-company questions the median wait is just over half as long.

So now what we wrote down beforehand applies. Questions that compare four or eight companies go to the team that code divides. The one agent keeps all the others.

Both teams use the same model and tools. Why did splitting by code help? Switch units for the next table. Instead of marking the whole answer wrong for one mistake, count individual figures.
""",
            """
先读第一行。比较四家公司时，主管团队答对 {{=new lead wide-4}} 道，比单个 agent 少三道。节省的时间和费用也没达到要求。第一场勉强过线，这次没通过。

**再看后两行。由代码拆题的团队，两次都通过了。** 比较四家公司时，120 道题里团队答对 {{=new code wide-4}} 道，单个 agent 答对 {{=new one wide-4}} 道。比较八家公司时，40 道题里团队答对 {{=new code wide-8}} 道，单个 agent 答对 {{=new one wide-8}} 道。两行的正确率差值区间，下限都大于零。团队的成本约为单个 agent 的 1.6 倍。查八家公司时，等待时间的中位数只有单个 agent 的一半多一点。

那就照事先写好的办：要比较四家或八家公司的题，交给由代码拆题的团队；别的题，都还归单个 agent。

两种团队用的模型和工具都一样，为什么代码拆题的团队表现更好？刚才按整道题计分，错一个数字就算整题错。下一张表换个角度，逐个数值核对，看错在了哪里。
""",
        ),
        code("""
sat = (("one agent", "wide-4"), ("team with a supervisor", "wide-4"), ("team, split by code", "wide-4"), ("one agent", "wide-8"), ("team, split by code", "wide-8"))
rows = []
for way, group in sat:
    some, companies = [run for run in again["runs"] if (run["way"], run["group"]) == (way, group)], int(group[-1])
    wrong, figures = sum(len(run["why"]) for run in some), companies * len(some)
    tools = mean(run["uses of a tool"] for run in some) / companies
    rows.append([groups[group], (ways | repaired)[way], f"{wrong} / {figures}", f"{wrong / figures:.1%}", f"{tools:.1f}", f"{median(run['longest'] for run in some):,.0f}"])
table(["", "", "«wrong figures|错了的数»", "«share|错的比例»", "«uses of a tool per company|每家公司用几次工具»", "«tokens in the longest prompt|最长的提示词有多少 token»"], rows)
"""),
        md(
            """
For each question, find the longest prompt in that run. The last column shows the median of those lengths. The single agent makes about six tool calls per company, much like the teams, but every result stays in one conversation. With four companies, its longest prompt is about twice as long as the corresponding one for the team that splits by code. With eight, it's about three times as long.

The single agent gets {{=new share one wide-4}} of the figures wrong with four companies and {{=new share one wide-8}} with eight. The team that splits by code stays below 3% in both cases. This is consistent with long prompts making the task harder. To isolate that effect we'd need to change only the length.

The supervisor's researchers also start with fresh conversations. Yet they got {{=new wrong lead wide-4}} figures wrong. In {{=new sent wrong}} cases, the supervisor had already sent them after the wrong company or the wrong period. Read the assignments below.
""",
            """
先看最后一列怎么算。每道题都要调用多次模型。取出每道题中最长的那次输入，数它有多少个 token，再对同一组题取中位数。

查一家公司，单个 agent 和团队都要用六次左右的工具。单个 agent 把所有结果都留在同一段对话里。比较四家公司时，它最长的输入约为代码拆题团队的两倍。比较八家公司时，约为三倍。

单个 agent 查四家公司时有 {{=new share one wide-4}} 的数字出错，查八家时有 {{=new share one wide-8}} 出错。代码拆题团队两次都低于 3%。输入变长有可能让任务变难。要单独验证这个解释，还得只改输入长度，其他条件不变，再跑一次。

主管团队的研究员也各自从空白对话开始，为什么还会错 {{=new wrong lead wide-4}} 个数字？其中 {{=new sent wrong}} 个在分配任务时就出了问题。读读下面的任务说明，看看主管改错了公司，还是改错了时间。
""",
        ),
        code("""
lost = again["sent for the wrong thing"]
print(len(lost), "«of the supervisor's wrong figures were lost like this|个错数是这么丢的»")
table(["«the customer asked on|客户提问那天»", "«ticker|股票代码»", "«the company|其实是»", "«what the supervisor ordered|主管派的活»"], [[x["as of"], x["about"], x["company"], x["ordered"]] for x in lost[:7]])
"""),
        md(
            """
WLFC leases aircraft engines. The supervisor added “Walmart” to the assignment. Even with “WLFC, as the user wrote it” on the next line, the researcher returned Walmart's growth. The Intel request had a different problem. In April 2023 the company couldn't yet have reported revenue for all of 2023. Roughly one in three wrong figures came from errors like these in the assignment.

So is the advertisement right? Half right. A team can beat one agent, but not because there are eight of them. What helped was how we divided the work. **When the lookups are independent, give each researcher just its company and keep the customer's wording about the period and the figure to find.**
""",
            """
WLFC 是一家出租飞机发动机的公司。主管却在股票代码后面加了“沃尔玛”。尽管下一行就写着“WLFC，以客户写的为准”，研究员还是交回了沃尔玛的增长率。英特尔那条错在时间。客户提问时才到 2023 年 4 月，英特尔怎么可能已经公布 2023 年全年的营收？主管团队每三个错数里，大约有一个在分配任务时就出了这类问题。

回到开头那条“八位 AI 分析师”的广告。它说对了一半：团队可以比一个 agent 强，但靠的不是人多，是怎么分工。**如果各项查询互不依赖，就让每名研究员只查自己的公司。客户问哪个时期、哪个指标，尽量把原话传过去。**
""",
        ),
        md(
            """
## In a real company

| Here | In production |
|---|---|
| 240 questions that we made or picked | first count what your customers really ask. If one question in fifty compares companies, a team is a lot of code for one question in fifty |
| one model in every role | often a small one for the researchers, and a large one for the plan and the answer |
| all agents in one program | agents of other teams, or of other companies, reached over the network (there is a protocol for that, *Agent2Agent* or A2A). Then each hand-off also needs a sign-in, a time limit and a version |
| we read a dozen questions before the exam | the same, and with a team there is more to read: the plan, each message between the agents, and the answer |
""",
            """
## 真公司里是什么样

| 这里 | 生产环境 |
|---|---|
| 240 道题，是我们出的、挑的 | 先数一数客户到底都在问什么。要是五十个问题里只有一个要比较公司，那这一大堆团队代码，就只为这五十分之一服务 |
| 每个角色都用同一个模型 | 常见的搭配：研究员用小的，拆活和写答案用大的 |
| 所有 agent 都在同一个程序里 | 也可能是别的团队、别的公司的 agent，要通过网络去找（有个专门的协议，叫 *Agent2Agent*，简称 A2A）。这时每交接一次，还要登录、要限时、要对版本 |
| 考试之前先读了十几道题 | 一样要读，而且团队要读的更多：计划、agent 之间的每条消息，还有最后的回答 |
""",
        ),
        md(
            """
## Change one thing

So far one wrong figure makes the whole answer wrong. Perhaps your customers are less strict. Let one of the eight be wrong, then two. When does the picture change?
""",
            """
## 你来改一处

到现在为止，错一个数，整个答案就算错。也许你的客户没这么严格。允许八个里错一个，再允许错两个。什么时候结论变了？
""",
        ),
        code("""
allowed = 1                                                 # «change it: 0, 1, 2, 3|改这里：0、1、2、3»
for way, name in ways.items():
    wrong = [len(run["why"]) for run in runs(way, "wide-8").values()]
    print(f"{sum(n <= allowed for n in wrong) / len(wrong):4.0%}  {name}")
"""),
        md(
            """
## Check yourself

1. A blog post says: “Our team of agents beats a single agent by 20 points. It uses fifteen times as many tokens.” What do you ask?
2. Why do our researchers hand over fields (figure, value, period, source) and not a well-written paragraph?
3. Four agents work on the same customer file at the same time, and each of them may change it. Which day of this month should you think of?
4. For which questions would you not even try a team?
5. A customer asks: “In which of its last three fiscal years did Google's revenue grow fastest over the year before?” Our supervisor ordered “the revenue of 2020, 2019 and 2018”. What is missing?

<details><summary>Answers</summary>

1. What does *one* agent reach for the same money? Let it try several times, or give it a larger model. Without that comparison nobody knows whether the team helped or only the tokens.
2. Code can check fields, and nothing has to be understood a second time. A paragraph is read by another model, and with each reading something can get lost.
3. {{^the_process_dies}}: each looks at a state that is already out of date when it writes. Many may read at the same time, but only one should write.
4. When every step needs the result of the one before, when there is only one thing to look up, and when the single agent gets it right already.
5. The revenue of 2017: three growth rates need four years, as a fence with three panels needs four posts. The researcher delivered what was ordered. Of this kind of question the supervisor got 23 wrong, and in 12 of them the fastest year was the very one for which the figure was missing.

</details>
""",
            """
## 自测

1. 有篇博客说：“我们的 agent 团队比单个 agent 高 20 个点，用的 token 是十五倍。”你要问什么？
2. 我们的研究员交回来的是一栏一栏的（哪个数、多少、哪一期、出处），为什么不写成一段漂亮的话？
3. 四个 agent 同时在处理同一份客户档案，每个都有权改它。这时该想起这个月的哪一天？
4. 什么样的题，你连试都不会拿团队去试？
5. 客户问：“谷歌最近三个财年里，哪一年的营收比前一年涨得最快？”我们的主管派的活是“查 2020、2019、2018 年的营收”。少了什么？

<details><summary>答案</summary>

1. 花同样的钱，**一个** agent 能做到多少？让它多答几遍，或者给它换个大一点的模型。不比这个，就不知道帮上忙的是团队，还是多花的 token。
2. 一栏一栏的，代码能检查，也不用再理解一遍。写成一段话，就得由另一个模型来读，每读一次都可能丢点什么。
3. {{^the_process_dies}}：每个人看到的状态，等到要写的时候已经过时了。可以很多人同时读，但只能让一个人写。
4. 每一步都要等上一步结果的；只有一样东西要查的；还有单个 agent 本来就答得对的。
5. 少了 2017 年的营收：要算三年的增长率，得有四年的数，就像三段篱笆要四根桩。研究员只是照单交货。这一类题主管答错了 23 道，其中 12 道，涨得最快的恰好就是缺了数、算不出来的那一年。

</details>
""",
        ),
        *exercise(
            (
                """
Jonas asks how many researchers should work at once. Write `waiting_time(seconds, helpers)`. The lookups are handed out in order, and whoever is free first gets the next one. After how many seconds is the last one done?

Keep a list with the second at which each helper will be free: `free = [0] * helpers`. The one who is free first is `free.index(min(free))`.
""",
                """
Jonas 问：同时派几个研究员合适？写出 `waiting_time(seconds, helpers)`。查询按顺序发下去，谁先空下来谁接下一件。最后一件做完，是第几秒？

用一个列表记下每个人几秒以后有空：`free = [0] * helpers`。最先有空的是第 `free.index(min(free))` 个。
""",
            ),
            """
def waiting_time(seconds, helpers):
    # «your lines go here|从这里开始写»
    return 0
""",
            """
lookups = [20, 25, 30, 60]                                  # «seconds|秒»
for helpers, right in ((1, 135), (2, 85), (4, 60), (9, 60)):
    print("✓" if waiting_time(lookups, helpers) == right else "✗", helpers, "->", waiting_time(lookups, helpers))
""",
            """
def waiting_time(seconds, helpers):
    free = [0] * helpers
    for duration in seconds:
        first = free.index(min(free))
        free[first] += duration
    return max(free)
""",
        ),
        md(
            """
## What you say in tomorrow's stand-up

> We tested whether a team of agents beats our one agent, with the same model, the same tools and the same limit on calls. In the first exam a team with a plan and a team with a supervisor got fewer of the eight-company questions fully right than the one agent: {{=plan wide-8 n}} and {{=lead wide-8 n}} of 40, against {{=one wide-8 n}}. Whoever divided the question retold it, and got years and companies wrong. So now a few lines of code divide it, and every researcher gets the customer's own sentence. Then came a second exam with 160 new questions and a rule that we had written down before. This team got {{=new code wide-4}} of 120 right with four companies, against {{=new one wide-4}}, and {{=new code wide-8}} of 40 with eight, against {{=new one wide-8}}, for about 1.6 times the money. The supervisor's team got {{=new lead wide-4}}, no better than one agent. So we use code to split comparisons of four or eight companies. The single agent keeps all other questions.
""",
            """
## 明天站会上怎么说

> 我们比了 agent 团队和现有的单个 agent，模型、工具、调用上限都一样。第一场考试，问八家公司的 40 道题，先拆活的团队整道全对的有 {{=plan wide-8 n}} 道，有主管的团队 {{=lead wide-8 n}} 道，都不如单个 agent 的 {{=one wide-8 n}} 道。原因是派活的那位会转述客户的问题，一转述，年份和公司就错了。于是改成用几行代码来拆题，每个研究员拿到的都是客户的原话。接着考第二场：160 道新题，怎么算赢，事先写好。四家公司的题，这个团队 120 道对了 {{=new code wide-4}} 道，单个 agent {{=new one wide-4}} 道；八家公司的题，40 道对 {{=new code wide-8}} 道，单个 agent {{=new one wide-8}} 道，价钱大约是 1.6 倍。有主管的团队是 {{=new lead wide-4}} 道，不比单个 agent 强。所以，比较四家或八家公司的题交给由代码拆题的团队，其他的还归单个 agent。
""",
        ),
    ],
    cards=[
        Card(
            ("What is a team of agents made of?", "一个 agent 团队由什么组成？"),
            (
                "Somebody who hands out the work (a planner or a supervisor), researchers with an empty conversation and one task each, and somebody who writes the answer. In code these are functions that call a model.",
                "一个派活的（拆活的或者主管），几个研究员，每人一段空白的对话、一件要做的事，再加一个写答案的。放到代码里，就是几个会调用模型的函数。",
            ),
        ),
        Card(
            ("How can a team fail in a way that one agent cannot?", "团队会犯哪种单个 agent 犯不了的错？"),
            (
                "At the hand-off. Something in the question never reaches the one who does the work, and nobody notices. So pass on the user's own words, and pass back fields: value, unit, period, source.",
                "错在交接：问题里的某样东西没传到干活的人手里，而且谁都没发现。所以往下传，要带上用户的原话；往回交，要一栏一栏的：数值、单位、哪一期、出处。",
            ),
        ),
        Card(
            ("Eight agents are each right 88% of the time. How often are all eight right?", "八个 agent，每个有 88% 的把握。八个全对的机会有多大？"),
            (
                "0.88 to the power of 8, about 36%, if they fail independently. So a question that needs many parts suffers more from a team than the accuracy of one part suggests.",
                "0.88 的 8 次方，大约 36%，前提是各错各的。所以一道题要凑齐的部分越多，团队越吃亏，光看每一份的准确率是看不出来的。",
            ),
        ),
        Card(
            ("When can several agents help?", "什么时候多个 agent 帮得上忙？"),
            (
                "When the work falls into parts that do not need each other's results, and the user's own words reach everybody. Ours then got 107 of 120 comparisons right instead of 88. When each step needs the one before, a team only adds cost.",
                "活能拆成几份、彼此不用等结果，用户的原话又能传到每个人手里的时候。这样改了以后，我们的团队 120 道比较题对了 107 道，单个 agent 是 88 道。每一步都要用上一步的结果，团队就只会多花钱。",
            ),
        ),
        Card(
            ("What do you compare a team with, to be fair?", "要公平，团队该和谁比？"),
            (
                "Compare against one agent with the same model, tools and spending limit. Repeat each setup with settings held fixed. Three attempts are a useful extra comparison, but in our eight-company test they cost more than either team.",
                "先让单个 agent 用同样的模型、工具和预算来答题。每种方案都固定设置多跑几次。也可以试试三遍取一，但在八家公司的题上，它比两个团队都贵。",
            ),
        ),
        Card(
            ("Why do you write down the decision rule before the test?", "决定用的规则，为什么要在测试之前写好？"),
            (
                "Afterwards every result can be explained the way somebody likes it. The rule says beforehand how much better, dearer or slower is acceptable.",
                "看到结果以后，谁都能把它解释成自己想要的样子。规则事先说清楚：好多少算好，贵多少、慢多少还能接受。",
            ),
        ),
    ],
    review=Review(
        title=("Shorter figures for the writer", "给写答案的看短一点的数"),
        says=(
            "Researchers hand over figures like “$177,556 million”. In billions with one decimal they are easier to read, for the model and for us, and we save tokens.",
            "研究员交回来的都是“$177,556 million”这样的数。改成以十亿为单位、留一位小数，模型好读，我们也好读，还省 token。",
        ),
        diff="""
 WHAT_A_RESEARCHER_IS_TOLD = (
     "{part}\\n\\n{company}\\n"
-    "Give every figure exactly as filed, with all its digits."
+    "Give every figure in billions, with one decimal."
 )
""",
        answer=(
            "Round once, at the very end, in the sentence for the customer. JPMorgan's revenue grew from $158,104 million to $177,556 million, which is 12.30%. From 158.1 and 177.6 the writer gets 12.33%, and a customer who knows the right number stops trusting the rest. In our exam each team lost {{=plan rounded}} figures just like this, because somebody rounded before handing over although the instruction says not to. If you want to save tokens, drop the sentence around the figure. The writer needs the fields only.",
            "只在最后舍入一次，就是写给客户的那句话里。摩根大通的营收从 $158,104 million 涨到 $177,556 million，是 12.30%；拿 158.1 和 177.6 去算，得到的是 12.33%。客户要是知道正确的数，后面的话他就都不信了。我们的考试里，两种团队各有 {{=plan rounded}} 个数正是这么丢的：指令写了别舍入，还是有人先舍入再交回来。真想省 token，就去掉数字外面那句话，写答案的只需要那几栏。",
        ),
    ),
    source=(
        "Steps 1 and 2 are recordings of the trials that we read before the exam, 2026-12-23. The first exam: experiment 23, 2026-12-24 to 26, Qwen3.5-4B in every role, 240 questions, 200 of them made by code from the figures that 78 companies reported to the SEC and 40 from a public collection of finance questions. In the questions about two, four or eight companies every wrong figure was read, one by one, and given a reason. While the last team was still at work, our own answer key turned out to be wrong for 17 questions (the revenue of American Express and of American Water Works). We put it right and marked every answer of every way again. And because the questions about four companies were so close, twelve of them were timed by themselves instead of four; we decided that after we had seen the marks and before we saw the times. The second exam: 2026-12-26, the same models, 160 questions that the same code drew from figures nobody had asked for yet. The number of questions, the three comparisons and what follows from them were written into the notebook before the run. Afterwards we worked out every figure of its answer key a second time from the filings and corrected seven questions; with either key the three verdicts are the same. We read the supervisor's 49 wrong figures one by one, each with its request and what came back.",
        "第 1、2 步是考试之前读过的试跑录像，2026-12-23。第一场考试是实验 23，2026-12-24 到 26 日，每个角色都是 Qwen3.5-4B，一共 240 道题：200 道由代码根据 78 家公司报给 SEC 的数字生成，40 道来自一个公开的金融题库。问两家、四家、八家公司的题里，每个错了的数都一个一个读过，记下了原因。最后一个团队还在答题时，我们发现自己的标准答案有 17 道是错的（American Express 和 American Water Works 的收入）。改正以后，每种做法的每个回答都重判了一遍。另外，问四家公司的题，胜负太接近，所以单独计时的从 4 道加到 12 道：这是看过分数以后、看到用时之前定的。第二场考试在 2026-12-26，模型不变，160 道题由同样的代码生成，用的是谁都还没问过的数字。考多少题、比哪三次、结果出来怎么办，都在开跑之前写进了 notebook。考完以后，我们拿年报把标准答案的每个数又算了一遍，改正了 7 道题；用改之前的答案来判，三个结论也一样。主管团队错的 49 个数，每一个都连同派的活和交回来的结果逐个读过。",
    ),
    notebooks=["23_one_agent_or_several"],
)
