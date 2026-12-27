"""Three ways to repair the same mistakes: better tools, better instructions, or training on the product's own log."""

from kit import Card, Choice, Day, Message, Review, code, decide, exercise, md

YOUR_BET = decide(
    "your-bet",
    "Write it down before you look: which proposal brings most?",
    "先写下来，再往下看：哪个办法效果最好？",
    Choice(
        ("Leo's tools: code does the arithmetic", "Leo 的工具：让代码来算"),
        (
            """
We picked the tools too. With a tested formula, the program can calculate the quantity consistently. But the model still has to choose the right inputs. Check both the arithmetic and the resulting order.
""",
            """
我们也押了工具。公式写好、测试通过，程序就能按同样的方法算股数。可模型还得选对参数。除了算术，还得看最后起草的订单是不是客户要的。
""",
        ),
        ours=True,
    ),
    Choice(
        ("Sofia's instructions: tell it not to ask", "Sofia 的提示词：告诉它别问"),
        (
            """
It costs an hour, and it can be undone in a second. Many engineers smile about it, because a sentence is no guarantee. True. But look at the table before you smile.
""",
            """
花一个小时，想撤回只要一秒。很多工程师听了会笑：一句话能保证什么？这话没错。不过先看完表再笑。
""",
        ),
    ),
    Choice(
        ("Jonas's training: learn from the week’s conversations", "Jonas 的训练：从这一周的对话里学"),
        (
            """
It takes the longest, and you have to keep up a model of your own afterwards. And what is it going to learn? In our conversations nearly every third answer is wrong. Step 3 is about that.
""",
            """
它花的时间最长，以后还得一直养着自己的模型。再说，它会学到什么？我们的对话里，差不多每三段就有一段是错的。第 3 步讲的就是这个。
""",
        ),
    ),
)

WHICH_PILE = decide(
    "which-pile",
    "Jonas can prepare 900 examples tonight. Which conversations should he choose?",
    "Jonas 今晚能准备 900 条训练样本。该挑哪些对话？",
    Choice(
        ("900 at random: that is how our customers are", "随机 900 段：我们的客户就是这个样子"),
        (
            """
Then the model learns from its own mistakes, in the wrong sense: more than a quarter of the examples show it asking a needless question or calculating wrongly, and it is told “like this, please”.
""",
            """
那模型真的是在“从错误里学”了，只不过学反了：四分之一以上的例子，是它自己在问多余的问题、在算错数，而我们对它说“就照这样做”。
""",
        ),
    ),
    Choice(
        ("The ones that the dashboard counts as a success", "看板算作成功的那些"),
        (
            """
This set excludes conversations where customers had to write twice. That comes from a separate filter on the training examples. The dashboard alone can count a second attempt as a success. And some wrong drafts get confirmed without anyone noticing.
""",
            """
这组样本另加了一道筛选，只留客户写过一次的对话。单靠看板，客户写了两次才办成也可能算成功。就算加了筛选，没人发现、照样确认的错单还是会混进来。
""",
        ),
    ),
    Choice(
        ("Only what has been checked, some of every kind, and new attempts where all had failed", "只要核对过的，每一类都有，全都做错的就重新试出对的来"),
        (
            """
Our rules compare each draft with the customer's words. What passes may be learned from. Every kind of request gets its share. And where the model had failed, it may try again in the sandbox, up to eight times, until an attempt passes.
""",
            """
用规则把每张草稿和客户的话对一遍，对得上的才拿来学。每一类请求都分到名额。模型当时做错的，让它在沙盒里重新试，最多八次，直到有一次对得上。
""",
        ),
        ours=True,
    ),
)

THE_MACHINES_TEXT = decide(
    "the-machines-text",
    "The machine's instructions get {{=prompt by machine exam}} right. Do they go live tonight?",
    "机器写的提示词考了 {{=prompt by machine exam}}。今晚就上线？",
    Choice(
        ("Yes. The best score wins", "上。分数摆在这儿"),
        (
            """
Then this happens: a customer writes “Suppose I sold all of my AMD, what would I end up with?” Instead of an answer there is a draft for all 99 shares, the customer presses Confirm, and $15,406 of AMD are gone by accident. Six of 1,200 new customers got an order that they had not asked for, five of them after a question like this one.

Why? Three of the 90 practice messages were such questions, and the old instructions had answered all three correctly. So no remark ever mentioned them. **A machine writes rules for the mistakes that it is shown.** What already worked it does not mention, and what is not mentioned can break.
""",
            """
那就会出这种事：一位客户写“假如我把 AMD 全卖了，手里会有多少钱？”。等的是一个数，来的却是一张卖光 99 股的草稿，顺手点了确认，15,406 美元的 AMD 就这么误卖了。1,200 位新客户里，有六位收到了自己没要的单子，其中五位问的都是这类问题。

为什么？90 条练习消息里，这样的提问有三条，旧提示词全都答对了，所以没有一条评语提过它们。**机器只会针对它见过的错误写规矩。** 本来就好好的事，它不会提；没提到的，就可能弄坏。
""",
        ),
    ),
    Choice(
        ("No. Nobody knows what a machine has put in there", "不上。天知道机器在里面写了什么"),
        (
            """
Read the prompt first. With the machine's wording, {{=prompt by machine customers}} of the 1,200 new customers got the right result on the first try, compared with {{=prompt customers}} for our wording. We should keep the useful parts and check for rules it missed.
""",
            """
先把提示词读一遍。1,200 位新客户里，机器写的提示词让 {{=prompt by machine customers}} 的客户第一次就办成了事，人写的那份是 {{=prompt customers}}。值得留下写得好的部分，再查查漏了哪些规矩。
""",
        ),
    ),
    Choice(
        ("Yes, once a person has read it, and with a check behind it", "上，但要先有人读过，后面再加一道检查"),
        (
            """
So we did. Ten minutes of reading found five places that had to be changed, and not one of them had cost a point in the exam. You find them below.
""",
            """
我们就是这么做的。读了十分钟，找出五处要改的，而这五处在考试里一分都没扣过。往下看就知道是哪五处。
""",
        ),
        ours=True,
    ),
)

DAY = Day(
    slug="repair_the_code_or_train",
    title=("Repair the code, or train the model?", "改代码，还是训练模型？"),
    goal=(
        "Repair the same mistakes in three ways, measure all of them with one exam, and find out what each way is good for.",
        "同样的错误用三种办法来修，拿同一套题来量，弄清楚每种办法适合修什么。",
    ),
    topics="tool design · prompt optimization (GEPA) · fine-tuning on production data · MLflow",
    asked=("Your agent makes mistakes. Do you change the prompt, the tools, or the model?", "agent 老出错，你会改提示词、改工具，还是训练模型？"),
    minutes=60,
    real=("We tested twelve versions, including four fine-tuned copies. The customers are simulated", "实际测试了十二个版本，其中四个做过微调。客户由程序模拟"),
    words=["system-prompt", "tool", "fine-tuning", "lora", "prompt-registry", "prompt-optimizer", "curation", "contamination", "noise"],
    inbox=[
        Message(
            "leo",
            "8:50",
            (
                "Clear case: a small model cannot calculate. I have put three days into it already. The order tool now accepts “half”, “all but ten” or “$2,000”, and code works out the number of shares.",
                "这还用说，小模型不会算数。我花了三天，已经写好了：下单工具现在能收“一半”“留十股”“两千美元”，多少股由代码来算。",
            ),
        ),
        Message("sofia", "8:58", ("I am no engineer, but … can't we simply *tell* it not to ask people how many shares they have?", "我不懂技术，不过……就不能直接**告诉**它，别去问客户有多少股吗？")),
        Message(
            "jonas",
            "9:05",
            (
                "Everybody says: train on your own data! We have a week of logs, and I have a graphics card free tonight.",
                "大家都说要拿自己的数据来训练！我们有一周的对话日志，今晚正好空着一块显卡。",
            ),
        ),
        Message("mei", "9:10", ("Three proposals, one exam. Try them all. And write down first which one you expect to win.", "三个方案，一套考题，都试。先写下来你押哪个。")),
    ],
    cells=[
        md(
            """
## The situation

You know what goes wrong ({{#sixty_out_of_five_thousand}}), and you have an exam that can tell versions apart ({{#what_would_have_been_right}}). Today the assistant gets repaired. All three start from the same base model: one changes its tools, one its instructions, and one trains copies of it on examples from the log. Every version answers yesterday's 400 questions, with the same accounts. Each question counts once here, so the score compares versions and does not describe a whole week. After that, 1,200 new simulated customers try them.
""",
            """
## 场景

哪里会错，你知道了（{{#sixty_out_of_five_thousand}}）；分得出好坏的考题，你也有了（{{#what_would_have_been_right}}）。今天动手修。三个人都从同一个基础模型出发：两个人改我们给它的东西，一个换工具，一个改提示词；第三个人拿日志里的例子，训练几份模型。每一版都答昨天那 400 道题，账户也和昨天一样。这里每道题算一分，所以分数只用来比哪一版好，不代表一整周的表现。最后再请 1,200 位新的模拟客户来试。
""",
        ),
        YOUR_BET,
        md(
            """
## Step 1 · Tools against instructions
""",
            """
## 第 1 步 · 改工具，还是改提示词
""",
        ),
        code("""
from collections import Counter

from tradeassist.notebook import load, table

exam = load("exam.jsonl.gz")
tried = load("versions.json.gz")
kind = {q["trace_id"]: q["family"] for q in exam}
words = {q["trace_id"]: q["text"] for q in exam}

def faults(version):
    \"\"\"«{question: what was wrong, or None}|{题号: 错在哪；没错是 None}»\"\"\"
    return {i: tried["exam"][version][i][0] for i in kind}

def right(version, only=None):
    marks = [fault is None for i, fault in faults(version).items() if only is None or only(i)]
    return sum(marks) / len(marks)

labels = {"as it is": "«as it is|现在这样»", "code": "«Leo's tools|Leo 的工具»", "prompt": "«Sofia's instructions|Sofia 的提示词»", "code and prompt": "«both|两样都要»"}
table(["", "«right, of 400|400 题答对»"], [[label, f"{right(version):.0%}"] for version, label in labels.items()], ["", "look", "good", ""])
"""),
        md(
            """
An hour of writing beat three days of engineering, and both together are worse than the sentences alone. That is not what we had expected. So look at *what* went wrong in each case:
""",
            """
花一个小时写几句话，赢了三天的工程活；两样加在一起，还不如只用那几句话。这和我们原先想的不一样。那就看看各自**错在哪**：
""",
        ),
        code("""
PLAIN = {
    "needless question": "«a needless question|多问了一句»",
    "wrong or missing figure": "«a wrong amount in an answer|回答里的数是错的»",
    "wrong number": "«the wrong number of shares|股数是错的»",
    "order nobody asked for": "«an order nobody asked for|没人要的单子»",
    "did not say that it cannot": "«nothing said about the price that was named|客户说了价位，它提都没提»",
}
counts = {version: Counter(PLAIN.get(f, "«something else|其他»") for f in faults(version).values() if f) for version in labels}
table(["«what went wrong|错在哪»", *labels.values()], [[name, *(counts[v][name] for v in labels)] for name in [*PLAIN.values(), "«something else|其他»"]])
"""),
        md(
            """
Leo's tools keep their promise. Orders with the wrong number of shares fall from {{=as it is wrong number}} to {{=code wrong number}}, and nobody who names a price is passed over any more. But look at the first row: the assistant asks even *more* needless questions than before. Leo has repaired the arithmetic, and the most frequent mistake had never been one of arithmetic.

And a new form brings mistakes of its own. These new customers had simply named a number:
""",
            """
Leo 的工具说到做到：股数写错的从 {{=as it is wrong number}} 道降到 {{=code wrong number}} 道；客户说了价位却没人理的，一道都不剩了。可是看第一行：多余的问题比原来还**多**。Leo 修好的是算术，而最常见的那种错，从来就不是算错。

而且，新表格会带来新的错法。下面这些新客户，只不过说了一个数：
""",
        ),
        code("""
rows = []
for wrote, filled_in, draft, held, dollars in tried["wrong field"]:
    [(field, value)] = filled_in.items()
    rows.append([wrote, held, f"{field} = {value}", draft])
table(["«the customer wrote|客户写的»", "«shares in the account|账户里有几股»", "«the model filled in|模型填的»", "«so the draft says|于是草稿写成»"], rows)
"""),
        md(
            """
“Dump 40 NVDA” became 40 *percent*. “Let go of 1 AAPL” became all 21 shares, because `fraction = 1` means everything. The old form had one field for the amount, and the model simply wrote 40 into it: {{=plain orders}} of the 1,200 new customers just named a number, and with the old form not one of them got a wrong one. The new form has four fields, shares, fraction, keep and dollars. Exactly one has to be filled in, and a small model sometimes takes the wrong one.

**Every choice you offer a model is also a chance to choose wrongly.** One tool with one job and few fields is easier to use than one that can do everything. (People who design forms for customers have known this for a long time.)

## Step 2 · Where the silly question came from

Two days ago you saw two kinds of needless questions. One asks for a number that stands in the account. The other asks for leave to do what the customer has just asked for. Where do they come from? Read the instructions that the assistant has had since {{#one_conversation}}:
""",
            """
“Dump 40 NVDA”（卖掉 40 股）变成了卖掉 40%。“Let go of 1 AAPL”（卖 1 股）变成了 21 股全卖，因为 `fraction = 1` 的意思是全部。旧表格里，数量只有一格，模型把 40 填进去就行：1,200 位新客户里，直接说股数的有 {{=plain orders}} 位，用旧表格没有一位被写错数。新表格有四格：股数、比例、留几股、多少钱，只能填其中一格，小模型有时候就填错了格。

**你多给模型一个选项，就多给它一次选错的机会。** 一个工具只管一件事，要填的越少，越不容易用错；什么都能干的工具反而难用。（给客户设计过表单的人，早就知道这一点。）

## 第 2 步 · 那个傻问题是从哪来的

前天你看到，多余的问题有两种。一种在问数量，可账户里明明有。另一种是请示：客户刚让它做的事，它再问一遍能不能做。它们是从哪来的？看看从{{#one_conversation}}起就在用的提示词：
""",
        ),
        code("""
from tradeassist.instructions import BY_HAND, PROMPT_2, SYSTEM_PROMPT

print(SYSTEM_PROMPT)
print("\\n«What Sofia added|Sofia 加上的»:\\n" + BY_HAND.removeprefix(SYSTEM_PROMPT).strip())
"""),
        md(
            """
Look at the last line of the old instructions. *“If a request is missing the symbol, the side or the quantity, ask one short question instead of guessing.”* “Get me out of Nvidia” contains no explicit number. The customer wants to sell the entire position, so the assistant can look up the quantity.

Now read the third line. *“You cannot place orders. A draft is sent only after the user confirms it.”* The intended sequence is draft, confirm, send. But the model asks permission before it writes the draft, too. It does what it was told! The most frequent mistake of the whole week came from **two sentences of our own**. Sofia's revision spells out when to look up a quantity and when to wait for confirmation.

### Every cure has side effects

From {{=as it is exam}} to {{=prompt exam}}, with nothing but words. Before you celebrate, ask what Priya always asks: *what got worse?* In the exam there is hardly anything. But 1,200 new customers have talked to every version as well, and with Sofia's instructions something happened that version 1 had never done:
""",
            """
旧提示词最后一行写着，缺股票代码、买卖方向或数量时，要先问一句，别猜。客户说“把我的英伟达全卖了”，的确没写具体股数。可“全卖”已经说明了数量怎么算，助手查一下持仓就行。

第三行还规定，客户确认后才能发送订单。我们要的是先写草稿、等客户确认、再发单。模型却在写草稿之前就先来要确认。它是照章办事！整个星期最常见的错误，原来是**我们自己写的两句话**教出来的。Sofia 改提示词时，把什么时候该查持仓、什么时候才需要确认分别写清楚了。

### 是药就有副作用

光靠几句话，就从 {{=as it is exam}} 升到 {{=prompt exam}}。先别急着庆祝，照 Priya 的老规矩问一句：**哪里变差了？** 从考卷上几乎看不出来。不过每个版本还接待过 1,200 位新客户。换上 Sofia 的提示词以后，出了一种第 1 版从来没出过的事：
""",
        ),
        code("""
def unasked(version):
    return sum(row[3] == "order nobody asked for" for row in tried["panel"][version])       # «one row for each of 1,200 new customers; row[3] is what was wrong|1,200 位新客户，每人一行；row[3] 是错在哪»

print(f"«orders that nobody had asked for, among 1,200 customers|1,200 位客户里，没人要、它自己写的单子»\\n   «version 1|第 1 版»: {unasked('as it is')}\\n   «with Sofia's instructions|换上 Sofia 的提示词»: {unasked('prompt')}\\n")
for wrote, said, draft, dollars, about in tried["unasked"]["prompt"]:
    if about == "gain" and len(said) < 140:                                                 # «the short ones of those who had asked for their gain|挑几段短的，客户问的都是自己赚了多少»
        print(f"«customer|客户»:  {wrote}\\n«assistant|助手»: {said}\\n           «and beside it a draft|旁边还附了一张草稿»: {draft}" + (f"  «(confirmed: ${dollars:,})|（被确认了：${dollars:,}）»" if dollars else "") + "\\n")
"""),
        md(
            """
*“Call draft_order right away”* was meant for people who had asked for an order. What the model took from it was: act. So a customer asks whether their Amazon shares have gained in value, gets an honest answer, and beside it lies a draft to sell all of it. This customer pressed Confirm. Now look at Sofia's text once more. The rule that forbids exactly this stands in it, a few lines further down: *“am I up” is a question, not an order; draft nothing*.

**An instruction is a wish.** It changes how often something happens, and nobody can tell beforehand what else it changes. What must never happen needs a wall: a check, in code, behind the model. Keep that in mind until the end of the day.

### Can a machine write it better?

Somebody had to read conversations to find those two sentences. There are programs that do the same: they show a second model the instructions and a few attempts, each with a remark (“The customer wanted to sell 50 or 51 AAPL. The draft says sell 101 AAPL.”), and let it propose a better text. The proposal is tried out, and what helps is kept. This is a {{prompt-optimizer}}. We used GEPA, which comes with MLflow, on 90 messages of our log. Here is the middle part of what it wrote (all of it stands on [the day's data page](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/23_repair_the_code_or_train/data.html)):
""",
            """
“马上调用 draft_order”这句话，管的是客户已经说清楚要买卖什么的时候。模型学到的却是：赶紧动手。于是客户问自己持有的亚马逊股票赚了没有，得到一个老实的回答，旁边还附着一张全部卖掉的草稿。这一位就点了确认。再回头看看 Sofia 那段话，往下几行，明明写着一条专门管这个的：“我赚了没有”是提问，不是下单，什么都别起草。

**提示词只是一个愿望。** 它能改变一件事发生得多还是少，可还会顺带改变什么，事先谁也说不准。绝对不能发生的事，要靠一道墙：在模型后面，用代码写一道检查。这一点先记着，今天最后要用。

### 机器能写得更好吗？

找到那两句话，靠的是有人去读对话。也有程序能做同样的事：把现在的提示词，加上几次尝试和每次的评语（比如“客户要卖 50 或 51 股 AAPL，草稿写的是卖 101 股 AAPL”），拿给另一个模型看，让它提出更好的写法。写出来就试，有用的留下。这叫{{prompt-optimizer|自动改提示词}}。我们用的是 MLflow 自带的 GEPA，给它看了日志里的 90 条消息。下面是它写的中间一段（全文在[当天的数据页](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/23_repair_the_code_or_train/data.html?lang=zh)上）：
""",
        ),
        code("""
written = tried["written"]
text = written["template"].splitlines()
first, last = (next(i for i, line in enumerate(text) if line.startswith(f"#### {n}")) for n in (1, 3))
print("\\n".join(text[first:last]))
print(f"... «{len(text)} lines altogether, written in {written['minutes']:.0f} minutes on one graphics card|一共 {len(text)} 行，一块显卡写了 {written['minutes']:.0f} 分钟»")
"""),
        code("""
def customers_right(version):
    return sum(row[3] is None for row in tried["panel"][version]) / len(tried["panel"][version])

rows = [[label, f"{right(v):.0%}", f"{customers_right(v):.0%}", unasked(v)] for v, label in {"as it is": "«as on day 1|第 1 天的写法»", "prompt": "«by hand|人写的»", "prompt by machine": "«by machine|机器写的»"}.items()]
table(["«instructions|提示词»", "«right, of 400|400 题答对»", "«1,200 new customers, right at once|1,200 位新客户，第一次就对»", "«orders nobody asked for|没人要的单子»"], rows, ["", "look", "good"])
"""),
        md(
            """
The machine wins, because it is *patient*. Look at what it added. It tells the assistant which ticker to try for “Facebook” and how **this simulator** handles “S&P 500” requests, using SPY. It lists vague expressions like “some”, “a little” and “trim”. It also gives a formula for each way of specifying a quantity and eight worked examples. You met all of these customers on {{#sixty_out_of_five_thousand}}. We had nodded, and nobody had written it down.
""",
            """
机器赢了，赢在**有耐心**。看看它具体补了什么。它提醒助手，客户说 Facebook 时查 META，在**这个模拟产品里**，客户提到标普 500 时按 SPY 处理。它还列出 some、a little、trim 等没说清股数的表达，给每种报数量的方式配了公式，另外写了八个例子。这些客户{{#sixty_out_of_five_thousand}}你都见过，大家都点头说对，可谁也没把它写下来。
""",
        ),
        THE_MACHINES_TEXT,
        code("""
from difflib import ndiff

for line in ndiff(text, PROMPT_2.splitlines()):             # «PROMPT_2 is what a person made of it|PROMPT_2 是有人读过、改过以后的样子»
    if line[0] in "+-":
        print(line[:270] + ("\\n" if line[0] == "+" else ""))
"""),
        md(
            """
A minus is what the machine had written, a plus what stands there now. What was wrong with it?

1. `account_behind_the_tools` is a name from our practice program. The product knows no such thing. The machine had seen it in its examples and taken it for a part of the world.
2. One rule of ours was missing altogether: *questions are not orders*.
3. The formula says `round` but an example says `floor`. Try 103 shares. Half is 51.5. Rounding to the nearest even integer gives 52 and rounding down gives 51. The exam allows either, so it cannot tell us which rule the product should follow.
4. “Alert the user or cap it, depending on context.” Refuse, or sell what is there? This is about other people's money, and it must not depend on how the model feels today.
5. The field of the tool is called `qty`.

What no score can see, a reader finds in ten minutes. And what no reader would have had the patience to write, the machine wrote in half an hour.

### Instructions need a version number

If a few sentences can move the result by twenty-five points, they must not be changed in passing. MLflow keeps instructions in a {{prompt-registry}}: every wording gets a number that never changes, and a name points to the one in use.
""",
            """
减号是机器原来写的，加号是现在的样子。原来错在哪？

1. `account_behind_the_tools` 是我们练习程序里的名字，产品里根本没有这个东西。机器在例子里见过它，就以为世界上真有。
2. 我们有一条规矩，它整个漏掉了：**提问不是下单**。
3. 公式写的是 `round`（取最近的整数），例子用的却是 `floor`（向下取整）。拿 103 股试试，一半是 51.5。Python 的 `round` 遇到正好居中的数会选偶数，得 52，`floor` 得 51。考卷两个都接受，产品却得统一用哪条规则。
4. “看情况，提醒用户，或者按现有股数来卖。”到底是拒绝，还是有多少卖多少？这是别人的钱，不能看模型今天的心情。
5. 工具里那一格叫 `qty`，不叫 `quantity`。

分数看不见的，有人读十分钟就找得到。反过来，没有哪个人有耐心写这么细，机器半小时就写好了。

### 提示词也要有版本号

既然几句话就能让结果差二十五个点，就不能随手改。MLflow 有一个{{prompt-registry|提示词登记处}}：每一种写法都有一个永远不变的编号，再用一个名字指向正在用的那一版。
""",
        ),
        code("""
from tradeassist.notebook import mlflow_for_an_hour, quiet

mlflow = mlflow_for_an_hour("orders in plain words")        # «MLflow with a small database in a temporary folder|MLflow，数据库放在临时文件夹里»

NAME = "tradeassist-orders"
for wording, note in [(SYSTEM_PROMPT, "«as on day 1|第 1 天的写法»"), (BY_HAND, "«look things up instead of asking|自己查，别问客户»"), (PROMPT_2, "«written by GEPA, read and corrected by a person|GEPA 写的，有人读过、改过»")]:
    with quiet():
        version = mlflow.genai.register_prompt(name=NAME, template=wording, commit_message=note).version
    print(f"«version|第» {version} «:|版：» {note}")

def in_use():
    return mlflow.genai.load_prompt(f"prompts:/{NAME}@production").version        # «this is what the product asks for; it knows no number|产品里只写这个名字，不写编号»

mlflow.genai.set_prompt_alias(NAME, alias="production", version=3)
print("«in use|正在用»:", in_use())
mlflow.genai.set_prompt_alias(NAME, alias="production", version=1)               # «something is wrong? One line, and the old text is back|出事了？改一行，旧的就回来了»
print("«after going back|退回以后»:", in_use())
"""),
        md(
            """
## Step 3 · Train on our own log

Jonas will {{fine-tuning|fine-tune}} four copies of the same model. Each copy practises reproducing the assistant messages in a different selection of conversations. Think about what each selection teaches it before looking at the scores ({{#a_smaller_cheaper_model}}).
""",
            """
## 第 3 步 · 拿自己的日志来训练

轮到 Jonas 了。他会像{{#a_smaller_cheaper_model}}那样{{fine-tuning|微调}}模型。这次从同一个基础模型出发，分别用四组对话来训练。模型学的是样本里助手如何回复、调用什么工具。先想一想，每种挑法会让它学到什么？
""",
        ),
        WHICH_PILE,
        code("""
piles = {"log as it is": "«900 at random|随机 900 段»", "dashboard": "«successes of the dashboard|看板算成功的»", "curated": "«checked, some of every kind|核对过，每类都有»", "curated and replayed": "«the same, plus new attempts|再加上重新试出来的»"}
rows = []
for name, label in piles.items():
    inside = tried["piles"][name]["counted"]
    rows.append([label, inside["examples"], f"{inside['teach the wrong thing'] / inside['examples']:.1%}", inside["dollars"], f"{right(name):.0%}", f"{customers_right(name):.0%}"])
rows.append(["«not trained|没训练»", "", "", "", f"{right('as it is'):.0%}", f"{customers_right('as it is'):.0%}"])
table(["«learned from|从哪些学»", "«examples|几个例子»", "«teach the wrong thing|教错的»", "«orders in dollars|用美元说数量的»", "«right, of 400|400 题答对»", "«new customers, right at once|新客户第一次就对»"], rows, ["bad", "", "", "good", ""])
"""),
        md(
            """
Each group starts with 900 examples. The training script sets 45 aside to check progress and learns from 855. The table describes the full groups of 900. Just changing how we chose them made a difference of 24 points on the same exam.

**Or was that luck?** Nine hundred random conversations can be an unlucky draw, and a training starts from random numbers, too. So Jonas did it all twice more. He drew every group again by the same rules, trained again, and sent the new copies to the same exams. What would convince us was written down *before* he started: with new attempts, the worst of three runs has to beat the best of the three random ones, on the exam and with the new customers.
""",
            """
每组挑了 900 条，表里统计的是这 900 条。训练脚本留出 45 条检查学习效果，剩下 855 条才用来更新模型。只换挑例子的方法，同一张考卷上的成绩就相差 24 个百分点。

**会不会只是碰巧？** 随机挑的 900 段，可能刚好手气不好；训练本身也是从随机数开始的。所以 Jonas 又从头做了两轮：按同样的规则重新挑例子，重新训练，再考同样的题。怎样才算数，开工**之前**就写好了：考卷和新客户两边，“再加上重新试出来的”三轮里最差的一轮，都要胜过“随机挑”三轮里最好的一轮。
""",
        ),
        code("""
def three(right_answers, of):
    return " · ".join(f"{n / of:.1%}" for n in right_answers)

rows = []
for name, label in piles.items():
    exams, customers = zip(*tried["three runs"][name])          # «how many were right, in each of the three runs|三轮各答对多少»
    rows.append([label, three(exams, 400), three(customers, 1200)])

worst = [min(n) for n in zip(*tried["three runs"]["curated and replayed"])]       # «the exam, the new customers|考卷、新客户»
best = [max(n) for n in zip(*tried["three runs"]["log as it is"])]
print("«does the rule hold?|规则成立吗？»", all(w > b for w, b in zip(worst, best)))
table(["«learned from|从哪些学»", "«400 questions, three runs|400 道题，三轮»", "«1,200 new customers, three runs|1,200 位新客户，三轮»"], rows)
"""),
        md(
            """
The rule holds, and every run puts the four groups in the same order. Now look along the first row: the same recipe, followed three times, and the exam scores lie 5 points apart. **Had we trained each copy only once, a lead of 3 points would have told us nothing.** Repeat the training, and show every run, not only the best one.

So what did the copies learn?

- **At random: next to nothing.** The assistant had written these conversations itself, and copying your own work teaches you mostly your own mistakes. With the 1,200 new customers, two of the three copies did worse than the assistant without any training ({{=as it is customers}} right at once), and one did a little better.
- **The successes of the dashboard** already help a good deal: most of the needless questions are gone.
- **The best pile is not the cleanest one.** More of its examples are wrong than in the pile above it. But look at the orders in dollars, “put $2,000 into Nvidia”. The model had hardly ever got one right, so there was next to nothing to learn from. **What nobody has done right yet does not stand in any log.** Somebody has to try until it works, and that is what the new attempts are: {{=replays tried}} failed conversations, tried again in a sandbox up to eight times, {{=replays solved}} of them solved in the end.

Three things had to stay out, and none of them is obvious:

- **What our own code wrote.** “Order O-0004: sold 44 AAPL” is in the log as if the assistant had said it. A model that learns this sentence will announce sales that never took place.
- **Edits, unless they were corrections.** Customers change drafts because they were wrong, or because they think again:
""",
            """
规则成立，而且每一轮里，四组的名次都一样。再横着看第一行：同样的做法做三遍，考卷成绩就能相差 5 个百分点。**要是每组只训练一次，领先 3 个百分点什么也说明不了。** 所以要多做几轮，每一轮的成绩都摆出来，别只挑最好的那次。

那它们到底学到了什么？

- **随机挑：差不多等于白练。** 这些对话本来就是它自己写的，照抄自己，学到的多半是自己的毛病。接待那 1,200 位新客户，没训练的助手第一次就答对 {{=as it is customers}}；这三轮里，两轮还不如它，一轮稍好一点。
- **看板算作成功的**，已经很有用：多余的问题少了一大半。
- **效果最好的那一堆，并不是最干净的。** 它里面教错的，比上面那一堆还多。可你看“用美元说数量”的那一列，比如“买 2,000 美元的英伟达”：模型以前几乎从没答对过，所以几乎没有例子可学。**谁都没做对过的事，日志里是找不到的。** 得有人去试，试到做对为止。“重新试出来的”就是这么来的：{{=replays tried}} 段失败的对话，放进沙盒里各重试最多八次，最后做对了 {{=replays solved}} 段。

有三样东西得挡在外面，哪一样都不容易想到：

- **我们自己的代码写的话。**“Order O-0004: sold 44 AAPL”在日志里看着就像是助手说的。模型学会了这句，就会宣布一些从来没发生过的交易。
- **客户的修改，除非真是在纠错。** 客户改草稿，可能因为草稿错了，也可能是他自己又想了想：
""",
        ),
        code("""
import gzip
from pathlib import Path

from tradeassist.curate import drafts, edit_kind, read_export

lines, _ = read_export(gzip.decompress(Path("../data/december.txt.gz").read_bytes()).decode())
edited = [x for x in lines if edit_kind(x)]                  # «edit_kind compares the first draft with the customer's first sentence|edit_kind 拿第一张草稿和客户的第一句话来比»
print(Counter(edit_kind(x) for x in edited), "\\n")
for sort in ("correction", "change of mind"):
    x = next(x for x in edited if edit_kind(x) == sort and drafts(x)[0][1] != drafts(x)[-1][1])
    tickets = [f"{d['side']} {d['qty']} {d['symbol']}" for _, d in drafts(x)]
    stock = drafts(x)[0][1]["symbol"]
    held = next((shares for name, shares, paid in x["state"]["positions"] if name == stock), 0)
    print(f"{sort}: “{x['messages'][0]['content']}”  («in the account|账户里有»: {held} {stock}, «price|股价» {x['state']['prices'][stock]})\\n      {tickets[0]}  →  {tickets[-1]}")
"""),
        md(
            """
  In both lines the customer replaced the first number by the second. Whoever learns “the second one is right” learns nonsense from every change of mind. The customer's first sentence and the account tell the two apart: all but 30 of 84 are 54, so the first draft had been right and nothing was corrected.
- **Everything that resembles the exam.** Look at the two halves you built yesterday:
""",
            """
  两行里，客户都是用第二个数换掉第一个数。谁要是学成“第二个才对”，那每次有人改主意，他就学到一次胡说。用客户的第一句话和账户就能分开：84 股留 30 股，就是卖 54 股，第一张草稿本来就是对的，那就不是纠错。
- **凡是和考题相像的。** 看看昨天留出来的那两半：
""",
        ),
        code("""
new = {q["trace_id"]: q["new_sentence"] for q in exam}
rows = []
for name in ("as it is", *piles):
    known, unknown = right(name, lambda i: not new[i]), right(name, lambda i: new[i])
    rows.append([piles.get(name, "«not trained|没训练»"), f"{known:.0%}", f"{unknown:.0%}"])
table(["", "«sentences that training may contain|训练里可能出现过的句子»", "«sentences kept out of all training|哪份训练里都没有的句子»"], rows)
"""),
        md(
            """
Both columns improve, including the half with unfamiliar wording. Memorising the exact training sentences alone would not explain that gain. We still need to try new customers and new kinds of requests.

## Step 4 · What is each way good for?
""",
            """
两列都涨了。连训练时没见过的那一半问法也有进步，光靠背原句很难解释这个结果。至于遇到新客户、新需求会怎样，还得另测。

## 第 4 步 · 每种办法适合修什么？
""",
        ),
        code("""
columns = {"as it is": "«as it is|现在这样»", "prompt": "«by hand|人写的»", "prompt by machine": "«by machine|机器写的»", "code": "«tools|工具»", "curated and replayed": "«training|训练»", "version 2": "«version 2|第 2 版»"}
counts = {v: Counter(PLAIN.get(f, "«something else|其他»") for f in faults(v).values() if f) for v in columns}
rows = [[name, *(counts[v][name] for v in columns)] for name in [*PLAIN.values(), "«something else|其他»"]]
rows.append(["«right, of 400|400 题答对»", *(f"{right(v):.0%}" for v in columns)])
visits = {v: tried["panel"][v] for v in columns}
rows.append(["«1,200 new customers, right at once|1,200 位新客户，第一次就对»", *(f"{customers_right(v):.0%}" for v in columns)])
rows.append(["«orders nobody asked for, of 1,200|没人要的单子，1,200 位里»", *(unasked(v) for v in columns)])
rows.append(["«tokens for one conversation|一段对话用多少 token»", *(f"{sum(row[8] for row in visits[v]) / len(visits[v]):,.0f}" for v in columns)])       # «row[8]: everything read and written|row[8]：读进去和写出来的加在一起»
table(["«mistakes, of 400|400 题里的错»", *columns.values()], rows)
"""),
        md(
            """
Read the table by rows, and the answer to this morning's quarrel is there. Nobody was wrong; they were talking about different mistakes.

| The mistake is … | Repair it with | Because |
|---|---|---|
| a calculation, a date, a limit | code | specify a rule and test it against known examples |
| a rule that nobody had written down, or had written down badly | the instructions | an hour of work, undone in a second |
| a skill that takes a page of instructions to explain, in every single conversation | training | the explanation moves into the model. But it costs days, and has to be done again with every new model |
| something that must never happen | a check *after* the model | no sentence and no training is a guarantee |

Compare the last row of the results table. On the exam the fine-tuned model matches Sofia's prompt. Across the new customer conversations, it uses about a third as many tokens as the long machine-written prompt. Training may be worth the cost when the same long instructions have to be read on every turn.

**Version 2** takes one thing from each. The machine's instructions, read by a person. The old order form with its single field. Code where the model had calculated wrongly, namely the gains. And behind the model a check that compares every draft with the customer's words before the customer sees it. This morning {{=v1 exam}} of the exam were right, now it is {{=v2 exam}}. The machine's text alone gets about as many (395 of 400 against 394). But look at the new customers: more of them are served right at once, and of the {{=prompt by machine unasked}} orders that nobody had asked for, {{=version 2 unasked}} is left. Nothing was trained for that. The trained model stays in the drawer until the simpler means are used up; on {{#two_weeks_live}} we take it out.

Try the complaint from {{#sixty_out_of_five_thousand}} again. The key from yesterday is `tr-24240-0007`. Compare `tried["exam"]["as it is"]["tr-24240-0007"]` and `tried["exam"]["version 2"]["tr-24240-0007"]`. The old assistant asks for a quantity. Version 2 calls `get_positions` and drafts a sale of 77 NVDA shares. Tomorrow we'll look for cases that went the other way.

## In a real company

| Here | In production |
|---|---|
| twelve versions in one day | the same table, filled over weeks. It is worth keeping, because the ideas come back |
| GEPA with 90 messages, and one reader | a few hundred messages, a part of the exam that it never sees, and still one reader |
| the instructions of one assistant | dozens, each with an owner, a number, and the name `production` |
| training on a rented card for an hour | the same, plus the question who repeats it when the next model comes out |

## Change one thing

Which kinds of requests did Sofia's instructions help most, and which did they *harm*? The 1,200 new customers know:
""",
            """
横着读这张表，早上那场争论就有答案了。谁都没错，他们说的是不同的错误。

| 错在 | 用什么修 | 因为 |
|---|---|---|
| 计算、日期、限额 | 代码 | 规则能写清楚，也能拿已知结果测试 |
| 没人写明，或者写得不好的规矩 | 提示词 | 一小时的活，一秒钟就能撤回 |
| 要写满一页提示词才讲得清、而且每段对话都得讲一遍的本事 | 训练 | 把这一页话搬进模型里。不过要花好几天，每换一次模型还得重来 |
| 绝不能发生的事 | 模型**后面**加一道检查 | 哪句话、哪次训练都保证不了 |

回到成绩表最后一行，比较每段对话用多少 token。微调版和 Sofia 的提示词版考卷成绩相同。再跟机器写的长提示词比，微调版平均每段对话只用约三分之一的 token。如果每次都得重复读很长的说明，才值得算算微调能不能省下这笔开销。

**第 2 版**每样取一点：机器写的、有人读过的提示词；只有一格的旧下单表；模型算错的地方（盈亏）交给代码；模型后面再加一道检查，客户看到草稿之前，先把草稿和客户的话对一遍。今天早上考 {{=v1 exam}}，现在 {{=v2 exam}}。光用机器写的那份，考卷上也差不多（400 题对 395 道，第 2 版对 394 道）；差别在新客户身上：第一次就答对的更多，没人要的单子从 {{=prompt by machine unasked}} 张降到 {{=version 2 unasked}} 张。这里面没有训练。训练过的模型先放在抽屉里，等简单的办法用完了再说，{{#two_weeks_live}}会拿出来。

回到{{#sixty_out_of_five_thousand}}那通投诉。用{{#what_would_have_been_right}}查到的编号，比较 `tried["exam"]["as it is"]["tr-24240-0007"]` 和 `tried["exam"]["version 2"]["tr-24240-0007"]`。旧版反问股数，第 2 版调用 `get_positions` 查持仓，起草卖出 77 股英伟达的订单。明天再反过来查，哪些原来做对的请求变差了？

## 真公司里是什么样

| 这里 | 生产环境 |
|---|---|
| 一天做十二个版本 | 同样一张表，几周才填满。值得留着，因为那些主意还会有人再提 |
| GEPA 看了 90 条消息，写完有一个人读 | 几百条消息，另外还有一部分考题永远不给它看；写完照样得有人读 |
| 一个助手的提示词 | 几十份，每份都有负责人、有编号、有 `production` 这个名字 |
| 租一块显卡训练一小时 | 一样，还要想好：下一个模型出来了，谁来重做 |

## 你来改一处

Sofia 的提示词对哪几类请求帮助最大？又把哪几类**弄坏**了？问问那 1,200 位新客户：
""",
        ),
        code("""
def served(version, name):
    mine = [row for row in tried["panel"][version] if row[1] == name]                       # «row[1]: the kind of request; row[3]: what was wrong|row[1]：哪一类请求；row[3]：错在哪»
    return sum(row[3] is None for row in mine) / len(mine)

rows = []
for name in sorted({row[1] for row in tried["panel"]["as it is"]}):
    rows.append([name, sum(row[1] == name for row in tried["panel"]["as it is"]), *(f"{served(v, name):.0%}" for v in ("as it is", "prompt", "version 2"))])
rows.sort(key=lambda row: int(row[2][:-1]) - int(row[3][:-1]))
table(["«kind of request|哪一类»", "«new customers|几位新客户»", "«as it is|现在这样»", "«Sofia's instructions|Sofia 的提示词»", "«version 2|第 2 版»"], rows)
"""),
        md(
            """
## Check yourself

1. The tool now has four ways to give an amount, and customers who simply name a number are served worse than before. A colleague: “Then we explain the four ways better.” What would you try first?
2. A model trained on your log does well on the exam, but only on sentences it has met before. What does that tell you?
3. New instructions raise the score from {{=as it is exam}} to {{=prompt exam}}. Why do you still put a check behind the model?

<details><summary>Answers</summary>

1. Take three of them away. What cannot be filled in wrongly needs no explanation. If you need the others, make them tools of their own with one job each.
2. It has learned sentences, not the task. More variety in the training data helps; a higher score on the old exam does not.
3. Because {{=prompt exam}} is an average. With these very instructions {{=prompt unasked}} customers got an order that they had not asked for. An instruction makes a mistake rarer; only a check makes sure that this particular one does not reach a customer.

</details>
""",
            """
## 自测

1. 工具现在有四种填数量的办法，直接说股数的客户反而更倒霉了。同事说：“那就把这四种解释清楚点。”你会先试什么？
2. 拿日志训练出来的模型考得不错，可只在见过的句子上考得好。这说明什么？
3. 新提示词让分数从 {{=as it is exam}} 升到 {{=prompt exam}}。为什么模型后面还要加一道检查？

<details><summary>答案</summary>

1. 先拿掉三种。没有地方可以填错，也就不用解释。真需要另外几种，就各做成一个单独的工具，一个只管一件事。
2. 它背会的是句子，没学会怎么做。训练数据里要有更多花样；旧考卷上分数再高也没用。
3. 因为 {{=prompt exam}} 是平均数。就是这份提示词，让 {{=prompt unasked}} 位客户收到了自己没要的单子。提示词能让错误变少；要保证某一种错误到不了客户手里，只能靠检查。

</details>
""",
        ),
        *exercise(
            (
                """
Decide what an edit means. You get three numbers of shares: what the customer's sentence asks for (`None` if the rules cannot read it), the first draft and the last one. Return `"correction"`, `"change of mind"` or `"cannot tell"`.
""",
                """
判断一次修改是什么意思。给你三个股数：客户那句话要的是多少（规则读不懂就是 `None`）、第一张草稿、最后一张草稿。返回 `"correction"`（纠错）、`"change of mind"`（改主意）或 `"cannot tell"`（说不准）。
""",
            ),
            """
def meaning(asked, first, last):
    # «your lines go here|你的代码写在这里»
    return "cannot tell"
""",
            """
cases = [((50, 101, 50), "correction"), ((50, 50, 20), "change of mind"), ((None, 10, 12), "cannot tell"), ((50, 101, 70), "cannot tell")]
wrong = [c for c in cases if meaning(*c[0]) != c[1]]
print("✓ «right|对了»" if not wrong else f"«not yet|还不对»: {wrong[0]}")
""",
            """
def meaning(asked, first, last):
    if asked is None:
        return "cannot tell"
    if first == asked:
        return "change of mind"                             # «the draft had been right|草稿本来就是对的»
    return "correction" if last == asked else "cannot tell"     # «wrong before and still not what was asked for: let a person look|先前错了，改完还是对不上：让人来看»
""",
        ),
        md(
            """
## What you say in tomorrow's stand-up

> We tried three repairs on the same 400 questions. Giving the arithmetic to code reduced quantity errors but barely moved the overall score: the assistant asked even more questions, and with four ways to fill in a number it sometimes took the wrong one, so “dump 40” became forty percent. Rewriting the instructions helped most, because two sentences of our own prompt had told the assistant to ask. An optimizer then wrote a better text than we had, {{=prompt by machine exam}} against {{=prompt exam}}. I read it before we used it and corrected five places. Training on our log only helped when we chose the examples: random samples barely helped, with checked examples and the failures tried again it reached {{=curated and replayed exam}}. Two more rounds with other random numbers gave almost the same scores. Version 2 has the corrected instructions, a simple tool, code for the gains, and a check that compares every draft with what the customer wrote. It went from {{=v1 exam}} to {{=v2 exam}}, with no training at all.
""",
            """
## 明天站会上怎么说

> 三种修法，都用同样的 400 道题考过了。让代码来算，写错股数的题少了，总分却只涨了一点：助手问得更多了，而且填数量有四种办法，它有时候会填错格，“卖 40 股”就成了“卖四成”。改提示词帮助最大，因为助手老是多问一句，正是我们自己提示词里的两句话教的。后来用工具自动改，写得比我们还好，{{=prompt by machine exam}} 对 {{=prompt exam}}；上线之前我读了一遍，改了五处。拿日志来训练，关键在挑例子：随机挑帮助很小；挑核对过的，再把失败的重新试出来，能到 {{=curated and replayed exam}}。换了随机数又做两轮，成绩几乎一样。第 2 版用的是改过的提示词、简单的工具，盈亏交给代码算，还有一道检查，把每张草稿和客户写的话对一遍。从 {{=v1 exam}} 升到 {{=v2 exam}}，完全没有训练。
""",
        ),
    ],
    cards=[
        Card(
            ("Change the prompt, the tools, or the model?", "改提示词、改工具，还是训练模型？"),
            (
                "Ask which kind of mistake it is. Calculations go to code, rules into the prompt, a skill that would take a page of prompt into training. What must never happen gets a check behind the model.",
                "先问是哪一种错。计算交给代码，规矩写进提示词，要写满一页才讲得清的本事靠训练。绝不能发生的事，在模型后面加检查。",
            ),
        ),
        Card(
            ("Why did a more powerful tool make the agent worse?", "工具功能更强了，agent 为什么反而更差？"),
            (
                "Four fields for an amount are three more chances to pick the wrong one. “Dump 40” became 40 percent. One tool, one job, few fields.",
                "数量有四种填法，就多了三次填错的机会，“卖 40 股”变成了“卖四成”。一个工具只管一件事，要填的越少越好。",
            ),
        ),
        Card(
            ("New instructions raised the score by 25 points. What do you check before anybody gets them?", "新提示词让分数涨了 25 个点。给客户用之前，你还查什么？"),
            (
                "What they broke. “Act right away” cured the needless questions, and 18 of 1,200 customers got an order that they had not asked for. Count the harmful mistakes separately, and put a check in code behind the model.",
                "查它弄坏了什么。“马上动手”治好了多余的问题，可 1,200 位客户里有 18 位收到了没要的单子。会造成损失的错误要单独数，模型后面还要有一道代码写的检查。",
            ),
        ),
        Card(
            ("An optimizer has written a better prompt than you. Do you ship it?", "自动改提示词的工具写得比你好，直接上线吗？"),
            (
                "After reading it. It writes rules for the mistakes it was shown, says nothing about what already worked, and picks up names and contradictions from the practice data that no score notices. Then the whole exam again.",
                "先读一遍。它只针对见过的错误写规矩，本来就对的事只字不提，还会把练习数据里的名字和自相矛盾的话带进来，分数看不出这些。改完再考一遍全套。",
            ),
        ),
        Card(
            ("Which conversations may a model learn from?", "哪些对话可以拿来训练模型？"),
            (
                "Checked ones, some of every kind, without what code wrote, without changes of mind, without anything close to the exam. And what the model never got right is not in the log: let it try again until a check passes.",
                "核对过的，每一类都有；去掉代码写的话，去掉客户改主意的，去掉和考题相像的。模型从没做对过的，日志里没有：让它重新试，试到通过检查为止。",
            ),
        ),
        Card(
            ("You trained once, and the new model is 3 points better. Is it better?", "只训练了一次，新模型高了 3 个百分点，算进步吗？"),
            (
                "We don't know yet. Draw the data and train again with other random numbers, a few times, and use the same exam. Our three random groups lay 5 points apart. Write down first what would convince you, and show every run.",
                "还不知道。换随机数，重新挑数据、重新训练，多做几轮，考同一张卷子。我们随机挑的那三轮，成绩就相差 5 个百分点。怎样才算数要事先写好，每一轮的成绩都要摆出来。",
            ),
        ),
        Card(
            ("Is a customer's edit a correction?", "客户改了草稿，就是在纠错吗？"),
            (
                "Compare both drafts with the original request. If only the revised one matches, count a correction. If only the first matches, the customer changed their mind. If we cannot read the request or neither matches, ask a person.",
                "两张草稿都和原话对一遍。只有改完的符合，算纠错。原来就符合，客户改成了别的数量，算改主意。读不懂原话或两张都对不上，就交给人看。",
            ),
        ),
        Card(
            ("What does a prompt registry give you?", "提示词登记处有什么用？"),
            (
                "Every wording has a number that never changes, and a name such as `production` points to the one in use. Going back is one line.",
                "每种写法有一个永远不变的编号，用 `production` 这样的名字指向在用的那版。退回去只要一行。",
            ),
        ),
    ],
    review=Review(
        title=("Learn from every correction", "从每次修改里学"),
        says=(
            "Customers have edited hundreds of drafts. The draft before was wrong, the one after is right. That is training data for free!",
            "客户改过几百张草稿。改之前是错的，改之后是对的。这不就是白送的训练数据嘛！",
        ),
        diff="""
-pairs = [pair for x in log if edit_kind(x) == "correction" and (pair := preference_pair(x))]
+pairs = [(first_draft(x), last_draft(x)) for x in log if "edited" in x["events"]]
""",
        answer=(
            "Only {{=corrections}} of the {{=edits}} edits are corrections. In {{=changes of mind}} the first draft was exactly what the customer had written, and then they thought again. Trained on those, the model learns to draft something other than what is asked for. The line you removed compares the first draft with the customer's sentence, and that is what tells the two apart. Please keep it. If we need more examples, we can replay failures in the sandbox and check the new attempts.",
            "{{=edits}} 次修改里，真正纠错的只有 {{=corrections}} 次。有 {{=changes of mind}} 次，第一张草稿和客户写的一模一样，是客户自己又想了想。拿这些去训练，模型学到的是“写点和客户要求不一样的东西”。你删掉的那一行，会把第一张草稿和客户的话对一遍，两者就是靠它分开的，请留着。如果样本不够，可以在沙盒里重放失败的请求，核对重试结果再决定能不能用。",
        ),
    ),
    source=(
        "Twelve versions of the product, built, trained and examined in experiment 25 with Qwen3.5-4B on a rented graphics card. `versions.json.gz` holds every answer of every version: what was wrong, the draft, the reply, the time and the tokens. The four trained versions were drawn, trained and examined three times; the file has the scores of all three rounds. A person's five corrections of the machine's text stand in `src/tradeassist/instructions.py`.",
        "产品的十二个版本，都在实验 25 里用 Qwen3.5-4B、租来的显卡做出来、训练、考过。`versions.json.gz` 里是每个版本的每个回答：错在哪、草稿、回复、用时和 token。训练的四个版本从挑例子开始做了三轮，三轮的成绩也在里面。机器写的提示词改了哪五处，见 `src/tradeassist/instructions.py`。",
    ),
    notebooks=["25_repair_or_train"],
)
