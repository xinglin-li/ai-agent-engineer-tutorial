"""An incident. The rate of hand-offs went up; was it the agent or the customers?"""

from kit import Card, Choice, Day, Message, Review, code, decide, exercise, md

ROLL_BACK = decide(
    "roll-back",
    "It is 9:20, and Tom is waiting for your answer. What do you do?",
    "现在 9 点 20 分，Tom 在等你回话。你怎么办？",
    Choice(
        ("Roll everything back at once", "马上全部退回旧版"),
        (
            """
The rate falls from 11.7% to about 10.5%, and not to 7.8%. Tomorrow Tom writes: “You rolled back, and it did not help.” And northbrook, whose customers had no trouble with the new tools, has lost them too.

You will see further down where the 10.5% comes from.
""",
            """
转人工率从 11.7% 降到 10.5% 左右，回不到 7.8%。明天 Tom 会写：“回滚了，根本没用。”而 northbrook 的客户本来用新工具用得好好的，现在也没得用了。

10.5% 是怎么来的，往下看就知道。
""",
        ),
    ),
    Choice(
        ("Wait until tomorrow: perhaps it goes away", "等到明天，说不定自己就好了"),
        (
            """
It does not go away. Every day, about 35 more customers of one firm end up on the phone although they only wanted to place an order. Nobody has noticed yet that it is only that firm.
""",
            """
它不会自己好。每天都有大约 35 位客户，只想下个单，却被转去打电话，而且全是同一家公司的。这一点，还没有人发现。
""",
        ),
    ),
    Choice(
        ("Say “one hour”, and look at who came", "回一句“给我一小时”，先看来的都是谁"),
        (
            """
An hour is cheap here: nobody is losing money, the customers are only waiting for a person. In that hour you find out that Tom is one third right, and *where* he is right. Then you roll back one version for one firm.
""",
            """
这里等一小时不贵：没有人亏钱，客户只是多等一会儿人工。这一小时里你会发现，Tom 说对了三分之一，而且你知道他对在**哪里**。然后只给一家公司退回一个版本。
""",
        ),
        ours=True,
    ),
)

DAY = Day(
    slug="more_customers_want_a_person",
    title=("More customers ask for a person", "转人工的客户变多了"),
    goal=(
        "The alarm rings, and the support lead wants to roll everything back. Find out what really happened before anybody touches anything.",
        "报警响了，客服主管要求全部回滚。在谁动手之前，先查清楚到底发生了什么。",
    ),
    topics="monitoring · incident analysis · rollback",
    asked=("An alarm goes off in production. Walk me through what you do.", "线上报警响了，你一步步怎么查？"),
    minutes=50,
    real=("The log is simulated, with a cause hidden in it. The method is the one used on real logs", "日志是模拟的，里面藏了一个原因。查的方法和查真实日志一样"),
    words=["incident", "hand-off", "mix-rate", "slice", "tenant", "rollback"],
    inbox=[
        Message("alarm", "9:10", ("Hand-off rate: **11.7%**. Usual: 7.8%.", "转人工率：**11.7%**。平时：7.8%。")),
        Message("tom", "9:14", ("My people had nearly 500 extra calls. Your agent has become stupid. **Roll it back!**", "我这边多接了将近 500 通电话。你们的 agent 变笨了，**回滚！**")),
        Message("mei", "9:15", ("Nobody touches anything until we know what it is. You have the log of the last two weeks.", "查清楚之前，谁都不许动。最近两周的日志在你手里。")),
    ],
    cells=[
        md(
            """
## The situation

Support is handling more conversations. Tom wants to restore the previous version, a {{rollback}}. Mei wants to know which requests changed before deciding how much to roll back.

You have 24,000 lines of log. Go step by step, and at each step write down what you think *before* you read on.
""",
            """
## 场景

需要{{hand-off|转人工}}的对话变多了。Tom 要求立刻把产品换回旧版，这叫{{rollback|回滚}}。Mei 想先查清楚哪些请求出了问题，再决定回滚哪些功能。

你手里有 24,000 行日志。一步一步来，每一步都**先**写下你的想法，再往下看。
""",
        ),
        code("""
import pandas as pd

log = pd.read_csv("../data/two_weeks.csv.gz").fillna("")    # «a table: one row per conversation|一张表：一行一次对话»
print(log.sample(5, random_state=3).to_string(index=False))
print()
for week, rows in log.groupby("week"):
    handed_over = rows["handed over"]                       # «a column of 0 and 1, so its average is the share|一列 0 和 1，所以平均数就是比例»
    print(f"«week|第» {week}«:| 周：» {handed_over.sum():,} / {len(rows):,} = {handed_over.mean():.1%}")
"""),
        md(
            """
The rate rose from 7.8% to 11.7%. Both weeks had 12,000 conversations, so the team handled 1,407 − 939 = 468 extra hand-offs. We still need to find out why.

**Before you go on**: write down *two* completely different stories that would both produce these two numbers.

<details><summary>For example</summary>

1. The agent has become worse. It fails at things it could do last week.
2. The agent is exactly as good as before, but the customers have come with harder questions.

In the first story, rolling back helps. In the second, it does nothing at all.

</details>
""",
            """
转人工率从 7.8% 升到 11.7%。两周各有 12,000 次对话，客服实际多接了 1,407 − 939 = 468 次。原因还得往下查。

**先别往下看**：写下**两个**完全不同的故事，都能产生这两个数。

<details><summary>比如</summary>

1. agent 变差了，上周做得来的事，这周做不来。
2. agent 和以前一样好，只是客户带来了更难的问题。

第一个故事里，回滚有用。第二个故事里，回滚一点用都没有。

</details>
""",
        ),
        ROLL_BACK,
        md(
            """
## Step 1 · Did the requests change, or did we handle them differently?

The log says what each conversation was about. For each kind, two things: its share of all conversations, and how often it was handed over.
""",
            """
## 第 1 步 · 是问题变了，还是处理同类问题的效果变了？

每一行都记了客户要办什么事。以研究类请求为例，先算研究类对话占全部对话的比例，再算研究类对话里有多少转给了人工。前一个分母是全部对话，后一个分母只有研究类对话。
""",
        ),
        code("""
def by(column, log):
    \"\"\"«For each kind (or firm): its share of all conversations and its rate of hand-offs, week by week.|每一类（或每家公司）：占全部对话的多少、转人工的比例，两周分开。»\"\"\"
    groups = log.groupby([column, "week"])["handed over"]
    size = groups.size().unstack("week")                    # «how many conversations; one column per week|有几次对话，一周一列»
    rate = groups.mean().unstack("week")
    share = size / size.sum()
    return pd.DataFrame({
        "«share, week 1|占比，第 1 周»": share[1],
        "«share, week 2|占比，第 2 周»": share[2],
        "«handed over, week 1|转人工，第 1 周»": rate[1],
        "«handed over, week 2|转人工，第 2 周»": rate[2],
    })

kinds = by("intent", log)
(100 * kinds).round(1)
"""),
        md(
            """
Two things changed, not one:

- **research** questions doubled their share, from 14% to 27%. In both weeks, about 22% of them were handed over.
- For **orders**, the fraction of conversations handed to a person rose from 8.4% to 12.4%.

We want to explain the 3.9 percentage point rise. The {{mix-rate|mix}} is the share of traffic of each type. The {{mix-rate|rate}} is the share handed to a person within that type. For each type, calculate two contributions.

- mix = change of its share × its average rate
- rate = change of its rate × its average share

Average the two weeks for each factor. This splits the change exactly and treats both weeks symmetrically.
""",
            """
变的不是一样，是两样：

- **research**（研究类）问题的占比翻了一倍，从 14% 到 27%。两个星期里，这一类都有约 22% 转了人工。
- **order**（下单）这一类里，转人工率从 8.4% 升到了 12.4%。

总转人工率涨了 3.9 个百分点。各类请求所占的份额变了，能解释多少？同一类里转人工的比例变了，又能解释多少？下面把这两个影响分开算，分别叫{{mix-rate|占比变化（mix）}}和{{mix-rate|比率变化（rate）}}。每一类都算两项。

- 占比的部分 = 占比的变化 × 平均的转人工率
- 比率的部分 = 转人工率的变化 × 平均的占比

这里取两个星期的平均值。这样两周的权重相同，两部分加起来正好等于总变化。
""",
        ),
        code("""
def split(table):
    \"\"\"«Take the change apart: other customers came (mix), or the same kind went worse (rate).|把变化拆开：来的人不一样了（占比），还是同一类做得更差了（比率）。»\"\"\"
    share_1, share_2, rate_1, rate_2 = (table[column] for column in table.columns)
    return pd.DataFrame({
        "«from mix|来自占比»": (share_2 - share_1) * (rate_1 + rate_2) / 2,
        "«from rate|来自比率»": (rate_2 - rate_1) * (share_1 + share_2) / 2,
    })

parts = split(kinds)
parts.loc["«together|合计»"] = parts.sum()
(100 * parts).round(2)
"""),
        md(
            """
The changing mix accounts for 2.6 points of the rise. A greater share of requests were about research, which often needs a person anyway. The other 1.3 points come from changes within request types. **Two thirds of the alarm have nothing to do with the agent.**

Which requests should we investigate first?

## Step 2 · Follow the fault

It is in `order`. Cut that further: by firm, then by day.
""",
            """
其中 2.6 个百分点来自占比变化。研究类问题原本就容易转人工，这周它们占的份额又大了。另有 1.3 个百分点来自各类内部转人工率的变化。**也就是说，这次报警有三分之二和 agent 没关系。**

先从哪一类查起？

## 第 2 步 · 顺着故障往下追

它在 `order` 里。再往细里切：先按公司，再按天。
""",
        ),
        code("""
orders = log[log["intent"] == "order"]                      # «only the rows about orders|只留下单的那些行»
per_firm = orders.pivot_table(index="firm", columns="week", values="handed over")            # «the average for each firm and week|每家公司、每一周的平均»
print((100 * per_firm).round(1).to_string())
print()

harbor = orders[orders["firm"] == "harbor"]
per_day = harbor.groupby(["day", "version"])["handed over"].agg(["mean", "size"])
per_day["mean"] = (100 * per_day["mean"]).round(0)
print(per_day.to_string())
"""),
        md(
            """
In the log, days are numbered from 0. On the row labelled **10**, `tools-v7` first appears and the hand-off rate for Harbor orders jumps from around 8% to nearly half. Northbrook is steady. Harbor orders make up only about one conversation in twenty, so the jump barely shows in the overall rate.

## Step 3 · What do the customers of harbor run into?
""",
            """
日志的日期编号从 0 开始。看 **`day = 10`** 那行，`tools-v7` 第一次出现，Harbor 下单类对话的转人工率就从平时的 8% 左右跳到了接近一半。Northbrook 没什么变化。Harbor 的下单只占全部对话的约二十分之一，所以单看总转人工率，很容易漏掉这次故障。

## 第 3 步 · harbor 的客户碰到了什么？
""",
        ),
        code("""
new_version = harbor[harbor["version"] == "tools-v7"]
broken = new_version[new_version["handed over"] == 1]
print(broken["reason"].value_counts().to_string())
print()

# «What if harbor's orders went as usual again?|如果 harbor 的下单恢复正常，会怎样？»
usual = orders[orders["version"] == "tools-v6"]["handed over"].mean()
saved = len(broken) - usual * len(new_version)
week_2 = log[log["week"] == 2]["handed over"]
rate = (week_2.sum() - saved) / len(week_2)
print(f"«if harbor's orders went back to|如果 harbor 的下单回到» {usual:.1%}: {saved:.0f} «fewer hand-offs in week 2|次转人工会消失»")
print(f"«the rate of the whole week would be|整个第 2 周的比率会是» {rate:.1%}")
"""),
        md(
            """
“Account rules missing” means the new tool doesn't have Harbor's order limits. When it can't check an order, it routes the customer to support. The last two lines estimate what would have happened if those orders had the same hand-off rate as all orders on `tools-v6`. We haven't observed a rollback yet.

**Your report, in three sentences**, before you open the example:

<details><summary>Example</summary>

*Two thirds of the increase are research questions, which doubled; the agent handles them as well as before. One third is a fault: since day 10 the new tools version has been missing harbor's account rules, and nearly half of harbor's orders end with a person. We are rolling back that version for harbor now; over the four affected days that would have avoided about 140 hand-offs, but the rate will stay near 10.5%, because demand has changed.*

</details>

The last half-sentence is important. If you do not say it, on Tuesday someone will write: “You rolled back and it is still high. So it did not help!”

## In a real company

| Here | In production |
|---|---|
| one alarm, on the total | alarms for each firm and each kind of request, with a minimum number of cases, so that small groups do not ring all the time |
| the reason stands in the log | only if somebody wrote it there. Good error messages are half of every investigation |
| the version stands in each line | always write it down. Without that column, finding the cause would take a week |
| repaired by going back | plus a test which would have stopped the release: run each firm's rules against the new version |
| three sentences for the team | plus a *post-mortem* a few days later: a page on what happened, who was hit, why, and which test is new. Without names, because the aim is a better system and not a culprit |

## Change one thing

Split by *firm* instead of by kind of request. Do mix and rate still have the same size? What does that tell you?
""",
            """
“account rules missing”表示新版工具缺少 Harbor 的账户限额，比如一张订单最多能下多少钱。没法核对限额，就转给人工。最后两行用旧版 `tools-v6` 处理的全部下单请求的转人工率作参考，估计故障期间如果沿用旧版会怎样。这个数是估算的，回滚后还要再查日志验证。

**用三句话写你的报告**，写完再打开例子：

<details><summary>例子</summary>

*涨的部分里，三分之二是研究类问题，这类问题多了一倍，agent 处理得和以前一样好。另外三分之一是故障：从第 10 天起，新版工具缺了 harbor 的账户规则，harbor 的下单有近一半要转人工。我们正在给 harbor 退回旧版，按出故障这四天的记录估算，本可以少转约 140 次人工；但转人工率还会在 10.5% 左右，因为需求变了。*

</details>

最后半句很要紧。不说的话，周二就会有人写：“回滚了还是这么高，说明根本没用！”

## 真公司里是什么样

| 这里 | 生产环境 |
|---|---|
| 只有一个报警，看总数 | 每家公司、每类请求各有报警，还要规定最少多少次才算，免得小的格子天天响 |
| 原因就写在日志里 | 前提是有人写进去。好的报错信息，等于查了一半 |
| 每一行都写着版本 | 一定要记。没有这一列，得查上一个星期 |
| 退回旧版就修好了 | 还要加一个本该拦住它的测试：每家公司的规则，都拿新版跑一遍 |
| 三句话讲给团队听 | 几天以后再写一份**复盘**（post-mortem）：一页纸，写清楚发生了什么、影响了谁、为什么、新加了哪个测试。不点名，因为目的是把系统改好，不是找人背锅 |

## 你来改一处

不按请求种类拆，改成按**公司**拆。占比和比率还是一样大吗？这说明什么？
""",
        ),
        code("""
parts = split(by("firm", log))
for column in parts.columns:
    print(f"{column}: {100 * parts[column].sum():+.2f}")
"""),
        md(
            """
Now everything seems to be “rate”. The same data, another story! The split only answers the question you ask: *seen by firm*, nothing changed in who came. That is why it is a tool for searching and not a proof. The proof came from the day, the version and the reason in the log.

## Check yourself

1. What would have happened if the whole system had been rolled back at 9:15?
2. Harbor's share of all orders is one fifth. If it were one fiftieth, would anybody have noticed the fault?
3. Is the “mix” part a problem that needs no action?

<details><summary>Answers</summary>

1. Harbor would have been repaired, the rate would have fallen to about 10.5%, and everybody would have concluded that the rollback had failed. Any other improvement of the release would have been lost as well.
2. Not from the total. That is why alarms have to watch each firm.
3. It is not a fault, but it is news: customers want more research help, and one in five of them ends with a person. That is a reason to improve research, and to plan more people for the moment.

</details>
""",
            """
现在看上去全是“比率”了。同样的数据，换了一个故事！这种拆法只回答你问的那个问题：**按公司看**，来的人没变。所以它是用来找线索的，不是证明。证明来自日志里的日期、版本和原因。

## 自测

1. 如果 9:15 就把整个系统回滚了，会怎样？
2. harbor 的下单占全部下单的五分之一。要是只占五十分之一，会有人发现这个故障吗？
3. “占比”那部分，是不是就不用管了？

<details><summary>答案</summary>

1. harbor 会修好，总的比率降到 10.5% 左右，然后大家都会说回滚没用。这次发布里别的改进，也一起没了。
2. 从总数上看不出来。所以报警要一家一家地看。
3. 它不是故障，但是个消息：客户更想要研究方面的帮助，其中五分之一最后还得找人。该去改进研究这一块，眼下也要多排几个人。

</details>
""",
        ),
        *exercise(
            (
                """
Next time you want to find this in a minute. Write `grew_most(log)`: which reason for a hand-off grew the most from week 1 to week 2?

One way: keep the rows with `log["handed over"] == 1`, then `groupby(["reason", "week"]).size().unstack("week", fill_value=0)` gives a table with one row per reason and a column for each week. `x.idxmax()` is the name of the largest entry.
""",
                """
下次，你希望一分钟就能查出来。写出 `grew_most(log)`：从第 1 周到第 2 周，哪个转人工的原因涨得最多？

一种做法：先留下 `log["handed over"] == 1` 的行，再用 `groupby(["reason", "week"]).size().unstack("week", fill_value=0)`，得到一张表，一行一个原因，一列一周。`x.idxmax()` 给出最大的那一项的名字。
""",
            ),
            """
def grew_most(log):
    # «your lines go here|你的代码写在这里»
    return ""
""",
            """
found = grew_most(log)
print("✓ «right|对了»:" if found == "limit check failed: account rules missing" else "«not yet|还不对»:", found)
""",
            """
def grew_most(log):
    handed_over = log[log["handed over"] == 1]
    counts = handed_over.groupby(["reason", "week"]).size().unstack("week", fill_value=0)
    return (counts[2] - counts[1]).idxmax()
""",
        ),
        md(
            """
## What you say in tomorrow's stand-up

> Hand-offs rose from 8 to 12 percent and the support lead wanted a rollback. I split the rise first. Two thirds came from the customers: research questions had doubled, and they always need a person more often. The rest was a real fault in one place: one firm's orders, since the day a new tools version went live without that firm's rules. We rolled back only that, and I told the support lead in advance that the rate would stay near 10.5.
> Since then we have an alarm for each firm.
""",
            """
## 明天站会上怎么说

> 转人工率从 8% 涨到 12%，客服主管要求回滚。我先把涨的部分拆开：三分之二来自客户，研究类问题多了一倍，这类本来就更常要找人；剩下的是一处真的故障，只在一家公司的下单上，从新版工具上线那天开始，上线时漏了那家公司的规则。我们只退回了这一处，并且提前告诉主管，转人工率还会在 10.5% 左右。
> 从那以后，每家公司都有自己的报警。
""",
        ),
    ],
    cards=[
        Card(
            ("A rate has gone up. Which two causes do you separate first?", "一个比率涨了，先分开哪两种原因？"),
            (
                "**Mix**: other customers came. **Rate**: the same kind of request went worse. The change can be split exactly into the two.",
                "**占比**：来的人不一样了。**比率**：同一类请求做得更差了。变化可以正好拆成这两部分。",
            ),
        ),
        Card(
            ("Why cut a number into slices?", "为什么要按切片看？"),
            ("An average hides a small group in deep trouble. Cut by customer, kind of request, version and day.", "平均数会把一小群出大事的人藏起来。按客户、请求种类、版本、日期分别看。"),
        ),
        Card(
            ("The first three questions in an incident?", "出事时最先问哪三个问题？"),
            (
                "What changed? Since when? For whom? Put the start of the trouble next to releases, new data and traffic.",
                "什么变了？从什么时候开始？影响谁？把出事的时间和发布、数据更新、流量放在一起对。",
            ),
        ),
        Card(
            ("Before you roll something back, what do you say out loud?", "回滚之前，要先说清楚什么？"),
            (
                "What you expect the number to do. Here: it will fall to 10.5%, not to 7.8%, because the demand has changed.",
                "你预计这个数会变成多少。这里是：会降到 10.5%，回不到 7.8%，因为需求变了。",
            ),
        ),
        Card(
            ("What belongs into a post-mortem?", "事故复盘写什么？"),
            (
                "What happened, who was hit, the cause, what was done, and the test that would have caught it. No names, no blame.",
                "发生了什么、影响了谁、原因、怎么处理的，还有本该拦住它的那个测试。不点名，不怪人。",
            ),
        ),
    ],
    review=Review(
        title=("Fewer alarms at night", "夜里少响几次"),
        says=(
            "The hand-off alarm rings too often. I have moved the line from 10% to 15%.",
            "转人工的报警响得太勤。我把线从 10% 提到了 15%。",
        ),
        diff="""
-ALARM_AT = 0.10          # «share of conversations handed over, all firms together|转人工的比例，所有公司加在一起»
+ALARM_AT = 0.15
""",
        answer=(
            "With this line nobody would have noticed: the total only rose to 11.7%, while nearly half of harbor's orders ended with a person. A higher line does not make things calmer, it makes us blind. The alarm is annoying because it asks the wrong question. Let us watch each firm and each kind of request by itself, with a minimum number of cases, and wake somebody only for those.",
            "按这条线，这次谁都不会发现：总数只涨到 11.7%，而 harbor 的下单有将近一半转给了人工。线提高了，不会更太平，只会看不见。它烦人，是因为问错了问题。应该一家公司一家公司、一类请求一类请求地看，再规定最少要有多少次才算数，只为这些叫醒人。",
        ),
    ),
    source=(
        "`two_weeks.csv.gz` is written by `scripts/days/make_samples.py`: 24,000 simulated conversations with a fault planted on day 10.",
        "`two_weeks.csv.gz` 由 `scripts/days/make_samples.py` 生成：24,000 次模拟的对话，第 10 天埋了一个故障。",
    ),
)
