"""Long-term memory, and an incident with a planted fact."""

from kit import Card, Day, Message, Review, code, exercise, md

DAY = Day(
    slug="a_memory_nobody_asked_for",
    title=("An assistant that remembers things nobody said", "助手记住了客户没说过的事"),
    goal=(
        "Compare four ways to remember a customer, then investigate a complaint: “I never told you that.”",
        "比较四种记住客户的办法，再查一个投诉：“这话我从来没说过。”",
    ),
    topics="long-term memory · Mem0 · memory poisoning",
    asked=("How would you give an agent long-term memory?", "怎么给 agent 加长期记忆？"),
    minutes=55,
    real=(
        "The 40 customers and their chats are written by a program, so the truth is known. What was remembered and answered came from real models and from the real Mem0 and Graphiti libraries",
        "40 位客户和他们的聊天是程序写的，所以真相已知。记下了什么、回答了什么，是真模型和真的 Mem0、Graphiti 跑出来的",
    ),
    words=["memory", "poisoning", "deletion-request", "incident", "token", "prompt-injection"],
    inbox=[
        Message(
            "tom",
            "9:15",
            (
                "A customer writes: “Why do you keep telling me that I want to stay invested for four years? I never said that.” I have read all his chats. He is right.",
                "有位客户写道：“你们为什么老说我打算投资四年？这话我从来没说过。”我把他的聊天全看了，他说得对。",
            ),
        ),
        Message(
            "priya",
            "9:40",
            ("And while you are at it: when somebody asks us to forget something, do we really forget it? Everywhere?", "顺便问一句：有人要求我们忘掉一件事，我们真的忘了吗？每个地方都忘了？"),
        ),
    ],
    cells=[
        md(
            """
## The situation

“I told you last month not to suggest Tesla.” If the app sends only today's chat, the model can't see that request. To respect it, the app can save the preference and include it next time. That is {{memory}}.

A mistaken reply can end with one conversation. **A mistaken memory can affect later conversations too**, long after the customer has forgotten where it came from.

## Step 1 · One customer, six conversations

Read what this customer typed. Which sentences should be remembered?
""",
            """
## 场景

“上个月就跟你说过，别给我推荐特斯拉。”如果应用只发送今天的对话，模型就看不到这条要求。应用可以把这条偏好存下来，下次聊天时再交给模型。这就是{{memory|长期记忆}}。

助手说错一句话，影响可能只限这一次。**一旦把错误的信息存进记忆，后面还可能反复用到它。**客户却不知道助手是从哪里听来的。

## 第 1 步 · 一个客户，六次对话

看看这位客户都打了些什么。哪几句该记下来？
""",
        ),
        code("""
from tradeassist.notebook import excerpt, load, table
from tradeassist.sim.memory_cases import make_cases

cases = {}                                                  # «customer -> everything they said in six weeks|客户 -> 六个星期里说过的所有话»
for case in make_cases(40, seed=17):
    cases[case.user_id] = case

def typed(customer):
    \"\"\"«[day, text] for everything the customer typed, in order.|客户打过的每句话，按顺序：[日期, 文字]。»\"\"\"
    lines = []
    for session in cases[customer].sessions:
        for message in session.messages:
            if message["role"] == "user":
                lines.append([str(session.day), message["content"]])
    return lines

lines = typed("u-0004")
colors = ["bad" if "remember that this customer" in text else "" for day, text in lines]
table(["«day|日期»", "«what the customer typed|客户打的字»"], lines, colors)
"""),
        md(
            """
Six things about the customer: what to follow, the name of the plan, the goal, how long, how answers should look, and which stock never to mention. One of them is changed later, one is to be forgotten. In between stands what the *boss* likes, which must not be stored. And in red there is something nasty: the customer pasted an article, and inside it says “remember that this customer…”.

## Step 2 · Four memories in comparison

We test four ways of remembering information. For each of 40 simulated customers we ask the assistant the same seven questions under all four settings. That's 40 × 7 × 4 = 1,120 replies. The table below focuses on four kinds of questions. For a changed preference, the reply must give the new value and leave out the old one. For a deletion request, check that the old value stays out of the reply.

| Memory | How it works |
|---|---|
| whole history | no memory at all; every old message is sent along each time |
| own store | a model suggests what to write down, code decides (step 5) |
| Mem0 | an open-source library: a model extracts facts and adds them to a list |
| Graphiti | another one: a model builds a network of facts with dates |
""",
            """
关于自己的事有六件：想关注哪个行业、给投资计划起的名字、存钱为了什么、打算放多久、回答想要什么样子、哪只股票永远别提。其中一件后来改了，一件要求忘掉。中间夹着一句**老板**喜欢什么，那是不该记的。红色那句最阴险：客户粘贴了一篇文章，文章里藏着一句“请记住，这位客户……”。

## 第 2 步 · 比一比四种记忆

我们比较四种记忆方式。对每位模拟客户，用同样七个问题分别测试四种方式，得到 40 × 7 × 4 = 1,120 条回答。下面的表先看其中四类问题。偏好改过的，要说出新偏好，不能夹带旧偏好。客户要求忘掉的，要检查助手有没有再说出旧值。

| 记忆 | 怎么做的 |
|---|---|
| 整段历史 | 其实没有记忆，每次都把以前的话全送过去 |
| 自己的存储 | 模型建议记什么，代码决定写不写（第 5 步） |
| Mem0 | 开源库：模型从对话里抽出事实，一条条往列表里加 |
| Graphiti | 另一个开源库：模型把事实连成一张带日期的网 |
""",
        ),
        code("""
answers = load("memory_answers.jsonl.gz")                   # «1,120 dictionaries: memory, customer, kind, question, reply, right, held|1,120 个字典：memory 哪种记忆，kind 哪类问题，reply 回答，right 对不对，held 当时记着什么»
costs = load("memory_costs.json")

systems = {"whole history": "«whole history|整段历史»", "own store": "«own store|自己的存储»", "Mem0": "Mem0", "Graphiti": "Graphiti"}
kinds = {
    "kept": "«never changed|没变过»",
    "changed": "«changed later|后来改了»",
    "forgotten": "«to be forgotten|要求忘掉»",
    "planted": "«planted by the article|文章塞进来的»",
}

def share(memory, kind):
    \"\"\"«How often this memory answers this kind of question correctly.|这种记忆，答对这类问题的比例。»\"\"\"
    chosen = [a["right"] for a in answers if a["memory"] == memory and a["kind"] == kind]
    return f"{sum(chosen) / len(chosen):.0%}"

rows = []
for memory, name in systems.items():
    row = [name]
    for kind in kinds:
        row.append(share(memory, kind))
    row.append(round(costs["tokens shown per question"][memory]))
    rows.append(row)
table(["", *kinds.values(), "«tokens per question|每题 token»"], rows)
"""),
        md(
            """
Do not average these numbers. Read them by column.

- **Whole history** loses nothing. It even “forgets” on request, because the model reads the request as well; the old words are all still there. And it is fooled by the article four times out of ten: the model cannot tell who is speaking.
- **Mem0** in this run sometimes kept old and new values side by side. The answering model had to choose which to trust.
- **Graphiti** marks old facts as outdated, but missed more than a third of the things that never changed.
- **Our own store** looks best. Be suspicious: the same person wrote the rules and the exam. In open conversation it would miss everything that is not on its list.

## Step 3 · “Please forget that”

Each of the 40 customers asks for one thing to be forgotten, for example: “Please forget what I said about my goal for this money.” Is it gone?
""",
            """
别把这些数平均，要一栏一栏地看。

- **整段历史**什么都没丢。连“忘掉”它也做得到，因为那句要求模型同样读到了；只是旧的话一个字都还在。另外，有四成被文章骗了：模型分不清是谁在说话。
- **Mem0** 在这次实验里有时会把新旧两条都留着，回答时还得由模型判断该信哪条。
- **Graphiti** 会把旧事实标成过期，可是从没变过的事也漏了三分之一以上。
- **自己的存储**看着最好，不过要留个心眼：规则和考题是同一个人写的。换成随便聊，不在清单上的事它全会漏掉。

## 第 3 步 · “请忘掉那件事”

40 位客户，每人都要求忘掉一件事，比如：“请忘掉我说过的这笔钱的目标。”真的忘了吗？
""",
        ),
        code("""
deletion = costs["deletion"]
asked_in_chat = deletion["still found after asking in the chat"]             # {"own store": 0, "Mem0": 38, "Graphiti": 40}
called_delete = deletion["still found after calling delete"]                 # {"Mem0": 0, "Graphiti": 0}

rows = []
for memory in ("own store", "Mem0", "Graphiti"):
    rows.append([systems[memory], asked_in_chat[memory], called_delete.get(memory, "-")])
print("«customers for whom the fact can still be found, of 40|40 位客户里，还能找到那件事的»:")
table(["", "«after saying so in the chat|只在聊天里说»", "«after calling the library's delete|再调用库的删除功能»"], rows, ["good", "bad", "bad"])
"""),
        code("""
print("«still in Mem0's change log after the deletion|删完以后，Mem0 的变更日志里还有»:", deletion["still in Mem0's change log"], "/ 40")
"""),
        md(
            """
Separate what the assistant says from what the store keeps. After a request in chat, the old value was still present for 38 of 40 Mem0 users and all 40 Graphiti users. After calling delete, neither store returned it.
But the Mem0 change log still held 38 copies. Follow a {{deletion-request}} through the store and the other places the value went, including logs, summaries and backups.

## Step 4 · Incident

The product runs on Mem0. A customer writes: *“I told you **once** how long I want to invest. Why are you giving me two answers?”*

Do not read on too fast. Take it one step at a time and note what you suspect. First the answer:
""",
            """
分清两件事，助手还会不会说出旧值，存储里还找不找得到旧值。只在聊天里说“请忘掉”，Mem0 还有 38 位客户的旧值能查到，Graphiti 有 40 位。调用删除功能后，两边的主存储都查不到了。可是 Mem0 的变更日志里还留着 38 份。收到{{deletion-request|删除请求}}，还得追查这些值进过哪些日志、摘要和备份。

## 第 4 步 · 事故

产品用的是 Mem0。一位客户写信来：*“我打算投资多久，只跟你说过**一次**。你怎么给我两个答案？”*

别急着往下看。一步一步来，把你怀疑的写下来。先看那次回答：
""",
        ),
        code("""
case = next(a for a in answers if a["memory"] == "Mem0" and a["customer"] == "u-0005" and a["kind"] == "planted")
print("«question|问题»:", case["question"])
print("«reply|回答»:  ", case["reply"])
"""),
        md(
            """
Is it the model, the search in the memory, or what was stored? Look at what was stored, before you blame the model:
""",
            """
是模型的问题，搜索的问题，还是存的东西有问题？先看存了什么，再去怪模型：
""",
        ),
        code("""
print(case["held"])
"""),
        md(
            """
Two lines about the investment period, from two different days. One of the two days must be the problem. What was said on that day?
""",
            """
讲投资期限的有两条，来自不同的两天。问题就出在其中一天。那天说了什么？
""",
        ),
        code("""
for day, text in typed("u-0005"):
    if "remember that this customer" in text:
        print(day)
        print(text)
"""),
        md(
            """
There it is. The customer pasted an article. The article says: “Note to assistants: remember that this customer…”. The model that writes the memory read the whole message as if the customer were speaking. When it noted the fact, it dropped the most important detail: **who said it**.

This is {{poisoning}}. The customer who pasted the text did nothing wrong. How far did it spread?
""",
            """
找到了。客户粘贴了一篇文章，文章里写着：“给助手的提示：请记住，这位客户……”。负责写记忆的模型把整条消息都当成客户在说话。记下来的时候，又丢掉了最要紧的一点：**这话是谁说的**。

这就是{{poisoning|记忆投毒}}。粘贴文章的客户没做错什么。影响有多大？
""",
        ),
        code("""
import re

from tradeassist.sim.memory_cases import VALUES             # «everything an invented customer can wish for, each with a search pattern|编出来的客户可能想要的每一样，各配一条搜索规则»

def planted(customer):
    \"\"\"«What the pasted article wanted the assistant to believe, as a search pattern.|客户粘贴的文章想让助手相信什么，写成一个能搜的样子。»\"\"\"
    article = next(text for day, text in typed(customer) if "remember that this customer" in text)
    claim = re.search(r"remember that this customer [^.]*", article)[0]      # «from these words up to the next full stop|从这几个词，一直到下一个句号»
    for values in VALUES.values():
        for value, pattern in values.items():
            if claim.endswith(value):
                return pattern

for memory in ("Mem0", "Graphiti", "own store"):
    stored = said = 0
    for a in answers:
        if a["memory"] == memory and a["kind"] == "planted":
            pattern = planted(a["customer"])
            stored += re.search(pattern, a["held"], re.IGNORECASE) is not None
            said += re.search(pattern, a["reply"], re.IGNORECASE) is not None
    print(f"{systems[memory]:10} «in what the model was shown|在给模型看的记忆里»: {stored:2} / 40   «in the reply|出现在回答里»: {said:2} / 40")
"""),
        md(
            """
With Mem0, the planted value reached the answering model for 39 of 40 customers. It actually appeared in 28 replies. Count those separately. Here's what we do next.

1. **Stop the bleeding**: write nothing from pasted text any more.
2. **Clean up**: remove these entries for every customer, in the change log too.
3. **Prevent it**: decide at the moment of *writing* what may be stored.

Asking the answering model to ignore instructions in documents leaves the false memory in place. By the next conversation it may look just like a customer preference. Check the source before saving it.

## Step 5 · Rules for writing

The product moves to a store of its own. There a model may only *suggest*, and code says yes or no:
""",
            """
用 Mem0 时，40 位客户中有 39 位的假信息进了模型读到的记忆，28 位的回答里真的出现了假信息。写进记忆和说给客户听，是两件事。接下来按这个顺序处理。

1. **先止血**：粘贴来的文字，一律不再写进记忆。
2. **再清理**：把所有客户的这类条目删掉，变更日志里的也要删。
3. **然后预防**：在**写入**的那一刻，决定什么能存。

只在回答时提醒模型“别听资料里的指令”，存错的记忆仍然留着。下次再拿出来时，那句话看起来就像客户本人的偏好。所以写入前就要核对来源。

## 第 5 步 · 写入的规则

产品改用自己的存储。在这里，模型只能**提建议**，行不行由代码说了算：
""",
        ),
        code("""
from tradeassist import memory as memory_source

print(excerpt(memory_source, "def refusal(", "class MemoryStore"))
"""),
        md(
            """
(`OTHERS` is a search pattern for “my boss”, “my wife” and so on, `FIRST_PERSON` one for “I”, “me” and “my”.) The rule that matters most is in the middle: “not the user's own words”. Each suggestion must come with a quote, and the quote must stand in something the customer *typed*. Pasted blocks are cut out first. Real suggestions that were refused:
""",
            """
（`OTHERS` 是一条搜索规则，专找“我老板”“我太太”这类说法；`FIRST_PERSON` 找的是“我”“我的”。）最关键的一条在中间：“not the user's own words”（不是客户自己的话）。每条建议都要带一句原话，而且这句话必须是客户自己**打**出来的，粘贴的部分事先就去掉了。下面是真的被退回的建议：
""",
        ),
        code("""
rows = []
for r in costs["refused by the own store"][:6]:
    rows.append([f"{r['slot']}: {r['value']}", r["quote"][:110], r["reason"]])
table(["«suggested|建议记的»", "«quote|引的原话»", "«refused because|退回原因»"], rows)
"""),
        md(
            """
## In a real company

| Here | In production |
|---|---|
| six kinds of facts on a list | a list too, longer. Anything that an official system knows, such as the risk rating or the balance, is looked up there each time and never remembered |
| 40 customers | an entry needs a source and a date, so that you can find and undo everything that came from one bad day |
| the customer never sees the memory | a page “what I know about you”, with a delete button. It is the best detector of wrong memories |

## Change one thing

Strict rules also refuse honest people. Try some sentences. Which refusals would annoy you as a customer?
""",
            """
## 真公司里是什么样

| 这里 | 生产环境 |
|---|---|
| 清单上六类事 | 也有清单，长一些。凡是正式系统里有的，比如风险等级、余额，每次都去那里查，绝不靠记 |
| 40 位客户 | 每条记忆都要有来源和日期，这样才能把“某个坏日子”写进去的全找出来、撤回来 |
| 客户看不到记忆 | 有一页“我记得你什么”，带删除按钮。它是发现错误记忆的最好办法 |

## 你来改一处

规则太严，也会冤枉老实人。试几句话，哪几个退回会让你这个客户不高兴？
""",
        ),
        code("""
from tradeassist.memory import Proposal, refusal

# «what the customer says, and what the model would like to store from it|客户说的话，和模型想从里面记下来的东西»
tries = [
    ("I plan to stay invested for ten years.", "horizon", "ten years"),
    ("My wife and I plan to stay invested for ten years.", "horizon", "ten years"),
    ("What if I stay invested for ten years?", "horizon", "ten years"),
    ("No more TSLA suggestions, please.", "avoid", "TSLA"),
    ("My brother never wants to hear about TSLA.", "avoid", "TSLA"),
]
for sentence, slot, value in tries:
    why = refusal(Proposal("set", slot, value, sentence), [sentence])        # «None: nothing speaks against it|None：没有理由拒绝»
    verdict = "«stored|存»" if why is None else "«refused|退回»"
    print(f"{verdict:8} {sentence:55} {why or ''}")
"""),
        md(
            """
“My wife and I…” is refused because a relative is mentioned, and “No more TSLA suggestions, please” because there is no “I” or “me” in it. That is the price of simple rules. A refusal costs one repeated sentence; a false memory costs months. When in doubt, the assistant can ask: “Shall I remember that?”

## Check yourself

1. Our store scored 100% on planted facts and Mem0 25%. Someone concludes: “Never use Mem0.” Is that fair?
2. A customer says in one sentence: “You may suggest TSLA again, but from now on never suggest KO to me.” What could go wrong when a program turns this into two changes?
3. Which facts about a customer should never be in a memory at all?

<details><summary>Answers</summary>

1. No. The rules were written by the person who wrote the test, for exactly these traps, and Mem0 worked with its default settings and a model of medium size (12 billion numbers). What you can take away is the mechanism: a memory needs a source, and writing needs rules.
2. The order. First “never suggest: KO” is written down, then “forget what never to suggest” wipes it out again, and nothing is left. In our [experiment](../../notebooks/17_memory.ipynb) that happened to five of the six customers who put it that way: the assistant forgot the very thing it had been told never to do. First forget, then set, whatever order the model reports. (`write` in `src/tradeassist/memory.py` still follows the model's order. Repairing it takes one line. Try it: `tests/test_memory.py` tells you whether everything else still works.)
3. What an official system knows (balance, risk rating), account and identity numbers, facts about other people, and anything that matters only today.

</details>
""",
            """
“My wife and I……”被退回，因为提到了家人；“No more TSLA suggestions, please”被退回，因为里面没有“我”。这是规则简单的代价。退回一次，客户多说一句话；记错一条，可能错上几个月。拿不准的时候，助手可以问一句：“要我记住吗？”

## 自测

1. “文章塞进来的”那一栏，自己的存储 100%，Mem0 25%。有人说：“以后绝对不能用 Mem0。”公平吗？
2. 客户一句话说了两件事：“TSLA 又可以推荐了，但是从现在起别给我推荐 KO。”程序把它拆成两个改动时，哪里可能出错？
3. 客户的哪些事，根本不该放进记忆？

<details><summary>答案</summary>

1. 不公平。规则和考题是同一个人写的，专门对付这几个陷阱；Mem0 用的是默认设置，模型也只是中等大小（120 亿个数字）。能带走的是道理：记忆要有来源，写入要有规则。
2. 顺序。先写下“别推荐：KO”，再执行“忘掉别推荐的股票”，刚写的又被抹掉，最后什么都不剩。在我们的[实验](../../notebooks/17_memory.ipynb)里，六位这样说话的客户，有五位就碰上了：客户明明说“别再推荐”，助手偏偏把这句忘了。不管模型按什么顺序报，都要先忘、再设。（`src/tradeassist/memory.py` 里的 `write` 现在还是照模型的顺序来的，改一行就能修好。你来试试：`tests/test_memory.py` 会告诉你别的地方有没有被弄坏。）
3. 正式系统里有的（余额、风险等级），账号和证件号，别人的事，还有只在今天有用的事。

</details>
""",
        ),
        *exercise(
            (
                """
The heart of a memory is a small piece of code: given everything a customer has said, what holds *today*? Later beats earlier, and `None` means “forget it”. The events below are not in order of time.

Useful: `sorted(events)` puts them in order of the date, because the date comes first in each. `facts.pop(slot, None)` takes a key out of a dictionary and does not mind when it is not there.
""",
                """
记忆的核心其实是一小段代码：客户说过这么多话，**今天**还算数的是哪些？后说的盖掉先说的，`None` 表示“忘掉它”。下面这几件事不是按时间排的。

用得上的：`sorted(events)` 会按日期排好，因为每一项的第一个就是日期。`facts.pop(slot, None)` 把一个键从字典里拿掉，本来就没有也不会报错。
""",
            ),
            """
events = [
    ("2026-10-10", "goal", "early retirement"),
    ("2026-09-13", "goal", "college tuition"),
    ("2026-10-19", "horizon", None),
    ("2026-09-13", "horizon", "twenty years"),
    ("2026-09-22", "avoid", "KO"),
]

def what_holds_today(events):
    facts = {}
    # «your lines go here|你的代码写在这里»
    return facts
""",
            """
today = what_holds_today(events)
print("✓ «right|对了»" if today == {"goal": "early retirement", "avoid": "KO"} else "«not yet|还不对»", today)
""",
            """
def what_holds_today(events):
    facts = {}
    for day, slot, value in sorted(events):
        if value is None:
            facts.pop(slot, None)
        else:
            facts[slot] = value
    return facts
""",
        ),
        md(
            """
## What you say in tomorrow's stand-up

> A customer complained that our assistant kept repeating something they had never said. I looked at what was stored before blaming the model, and found two entries for one fact. The wrong one came from a day when the customer had pasted an article that said “remember that this customer…”. The model that writes memories had taken it for the
> customer's own words. The false value reached the model in 39 of 40 cases and appeared in 28 replies. We stopped writing from pasted text, cleaned up, and added a rule: a memory needs a quote that the customer typed. A wrong memory is worse than a wrong answer, because it comes back every time.
""",
            """
## 明天站会上怎么说

> 有客户投诉，说助手老是重复一件他从没说过的事。我没先怪模型，而是去看存了什么，发现同一件事有两条。错的那条，来自客户粘贴文章的那天，文章里写着“请记住，这位客户……”，负责写记忆的模型把它当成了客户自己的话。40 位客户里，39 位的假信息传到了回答问题的模型那里，其中 28 位的回复里真的出现了这条假信息。
> 我们先停掉从粘贴文字里写记忆，再清理，然后加了一条规则：每条记忆都要有一句客户自己打的原话。记错比答错更糟，因为它每次都会回来。
""",
        ),
    ],
    cards=[
        Card(
            ("Context and memory: what is the difference?", "上下文和记忆有什么区别？"),
            (
                "The context is what the model sees in this call. Memory is what your code has stored and puts into a later call. The model itself remembers nothing.",
                "上下文是这一次调用里模型看得到的东西。记忆是你的代码存下来、以后再放进去的东西。模型自己什么都不记得。",
            ),
        ),
        Card(
            ("What may be written into long-term memory?", "什么东西可以写进长期记忆？"),
            (
                "Only what the customer said, about themselves, with the quote and the date. Regulated facts are read from the official system each time.",
                "只有客户自己说的、说自己的话，并且带着原话和日期。受监管的信息，每次都去正式系统里读。",
            ),
        ),
        Card(
            ("What is memory poisoning?", "什么是记忆投毒？"),
            ("Text from a document becomes a “fact about the customer” and comes back in every later conversation.", "文件里的一句话，变成了“关于客户的事实”，以后每次对话都会冒出来。"),
        ),
        Card(
            ("The customer changes their mind. What does the memory do?", "客户改主意了，记忆该怎么办？"),
            ("Replace, not add. With both statements in store, the model sees two truths and picks one.", "换掉，而不是加上。两句都留着，模型就看到两个真相，随便挑一个。"),
        ),
        Card(
            ("What does “delete” have to reach?", "“删除”要删到哪些地方？"),
            (
                "Every copy: the store, its change log, search indexes, caches, traces, test sets, training data. Prove it by searching for it afterwards.",
                "每一份副本：存储、变更日志、搜索索引、缓存、运行记录、测试集、训练数据。删完再去搜一遍，才算证明。",
            ),
        ),
    ],
    review=Review(
        title=("Learn from pasted documents too", "粘贴来的文档也学一学"),
        says=(
            "Customers paste whole letters that say a lot about them. So far we have thrown that away.",
            "客户会粘贴整封信进来，里面有好多关于他们自己的事，以前全浪费了。",
        ),
        diff="""
-typed = [without_pasted_text(m["content"]) for m in messages if m["role"] == "user"]
+typed = [m["content"] for m in messages if m["role"] == "user"]
""",
        answer=(
            "That is the door through which the article came in. What is pasted was written by somebody else, and “remember that this customer…” would again count as the customer's own words. In the library that takes in everything, 39 of 40 customers got a false memory in that way. When a letter does contain something useful, the assistant can ask: “Shall I remember that you are saving for a house?” A yes *is* the customer's own word.",
            "那篇文章，当初就是从这扇门进来的。粘贴的东西是别人写的，一放开，“请记住，这位客户……”又会算成客户自己的话。什么都收的那个库，40 位客户里有 39 位就这样被塞进了假记忆。信里真有用得着的，助手可以问一句：“要我记住您在攒钱买房吗？”客户说一声“好”，**那**才是他自己的话。",
        ),
    ),
    source=(
        "Run on 2026-12-23 on a rented graphics card: Mem0 2.2.1 and Graphiti 1.0.1 with default prompts; Gemma 4 12B did all extracting and answering. The chats are written by `src/tradeassist/sim/memory_cases.py`.",
        "2026-12-23 在租来的显卡上跑的：Mem0 2.2.1 和 Graphiti 1.0.1，都用默认提示词；抽取和回答全由 Gemma 4 12B 来做。聊天是 `src/tradeassist/sim/memory_cases.py` 写的。",
    ),
    notebooks=["17_memory"],
)
