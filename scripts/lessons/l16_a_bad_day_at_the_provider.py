"""Lesson 16: a small model that asks a big one, two bad days, and a release that looked fine."""

from kit import Lesson, code, md

LESSON = Lesson(
    number=16,
    slug="a_bad_day_at_the_provider",
    title=("A bad day at the model provider, and a release that looked fine", "模型厂商出事的一天，和一次看着没问题的上线"),
    question=(
        "Three things that happen to everybody who runs a model: the bill, the outage, and the new version that loses something nobody checked.",
        "跑模型的人迟早会碰上的三件事：账单、故障，和一个丢了东西却没人发现的新版本。",
    ),
    minutes=50,
    real=("Real models answered everything. The customers are simulated, and the bad days were caused on purpose", "回答全是真模型给的。客户是模拟的，出事的日子是故意弄出来的"),
    words=["cascade", "rate-limit", "retry", "failover", "percentile", "parser-tool-call", "release-check", "slice", "adapter"],
    cells=[
        md(
            """
## The situation

The product is live, with a small model that you run yourself and a large one that you rent. In this lesson three weeks pass. Each begins with somebody saying something reasonable that turns out to be only half true.

## Part 1 · “Just use the big model for everything”

The large model gets 80% of the research questions right, the small one 66%. The large one needs a minute, the small one a quarter of that, and the large one costs money for each token.

There is a way between: a {{cascade}}. The small model answers first. If its answer looks doubtful, the large one gets the question. The hard part is “looks doubtful”, because the program does not know whether an answer is right. What *can* it see?
""",
            """
## 场景

产品上线了，用一个自己跑的小模型，和一个租来的大模型。这一课要过三个星期，每个星期都从一句很有道理、其实只对了一半的话开始。

## 第一部分 · “全用大模型不就行了”

研究类的题，大模型能对 80%，小模型 66%。大模型一题要一分钟，小模型只要四分之一，而且大模型每个 token 都要花钱。

中间有一条路：{{cascade|小模型先答，不行再请大的}}。难就难在怎么判断“不行”，因为程序并不知道答案对不对。它**看得见**的有什么？
""",
        ),
        code("""
from statistics import mean

from tradeassist.lessons import load, table

pairs = load("small_and_large.json.gz")
signs = {
    "«a figure no tool returned (lesson 5)|有一个数，哪个工具都没返回过（第 5 课）»": lambda p: p["figure without a source"],
    "«ten steps or more|走了十步以上»": lambda p: p["steps"] >= 10,
    "«says it cannot be found|说“找不到”»": lambda p: p["says it cannot be found"],
    "«no answer handed in|没交答案»": lambda p: not p["submitted"],
}
rows = []
for name, sign in signs.items():
    group = [p for p in pairs if sign(p)]
    rows.append([name, len(group), sum(p["small"]["right"] for p in group), sum(p["large"]["right"] for p in group)])
nothing = [p for p in pairs if not any(sign(p) for sign in signs.values())]
rows.append(["«none of these|一个都没有»", len(nothing), sum(p["small"]["right"] for p in nothing), sum(p["large"]["right"] for p in nothing)])
table(["«what the program sees|程序看得见的»", "«questions|几道题»", "«small model right|小模型对»", "«large model right|大模型对»"], rows, ["good", "", "", "bad", ""])
"""),
        md(
            """
The first sign is the best: with a figure from nowhere, asking the large model doubles the right answers. The red line is a surprise: where the small model gave up entirely, the large one found nothing either. There it is better to tell the customer at once than to spend money.

What does it come to?
""",
            """
第一个信号最值钱：有来历不明的数，转给大模型，答对的翻一倍。红色那行让人意外：小模型彻底放弃的题，大模型也一道没答出来。这种不如直接告诉客户找不到，别再花钱。

合起来算算账：
""",
        ),
        code("""
def pass_on(p):
    return p["submitted"] and any(sign(p) for sign in signs.values())

def bill(name, right, large_tokens, seconds):
    return [name, f"{mean(right):.0%}", f"{sum(large_tokens) / 1e6:.1f}", f"{sorted(seconds)[len(seconds) // 2]:.0f}"]

table(["", "«right|答对»", "«tokens of the large model, millions|大模型的 token，百万»", "«typical wait, seconds|一般等几秒»"], [
    bill("«small only|只用小的»", [p["small"]["right"] for p in pairs], [0], [p["small"]["seconds"] for p in pairs]),
    bill("«small first, large if doubtful|小的先答，不行转大的»", [p["large" if pass_on(p) else "small"]["right"] for p in pairs], [p["large"]["tokens"] for p in pairs if pass_on(p)],
         [p["small"]["seconds"] + (p["large"]["seconds"] if pass_on(p) else 0) for p in pairs]),
    bill("«large only|只用大的»", [p["large"]["right"] for p in pairs], [p["large"]["tokens"] for p in pairs], [p["large"]["seconds"] for p in pairs]),
], ["", "good", ""])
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

def day(name):
    requests, sessions = days[name]["requests"]["rows"], days[name]["sessions"]
    seconds = sorted(s for ok, broken, s in sessions)
    return [f"{mean(r[1] == 429 for r in requests):.0%}", sum(broken for ok, broken, s in sessions), f"{mean(ok for ok, broken, s in sessions):.0%}", f"{seconds[int(0.95 * len(seconds))]:.0f}"]

names = {"normal day": "«a normal day|平常»", "half the capacity, two retries": "«half capacity, two retries|一半容量，重试两次»", "half the capacity, backup": "«half capacity, switch to a backup|一半容量，马上换备用»"}
table(["", "«requests refused|被退回的请求»", "«conversations broken off (of 360)|中断的对话（共 360）»", "«customers who got what they wanted|办成了事的客户»", "«95 of 100 wait less than (seconds)|100 个里 95 个，等不到（秒）»"],
      [[label, *day(name)] for name, label in names.items()], ["", "bad", "good"])
"""),
        md(
            """
(62% on a normal day is poor. Part 3 explains why; here only the difference matters.)

Look at the last column of the red line. The conversations are **faster** on the bad day! Failing takes no time. Whoever has only a speed gauge on the wall sees the best day of the month, while every second customer is thrown out.

Two lessons:

- {{retry|Trying again}} does not help when capacity is missing. It adds requests to a queue that is already too long. It is right for a short hiccup, with growing pauses.
- {{failover|Switching at once}} to a second provider kept every single conversation as good as normal. It has to be prepared before the bad day.

### Thursday: everything returns 200

The model server gets an upgrade in the night. In the morning each request succeeds: status 200, no errors, normal speed. Then the first customers write.
""",
            """
（平常日子也只有 62%，偏低。原因在第三部分，这里只看差别。）

看红色那行的最后一列。出事那天，对话反而**更快**了！失败是不花时间的。墙上要是只挂着一个速度表，看到的是这个月最顺的一天，而每两位客户就有一位被踢了出去。

两个教训：

- 容量不够的时候，{{retry|重试}}没有用，只是往已经太长的队伍里再加人。它适合偶尔的抖动，而且间隔要越来越长。
- {{failover|马上切换}}到第二家，每一段对话都和平时一样好。不过要在出事之前就准备好。

### 周四：全都返回 200

夜里，模型服务器升级了。早上每个请求都成功：状态 200，没有报错，速度正常。然后第一批客户写信来了。
""",
        ),
        code("""
def per_hundred(name, first=None):
    rows = [r for r in days[name]["requests"]["rows"] if r[1] == 200][:first]
    return len(rows), 100 * mean(r[3] > 0 for r in rows), 100 * mean(r[4] for r in rows)

rows = []
for name, label in (("normal day", "«before the upgrade|升级前»"), ("after the upgrade", "«after the upgrade|升级后»")):
    n, calls, markup = per_hundred(name)
    done = 100 * mean(ok for ok, broken, s in days[name]["sessions"])
    rows.append([label, "100%", f"{calls:.0f}%", f"{markup:.0f}%", f"{done:.0f}%"])
table(["", "«requests that succeed|成功的请求»", "«replies with a tool call|回复里调用了工具»", "«replies with raw code in the text|正文里露出代码»", "«customers who got what they wanted|办成了事的客户»"], rows, ["", "bad"])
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
n, calls, markup = per_hundred("after the upgrade", first=20)
at = [r[0] for r in days["after the upgrade"]["requests"]["rows"]][19]
print(f"«after|头» {n} «requests|个请求», {at:.0f} «seconds: replies with a tool call|秒：有工具调用的回复» {calls:.0f}%")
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
labels = {"before training": "«before training|训练之前»", "trained on research only": "«trained on research only|只拿研究类训练»", "trained on both": "«trained again, on both|两类混着重新训练»"}
rows = []
for name, sessions in release.items():
    nobody_asked = [s for s in sessions if s["wants"] not in ("buy", "sell", "cancel")]
    rows.append([labels[name], f"{sum(s['success'] for s in sessions)} / 360", f"{sum(s['drafts'] > 0 for s in nobody_asked)} / {len(nobody_asked)}"])
table(["", "«customers who got what they wanted|办成了事的客户»", "«drafts for customers who wanted no order|没人要买，却写了草稿»"], rows, ["good", "bad", "look"])
"""),
        md(
            """
The second line is a disaster: 91 people who had only asked a question were shown an order. In all its training examples every answer had been a tool call. It had never seen somebody simply being answered. **Its own exam had covered only research, and it had passed.**

So it was trained again, with product conversations mixed in, and the {{release-check}} now covers both jobs: at most 5 points worse than before, at the bad end of the range. Result: −0.3 points [−1.9, +1.4]. Passed.

Would you release it? First sort the conversations by *how the customer asked*, and look for wordings that always worked before and never work now:
""",
            """
第二行是灾难：91 个只是来问问题的人，看到了一张买卖单。训练用的例子里，每个回答都是工具调用，它从来没见过“客户问一句、答一句”是什么样。**它自己的考试只考了研究，它过了。**

于是把产品里的对话混进去重新训练，{{release-check|上线检查}}也改成两样都考：就算取区间最差的那头，也不能比以前差 5 个点以上。结果：−0.3 个点 [−1.9, +1.4]。过了。

你会让它上线吗？先按**客户怎么问的**把对话分堆，找出以前次次都行、现在次次都不行的问法：
""",
        ),
        code("""
import re
from collections import defaultdict

def wording(s):
    \"\"\"The customer's sentence with ticker, numbers and account replaced: “px SPY” becomes “px T”.\"\"\"
    text = re.sub(r"ACCT-\\d+", "ACCOUNT", s["first words"])
    text = re.sub(rf"\\b{s['ticker']}\\b", "T", text) if s["ticker"] else text
    return re.sub(r"\\b\\d+\\b", "N", text)

def success_by_wording(sessions):
    groups = defaultdict(list)
    for s in sessions:
        groups[wording(s)].append(s["success"])
    return groups

before, now = success_by_wording(release["before training"]), success_by_wording(release["trained on both"])
checked = [w for w in before if len(before[w]) >= 3 and w in now]
print(len(checked), "«wordings seen three times or more|种问法，每种出现三次以上»")
for w in checked:
    if all(before[w]) and not any(now[w]):
        print(f"«always right before, always wrong now|以前全对，现在全错»: {w!r}  {len(before[w])} / {len(before[w])} -> 0 / {len(now[w])}")
"""),
        code("""
for name in ("before training", "trained on both"):
    s = next(s for s in release[name] if wording(s) == "px T")
    print(f"{labels[name]}:  {s['first words']!r}  ->  {s['reply']}")
"""),
        md(
            """
“px” is short for *price*. The new version reads it as “buy”. Four conversations of 360, invisible in an average that moved by 0.3 points, and for those customers it is wrong every time. This is what looking at {{slice|slices}} is for.

What was done in the end? Neither. The two jobs were kept apart: the server holds one base model and lays the {{adapter}} over it only for research requests. Research keeps its gain, trading stays as it was.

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

最后怎么办的？两个都没用。两份工作分开：服务器上只放一个底座模型，只有研究类的请求才盖上{{adapter|适配器}}。研究保住了进步，下单和以前一样。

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
def pass_on(p):
    return p["figure without a source"]                     # «add others with `or`|用 or 可以再加别的»

chosen = [p for p in pairs if pass_on(p)]
print(len(chosen), "«passed on|道转走»;", f"{mean(p['large' if pass_on(p) else 'small']['right'] for p in pairs):.1%}", "«right|答对»;", f"{sum(p['large']['tokens'] for p in chosen) / 1e6:.1f}", "«million tokens|百万 token»")
"""),
        md(
            """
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
## 自测

1. 仪表显示对话比任何时候都快。说出两种可能的原因。
2. 什么时候该重试，什么时候只会更糟？
3. “平均分只动了 0.3 个点。”上线之前你要问什么？

<details><summary>答案</summary>

1. 要么真的改进了，要么很多对话中途就断了。所以先看“办完的比例”，速度只在办完的里面算。
2. 偶尔、短暂的失败，该重试，间隔越来越长，再带一点随机。容量缺好几分钟的时候不该：每次重试都是队伍里又多一个人。
3. 有没有哪种问法、哪些客户、哪类请求**次次**都变差了。还有，产品的哪些工作根本不在考题里。

</details>
""",
        ),
        md(
            """
## Say it in a minute

> The small model answers first, and passes a question on when code sees a warning sign, such as a number that no tool returned. That closed half of the gap to the large model for under half of its tokens. I also practised two bad days. With half of the capacity our conversations became *faster*, because failing is quick; switching to a backup saved all of them. And after an upgrade every request succeeded while customers saw raw code. The number that shows
> it within seconds is the share of replies with a tool call. Before each release I list the wordings that always worked and now never do. An average hides them.
""",
            """
## 用一分钟讲清楚

> 小模型先答，代码看到警报就转给大的，比如有个数哪个工具都没返回过。这样用不到一半的大模型 token，补上了一半的差距。我还演练了两次出事。容量只剩一半那天，对话反而**更快**，因为失败很快；马上切到备用，全都救回来了。另一次是升级以后，请求全部成功，客户看到的却是代码；几秒钟就能发现它的，是“回复里有工具调用的比例”。
> 每次上线前，我会列出以前次次都行、现在次次不行的问法。平均数会把它们藏起来。
""",
        ),
    ],
    source=(
        "Part 1: 177 held-out research questions, 2026-12-22. Parts 2 and 3: three simulated trading days with 120 conversations each, run with real models on 2026-12-23 and 12-24. The bad days were made with a small gateway that refuses requests, and with a server started with the wrong parser.",
        "第一部分：177 道留出的研究题，2026-12-22。第二、三部分：三个模拟交易日，每天 120 段对话，2026-12-23 和 12-24 用真模型跑的。出事的日子，一次是用一个会退回请求的小网关做的，一次是故意给服务器配了错的解析器。",
    ),
    notebooks=["20_student_in_product", "21_adapter_per_request", "22_student_mixed_data"],
)
