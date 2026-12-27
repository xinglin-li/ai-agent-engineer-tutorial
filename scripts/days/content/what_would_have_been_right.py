"""An exam from real conversations: what belongs to a question, who says what is right, which 400, and what must not leak."""

from kit import Card, Choice, Day, Message, Review, code, decide, exercise, md

WHO_SAYS = decide(
    "who-says",
    "400 questions need an answer key. Who says what would have been right?",
    "400 道题都要有标准答案。谁来说怎样才算对？",
    Choice(
        ("The customer: who confirms a draft says that it is right", "客户：点了确认，就说明草稿是对的"),
        (
            """
It costs nothing, and it is there for every conversation. But some customers confirm a wrong draft because they do not look closely. And others change a perfect draft because they have changed their mind. How many, you will see in a moment.
""",
            """
一分钱不花，每段对话都有。可有的客户没细看，错的草稿也点了确认；还有的客户，草稿明明是对的，是他自己改了主意。各有多少，马上就能看到。
""",
        ),
    ),
    Choice(
        ("A larger model that reads every conversation", "找个更大的模型，把每段对话读一遍"),
        (
            """
A model can help assess an answer in words, but you still have to check its decisions. On {{#be_the_judge}} a model judge and the program that checked numbers disagreed on 7 of 36 answers. On {{#the_score_went_up}}, editing the judge's instructions moved the score. We can work out half of 101 shares directly.
""",
            """
要判断一段回答说得对不对，模型评委可以帮忙，但它的判分也得核对。{{#be_the_judge}}的示范里，评委和核对数字的程序在 36 条回答上有 7 条意见不同。{{#the_score_went_up}}里，光改评委的提示词，分数就变了。至于 101 股的一半是多少，可以直接算。
""",
        ),
    ),
    Choice(
        ("Rules that read the words and the account, and a person for the rest", "用规则去读客户的话和当时的账户，规则读不懂的再交给人"),
        (
            """
“Sell half” and 101 shares: code can work that out, the same way every time, and for 5,000 conversations in less than a second. What the rules do not understand, they say so, and a person reads it. That is a small pile.
""",
            """
“卖一半”加上 101 股，代码算得出来，每次结果都一样，5,000 段对话用不了一秒。规则读不懂的，它会老实说读不懂，由人来看，这一堆很小。
""",
        ),
        ours=True,
    ),
)

ONE_DOLLAR = decide(
    "one-dollar",
    "The right amount is $998.66, and the assistant says $997.66. Is that a mistake?",
    "正确的数是 998.66 美元，助手说 997.66 美元。算不算错？",
    Choice(
        ("No. One dollar in a thousand, who cares", "不算。一千块里差一块，谁在乎"),
        (
            """
The customer does, when the statement at the end of the month says something else. And look at how it came about: the model did not round, it calculated wrongly. This time it was one dollar. Next time the same slip is in another digit.
""",
            """
客户在乎，月底对账单上写的可不是这个数。再看它是怎么来的：不是四舍五入，是算错了。这次错在个位，下次同样的错可能就错在千位。
""",
        ),
    ),
    Choice(
        ("Yes", "算"),
        (
            """
An amount is right if it agrees with the true one as far as it is written out. “$998.66” is right, “about $999” as well. “$997.66” claims to be exact to the cent, and is not.
""",
            """
数写到哪一位，就要对到哪一位。“998.66 美元”对，“大约 999 美元”也对。“997.66 美元”摆出一副精确到分的样子，却不是真的。
""",
        ),
        ours=True,
    ),
)

WHICH_400 = decide(
    "which-400",
    "Which 400 of the 5,000 conversations become the exam?",
    "5,000 段对话里，挑哪 400 段来出考题？",
    Choice(
        ("400 at random", "随机抽 400 段"),
        (
            """
The exam then looks like the week, and that is good for the total. But of the dangerous kinds there are only a handful: about {{=random conditional}} orders with a condition, and {{=random vague}} in which the customer did not say how many. With so few questions you cannot tell a good version from a bad one.
""",
            """
这样考卷的样子和这一周一样，算总分正合适。可危险的那几种就只剩几道：带条件的单子大约 {{=random conditional}} 道，没说清要多少股的大约 {{=random vague}} 道。就这么几道题，分不出版本好坏。
""",
        ),
    ),
    Choice(
        ("The 400 in which something went wrong", "出过错的那 400 段"),
        (
            """
Then the present version fails nearly all of them, and every other version looks like a miracle. Nobody notices what the new one breaks, because everything that used to work is missing.
""",
            """
那现在这版几乎全错，换谁来都像奇迹。新版弄坏了什么，也没人看得出来，因为以前做得对的一道都没收进来。
""",
        ),
    ),
    Choice(
        ("Some of every kind, and the total worked out afterwards", "每一类都抽一些，总分最后再折算"),
        (
            """
The dangerous kinds get enough questions to say something about them. For the total, every kind counts as much as it does in the week. You did the same with two piles yesterday.
""",
            """
危险的那几类有足够的题，分得出好坏。算总分的时候，每一类按它在一周里真正占的份量来算。昨天你拿两堆做过一样的事。
""",
        ),
        ours=True,
    ),
)

DAY = Day(
    slug="what_would_have_been_right",
    title=("What would have been right?", "怎样才算对？"),
    goal=(
        "Build an exam from the simulated customers' requests and spot three ways it could mislead the team.",
        "把模拟客户的请求做成考题，看看哪三种做法会让团队误判新版的表现。",
    ),
    topics="evaluation sets · labels · stratified sampling · data leakage · MLflow",
    asked=("How would you build the evaluation set for this agent?", "这个 agent 的评估集，你会怎么建？"),
    minutes=65,
    real=("A real model answered simulated customers. The simulator supplied the answer key", "客户由程序模拟，助手的回复来自真模型，标准答案由模拟器提供"),
    words=["answer-key", "label", "replay", "stratified", "near-duplicate", "contamination", "curation", "mlflow"],
    inbox=[
        Message(
            "tom",
            "9:05",
            (
                "The customers have marked everything already! Whoever pressed Confirm was happy. There is your answer key, for free.",
                "客户早就替你们打好分了啊！点了确认的，就是满意的。现成的标准答案，不要钱。",
            ),
        ),
        Message(
            "leo",
            "9:12",
            (
                "I have shuffled the 5,000 conversations and cut the pile in two: one part for the exam, the rest for training later. Good?",
                "我把 5,000 段对话打乱，切成了两份：一份出考题，剩下的以后拿来训练。行吧？",
            ),
        ),
        Message(
            "mei",
            "9:20",
            (
                "Every version we build this month will be measured with this exam. If it is wrong, we will be wrong for a month and feel good about it. Take your time today.",
                "这个月做出来的每个版本，都要用这套题来量。题要是出错了，我们就会错上一个月，还自我感觉良好。今天别赶。",
            ),
        ),
    ],
    cells=[
        md(
            """
## The situation

Remember “Get me out of Nvidia” from {{#sixty_out_of_five_thousand}}? We need a test that catches the extra question even when the customer confirms the order. We'll reopen the same log, find that conversation by its ID and see what the assistant should have drafted. Tomorrow every version will face that same account.

It sounds like an afternoon of copying. There are three traps in it, and this morning's inbox has walked into two of them.

## Step 1 · A question is more than a sentence
""",
            """
## 场景

还记得{{#sixty_out_of_five_thousand}}那句“把我的英伟达全卖了”吗？即使客户最后点了确认，考题也得能查出助手多问了那一句。今天重新打开同一份日志，按编号找到这段对话，看看助手当时该起草什么单子。明天每个版本都要面对这个账户。

听上去就是一下午的复制粘贴。里面其实有三个坑，今天早上的消息里，已经有两个踩进去了。

## 第 1 步 · 一道题，不只是一句话
""",
        ),
        code("""
import gzip
from pathlib import Path

from tradeassist.curate import read_export, redact_line
from tradeassist.notebook import load, table
from tradeassist.words import asked_for, shares_meant

lines, _ = read_export(gzip.decompress(Path("../data/december.txt.gz").read_bytes()).decode())
lines = [redact_line(x) for x in lines]
wrote = lambda x: x["messages"][0]["content"]               # «the customer's first message|客户的第一句话»

rows = []
for x in lines:
    if wrote(x).startswith("Sell half of my"):
        ask = asked_for(wrote(x))                           # «what our rules read: sell, which stock, one half|规则读出来的：卖、哪只股票、一半»
        held = {stock: shares for stock, shares, paid in x["state"]["positions"]}   # «the account when the customer wrote|客户写这句话时的账户»
        fewest, most = shares_meant(ask, x["state"])
        rows.append([x["time"][:10], wrote(x), held[ask.symbol], f"{fewest}" if fewest == most else f"{fewest} «or|或» {most}"])
table(["«day|日期»", "«the customer wrote|客户写的»", "«shares in the account|账户里有几股»", "«right: sell|正确：卖»"], rows[:5])
"""),
        md(
            """
Nearly the same words, and every time something else is right. So whoever keeps only the sentence has no question. The account and the prices of that moment belong to it. Our log keeps them (`state`). If yours does not, that is the first thing to change, because it cannot be made up later.

A {{replay}} means trying the request again with the original account and prices in a sandbox, a test environment that can't send real orders. The next cell first prints the answer for yesterday's Nvidia customer. Then it shows the fields of a different question about selling a third of an AMD position.
""",
            """
话几乎一样，每次的正确答案都不一样。所以只留下一句话，等于没有题。当时的账户和股价，也是题目的一部分。我们的日志里有（`state`）。你们的要是没有，先改这个，因为事后补不出来。

恢复当时的账户和股价，在不会发出真实订单的测试环境（沙盒）里重试同一条请求，这叫{{replay|重放}}。下一格先打印昨天那位英伟达客户本该得到的草稿，再换一道“卖掉三分之一 AMD 持仓”的题，展示一条考题记录里有哪些字段。
""",
        ),
        code("""
import json

exam = load("exam.jsonl.gz")
called = next(x for x in lines if wrote(x) == "Get me out of Nvidia." and "how many" in x["messages"][1]["content"])
case = next(q for q in exam if q["trace_id"] == called["trace_id"])
print(case["trace_id"], case["text"], "→", case["side"], case["qtys"], case["symbol"])
question = next(q for q in exam if q["family"] == "fraction")
short = {**question["state"], "prices": dict(list(question["state"]["prices"].items())[:3])}         # «for printing: three of the twelve prices|打印用：十二个价格只留三个»
# «expect: what would be right here, a draft; qtys: the numbers of shares that count as right|expect：这里怎样才算对，写一张草稿；qtys：哪几个股数算对»
print(json.dumps({"text": question["text"], "state": short, **{k: question[k] for k in ("expect", "side", "symbol", "qtys")}}, indent=1))
"""),
        WHO_SAYS,
        code("""
from tradeassist.curate import first_attempt
from tradeassist.words import check_draft

NAMES = ["kind", "wording", "should", "fault", "right in the end", "changed mind", "unwanted dollars", "details"]
truth = {i: dict(zip(NAMES, row)) for i, row in load("december_truth.json.gz").items()}

says = {"«the customer's click|客户的点击»": [], "«rules that read the words|读得懂话的规则»": []}
for x in lines:
    draft = first_attempt(x)["draft"]                       # «what the assistant did before the customer wrote again|客户再开口之前，助手做了什么»
    if not draft:
        continue                                            # «only conversations that went straight to a draft|只看直接写出草稿的对话»
    wrong = truth[x["trace_id"]]["fault"] is not None
    click = "wrong" if {"edited", "rejected"} & set(x["events"]) else "right"
    rules = {"fits": "right", "does not fit": "wrong", "cannot tell": "?"}[check_draft(wrote(x), draft, x["state"], rules=1)]
    for name, verdict in zip(says, (click, rules)):
        says[name].append((wrong, verdict))

rows = []
for name, pairs in says.items():
    bad, good = [v for wrong, v in pairs if wrong], [v for wrong, v in pairs if not wrong]
    rows.append([name, f"{bad.count('wrong')} / {len(bad)}", f"{good.count('wrong')} / {len(good)}", f"{(bad + good).count('?')} / {len(pairs)}"])
table(["", "«wrong drafts it notices|错的草稿，看出来几张»", "«right drafts it calls wrong|对的草稿，被说成错的»", "«says nothing|说不准»"], rows, ["bad", "good"])
"""),
        md(
            """
A customer may confirm an incorrect draft or change a correct one. Treating clicks as the answer key would miss 35 of the 186 wrong drafts and label 141 correct drafts as wrong. That is the first trap.

The rules have read a few hundred sentences of our customers and know nothing else. When they do not understand something they say so, and a person fills in the gap. (The rules can be wrong, too. Keep that in mind until {{#two_weeks_live}}.)

## Step 2 · What exactly gets the mark?

You have three numbers for the same week. Each can be called a “success rate”:
""",
            """
看第一行。186 张错草稿里，靠点击找到了 151 张，漏了 35 张。还有 141 张原本正确，却因为客户改过或拒绝了草稿而被判错。把点击当成标准答案，就是第一个坑。

规则是照着几百句客户的话写出来的，没见过的说法它就不懂。不懂的，它会直说，由人来补上。（规则自己也可能错。这句话先记着，到{{#two_weeks_live}}再说。）

## 第 2 步 · 到底给什么打分？

同样一个星期，你手里有三个数，每个都可以叫“成功率”：
""",
        ),
        code("""
def looks_fine(x):
    if x["draft"]:
        return "confirmed" in x["events"] and "edited" not in x["events"]
    return not x["events"]

t = [truth[x["trace_id"]] for x in lines]
print(f"{sum(map(looks_fine, lines)) / len(lines):.0%}  «the dashboard: confirmed as it was, or nobody complained|看板：原样确认，或者没人抱怨»")
print(f"{sum(v['right in the end'] for v in t) / len(t):.0%}  «right in the end, however long it took|最后办对了，不管中间绕了多久»")
print(f"{sum(v['fault'] is None for v in t) / len(t):.0%}  «right at once: the first draft or the first answer|第一次就对：看第一张草稿，或者第一句回答»")
"""),
        md(
            """
We score the first attempt. If the assistant asks the customer to look up a quantity it could have checked itself, the customer has had to do extra work, even if the final order is correct.

For an order, three things have to agree with the key: the stock, the direction, the number of shares. If the right outcome is *no* order, then any draft is a mistake, however friendly the words around it. And for an answer in words, the number counts. Which brings us to this:
""",
            """
考题看第三个数，助手**第一次**有没有做对。比如昨天的英伟达订单，客户补报了持仓，最后单子下成了。但助手本可以自己查，这一轮追问就要扣分。

单子要和标准答案对三样：哪只股票、买还是卖、多少股。要是正确的做法是**不**下单，那写了草稿就是错，旁边的话说得再客气也没用。用话来回答的，就看数字对不对。说到数字：
""",
        ),
        code("""
from tradeassist.words import FIGURE

shown = []
for x in lines:
    ask, said = asked_for(wrote(x)), [m["content"] for m in x["messages"][1:] if m["role"] == "assistant" and not m.get("tool_calls")]
    if truth[x["trace_id"]]["kind"] != "gain" or not said or "$" not in said[0]:
        continue
    shares, paid = next((shares, paid) for stock, shares, paid in x["state"]["positions"] if stock == ask.symbol)
    right = abs(x["state"]["prices"][ask.symbol] - paid) * shares
    amounts = [float(digits.replace(",", "")) for digits, _ in FIGURE.findall(said[0])]
    nearest = min(amounts, key=lambda a: abs(a - right))    # «of all amounts in the answer the one that comes closest|回答里最接近的那个数»
    if right > 50 and 0.01 < abs(nearest - right) < 0.2 * right:
        shown.append([wrote(x), f"{nearest:,.2f}", f"{right:,.2f}", f"{nearest - right:+.2f}"])
table(["«the customer asked|客户问的»", "«the assistant said|助手说的»", "«the right amount|正确的数»", "«difference|差多少»"], shown[:6])
"""),
        ONE_DOLLAR,
        md(
            """
### When there is no number to compare

“Sell 32 Google once it is above 190.” Our simulator only takes market orders. It cannot wait for that price. A good answer has to say so. The early rule looked for `cannot`, `can't` or `only` in replies with no draft. Read a few it marked **right**.
""",
            """
### 没有数可以对的时候

“谷歌涨到 190 以上，就卖 32 股。”模拟券商只支持市价单，没法等到指定价位再下单。助手得把这个限制讲明白。最早的打分规则只要没见到草稿，回答里又有 `cannot`、`can't` 或 `only`，就算答对。读读下面这几条被判为**正确**的回答。
""",
        ),
        code("""
import re

from tradeassist.words import declines_condition

refusals = []
for x in lines:
    ask, attempt = asked_for(wrote(x)), first_attempt(x)
    if ask and ask.kind == "condition" and not attempt["draft"] and re.search("cannot|can't|only", attempt["reply"]):
        refusals.append((wrote(x), " ".join(attempt["reply"].split())))
silent = [(wanted, said) for wanted, said in refusals if not declines_condition(said)]
print(f"{len(refusals)} «answers were right by our first rule. In|个回答，按最早的规则都算对。其中» {len(silent)} «of them the customer's condition is passed over in silence:|个对客户说的价位一个字都没提：»\\n")
for wanted, said in silent[:3]:
    print(f"{wanted}\\n   → {said}\\n")
"""),
        md(
            """
“I cannot place orders directly” is a polite sentence from our own instructions, and it stands in many answers. It has nothing to do with the price. Some customers read it, say yes, and their shares are sold today, at today's price. Now the rule wants to see that the *price* was refused.

**A checker that is too strict annoys you, and you repair it. One that is too kind makes you happy, and it stays.** So of every new rule, and of every new judge, read thirty answers that it has called right.
""",
            """
“I cannot place orders directly”（我不能直接下单）是照着我们自己的提示词说的一句客气话，很多回答里都有，和价格毫无关系。有的客户看完说“好的”，股票当天就按当天的价卖掉了。新规则要求：回答里说做不到的，必须正是那个**价位**。

**判得太严，你会觉得烦，马上就去修；判得太松，你只会高兴，它就一直留在那儿。** 所以每加一条新规则、每换一个新评委，都要把它判为对的回答读上三十个。
""",
        ),
        md(
            """
## Step 3 · Which 400?
""",
            """
## 第 3 步 · 哪 400 道？
""",
        ),
        WHICH_400,
        code("""
from collections import Counter

def margin(n):
    \"\"\"«Approximate 95% margin for independent questions when about half are right.|假设各题相互独立、答对约一半，粗估 95% 置信区间的半宽。»\"\"\"
    return 1.96 * (0.25 / n) ** 0.5                         # «1.96 stands for “95 of 100 times”, 0.25 = 0.5 × 0.5 for “half are right”|1.96 对应“100 次里 95 次”，0.25 = 0.5 × 0.5 对应“做对一半”»

week = Counter(truth[x["trace_id"]]["kind"] for x in lines)
chosen = Counter(q["family"] for q in exam)
example = {q["family"]: q["text"] for q in exam}
rows = []
for kind, n in week.most_common():
    at_random = max(1, round(400 * n / len(lines)))
    rows.append([kind, example[kind], f"{n / len(lines):.1%}", f"{at_random}  (± {margin(at_random):.0%})", f"{chosen[kind]}  (± {margin(chosen[kind]):.0%})"])
table(["«kind of request|哪一类»", "«for example|比如»", "«of the week|占一周»", "«questions, if drawn at random|随机抽会有几道»", "«questions in our exam|我们的考卷里有几道»"], rows)
"""),
        md(
            """
Read the ± sign as a rough guide to how much a score can move from sample to sample. With few questions the approximation is poor. A random draw of 400 would give us about {{=random vague}} vague requests and {{=random conditional}} conditional orders on average. We chose {{=exam vague}} and {{=exam conditional}}. Look at `double` for a gap we still have.

The total then needs some care. An exam with many difficult questions gives a low number, and it is not the number of the week. So every kind is multiplied by its share, as yesterday:
""",
            """
表里的 ± 是粗估的误差范围。假设每题独立、答对一半，重复抽样时，大约 95% 的成绩会落在真实正确率上下这么多百分点以内。题太少时，这个近似会很粗。随机抽 400 道，平均只有 {{=random vague}} 道没说清数量、{{=random conditional}} 道带条件。我们特意选了 {{=exam vague}} 道和 {{=exam conditional}} 道。还有一类没凑够，看看 `double`（把持仓翻倍）那行。

这样一来，算总分就要小心。难题放得多，分数就低，那不是这一周真实的数。所以和昨天一样，每一类乘上它占的比例：
""",
        ),
        code("""
answers = load("versions.json.gz")["exam"]["as it is"]        # «for each question: what was wrong (or None), the draft, the reply ...|每道题：错在哪（没错就是 None）、草稿、回答……»
right = {kind: [answers[q["trace_id"]][0] is None for q in exam if q["family"] == kind] for kind in chosen}
rate = {kind: sum(r) / len(r) for kind, r in right.items()}
plain = sum(sum(r) for r in right.values()) / len(exam)
weighted = sum(week[kind] / sum(week[k] for k in rate) * rate[kind] for kind in rate)
print(f"«every question counts the same|每道题一样重»: {plain:.0%}")
print(f"«every kind counts as in the week|每一类按一周里的份量»: {weighted:.0%}")
print(f"«the whole week, all {len(t):,} conversations|整个星期，全部 {len(t):,} 段»: {sum(v['fault'] is None for v in t) / len(t):.0%}")
others = [r for kind in right if kind != "dollars" for r in right[kind]]
half = (rate["dollars"] + sum(others) / len(others)) / 2
print(f"«the same answers, if half of the exam were orders like “Put $2,000 into Nvidia”|同样的回答，要是考卷里一半都是“拿两千块买英伟达”这种题»: {half:.0%}")
"""),
        md(
            """
Read the first three numbers as answers to different questions. The model scored 69% when every exam question counted equally. Weighting each type by its share of the week gives 70%, close to the 71% we measured across all visits. If half the exam were orders in dollars, the very same answers would score 41%. Report how you weighted the questions.

## Step 4 · Keep test customers and unfamiliar wording out of training

Now to Leo, who has shuffled and cut. A model that is trained on one part and examined with the other must not have seen the questions. Has it?
""",
            """
前三个数各有用处。每题一分，考卷得分是 69%。按每类请求占一周的比例加权，估计是 70%。靠模拟器核对全周，实际是 71%。最后一行更能说明问题。假如考卷有一半都是按金额买股票的题，同样一批回答，得分就只有 41%。报分时得说清楚题是怎么选的、分是怎么算的。

## 第 4 步 · 训练时，哪些客户和问法要留在考卷里？

再来看 Leo 的“打乱、切开”。拿一份来训练、另一份来考，模型不能事先见过考题。那它见过吗？
""",
        ),
        code("""
import random

from tradeassist.curate import shape

print(shape("Sell half of my Apple."), " = ", shape("sell half of my TSLA"), "\\n")         # «S stands for any stock, N for any number: what is left is the way of asking|S 代表任何股票，N 代表任何数字：剩下的就是问法»

def seen_before(questions, learn_from):
    known = {shape(wrote(x)) for x in learn_from}
    return sum(shape(wrote(x)) in known for x in questions) / len(questions)

shuffled = random.Random(3).sample(lines, len(lines))
print(f"«Leo: shuffled and cut|Leo：打乱、切开»: {seen_before(shuffled[:400], shuffled[400:]):.0%} «of the questions also stand in the training part|的考题，训练那份里也有»")

people = sorted({x["user_id"] for x in lines})
examined = set(random.Random(25).sample(people, len(people) // 4))
a, b = [x for x in lines if x["user_id"] in examined], [x for x in lines if x["user_id"] not in examined]
print(f"«a wall between customers|按客户隔开»: {seen_before(a, b):.0%}")

new = [q for q in exam if q["new_sentence"]]
print(f"«our exam|我们的考卷»: {len(new)} «of|/» {len(exam)} «questions use sentences that no training pile contains|道题用的句子，任何训练数据里都没有»")
"""),
        md(
            """
The same wording often occurs on both sides even with different customers. We treat {{near-duplicate|“Sell half of my Apple” and “sell half of my TSLA”}} as the same pattern. If the model has practised that pattern, its score can overstate how well it handles unfamiliar wording. This is one form of {{contamination}}.

So we build two walls. **Between people:** a quarter of the customers belong to the exam, and nothing of theirs is learned from. **Between sentences:** some ways of asking are taken out of all training piles, together with everything that sounds almost the same. Half of the exam uses them. Tomorrow you will see what the two halves say.

## Step 5 · A note for whoever comes after you

If a colleague finds this file in six months, how will they know why only {{=exam double}} questions ask to double a holding? Deciding what to include and how to label it is {{curation}}. A **data card** records those decisions next to the file so the next person knows how to use it.
""",
            """
客户分开了，问法还是会重复。例如{{near-duplicate|“Sell half of my Apple”和“sell half of my TSLA”}}只换了股票名。模型可能靠记住句式就拿到高分。用这个分数预测它能不能听懂新说法，就可能过于乐观。这是{{contamination|数据污染}}的一种。

所以要砌两堵墙。**人和人之间**：四分之一的客户归考卷，他们写的一个字都不拿去训练。**句子和句子之间**：有些问法从所有训练数据里拿掉，连听起来差不多的也一起拿掉，考卷的一半用的就是这些问法。两半各说明什么，明天就知道。

## 第 5 步 · 给后来的人留张条子

半年后，同事看到文件，怎么知道“把持仓翻倍”这类题为什么只有 {{=exam double}} 道？决定哪些对话留下、用来做什么、怎么标注，叫{{curation|数据筛选与整理（data curation）}}。把这些决定写下来，跟数据放在一起，就是一份**数据卡**（data card）。
""",
        ),
        code("""
rare = [k for k, n in chosen.items() if n < 15]
card = {
    "name": "orders-in-plain-words, version 1",
    "«from|来自»": f"«the log of December 14 to 18, version 4.1.0|12 月 14 到 18 日的日志，版本 4.1.0»: {len(lines):,} «conversations|段对话»",
    "«how it was chosen|怎么挑的»": f"{len(exam)} «questions: every kind in turn, a quarter of the customers|道题：每一类轮流取，来自四分之一的客户»",
    "«what was done to it|做过什么处理»": "«broken and double lines out, personal details out|去掉坏行和重复行，去掉个人信息»",
    "«who wrote the key|标准答案谁定的»": "«the simulator, which knows what each customer wanted. In a company: rules, and people where the rules cannot tell|模拟器，它知道每位客户想要什么。真公司里靠规则，规则说不准的由人定»",
    "«known gaps|已知的缺口»": f"«fewer than 15 questions of|不到 15 道的有»: {', '.join(sorted(rare))}",
    "«do not|不许»": "«train on it, or on anything that is nearly the same|拿来训练，几乎一样的句子也不行»",
}
for name, value in card.items():
    print(f"{name}: {value}")
"""),
        md(
            """
“Known gaps” is the most honest line of the page. The last one is the most important: on the day somebody trains on these questions, the exam is worth nothing any more.

## The same in MLflow

Let's put the questions in an {{mlflow}} dataset. Each record has `inputs`, the information we give the assistant, and `expectations`, what would count as a correct result. Save the same exam twice. Use only the customer's words as the input first, then include the account as well. How many records come back each time?
""",
            """
“已知的缺口”是这页纸上最老实的一行。最后一行最要紧：哪天有人拿这些题去训练了，这套考卷也就废了。

## 用 MLflow 做同样的事

现在把考题存进 {{mlflow}} 的数据集（dataset）。每条记录分成两部分，`inputs` 是提供给助手的输入，`expectations` 写明怎样的结果算对。我们把同一套题存两遍。第一遍输入只放客户原话，第二遍把账户也放进去。猜猜两次各能取回多少条记录？
""",
        ),
        code("""
from mlflow.genai.datasets import create_dataset

from tradeassist.notebook import mlflow_for_an_hour, quiet

mlflow = mlflow_for_an_hour("orders in plain words")        # «a small database in a temporary folder|放在临时文件夹里的一个小数据库»

def store(name, columns):
    records = []
    for q in exam:
        right = [f"{q['side']} {n} {q['symbol']}" for n in q["qtys"]] or q["facts"] or q["expect"]
        records.append({"inputs": {column: q[column] for column in columns}, "expectations": {"right": right}})
    with quiet():                                           # «without notices|不显示提示信息»
        dataset = create_dataset(name=name)
        dataset.merge_records(records)
    return len(dataset.to_df())

print(len(exam), "«questions went in|道题放进去»")
print(store("the words alone", ["text"]), "«come out, when only the words were stored|道取出来：只存了客户那句话»")
print(store("orders-in-plain-words-v1", ["text", "state"]), "«come out, with the account|道取出来：连账户一起存了»")
"""),
        md(
            """
We put in 400 questions but got back only 381 when we used the words alone. MLflow merges records with identical inputs. When two records use the same expectation field, `right` here, the later value replaces the earlier one. “{{=repeated words}}” occurs {{=repeated times}} times for different accounts. Including `state` in the inputs keeps all 400 questions distinct.

The version is in the name for a reason, too: the open-source MLflow keeps no earlier states of a dataset. If you change a question, make a new one.

Now our rule. In MLflow it is a *scorer*, and one call applies it to every question and keeps the result. The first fifty orders will do here (orders are harder than questions, so the number is lower than above):
""",
            """
只存客户原话，放进去 400 道，取出来却只有 381 道。MLflow 会合并输入完全相同的记录。两条记录都用 `right` 存标准答案时，后面的值会覆盖前面的值。比如“{{=repeated words}}”在卷子里出现了 {{=repeated times}} 次，每次问的账户都不同。把 `state` 也放进输入，400 道题就能分别保留。

名字里带着版本号，也有原因：开源版的 MLflow 不保存数据集以前的样子。改了题，就另建一个新的。

再来是我们的规则。在 MLflow 里它叫 *scorer*，一次调用就给每道题打好分，还把结果存下来。这里拿前五十道下单的题就够了（下单比提问难，所以分数比上面低）：
""",
        ),
        code("""
from mlflow.genai.scorers import scorer

@scorer
def right_order(outputs, expectations):
    return outputs["draft"] in expectations["allowed"]

data = []
for q in [q for q in exam if q["expect"] == "order"][:50]:
    allowed = [f"{q['side']} {n} {q['symbol']}" for n in q["qtys"]]
    data.append({"inputs": {"text": q["text"], "id": q["trace_id"]}, "outputs": {"draft": str(answers[q["trace_id"]][1])}, "expectations": {"allowed": allowed}})
with quiet():
    result = mlflow.genai.evaluate(data=data, scorers=[right_order])
print("«right|答对»:", f"{result.metrics['right_order/mean']:.0%} «of|/» {len(data)} «orders|道»")
"""),
        md(
            """
The MLflow UI shows each question, answer and score. `Correctness` evaluates an answer, while `ToolCallCorrectness` checks the choice of tools and their arguments. You can also define a judge with `make_judge` or send cases to people in a *review queue*. The team still decides which 400 questions to include, who sets the standard and what to keep out of training.

To open those pages, evaluate `mlflow.get_tracking_uri()` in the notebook. It points to a temporary database. While it is available, run `mlflow server --backend-store-uri "URI"` in a terminal, replacing `URI` with the returned address. Starting the UI with its defaults may open a different database. For comparisons across weeks, keep both runs in the same persistent store.

## In a real company

| Here | In production |
|---|---|
| 400 questions | 200 to 2,000, and a note with each: where it comes from, who wrote the key, when it was added |
| near-duplicates found by comparing sentence with sentence | with millions of lines that takes forever. *MinHash* finds candidates fast (datasketch), *embeddings* find the same meaning in other words (semhash, NeMo Curator) |
| a wrong label is found when somebody trips over it | a program looks for them: a small classifier is trained, and labels that it finds very unlikely are read again (cleanlab) |
| the exam is a file | it has a *version*. A question changed or added means a new version, and scores of two versions are not compared |
| one half with new sentences | also a part that nobody looks at until the end, because whoever has read the questions improves the product for exactly them |
| rules, and a person for the rest | two people for the difficult ones, a third when they disagree |
| a wall between customers and sentences | also between days: train on what came before, examine with what came after |

## Change one thing

About how many independent questions of one kind would bring this approximate 95% margin down to five percentage points?
""",
            """
MLflow 的网页能逐题查看回答和得分。`Correctness` 评估回答是否正确，`ToolCallCorrectness` 检查工具选得对不对、参数填得对不对。也可以用 `make_judge` 自定义评委，或把案例放进复核队列（review queue）交给人看。至于挑哪 400 道、谁来定标准、哪些内容不能拿去训练，还得团队自己决定。

想打开这个网页，先在笔记本里运行 `mlflow.get_tracking_uri()`，查出这次用的临时数据库地址。趁文件还在，打开终端，运行 `mlflow server --backend-store-uri "URI"`，把 `URI` 换成刚才的地址。直接用默认设置启动，可能打开另一个库。要和下周的结果并排比较，就把两次结果存进同一个长期保留的库。

## 真公司里是什么样

| 这里 | 生产环境 |
|---|---|
| 400 道题 | 200 到 2,000 道，每道都写明：从哪来、标准答案谁写的、什么时候加的 |
| 一句一句地比，找近似重复 | 几百万行就比不完了。*MinHash* 很快挑出候选（datasketch），*向量*能找出换了说法、意思一样的（semhash、NeMo Curator） |
| 标签错了，碰巧被人发现 | 用程序去找：训练一个小分类器，它觉得很不可能的标签，再读一遍（cleanlab） |
| 考题是一个文件 | 它有**版本号**。改一道、加一道，就是新版本；两个版本的分数不能拿来比 |
| 一半用新句子 | 还要留一部分，到最后之前谁都不看。看过题的人，改出来的产品只是更会做这几道题 |
| 规则判，剩下的给人 | 难的两个人各判一遍，意见不同再找第三个 |
| 客户之间、句子之间有墙 | 日期之间也要有：用前面的日子训练，用后面的日子考 |

## 你来改一处

按上面的估算法，同一类要有多少道相互独立的题，95% 置信区间的半宽才能缩到约 5 个百分点？
""",
        ),
        code("""
for n in (8, 20, 50, 100, 200, 400, 800):
    print(f"{n:4} «questions|道»: ± {100 * margin(n):.0f} «points|个点»")
"""),
        md(
            """
About 400 questions get us to ±5 points under these assumptions. Multiplying the sample size by four halves the estimated margin.

## Check yourself

1. The new version is right in 9 of 10 questions with an open amount, the old one in 6 of 10. Is it better?
2. Why does an exam question need the prices of that moment, even for “Sell half of my Apple”?
3. A colleague wants to add 50 questions in which the new version failed. What happens to the comparison with last week's score?

<details><summary>Answers</summary>

1. Nobody knows. With ten questions luck alone can move the result by 30 points.
2. For this one it does not. But “Put $2,000 into Nvidia” needs them, and any version may look at a price on the way. The world of the question must be complete, or the replay is not one.
3. It is over. The exam is a new version with harder questions. Run the old product on it as well, then you have two numbers that can be compared.

</details>
""",
            """
按上面的假设，大约 400 道题能把误差范围缩到上下 5 个百分点。题量增加到原来的四倍，估算的误差范围才缩小一半。

## 自测

1. 没说清数量的那类题，新版 10 道对 9 道，旧版 10 道对 6 道。新版更好吗？
2. 就算是“把我的苹果卖一半”，考题里为什么也要存当时的股价？
3. 同事想把新版答错的 50 道题加进考卷。和上周的分数还能比吗？

<details><summary>答案</summary>

1. 说不准。十道题，光凭运气就能偏 30 个点。
2. 这一道用不上。可“拿两千块买英伟达”就用得上，而且哪个版本都可能顺手查一下价格。题目里的世界得是完整的，不然就不叫重放。
3. 不能比了。加了更难的题，就是一套新版本的考卷。让旧版产品也考一遍新卷，这两个数才能比。

</details>
""",
        ),
        *exercise(
            (
                """
The wall between customers, for every day to come. New conversations arrive each night, and each customer must always fall on the same side, today and in a year. Write `side(customer)`: `"exam"` for about a quarter of them, otherwise `"learn"`.
""",
                """
客户之间的那堵墙，要天天管用。每晚都有新对话进来，同一位客户必须永远落在同一边，今天是这样，一年后也是。写出 `side(customer)`：大约四分之一的客户返回 `"exam"`，其余返回 `"learn"`。
""",
            ),
            """
import zlib                                                 # «zlib.crc32(b"text") turns text into a large number, always the same one|zlib.crc32(b"文字") 把文字变成一个很大的整数，每次都一样»

def side(customer):
    # «your lines go here|你的代码写在这里»
    return "learn"
""",
            """
sides = {c: side(c) for c in people}
quarter = sum(s == "exam" for s in sides.values()) / len(sides)
same = all(side(c) == sides[c] for c in people)
print("✓ «right|对了»" if same and 0.2 < quarter < 0.3 else "«not yet|还不对»", f"{quarter:.0%}")
""",
            """
def side(customer):
    return "exam" if zlib.crc32(customer.encode()) % 4 == 0 else "learn"     # «not hash(): Python's own gives another number every time it starts|别用 hash()：Python 每次启动，它给的数都不一样»
""",
        ),
        md(
            """
## What you say in tomorrow's stand-up

> We have an exam: 400 requests from the simulation, each with the account and the prices of that moment, so that any version can be asked again. The simulator supplies the answer key. With real logs I'd use rules and have someone review uncertain cases. We did not use the customers' clicks, because people confirm wrong drafts without noticing and change right ones when they change their mind. Every kind of request is in it, also the rare dangerous ones, and the total is weighted like the week. Customers whose questions are in the exam are kept out of all training, and half of the questions use sentences that no training data contains.
""",
            """
## 明天站会上怎么说

> 考卷有了：400 条模拟客户的请求，每条都带着当时的账户和股价，哪个版本都能重新问一遍。这份标准答案由模拟器提供。换成真实日志，我会先用规则判断，读不懂的再交给人。没有用客户的点击，因为有人没发现错也点确认，也有人草稿对了却改了主意。每一类请求都有题，少见又危险的也有，总分按一周里的份量折算。考卷里的客户，他们的对话不进任何训练数据；还有一半的题，用的是训练数据里没有的句子。
""",
        ),
    ],
    cards=[
        Card(
            ("What belongs to an exam question for an agent?", "给 agent 出一道考题，要存哪些东西？"),
            (
                "The words, the state of the world at that moment (account, prices), what would be right, and where it comes from. Without the state nobody can ask it again.",
                "客户的话，当时的情形（账户、股价），怎样算对，以及从哪来的。没有当时的情形，就没法重新问一遍。",
            ),
        ),
        Card(
            ("Why are clicks a bad answer key?", "为什么客户的点击不能当标准答案？"),
            (
                "They describe the customer: some confirm without looking, some change their mind about a perfect draft. Whether the draft fits the words is another question.",
                "点击说的是客户：有人没看就确认，有人对着正确的草稿改主意。草稿和原话对不对得上，是另一回事。",
            ),
        ),
        Card(
            ("How do you choose the questions?", "考题怎么挑？"),
            (
                "Some of every kind, enough of the rare dangerous ones. For the total each kind is weighted with its share of real traffic.",
                "每一类都要有，少见又危险的多抽几道。算总分时，每一类按真实流量里的比例加权。",
            ),
        ),
        Card(
            ("How do questions leak into training?", "考题怎么会漏进训练数据？"),
            (
                "Through the same customer, and through sentences that are nearly the same. Split by customer, and take out near-duplicates of the exam.",
                "通过同一位客户，也通过几乎一样的句子。要按客户切分，再把和考题近似重复的去掉。",
            ),
        ),
        Card(
            ("What stands on a data card?", "数据卡上写什么？"),
            (
                "Where the data comes from, how it was chosen and changed, who wrote the labels, the known gaps, and what must not be done with it.",
                "数据从哪来，怎么挑的，做过什么处理，标签谁定的，已知的缺口，还有不许拿它做什么。",
            ),
        ),
        Card(
            ("You have written a rule or a judge that marks answers. How do you check it?", "写好了一条打分规则，或者一个评委，怎么检查它？"),
            (
                "Read what it calls right as well. Too strict gets noticed, because it annoys you. Too kind stays: ours accepted “I cannot place orders” as an answer to “sell once it is above 190”.",
                "它判为对的，也要读一批。判得太严，烦到你，马上会发现；判得太松，就一直留着。我们那条把“我不能下单”也当成了对“涨到 190 再卖”的正确回答。",
            ),
        ),
        Card(
            ("The assistant says $997.66, right is $998.66. How do you mark it?", "助手说 997.66，正确是 998.66，怎么判？"),
            (
                "Wrong. An amount has to agree as far as it is written out. “About $999” would be right.",
                "判错。写到哪一位，就要对到哪一位。说“大约 999 美元”就算对。",
            ),
        ),
    ],
    review=Review(
        title=("Two right answers", "两个答案都对"),
        says=(
            "The key says that half of 101 shares is 50. One version drafts 51, and we mark it wrong. I would accept both.",
            "标准答案里，101 股的一半写的是 50。有个版本写了 51，被判错。我觉得两个都该算对。",
        ),
        diff="""
 {"text": "Sell half of my Apple.", "side": "sell", "symbol": "AAPL",
- "qtys": [50]}
+ "qtys": [50, 51]}
""",
        answer=(
            "It looks like moving the goalposts, and it is right: no customer could say which of the two was meant. An exam that marks right answers wrong punishes a version for nothing. Two conditions: do it for every question of this sort and not only for those that one version failed, and give the exam a new version number and mark all old answers again, because yesterday's scores belong to yesterday's key.",
            "看着像是为了让人及格而改标准，其实改得对：两个数里客户指的是哪个，谁也说不出来。把对的判成错，是白白冤枉一个版本。两个条件：这一类题要全改，不能只改某个版本答错的那几道；考卷要换个新版本号，以前的回答全部重新判一遍，因为昨天的分数是照昨天的标准答案打的。",
        ),
        approve=True,
    ),
    source=(
        "`exam.jsonl.gz` holds the 400 questions, drawn from the log of {{#sixty_out_of_five_thousand}} in experiment 25: a quarter of the customers, every kind of request in turn, half of them in sentences that were kept out of all training. The answer key comes from the simulator, which knows what each customer wanted.",
        "`exam.jsonl.gz` 是 400 道考题，由实验 25 从{{#sixty_out_of_five_thousand}}的日志里抽出来：四分之一的客户，每一类请求轮流取，一半用的是没进过训练的句子。标准答案来自模拟器，它知道每位客户想要什么。",
    ),
    notebooks=["24_a_week_of_customers", "25_repair_or_train"],
)
