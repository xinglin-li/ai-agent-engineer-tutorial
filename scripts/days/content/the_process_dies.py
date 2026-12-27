"""The worst moment for a crash, a job that is killed, and five orders at once."""

from kit import Card, Day, Message, Review, code, exercise, md

DAY = Day(
    slug="the_process_dies",
    title=("The process dies in the middle of an order", "下单下到一半，程序死了"),
    goal=(
        "Interrupt an order after the broker fills it. Restart the workflow and check how many shares the customer owns.",
        "在券商成交后中断下单流程，恢复后查一查客户到底买了多少股。",
    ),
    topics="durable execution · idempotency · race conditions",
    asked=("How do you make sure that an order is never executed twice?", "怎么保证一张单绝不会成交两次？"),
    minutes=50,
    real=("The flow and the broker are the product's own code. The crashes are made on purpose, on your computer", "流程和券商都是产品自己的代码，崩溃是在你的电脑上故意制造的"),
    words=["idempotency-key", "checkpoint", "durable", "retry", "race-condition", "fill"],
    inbox=[
        Message("alarm", "3:12", ("`trade-worker-2` was restarted: out of memory.", "`trade-worker-2` 已重启：内存不足。")),
        Message(
            "tom",
            "8:58",
            (
                "A customer bought 10 shares of NVDA last night. This morning he has **20**. He swears that he clicked once, and the log says so too.",
                "有位客户昨晚买了 10 股 NVDA，今天早上账户里是 **20 股**。他发誓只点了一次，日志里也确实只有一次。",
            ),
        ),
    ],
    cells=[
        md(
            """
## The situation

Programs die. A machine is replaced, memory runs out, somebody pulls a plug. For a program that chats, that is a nuisance. For a program that spends money, there is one moment in which it is a disaster:

```text
1. send the order to the broker          ← the broker buys
2. ✗ the program dies here ✗
3. write down: “order was placed”        ← never happens
```

After the restart the notes say: *next step: place the order*. So it places it. Again.

## Step 1 · The mistake in ten lines
""",
            """
## 场景

程序会死。机器被换掉，内存用光，有人碰掉了插头。只会聊天的程序死了，烦人而已。会花钱的程序，有一个时刻死掉就是灾难：

```text
1. 把单子发给券商                 ← 券商买了
2. ✗ 程序死在这里 ✗
3. 记下来：“单子已经下了”          ← 永远没有发生
```

重启以后，笔记上写着：**下一步：下单**。于是它又下了一次。

## 第 1 步 · 十行代码看清这个错
""",
        ),
        code("""
class TinyBroker:
    def __init__(self):                                     # «runs when a broker is made|造一个券商的时候跑这里»
        self.cash, self.shares = 25_000, 0

    def buy(self, quantity):
        self.cash -= 130 * quantity
        self.shares += quantity
        return f"bought {quantity}"

broker = TinyBroker()
broker.buy(10)                                              # «this one went through, but the answer was lost on the way|这次其实成了，可是回信在路上丢了»
broker.buy(10)                                              # «the program does not know that, and tries again|程序不知道，又试了一次»
print(broker.shares, "«shares|股»,", broker.cash, "«in cash|现金»")
"""),
        md(
            """
Twenty shares instead of ten. “Just do not send it twice” is no solution: after a crash the program cannot know whether the first one arrived.

Give each order an identifier and reuse it on every attempt. The broker stores the result under that identifier. When it sees it again, it returns the saved result without trading again. The identifier is an {{idempotency-key|idempotency key}}.
""",
            """
想买 10 股，买成了 20 股。“那就别发两次”不是办法：崩溃以后，程序没法知道第一次到底送到了没有。

给这笔订单分配一个固定编号，每次重试都带上它。券商按编号保存处理结果，再看到相同编号就直接返回上次的结果，避免重复成交。这样的编号叫{{idempotency-key|幂等键（idempotency key）}}。
""",
        ),
        code("""
class SafeBroker(TinyBroker):                               # «like TinyBroker, except for what is written here|和 TinyBroker 一样，除了这里写的»
    def __init__(self):
        super().__init__()                                  # «first do what TinyBroker does|先做 TinyBroker 做的事»
        self.answers = {}                                   # «number -> the answer that was given|编号 -> 当时的回答»

    def buy(self, quantity, key):
        if key not in self.answers:
            self.answers[key] = super().buy(quantity)
        return self.answers[key]

broker = SafeBroker()
print(broker.buy(10, key="chat-7:draft-1"))
print(broker.buy(10, key="chat-7:draft-1"), "   ->", broker.shares, "«shares|股»")
print(broker.buy(10, key="chat-7:draft-2"), "   ->", broker.shares, "«shares|股»")      # «a new draft is a new wish|新的草稿，是一次新的购买»
"""),
        md(
            """
Everything depends on where the number comes from. It has to belong to **this one decision of the customer**: conversation plus draft. Then it is the same after ten crashes. If the program makes up a fresh number for each attempt, for example from the time, it is as good as none.

## Step 2 · The same with the real product

We simulate a failure just after the broker buys. The broker stays in memory, but we rebuild the assistant's workflow from a SQLite database stored in `progress.db`. Look for two separate records. The broker knows whether the order went through. The assistant's {{checkpoint}} says which step to run next.
""",
            """
关键全在这个编号从哪来。它必须属于**客户的这一次决定**：对话编号加草稿编号。这样崩溃十次，它也不变。要是每次尝试都现编一个，比如用当前时间，就等于没有。

## 第 2 步 · 换成真的产品

这次先模拟一次中断。券商刚买完，程序就抛出异常。模拟券商还在内存里，助手的流程则要从 `progress.db` 这个 SQLite 数据库文件里恢复。注意看两份不同的记录。券商记着订单有没有成交，助手的{{checkpoint|存档}}记着接下来该跑哪一步。
""",
        ),
        code("""
import sqlite3
import tempfile
from pathlib import Path

from langchain_core.messages import AIMessage
from langgraph.checkpoint.sqlite import SqliteSaver

from tradeassist.broker import demo_broker
from tradeassist.graph import build_graph
from tradeassist.models import ScriptedChatModel
from tradeassist.session import confirm, send, thread_key
from tradeassist.tools import Context

def open_product(file):
    \"\"\"«The product, with its progress in `file`. Calling this again is what a restart does: nothing is left in memory.|产品，进度存在 file 里。再调用一次就等于重启：内存里什么都不剩。»\"\"\"
    draft = {"name": "draft_order", "args": {"symbol": "NVDA", "side": "buy", "qty": 10}, "id": "c1"}
    model = ScriptedChatModel(responses=[AIMessage("", tool_calls=[draft])])
    saver = SqliteSaver(sqlite3.connect(file, check_same_thread=False))
    return build_graph(model, saver)

def die_after_buying(broker, new_number_each_time=False):
    \"\"\"«The broker buys as always, but the first time the program “dies” right after the purchase.|券商照常买入，只是第一次刚买完，程序就“死”了。»\"\"\"
    real = broker.execute                                   # «keep the original function|把原来的函数留着»
    tries = []

    def execute(account_id, draft_id, idempotency_key):
        tries.append(idempotency_key)
        key = idempotency_key
        if new_number_each_time:                            # «the mistake: every attempt gets a number of its own|错误的写法：每次尝试都换一个新编号»
            key = f"{idempotency_key}:{len(tries)}"
        result = real(account_id, draft_id, idempotency_key=key)
        if len(tries) == 1:
            raise ConnectionError("the program died here")
        return result

    broker.execute = execute                                # «from now on the broker uses ours|从现在起，券商用我们这个»
    return tries
"""),
        code("""
def accident(new_number_each_time):
    file = Path(tempfile.mkdtemp()) / "progress.db"         # «in a new, empty folder|放在一个新的空文件夹里»
    broker = demo_broker()
    alice = Context.open(broker, "northbrook", "u-alice", "ACCT-1001")
    tries = die_after_buying(broker, new_number_each_time)
    graph = open_product(file)
    send(graph, alice, "chat-9", "Buy 10 shares of NVDA")
    try:
        confirm(graph, alice, "chat-9", approved=True)
    except ConnectionError as error:
        print("  «crash|崩溃»:", error)

    graph = open_product(file)                              # «the restart|重启»
    chat = {"configurable": {"thread_id": thread_key(alice, "chat-9")}}
    print("  «the file says, next step|文件里写着，下一步»:", graph.get_state(chat).next)
    graph.invoke(None, chat, context=alice)                 # «None: no new message, just carry on|None：没有新消息，接着跑»

    shares = next(position.qty for position in broker.positions("ACCT-1001") if position.symbol == "NVDA")
    last_message = graph.get_state(chat).values["messages"][-1]
    print("  «the step ran|这一步跑了»", len(tries), "«times|次»")
    print("  «shares of NVDA|NVDA 股数»:", shares)
    print("  «Alice reads|Alice 看到»:", last_message.content)

print("«the same number each time (what the product does)|每次用同一个编号（产品的做法）»")
accident(new_number_each_time=False)
"""),
        md(
            """
The step ran twice, Alice bought once, and the message is right. Now the version with the mistake, a new number for each attempt:
""",
            """
这一步跑了两次，Alice 只买了一次，看到的话也对。再看有毛病的写法，每次尝试换一个新编号：
""",
        ),
        code("""
print("«a new number for each attempt (the mistake)|每次换一个新编号（错误的写法）»")
accident(new_number_each_time=True)
"""),
        md(
            """
Only ten shares again, because the broker noticed that the draft was used up. But read what Alice is told: **“Order not placed”**. She owns ten shares and is told that she does not. What will she do? She buys again, with a new draft, and no check in the world will stop that.

The money was right, and the *information* was wrong. That is just as bad.

## Step 3 · A long job is killed

A research task takes eight steps, and each costs money. The machine disappears during step 6. How much has to be paid for twice? It depends on when progress is saved. [`worker.py`](worker.py) in this folder does such a job. This is its heart:
""",
            """
还是只有 10 股，因为券商发现这张草稿已经用掉了。可是看 Alice 收到的话：**“Order not placed”（没有下单）**。她明明有了 10 股，却被告知没买成。她会怎么做？再买一次，用一张新的草稿，这时候什么检查都拦不住。

钱没错，**话**错了。一样糟。

## 第 3 步 · 一个长任务被杀掉

一个研究任务要走八步，每步都花钱。跑到第 6 步，机器没了。有多少要重新花钱？看进度是什么时候存的。这个文件夹里的 [`worker.py`](worker.py) 就是这样一个任务。它的核心是这几行：
""",
        ),
        code("""
from tradeassist.notebook import excerpt, table

print(excerpt(Path("worker.py"), "def step(", "me = "))
"""),
        md(
            """
A separate process runs the same function eight times. Each line in `paid.txt` represents one charge. The worker exits during step 6, just before writing that step's charge. No real money is spent.

There are three moments at which such a job can save. Each is now started, killed for real, and started again:
""",
            """
这次真的启动一个单独的进程，让它连续运行八次同一个函数。每做完一次，就在 `paid.txt` 里写一行，代表一次计费，不会真的扣钱。进程在第 6 步写入账单之前退出。

这样的任务，有三种时候可以存进度。下面每一种都启动一次、真的杀掉、再重新启动：
""",
        ),
        code("""
import subprocess
import sys

modes = {
    "exit": "«save when the whole job is done|整个做完才存»",
    "async": "«save while the next step is running|下一步跑着的时候存»",
    "sync": "«save before the next step starts|存好了才走下一步»",
}
rows = []
for mode, meaning in modes.items():
    folder = tempfile.mkdtemp()
    command = [sys.executable, "worker.py", mode, folder]   # «the same as typing: python worker.py exit FOLDER|和在终端里打 python worker.py exit 文件夹 一样»
    subprocess.run([*command, "die"], capture_output=True)                   # «killed in step 6|第 6 步被杀»
    again = subprocess.run(command, capture_output=True, text=True)          # «started again|重新启动»

    paid = (Path(folder) / "paid.txt").read_text().split()  # «one number for each step that cost money|每付一次钱，文件里就多一个编号»
    rows.append([f"{mode}: {meaning}", again.stdout.strip(), len(paid), len(paid) - 8])
table(["«when progress is saved|什么时候存进度»", "«after the restart|重启以后»", "«steps paid|付了几步的钱»", "«twice|重复»"], rows, ["bad", "", "good"])
"""),
        md(
            """
With `sync` (synchronous saving), step 5 is safely on disk before step 6 starts. With `async` (asynchronous saving), step 6 can start while earlier progress is still being written. That's why the number of repeated steps may change on each run.

And yet, saving after every step does **not** replace the number from step 1. Between “the broker has bought” and “the program has written it down” there is always a gap. Saving makes it narrow. Only the number makes it harmless.

## Step 4 · Five orders at the same moment

Another classic. One account with 25,000 dollars, open on five devices, and each buys for 13,000 at once. Version one looks at the balance first and then sends the order:
""",
            """
`sync` 是同步保存。第 5 步的进度写完，才开始第 6 步。`async` 是异步保存。之前的进度可能还在写，第 6 步就已经开始了。所以用 `async` 时，重跑这格，重复计费的步数可能会变。

不过，每步都存档，也**不能**代替第 1 步的编号。“券商已经买了”和“程序记下来了”之间，总有一条缝。存档只能把缝变窄，编号才能让它无害。

## 第 4 步 · 五张单同时来

又一个经典的坑。一个账户里有 25,000 美元，开在五台设备上，同时各买 13,000 的股票。第一种写法：先看余额，再发单：
""",
        ),
        code("""
import threading
import time

def five_at_once(place_order):
    \"\"\"«Five sessions confirm an order for 13,000 at the same moment. The account holds 25,000.|五个会话同时确认一张 13,000 的单。账户里有 25,000。»\"\"\"
    broker = demo_broker()
    drafts = [broker.create_draft("ACCT-1001", "NVDA", "buy", 100) for _ in range(5)]
    start = threading.Barrier(5)                            # «all five wait here, then go together|五个都在这儿等，到齐了一起出发»
    results = []

    def session(draft):
        start.wait()
        results.append(place_order(broker, draft))

    threads = [threading.Thread(target=session, args=(draft,)) for draft in drafts]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return sum(results), broker.buying_power("ACCT-1001")

def look_then_buy(broker, draft):
    cost = broker.quote(draft.symbol) * draft.qty
    enough = cost <= broker.buying_power(draft.account_id)  # «everybody looks ...|大家都来看……»
    time.sleep(0.05)
    if enough:
        broker._fill(draft)                                 # «... and everybody buys|……然后大家都买»
    return enough

def the_products_way(broker, draft):
    return broker.execute(draft.account_id, draft.draft_id, idempotency_key=draft.draft_id).ok

ways = {"«look, then buy|先看，再买»": look_then_buy, "«look and buy in one locked step|看和买，锁在同一步里»": the_products_way}
for name, way in ways.items():
    bought, cash = five_at_once(way)
    print(f"{name}: {bought} / 5 «orders went through, cash|张成交，现金» {cash:,.0f}")
"""),
        md(
            """
Minus 40,000 dollars. Each of the five looked at a balance that was still correct, and wrong a moment later. This is a {{race-condition}}. The repair: checking and buying happen in **one step that only one caller can enter at a time**. It is the first line of the broker's `execute`:
""",
            """
负 40,000 美元。五个人看到的余额，看的时候都还对，过一会儿就错了。这叫{{race-condition|竞态}}：几个人抢着用同一份信息，等用到的时候，它已经过时了。修法是：检查和买入放进**同一步，一次只准进一个人**。就是券商 `execute` 里的第一行：
""",
        ),
        code("""
from tradeassist.broker import Broker

print(excerpt(Broker.execute, "def execute", "elif reasons"))
"""),
        md(
            """
## In a real company

| Here | In production |
|---|---|
| a lock inside one program | several machines: the database has to do it, with an update such as “subtract 13,000 *where cash is at least 13,000*” |
| the broker is ours and knows the number | read the documentation of the other side: does it accept such a number, and for how long? Some forget it after a day. After that, *ask* whether the order exists before sending it again |
| the job runs for seconds | for jobs of hours or days, with waiting for people in between, there are special systems, such as Temporal, which keep track of every step for you. They too can run a step twice, so the number is needed there as well |

## Change one thing

This part needs a local notebook. In `worker.py` change `number == 6` to `number == 1`, then rerun the three modes in step 3. Does crashing at the start leave anything to pay for twice? Restore the original condition when you're done.

<details><summary>What you will see</summary>

All three lines look the same: “starting after step 0”, 8 steps paid, none of them twice. When the process died nothing had been paid for yet, so there was nothing to lose. *When* you save begins to matter only once there is progress to lose. Now let it die in step 8: “save when the whole job is done” then pays for seven steps twice.

</details>

## Check yourself

1. Why is the time of day a bad source for the number?
2. The product saves its progress before every step. Is the number still needed?
3. In the second accident nobody lost money. Why is it an accident anyway?

<details><summary>Answers</summary>

1. After the restart it is a different time, so a different number, and the broker takes it for a new order.
2. Yes. Buying and writing it down are two actions on two systems. There is always a moment between them.
3. Alice was told the opposite of the truth and will act on it. Her next order is a new wish with a new number.

</details>
""",
            """
## 真公司里是什么样

| 这里 | 生产环境 |
|---|---|
| 锁在一个程序里 | 有好几台机器，得由数据库来做，用这样的更新：“减去 13,000，**条件是现金至少有 13,000**” |
| 券商是自己的，认得这个编号 | 去读对方的文档：收不收这种编号？记多久？有的一天就忘。过了时间，要先**问一句**这张单在不在，再决定发不发 |
| 任务跑几秒 | 跑几小时、几天、中间还要等人的任务，有专门的系统，比如 Temporal，每一步做到哪儿都替你记着。它们也可能把一步跑两遍，所以编号照样需要 |

## 你来改一处

这一步请用本地笔记本。打开同目录的 `worker.py`，把 `number == 6` 改成 `number == 1`。先猜猜刚开始就退出，有没有哪一步会重复计费，再重新运行第 3 步比较三种模式的代码格。试完记得改回原来的条件。

<details><summary>会看到什么</summary>

三行全都一样：“starting after step 0”（也就是从头来），付了 8 步的钱，没有一步付两遍。进程死的时候还一步都没花钱，所以没什么可丢的。**什么时候存档**，要到手里有进度可丢时才要紧。再让它死在第 8 步试试：“整个做完才存”那种，有七步要付两遍钱。

</details>

## 自测

1. 为什么不能拿当前时间当编号？
2. 产品每走一步都先存档。编号还需要吗？
3. 第二次事故里，谁都没亏钱。为什么它还是事故？

<details><summary>答案</summary>

1. 重启以后时间变了，编号也就变了，券商会当成一张新单。
2. 需要。买入和记下来，是两个系统上的两个动作，中间总有一个瞬间。
3. Alice 听到的和事实正好相反，而且她会照着去做。她的下一张单是新的决定、新的编号。

</details>
""",
        ),
        *exercise(
            (
                """
Networks fail now and then, so every production system tries again. Write `with_retries(call, tries)`: run `call()`; when it raises a `ConnectionError`, run it again, at most `tries` times in all. If the last try fails too, let the error through.

`raise` on a line of its own, inside `except`, passes the error on.
""",
                """
网络偶尔会断，所以线上系统都会重试。写出 `with_retries(call, tries)`：运行 `call()`；要是它抛出 `ConnectionError`，就再来一次，总共最多 `tries` 次。最后一次还是失败，就把错误原样抛出去。

在 `except` 里单独写一行 `raise`，就是把错误继续往外抛。
""",
            ),
            """
def with_retries(call, tries=3):
    # «your lines go here|你的代码写在这里»
    return None
""",
            """
def shaky_broker(good_after):
    \"\"\"«A broker that fails a few times before it answers.|前几次都失败、之后才有回音的券商。»\"\"\"
    seen = []
    def buy():
        seen.append(1)
        if len(seen) <= good_after:
            raise ConnectionError("no answer")
        return f"bought 10, after {len(seen)} tries"
    return buy

print("✓" if with_retries(shaky_broker(2)) == "bought 10, after 3 tries" else "✗", with_retries(shaky_broker(2)))
try:
    with_retries(shaky_broker(5))
    print("✗ «it should have given up|它应该放弃才对»")
except ConnectionError as error:
    print("✓ «gave up after three tries|试了三次，放弃»:", error)
""",
            """
def with_retries(call, tries=3):
    for number in range(1, tries + 1):
        try:
            return call()
        except ConnectionError:
            if number == tries:
                raise
""",
        ),
        md(
            """
## What you say in tomorrow's stand-up

> The worst moment for a crash is right after the broker has bought and before we have written it down. After the restart that step runs again. So each order carries a number made from the conversation and the draft, and the broker answers a number it knows with its first answer. I simulated a failure at exactly that point: the step ran twice, the customer bought once and got the right message. With a new number on each try the money was right
> too, but she was told that nothing had been bought, and she would have bought again.
""",
            """
## 明天站会上怎么说

> 崩溃最糟的时刻，是券商已经买了、我们还没记下来的那一瞬间。重启以后这一步会再跑一遍。所以每张单都带一个编号，由对话和草稿拼成；券商见过的编号，就把第一次的回答再给一遍。我在那个时刻模拟了一次中断：这一步跑了两次，客户只买了一次，看到的话也对。
> 要是每次换个新编号，钱也没错，可是会告诉她“没买成”，她就会再买一遍。
""",
        ),
    ],
    cards=[
        Card(
            ("What is an idempotency key?", "什么是防重复编号（idempotency key）？"),
            (
                "A number that belongs to one decision and is sent with every attempt. The other side remembers its answer for each number, so trying again cannot buy twice.",
                "属于某一次决定的编号，每次尝试都带着它。对方记住每个编号的回答，所以再试一次也不会买两遍。",
            ),
        ),
        Card(
            ("Where must the key come from?", "这个编号必须从哪来？"),
            (
                "Create the key once for the customer's decision, then save it for retries. Here we use the conversation ID and draft ID. Generating a new random ID on every attempt would defeat the check.",
                "客户作出一次决定，就生成一个编号并保存，重试时沿用。这里用对话编号和草稿编号组合。每次重试都重新生成随机编号，券商就认不出是同一张单了。",
            ),
        ),
        Card(
            ("A request timed out. Did it fail?", "请求超时了，算失败吗？"),
            (
                "You do not know. It may have gone through and only the answer was lost. Ask, or repeat it with the same key.",
                "不知道。可能已经成了，只是回信丢了。去问一声，或者带着同一个编号再发一次。",
            ),
        ),
        Card(
            ("What does a checkpoint give you, and what does it demand?", "存档给了你什么，又要求什么？"),
            ("After a crash the run goes on at the last saved step. In return every step must be safe to run twice.", "崩溃以后，能从最后存好的那一步接着跑。代价是：每一步都要经得起再跑一遍。"),
        ),
        Card(
            ("Five orders at once: how do you prevent overspending?", "五张单同时来，怎么防止花超？"),
            (
                "Look and act in one step: under a lock, or in one conditional update in the database. If all look first, all will buy.",
                "看和做放在同一步里：加锁，或者用数据库的一条带条件的更新。要是大家都先看，就会大家都买。",
            ),
        ),
    ],
    review=Review(
        title=("Keys must be unique", "编号必须唯一"),
        says=(
            "What if two orders get the same key? uuid4 never repeats itself. All tests are green.",
            "万一两张单撞了编号呢？uuid4 永远不会重复。测试全绿。",
        ),
        diff="""
     result = ctx.broker.execute(
         ctx.account_id,
         draft["draft_id"],
-        idempotency_key=f"{thread_id}:{draft['draft_id']}",
+        idempotency_key=str(uuid.uuid4()),
     )
""",
        answer=(
            "A new number for every *attempt* is the one thing this key must never be. If the process dies after the purchase, this step runs again and makes up another number. Our own broker then answers “draft is filled”, and the customer reads that nothing was bought. A broker that knows nothing of our drafts simply buys a second time. The same decision of the customer needs the same number, also after ten crashes. The tests are green because none of them kills the process. Please add the one from step 2; it will turn red.",
            "**每次尝试**都换一个新编号，恰恰是这个编号最不能做的事。券商买完以后进程死了，这一步会重跑，又编出一个新号。我们自己的券商会回一句“这张草稿已经用掉了”，客户看到的就成了“没买成”；换一家不认识我们草稿的券商，就真的再买一遍。客户的同一个决定，编号必须一样，崩溃十次也一样。测试是绿的，因为没有哪个测试会把进程杀掉。请把第 2 步那个加进去，它会变红。",
        ),
    ),
    source=(
        "Nothing here is recorded. The crashes, the restarts and the five simultaneous orders happen on your computer when you run the cells.",
        "今天没有用任何录好的数据。崩溃、重启、五张单同时来，都是你运行的时候在自己电脑上真的发生的。",
    ),
)
