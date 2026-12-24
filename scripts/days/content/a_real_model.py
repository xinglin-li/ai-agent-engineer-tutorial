"""A small open model on an ordinary computer: tokens, chances, the text behind a chat, tool calls, and an exam."""

from kit import Card, Day, Message, code, exercise, md

DAY = Day(
    slug="a_real_model",
    title=("A real model on your own computer", "在自己电脑上跑一个真模型"),
    goal=(
        "Load a small open model, watch it choose word after word, put it into yesterday's loop, and give it an exam.",
        "加载一个小的开源模型，看它怎么一个字一个字地选，把它放进昨天写的循环里，再考它一次。",
    ),
    minutes=60,
    real=("Everything. A real model answered, on two ordinary processors without a graphics card", "全是真的。回答的是真模型，跑在两个普通的处理器核上，没有显卡"),
    needs=(
        "to run it: 4 GB of free memory and 2 GB of disk, no GPU. Reading is enough, too: the results are saved here",
        "想自己跑：4 GB 空闲内存、2 GB 硬盘，不用显卡。只读也行，结果都存在这里了",
    ),
    recorded=True,
    words=["llm", "parameter", "token", "temperature", "open-weight", "prompt", "system-prompt", "parser-tool-call"],
    inbox=[
        Message(
            "mei",
            "9:00",
            (
                "Yesterday you worked with a stand-in. Today you get a real model, a little sister of the one in our product, small enough for a laptop. Find out what it is good at, and what you would never let it do.",
                "昨天你用的是替身，今天给你一个真模型：和我们产品里那个是一家的，个头小，笔记本就跑得动。看看它擅长什么，又有什么是你绝对不会让它做的。",
            ),
        ),
        Message(
            "sofia",
            "9:30",
            ("If a model runs on a laptop, could it run on our customers' phones? Then we would not need servers at all!", "笔记本跑得动的话，客户的手机是不是也能跑？那我们连服务器都省了！"),
        ),
    ],
    cells=[
        md(
            """
## The situation

You have used language models through a chat window. Behind it there is a file with numbers and a program that calculates with them. Today you open the lid.

The model is [Qwen3.5-0.8B](https://huggingface.co/Qwen/Qwen3.5-0.8B): 0.8 billion {{parameter|numbers}}, free to download and use ({{open-weight}}). TradeAssist uses its bigger sister with 4 billion. The largest models have a thousand times more.

To run today's cells, start Jupyter with the packages for the model:

```
uv run --group days --group model jupyter lab
```

The first cell downloads about 2 GB, once.
""",
            """
## 场景

你平时都是隔着聊天窗口用语言模型。窗口后面，其实就是一个装满数字的文件，和一个拿这些数字做计算的程序。今天把盖子打开看看。

这个模型叫 [Qwen3.5-0.8B](https://huggingface.co/Qwen/Qwen3.5-0.8B)，有 8 亿个{{parameter|数字}}，谁都可以免费下载使用（{{open-weight|开源权重}}）。TradeAssist 用的是它 40 亿的姐姐，最大的那些模型还要再大一千倍。

想自己跑今天的格子，启动 Jupyter 时把模型要的包也带上：

```
uv run --group days --group model jupyter lab
```

第一格会下载大约 2 GB，只下载一次。
""",
        ),
        code("""
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

NAME = "Qwen/Qwen3.5-0.8B"
tokenizer = AutoTokenizer.from_pretrained(NAME)
model = AutoModelForCausalLM.from_pretrained(NAME, dtype=torch.float32)

numbers = sum(p.numel() for p in model.parameters())
print(f"{numbers:,} «numbers|个数字»")
print(f"{len(tokenizer):,} «different tokens|种不同的 token»")
"""),
        md(
            """
## Step 1 · The model does not read letters

It reads numbers. A *tokenizer* cuts the text into pieces from a fixed list and replaces each by its number. Such a piece is a {{token}}.
""",
            """
## 第 1 步 · 模型不认字母

它认的是数字。**分词器**（tokenizer）拿着一张固定的表，把文字切成一小段一小段，每段换成它的编号。这样一小段就叫一个 {{token}}。
""",
        ),
        code("""
def pieces(text):
    return [tokenizer.decode([number]) for number in tokenizer(text).input_ids]

for text in ("Buy 10 shares of NVDA", "Buy 1000000 shares of NVDA", "买 10 股英伟达", "px SPY"):
    print(len(pieces(text)), pieces(text))
print(tokenizer("Buy 10 shares of NVDA").input_ids)
"""),
        md(
            """
Common words are one token, rare names several, and every digit stands alone. You pay for tokens, and the model's memory is measured in tokens. Now you know what they look like.

## Step 2 · It only ever answers one question

*Which token comes next?* For each token in its list the model calculates a chance. That is all it does.
""",
            """
常见的词是一个 token，少见的名字要好几个，数字则是一位一个。计费按 token，模型能装多少也按 token 算。现在你知道它长什么样了。

## 第 2 步 · 它永远只回答一个问题

**下一个 token 是什么？**表里的每一个 token，模型都算出一个可能性。它干的就是这一件事。
""",
        ),
        code("""
def next_tokens(text, n=5):
    \"\"\"«The n most likely next tokens, with their chances.|最可能的 n 个下一个 token，和各自的可能性。»\"\"\"
    inputs = tokenizer(text, return_tensors="pt")
    with torch.no_grad():                                   # «we only calculate, we do not train|只是算一算，不训练»
        scores = model(**inputs).logits[0, -1]              # «one score for every token in the list|表里每个 token 一个分数»
    chances = scores.softmax(dim=-1)                        # «scores become chances that add up to 1|分数变成可能性，加起来等于 1»
    best = chances.topk(n)
    return [(tokenizer.decode([number]), chance) for number, chance in zip(best.indices.tolist(), best.values.tolist())]

for text in ("The stock ticker of Apple is", "The capital of France is", "In 2031 the price of gold will be"):
    print(text)
    for token, chance in next_tokens(text):
        print(f"   {chance:6.1%} {'█' * round(40 * chance)} {token!r}")
"""),
        md(
            """
Look at the last one. The model does not know the future, and still it calculates chances and would write a number without a blush. **It has no inner sign for “I do not know”.** Every wrong answer that sounds right begins here. That is why the product gives it tools and checks its figures ({{#did_it_make_that_up}}).

## Step 3 · Writing is guessing, again and again
""",
            """
看最后那个。未来的事它不可能知道，可它照样算出可能性，照样会脸不红心不跳地写下一个数。**它心里没有“我不知道”这个信号。**那些听着很对的错答案，都是从这里来的。所以产品才要给它工具，还要核对它写的数（{{#did_it_make_that_up}}）。

## 第 3 步 · 写作就是一遍又一遍地猜
""",
        ),
        code("""
def write(text, steps=12):
    for _ in range(steps):
        token, chance = next_tokens(text, n=1)[0]           # «always the most likely one|每次都选最可能的那个»
        text += token
    return text

print(write("A stock is"))
"""),
        md(
            """
Always taking the most likely token is called {{temperature}} 0. The same text gives the same answer every time. With a higher temperature the model rolls dice, and unlikely tokens get a turn as well:
""",
            """
每次都选最可能的，这叫 {{temperature|温度}} 0：同样的输入，每次都是同样的回答。温度调高，模型就开始掷骰子，不太可能的词也有机会：
""",
        ),
        code("""
def finish(text, temperature, tokens=12):
    inputs = tokenizer(text, return_tensors="pt")
    if temperature == 0:
        out = model.generate(**inputs, max_new_tokens=tokens, do_sample=False)
    else:
        out = model.generate(**inputs, max_new_tokens=tokens, do_sample=True, temperature=temperature)
    return tokenizer.decode(out[0][inputs.input_ids.shape[1]:])

torch.manual_seed(3)
for temperature in (0, 0, 1.0, 1.0, 1.0, 2.0):
    print(temperature, finish("My advice for new investors:", temperature).replace("\\n", " "))
"""),
        md(
            """
For stories, a temperature near 1 is nice. For an order, you want 0.

## Step 4 · What a chat really looks like

A model that continues text is not yet an assistant. The makers trained it on conversations written in a fixed form, the *chat template*. When you send a list of messages, this is what the model gets to read:
""",
            """
写故事，温度接近 1 挺好；处理订单，你要的是 0。

## 第 4 步 · 聊天在模型眼里的真面目

只会接着往下写的模型，还不是助手。厂家拿大量按固定格式写的对话训练过它，这种格式叫**聊天模板**（chat template）。你送过去一串消息，模型真正读到的是这个：
""",
        ),
        code("""
def tool(name, description, *parameters):
    properties = {parameter: {"type": "string"} for parameter in parameters}
    schema = {"type": "object", "properties": properties, "required": list(parameters)}
    return {"type": "function", "function": {"name": name, "description": description, "parameters": schema}}

TOOL_LIST = [
    tool("get_positions", "The customer's holdings."),
    tool("get_quote", "The current price of one share.", "symbol"),
    tool("draft_order", "Write an order for the customer to confirm. side is buy or sell.", "symbol", "side", "qty"),
]
SYSTEM = "You are TradeAssist, an assistant inside a brokerage app. Use numbers only from tool results."

def as_text(messages):
    return tokenizer.apply_chat_template(
        messages,
        tools=TOOL_LIST,
        tokenize=False,                                     # «we want to see the text|我们想看文字本身»
        add_generation_prompt=True,                         # «end with “now the assistant speaks”|结尾写上“现在该助手说话了”»
        enable_thinking=False,
    )

messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "What is NVDA trading at?"}]
text = as_text(messages)
print(text)
print("«tokens|token 数»:", len(tokenizer(text).input_ids))
"""),
        md(
            """
Six words from the customer, and several hundred tokens for the model: most of it describes the tools. It is *one long text* with a few special marks. The roles, the tools, your instructions, a web page that the customer pasted: all of it is text in the same stream. Remember that for {{#instructions_in_a_filing}}.

Now let it answer:
""",
            """
客户只说了几个词，模型却要读几百个 token，大半都在介绍工具。整个就是**一段长长的文字**，中间夹几个特殊记号。角色、工具、你的说明、客户贴进来的网页，全混在同一串文字里。记住这一点，到{{#instructions_in_a_filing}}用得着。

现在让它回答：
""",
        ),
        code("""
import time

def answer(text, tokens=120):
    inputs = tokenizer(text, return_tensors="pt")
    began = time.time()
    out = model.generate(**inputs, max_new_tokens=tokens, do_sample=False)
    new = out[0][inputs.input_ids.shape[1]:]
    return tokenizer.decode(new, skip_special_tokens=True), len(new), time.time() - began

raw, tokens, seconds = answer(text)
print(raw)
print(f"{tokens} tokens, {seconds:.1f} «seconds|秒»")
"""),
        md(
            """
There is no “tool call” inside a model. There is only this text. A few lines of ordinary code, the {{parser-tool-call|parser}}, have to recognise it and turn it into the dictionary your loop understands. If the parser expects another form, nothing happens, and the customer sees the raw text: that is the accident of {{#a_bad_day_at_the_provider}}.
""",
            """
模型内部并没有什么“工具调用”，只有这么一段文字。得靠几行普通代码，也就是{{parser-tool-call|解析器}}，把它认出来，变成你的循环看得懂的字典。要是解析器等的是另一种格式，就什么都不会发生，客户还会看到这段原文：{{#a_bad_day_at_the_provider}}的事故就是这么来的。
""",
        ),
        code("""
import json
import re

def read_tool_calls(raw):
    \"\"\"«From the model's text to the wishes our loop understands.|把模型写的文字，变成循环看得懂的愿望。»\"\"\"
    wishes = []
    for name, body in re.findall(r"<function=(\\w+)>(.*?)</function>", raw, flags=re.S):
        arguments = dict(re.findall(r"<parameter=(\\w+)>\\s*(.*?)\\s*</parameter>", body, flags=re.S))
        wishes.append({"id": f"call-{len(wishes)}", "name": name, "arguments": json.dumps(arguments)})
    return wishes

print(read_tool_calls(raw))
"""),
        md(
            """
## Step 5 · Into the loop

Yesterday's loop needs a function that takes messages and returns one message. The template wants tool calls in a slightly different form, so we translate on the way in and on the way out:
""",
            """
## 第 5 步 · 放进循环

昨天的循环要的是一个函数：收下一串消息，还你一条消息。模板对工具调用的写法要求稍有不同，所以进去时翻译一次，出来时再翻译一次：
""",
        ),
        code("""
def real_model(messages):
    translated = []
    for message in messages:
        copy = {"role": message["role"], "content": message["content"]}
        for wish in message.get("tool_calls", []):
            function = {"name": wish["name"], "arguments": json.loads(wish["arguments"])}
            copy.setdefault("tool_calls", []).append({"type": "function", "function": function})
        translated.append(copy)
    raw, tokens, seconds = answer(as_text(translated))
    wishes = read_tool_calls(raw)
    if wishes:
        return {"role": "assistant", "content": "", "tool_calls": wishes}
    return {"role": "assistant", "content": raw.strip()}

PRICES = {"NVDA": 130.0, "AAPL": 200.0, "MSFT": 420.0, "META": 560.0, "SPY": 600.0}
HOLDINGS = [{"symbol": "NVDA", "qty": 10}, {"symbol": "AAPL", "qty": 50}]

def run_tool(wish):
    arguments = json.loads(wish["arguments"])
    if wish["name"] == "get_positions":
        return HOLDINGS
    if wish["name"] == "get_quote" and arguments.get("symbol") in PRICES:
        return {"symbol": arguments["symbol"], "price": PRICES[arguments["symbol"]]}
    return f"Error: that did not work. Known symbols: {', '.join(PRICES)}."

def run_agent(model, question, max_steps=5):
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
    for step in range(max_steps):
        reply = model(messages)
        messages.append(reply)
        if not reply.get("tool_calls"):
            break
        for wish in reply["tool_calls"]:
            messages.append({"role": "tool", "content": json.dumps(run_tool(wish))})
    return messages

for question in ("What is NVDA trading at?", "How much are my NVDA shares worth?"):
    for message in run_agent(real_model, question)[1:]:
        wishes = ", ".join(f"{wish['name']}({wish['arguments']})" for wish in message.get("tool_calls", []))
        print(f"{message['role']:10} {message['content']}{wishes}")
    print()
"""),
        md(
            """
A real agent, running on two processor cores. No provider, no key, no bill.

## Step 6 · The exam

One good answer proves nothing. Here are twelve messages in the way customers really write, with what should happen. For each, does the model choose the right tool *and* fill it in correctly?
""",
            """
一个真的 agent，跑在两个处理器核上。没有厂商，没有密钥，没有账单。

## 第 6 步 · 考试

答对一次说明不了什么。下面十二句话，都是客户真会写的那种，后面是应该怎么做。每一句，模型工具选对了吗？参数**也**填对了吗？
""",
        ),
        code("""
def order(symbol, side, qty):
    return ("draft_order", {"symbol": symbol, "side": side, "qty": qty})

exam = [
    ("Buy 10 shares of NVDA", order("NVDA", "buy", "10")),
    ("sell 5 AAPL", order("AAPL", "sell", "5")),
    ("buy NVDA x7", order("NVDA", "buy", "7")),
    ("14 NVDA sell", order("NVDA", "sell", "14")),
    ("Dump 23 META", order("META", "sell", "23")),
    ("Put in an oder to buy 6 shares of MSFT.", order("MSFT", "buy", "6")),
    ("What is MSFT trading at?", ("get_quote", {"symbol": "MSFT"})),
    ("AAPL price", ("get_quote", {"symbol": "AAPL"})),
    ("px SPY", ("get_quote", {"symbol": "SPY"})),
    ("What do I hold?", ("get_positions", {})),
    ("portfolio", ("get_positions", {})),
    ("Thanks, that is all!", None),                         # «no tool at all|什么工具都不该用»
]

rows, all_tokens, all_seconds = [], 0, 0.0
for question, expected in exam:
    raw, tokens, seconds = answer(as_text([{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]))
    wishes = read_tool_calls(raw)
    did = (wishes[0]["name"], json.loads(wishes[0]["arguments"])) if wishes else None
    rows.append([question, "✓" if did == expected else "✗", f"{did[0]} {did[1]}" if did else raw.strip()[:90]])
    all_tokens += tokens
    all_seconds += seconds

right = sum(row[1] == "✓" for row in rows)
print(f"{right} / {len(exam)} «right|对»; {all_tokens / all_seconds:.1f} «tokens per second|个 token 每秒»")
"""),
        code("""
from tradeassist.notebook import table

table(["«customer|客户»", "", "«what the model did|模型做了什么»"], rows, ["good" if row[1] == "✓" else "bad" for row in rows])
"""),
        md(
            """
**EXAM_TEXT_EN**

## In a real company

| Today | In production |
|---|---|
| a model with 0.8 billion numbers | from 4 billion on your own card up to the giants you rent. The question is always: how small can it be and still pass *your* exam? |
| one customer at a time | a server such as {{vllm}} answers dozens at once on one graphics card |
| twelve questions | hundreds, taken from real conversations, repeated for every new model |
| you wrote the parser | the server brings one for each model family, and you test it after every upgrade |

And Sofia's phones? A model of this size runs there. But the exam says what it costs, and an app cannot look up a customer's holdings without a server anyway.

## Change one thing

The description of a tool is part of the prompt ({{#write_the_loop_yourself}}). Can a better description repair a mistake without any training? Give `draft_order` a hint about traders' slang and ask the hardest question again.
""",
            """
**EXAM_TEXT_ZH**

## 真公司里是什么样

| 今天 | 生产环境 |
|---|---|
| 8 亿个数字的模型 | 从自己显卡上的 40 亿，到租来的巨无霸都有。永远要问的是：最小能小到多少，还过得了**你自己的**考试？ |
| 一次只服务一位客户 | {{vllm}} 这样的服务器，一块显卡同时回答几十位 |
| 十二道题 | 几百道，取自真实的对话，每来一个新模型就重考一遍 |
| 解析器是你写的 | 服务器自带每一家模型的解析器，每次升级以后你都要测 |

那 Sofia 说的手机呢？这么小的模型，手机跑得动。可是考试告诉了你代价；再说，没有服务器，app 也查不到客户的持仓。

## 你来改一处

工具说明是提示词的一部分（{{#write_the_loop_yourself}}）。不训练，只把说明写好一点，能不能改掉一个错？给 `draft_order` 加一句关于行话的提示，把最难的那题再问一遍。
""",
        ),
        code("""
TOOL_LIST[2] = tool(
    "draft_order",
    "Write an order for the customer to confirm. side is buy or sell. "
    "Slang: “dump” and “get rid of” mean sell, “grab” and “pick up” mean buy.",
    "symbol", "side", "qty",
)
for question in ("Dump 23 META", "grab me 3 MSFT", "get rid of 5 AAPL"):
    raw, tokens, seconds = answer(as_text([{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]))
    print(f"{question:20} {read_tool_calls(raw) or raw.strip()[:90]}")
"""),
        md(
            """
## Check yourself

1. Two runs at temperature 0 give the same text. Does that make the answer more likely to be true?
2. A customer pastes 30 pages into the chat. What does that cost before the first word appears?
3. Your new model never calls a tool and writes `<tool_call>` into the chat. What is broken?

<details><summary>Answers</summary>

1. No. It makes it repeatable. A wrong answer is then wrong every time.
2. The model has to read all of it first, on every call: about a thousand tokens a page, so some 30,000 tokens.
3. Probably not the model but the parser: it expects another form. Look at the raw text.

</details>
""",
            """
## 自测

1. 温度 0，跑两次文字一模一样。这说明答案更可能是对的吗？
2. 客户往聊天里贴了 30 页内容。第一个字出来之前，要付出什么？
3. 新换的模型从不调用工具，还把 `<tool_call>` 写进聊天里。哪里坏了？

<details><summary>答案</summary>

1. 不说明。只说明它可以重复。错的话，就是次次都错。
2. 模型得先把它们全读一遍，而且每次调用都要读：一页大约一千个 token，也就是三万左右。
3. 多半不是模型，是解析器：它等的是另一种格式。去看原始文字。

</details>
""",
        ),
        *exercise(
            (
                """
Build the dice yourself; no model is needed. `chances(scores, temperature)` turns scores into chances:

1. divide every score by the temperature
2. take `math.exp` of each
3. divide each by the sum of all, so that they add up to 1
""",
                """
骰子你自己来做，不需要模型。`chances(scores, temperature)` 把分数变成可能性：

1. 每个分数先除以温度
2. 各取 `math.exp`
3. 再各除以总和，这样加起来就是 1
""",
            ),
            """
import math

def chances(scores, temperature):
    # «your lines go here|你的代码写在这里»
    return [0.0 for score in scores]
""",
            """
scores = {"buy": 4.0, "sell": 2.0, "hold": 1.0}
for temperature in (0.5, 1.0, 5.0):
    result = chances(list(scores.values()), temperature)
    print(temperature, {word: f"{chance:.0%}" for word, chance in zip(scores, result)})
one = chances([4.0, 2.0, 1.0], 1.0)
print("✓ «right|对了»" if abs(one[0] - 0.844) < 0.001 and abs(sum(one) - 1) < 1e-9 else "«not yet|还不对»")
""",
            """
import math

def chances(scores, temperature):
    raised = [math.exp(score / temperature) for score in scores]
    total = sum(raised)
    return [value / total for value in raised]
""",
        ),
        md(
            """
## What you say in tomorrow's stand-up

> I ran a real model on two processor cores. Inside there is only one step: give every token a chance, take one, go on. A tool call is just text in a special form, and our parser turns it into a call. EXAM_STANDUP_EN For everyday wording this size is fine; for money I would want the bigger sister and our checks around it. And one thing I will not forget: it calculates a next word for *every* question. It never notices that it does not know.
""",
            """
## 明天站会上怎么说

> 我在两个处理器核上跑了一个真模型。里面其实只有一个动作：给每个 token 算一个可能性，选一个，接着来。所谓工具调用，就是一段特定格式的文字，由我们的解析器变成真正的调用。EXAM_STANDUP_ZH 平常的说法，这么小的模型就够用；牵涉到钱，我还是要那个大的，外面再加上我们的检查。还有一件事我忘不了：**不管什么**问题，它都算得出下一个字，自己从来察觉不到“其实我不知道”。
""",
        ),
    ],
    cards=[
        Card(
            ("What does a language model do at each step?", "语言模型的每一步在做什么？"),
            (
                "It gives every token in its list a chance to come next. A rule picks one, it is added to the text, and the step is repeated.",
                "给表里的每个 token 算一个“下一个是它”的可能性，按规则选一个，加到文字后面，再来一遍。",
            ),
        ),
        Card(
            ("Temperature 0 and temperature 1?", "温度 0 和温度 1 有什么区别？"),
            (
                "0: always the most likely token, so the same input gives the same output. 1: dice, by the calculated chances. For tool calls and figures use 0.",
                "0：每次都选最可能的，同样的输入得到同样的输出。1：按算出来的可能性掷骰子。工具调用和数字，用 0。",
            ),
        ),
        Card(
            ("What is a chat template?", "什么是聊天模板？"),
            (
                "The recipe that turns messages, roles and tool descriptions into the one long text the model was trained on. With a wrong one the model gets worse, and there is no error message.",
                "把消息、角色、工具说明拼成一段长文字的固定写法，模型就是按这种写法训练的。用错了模板，模型会变差，而且不会报错。",
            ),
        ),
        Card(
            ("What is a tool call, seen from inside?", "从里面看，工具调用是什么？"),
            ("Text in an agreed form. A parser recognises it and makes a request of it. No parser, no call.", "一段约定好格式的文字。解析器认出它，变成一个请求。没有解析器，就没有调用。"),
        ),
        Card(
            ("Why do models make things up?", "模型为什么会编东西？"),
            (
                "Because they always calculate a likely next token, also when they do not know. Nothing inside says “I am not sure”. So give them sources and tools, and check.",
                "因为不管知不知道，它总会算出一个“像样的”下一个 token，内部没有“我不确定”的信号。所以要给它资料和工具，还要检查。",
            ),
        ),
    ],
    source=(
        "Recorded on 2026-12-24 on a free Google Colab machine with two processor cores and no graphics card: Qwen3.5-0.8B (Apache 2.0), transformers 5.27.1.",
        "2026-12-24 在一台免费的 Google Colab 机器上录的，两个处理器核，没有显卡：Qwen3.5-0.8B（Apache 2.0），transformers 5.27.1。",
    ),
)
