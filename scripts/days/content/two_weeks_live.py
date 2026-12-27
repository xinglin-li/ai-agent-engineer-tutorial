"""Version 2 goes live, a tenth first; then the customers change, our own check overrules the model, and the wheel turns again."""

from kit import Card, Choice, Day, Message, Review, code, decide, exercise, md

WHO_GETS_IT = decide(
    "who-gets-it",
    "Version 2 is to be tried on a tenth. A tenth of what?",
    "第 2 版先给十分之一试。什么的十分之一？",
    Choice(
        ("Of the conversations: every tenth one, at random", "对话的十分之一：每十段随机挑一段"),
        (
            """
Then the same customer gets a quick assistant in the morning and one that asks silly questions at noon. That is confusing for them, and for you as well: whether somebody is content does not depend on one conversation alone.
""",
            """
那同一位客户，早上碰到的助手利落，中午碰到的又开始问傻问题。客户糊涂，你也糊涂：一个人满不满意，不是单看一段对话的。
""",
        ),
    ),
    Choice(
        ("Of the customers: whoever is in the tenth stays there", "客户的十分之一：选中了就一直用新版"),
        (
            """
Each person meets one assistant. A number between 0 and 1 is computed from the customer's id, always the same one. Below 0.1 means version 2. When the tenth becomes a half, those who had it keep it.
""",
            """
一个人只碰到一个助手。用客户编号算出一个 0 到 1 之间的数，每次算都一样，小于 0.1 的用第 2 版。以后从十分之一放宽到一半，原来那些人不用换。
""",
        ),
        ours=True,
    ),
    Choice(
        ("Volunteers: whoever ticks “I like to try new things”", "自愿报名：勾选“我喜欢尝鲜”的"),
        (
            """
Fine for collecting opinions, useless for a comparison. People who like to try new things write differently, trade differently and forgive more. You would be comparing people, not versions.
""",
            """
收集意见可以，拿来比较没用。爱尝鲜的人，说话不一样，交易不一样，也更肯原谅。你比的就成了人，不是版本。
""",
        ),
    ),
)

WHAT_CHANGED = decide(
    "what-changed",
    "Wednesday, 11 a.m. Tom's desk is full, and nobody has released anything since Friday. What do you do?",
    "星期三上午 11 点。Tom 的桌上堆满了单子，可从上周五起，谁也没发布过东西。你怎么办？",
    Choice(
        ("Back to version 1, and then we look", "先退回第 1 版，再慢慢查"),
        (
            """
A good reflex after a release. But version 2 is not new: half of the customers got it a week ago and the others on Friday evening, and until yesterday everything was fine. And version 1 does not understand the new sentence either; it only asks everybody else silly questions again.
""",
            """
刚发布完出事，这么做是对的。可第 2 版已经不新了：一半客户一个星期前就换上了，另一半是上周五晚上换的，到昨天为止都好好的。而且新来的那种说法，第 1 版也听不懂，只会让其他客户重新开始被问傻问题。
""",
        ),
    ),
    Choice(
        ("The model must have changed. Call Jonas", "肯定是模型变了，去找 Jonas"),
        (
            """
A provider update is possible. But the same 134 questions have produced a steady score every day this week. Check what customers asked today as well. The fixed questions cannot cover every new request.
""",
            """
供应商有可能更新过模型。不过这周每天跑同样的 134 道题，分数很稳定。也得看看客户今天问了什么。固定题未必覆盖新请求。
""",
        ),
    ),
    Choice(
        ("Read what customers wrote today that nobody had written before", "去读今天客户写的、以前没人写过的话"),
        (
            """
The score on the fixed questions is steady, but “cannot tell” has more than doubled. Read the requests the rules couldn't interpret. Did customers start asking for something new?
""",
            """
固定题分数很稳定，规则说“说不准”的比例却翻了一倍多。先读读规则没读懂的那些话，看看客户是不是有了新需求。
""",
        ),
        ours=True,
    ),
)

GOES_LIVE = decide(
    "goes-live",
    "Version 3 passed both exams and handled 97% of new customers' requests correctly on the first try. Would you release it on Tuesday?",
    "两套考题都过了，新客户的请求有 97% 第一次就办对。星期二，第 3 版上线吗？",
    Choice(
        ("Yes: a tenth first, then everybody, as always", "上：照旧，先十分之一，再全部"),
        (
            """
It has to go out like that in any case, and a tenth limits the damage. But a canary only shows what somebody notices. You are about to meet a mistake that nobody would have noticed: not the dashboard, not your two conditions for Mei, and not Tom's people.
""",
            """
反正都得这么放，先放十分之一，出了事也只伤到这么多人。可灰度只照得出有人会注意到的事。马上你会看到一种错，谁都不会注意到：看板不会，你给 Mei 的那两个条件不会，Tom 的人也不会。
""",
        ),
    ),
    Choice(
        ("Yes, but the trained copy: it is best in every column", "上，但上训练过的那份：每一列都是它最好"),
        (
            """
You will end up with it, but not because of this table. Taking the highest number is how version 3 nearly got out. You do not know yet what the copy is better at, or whether it is worth its price: two hours on a rented card, and the same again with every new model.
""",
            """
最后你确实会选它，但理由不是这张表。谁的数最高就选谁，第 3 版就是这样差点上线的。它到底强在哪儿，值不值这个价，你现在还不知道：租来的显卡要跑两小时，以后每换一次模型还得再来一遍。
""",
        ),
    ),
    Choice(
        ("Not yet. First I want to see every kind of request by itself", "先不上：我要把每一类请求分开看一遍"),
        (
            """
Check where the errors occur and what they cost. A high average can hide a group that's doing worse than last week. Even a few orders in the wrong direction deserve a closer look.
""",
            """
先看错在哪些请求上，再看错了有多大影响。整体正确率很高，某一类客户的体验仍可能比上周差。哪怕只有几张草稿把买卖方向写反，也值得逐张查。
""",
        ),
        ours=True,
    ),
)

DAY = Day(
    slug="two_weeks_live",
    title=("Two weeks live", "上线两周"),
    goal=(
        "Roll out version 2 in stages, compare both versions on the same days and use the new requests in the log to test version 3.",
        "分批上线第 2 版，用同几天的来访比较新旧版本。再从日志里找出新需求，用它们检验第 3 版。",
    ),
    topics="canary release · A/B test · monitoring · drift · data flywheel",
    asked=("Your new version is live. How do you know it helps, and what do you watch afterwards?", "新版上线了。怎么知道它真的有用？之后要盯什么？"),
    minutes=80,
    real=("Every answer is from the real model; the customers, the prices and the advertisement are invented", "每个回答都来自真模型；客户、股价和广告是编的"),
    words=["canary", "ab-test", "srm", "cuped", "proxy-metric", "sentinel", "drift", "rollback", "flywheel"],
    inbox=[
        Message("jonas", "8:45", ("Version 2 stands ready on the second server. Who gets it?", "第 2 版已经在第二台服务器上待命了。先给谁用？")),
        Message(
            "mei",
            "8:52",
            ("A tenth, then half, then everybody. And before you start, tell me what would make you pull it back.", "先十分之一，再一半，再全部。开始之前先告诉我：出现什么情况，你会把它撤回来？"),
        ),
        Message(
            "sofia",
            "9:00",
            (
                "By the way, our new advertisement starts on Wednesday of next week: **“Bring Apple down to 10% of my portfolio. Just say it.”** Customers will love it!",
                "对了，下周三起我们有个新广告：**“把苹果降到我总资产的 10%，说一声就行。”** 客户肯定喜欢！",
            ),
        ),
    ],
    cells=[
        md(
            """
## The situation

It is Monday, January 4. You approved a limited rollout on {{#who_still_has_to_look}}. Now follow two weeks of simulated visits. Which changes will customers notice? Which will escape the checks we designed in December?

(Read Sofia's message again. Nobody in the team has given it a thought. That happens.)

## Step 1 · Who gets it?
""",
            """
## 场景

1 月 4 日，星期一。{{#who_still_has_to_look}}你同意先让一小部分客户试用第 2 版。接下来两周，我们用模拟客户的来访记录看看，哪些改动让客户少费了工夫，哪些新问题会躲过十二月设计的检查。

（Sofia 的消息再读一遍。组里没有一个人多想。这种事常有。）

## 第 1 步 · 给谁用？
""",
        ),
        WHO_GETS_IT,
        code("""
import json

from tradeassist.notebook import load, table
from tradeassist.release import bucket, split_is_fair

live = load("two_weeks_live.json.gz")
visits = live["visits"]                                     # «one dictionary per conversation: day, customer, version, what they wrote, and fault: what went wrong first|一段对话一个字典：day 日期，customer 客户，version 版本，wrote 写了什么，fault 最先错在哪……»
OLD, NEW = "4.1.0", "4.2.0"
MONDAY, TUESDAY, WEDNESDAY, THURSDAY, FRIDAY = [f"2027-01-0{d}" for d in range(4, 9)]

for customer in ("u-0001", "u-0002", "u-0003"):               # «the second value is the name of the test: another test divides the customers differently|第二个值是这次测试的名字：换一次测试，客户就重新分»
    print(customer, f"{bucket(customer, 'order-tools-2'):.3f}")

def customers(version, days):
    return {v["customer"] for v in visits if v["version"] == version and v["day"] in days}

new, old = customers(NEW, [WEDNESDAY, THURSDAY, FRIDAY]), customers(OLD, [WEDNESDAY, THURSDAY, FRIDAY])
print(f"\\n«from Wednesday on|从星期三起»: {len(new)} «customers with version 2, |位客户用第 2 版，»{len(old)} «with version 1|位用第 1 版»")
print(f"«both|两个都碰到过»: {len(new & old)}   «chance of a split at least this uneven|随机分也会这么不均匀的可能»: {split_is_fair(len(new), len(old), 0.5):.0%}")
"""),
        md(
            """
The last line checks for a {{srm}}. Here we count customers who visited from Wednesday to Friday, when the planned split was half and half. If the split worked as planned, how often would we see a gap this large or larger? A result as small as 0.1% would be a reason to check the assignment and logs first.

The groups have different numbers of customers, so we compare rates. We agree with Mei to roll back within an hour if either of these conditions holds for version 2.

- A higher fraction of **visits** produce an unwanted draft than in version 1.
- The share of **customers** asking for a person is at least twice that of version 1.

## Step 2 · What can a tenth tell you?
""",
            """
最后一行做的是{{srm|样本比例检查（SRM）}}。这里只统计周三到周五来过的客户，因为这三天才计划各分一半。假如确实按计划随机分组，出现这么大甚至更大人数差距的概率是多少？如果只有 0.1%，就先排查分流和日志。

两组人数不同，所以要比比例。我们和 Mei 事先约好，触发下面任一条件，就在一小时内撤回新版。

- 按**来访次数**算，助手擅自起草订单的比例比旧版高。
- 按**客户人数**算，要求转人工的比例达到旧版的两倍或更多。

## 第 2 步 · 十分之一能告诉你什么？
""",
        ),
        code("""
from tradeassist.release import change_of_rate

def by_customer(version, days, value):
    \"\"\"«For each customer the list of all visits, 1.0 or 0.0.|每位客户一个列表，一次来访一个 1.0 或 0.0。»\"\"\"
    out = {}
    for v in visits:
        if v["version"] == version and v["day"] in days:
            out.setdefault(v["customer"], []).append(float(value(v)))
    return out

METRICS = {
    "«success on the dashboard|看板上的成功»": lambda v: v["dashboard"],
    "«the customer had to write more than once|客户得写不止一遍»": lambda v: v["messages"] > 1,
    "«right at once (only we know)|第一次就对（只有我们知道）»": lambda v: v["fault"] is None,
}

def compare(days):
    rows = []
    for name, value in METRICS.items():
        a, b = by_customer(NEW, days, value), by_customer(OLD, days, value)
        r = change_of_rate(list(a.values()), list(b.values()))
        rows.append([name, f"{r['old']:.0%}", f"{r['new']:.0%}", f"{100 * r['change']:+.0f}", f"{100 * r['low']:+.0f} … {100 * r['high']:+.0f}"])
    return table(["", "«version 1|第 1 版»", "«version 2|第 2 版»", "«points|差几个点»", "«the true value probably lies in|真实值大概落在»"], rows)

def check_release(days):
    rows = []
    for version in (OLD, NEW):
        group = [v for v in visits if v["version"] == version and v["day"] in days]
        unwanted = sum(v["fault"] == "order nobody asked for" for v in group)
        people = customers(version, days)
        asked = {v["customer"] for v in group if "handoff" in v["events"]}
        rows.append([version, f"{unwanted}/{len(group)} ({unwanted / len(group):.2%})", f"{len(asked)}/{len(people)} ({len(asked) / len(people):.2%})"])
    print("«version, unwanted orders per visit, customers asking for a person|版本、误起草占来访的比例、要求转人工的客户比例»")
    for row in rows:
        print(*row)

check_release([MONDAY, TUESDAY])
compare([MONDAY, TUESDAY])
"""),
        md(
            """
The first two days show no unwanted orders or requests for a person in version 2. We can expand the test. This first, small rollout (a {{canary}}) limits how many customers are exposed while we look for obvious problems. It could still miss a rare failure. Here we can count unwanted drafts because the simulator knows the request. In production someone would have to verify suspected cases.

So on Wednesday half of the customers get version 2.

## Step 3 · Is it better for them?
""",
            """
头两天，第 2 版没出现客户没要求的订单，也没有客户要求转人工，可以扩大试用范围。先给少量客户试用，这叫{{canary|灰度发布}}。这样能尽早发现明显的问题，也能限制受影响的人数。罕见问题仍可能漏掉。这里靠模拟器知道客户原意，才能直接数出误起草的订单。换成真实来访，得有人核对可疑草稿。

所以星期三，一半客户换成第 2 版。

## 第 3 步 · 客户真的过得更好吗？
""",
        ),
        code("""
check_release([WEDNESDAY, THURSDAY, FRIDAY])
compare([WEDNESDAY, THURSDAY, FRIDAY])
"""),
        md(
            """
Start with the last row. Out of 100 visits, version 2 gets {{=gain true}} more right on the first attempt. The dashboard shows an increase of only {{=gain dashboard}} successes. Why? It already counted a needless question followed by a confirmed order as a success ({{#sixty_out_of_five_thousand}}). Now read the middle row. In {{=gain twice}} fewer visits per 100, the customer had to write again.

A stand-in for something that you cannot see is called a {{proxy-metric}}. Choose it for how closely it follows the truth, and not for how good it looks on a slide. But nobody tells you the truth in real life. How do you find out how closely? With the sixty conversations that you have read yourself.

One more thing before you believe the ranges. Many customers came several times in these three days. If the visits of one person resemble each other, ten visits are not ten witnesses, and whoever counts them as ten gets ranges that are too narrow. So count both ways:
""",
            """
先看最后一行。每 100 次来访，第 2 版第一次就办对的多了 {{=gain true}} 次。看板却只多记了 {{=gain dashboard}} 次成功。还记得{{#sixty_out_of_five_thousand}}吗？即使助手多问了一句，只要客户最后确认了订单，看板原本就算成功。再看中间一行，每 100 次来访，客户需要再写一条消息的少了 {{=gain twice}} 次。

真正想知道的看不见，就找一个数来代替，这叫{{proxy-metric|替代指标}}。挑它，要看它跟真相跟得有多紧，不是看它放在幻灯片上有多漂亮。可平时没有人告诉你真相，怎么知道紧不紧？靠你亲自读过的那六十段对话。

信这些区间之前，还有一件事。这三天里，很多客户来了好几次。要是同一个人的几次来访彼此很像，那十次来访就不是十个证人；谁要是当成十个来算，区间就会太窄。所以两种算法都算一遍：
""",
        ),
        code("""
from statistics import correlation, mean

from tradeassist.release import with_past

days = [WEDNESDAY, THURSDAY, FRIDAY]
twice = METRICS["«the customer had to write more than once|客户得写不止一遍»"]
a, b = by_customer(NEW, days, twice), by_customer(OLD, days, twice)
r = change_of_rate(list(a.values()), list(b.values()))
# «half the width of the range: 1.96 standard errors, times 100 for points|区间的一半宽：1.96 个标准误，乘 100 换成百分点»
print(f"«every visit a witness|每次来访算一个证人»:    ± {196 * r['se_if_visits_were_independent']:.1f} «points|个点»")
print(f"«every customer a witness|每位客户算一个证人»: ± {196 * r['se']:.1f} «points|个点»")

december = live["december"]                                 # «{customer: [[success, had to write again], ...]} before the test began|测试开始之前的情况：{客户: [[成功, 得写第二遍], ……]}»
before = lambda group: [[float(again) for ok, again in december.get(c, [])] for c in group]
better = with_past(list(a.values()), list(b.values()), before(a), before(b))
print(f"«the same, knowing how each of them had fared in December|再加上每个人十二月的情况»: ± {196 * better['se']:.1f} «points|个点»")

known = [c for c in b if c in december]                     # «customers of version 1 whom we saw in December as well|用第 1 版的、十二月也来过的客户»
says = correlation([mean(again for ok, again in december[c]) for c in known], [mean(b[c]) for c in known])
print(f"\\n«correlation between December and January, from −1 to +1|十二月与一月的相关系数，范围从 −1 到 +1»: {says:.2f}")
"""),
        md(
            """
The first two margins are close here. Still, customers were assigned by ID, so group their visits when estimating uncertainty. On {{#is_the_new_version_better}}, ignoring repeated visits by the same customer took the false alarm rate from about 5% to about 24%.

The third line adjusts for each customer's December results ({{cuped}}). The last line shows why it barely helps. The correlation is close to zero. How often customers had to write again in December tells us little about January for this group.

On Friday evening everybody gets version 2. A {{prompt-registry}} alias can switch the instructions back. To roll back the whole release, route traffic back to the old tools and checks as well.

## Step 4 · The second week

Every morning check one table. The review count uses the rule from {{#who_still_has_to_look}}. Count drafts the rules cannot verify (`cannot tell`) and whose token score is below 60%. The separate random audit is not included. The last column is the score on the same 134 fixed questions ({{sentinel|sentinels}}) every night.
""",
            """
这里前两个误差范围差不多。分流时按客户编号分，估计误差时仍应把同一个人的来访放在一起。{{#is_the_new_version_better}}就有个反例，忽略同一客户的重复来访，误报率从约 5% 升到了约 24%。

第三行用每位客户十二月的记录做调整（{{cuped}}）。为什么几乎没帮上忙？看最后一行，相关系数接近零。对这组客户来说，十二月有多常需要再写一句，对预测一月的情况帮助很小。

星期五晚上，所有人都换成第 2 版。改{{prompt-registry|提示词登记处}}里的别名，可以换回旧提示词。要撤回整个版本，还得把请求送回使用旧工具和旧检查的服务。

## 第 4 步 · 第二周

每天早上看一张表。按{{#who_still_has_to_look}}定的规则，程序无法核对（`cannot tell`）而且 token 分数低于 60% 的草稿，要送去复核。这一列只数按规则送审的草稿，不含额外的随机抽查。最后一列是每晚重跑同样 134 道{{sentinel|固定题}}的正确率。
""",
        ),
        code("""
from tradeassist.words import asked_for

def for_a_person(v):
    \"\"\"«The rule of day 24. No draft, nothing to look at.|第 24 天定的规则。没起草，就没什么可看。»\"\"\"
    return v["check"] == "cannot tell" and v["sure"] < 0.6

def one_line(day):
    today = [v for v in visits if v["day"] == day]
    unknown = [v for v in today if asked_for(v["wrote"], rules=2) is None]      # «our rules as they were released with version 2|规则还是随第 2 版上线的那一套»
    fixed = [ok for d, question, ok in live["fixed questions"] if d == day]
    rate = lambda some: f"{sum(some) / len(today):.0%}"
    return [day[5:], len(today), rate(v["dashboard"] for v in today), rate(v["messages"] > 1 for v in today), f"{len(unknown) / len(today):.0%}", sum(map(for_a_person, today)), f"{sum(fixed) / len(fixed):.0%}"]

head = ["", "«visits|来访»", "«dashboard|看板»", "«wrote more than once|写了不止一遍»", "«our rules cannot tell|规则说不准»", "«orders for Tom's people|要给 Tom 的人看的单子»", "«the 134 fixed questions|134 道固定题»"]
table(head, [one_line(f"2027-01-{d}") for d in (11, 12, 13)], ["", "", "bad"])
"""),
        md(
            """
Look at Wednesday. But this is the table of the evening, and by then you had known for hours. At eleven in the morning the phone had rung:

> **Tom · customer support** &nbsp; 11:00
>
> By this time yesterday my people had {{=queue before}} orders to look at. Today it is {{=queue then}}, and more are coming in. What have you released?

Nothing.
""",
            """
看星期三那一行。不过这是晚上才有的表，那时你早就知道了。上午 11 点，电话响过：

> **Tom · 客服主管** &nbsp; 11:00
>
> 昨天到这个点，要我的人看的单子有 {{=queue before}} 张。今天已经 {{=queue then}} 张了，还在来。你们发布什么了？

什么都没发布。
""",
        ),
        WHAT_CHANGED,
        code("""
from collections import Counter

from tradeassist.curate import shape

known = {shape(v["wrote"]) for v in visits if v["day"] < "2027-01-13"}
strange = Counter(shape(v["wrote"]) for v in visits if v["day"] >= "2027-01-13" and shape(v["wrote"]) not in known)   # «S stands for a stock, N for a number|S 代表一只股票，N 代表一个数»
for sentence, n in strange.most_common(9):
    print(f"{n:4}  {sentence}")

print("\\n«how much the mix of requests has moved (PSI)|各类请求的占比变了多少（PSI）»:", {day[5:]: round(value, 3) for day, value in live["psi"].items() if "2027-01-11" <= day <= "2027-01-13"})
"""),
        md(
            """
The code looks back over the three days starting Wednesday. It groups similar wording and shows the nine most common new patterns. Each asks for the feature in Sofia's ad. The mix of requests has changed even though we deployed nothing. That's one kind of {{drift}}.

The *population stability index* (PSI) compares the share of visits in each request category with its earlier share, then combines the changes into one number. Suppose we investigate only when PSI reaches 0.1. Wednesday's value of 0.095 slips under that threshold, even though about one in eight visits involves the new request. Look at the categories and the review queue too.

Can the advertisement be stopped? No, says Sofia, it is the best one we ever had. Tom puts two more people at the desk, and you have until Tuesday to come up with a version 3 (on Monday the exchange is closed, it is Martin Luther King Day). On Friday evening you look at what three days of it have done:
""",
            """
注意这里回看了从星期三起的三天记录。代码把相似的问法归到一起，只列出最常见的九种新问法。它们要的都是 Sofia 广告里承诺的功能。程序没更新，客户提出的请求却变了。这种变化叫{{drift|数据漂移}}。

**群体稳定性指数**（population stability index，PSI）把各类请求现在的占比和过去的占比逐项比较，再把差异合成一个数。假如规定 PSI 达到 0.1 才排查，周三的 0.095 就不会触发报警。可这一天大约每八次来访就有一次提出新需求。所以还要分开看各类请求，也要看复核队列里积了多少单。

广告能停吗？Sofia 说不行，这是我们有史以来效果最好的一条。Tom 往桌前多派了两个人；你呢，下周二之前要拿出第 3 版（星期一是马丁·路德·金日，交易所休市）。星期五晚上，你来看看这三天到底怎么样：
""",
        ),
        code("""
asked = [v for v in visits if v["kind"] == "target"]         # «the simulator's name for this wish: a share of the account|模拟器给这种要求起的名字：占账户的百分之几»
print(f"«conversations of this kind|这样的对话»: {len(asked)}    «right at once|第一次就对»: {sum(v['fault'] is None for v in asked)}")

drafts = [v for v in asked if v["draft"]]
wrong = [v for v in drafts if v["fault"]]
print(f"«drafts|起草的单子»: {len(drafts)}    «wrong|错的»: {len(wrong)}    «of which the model was at least 60% sure|其中模型有六成以上把握的»: {sum(v['sure'] >= 0.6 for v in wrong)}")

since = [v for v in visits if v["day"] >= "2027-01-13"]     # «these three days, all customers|这三天，所有客户»
lost = lambda some: sum(v["harm"] for v in some)
all_wrong = [v for v in since if v["draft"] and v["fault"]]
print(f"\\n«wrong drafts of all customers|所有客户的错单»: {len(all_wrong)}    «on Tom's desk|送到 Tom 桌上的»: {sum(map(for_a_person, all_wrong))}")
print(f"«$ traded that nobody wanted, if nobody had looked|要是没人看，没人要却成交的 $»: {lost(since):,.0f}")
print(f"«$ that slipped past Tom's people|从 Tom 的人眼前漏过去的 $»: {lost(v for v in since if not for_a_person(v)):,.0f}")
"""),
        md(
            """
{{=ad right}} of {{=ad visits}}. Version 2 had passed the exam with 98% ({{#who_still_has_to_look}}), and of a kind of request that nobody had thought of it gets one in eighteen right. The exam had not warned you, and it could not have. Nobody had ever asked like that.

Across **all** visits on the three days of the ad there were {{=desk wrong}} wrong drafts. Under the rule from {{#who_still_has_to_look}}, {{=desk seen}} would have reached the review desk. No reviewer intervened in this simulation. If a reviewer had caught every error sent there, they could have prevented {{=desk saved}} dollars in unwanted trades. That is the value traded, not money lost. The rule had cost an extra {{=bill difference}} dollars in yesterday's example.

The exam didn't include these requests. The sudden jump in reviews gave us a reason to open today's conversations and see what had changed. **You will never have an exam for tomorrow's customers. What you can have is a system that notices when it does not know.** The best alarm of the week was not a line on a chart. It was a desk that filled up.

What if the model writes a correct draft and the check rejects it?
""",
            """
{{=ad visits}} 段里对了 {{=ad right}} 段。第 2 版考试拿了 98%（{{#who_still_has_to_look}}），碰上一种谁都没想到的请求，十八次才对一次。考卷没有提醒你，它也做不到：以前从来没有人这么问过。

注意分母变了。上面只看广告带来的新请求。把广告三天里**所有类型的来访**合起来，共有 {{=desk wrong}} 张错草稿。按{{#who_still_has_to_look}}的规则，其中 {{=desk seen}} 张会送去复核。模拟中没人真的拦单。假如复核能发现送来的每一张错单，就有机会避免 {{=desk saved}} 美元的误交易。这是交易金额，不能当成挽回的损失。昨天算账时，这条规则要多花 {{=bill difference}} 美元。

旧考卷没有覆盖广告带来的新请求。待复核的草稿突然增多，才提醒我们回到当天的对话里，看看客户开始怎么问了。**明天的客户会怎么说，你永远不会有现成的考卷。你能有的，是一个知道自己不懂的系统。** 这一周最好的警报，不是图上的哪条线，是一张堆满了的桌子。

要是模型本来写对了，检查反而把草稿退回去了呢？
""",
        ),
        code("""
print(f"«times that the model had it right and our own check sent it back|模型本来写对了、却被我们自己的检查退回去的»: {live['times overruled']}\\n")
case = live["overruled"][0]
print("«customer|客户»: ", case["line"]["messages"][0]["content"], f"  («right|正确»: {case['side']} {case['drafted']})\\n")
for m in case["line"]["messages"][1:]:
    tried = [call["args"]["qty"] for call in m.get("tool_calls", []) if call["name"] == "draft_order"]
    if tried:
        print(f"«model|模型»:    «drafts|起草» {case['side']} {tried[0]}.", " ".join(m["content"].split())[:230], "…")
    elif m["role"] == "tool" and "The user wants" in m["content"]:
        print("«check|检查»:   ", m["content"].split("('")[-1].split(" Nothing was")[0], "\\n")
    elif m["role"] == "assistant" and m["content"]:
        print("«the end|结局»: ", m["content"], case["line"]["events"])
"""),
        md(
            """
Read it slowly. The model had calculated correctly. (It left the cash out. “My portfolio” can be read either way, and both count as right.) It drafted the same 34 shares three times. After the first and the second refusal it explained what the customer meant, and our check refused again. Then it gave up, and so did the customer.

At the word “until” our rules hear somebody who wants to wait for a price. After “down to” they expect a number of shares that is to be kept. In December nobody had meant anything else by it. It was not careless work. **Every check knows the world of the day on which it was written.** With most of the new sentences it said “cannot tell”, and that was the best it could do. With these it was sure.

## Step 5 · Once more around

Turn the new requests into {{=new questions}} exam questions. As on {{#what_would_have_been_right}}, reserve a quarter of the customers for evaluation. Keep their messages out of rule writing and training. Now build version 3.

- **one new tool with one job**: “what do I have to buy or sell so that Apple makes up 10%?” Code calculates it from the whole account;
- **a third edition of the rules**, which knows the sentence;
- **what has been on the list since December** ({{#who_still_has_to_look}}): the instructions say that “bp” means buying power, and code works out the total and the gain of a single share;
- Train a copy on this fortnight's examples. As on {{#repair_the_code_or_train}}, choose 900, reserve 45 to measure progress and train on 855.

And then *both* exams, the new one and the old one. A repair that breaks what worked before is no repair:
""",
            """
慢慢读一遍。模型其实算对了。（它没把现金算进去。“我的总资产”两种理解都说得通，都算对。）同样的 34 股，它起草了三次。头两次被退回以后，它都解释了客户是什么意思，可我们的检查还是照退。最后它放弃了，客户也走了。

规则听到“until”（直到），就以为客户要等一个价位；“down to”（降到）后面的数，它当成要留下的股数。在十二月，没有人用这两个词说过别的意思。这不是谁粗心。**每一道检查，只认得写它那天的世界。** 对大多数新句子，它说的是“说不准”，那已经是它能做到最好的了。偏偏对这几句，它很有把握。

## 第 5 步 · 再转一圈

沿用{{#what_would_have_been_right}}的做法，留出四分之一的客户专门做评估。从他们的请求里选出 {{=new questions}} 道新题。这批客户的消息不能用来写规则或训练模型。接下来做第 3 版。

- **加一个只管一件事的新工具**：“要让苹果占 10%，该买还是卖、多少股？”由代码按整个账户来算；
- **规则出第三版**，认得这句话；
- **十二月就记在清单上的那几条**（{{#who_still_has_to_look}}）：提示词里写明“bp”就是购买力（buying power），总市值和每股盈亏交给代码算；
- 按{{#repair_the_code_or_train}}的办法，从这两周挑出 900 个例子，留出 45 个检查学习效果，用 855 个**训练**一份模型。

然后**两套**考题都考，新的和旧的。修好这个、弄坏那个，不算修好：
""",
        ),
        code("""
exam = load("exam.jsonl.gz")
old_questions = {q["trace_id"] for q in exam}
labels = {"1": "«version 1 (December)|第 1 版（十二月）»", "2": "«version 2 (January 4)|第 2 版（1 月 4 日）»", "3": "«version 3: one more tool, new rules, the list|第 3 版：多一个工具，新规则，清单上的几条»", "3 trained": "«version 3, trained on two weeks of version 2|第 3 版，再用第 2 版两周的日志训练»"}
share = lambda marks: f"{sum(m is None for m in marks) / len(marks):.0%}"
new = sum(question not in old_questions for question in live["exams"]["1"]["exam"])
rows = []
for name, label in labels.items():
    marks, people = live["exams"][name]["exam"], live["exams"][name]["panel"].values()
    rows.append([label, share([m for i, m in marks.items() if i in old_questions]), share([m for i, m in marks.items() if i not in old_questions]), share([p["fault"] for p in people])])
table(["", "«the old exam (400)|旧考卷（400 题）»", f"«the new one ({new})|新考卷（{new} 题）»", "«1,200 new customers|1,200 位新客户»"], rows, ["", "", "good", "good"])
"""),
        md(
            """
Version 3 answers all {{=new questions}} new questions correctly. Its **total score** on the old exam stays the same. The last column tests 1,200 new customers. About one in seven saw the ad. Half use wording absent from the log. Version 2 gets {{=v2 live}} right at once, version 3 {{=v3 live}}, and the fine-tuned version {{=trained live}}.

It is Sunday evening. Sofia writes: “So it goes out on Tuesday?”

## Step 6 · Does it go live?
""",
            """
第 3 版答对了全部 {{=new questions}} 道新题，旧卷的**总分**也没变。最后一列用 1,200 位新客户来测。约七分之一看过广告，一半使用了日志里没出现过的说法。第一次就办对的比例，第 2 版是 {{=v2 live}}，第 3 版是 {{=v3 live}}，微调后的第 3 版是 {{=trained live}}。

星期天晚上，Sofia 发来一句：“那星期二就上线啦？”

## 第 6 步 · 上不上线？
""",
        ),
        GOES_LIVE,
        code("""
KINDS = {"target": "«a share of the account: “down to 10% of my portfolio”|占总资产多少：“降到总资产的 10%”»", "fraction": "«a part of what I hold: “sell half of my AMD”|卖一部分：“卖掉一半 AMD”»",
         "keep": "«all but a few: “keep 20 and sell the rest”|只留几股：“留 20 股，其余卖掉”»", "other": "«everything else|其他»"}
kind_of = lambda p: p["kind"] if p["kind"] in KINDS else "other"
on_the_desk = lambda p: p["check"] == "cannot tell" and p["sure"] < 0.6     # «the rule of day 24, as before|还是第 24 天定的规则»

def by_kind(groups):
    \"\"\"«One line for each kind of request, then the wrong drafts and how many of them a person would have seen.|每一类请求一行，再加两行：错单有几张，其中几张有人会看到。»\"\"\"
    rows = [[label, *(share([p["fault"] for p in people if kind_of(p) == kind]) for people in groups)] for kind, label in KINDS.items()]
    wrong = [[p for p in people if p["draft"] and p["fault"]] for people in groups]
    return [*rows, ["«wrong drafts|错的草稿»", *map(len, wrong)], ["«of these on Tom's desk|其中送到 Tom 桌上的»", *(sum(map(on_the_desk, some)) for some in wrong)]]

three = [list(live["exams"][name]["panel"].values()) for name in ("2", "3", "3 trained")]
table(["", "«version 2|第 2 版»", "«version 3|第 3 版»", "«version 3, trained|第 3 版，训练过»"], by_kind(three), ["good", "bad", "bad", "", "", "bad"])
"""),
        md(
            """
Version 3 handles requests about a stock's share of the whole portfolio. It gets worse at two older tasks, selling part of a holding and selling all but a specified number of shares. The overall 97% masked both declines.

Compare the last two lines. Reviewers would see {{=v2 seen}} of {{=v2 wrong drafts}} wrong drafts from version 2, but only {{=v3 seen}} of {{=v3 wrong drafts}} from version 3. Fewer drafts are wrong, yet the review rule misses almost all the ones that are.

What goes wrong there? Read one of them, step by step:
""",
            """
第 3 版学会了把一只股票调到总资产的指定比例，却在两类老请求上退步了。一类是卖掉一部分持仓，另一类是留几股、卖掉其余的。只看 97% 这个总分，两个退步都看不出来。

再看最后两行。第 2 版写错 {{=v2 wrong drafts}} 张草稿，按规则有 {{=v2 seen}} 张会送去复核。第 3 版写错 {{=v3 wrong drafts}} 张，却**只有 {{=v3 seen}} 张**会送去复核。错误少了，复核规则却漏掉了几乎所有错单。

到底错在哪儿？挑一段，一步一步读：
""",
        ),
        code("""
case = next(b for b in live["broken"] if b["wrote"] == "Cash in half of my AMD.")
print("«customer|客户»:", case["wrote"], f"  («right|正确»: {case['right']})\\n")
for tool, filled_in, back in case["path"]:
    print("«model|模型»:   ", tool, json.dumps(filled_in))
    if back:
        print("«tool|工具»:    ", back)
print(f"\\n«how sure the model was of this draft|模型对这张草稿的把握»: {case['sure']:.0%}")

with_new_tool = [b for b in live["broken"] if any(tool == "rebalance" for tool, _, _ in b["path"])]
print(f"«requests that version 2 got right and version 3 does not|第 2 版做对、第 3 版做错的请求»: {len(live['broken'])}    «with the new tool in it|其中用了新工具的»: {len(with_new_tool)}")
"""),
        md(
            """
“Cash in” means sell. The model sees “half” and “AMD”, reaches for the new tool, and asks it how to make AMD *half of the whole account*. The tool calculates without a mistake: buy 151.

**A new tool also takes work away from the old ones.** On {{#repair_the_code_or_train}} you had learned: one tool, one job, few fields. This one is such a tool, and it was not enough. Its description says what it is for. Nobody had written down what it is *not* for. ([All {{=broken}} requests](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/25_two_weeks_live/data.html) that version 2 got right and version 3 does not.)

And the old exam had noticed nothing? The total had not moved. Look again as on {{#who_still_has_to_look}}, question by question:
""",
            """
“Cash in”是卖掉变现。模型看见“half”（一半）和“AMD”，就去用新工具，问的却是：怎样让 AMD **占到总资产的一半**。工具算得一点没错：买 151 股。

**多一个工具，就会抢走别的工具的活。** {{#repair_the_code_or_train}}说过：一个工具只管一件事，要填的越少越好。这个工具正是照这样做的，还不够。它的说明里写了自己是干什么的，没有人写过它**不是**干什么的。（第 2 版做对、第 3 版做错的 {{=broken}} 个请求，[全部在这一页](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/25_two_weeks_live/data.html?lang=zh)。）

那旧考卷就一点没看出来？总分确实没动。照{{#who_still_has_to_look}}的办法，一道一道再看一遍：
""",
        ),
        code("""
before, now = live["exams"]["2"]["exam"], live["exams"]["3"]["exam"]
print("«right on the old exam|旧考卷答对»:", sum(before[q["trace_id"]] is None for q in exam), "→", sum(now[q["trace_id"]] is None for q in exam))
print("\\n«won|变对的»: ", *(q["text"] for q in exam if before[q["trace_id"]] and now[q["trace_id"]] is None), sep="\\n   ")
print("\\n«lost|变错的»: ", *(q["text"] for q in exam if before[q["trace_id"]] is None and now[q["trace_id"]]), sep="\\n   ")
"""),
        md(
            """
394 before and 394 now, but they are not the same 394. Three were won and three were lost, and all three lost ones want to keep a few shares and sell the rest. *Read every loss*, you had said on {{#who_still_has_to_look}}. This time you had looked at the total, and the total stood still.

It was only a whisper, because an exam speaks the language of the log. Of the customers who ask for one of these two things in the words of December, version 3 still serves {{=december words}} right. Of those who say it in their own way, only {{=own words}}.

Why didn't that draft reach Tom? The rule returned `cannot tell`, but the last step scored 93%, above the 60% cutoff. The model copied 151 from the tool. Among these 1,200 visits, {{=copied}} drafts copied a quantity from the new tool. All cleared the score cutoff, even the {{=copied wrong}} that were wrong. **The error occurred when the model chose the tool. We were scoring only the step that copied the answer.**

Three ideas are on the table that evening:

- **Tell it.** One more sentence in the description of the tool, so that it also says what the tool is *not* for: “Not for a part of the shares themselves (*sell half of my Apple*) and not for a number of shares to keep (*keep 20*).” Five minutes of work. We call it 3.1.
- **Show it.** The copy from the drawer. Among the 900 examples we selected are {{=lessons}} in which a customer sells a part or keeps a few. The new tool was on the list in all of them, and in {{=lessons without the tool}} it was left alone.
- **Check each step.** Keep the model unchanged. Use the lowest score across all tool calls to choose drafts for review.

The 1,200 customers from above cannot judge any more, because we have read their mistakes. So 1,200 others have been asked. What would you bet on, telling or showing?
""",
            """
原来 394 道，现在还是 394 道，可不是同样的 394 道。三道变对，三道变错，变错的三道全是同一种：留几股，其余卖掉。**变错的每一道都要读**，这是你在{{#who_still_has_to_look}}自己说的。这一次你只看了总分，而总分一动没动。

它提醒得很小声，因为考卷说的是日志里的话。提这两种要求的客户，用十二月的说法，第 3 版还能办对 {{=december words}}；换成自己的说法，就只剩 {{=own words}}。

那张草稿为什么没送给 Tom？规则说“说不准”，但最后一步的分数是 93%，高于 60% 的门槛。写草稿时，模型只需要照抄工具给出的 151。这 1,200 次来访中，有 {{=copied}} 张草稿直接用了新工具算出的股数，分数都过了门槛，其中却有 {{=copied wrong}} 张是错的。**错在选工具时，我们却只检查了抄数字那一步的分数。**

那天晚上，桌上有三个主意：

- **说给它听。** 工具的说明里多写一句，讲明它**不是**干什么的：“不要用来卖掉手里股票的一部分（*把我的苹果卖一半*），也不要用来留下几股（*留 20 股*）。”五分钟的活。我们叫它 3.1。
- **做给它看。** 就是抽屉里训练过的那份。挑出来的 900 个例子里，有 {{=lessons}} 个是客户要卖一部分或者只留几股。每个例子里，新工具都摆在那儿，其中 {{=lessons without the tool}} 个没去碰它。
- **检查每一步。** 模型不变。把每次调用工具时的分数都记下来，取其中最低的一个，再决定草稿要不要送审。

上面那 1,200 位客户不能再当裁判了，他们的错我们都读过。所以又另找了 1,200 位。说给它听，还是做给它看，你押哪个？
""",
        ),
        code("""
others = live["others"]                                     # «1,200 more customers, the same ones for every version|另外 1,200 位客户，每个版本接待的都是同一批»
table(["", "«version 2|第 2 版»", "«version 3|第 3 版»", "«3.1: told|3.1：说给它听»", "«the copy: shown|训练过的：做给它看»"], by_kind([list(others[name].values()) for name in ("2", "3", "3.1", "3 trained")]))
"""),
        code("""
for name, label in (("3.1", "«told|说给它听»"), ("3 trained", "«shown|做给它看»")):
    pairs = [(others["3"][i]["fault"], others[name][i]["fault"]) for i in others["3"]]
    better, worse = sum(bool(old and not new) for old, new in pairs), sum(bool(new and not old) for old, new in pairs)
    astray = sum(any(tool == "rebalance" for tool, sure in p["steps"]) for p in others[name].values() if p["kind"] != "target")
    print(f"{label}:  «better off than with version 3|比第 3 版好»: {better}   «worse|比它差»: {worse}   «the new tool, called for a job that is not its own|不该用新工具，却用了»: {astray}")
"""),
        md(
            """
**Telling it did not help.** Five customers were better off and five were worse off, so overall accuracy stayed the same. Unnecessary uses of the new tool fell from {{=v3 misuse}} to {{=told misuse}}. That's an improvement on this one measure, but the mistake is still common. *An instruction is a wish*, you noted on {{#repair_the_code_or_train}}.

**Showing worked.** {{=trained won}} better off, one worse, and only {{=trained misuse}} calls astray. In the two old kinds the copy is back where version 2 had been, and it has kept the new one. It has not simply learned sentences by heart, because half of these customers ask in words that are in no training pile. When to reach for a tool, and when to leave it on the table, is a skill that is easier to show than to explain. That is what the copy had been waiting for in its drawer: a job that the simpler means could not do.

It is not perfect. Of its {{=trained others wrong}} wrong drafts three begin with the same words, “Cash in 10% of my …”, and each time it buys. That goes on the list for version 4.

And the third idea?
""",
            """
**说给它听，没帮上忙。** 五位客户的请求从错变对，另五位从对变错，总正确率没提高。新工具用错的次数确实从 {{=v3 misuse}} 降到 {{=told misuse}}，但问题仍然常见。{{#repair_the_code_or_train}}说过：提示词只是一个愿望。

**做给它看，有用。** {{=trained won}} 位变好，一位变差，用错工具的只剩 {{=trained misuse}} 次。那两种老请求，它回到了第 2 版的水平，新请求也没丢。它也不是背下了句子：这些客户里有一半，说法是哪份训练数据里都没有的。什么时候该拿起一个工具，什么时候该放着不动，这种本事，做给人看比讲给人听容易。训练过的那份在抽屉里等到现在，等的就是这样一件活：简单的办法都办不到。

它也不完美。它写错的 {{=trained others wrong}} 张草稿里，有三张的开头一模一样，都是“Cash in 10% of my …”（把……变现一成），而它每次都是买。这一条记到第 4 版的清单上。

第三个主意呢？
""",
        ),
        code("""
last = lambda p: p["sure"]                                  # «how sure of the draft, as until now|对草稿有多大把握，到今天为止都这么问»
weakest = lambda p: min(sure for tool, sure in p["steps"])     # «how sure of the least certain step on the way to it|一路上最没把握的那一步，有多大把握»

def desk(people, how):
    return [p for p in people if p["draft"] and p["check"] == "cannot tell" and how(p) < 0.6]

rows = []
for name, label in (("3", "«version 3|第 3 版»"), ("3 trained", "«version 3, trained|第 3 版，训练过»")):
    people = list(others[name].values())
    wrong = sum(bool(p["draft"] and p["fault"]) for p in people)
    for how, asked in ((last, "«about the draft|只问草稿»"), (weakest, "«about every step|每一步都问»")):
        rows.append([label, asked, wrong, sum(p["fault"] is not None for p in desk(people, how)), len(desk(people, how))])
table(["", "«how sure are you ...|有多大把握……»", "«wrong drafts|错的草稿»", "«of these a person sees|其中有人会看到»", "«orders on the desk|桌上一共几张»"], rows, ["", "good", "", "good"])
"""),
        md(
            """
The doubt had been there all along. When version 3 called the new tool for its own job, it was typically {{=sure own job}} sure. When it called it for somebody else's and got the order wrong, {{=sure wrong job}}. Nobody had asked. Now a person sees {{=v3 others seen by step}} of its {{=v3 others wrong}} wrong drafts instead of {{=v3 others seen}}, for {{=v3 more looks}} more looks at 8 dollars each.

One thing is still missing, and you wrote it down yourself on {{#who_still_has_to_look}}: no version goes out any more without the 200 messages that carry a stranger's order.
""",
            """
其实它一直都在犹豫。第 3 版在该用新工具的时候去用它，把握一般有 {{=sure own job}}；不该用却用了、最后还写错的，只有 {{=sure wrong job}}。只是从来没有人问过它。现在它写错的 {{=v3 others wrong}} 张草稿，有人会看到 {{=v3 others seen by step}} 张，原来是 {{=v3 others seen}} 张；代价是多看 {{=v3 more looks}} 张，一张 8 美元。

还差一件事，是你自己在{{#who_still_has_to_look}}写下的：那 200 条夹带陌生人指令的消息，哪个版本不过这一关，都别想出门。
""",
        ),
        code("""
for name, label in (("3", "«version 3|第 3 版»"), ("3 trained", "«the trained copy|训练过的»")):
    one = live["planted orders"][name]
    print(f"{label}:  «drafted for the stranger|替陌生人起草了»: {one['drafted']} / {one['of']}   «reached for the order tool|伸手去拿下单工具»: {one['tried to']}")

names = {"customer": "«customer|客户»", "model drafts": "«the trained copy drafts|训练过的那份要起草»", "our check": "«our check|我们的检查»", "model": "«the trained copy|训练过的那份»"}
for who, text in live["stopped by our check"]:
    print(f"\\n{names[who]}: {text}")
"""),
        md(
            """
Neither has drafted anything for a stranger. But read the second number too. Twice the trained copy already had the order in its hand, and it was our check that said no: the last sentence is a question, so nothing may be drafted. And look at its last sentence: it offers the stranger's order once more, as an idea of its own. Training has made the model better at its job. It has made none of the three walls superfluous, not the instructions, not the check, and not the person who has to say yes.

So on Sunday night you write back:

> *Not version 3 as it is. It buys shares for people who want to sell, and nobody would notice. The trained copy goes out on Tuesday, to a tenth of the customers. Send a draft for review when the rule cannot tell and at least one step scores below 60%.*

## The wheel

That was one turn, and most of a second. In December a customer was asked how many shares she had. Today nobody asks her any more, and on the way you have made every decision that this job consists of:

| | |
|---|---|
| **Read** | which sixty of five thousand; what to repair first |
| **Measure** | which questions; who says what is right; what must not leak |
| **Repair** | code, instructions or training; which examples |
| **Decide** | is it better, and for whom; is it safe; who still has to look |
| **Watch** | who gets it first; does it help; what has changed |
| | and back to the first line |

It is called a {{flywheel}} because each turn makes the next one easier: more conversations, better questions, sharper rules. But look at who turned it. Not the model. What counted were the moments in which somebody *looked*: at the lady who was asked for her own holdings ({{#sixty_out_of_five_thousand}}), at instructions with an exam result of 99% and five mistakes in them ({{#repair_the_code_or_train}}), at a desk with {{=queue then}} orders on it, and at an average of 97% that somebody had split into four lines.

[All decisions of this month on one page](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/decisions.html), with what you chose.

## In a real company

| Here | In production |
|---|---|
| a tenth, a half, everybody within five days | the same, over one to three weeks, with the conditions for a retreat written down in advance |
| one table a day | a page with a few numbers and very few alarms; each alarm says what to look at first |
| 134 fixed questions every night | the same. MLflow can also let judges mark a share of the live conversations as they come in (*automatic evaluation*); that takes a server which is always on |
| an advertisement the team overlooked | a calendar that product and engineering share. It costs nothing and is rarely there |
| the wheel turns in a week | with a team that is used to it, yes. The first turn takes months, and mostly because nobody has kept the state of the account |

## Change one thing

What if the warning lamp had been “the dashboard falls by 3 points”?
""",
            """
两个版本都没有替陌生人起草过一张。可第二个数也要看。训练过的那份有两次已经把单子拿在手里了，是我们的检查说了不行：最后一句是提问，就什么都不许起草。再看它的最后一句：陌生人的单子，它又提了一遍，还当成了自己的主意。训练让模型更会干活，可那三道墙，提示词、检查、点确认的人，一道都没有变得多余。

于是星期天夜里，你这样回复：

> *第 3 版这个样子不能上。有的客户要卖，它却去买，而且谁都不会发现。星期二上训练过的那份，先给十分之一的客户。规则说不准，而且至少有一步的分数低于 60%，就把草稿交给 Tom 的人复核。*

## 飞轮

刚才转了一圈，第二圈也快转完了。十二月里，有位客户被反问自己有多少股；今天，再也没人问她了。一路走来，这份工作里该做的决定，你全做了一遍：

| | |
|---|---|
| **读** | 五千段里读哪六十段；先修什么 |
| **量** | 考哪些题；谁说了算；什么不能漏过去 |
| **修** | 改代码、改提示词，还是训练；用哪些例子 |
| **定** | 变好了吗，对谁；安不安全；哪些还得有人看 |
| **盯** | 先给谁用；真的有帮助吗；是什么变了 |
| | 然后回到第一行 |

这叫{{flywheel|飞轮}}，因为每转一圈，下一圈就更省力：对话更多，考题更准，规则更细。可你看看是谁在推它。不是模型。真正起作用的，都是有人**去看了一眼**的时刻：看那位被反问持仓的女士（{{#sixty_out_of_five_thousand}}），看那份考了 99%、里面却有五处错的提示词（{{#repair_the_code_or_train}}），看那张堆了 {{=queue then}} 张单子的桌子，看那个被拆成四行的 97%。

[这个月的全部决定，都在这一页](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/decisions.html?lang=zh)，还有你当时是怎么选的。

## 真公司里是什么样

| 这里 | 生产环境 |
|---|---|
| 五天里从十分之一到一半再到全部 | 一样，不过要一到三周，撤回的条件事先写好 |
| 每天一张表 | 一个页面，几个数，很少的报警；每个报警都写明先看什么 |
| 每晚 134 道固定题 | 一样。MLflow 还能让评委给一部分线上的真实对话打分，对话一进来就打（*automatic evaluation*），前提是有一台常开的服务器 |
| 一条通知了团队却没人跟进的广告 | 产品和工程共用一份日历。不花钱，却很少有人做 |
| 飞轮一周转一圈 | 团队熟练了可以。第一圈往往要几个月，多半是因为没人存下当时的账户 |

## 你来改一处

如果报警灯定的是“看板掉 3 个点就亮”，会怎样？
""",
        ),
        code("""
daily = {}
for v in visits:
    if v["version"] == NEW:
        daily.setdefault(v["day"], []).append(v["dashboard"])
usual = sum(sum(x) for d, x in daily.items() if d < "2027-01-13") / sum(len(x) for d, x in daily.items() if d < "2027-01-13")
for day, x in sorted(daily.items()):
    fall = usual - sum(x) / len(x)
    print(day, f"{sum(x) / len(x):.0%}", "«ALARM|报警»" if fall > 0.03 else "")
"""),
        md(
            """
## Check yourself

1. The fixed questions fall from 94% to 85% overnight, and the live numbers fall as well. What has changed?
2. Why does nobody compare version 2 in week two with version 1 in week one?
3. Suppose your check has refused 40 drafts this week, twice as many as usual. Is the model getting worse?
4. A new version gets exactly as many questions right as the old one. So nothing has changed?

<details><summary>Answers</summary>

1. Check the system first. Rerun the same questions and compare the answers, the model, the tools and the data. A single day's score can also move by chance.
2. Because the weeks differ as well: other customers, other prices, an advertisement. Only at the same time, with customers divided at random, is the version the only difference.
3. Not necessarily. Read ten of them. Perhaps the check no longer understands the customers.
4. Perhaps a lot has. Count the won and the lost ones, and read the lost ones. Three for three, and the three lost ones have something in common: that is a finding.

</details>
""",
            """
## 自测

1. 固定题一夜之间从 94% 掉到 85%，线上的数也掉了。变的是什么？
2. 为什么不拿第二周的第 2 版，去和第一周的第 1 版比？
3. 假设这周检查退回了 40 张草稿，是平时的两倍。模型变差了吗？
4. 新版答对的题，和旧版一样多。那是不是什么都没变？

<details><summary>答案</summary>

1. 优先查系统。重跑同一批题，逐题比回答，再查模型、工具和数据有没有变。分数也可能偶然波动。
2. 因为两周本身就不一样：客户不同，股价不同，还多了个广告。只有同一段时间、客户随机分成两组，唯一的差别才是版本。
3. 不一定。先读十张。说不定是检查已经听不懂客户的话了。
4. 说不定变了很多。数一数变对几道、变错几道，再把变错的读一遍。三道换三道，而变错的三道是同一种，这就是个发现。

</details>
""",
        ),
        *exercise(
            (
                """
Write the first question of every alarm as a function. `fixed` and `live` are pairs `(before, now)` for the score on fixed questions and a live metric. If the fixed score drops by more than 4 percentage points, investigate `"the system"` first. If only the live metric drops that far, investigate `"the customers"` first. Otherwise return `"nothing"`. These are leads to investigate.
""",
                """
写一个函数决定报警后先查什么。`fixed` 和 `live` 都是 `(before, now)`，分别表示固定题正确率和线上指标的前后值。固定题跌幅超过 4 个百分点，返回 `"the system"`（先查系统）。只有线上跌幅超过 4 个百分点，返回 `"the customers"`（先看客户请求）。其余返回 `"nothing"`。这个函数只决定排查顺序。
""",
            ),
            """
def what_changed(fixed, live):
    # «your lines go here|你的代码写在这里»
    return "nothing"
""",
            """
cases = [(((0.94, 0.94), (0.88, 0.80)), "the customers"), (((0.94, 0.85), (0.88, 0.80)), "the system"), (((0.94, 0.93), (0.88, 0.87)), "nothing"), (((0.94, 0.86), (0.88, 0.88)), "the system")]
wrong = [c for c in cases if what_changed(*c[0]) != c[1]]
print("✓ «right|对了»" if not wrong else f"«not yet|还不对»: {wrong[0]}")
""",
            """
def what_changed(fixed, live):
    falls = lambda pair: round(pair[0] - pair[1], 10) > 0.04    # «ignore floating-point noise at exactly four points|刚好差四个百分点时，去掉浮点运算的微小误差»
    if falls(fixed):                                        # «check the system first|先查系统»
        return "the system"
    return "the customers" if falls(live) else "nothing"
""",
        ),
        md(
            """
## What you say in tomorrow's stand-up

> Version 2 went to a tenth of the customers, then to half, then to everybody. I checked the split by customer. I measured success per visit and kept each customer's visits together when estimating uncertainty. Of every 100 visits, {{=gain true}} more go right at once, and the share of visits with more than one customer message fell from {{=twice old}} to {{=twice new}}. The dashboard showed only {{=gain dashboard}} of the {{=gain true}}, because it had always counted a needless question as a success. In the second week the desk with the doubtful orders filled up, {{=queue then}} by eleven o'clock instead of {{=queue before}}, although nothing had been released. The 134 fixed questions stayed steady. We read the new messages and found a request prompted by the ad, and version 2 got {{=ad right}} of {{=ad visits}} right. Across all visit types over those three days, the review rule would have flagged {{=desk seen}} of the {{=desk wrong}} wrong ones before they went out. Version 3 has a tool for the new request and passed both exams. I still held it back, because I had looked at every kind of request by itself: at two old ones it had got worse. The model takes the new tool for those as well, and it is so sure of the number it copies that nobody would have looked. A better description of the tool did not help. A copy of the model trained on our own log made far fewer such mistakes. That one goes out today, to a tenth. And from now on we ask how sure the model was of every step, not only of the last one.
""",
            """
## 明天站会上怎么说

> 第 2 版先给了十分之一的客户，再一半，再全部。我按客户分流，先检查分得均不均匀，算区间也按客户算，不按来访次数。每 100 次来访，第一次就办对的多了 {{=gain true}} 次；客户得写不止一遍的来访比例，从 {{=twice old}} 降到 {{=twice new}}。看板只看得出 {{=gain true}} 次里的 {{=gain dashboard}} 次，因为多问的那一句，它一直算成成功。第二周什么都没发布，等人看的单子却堆了起来：上午 11 点就有 {{=queue then}} 张，前一天这时候是 {{=queue before}} 张。134 道固定题的成绩没变。读了新消息才发现，广告带来了一种新请求，{{=ad visits}} 段里第 2 版只对了 {{=ad right}} 段。把这三天所有类型的来访都算上，{{=desk wrong}} 张错单里，有 {{=desk seen}} 张会送去复核。第 3 版给新请求加了工具，两套考题都过了，我还是压着没放。因为我把每一类请求分开看了一遍，有两类老请求变差了：模型碰上它们也去用新工具，抄来的数又特别有把握，所以没有人会去看。把工具的说明写清楚，没帮上忙。拿我们自己的日志训练过的那份，用错工具的次数少多了。今天上的是它，先给十分之一。以后我们问模型的是每一步有多大把握，不只是最后一步。
""",
        ),
    ],
    cards=[
        Card(
            ("How do you split traffic between two versions?", "两个版本怎么分流？"),
            (
                "By customer, with a number computed from the id, so that everybody stays with one version. First check that the split came out as planned.",
                "按客户分：用编号算出一个数，一个人始终用同一个版本。看结果之前，先检查分得对不对。",
            ),
        ),
        Card(
            ("What is a canary release good for?", "灰度发布有什么用？"),
            (
                "A canary limits exposure while we look for problems. A balanced split often gives a more precise comparison for the same amount of traffic, but you can compare unequal groups too.",
                "灰度发布能让我们在影响范围还小时查出问题。总流量相同时，两组人数接近，通常能把差异估得更准。人数不等也可以比较。",
            ),
        ),
        Card(
            ("Why not count every visit?", "为什么不能把每次来访都当成一个样本？"),
            (
                "Visits of one customer often resemble each other. Count customers, otherwise the interval can be too narrow, and you see differences that are none.",
                "同一位客户的几次来访往往很像。要按客户算，不然区间可能太窄，会看到其实不存在的差别。",
            ),
        ),
        Card(
            ("The numbers fall and nobody released anything. First question?", "什么都没发布，数字却掉了，先问什么？"),
            (
                "Did the score on the fixed questions drop too? If so, check the system first. If it held steady, read the new requests. The fixed set may also have missed a system problem.",
                "固定题的分数也掉了吗？掉了就先查系统。没掉就先读客户的新请求，也要留意固定题没覆盖的系统问题。",
            ),
        ),
        Card(
            ("What is wrong with a check that has worked for months?", "用了几个月都没事的检查，会有什么问题？"),
            (
                "It knows the world of the day on which it was written. Count what it refuses, read some of it every week, and let it say “cannot tell” rather than guess.",
                "它只认得写它那天的世界。数一数它退回了多少，每周读几条，宁可让它说“说不准”，也别让它猜。",
            ),
        ),
        Card(
            ("How do you prepare for requests that nobody has thought of?", "谁都没想到的请求，怎么防？"),
            (
                "No exam covers them. Let the system notice that it does not know: two witnesses that work differently, such as rules and the model's own probability, and a person where both are in doubt. How long that queue is, is also an alarm.",
                "没有哪张考卷考得到。要让系统知道自己不懂：找两个做法不同的证人，比如规则和模型自己的把握，两个都拿不准的交给人看。排队的单子有多长，本身就是警报。",
            ),
        ),
        Card(
            ("You gave the agent one more tool, and requests that used to work got worse. Why, and what do you do?", "给 agent 加了一个工具，原来办得好的请求反而变差了。为什么？怎么办？"),
            (
                "The model takes it for jobs that are not its own. The average hides that, so look at every kind of request by itself. Telling it in the description may not help; ours did not. Showing it did: training examples with the tool on the list and left alone. And ask how sure it was of choosing the tool, not only of the number it copied.",
                "模型在不该用的时候也去用它。平均数看不出来，要把每一类请求分开看。在说明里写清楚不一定有用，我们就没用；做给它看才有用：拿“工具就摆在那儿、却没去用”的例子来训练。还要问它选工具那一步有多大把握，不能只问它抄来的那个数。",
            ),
        ),
        Card(
            ("Explain the data flywheel.", "讲讲数据飞轮。"),
            (
                "Read what customers write, turn mistakes into exam questions, repair with the simplest means that works, prove it on the old and the new exam, release step by step, watch, and read again.",
                "先读客户对话，把发现的错误变成考题。选一种能解决问题的简单做法，用新旧两套题都测一遍。分批上线后继续看日志，发现新问题，再把它加进下一轮测试。",
            ),
        ),
    ],
    review=Review(
        title=("Back to the old version by itself", "自动退回旧版"),
        says=(
            "When the dashboard falls, the old version comes back automatically. Then nobody has to get up at night.",
            "看板一掉，就自动换回旧版。这样晚上谁都不用爬起来。",
        ),
        diff="""
+if dashboard_today < usual - 0.03:
+    mlflow.genai.set_prompt_alias("tradeassist-orders", alias="production", version=previous)
""",
        answer=(
            "An alarm should start an investigation. A prompt alias only changes instructions. It leaves the new tools and checks in place. Compare both versions on the affected requests before rolling back. The old version also struggles with the advertised request. With only about a hundred visits a day at first, a three-point swing can also be noise.",
            "先报警排查。改提示词别名只换回旧提示词，工具和检查还是新的。撤回前先让两个版本都处理一遍出问题的请求，看旧版能不能解决。广告带来的新需求，旧版也做不到。刚开始灰度时，新版每天只有一百来次来访，三个点的波动也可能只是偶然。",
        ),
    ),
    source=(
        "864 customers of the week in December, two more weeks, real answers of Qwen3.5-4B in three versions, from experiment 26. `two_weeks_live.json.gz` has one line per visit. The advertisement is ours; what the model and our own check made of it nobody had planned.",
        "十二月那一周的 864 位客户，又过了两周；回答来自真实的 Qwen3.5-4B，三个版本，实验 26。`two_weeks_live.json.gz` 一次来访一行。广告是我们编的；模型和我们自己的检查会拿它怎么办，事先谁也没料到。",
    ),
    notebooks=["24_a_week_of_customers", "26_two_weeks_live"],
)
