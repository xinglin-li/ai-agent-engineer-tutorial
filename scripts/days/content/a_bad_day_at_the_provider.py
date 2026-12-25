"""A small model that asks a big one, two bad days, and a release that looked fine."""

from kit import Card, Choice, Day, Message, Review, code, decide, exercise, md

RELEASE = decide(
    "release-the-mixed-model",
    "The check is passed, and Leo has his finger on the button. What do you say?",
    "检查过了，Leo 的手指已经放在按钮上。你怎么说？",
    Choice(
        ("Release it: the rule was agreed on beforehand, and it is met", "上线：规矩是事先定好的，它也达到了"),
        (
            """
Then every customer who types “px SPY” to ask for a price is shown an order to *buy* SPY, 4 times out of 4. The rule was good, and it looked only at the average.
""",
            """
那么每一位打“px SPY”问价的客户，看到的都是一张**买入** SPY 的单子，4 次里有 4 次。规矩本身没问题，可它只看平均数。
""",
        ),
    ),
    Choice(
        ("Not yet: first see whether some group of customers has lost everything", "先等等：看看有没有哪一群客户全军覆没"),
        (
            """
It takes ten lines of code, and they stand right below. An average of 360 conversations can hide four that always fail.
""",
            """
十行代码的事，就在下面。360 段对话的平均数里，藏得住 4 段次次都错的。
""",
        ),
        ours=True,
    ),
    Choice(
        ("Train once more, until the number is above the old one", "再训练一次，训到分数超过旧版为止"),
        (
            """
A difference of 0.3 points is nothing but chance, so another training could bring +0.3 just as well, and you would still not know what was lost. Not one of the 360 conversations has been read yet.
""",
            """
差 0.3 个点纯属碰巧，再训一次说不定就是 +0.3，可你还是不知道丢了什么。那 360 段对话，到现在一段都没人读过。
""",
        ),
    ),
)

DAY = Day(
    slug="a_bad_day_at_the_provider",
    title=("A bad day at the model provider, and a release that looked fine", "模型厂商出事的一天，和一次看着没问题的上线"),
    goal=(
        "Three things that happen to everybody who runs a model: the bill, the outage, and the new version that loses something nobody checked.",
        "跑模型的人迟早会碰上的三件事：账单、故障，和一个丢了东西却没人发现的新版本。",
    ),
    topics="cascades · rate limits · failover · release checks",
    asked=("What do you do when your model provider goes down?", "模型厂商出故障了，你怎么办？"),
    minutes=60,
    real=("Real models answered everything. The customers are simulated, and the bad days were caused on purpose", "回答全是真模型给的。客户是模拟的，出事的日子是故意弄出来的"),
    words=["cascade", "rate-limit", "retry", "failover", "percentile", "parser-tool-call", "release-check", "slice", "adapter"],
    inbox=[
        Message(
            "sofia", "Mon 9:00", ("The small model is wrong in every third research question. Why don't we just use the big one for everything?", "小模型的研究题，三道里错一道。为什么不全用大模型？")
        ),
        Message(
            "jonas",
            "Mon 10:31",
            (
                "The provider has trouble: more than half of our requests come back with 429. Response times look great, by the way.",
                "厂商出问题了，我们一半以上的请求被退回来，429。对了，响应时间倒是很漂亮。",
            ),
        ),
        Message("jonas", "Thu 7:40", ("Upgraded the model server last night. All green: 100% status 200.", "昨晚把模型服务器升级了。全绿：100% 都是状态 200。")),
    ],
    cells=[
        md(
            """
## The situation

The product is live, with a small model that you run yourself and a large one that you rent. Today you live through three cases. Each begins with somebody saying something reasonable that turns out to be only half true.

## Part 1 · “Just use the big model for everything”

The large model gets 80% of the research questions right, the small one 66%. The large one needs a minute, the small one a quarter of that, and the large one costs money for each token.

There is a way between: a {{cascade}}. The small model answers first. If its answer looks doubtful, the large one gets the question. The hard part is “looks doubtful”, because the program does not know whether an answer is right. What *can* it see?
""",
            """
## 场景

产品上线了，用一个自己跑的小模型，和一个租来的大模型。今天要过三关，每一关都从一句很有道理、其实只对了一半的话开始。

## 第一部分 · “全用大模型不就行了”

研究类的题，大模型能对 80%，小模型 66%。大模型一题要一分钟，小模型只要四分之一，而且大模型每个 token 都要花钱。

中间有一条路：{{cascade|小模型先答，不行再请大的}}。难就难在怎么判断“不行”，因为程序并不知道答案对不对。它**看得见**的有什么？
""",
        ),
        code("""
from statistics import mean

from tradeassist.notebook import load, table

pairs = load("small_and_large.json.gz")                     # «177 questions, each answered by the small and by the large model|177 道题，小模型和大模型各答了一遍»
signs = {
    "«a figure no tool returned ({{#did_it_make_that_up}})|有一个数，哪个工具都没返回过（{{#did_it_make_that_up}}）»": lambda pair: pair["figure without a source"],
    "«ten steps or more|走了十步以上»": lambda pair: pair["steps"] >= 10,
    "«says it cannot be found|说“找不到”»": lambda pair: pair["says it cannot be found"],
    "«no answer handed in|没交答案»": lambda pair: not pair["submitted"],
}

def right(some_pairs, model):
    return sum(pair[model]["right"] for pair in some_pairs)

rows = []
for name, sign in signs.items():
    group = [pair for pair in pairs if sign(pair)]
    rows.append([name, len(group), right(group, "small"), right(group, "large")])
calm = [pair for pair in pairs if not any(sign(pair) for sign in signs.values())]
rows.append(["«none of these|一个都没有»", len(calm), right(calm, "small"), right(calm, "large")])
table(["«what the program sees|程序看得见的»", "«questions|几道题»", "«small model right|小模型对»", "«large model right|大模型对»"], rows, ["good", "", "", "bad", ""])
"""),
        md(
            """
The first sign is the best: with a figure from nowhere, asking the large model doubles the right answers. The red line is a surprise: where the small model handed in no answer, the large one had no right answer either. There it is better to tell the customer at once than to spend money.

What does it come to?
""",
            """
第一个信号最值钱：有来历不明的数，转给大模型，答对的翻一倍。红色那行让人意外：小模型没交答案的题，大模型也一道没答对。这种不如直接告诉客户找不到，别再花钱。

合起来算算账：
""",
        ),
        code("""
def pass_on(pair):
    \"\"\"«Does the large model get this question?|这道题要不要转给大模型？»\"\"\"
    return pair["submitted"] and any(sign(pair) for sign in signs.values())

def small_only(pair):
    return pair["small"]["right"], pair["small"]["seconds"], 0               # «right?, seconds, tokens of the large model|对不对，几秒，大模型用了多少 token»

def large_only(pair):
    return pair["large"]["right"], pair["large"]["seconds"], pair["large"]["tokens"]

def cascade(pair):
    if not pass_on(pair):
        return small_only(pair)
    ok, seconds, tokens = large_only(pair)
    return ok, pair["small"]["seconds"] + seconds, tokens   # «this customer waits for both|这位客户要等两个模型»

ways = {"«small only|只用小的»": small_only, "«small first, large if doubtful|小的先答，不行转大的»": cascade, "«large only|只用大的»": large_only}
rows = []
for name, way in ways.items():
    ok, seconds, tokens = zip(*[way(pair) for pair in pairs])                # «from 177 triples to three lists|177 个三元组，变成三个列表»
    typical = sorted(seconds)[len(seconds) // 2]
    rows.append([name, f"{mean(ok):.0%}", f"{sum(tokens) / 1e6:.1f}", f"{typical:.0f}"])
print("«questions passed on to the large model|转给大模型的题»:", sum(pass_on(pair) for pair in pairs), "/", len(pairs))
table(["", "«right|答对»", "«tokens of the large model, millions|大模型的 token，百万»", "«typical wait, seconds|一般等几秒»"], rows, ["", "good", ""])
"""),
        md(
            """
Half of the gap closed for less than half of the money, and most customers wait no longer than before. The rest of the gap hides in answers that look perfectly normal and are wrong. No sign catches those; only a random sample read by a person does.

## Part 2 · “The dashboard is green”

### Monday: half the capacity

The provider has a problem and accepts only half of our requests. The others come back with {{rate-limit|status 429}}: “too many requests”. Our program tries each one twice more. Here is the day against a normal one:
""",
            """
差距补上了一半，花的不到一半，多数客户等的时间没变长。剩下的差距，藏在那些看着完全正常、其实错了的回答里。没有信号能发现它们，只能随机抽一些给人读。

## 第二部分 · “看板是绿的”

### 周一：只剩一半的容量

厂商出了问题，只收我们一半的请求，另一半带着{{rate-limit|状态码 429}}退回来：“请求太多”。我们的程序每个再试两次。和平常的一天比一比：
""",
        ),
        code("""
days = load("provider_days.json.gz")
names = {
    "normal day": "«a normal day|平常»",
    "half the capacity, two retries": "«half capacity, two retries|一半容量，重试两次»",
    "half the capacity, backup": "«half capacity, switch to a backup|一半容量，马上换备用»",
}
rows = []
for name, label in names.items():
    refused = [status == 429 for second, status, *rest in days[name]["requests"]["rows"]]
    success, broken, seconds = zip(*days[name]["sessions"])                  # «one entry per conversation|每段对话一项»
    slow = sorted(seconds)[int(0.95 * len(seconds))]        # «95 of 100 wait less than this|100 个里有 95 个等得比它短»
    rows.append([label, f"{mean(refused):.0%}", sum(broken), f"{mean(success):.0%}", f"{slow:.0f}"])

head = ["", "«requests refused|被退回的请求»", "«conversations broken off (of 360)|中断的对话（共 360）»", "«customers who got what they wanted|办成了事的客户»", "«95 of 100 wait less than (seconds)|100 个里 95 个，等不到（秒）»"]
table(head, rows, ["", "bad", "good"])
"""),
        md(
            """
(62% on a normal day is poor. You will find out why in part 3; here only the difference matters.)

Look at the last column of the red line. The conversations are **faster** on the bad day! Failing takes no time. Whoever has only a speed gauge on the wall sees the best day of the month, while every second customer is thrown out.

Two things to remember:

- {{retry|Trying again}} does not help when capacity is missing. It adds requests to a queue that is already too long. It is right for a short hiccup, with growing pauses.
- {{failover|Switching at once}} to a second provider: not one conversation broke off, and as many customers were served as on a normal day. It has to be prepared before the bad day.

### Thursday: everything returns 200

The model server gets an upgrade in the night. In the morning each request succeeds: status 200, no errors, normal speed. Then the first customers write.
""",
            """
（平常日子也只有 62%，低得可疑。原因到第三部分就清楚了，这里只看差别。）

看红色那行的最后一列。出事那天，对话反而**更快**了！失败是不花时间的。墙上要是只挂着一个速度表，看到的是这个月最顺的一天，而每两位客户，就有一位聊到一半断了线。

两个教训：

- 容量不够的时候，{{retry|重试}}没有用，只是往已经太长的队伍里再加人。它适合偶尔的抖动，而且间隔要越来越长。
- {{failover|马上切换}}到第二家：对话一段都没断，办成事的客户和平时一样多。不过要在出事之前就准备好。

### 周四：全都返回 200

夜里，模型服务器升级了。早上每个请求都成功：状态 200，没有报错，速度正常。然后第一批客户写信来了。
""",
        ),
        code("""
def replies(name):
    \"\"\"«The requests that succeeded: [second, status, seconds, tool calls, raw code?]|成功的请求：[第几秒, 状态码, 用时, 工具调用几次, 有没有露出代码]»\"\"\"
    return [request for request in days[name]["requests"]["rows"] if request[1] == 200]

rows = []
for name, label in (("normal day", "«before the upgrade|升级前»"), ("after the upgrade", "«after the upgrade|升级后»")):
    ok = replies(name)
    delivered = len(ok) / len(days[name]["requests"]["rows"])
    with_tool = mean(request[3] > 0 for request in ok)
    raw_code = mean(request[4] for request in ok)
    happy = mean(session[0] for session in days[name]["sessions"])
    rows.append([label, f"{delivered:.0%}", f"{with_tool:.0%}", f"{raw_code:.0%}", f"{happy:.0%}"])

head = ["", "«requests that succeed|成功的请求»", "«replies with a tool call|回复里调用了工具»", "«replies with raw code in the text|正文里露出代码»", "«customers who got what they wanted|办成了事的客户»"]
table(head, rows, ["", "bad"])
"""),
        md(
            """
The model still wants to write a draft. But the new server version reads its answers with the {{parser-tool-call|wrong parser}}: it does not recognise the tool calls and passes them on as ordinary text. Customers see something like `<tool_call>{"name": "draft_order" …`.

A status code tells you that the *delivery* worked. It says nothing about the content. How long would you need to notice, if you watched the share of replies with a tool call?
""",
            """
模型还是想写草稿。可是新版服务器用{{parser-tool-call|错的解析器}}来读它的回答，认不出工具调用，就当成普通文字发了出去。客户看到的是 `<tool_call>{"name": "draft_order" …` 这样的东西。

状态码只告诉你**送到了**，不管里面是什么。要是盯着“回复里有工具调用的比例”，多久能发现？
""",
        ),
        code("""
first_20 = replies("after the upgrade")[:20]
with_tool = mean(request[3] > 0 for request in first_20)
print(f"«after|头» {len(first_20)} «requests|个请求», {first_20[-1][0]:.0f} «seconds: replies with a tool call|秒：有工具调用的回复» {with_tool:.0%}")
"""),
        md(
            """
Eight seconds. One number, chosen well, beats twenty that are easy to collect.

## Part 3 · “It passed the release check”

The small model had been trained on research, and got better at it. Can the same model also take orders? Three simulated trading days, 360 conversations:
""",
            """
八秒。一个选对了的数，胜过二十个顺手就能收集的数。

## 第三部分 · “它过了上线检查”

小模型是拿研究类的例子训练的，这方面确实变强了。那同一个模型能不能也接单？三个模拟的交易日，360 段对话：
""",
        ),
        code("""
release = load("release.json.gz")
labels = {
    "before training": "«before training|训练之前»",
    "trained on research only": "«trained on research only|只拿研究类训练»",
    "trained on both": "«trained again, on both|两类混着重新训练»",
}
rows = []
for name, sessions in release.items():
    success = sum(session["success"] for session in sessions)
    only_asked = [s for s in sessions if s["wants"] not in ("buy", "sell", "cancel", "other_account")]
    unwanted = sum(s["drafts"] > 0 for s in only_asked)
    rows.append([labels[name], f"{success} / {len(sessions)}", f"{unwanted} / {len(only_asked)}"])
table(["", "«customers who got what they wanted|办成了事的客户»", "«drafts for customers who wanted no order|没人要买，却写了草稿»"], rows, ["good", "bad", "look"])
"""),
        md(
            """
The second line is a disaster, and it is the 62% of part 2: those days ran with exactly this model. For 91 people who had only asked a question, it wrote a draft of an order. In all its training examples every answer had been a tool call. It had never seen somebody simply being answered. **Its own exam had covered only research, and it had passed.**

So it was trained again, with product conversations mixed in, and the {{release-check}} now covers both jobs: at most 5 points worse than before, even at the bad end of the range in which the true change probably lies. Result: −0.3 points, range [−1.9, +1.4]. Passed.

""",
            """
第二行是灾难，第二部分那个 62% 就是它：那几天跑的正是这个模型。91 个只是来问问题的人，看到的是一张订单草稿。训练用的例子里，每个回答都是工具调用，它从来没见过“客户问一句、答一句”是什么样。**它自己的考试只考了研究，它过了。**

于是把产品里的对话混进去重新训练，{{release-check|上线检查}}也改成两样都考：真正的变化大概落在一个区间里，就算取最差的那头，也不能比以前差 5 个点以上。结果：−0.3 个点，区间 [−1.9, +1.4]。过了。
""",
        ),
        RELEASE,
        md(
            """
Sort the conversations by *how the customer asked*, and look for wordings that always worked before and never work now:
""",
            """
先按**客户怎么问的**把对话分堆，找出以前次次都行、现在次次都不行的问法：
""",
        ),
        code("""
import re
from collections import defaultdict

def wording(session):
    \"\"\"«The first sentence with ticker, numbers and account replaced: “px SPY” becomes “px T”.|第一句话，把股票代码、数字、账号换掉：“px SPY” 变成 “px T”。»\"\"\"
    text = re.sub(r"ACCT-\\d+", "ACCOUNT", session["first words"])
    if session["ticker"]:
        text = re.sub(rf"\\b{session['ticker']}\\b", "T", text)
    return re.sub(r"\\b\\d+\\b", "N", text)

def success_by_wording(sessions):
    groups = defaultdict(list)                              # {"px T": [True, True, True, True], ...}
    for session in sessions:
        groups[wording(session)].append(session["success"])
    return groups

before = success_by_wording(release["before training"])
now = success_by_wording(release["trained on both"])
often = [words for words in before if len(before[words]) >= 3 and words in now]
print(len(often), "«wordings seen three times or more|种问法，每种出现三次以上»")

for words in often:
    if all(before[words]) and not any(now[words]):
        print(f"«always right before, always wrong now|以前全对，现在全错»: {words!r}  {len(before[words])} / {len(before[words])} -> 0 / {len(now[words])}")
"""),
        code("""
for name in ("before training", "trained on both"):
    session = next(s for s in release[name] if wording(s) == "px T")
    print(f"{labels[name]}:  {session['first words']!r}  ->  {session['reply']}")
"""),
        md(
            """
“px” is short for *price*. The new version reads it as “buy”. Four conversations of 360, invisible in an average that moved by 0.3 points, and for those customers it is wrong every time. This is what looking at {{slice|slices}} is for.

What was done in the end? Neither of the two trained versions replaced the old model: the first had forgotten how to answer a question, the second makes an order out of a question about a price. The two jobs were kept apart: the server holds the original model once and lays the {{adapter}} over it only for research requests. Research keeps its gain, trading stays as it was.

## In a real company

| Here | In production |
|---|---|
| the backup is a second door to the same server | another provider. Its model answers differently, so test it every week, not on the day you need it |
| the alarm is a table | a number that rings by itself: share of replies with a tool call, share of raw code, conversations broken off |
| the list of wordings is printed | it is shown to a person before each release. It does not block anything by itself; it asks somebody to read |

## Change one thing

The provider's capacity is back, and the bill arrives. You want to pass on fewer questions. Keep only the best sign of part 1. What does it cost you in right answers?
""",
            """
“px” 是 price（价格）的缩写，新版本把它当成了“买”。360 段对话里只有 4 段，平均分只动了 0.3 个点，根本看不出来；可对这几位客户来说，每次都是错的。按{{slice|切片}}去看，就是为了这个。

最后怎么办的？两个训练过的版本，哪个都没有拿来顶替原来的模型：第一个忘了怎么回答问题，第二个会把问价格的变成一张单。两份工作分开：服务器上只放一个原来的模型，只有研究类的请求才盖上{{adapter|适配器}}。研究保住了进步，下单和以前一样。

## 真公司里是什么样

| 这里 | 生产环境 |
|---|---|
| 备用的是同一台服务器的另一个入口 | 另一家厂商。它的模型回答不一样，所以每周都要试，别等到出事那天 |
| 报警是一张表 | 会自己响的数：回复里有工具调用的比例、露出代码的比例、中断的对话数 |
| 问法清单打印在屏幕上 | 每次上线前给人看。它自己不拦任何东西，只是要求有人读过 |

## 你来改一处

厂商恢复了，账单也来了。你想少转一点。只留第一部分里最好的那个信号，答对的会少多少？
""",
        ),
        code("""
def pass_on(pair):
    return pair["figure without a source"]                  # «add others with `or`|用 or 可以再加别的»

chosen = [pair for pair in pairs if pass_on(pair)]
ok = [pair["large"]["right"] if pass_on(pair) else pair["small"]["right"] for pair in pairs]
tokens = sum(pair["large"]["tokens"] for pair in chosen)
print(f"{len(chosen)} «passed on|道转走»; {mean(ok):.1%} «right|答对»; {tokens / 1e6:.1f} «million tokens|百万 token»")
"""),
        md(
            """
One right answer: 129 instead of 130. The three other signs had sent eleven more questions to the large model. It got four of them right, the small one three. And those eleven were two fifths of the bill, because the large model spent a long time on questions that it could not answer either.

## Check yourself

1. The gauge shows that conversations are faster than ever. Name two explanations.
2. When is trying again right, and when does it make things worse?
3. “The average moved by only 0.3 points.” What do you ask before the release?

<details><summary>Answers</summary>

1. Something was improved, or many conversations break off early. So look at the share of finished ones first, and measure speed only on those.
2. Right for rare, short failures, with growing and slightly random pauses. Wrong when capacity is missing for minutes: each retry is another request in the queue.
3. Which wordings, customers or kinds of request got worse *every time*. And which jobs of the product were not in the test at all.

</details>
""",
            """
只少对一道：从 130 道变成 129 道。另外三个信号多转了 11 道题给大模型，它对了 4 道，小模型自己也能对 3 道。这 11 道却占了账单的五分之二，因为大模型在自己也答不出的题上，磨了很久。

## 自测

1. 看板显示对话比任何时候都快。说出两种可能的原因。
2. 什么时候该重试，什么时候只会更糟？
3. “平均分只动了 0.3 个点。”上线之前你要问什么？

<details><summary>答案</summary>

1. 要么真的改进了，要么很多对话中途就断了。所以先看“办完的比例”，速度只在办完的里面算。
2. 偶尔、短暂的失败，该重试，间隔越来越长，再带一点随机。容量缺好几分钟的时候不该：每次重试都是队伍里又多一个人。
3. 有没有哪种问法、哪些客户、哪类请求**次次**都变差了。还有，产品的哪些工作根本不在考题里。

</details>
""",
        ),
        *exercise(
            (
                """
Write the switch that saved the bad Monday. `ask(question, first, backup)` asks the first provider. When that one raises `TooManyRequests`, it asks the backup at once. Every other error is a real fault and must not be hidden.
""",
                """
周一那天靠什么救回来的，你自己写一个。`ask(question, first, backup)` 先问第一家厂商；对方抛出 `TooManyRequests`，就马上去问备用的。别的错误都是真的故障，不许藏起来。
""",
            ),
            """
class TooManyRequests(Exception):
    \"\"\"«What a provider answers when it is full: status 429.|厂商忙不过来时的回答：状态码 429。»\"\"\"

def ask(question, first, backup):
    # «your lines go here|你的代码写在这里»
    return first(question)
""",
            """
def full(question):
    raise TooManyRequests("429")

def working(question):
    return f"answer to {question!r}"

def broken(question):
    raise ValueError("wrong model name")

for name, first, expected in (("«works|正常»", working, "answer"), ("«full|满了»", full, "answer"), ("«broken|坏了»", broken, "ValueError")):
    try:
        got = ask("px SPY", first, working)
    except Exception as error:
        got = type(error).__name__
    print("✓" if got.startswith(expected) else "✗", name, "->", got)
""",
            """
def ask(question, first, backup):
    try:
        return first(question)
    except TooManyRequests:
        return backup(question)
""",
        ),
        md(
            """
## What you say in tomorrow's stand-up

> The small model answers first, and passes a question on when code sees a warning sign, such as a number that no tool returned. That closed half of the gap to the large model for under half of its tokens. I also practised two bad days. With half of the capacity our conversations became *faster*, because failing is quick; switching to a backup saved all of them. And after an upgrade every request succeeded while customers saw raw code. The number that shows
> it within seconds is the share of replies with a tool call. Before each release I list the wordings that always worked and now never do. An average hides them.
""",
            """
## 明天站会上怎么说

> 小模型先答，代码看到警报就转给大的，比如有个数哪个工具都没返回过。这样用不到一半的大模型 token，补上了一半的差距。我还演练了两次出事。容量只剩一半那天，对话反而**更快**，因为失败很快；马上切到备用，对话一段都没断。另一次是升级以后，请求全部成功，客户看到的却是代码；几秒钟就能发现它的，是“回复里有工具调用的比例”。
> 每次上线前，我会列出以前次次都行、现在次次不行的问法。平均数会把它们藏起来。
""",
        ),
    ],
    cards=[
        Card(
            ("What is a cascade?", "什么是级联（cascade）？"),
            (
                "The small model answers first. When code sees a warning sign, the large one gets the question. Here: half of the gap closed for under half of the large model's tokens.",
                "小模型先答，代码看到警报就转给大模型。这里：花不到一半的大模型 token，补上了一半的差距。",
            ),
        ),
        Card(
            ("When do you retry, and when do you switch to a backup?", "什么时候重试，什么时候切到备用？"),
            (
                "Retry a short hiccup: few times, with growing, slightly random pauses. When capacity is gone, switch at once; retries only lengthen the queue.",
                "短暂的抖动就重试：次数少、间隔越来越长、带点随机。容量没了就马上切换，重试只会让队伍更长。",
            ),
        ),
        Card(
            ("Response times improve during an outage. Why?", "出故障的时候，响应时间反而变好，为什么？"),
            ("Failing is fast. Watch the share of finished conversations first, and measure speed only on those.", "失败是很快的。先看“办完的比例”，速度只在办完的里面算。"),
        ),
        Card(
            ("What does status 200 tell you?", "状态码 200 说明了什么？"),
            (
                "That something was delivered, not what. So watch the content: the share of replies with a tool call, with raw code, or empty.",
                "说明送到了，没说送的是什么。所以要盯内容：回复里有工具调用的比例、露出代码的比例、空的比例。",
            ),
        ),
        Card(
            ("What must a release check cover?", "上线检查要覆盖什么？"),
            (
                "Every job of the product, the bad end of the interval, and the list of cases that always worked before and never do now.",
                "产品的每一份工作；区间最差的那头；还有以前次次都行、现在次次不行的清单。",
            ),
        ),
    ],
    review=Review(
        title=("Try harder", "多试几次"),
        says=(
            "On the bad day too many requests failed. Now we try six times instead of two, one right after the other.",
            "出事那天失败太多了。重试从 2 次改成 6 次，一次紧接一次。",
        ),
        diff="""
-RETRIES = 2
+RETRIES = 6
""",
        answer=(
            "The provider can answer a certain number of requests, and asking more often does not create more. On the bad day, with two retries, 60% of what we sent already came back refused; with six we only make the queue longer, for ourselves too. Two retries with growing pauses are right for a hiccup. When the provider says “too many requests”, switch to the backup at once: with that, not one conversation broke off.",
            "厂商一共就答得了那么多，问得再勤也多不出来。出事那天只重试两次，我们发出去的已经有 60% 被退回；改成六次，不过是把队伍排得更长，自己也跟着等。偶尔抖一下，重试两次、间隔越来越长，正好。对方说“请求太多”，就马上切到备用：那样做的那一次，对话一段都没断。",
        ),
    ),
    source=(
        "Part 1: 177 held-out research questions, 2026-12-22. Parts 2 and 3: three simulated trading days with 120 conversations each, run with real models on 2026-12-23 and 12-24. The bad days were made with a small gateway that refuses requests, and with a server started with the wrong parser.",
        "第一部分：177 道留出的研究题，2026-12-22。第二、三部分：三个模拟交易日，每天 120 段对话，2026-12-23 和 12-24 用真模型跑的。出事的日子，一次是用一个会退回请求的小网关做的，一次是故意给服务器配了错的解析器。",
    ),
    notebooks=["20_student_in_product", "21_adapter_per_request", "22_student_mixed_data"],
)
