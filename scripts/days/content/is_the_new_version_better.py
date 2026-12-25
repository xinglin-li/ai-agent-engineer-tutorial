"""An experiment on customers, four ways to fool yourself, and a queue."""

from kit import Card, Day, Message, Review, code, exercise, md

DAY = Day(
    slug="is_the_new_version_better",
    title=("Is the new version really better? Testing on live customers", "新版真的更好吗？在真实客户身上做实验"),
    goal=(
        "Run an experiment whose true result you know, and see which ways of reading it find effects that are not there.",
        "做一个真实结果已知的实验，看看哪些读法会“发现”根本不存在的效果。",
    ),
    topics="A/B tests · CUPED · canary · fair queues",
    asked=("How do you test a new version on real customers?", "新版本怎么在真实客户身上做实验？"),
    minutes=55,
    real=("The customers are simulated, on purpose: only then do you know the true answer and can check the method", "客户是模拟的，这是故意的：只有这样才知道真正的答案，才能检查方法对不对"),
    words=["ab-test", "standard-error", "confidence-interval", "false-alarm", "srm", "cuped", "shadow", "canary", "percentile", "fair-queue"],
    inbox=[
        Message(
            "sofia",
            "9:00",
            ("The experiment has run for two weeks: **15,830 conversations**! That is a lot. So, is the new version better?", "实验跑满两周了：**15,830 次对话**！够多了吧。新版到底有没有更好？"),
        ),
        Message("mei", "9:06", ("How many *customers* are that? And please check first whether the coin was fair.", "那是多少位**客户**？另外，请先查一下硬币公不公平。")),
    ],
    cells=[
        md(
            """
## The situation

A new version has passed every test in the laboratory. Real customers behave differently, so it is tried on them: half get the new version, half keep the old one, chosen at random. That is an {{ab-test}}. After two weeks you compare.

It sounds simple. The trouble is that experiments *always* show a difference, because chance does. Today's traffic is invented, with a known truth. So we can ask a question that is impossible in real life: **how often does our method see an effect when there is none?**

## Step 1 · The data

2,000 customers, two weeks.
""",
            """
## 场景

新版本在实验室里什么考试都过了。可真实的客户不一样，所以拿到他们身上试：随机挑一半人用新版，另一半照旧。这叫 {{ab-test}}。两周以后来比。

听着简单。麻烦在于，实验**永远**会显示出差别，因为碰巧也会有差别。今天用的是编出来的流量，真相已知，所以可以问一个现实里没法问的问题：**根本没有效果的时候，我们的方法有多少次会“看到”效果？**

## 第 1 步 · 数据

2,000 位客户，两个星期。
""",
        ),
        code("""
import math

import numpy as np

from tradeassist.notebook import table

def two_weeks(rng, effect=0.0, people=2000):
    \"\"\"«An invented experiment. Each customer succeeds at a rate of their own; most come a few times, some very often.|一次编出来的实验。每位客户有自己的成功率；多数人来几次，少数人来得很勤。»\"\"\"
    skill = rng.beta(6, 3, people)                          # «one success rate per customer, mostly between 0.4 and 0.9|每人一个成功率，多数在 0.4 到 0.9 之间»
    sessions = 1 + rng.negative_binomial(0.6, 0.08, people)
    before = rng.binomial(20, skill) / 20                   # «success rate in the month before the experiment|实验前一个月的成功率»
    new = rng.random(people) < 0.5                          # «a coin for each customer: True means the new version|每位客户抛一次硬币：True 就用新版»
    good = rng.binomial(sessions, np.clip(skill + effect * new, 0, 1))
    return new, sessions, good, before                      # «four arrays with 2,000 entries each|四个数组，每个 2,000 项»

new, sessions, good, before = two_weeks(np.random.default_rng(1))
busiest_tenth = np.sort(sessions)[-200:].sum() / sessions.sum()
print(f"{sessions.sum():,} «sessions; the busiest tenth of the customers made|次会话；最活跃的一成客户占了» {busiest_tenth:.0%}")

# «numbers of the customers, the busiest first; “stable”: equally busy ones stay in the order they had|客户的编号，来得最勤的在前；“stable” 是说一样勤的保持原来的先后»
order = np.argsort(-sessions, kind="stable")
rows = []
for i in [*order[:3], *order[1000:1003]]:
    rows.append([f"u-{i:04}", "«new|新版»" if new[i] else "«old|旧版»", int(sessions[i]), int(good[i])])
table(["«customer|客户»", "«version|版本»", "«sessions|会话»", "«successful|成功»"], rows, ["look"] * 3 + [""] * 3)
"""),
        md(
            """
Note the yellow customers. A few people come fifty times or more, most come a few times.

## Step 2 · The most common mistake

In the log, each *session* is one line. So it is natural to count lines: “15,830 observations!” But fifty sessions of the same person are not fifty independent opinions. Here both ways of calculating, on an experiment in which **nothing was changed**:
""",
            """
注意黄色的几位。有少数人来了五十次以上，多数人只来几次。

## 第 2 步 · 最常犯的错

日志里，一行是一次**会话**。很自然就会去数行数：“我们有 15,830 个样本！”可同一个人的五十次会话，不是五十个独立的意见。下面两种算法都算一遍，用的是一个**什么都没改**的实验：
""",
        ),
        code("""
def by_session(new, n, good):
    \"\"\"«Wrong: treats every session as if it came from somebody else.|错的：把每次会话都当成来自不同的人。»\"\"\"
    a = good[new].sum() / n[new].sum()                      # «success rate with the new version|新版的成功率»
    b = good[~new].sum() / n[~new].sum()                    # «~new: those with the old version|~new：用旧版的那些»
    error = math.sqrt(a * (1 - a) / n[new].sum() + b * (1 - b) / n[~new].sum())
    return a - b, error

def rate(n, good):
    \"\"\"«Success rate of a group, and how far it would move with other customers of the same kind.|一组人的成功率，以及换一批同样的客户，它会晃多远。»\"\"\"
    r = good.sum() / n.sum()
    surplus = good - r * n                                  # «how far each customer is above or below the average|每位客户比平均多成功了几次»
    return r, math.sqrt(np.var(surplus, ddof=1) / len(n)) / n.mean()

def by_customer(new, n, good):
    \"\"\"«Right: the coin was tossed for customers, so customers are counted.|对的：硬币是按客户抛的，所以按客户来数。»\"\"\"
    a, error_a = rate(n[new], good[new])
    b, error_b = rate(n[~new], good[~new])
    return a - b, math.hypot(error_a, error_b)

methods = {"«counting sessions|按会话算»": by_session, "«counting customers|按客户算»": by_customer}
for name, method in methods.items():
    difference, error = method(new, sessions, good)
    low, high = difference - 1.96 * error, difference + 1.96 * error
    print(f"{name}: {difference:+.3f}, «95% range|95% 区间» [{low:+.3f}, {high:+.3f}]")
"""),
        md(
            """
The difference is the same. The *range* is not: the first is much too narrow, so chance looks like an effect. How often? Repeat the experiment without any change 1,000 times, and count how often each method shouts “found something!”:
""",
            """
算出来的差一样，**区间**不一样：第一种窄得多，碰巧就被看成了效果。会有多少次？把这个“什么都没改”的实验重复 1,000 遍，数一数两种算法各有多少次喊“有发现！”：
""",
        ),
        code("""
rng = np.random.default_rng(1)
alarms = {name: 0 for name in methods}
for _ in range(1000):
    new, sessions, good, before = two_weeks(rng)            # «effect=0: the new version is exactly as good as the old one|effect=0：新版和旧版一模一样好»
    for name, method in methods.items():
        difference, error = method(new, sessions, good)
        if abs(difference) > 1.96 * error:                  # «the range does not contain zero: “we found something!”|区间里没有零：“有发现！”»
            alarms[name] += 1

for name, count in alarms.items():
    print(f"{name}: «false alarms|误报» {count / 10:.1f}%")
"""),
        md(
            """
A 95% method may be wrong in 5% of cases. Counting customers keeps that promise. Counting sessions breaks it: **one in four worthless changes would be celebrated.** The rule: *what you toss the coin for, you count.*

## Step 3 · Look at the split before you look at the result

Half and half was planned. This is what came out, for two experiments:
""",
            """
95% 的方法，允许 5% 的时候出错。按客户算守住了这个承诺，按会话算没守住：**每四个毫无用处的改动，就有一个会被拿去庆祝。** 规矩是：**抛硬币抛的是什么，就数什么。**

## 第 3 步 · 看结果之前，先看人数

本来计划一半一半。下面是两个实验真正分出来的：
""",
        ),
        code("""
splits = {"«experiment A|实验 A»": (10_083, 9_917), "«experiment B|实验 B»": (9_512, 10_071)}
for name, (a, b) in splits.items():
    z = abs(a - b) / math.sqrt(a + b)                       # «how many standard deviations from half and half: 1 is ordinary luck, 3 is rare|离一半一半有几个标准差：1 个很平常，3 个就很少见»
    chance = math.erfc(z / math.sqrt(2))
    print(f"{name}: {a:,} / {b:,}   «chance of such a split or worse|碰巧分成这样或更偏的机会»: {chance:.5f}")
"""),
        md(
            """
B is a {{srm}}. A fair coin does that about once in 15,000 experiments. In this story the new version crashed for some customers *before it could write its log*. They are missing from the data, and those who remain look wonderful. No number from such an experiment may be used, however good it is.

## Step 4 · Use what you knew before

Some customers always succeed, some seldom. That spread has nothing to do with the new version, but it blurs the comparison. We knew it before the experiment, so it can be taken out. This is {{cuped}}:
""",
            """
B 就是{{srm|分组比例不对}}。公平的硬币，大约 15,000 次实验才会碰上一次这么偏。在这个故事里，新版在一些客户那里**还没来得及写日志就崩了**。这些人没进数据，剩下的看起来棒极了。这种实验，再漂亮的数也不能用。

## 第 4 步 · 把早就知道的用上

有的客户总是成功，有的很少成功。这种差异和新版没关系，却把比较弄模糊了。实验之前我们就知道，所以可以把它去掉。这叫 {{cuped}}：
""",
        ),
        code("""
def compare(new, value):
    \"\"\"«Difference of two averages, and its uncertainty.|两个平均数的差，和它的误差。»\"\"\"
    a, b = value[new], value[~new]
    return a.mean() - b.mean(), math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))

rng = np.random.default_rng(3)
plain = with_past = 0
for _ in range(400):
    new, sessions, good, before = two_weeks(rng, effect=0.02)                # «this time the new version really is 2 points better|这次新版真的好 2 个点»
    now = good / sessions
    slope = np.cov(now, before)[0, 1] / before.var(ddof=1)  # «how much of today's result the past predicts|过去能预测今天多少»
    adjusted = now - slope * (before - before.mean())       # «take out what the past explains|减掉用过去就能解释的部分»

    difference, error = compare(new, now)
    plain += difference - 1.96 * error > 0                  # «found: the whole range lies above zero|发现了：整个区间都在零以上»
    difference, error = compare(new, adjusted)
    with_past += difference - 1.96 * error > 0
print(f"«a real gain of 2 points is found in|真的好 2 个点，能发现的机会»: {plain / 4:.0f}% «plainly|直接比», {with_past / 4:.0f}% «with the past taken out|去掉过去的影响以后»")
"""),
        md(
            """
A little better, for free. But notice the size of both numbers: with 2,000 customers a real gain of two points is *missed* in two of three experiments. “We saw no effect” often means “we asked too few people”.

## Step 5 · Not everybody at once

What if the new version is dangerous? Then you do not begin with half of the customers. First it runs in the {{shadow|shadow}}: it sees real messages, nobody sees its answers. Then 5% of the customers, then 50%. And there is a rule written down *beforehand*: stop when wrong orders are surely more than
half a point more frequent than before.
""",
            """
好了一点，而且白送。可是看看这两个数有多小：只有 2,000 位客户的话，真的好 2 个点，三次实验里有两次**看不出来**。“没看到效果”，常常只是“问的人太少”。

## 第 5 步 · 别一下子给所有人

万一新版有危险呢？那就不能一上来给一半客户。先在{{shadow|影子}}里跑：它看得到真实的消息，但没人看得到它的回答。然后给 5% 的客户，再到 50%。还要**事先**写好一条规则：错单比原来多出半个百分点以上，而且有把握，就停。
""",
        ),
        code("""
def stages(name, true_rate, rng, old_rate=0.010, limit=0.005):
    \"\"\"«Let more and more customers in, and stop when the new version is clearly worse than allowed.|一步步放更多客户进来；一旦确定比允许的更差，就停。»\"\"\"
    print(name)
    for stage, n in (("«shadow|影子»", 2_000), ("5%", 3_000), ("50%", 30_000)):
        a = rng.binomial(n, true_rate) / n                  # «share of wrong orders, new version|错单的比例，新版»
        b = rng.binomial(n, old_rate) / n
        error = math.sqrt(a * (1 - a) / n + b * (1 - b) / n)
        low, high = a - b - 1.96 * error, a - b + 1.96 * error
        if low > limit:
            verdict = "«STOP|停»"
        elif high < limit:
            verdict = "«safe: give it to everybody|安全：给所有人»"
        else:
            verdict = "«cannot tell yet: go on, keep watching|还说不准：继续，盯着»"
        print(f"   {stage:7} {a:.2%} / {b:.2%}   [{100 * low:+.2f}, {100 * high:+.2f}] «points|个点»   {verdict}")
        if low > limit:
            break

rng = np.random.default_rng(4)
stages("«version A, in truth exactly as good as the old one|A 版，其实和旧版一样好»", 0.010, rng)
stages("«version B, in truth 1.5 points worse|B 版，其实差 1.5 个点»", 0.025, rng)
"""),
        md(
            """
Version B is caught in the shadow, before a single customer meets it. Now look at version A at 5%: the range lies entirely above zero, so it *seems* to be worse, by chance. Whoever stops at “significantly worse” throws away good versions, especially when looking every day. The rule asks instead: is it worse **by an amount that matters**?

## Step 6 · One customer blocks the line

Not all trouble comes from the model. Four requests can be answered at a time. The firm `northbrook` sends one every two seconds on average. In second 60 the firm `harbor` drops 100 at once.

There are two ways to run the waiting line. The simple one: whoever came first is next. The fair one: whenever a place is free, look at which of the waiting firms has had the *least of our time so far*, and take a request of theirs. (A firm that comes back after a break starts level with the others. If being idle earned credit, it could push everybody aside.)
""",
            """
B 版在影子阶段就被抓住了，没有一位客户碰到它。再看 A 版在 5% 的时候：整个区间都在零以上，**看上去**变差了，其实是碰巧。谁要是按“显著变差就停”，就会扔掉好的版本，天天看的话更容易扔。这条规则问的是：差的**程度要不要紧**？

## 第 6 步 · 一位客户把队伍堵死了

麻烦不全来自模型。同时只能回答四个请求。`northbrook` 这家平均每两秒来一个。第 60 秒，`harbor` 一口气塞进来 100 个。

排队有两种排法。简单的：谁先到谁先来。公平的：每空出一个位置，就看在排队的几家里，**到目前为止谁占用我们的时间最少**，下一个就轮到它。（歇了一阵才回来的公司，从和别人一样多算起。要是闲着也能攒优先级，它一回来就能把别人全挤开。）
""",
        ),
        code("""
def waiting_times(fair):
    \"\"\"«Four requests can be worked on at a time. Returns how long each request had to wait, for both firms.|同时能处理四个请求。返回两家公司每个请求各等了多久。»\"\"\"
    rng = np.random.default_rng(5)
    jobs = []                                               # «(arrives in second, firm, seconds of work)|（第几秒到，哪家公司，要做几秒）»
    for arrival in np.cumsum(rng.exponential(2, 150)):
        jobs.append((arrival, "northbrook", rng.exponential(2) + 1))
    for _ in range(100):
        jobs.append((60.0, "harbor", rng.exponential(2) + 1))
    jobs.sort(key=lambda job: job[0])                       # «by time of arrival|按到达的时间排»

    now, line, running = 0.0, [], []                        # «line: waiting. running: when each of the (at most four) will be done|line：在排队的。running：正在做的（最多四个）各在什么时候做完»
    used = {"northbrook": 0.0, "harbor": 0.0}               # «seconds of work each firm has received so far|每家到目前为止用掉的秒数»
    waited = {"northbrook": [], "harbor": []}
    while jobs or line or running:
        while jobs and jobs[0][0] <= now:                   # «who has arrived joins the line|到了的，排进队里»
            job = jobs.pop(0)
            others = {firm for _, firm, _ in line} | {firm for _, firm in running}
            if others and job[1] not in others:             # «back after a break: being idle earns no credit|歇了一阵才回来：闲着不攒优先级»
                used[job[1]] = max(used[job[1]], min(used[firm] for firm in others))
            line.append(job)

        while line and len(running) < 4:                    # «a place is free: who is next?|有空位了：下一个是谁？»
            if fair:
                job = min(line, key=lambda job: (used[job[1]], job[0]))      # «the firm that has received the least so far|到目前为止用得最少的那家»
            else:
                job = line[0]                               # «simply the first in line|就是队里的第一个»
            line.remove(job)
            arrival, firm, seconds = job
            used[firm] += seconds
            waited[firm].append(now - arrival)
            running.append((now + seconds, firm))

        coming = [end for end, _ in running] + [job[0] for job in jobs[:1]]
        now = min(coming) if coming else now                # «jump to the next thing that happens|跳到下一件会发生的事»
        running = [(end, firm) for end, firm in running if end > now]
    return waited

rows = []
for name, fair in (("«first come, first served|先来先服务»", False), ("«the firms take turns|各家轮流»", True)):
    waited = waiting_times(fair)
    rows.append([name] + [f"{np.percentile(waited[firm], 95):.1f}" for firm in ("northbrook", "harbor")])
table(["«95 of 100 wait less than (seconds)|100 个里有 95 个，等不到这么多秒»", "northbrook", "harbor"], rows, ["bad", "good"])
"""),
        md(
            """
“First come, first served” sounds fair, and lets one customer push everybody else's wait from two seconds to a minute. With a {{fair-queue}} the small customers hardly notice, and harbor's big batch, which nobody is sitting in front of, takes half a minute longer.

## In a real company

| Here | In production |
|---|---|
| the truth is known | it is not. Try your method on data where nothing was changed (an “A/A test”) before you trust it |
| one number is compared | one main number, chosen beforehand, and a few safety numbers. With twenty numbers one will look “significant” by chance |
| two weeks pass in a second | patience. Whoever looks daily and stops at the first good day finds effects that are not there |

## Change one thing

How many customers would be needed to find the two points reliably? Set `people` to 4,000, as below, and then to 8,000.
""",
            """
“先来先服务”听着公平，却让一位客户把所有人的等待从两秒拖到一分钟。换成{{fair-queue|公平排队}}，小客户几乎没感觉；harbor 那一大批本来就没人坐在屏幕前等，多花半分钟。

## 真公司里是什么样

| 这里 | 生产环境 |
|---|---|
| 真相已知 | 不知道。先拿“什么都没改”的数据试一遍你的方法（叫 A/A 实验），再去信它 |
| 只比一个数 | 事先定好一个主要的数，再加几个安全的数。要是看二十个数，总有一个会碰巧“显著” |
| 两周的事一秒跑完 | 要有耐心。天天看、哪天好看就停，一定会“发现”不存在的效果 |

## 你来改一处

要多少客户，才能稳稳地发现那 2 个点？先像下面这样把 `people` 改成 4,000，再改成 8,000。
""",
        ),
        code("""
people = 4000

rng = np.random.default_rng(6)
hits = 0
for _ in range(200):
    new, sessions, good, before = two_weeks(rng, effect=0.02, people=people)
    difference, error = compare(new, good / sessions)
    hits += difference - 1.96 * error > 0
print(f"{people:,} «customers: found in|位客户：能发现的机会» {hits / 200:.0%}")
"""),
        md(
            """
Found in 55% of the experiments with 4,000 customers, in 78% with 8,000, and with 16,000 practically always. A rule of thumb: to see an effect half as large you need four times as many customers. So calculate how many you need *before* the experiment starts.

## Check yourself

1. An experiment gives each *customer* a version at random. Why must you not count sessions?
2. The split is off, but the new version looks much better. Your boss wants to launch. What do you say?
3. What can the shadow never tell you?

<details><summary>Answers</summary>

1. Sessions of one person resemble each other. Counting them as independent makes the range too narrow, and chance looks like an effect. Here that gave 24% false alarms instead of 5%.
2. The missing customers may be exactly those for whom the new version crashed. The rest looks good for that reason. Repair it and begin again.
3. How people react: whether they correct it, give up, or ask differently. Nobody sees the answers.

</details>
""",
            """
4,000 位客户，55% 的实验能发现；8,000 位，78%；到 16,000 位，几乎每次都能发现。有条经验：想看出只有一半大的效果，人数要四倍。所以需要多少人，要在实验开始**之前**算好。

## 自测

1. 实验是给每位**客户**随机分一个版本。为什么不能按会话来数？
2. 分组人数不对，可新版看上去好得多。老板想上线。你怎么说？
3. 影子模式永远告诉不了你什么？

<details><summary>答案</summary>

1. 同一个人的会话彼此很像。当成独立的来数，区间就太窄，碰巧就会被看成效果。在这里误报是 24%，不是 5%。
2. 少掉的那些客户，可能正是新版崩掉的那些人。剩下的好看，就是因为这个。修好了重新开始。
3. 人会怎么反应：会不会改、会不会放弃、会不会换个问法。没有人看到那些回答。

</details>
""",
        ),
        *exercise(
            (
                """
Make the check of step 3 into a function that a dashboard could run every hour. `split_is_fair(a, b)`: is a division into `a` and `b` customers believable when the coin was fair? Use the rule of thumb: more than three standard deviations away from half and half is not. Their number is `abs(a - b) / math.sqrt(a + b)`.
""",
                """
把第 3 步的检查写成一个函数，看板每小时都能跑。`split_is_fair(a, b)`：硬币是公平的话，分成 `a` 人和 `b` 人说得过去吗？用一条经验规则：离一半一半超过三个标准差，就说不过去。几个标准差，这么算：`abs(a - b) / math.sqrt(a + b)`。
""",
            ),
            """
def split_is_fair(a, b):
    # «your lines go here|你的代码写在这里»
    return None
""",
            """
cases = {(10_083, 9_917): True, (9_512, 10_071): False, (60, 40): True, (600, 400): False}
for (a, b), right in cases.items():
    print("✓" if split_is_fair(a, b) == right else "✗", a, "/", b, split_is_fair(a, b))
""",
            """
def split_is_fair(a, b):
    return abs(a - b) / math.sqrt(a + b) < 3      # «60 / 40 is fine, 600 / 400 is not: with more people, chance has less room|60 / 40 没问题，600 / 400 就不行：人越多，碰巧的余地越小»
""",
        ),
        md(
            """
## What you say in tomorrow's stand-up

> I give each customer a version at random, and then I count customers, not sessions. In a simulation where nothing had changed, counting sessions raised a false alarm in 24% of experiments instead of 5%. Before I read a result I check whether the split is right, because a version that crashes loses exactly the customers who would complain. I start in the shadow, then 5%, then half, with a stopping rule written down beforehand: stop if it is worse by
> an amount that matters.
""",
            """
## 明天站会上怎么说

> 我给每位客户随机分一个版本，然后按客户来数，不按会话。在一个什么都没改的模拟里，按会话数，24% 的实验会误报，本来应该是 5%。看结果之前，我先看分组人数对不对，因为会崩的版本，丢掉的正是会抱怨的那些客户。上线先进影子，再给 5%，再给一半，停不停的规则事先写好：差到要紧的程度，就停。
""",
        ),
    ],
    cards=[
        Card(
            ("What do you count in an A/B test?", "A/B 实验里，数什么？"),
            (
                "What the coin was tossed for. If customers were assigned, count customers, not conversations. Counting conversations gave false alarms in 24% of experiments without any effect.",
                "抛硬币抛的是什么，就数什么。按客户分的组，就数客户，不数对话。按对话数来算，毫无效果的实验里，也有 24% 会误报。",
            ),
        ),
        Card(
            ("What is a sample ratio mismatch?", "什么是分组比例不对（SRM）？"),
            (
                "Planned half and half, came out 9,512 to 10,071. Chance does that once in 15,000 times, so data is missing somewhere. Do not read the result.",
                "本来一半一半，出来却是 9,512 对 10,071。碰巧这样的机会是一万五千分之一，说明有数据丢了。结果先别看。",
            ),
        ),
        Card(
            ("The interval contains zero. What do you say?", "区间里有零，该怎么说？"),
            (
                "“We could not show a difference.” Not “there is none”: with 2,000 customers, a real gain of two points is missed in two of three experiments.",
                "“没能证明有差别。”不能说“没有差别”：只有 2,000 位客户的话，真的好 2 个点，三次实验里有两次看不出来。",
            ),
        ),
        Card(
            ("Shadow and canary?", "影子和金丝雀是什么？"),
            (
                "**Shadow**: the new version sees real traffic, nobody sees its answers. **Canary**: 5% of the customers, then more. The rule for stopping is written down beforehand.",
                "**影子**：新版看得到真实流量，没人看得到它的回答。**金丝雀**：先给 5% 的客户，再慢慢加。什么情况下停，事先写好。",
            ),
        ),
        Card(
            ("What is CUPED for?", "CUPED 是干什么的？"),
            (
                "It takes out what each customer's past already explains. The comparison becomes sharper without a single customer more.",
                "把每位客户的过去就能解释的那部分去掉。不用多找一个客户，比较就更灵敏。",
            ),
        ),
    ],
    review=Review(
        title=("Finish experiments early", "实验提前收工"),
        says=(
            "The program looks at the result every morning and stops as soon as it is significant. That saves days.",
            "程序每天早上看一眼结果，一显著就停，能省好几天。",
        ),
        diff="""
-if day == 14:
+if result.is_significant:                 # «checked every morning|每天早上看一次»
     report(result)
""",
        answer=(
            "Fourteen looks are fourteen chances to be fooled. I tried it on invented data in which nothing had changed: with one look at the end, 6% of the experiments raise a false alarm; stopping at the first significant morning, 17%. If we want to stop early, there are methods that make every look stricter (*sequential tests*). Until we have one: fix the end beforehand, and stop early only when the new version does harm.",
            "每多看一次，就多一次上当的机会，这里看了十四次。我拿什么都没改的假数据试过：只在最后看一次，6% 的实验会误报；哪天早上一显著就停，误报变成 17%。真想提前停，有专门的办法，每多看一次，标准就更严一点（叫**序贯检验**）。在用上它之前：结束的日子事先定死，只有新版在造成损害的时候才提前停。",
        ),
    ),
    source=(
        "Everything is simulated when you run the cells, with fixed seeds, so you get the numbers printed here.",
        "全部是你运行时当场模拟的，随机种子固定，所以你得到的数和这里印的一样。",
    ),
)
