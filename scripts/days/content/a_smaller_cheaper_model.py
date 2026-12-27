"""Where the memory goes when a model is trained and served, and savings that are none."""

from kit import Card, Day, Message, Review, code, exercise, md

DAY = Day(
    slug="a_smaller_cheaper_model",
    title=("Cheaper, without getting worse", "更便宜，又不变差"),
    goal=(
        "Find out what a trained model really costs, and test three savings. One of them turns out to be more expensive.",
        "弄清楚一个训练过的模型到底花多少钱，再检验三种省钱的办法。其中一种，反而更贵。",
    ),
    topics="LoRA · quantization · prompt caching · GRPO",
    asked=("How do you make a model cheaper to train and to run?", "怎么让模型训练和运行都更便宜？"),
    minutes=55,
    real=("The model runs were measured on rented GPUs. We estimate memory and costs using the assumptions in each cell", "模型运行数据来自租用的显卡。显存和费用的估算采用各代码格里列出的假设"),
    words=["parameter", "gpu", "fine-tuning", "lora", "adapter", "padding", "quantization", "qlora", "noise", "prefix-cache"],
    inbox=[
        Message(
            "jonas",
            "9:00",
            (
                "The graphics card costs money every hour, day and night. I have read that a model can be shrunk to 4 bits. Shall we?",
                "那块显卡每个小时都在花钱，白天黑夜不停。我看到说模型可以压成 4 位。要不要试试？",
            ),
        ),
        Message(
            "mei",
            "9:11",
            (
                "Three ideas are on the table: 4 bits, sorting the training data by length, and cutting old text out of long conversations. One of them is a trap. Find out which.",
                "桌上有三个主意：压成 4 位、训练数据按长短排好、长对话里砍掉旧内容。其中有一个是坑。找出是哪个。",
            ),
        ),
    ],
    cells=[
        md(
            """
## The situation

After {{#read_the_failures_first}} the tools work, and the small model was {{fine-tuning|trained}} on good examples. It now runs on your own {{gpu|graphics card}}, day and night. Somebody asks the question that always comes: “Can we make it cheaper?”

Every saving has two sides: what it saves, and what it breaks. Suppliers tell you the first. You have to measure the second.

## Step 1 · Where does the memory go?

A model stores numbers learned in training, its {{parameter|parameters}}. This one has 4.67 billion. At 16 bits per number, that's 2 bytes each. A GiB is 2³⁰ bytes.

For the training estimate, allow 4 bytes each for a parameter, its **gradient** (how a small change would affect the training error) and two running averages used to choose the next update. That's 16 bytes for each parameter we train. These numbers don't include temporary calculations.
""",
            """
## 场景

{{#read_the_failures_first}}以后，工具好用了，小模型也拿好的例子{{fine-tuning|微调}}过了。它现在跑在你自己的{{gpu|显卡}}上，白天黑夜不停。于是有人问了那个总会来的问题：“能不能便宜点？”

每种省钱的办法都有两面：省了什么，弄坏了什么。卖家只告诉你前一半，后一半得自己量。

## 第 1 步 · 显存花在哪？

模型在训练中学到的数字叫{{parameter|参数}}，这个模型有 46.7 亿个。按 16 位存放，一个参数占 2 字节。下面用 GiB 作单位，1 GiB 等于 2 的 30 次方个字节。

训练时还需要知道，稍微改动某个参数，训练误差会怎样变。描述这种变化的量叫**梯度**。这里估算时，每个要训练的参数都存四项，分别是参数本身、梯度和用来决定下一次怎么调整的两个滑动平均值。每项按 4 字节算，共 16 字节。计算过程中的临时数据还没算进去。
""",
        ),
        code("""
GIB = 2**30                                                 # «one GiB in bytes|1 GiB 等于多少字节»
numbers = 4.67e9                                            # «4.67 billion numbers; 1e9 is a 1 with nine zeros|46.7 亿个数；1e9 就是 1 后面九个 0»

holding = numbers * 2 / GIB                                 # «2 bytes each, “16 bits”|每个 2 字节，也就是“16 位”»
training_all = numbers * (4 + 4 + 8) / GIB                  # «4 bytes each while it is trained: the number, its gradient, two averages|训练的时候每样要 4 个字节：数字本身、梯度、两个平均值»
print(f"«just holding the model|只是放着»:      {holding:5.1f} GiB")
print(f"«training every number|每个数都训练»:       {training_all:5.1f} GiB  («a good card has 40|一块好显卡有 40»)")
"""),
        md(
            """
Those 69.6 GiB would exceed our example card's 40 GiB before we even process a conversation. We can freeze the original weights and train two small matrices alongside a selected weight matrix. That's {{lora}}. Take a matrix with 8,192 rows and 2,560 columns.
""",
            """
光是这 69.6 GiB，就超过了例子里那张显卡的 40 GiB，还没算处理对话时要用的空间。怎么办？原来的参数固定不动，选出要调整的几张表，在每张旁边加两张瘦长的小表，只训练小表。这叫 {{lora}}。拿一张 8,192 行、2,560 列的表算算。
""",
        ),
        code("""
rows, columns, width = 8192, 2560, 32                       # «32 is how wide the thin tables are; we chose it. People call it the rank|32 是薄表的宽度，由我们来选，行话叫 rank（秩）»
big = rows * columns
thin = rows * width + width * columns                       # «two tables: 8192 × 32 and 32 × 2560|两张小表：8192 × 32 和 32 × 2560»
print(f"«the big table|大表»:   {big:>12,} «numbers|个数»")
print(f"«two thin ones|两张小表»: {thin:>12,} «numbers|个数» = {thin / big:.1%}")

lora = 60.9e6                                               # «all thin tables of the model together; 16 bytes each, as above|整个模型的小表加起来；和上面一样，每个数 16 字节»
print(f"«training only the thin tables|只训练小表»: {lora * 16 / GIB:.1f} GiB «on top of the model|，加上模型本身»")
"""),
        md(
            """
Why are there two percentages? For the one matrix above, the two smaller matrices contain 1.6% as many parameters. Across the whole model the share is 1.3%, because we adapt only selected matrices. The frozen weights take 8.7 GiB, and the extra training state takes 0.9 GiB. We save the learned adjustments in a file called an {{adapter}}.

Representing each weight with fewer bits is called {{quantization}}. If we store the frozen weights in 4 bits and still train the small matrices, that's {{qlora}}. Here are the measured memory figures during training, in GiB.
""",
            """
为什么有两个百分比？单看上面这张大表，两张小表的参数量是它的 1.6%。整个模型只给部分大表加了小表，所以真正训练的参数约占 1.3%。固定不动的参数占 8.7 GiB，训练小表另需 0.9 GiB。把学到的调整单独存成小文件，就得到了{{adapter|适配器}}。

用更少的二进制位表示每个参数，叫{{quantization|量化}}。把固定不动的参数存成 4 位，继续训练两张小表，这个做法叫 {{qlora}}。下面看训练时实测的显存占用，单位是 GiB。
""",
        ),
        code("""
from tradeassist.notebook import load, table

measured = {"«16 bits|16 位»": (8.69, 17.14), "«4 bits|4 位»": (3.31, 11.69)}
rows = []
for name, (model, peak) in measured.items():
    rows.append([name, model, peak, round(peak - model, 2)])
table(["«the model is stored in|模型存成»", "«model|模型»", "«highest use|峰值»", "«everything else|其余的»"], rows)
"""),
        md(
            """
The model alone takes about 60% less space, while peak memory falls by about a third. Subtract model size from the peak. Both runs still need about 8.4 GiB for everything else, including intermediate calculations. **Before you save, find out what the largest part is.** Here, shorter conversations could save more than storing the model in fewer bits did. Try it and measure the peak again.

## Step 2 · Work that nobody needs

The graphics card likes to work on several conversations at once, but they must have the same length. Short ones are filled up with nothing, called {{padding}}. The card calculates the nothing too. Our 1,111 conversations (nine that are too long are left out):
""",
            """
只看模型，显存占用少了约六成。看训练峰值，却只降了约三分之一。用峰值减掉模型占用，两次都还需要约 8.4 GiB。这部分包括处理对话时的中间计算结果。**省之前，先看最大的那块是什么。** 想再省显存，可以试试缩短长对话，再量一次峰值。

## 第 2 步 · 谁也不需要的活

显卡喜欢一次处理好几段对话，可它们得一样长。短的要用空白补到一样长，叫{{padding|补齐}}。空白的部分，显卡照样要算。我们有 1,111 段对话（太长的 9 段不算）：
""",
        ),
        code("""
import random

data = load("smaller_model.json.gz")
lengths = []                                                # «of the training conversations, in tokens|训练对话的长度，单位是 token»
for tokens, learned in data["conversation lengths"]:
    if tokens <= 16384:                                     # «longer ones do not fit and were left out|更长的装不下，没用»
        lengths.append(tokens)
middle = sorted(lengths)[len(lengths) // 2]
print(f"«shortest|最短» {min(lengths):,}, «middle|中间» {middle:,}, «longest|最长» {max(lengths):,} tokens")

def wasted(order, at_once=8):
    \"\"\"«The share of the work that is padding, when conversations are taken `at_once` in this order.|按这个顺序、每次取 at_once 段，补空位占了多少工作量。»\"\"\"
    worked = 0
    for i in range(0, len(order), at_once):                 # «i is 0, 8, 16, ...|i 是 0、8、16……»
        batch = order[i:i + at_once]
        worked += max(batch) * len(batch)                   # «all are filled up to the length of the longest|都补到和最长的一样长»
    return 1 - sum(order) / worked

mixed = random.Random(0).sample(lengths, len(lengths))
print(f"«eight at a time, in random order|8 段一批，随便排»: {wasted(mixed):.1%} «wasted|白算»")
print(f"«eight at a time, sorted by length|8 段一批，先按长短排好»: {wasted(sorted(lengths)):.1%} «wasted|白算»")
"""),
        md(
            """
With batches of eight, the share of token slots wasted on padding falls from 31.9% to 0.6%. We kept the same conversations. This counts padding, so it cannot tell us exactly how much faster training runs or how much money we save.

(One caution: in strict order the model would see only short conversations at first. So training programs put conversations of similar length into groups and then shuffle the *groups*. That saves just as much.)

## Step 3 · Serve it in 4 bits

Now the finished model, answering customers. Stored in 4 bits it needs less memory and answers faster. Does it get worse? 640 questions, the same for every version.

**Read the second line first.** There nothing was changed: the same model, asked again.
""",
            """
每批八段，按长度排序以后，补齐用的空位从 31.9% 降到 0.6%，该学的对话一段没少。这里数的是空位。训练实际快了多少、账单省了多少，还得计时才知道。

（提醒一句：要是真的从短到长一路排下去，模型一开始见到的就全是短对话。所以训练程序会先把长短差不多的凑成一组，再把**各组的先后**打乱，省下的一样多。）

## 第 3 步 · 用 4 位来跑

现在说训练好、每天回答客户的模型。存成 4 位，占的显存少，回答也快。会变差吗？拿同样的 640 道题，让每个版本都答一遍。

**先看第二行。** 那一行什么都没改：同一个模型，又问了一遍。
""",
        ),
        code("""
from tradeassist.rag.metrics import paired

runs = data["runs"]
right = {}                                                  # «{"16 bits": {0: 1, 1: 0, ...}, ...}: which questions each version got right|{"16 bits": {0: 1, 1: 0, ……}, ……}：每个版本哪些题答对了»
for name, run in runs.items():
    right[name] = {i: int(bit) for i, bit in enumerate(run["right"])}

labels = {"16 bits": "«16 bits|16 位»", "16 bits, asked again": "«16 bits, asked again|16 位，再问一遍»", "8 bits": "«8 bits|8 位»", "4 bits": "«4 bits|4 位»"}
rows = []
for name, label in labels.items():
    seconds = sorted(runs[name]["seconds"])
    row = [label, runs[name]["gib"], f"{seconds[320]:.0f}", sum(right[name].values())]      # «seconds[320]: the middle one of 640|seconds[320]：640 个里正中间的那个»
    if name == "16 bits":
        row += ["", ""]                                     # «nothing to compare with|没有可比的»
    else:
        p = paired(right[name], right["16 bits"])
        row.append(f"{p['wins']} / {p['losses']}")
        row.append(f"{100 * p['mean_diff']:+.1f} [{100 * p['ci_low']:+.1f}, {100 * p['ci_high']:+.1f}]")
    rows.append(row)

head = ["", "«memory, GiB|显存 GiB»", "«typical seconds|一般几秒»", "«right, of 640|640 题答对»", "«better / worse|变好 / 变差»", "«difference in points|差几个点»"]
table(head, rows, ["", "look", "", "good"])
"""),
        md(
            """
On the repeat run, 11 of 640 answers switched between right and wrong. That gives us a sense of the {{noise}}. The 4-bit model used about 60% less memory and took almost 40% less time. What did we give up in accuracy?

(The model takes 7.9 GiB here and 8.7 in step 1. The server leaves out the part that looks at pictures, because nobody sends any.)

The 4-bit model gained 14 answers and lost 11. That's three more correct answers out of 640. The estimated interval runs from −1.1 to +2.0 percentage points. It includes zero, so a small loss and a small gain are both plausible.

## Step 4 · Why deleting old messages can cost more

A long run carries every old tool result along, in every step. The idea suggests itself: throw the old ones away. Fewer tokens, less money. Four variants, 200 questions each:
""",
            """
同一个模型再跑一次，640 道题里有 11 道的对错变了。这让我们看到了结果本身有多大{{noise|波动}}。换成 4 位后，显存少了约六成，耗时少了近四成。正确率呢？

（模型在这里占 7.9 GiB，第 1 步是 8.7。因为没有人发图片，服务器没有加载模型里看图的那一部分。）

4 位版有 14 道从错变对，11 道从对变错，640 道里净多对 3 道。估计的区间从 −1.1 到 +2.0 个百分点，包含零。小幅变差和小幅变好，都和这次结果相符。

## 第 4 步 · 有一种省法，其实没省

跑得久的任务，每走一步都要带着以前所有的工具结果。很自然会想到：旧的扔掉吧，token 少了，钱就少了。四种做法，各 200 道题：
""",
        ),
        code("""
kept = {
    "everything": "«everything|全留»",
    "last 3 results": "«the last 3 results|只留最近 3 个结果»",
    "last 3 results + 300 characters of the others": "«last 3, plus the first 300 characters of older ones|最近 3 个，更早的留前 300 字符»",
    "last 2 results + 300 characters of the others": "«last 2, plus the first 300 characters of older ones|最近 2 个，更早的留前 300 字符»",
}
rows = []
for t in data["trimming"]:
    from_cache = t["tokens sent"] * t["from the cache"]
    fresh = t["tokens sent"] - from_cache
    price = fresh + 0.1 * from_cache                        # «a cached token costs a tenth|缓存里的 token 只收十分之一»
    sent, cached = f"{t['tokens sent']:,}", f"{t['from the cache']:.0%}"
    rows.append([kept[t["kept"]], t["right"], t["repeated calls"], sent, cached, f"{price:,.0f}"])

head = ["«kept in the conversation|对话里留着»", "«right, of 200|200 题答对»", "«repeated calls|重复的调用»", "«tokens sent per question|每题送的 token»", "«from the cache|缓存里的»", "«price per question, in full-price tokens|每题的价钱（折合成原价 token）»"]
table(head, rows, ["good", "bad", "", ""])
"""),
        md(
            """
Every variant with trimming is **more expensive** and answers fewer questions right. Two reasons:

1. **The {{prefix-cache}}.** The server remembers its work on the *beginning* of a prompt. Whoever changes something in the middle at every step makes it calculate everything after that again. Look at the column “from the cache”.
2. **The model goes back for what was taken away.** In the second line the repeated calls rise from 71 to 274.

There are cases where trimming is needed: when a conversation no longer fits. Then cut rarely, and a lot at once.

## Step 5 · Training needs questions of the right difficulty

Another way to improve the small model is to reward correct attempts ({{rl}}). In this experiment the model tries each question four times. We compare rewards **within each question**. If all four are equal, this comparison gives no signal about which attempt to favour.
""",
            """
凡是裁剪的，都**更贵**，答对的还更少。两个原因：

1. **{{prefix-cache|提示词缓存}}。** 服务器记得提示词**开头**那段算过的结果。每一步都去改中间，后面的就全部要重算。看“缓存里的”那一列。
2. **模型会回头去找被拿走的东西。** 第二行里，重复的调用从 71 次变成 274 次。

裁剪也有非做不可的时候：对话长到装不下了。那就少裁几次，一次多裁一点。

## 第 5 步 · 练习要难度合适的题

还可以让模型自己练习，做对了给奖励，这叫{{rl|强化学习}}。这次实验有 696 道题，每题试四次。训练时把**同一道题**的四次奖励放在一起比，鼓励模型多用得分更高的做法。要是四次得分一样，这种比较就看不出该鼓励哪次。
""",
        ),
        code("""
from collections import Counter

tries = Counter(sum(attempts) for attempts in data["four attempts each"])    # «[1, 0, 1, 1] counts as 3|[1, 0, 1, 1] 算 3»
total = sum(tries.values())
for times_right in range(5):
    n = tries[times_right]
    print(f"«right in|四次里对» {times_right} «of 4 tries|次»: {n:4}  {'█' * round(60 * n / total)}")

useful = tries[1] + tries[2] + tries[3]
print(f"«questions that can teach something|能教会它点什么的题»: {useful} / {total} = {useful / total:.0%}")
"""),
        md(
            """
Always right or always wrong: all four tries get the same reward, and there is nothing to learn from. Only 16% of the questions are of use. The training ([experiment 13](../../notebooks/13_student_grpo.ipynb)) began with the trained model of {{#read_the_failures_first}} and took it from 130 to 135 right answers of 177. That could be chance, and each question now cost a third more tokens. It was not shipped. (Why 130 and not the 117 of {{#read_the_failures_first}}? Here only the answer key was asked. When a judge has to agree as well, it is 117 before and 119 after.) **A negative result, measured properly, is a result.**

## In a real company

| Here | In production |
|---|---|
| 640 questions of one kind | also the product's other tasks. In {{#a_bad_day_at_the_provider}} a model passes its own exam and fails at the counter next door |
| one adapter | often several, one per task, over the same model |
| memory and seconds | the bill at the end of the month: price of the card per hour ÷ finished tasks per hour |

## Change one thing

How many conversations at once waste the most? Try 2, 8 and 32, in random order.
""",
            """
四次全对或者全错，得到的奖励都一样，没什么可学的。有用的题只有 16%。起点就是{{#read_the_failures_first}}训练过的那个模型，练完以后（[实验 13](../../notebooks/13_student_grpo.ipynb)），177 道题从对 130 道升到对 135 道。多出来的 5 道可能只是碰巧，每道题的 token 还多花了三分之一，所以没有上线。（为什么这里是 130，{{#read_the_failures_first}}是 117？因为这里只看答案键。要是评委也得点头，练之前是 117，练之后是 119。）**老老实实量出来的“没用”，也是一个结果。**

## 真公司里是什么样

| 这里 | 生产环境 |
|---|---|
| 640 道同一类的题 | 产品的其他任务也要考。{{#a_bad_day_at_the_provider}}里，有个模型自己的考试过了，到隔壁柜台却不行 |
| 一个适配器 | 常常有好几个，一个任务一个，盖在同一个模型上 |
| 显存和秒数 | 月底的账单：显卡每小时的价钱 ÷ 每小时办成多少件事 |

## 你来改一处

一批放几段，白算得最多？随便排，试试 2、8 和 32。
""",
        ),
        code("""
for at_once in (2, 8, 32):
    print(f"{at_once:2} «at once|段一批»: {wasted(mixed, at_once):.0%}   «sorted|排好序»: {wasted(sorted(lengths), at_once):.1%}")
"""),
        md(
            """
The more conversations you put together, the more likely it is that a very long one is among them, and all the others are filled up to it. That's why grouping similar lengths saved more padding in the larger batches we tested.

## Check yourself

1. A colleague: “The 8-bit version lost five questions. Quantization damages the model.” What do you answer?
2. Your provider charges cached tokens at a tenth. Where in the prompt do you put today's date: at the beginning or at the end?
3. Storing the model in 4 bits during training saved a third of the peak. How would you save the rest?

<details><summary>Answers</summary>

1. Even the unchanged model flips 11 answers by itself. The 8-bit version flips 21, 8 for the better and 13 for the worse: more movement, but hardly in one direction, and the range includes zero. The interval runs from −2.2 to +0.6 percentage points, so it is compatible with a small loss or a small gain.
2. At the end. At the beginning it changes the first lines every day, and nothing behind it can come from the cache.
3. The rest is the arithmetic of long conversations: use shorter ones, or cut long tool results before training.

</details>
""",
            """
一批放得越多，越容易碰上特别长的一段，其他的全要补到和它一样长。在这次测试里，每批放的对话越多，按长度分组能省掉的空位就越多。

## 自测

1. 同事说：“8 位的版本少对了 5 道，量化伤模型。”你怎么回答？
2. 厂商对缓存里的 token 只收十分之一。今天的日期应该放在提示词的开头还是末尾？
3. 训练时把模型存成 4 位，峰值省了三分之一。剩下的怎么省？

<details><summary>答案</summary>

1. 什么都不改，自己就会变 11 道。8 位的版本变了 21 道：8 道变好、13 道变差。动得多一些，但算不上偏向哪一边，区间里有零。区间从 −2.2 到 +0.6 个百分点，小幅变差和小幅变好都有可能。
2. 末尾。放在开头，每天第一行就变了，它后面的一点都用不上缓存。
3. 剩下的是长对话的中间结果：用短一点的对话，或者训练前先把很长的工具结果截短。

</details>
""",
        ),
        *exercise(
            (
                """
Write `cost(sent, from_cache, written)`. Split the input tokens into cached and uncached parts. Charge each part once at its own rate and add the cost of the output tokens. `PRICE` gives dollars per million tokens, so convert the total to dollars.
""",
                """
写出 `cost(sent, from_cache, written)`。先把输入的 `sent` 个 token 分成命中缓存和没命中两部分，各按各的单价计费，再加上输出 `written` 个 token 的费用。`PRICE` 给的是每百万个 token 的美元价格，别忘了换算。
""",
            ),
            """
PRICE = {"sent": 0.40, "cached": 0.04, "written": 1.60}     # «dollars per million tokens (invented)|美元，每百万 token（编的价格）»

def cost(sent, from_cache, written):
    \"\"\"«from_cache is a share: 0.74 means that 74% of `sent` came from the cache.|from_cache 是比例：0.74 的意思是，送进去的有 74% 命中缓存。»\"\"\"
    # «your lines go here|你的代码写在这里»
    return 0.0
""",
            """
with_cache, without = cost(29_212, 0.744, 700), cost(29_212, 0, 700)
print("✓ «right|对了»" if abs(with_cache - 0.00498) < 0.00002 else "«not yet|还不对»", f"{with_cache:.5f}")
if with_cache:
    print(f"«for one dollar|一美元能答»: {1 / with_cache:.0f} «questions with the cache|道题，有缓存»; {1 / without:.0f} «without|道，没有缓存»")
""",
            """
PRICE = {"sent": 0.40, "cached": 0.04, "written": 1.60}

def cost(sent, from_cache, written):
    cached = sent * from_cache
    fresh = sent - cached
    dollars = fresh * PRICE["sent"] + cached * PRICE["cached"] + written * PRICE["written"]
    return dollars / 1_000_000
""",
        ),
        md(
            """
## What you say in tomorrow's stand-up

> I looked at where the money goes before saving it. For training, a method that adjusts one percent of the model brought the memory for the numbers from 70 GiB to less than 10. Sorting conversations by length removed a third of the work. For serving, I first asked the same model twice: 11 of 640 answers changed by themselves. The 4-bit version changed 25, evenly both ways, with 60% less memory. And one idea backfired: throwing old results away made each question
> about twice as expensive in the worst case, because it breaks the prompt cache.
""",
            """
## 明天站会上怎么说

> 省钱之前，我先看钱花在哪。训练时只调整模型的百分之一，存放这些数字要的显存，从 70 GiB 降到不到 10 GiB。把对话按长短排好序，省掉三分之一的白工。部署时，我先把同一个模型问了两遍：640 道题里有 11 道自己就会变。4 位的版本变了 25 道，变好变差各一半，显存少六成。
> 还有一个主意适得其反：把旧的结果扔掉，每道题反而更贵，最多贵了一倍多，因为提示词缓存用不上了。
""",
        ),
    ],
    cards=[
        Card(
            ("How much memory does a model need?", "一个模型要多少内存？"),
            (
                "Number of parameters × bytes for each. 4.67 billion × 2 bytes (16 bits) = 8.7 GiB. In 4 bits a little over a third of that in practice.",
                "参数个数 × 每个几字节。46.7 亿 × 2 字节（16 位）= 8.7 GiB。压到 4 位，实际大约是三分之一多一点。",
            ),
        ),
        Card(
            ("What is LoRA?", "什么是 LoRA？"),
            (
                "Freeze the base model and train two small matrices for each weight matrix we choose to adapt. In our run we trained about 1.3% as many parameters as the base model has. We save the changes as an adapter.",
                "固定基础模型的参数，只给选中的参数表各配两张小表，训练这两张小表。这次训练的参数量约为基础模型的 1.3%。学到的调整可以单独存成适配器。",
            ),
        ),
        Card(
            ("How does a prompt cache save money, and how do you break it?", "提示词缓存怎么省钱？怎么会失效？"),
            (
                "The server reuses its work on an identical *beginning*. So: fixed things first, changing things last. Whoever changes something in the middle pays for everything behind it.",
                "服务器会复用**开头**完全一样的部分。所以不变的放前面，会变的放最后。中间改一处，后面的全部重新收费。",
            ),
        ),
        Card(
            ("Is a difference of three questions in 640 real?", "640 道题里差 3 道，算数吗？"),
            (
                "No. Ask the same model twice, and 11 answers change by themselves, some for the better, some for the worse. With that much noise, three more or three fewer say nothing.",
                "不算。把同一个模型问两遍，自己就有 11 道变了，有的变好，有的变差。噪声这么大，多 3 道、少 3 道都说明不了什么。",
            ),
        ),
        Card(
            ("Which questions teach a model something in reinforcement learning?", "强化学习里，哪些题能教会模型东西？"),
            (
                "Those it sometimes gets right. Always right or always wrong gives every attempt the same reward. Here only 16% of the questions were useful.",
                "它有时对、有时错的。次次对或者次次错，每次尝试的奖励都一样，学不到东西。这里只有 16% 的题有用。",
            ),
        ),
    ],
    review=Review(
        title=("Tell the model what time it is", "告诉模型现在几点"),
        says=(
            "It kept getting the date wrong. Now the first line says it, to the second.",
            "它老是弄错日期。现在第一行就写清楚，精确到秒。",
        ),
        diff="""
-SYSTEM_PROMPT = "You are TradeAssist. ..."
+SYSTEM_PROMPT = f"It is {datetime.now():%Y-%m-%d %H:%M:%S}. You are TradeAssist. ..."
""",
        answer=(
            "The cache only helps while the *beginning* of the prompt stays the same. With the seconds in front every request begins differently, and nothing can be taken from the cache any more. For our research agent a question would then cost three times as much: 29,212 tokens at the full price, where today they cost as much as 9,652. Put the date at the end, next to the customer's message, and leave out the time.",
            "缓存管用的前提，是提示词的**开头**一直不变。把秒数放在最前面，每个请求的开头都不一样，缓存里的一点都用不上了。拿我们的研究 agent 来算，一道题要贵到三倍：29,212 个 token 全按原价算，而现在只相当于 9,652 个的钱。日期放到最后，挨着客户的那句话；时分秒就别写了。",
        ),
    ),
    source=(
        "Qwen3.5-4B, trained and served on an A100 and an L4 between 2026-12-22 and 12-23. `smaller_model.json.gz` holds one line per question: right or wrong, and seconds.",
        "Qwen3.5-4B，2026-12-22 到 12-23 在 A100 和 L4 上训练、部署。`smaller_model.json.gz` 里每道题一条：对错和用时。",
    ),
    notebooks=["10_student_sft", "13_student_grpo", "15_student_quantized", "18_trimmed_context"],
)
