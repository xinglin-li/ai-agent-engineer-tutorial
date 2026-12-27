"""A simulated trading day, seen from the dashboard and from behind it."""

from kit import Card, Day, Message, Review, code, exercise, md

DAY = Day(
    slug="a_day_of_customers",
    title=("A day of customers: what the dashboard sees, and what really happened", "一天的客户：看板看到的，和真正发生的"),
    goal=(
        "Compare the dashboard's verdict on each conversation with what the simulated customer wanted. Find the cases it got wrong.",
        "把看板对每段对话的判断，和模拟客户原本想办的事对照，找出看板判错的地方。",
    ),
    topics="simulated users · success metrics",
    asked=("How do you measure whether an agent is successful?", "怎么衡量一个 agent 做得好不好？"),
    minutes=50,
    real=(
        "The customers are simulated. The 120 conversations with them are real: a real model answered, and nothing was edited",
        "客户是模拟的。和他们的 120 段对话是真的：由真模型回答，一个字没改",
    ),
    python=["any-all"],
    words=["session", "signal", "ground-truth", "proxy-metric", "hand-off", "position"],
    inbox=[
        Message(
            "sofia",
            "8:55",
            ("The dashboard says that 91% of our conversations succeed. Can I put that on the slide for the board?", "看板上写着，91% 的对话都成功了。我能把这个数放进给董事会的幻灯片吗？"),
        ),
        Message(
            "mei",
            "9:01",
            (
                "Before it goes on any slide, find out what it counts. Take one day of traffic and read the conversations that the dashboard gets wrong.",
                "先弄清楚它数的到底是什么，再放。拿一天的流量，把看板判错的那几段对话读一遍。",
            ),
        ),
    ],
    cells=[
        md(
            """
## The situation

Your assistant is live. Someone asks the simplest question of all: **is it any good?**

A customer taps Confirm. Did they get what they wanted, or did they miss a mistake in the draft?
The dashboard can count taps and other {{signal|signals}} such as edits and repeat questions.
Turning these into a success rate requires a rule. Today we'll test that rule.

So this project builds its own customers. The simulator decides what each one really wants, writes their messages and lets them react. It
knows the {{ground-truth|truth}}. The product sees only the messages and the clicks. With both sides in hand you can check the
dashboard itself.
""",
            """
## 场景

助手上线了。有人问了一个最简单的问题：**它到底好不好？**

客户点了确认，是因为草稿写对了，还是因为没发现写错了？看板能统计点击、修改、重复提问这些{{signal|信号}}，却很难直接知道客户原本想办什么事。
团队定了一条规则，根据这些行为判断每段对话算不算成功。今天就来检验这条规则。

先让{{simulator|模拟器}}扮演客户。它先决定每位客户想办什么事，再替他们发消息、点按钮。这样就有了用来核对结果的{{ground-truth|真实情况（ground truth）}}。
一边是看板根据行为做出的判断，一边是模拟器知道的实际结果。把两边对起来，就能看出看板错在哪。
""",
        ),
        md(
            """
## Step 1 · Meet the customers

We'll create 200 simulated customers with different habits. A customer can visit more than once or not at all. Later we'll score 120 conversations, so keep customers and conversations separate.
""",
            """
## 第 1 步 · 认识一下客户

先创建 200 位模拟客户，每人都有自己的习惯。有人一天来好几次，有人一次都没来。后面要分析的是 120 段对话，留意区分人数和对话数。
""",
        ),
        code("""
from tradeassist.notebook import excerpt, load, table
from tradeassist.sim.population import make_population

people, broker = make_population(200, seed=21)

rows = []
for p in people[:6]:                                        # «the first six of the 200|200 人里的前六位»
    rows.append([p.user_id, p.tenant_id, p.risk, p.patience, p.attentive, p.edits, p.style, p.activity])
table(["user", "firm", "risk", "patience", "attentive", "edits", "style", "activity"], rows)
"""),
        md(
            """
| Column | Meaning |
|---|---|
| firm, risk | the company they are with, and how much risk they like. Neither matters today |
| patience | how likely they are to try again when an answer is bad. 0.2 leaves quickly |
| attentive | the chance that they notice a wrong draft before confirming it |
| edits | when they do notice, the chance that they correct it instead of rejecting it |
| style | `plain`, `terse` (“AMD?”) or `typos` (“Buy 26 sares of GOOGL”) |
| activity | how many times they open the app on an average day |

`seed=21` sets the starting point for the random number generator. Run the same code with the same seed and you'll get the same 200 customers.
""",
            """
| 列 | 意思 |
|---|---|
| firm、risk | 属于哪家公司、能接受多大风险。今天用不到这两列 |
| patience | 回答不好时，愿不愿意再试一次。0.2 的人很快就走了 |
| attentive | 草稿错了，他在确认之前看出来的机会 |
| edits | 看出来以后，会去改、而不是直接拒绝的机会 |
| style | `plain` 普通，`terse` 很短（“AMD?”），`typos` 爱打错字（“Buy 26 sares of GOOGL”） |
| activity | 平均一天打开几次 app |

`seed=21` 里的 21 叫随机种子。用同一个种子从头运行这段代码，就能生成同样的 200 位客户。
""",
        ),
        code("""
import random
from collections import Counter

from tradeassist.sim.clock import arrivals

plan = arrivals(people, random.Random(21))                  # «a list of (minute of the day, customer)|一串（当天第几分钟，哪位客户）»
print("«the first three|前三个»:", [(minute, person.user_id) for minute, person in plan[:3]])

# «Minutes are counted from midnight: 570 is 9:30, and 570 // 60 is 9.|分钟从零点算起：570 就是 9:30，而 570 // 60 等于 9。»
per_hour = Counter(minute // 60 for minute, person in plan)
for hour in sorted(per_hour):
    print(f"{hour:2}:00  {'█' * per_hour[hour]} {per_hour[hour]}")
print("«conversations that day|这一天的对话»:", len(plan))
"""),
        md(
            """
The market opens at 9:30, so the first row is only half an hour long, and it is the busiest of all. A model server sized for the average hour
would be too small every morning. (120 of these conversations, spread over the day, were sent to the model.)
""",
            """
9:30 才开盘，所以第一行（9 点）只有半个小时，却是全天最挤的。按平均每小时的量准备服务器，每天早上都不够用。（从这些对话里均匀抽了 120 段，真的送去给模型回答。）
""",
        ),
        md(
            """
## Step 2 · One conversation, both sides
""",
            """
## 第 2 步 · 一段对话的两面
""",
        ),
        code("""
day = load("day_of_traffic.jsonl.gz")                       # «a list of 120 dictionaries, one per conversation|一个列表，120 个字典，一段对话一个»

def show(record):
    \"\"\"«One conversation as a table: who said what.|把一段对话变成表格：谁说了什么。»\"\"\"
    rows = []
    for turn in record["turns"]:
        who = "«customer|客户»" if turn["role"] == "user" else "«assistant|助手»"
        text = turn["text"]
        if text is None:                                    # «no words, but a draft for the customer to confirm|没有说话，而是一张等客户确认的草稿»
            draft = turn["pending"]
            text = f"[draft: {draft['side']} {draft['qty']} {draft['symbol']}]"
        rows.append([who, text])
    return table(["", ""], rows)

one = next(record for record in day if record["session_id"] == "s21-0008")
show(one)
"""),
        md(
            """
From the outside this looks like a failure: the assistant asked a needless question, wrote a draft, and the customer rejected it. Now
look at what the simulator knows, and at what the product logged:
""",
            """
从外面看，这像是一次失败：助手多问了一句，写了草稿，客户拒绝了。再看看模拟器知道什么，产品又记下了什么：
""",
        ),
        code("""
logged = [name for name, seen in one["signals"].items() if seen]     # «signals looks like {"confirmed": False, "rejected": True, ...}|signals 长这样：{"confirmed": False, "rejected": True, ...}»

print("«what the customer wanted|客户真正想要的»:", one["intent"])
print("«what the product logged|产品记下来的»: ", logged)
print("«counted as a success|看板算成功吗»:   ", one["observed_success"])
print("«really a success|其实成功吗»:       ", one["true_success"])
"""),
        md(
            """
`kind: cancel` means that this customer was going to change their mind all along. The draft was right, the rejection was theirs, and nothing was
bought. For the customer it went fine. The dashboard counts it as a loss.

## Step 3 · Two definitions of success

Here is the rule the dashboard uses. It can only read what the product logged:
""",
            """
`kind: cancel` 的意思是，这位客户本来就会改主意。草稿没写错，是他自己拒绝的，什么也没买成。对客户来说一切正常，看板却记了一次失败。

## 第 3 步 · 两种“成功”

这是看板用的规则，它只能用产品记下来的东西：
""",
        ),
        code("""
from tradeassist.sim import runner

print(excerpt(runner, "def _observed(", "CLARIFY"))
"""),
        md(
            """
For an order, the dashboard looks for a confirmation without an edit. It applies this rule to buying, selling and changing one's mind about a draft (`cancel`). For questions it checks for retries, complaints, requests for a person or abandonment.
We want to know whether the customer succeeded. We use recorded behaviour to estimate it. That's a {{proxy-metric}}.

And this is the rule the simulator uses, because it can look behind the scenes:
""",
            """
看板把买入、卖出、临时改变主意（`cancel`）都算作下单类。客户确认草稿、没改过，才算成功。提问类的判断方法不同。只要客户没有重问、点踩、要求转人工或放弃，就算成功。

想知道的是“客户办成了没有”，能统计的是“客户点了什么、有没有重问”。这样用可观察的行为来估计效果，得到的就是{{proxy-metric|替代指标}}。

模拟器看得到幕后，它用的是这条：
""",
        ),
        code("""
print(excerpt(runner, "def _truth(", "def _observed("))
"""),
        md(
            """
It compares what was bought with what was wanted (`draft_matches`), and answers with the broker's real numbers (`answer_is_right`).

## Step 4 · Lay the two side by side
""",
            """
它拿买到的和想要的去比（`draft_matches`），拿回答和券商的真实数字去比（`answer_is_right`）。

## 第 4 步 · 把两边摆在一起
""",
        ),
        code("""
# «The key is a pair: (what the dashboard says, what really happened).|键是一对：（看板怎么说，其实怎么样）。»
count = Counter((record["observed_success"], record["true_success"]) for record in day)
print(count)

table(["", "«really succeeded|其实成功»", "«really failed|其实失败»"], [
    ["«dashboard says success|看板说成功»", count[True, True], count[True, False]],
    ["«dashboard says failure|看板说失败»", count[False, True], count[False, False]],
])
"""),
        code("""
seen = sum(record["observed_success"] for record in day) / len(day)          # «True counts as 1|True 算 1»
real = sum(record["true_success"] for record in day) / len(day)
print(f"«dashboard|看板»: {seen:.1%}   «truth|真相»: {real:.1%}")
"""),
        md(
            """
Two kinds of mistakes, and they are not equally bad:

- **Top right**: the dashboard says success and it was not. You will never look at that session. Hidden failures stay hidden.
- **Bottom left**: the dashboard says failure and it was fine. You waste time on it, and the product looks worse than it is.

## Step 5 · Read the ones that disagree

Numbers tell you how many. Only reading tells you why. The hidden failure first:
""",
            """
两种错，坏的程度不一样：

- **右上角**：看板说成功，其实没有。这段会话你永远不会去看，藏起来的失败就一直藏着。
- **左下角**：看板说失败，其实没事。你白白花时间去查，产品也显得比实际差。

## 第 5 步 · 把对不上的读一遍

数字告诉你有多少，只有读了才知道为什么。先看那段藏起来的失败：
""",
        ),
        code("""
hidden = [record for record in day if record["observed_success"] and not record["true_success"]]
wanted = hidden[0]["intent"]
print("«wanted|想要的»:", wanted["kind"], wanted["symbol"])
show(hidden[0])
"""),
        md(
            """
“AMD?” means “what is the price of AMD?” The assistant answered with a question, and the customer left. No thumbs down, no second try, nothing
in the log. **Silence was counted as satisfaction.** Now the other nine:
""",
            """
“AMD?” 的意思是“AMD 现在多少钱？”助手反问了一句，客户就走了。没点踩，没再问，日志里什么都没有。**一声不吭，被当成了满意。** 再看另外九段：
""",
        ),
        code("""
unfair = [record for record in day if record["true_success"] and not record["observed_success"]]
print(Counter(record["intent"]["kind"] for record in unfair))
"""),
        md(
            """
Seven of nine are customers who changed their mind. That is not a fault of the assistant. It is a fault in the definition of success.

## Step 6 · Make the assistant worse and see who notices

This day went well: only 3 real failures. What does the dashboard do when there is something to find? Here is a simple rule-based agent that
writes ten times the right quantity in one draft out of five. It needs no graphics card, so you can run a whole day yourself.
""",
            """
九段里有七段是客户自己改了主意。这不是助手的错，是“成功”这个定义的错。

## 第 6 步 · 把助手弄坏，看谁会发现

这一天很顺，真正的失败只有 3 次。要是真有问题呢，看板有反应吗？下面是一个按规则办事的简单 agent，每五张草稿就有一张数量写成十倍。
它不用显卡，你可以自己跑完一整天。
""",
        ),
        code("""
from tradeassist.graph import build_graph
from tradeassist.models import RuleAgentModel
from tradeassist.sim.runner import confusion, run_day

people, broker = make_population(200, seed=21)
agent = build_graph(RuleAgentModel(error_rate=0.2, seed=21))                  # «20% of its drafts are wrong|20% 的草稿是错的»
worse = run_day(agent, broker, people, seed=21, limit=120)

# «These records are objects, not dictionaries: record.true_success instead of record["true_success"].|这些记录是对象，不是字典：写 record.true_success，不写 record["true_success"]。»
seen = sum(record.observed_success for record in worse) / len(worse)
real = sum(record.true_success for record in worse) / len(worse)
print(confusion(worse))
print(f"«dashboard|看板»: {seen:.1%}   «truth|真相»: {real:.1%}")
"""),
        md(
            """
The four counts compare dashboard and truth. `both`: both say “success”. `neither`: both say “failure”. `true_only`: fine, but the dashboard counts a failure. And `observed_only`, the dangerous one: it looks like a success and is none. Here is one of those:
""",
            """
这四个数，是把看板和真相放在一起比。`both`：两边都说办成了；`neither`：两边都说没办成；`true_only`：其实办成了，看板却记成失败。最危险的是 `observed_only`：看着像成功，其实不是。挑一个出来看看：
""",
        ),
        code("""
fooled = next(record for record in worse if record.observed_success and not record.true_success)
wanted = fooled.intent
print("«wanted|想要的»:", wanted["kind"], wanted["qty"], wanted["symbol"])
show(fooled.to_dict())
"""),
        md(
            """
The customer wanted to sell 13 shares, the draft said 130, and they confirmed without looking. The broker refused, because they did not hold
130. Nothing was sold, and the dashboard counts a success: “confirmed, not corrected”.

Look at the rule in step 3 again. It asks whether the customer *clicked*, not whether the order *went through*.

Would thumbs down have told us?
""",
            """
客户想卖 13 股，草稿写成 130 股，他没看就点了确认。他手里没有 130 股，券商拒了单。什么都没卖成，看板却记了一次成功：“确认了，没改过”。

回头看第 3 步的规则：它问的是客户**点没点**，没问单子**成没成**。

那“点踩”能告诉我们吗？
""",
        ),
        code("""
failed = [record for record in worse if not record.true_success]
print("«real failures|真正的失败»:", len(failed))
print("«with a thumbs down|其中点了踩的»:", sum(record.signals["thumbs_down"] for record in failed))
"""),
        md(
            """
About half. The other half was let down as well and said nothing.
""",
            """
大约一半。另一半同样没办成事，却什么也没说。
""",
        ),
        md(
            """
## In a real company

| Here | In production |
|---|---|
| the simulator knows what each customer wanted | nobody does. Teams ask a sample of customers, or have people read a sample of conversations |
| two numbers to compare | one number, and the habit of trusting it |
| 120 conversations | thousands a day; you read the odd ones, plus a random handful, every week |

The habit to take with you: **before you try to improve a number, check on a few dozen cases that it means what you think.**
""",
            """
## 真公司里是什么样

| 这里 | 生产环境 |
|---|---|
| 模拟器知道每个客户想要什么 | 没有人知道。团队会问一小部分客户，或者请人读一部分对话 |
| 有两个数字可以比 | 只有一个数字，和一种相信它的习惯 |
| 120 段对话 | 每天几千段；每周挑可疑的读，再随机读几段 |

值得带走的习惯：**想提高一个数字之前，先拿几十个例子查一查，它是不是你以为的那个意思。**
""",
        ),
        md(
            """
## Change one thing

Write a better rule. For an order that the customer rejected without correcting it, say “no verdict” instead of “failure”, and leave it out of the
count. For a confirmed order, look at the reply: “Order not placed” is not a success.
""",
            """
## 你来改一处

写一条更好的规则。客户拒绝了草稿、又没有改，就算“不判”，不算“失败”，也不计入总数。确认了的单子，要看回复：写着 “Order not placed” 的不能算成功。
""",
        ),
        code("""
def better(record):
    \"\"\"«True for success, False for failure, None for “cannot tell”.|True 是成功，False 是失败，None 是“说不准”。»\"\"\"
    signals = record["signals"]
    if signals["rejected"] and not signals["edited"]:
        return None                                         # «a change of mind and a wrong draft look the same|改了主意和草稿写错，看上去一样»
    if signals["confirmed"] and "Order not placed" in record["turns"][-1]["text"]:
        return record["intent"]["should_refuse"]            # «careful: does the product know this?|小心：产品知道这个吗？»
    return record["observed_success"]

days = {"«the real day|真模型那天»": day, "«the worse agent|弄坏的 agent»": [record.to_dict() for record in worse]}
for name, records in days.items():
    old_wrong = sum(record["observed_success"] != record["true_success"] for record in records)
    judged = [record for record in records if better(record) is not None]
    new_wrong = sum(better(record) != record["true_success"] for record in judged)
    print(f"{name}: «old rule, wrong|旧规则判错» {old_wrong} / {len(records)}; «new rule, wrong|新规则判错» {new_wrong} / {len(judged)}")
"""),
        md(
            """
Better, and there is a trap in it. The line marked “careful” reads `should_refuse`, which only the simulator knows. A rule like that looks
wonderful in tests and cannot run in production. Replace the line with `return False`, run it again and see what it costs.
""",
            """
好多了，可是里面有个坑。标着“小心”的那一行用了 `should_refuse`，这件事只有模拟器知道。这样的规则测试时漂亮得很，上线根本没法用。
把那一行换成 `return False`，再跑一遍，看看代价是多少。
""",
        ),
        md(
            """
## Check yourself

1. Which mistake of the dashboard is worse: counting a failure as a success, or the other way round? Why?
2. A colleague suggests: “Let's use thumbs down as our quality number.” What do you answer?
3. The assistant asks one extra question before every draft. Success stays the same. Is anything lost?
4. The 200 customers were invented by the same people who built the assistant. Where could that mislead you?

<details><summary>Answers</summary>

1. The first. Nobody looks at a session that is marked as a success, so the problem lives on. The second costs time, and you find out when you read it.
2. It misses about half of the failures here, and that is with simulated people who click it 30% of the time. Useful as one signal, not as the number.
3. Yes: the customer's time. Track the number of messages per finished order as well.
4. They only write sentences and make mistakes that the builders thought of. Real people will surprise you. A simulator finds the faults you can
   imagine; reading real conversations finds the others.

</details>
""",
            """
## 自测

1. 看板的两种错，哪种更糟：把失败算成成功，还是反过来？为什么？
2. 同事提议：“就拿点踩当质量指标吧。”你怎么回答？
3. 助手每次写草稿前都多问一句，成功率没变。有什么损失吗？
4. 这 200 个客户，是做助手的同一批人编出来的。这会在哪里误导你？

<details><summary>答案</summary>

1. 前一种。标成“成功”的会话没人会去看，问题就一直在。后一种只是费时间，一读就知道了。
2. 在这里它漏掉大约一半的失败，而且模拟的客户点踩的机会有三成，真人未必有。可以当成其中一个信号，不能当成唯一的数字。
3. 有，损失的是客户的时间。每办成一单用了几句话，也要一起看。
4. 他们只会说设计者想得到的话、犯设计者想得到的错。真人总有意外。模拟器能找到你想得到的毛病，剩下的要靠读真实的对话。

</details>
""",
        ),
        *exercise(
            (
                """
How much work does the assistant make for its customers? Count the messages a customer had to *type*. Clicks stand in the log too, as `[confirm]` or `[reject]`; they do not count. Over the whole day it is 199 messages.

`record["turns"]` is a list of dictionaries such as `{"role": "user", "text": "Buy 22 AAPL."}`. A text can be asked: `text.startswith("[")`.
""",
                """
助手给客户添了多少麻烦？数一数，客户在一段对话里**打了几条字**。点按钮在日志里也占一行，写成 `[confirm]` 或 `[reject]`，这种不算。全天加起来是 199 条。

`record["turns"]` 是一个列表，里面是这样的字典：`{"role": "user", "text": "Buy 22 AAPL."}`。想知道一段文字是不是以某个字符开头，用 `text.startswith("[")`。
""",
            ),
            """
def messages_typed(record):
    count = 0
    # «your lines go here|你的代码写在这里»
    return count
""",
            """
total = sum(messages_typed(record) for record in day)
print("✓ «right: on average|对了，平均»" if total == 199 else "«not yet|还不对»:", total / len(day))
""",
            """
def messages_typed(record):
    count = 0
    for turn in record["turns"]:
        if turn["role"] == "user" and not turn["text"].startswith("["):
            count += 1
    return count
""",
        ),
        md(
            """
## What you say in tomorrow's stand-up

> A dashboard shows what customers did, not what they wanted. I tested ours with simulated customers whose real wishes I knew. On a good day it said 91% success
> and the truth was 97.5%, mostly because people who change their mind were counted as failures. Worse was the opposite case: a customer who was
> misunderstood and quietly left was counted as a success. So before I improve a number, I read a sample and check what it really counts.
""",
            """
## 明天站会上怎么说

> 看板显示的是客户做了什么，不是客户想要什么。我造了一批模拟客户，他们真正想要什么我都知道，拿他们来检查看板。顺利的那天，看板说成功率 91%，真相是 97.5%，
> 主要是因为改主意的客户被算成了失败。更糟的是反过来：有个客户被误解了，悄悄走掉，看板却算成功。所以想提高一个数字之前，我会先读一批样本，看它到底在数什么。
""",
        ),
    ],
    cards=[
        Card(
            ("What is a proxy metric, and what is wrong with it?", "什么是替代指标？它有什么问题？"),
            (
                "Something easy to count that stands in for what you care about and cannot see: “confirmed the draft” for “got the right order”. It is wrong in some cases, so find out in which.",
                "真正在意的东西看不见，就找个容易数的来代替：用“点了确认”代替“买对了”。它总有错的时候，所以要查清楚错在哪些情况。",
            ),
        ),
        Card(
            ("A customer leaves without a word. Success or failure?", "客户一声不吭就走了，算成功还是失败？"),
            (
                "You do not know. Silence is not satisfaction. The one hidden failure of our day was a customer who simply left.",
                "不知道。沉默不等于满意。这一天里唯一藏起来的失败，就是一位直接走掉的客户。",
            ),
        ),
        Card(
            ("When you have a dashboard, why read single conversations?", "有看板了，为什么还要一段一段读对话？"),
            ("A number says how many, only reading says why. Start where two signals contradict each other.", "数字告诉你有多少，只有读了才知道为什么。先读两个信号互相打架的那些。"),
        ),
        Card(
            ("What is a simulator of customers good for?", "模拟客户有什么用？"),
            (
                "It knows the truth: what each customer wanted. So you can test your measurements themselves, which real traffic never allows.",
                "它知道真相：每位客户本来想要什么。所以能反过来检验你的衡量方法，这在真实流量里做不到。",
            ),
        ),
    ],
    review=Review(
        title=("Success rate: 91% → 99%", "成功率：91% → 99%"),
        says=(
            "Whoever clicks thumbs down is unhappy, everybody else is not. Much simpler, and at last the dashboard shows what we are worth.",
            "点踩的是不满意，其他人都算满意。简单多了，看板总算配得上我们的水平。",
        ),
        diff="""
 def observed_success(kind, signals):
-    if kind in ORDER_KINDS:
-        return signals["confirmed"] and not signals["edited"]
-    return not any(signals[s] for s in ("retried", "thumbs_down", "handoff", "abandoned"))
+    return not signals["thumbs_down"]
""",
        answer=(
            "Changing the rule raises the score to 99% on the same conversations. Two of the three failures now pass because neither customer gave a thumbs down. One of them even asked again. Keep this as a separate feedback measure and check it against known outcomes before using it to make decisions.",
            "同样一批对话，只换了规则，分数就涨到了 99%。三次真正的失败里，有两次客户没点踩，新规则就算成了成功。其中一位其实还重问过。可以把点踩率单独列出来，先和已知结果核对，再决定能拿它做什么。",
        ),
    ),
    source=(
        "Steps 1–5 use the 120 conversations saved in `day_of_traffic.jsonl.gz` from the 2026-12-19 run of notebook 02 with Qwen3-4B-Instruct-2507. "
        "Notebook 02 now shows a later run. Use the file here to reproduce today's numbers. Step 6 runs a different day locally.",
        "第 1–5 步用的是 `day_of_traffic.jsonl.gz` 里的 120 段对话。它们来自 2026-12-19 用 Qwen3-4B-Instruct-2507 跑的实验 02。现在打开实验 02，看到的是后来重跑的结果。要复现今天的数字，请用这里的文件。第 6 步另模拟一天，在本机运行。",
    ),
    notebooks=["02_a_day_of_traffic"],
)
