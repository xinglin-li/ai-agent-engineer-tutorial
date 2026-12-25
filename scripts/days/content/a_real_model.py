"""A small open model on an ordinary computer: tokens, chances, the text behind a chat, tool calls, an exam, and a newer model that fails it."""

from kit import Card, Day, Message, Review, code, exercise, md

DAY = Day(
    slug="a_real_model",
    title=("A real model on your own computer", "在自己电脑上跑一个真模型"),
    goal=(
        "Load a small open model, watch it choose word after word, put it into yesterday's loop, and let an exam decide whether a newer model is the better one.",
        "加载一个小的开源模型，看它怎么一个字一个字地选，把它放进昨天写的循环里；再用一场考试决定，要不要换成更新的模型。",
    ),
    topics="tokens · temperature · chat template · model choice",
    asked=("How do you decide which model to use?", "你怎么决定用哪个模型？"),
    minutes=70,
    real=("Everything. Two real models answered, on two ordinary processor cores without a graphics card", "全是真的。回答的是两个真模型，跑在两个普通的处理器核上，没有显卡"),
    needs=(
        "to run it: 8 GB of free memory and 4 GB of disk, no graphics card. Reading is enough, too: the results are saved here",
        "想自己跑：8 GB 空闲内存、4 GB 硬盘，不用显卡。只读也行，结果都存在这里了",
    ),
    recorded=True,
    words=["llm", "parameter", "token", "temperature", "open-weight", "prompt", "system-prompt", "parser-tool-call"],
    inbox=[
        Message(
            "mei",
            "9:00",
            (
                "Yesterday you worked with a stand-in. Today you get a real model, a small relative of the one in our product. It runs on a laptop. Find out what it is good at, and what you would never let it do.",
                "昨天你用的是替身，今天给你一个真模型：和我们产品里那个是一家的，个头小，笔记本就跑得动。看看它擅长什么，又有什么是你绝对不会让它做的。",
            ),
        ),
        Message(
            "sofia",
            "9:30",
            (
                "The same company has brought out a **newer and bigger** one! It says “excels in tool calling” on its page. Can we just switch? It takes a minute, no?",
                "他们家出了一个**更新、更大**的！主页上写着“工具调用能力出色”。直接换过去不就行了？也就一分钟的事吧？",
            ),
        ),
    ],
    cells=[
        md(
            """
## The situation

You have used language models through a chat window. Behind it there is a file with numbers and a program that calculates with them. Today you open the lid.

The model is [Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B) from April 2025: about 600 million {{parameter|numbers}}, free to download and use ({{open-weight}}). TradeAssist uses a relative with more than 4 billion. The largest open models have about a trillion, more than a thousand times as many as this one.

To run today's cells, start Jupyter with the packages for the model:

```
uv run --group days --group model jupyter lab
```

The first cell downloads 1.5 GB, once.
""",
            """
## 场景

你平时都是隔着聊天窗口用语言模型。窗口后面，其实就是一个装满数字的文件，和一个拿这些数字做计算的程序。今天把盖子打开看看。

这个模型叫 [Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B)，2025 年 4 月发布，大约有 6 亿个{{parameter|数字}}，谁都可以免费下载使用（{{open-weight|开放权重}}）。TradeAssist 用的是它的一个亲戚，有 40 多亿个数字；最大的开放模型大约有一万亿个，是今天这个的一千多倍。

想自己跑今天的格子，启动 Jupyter 时把模型要的包也带上：

```
uv run --group days --group model jupyter lab
```

第一格会下载 1.5 GB，只下载一次。
""",
        ),
        code("""
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

def load(name):
    return AutoTokenizer.from_pretrained(name), AutoModelForCausalLM.from_pretrained(name, dtype=torch.float32)

tokenizer, model = load("Qwen/Qwen3-0.6B")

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
Common words are one token, rarer names several, and every digit stands alone. (The odd signs in the Chinese line are one character cut into three pieces: a token does not have to be a whole character.) You pay for tokens, and how much a model can read is measured in tokens. Now you know what they look like.

## Step 2 · It only ever answers one question

*Which token comes next?* For each token in its list the model calculates a chance. That is all it does.
""",
            """
常见的词是一个 token，少见的名字要好几个，数字则是一位一个。（中文那行的怪符号，是一个“股”字被切成了三段：一个 token 不一定是一个完整的字。）计费按 token，模型一次能读多少也按 token 算。现在你知道它长什么样了。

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
The four lines that do the work:

| Line | What it does |
|---|---|
| `tokenizer(text, return_tensors="pt")` | the text becomes numbers, packed the way PyTorch wants them (`torch`, the library that does all the calculating) |
| `model(**inputs).logits[0, -1]` | runs the model once. After each piece of the text it has a score for every token in its list; `[0, -1]` takes our only text and its last position |
| `scores.softmax(dim=-1)` | turns the scores into chances. At the end of the day you write this one yourself |
| `chances.topk(n)` | the n largest, and where they stand in the list |

Now look at the last text. The model cannot know the future, and still it is ready with a dollar sign, and a number would follow without a blush. **No step stops and says “I do not know”.** When a model is unsure, the chances are often spread over more tokens, but one of them is written all the same. Many a wrong answer that sounds right begins here. That is why the product gives it tools and checks its figures ({{#did_it_make_that_up}}).

## Step 3 · Writing is guessing, again and again
""",
            """
干活的是这四行：

| 这一行 | 做什么 |
|---|---|
| `tokenizer(text, return_tensors="pt")` | 文字变成编号，装成 PyTorch 要的样子（`torch`，所有计算都由这个库来做） |
| `model(**inputs).logits[0, -1]` | 把模型跑一遍。文字的每一小段后面，它都给表里的每个 token 打一个分；`[0, -1]` 取的是我们唯一这段文字的最后一个位置 |
| `scores.softmax(dim=-1)` | 把分数变成可能性。今天最后，你会自己把这一步写出来 |
| `chances.topk(n)` | 最大的 n 个，以及它们在表里的位置 |

再看最后那句话。未来的事它不可能知道，可它已经准备好写美元符号了，接下来就会脸不红心不跳地写出一个数。**没有哪一步会停下来说“我不知道”。**拿不准的时候，可能性往往会分散到更多的 token 上，可它照样会挑一个写出来。很多听着很对的错答案，就是这么来的。所以产品才要给它工具，还要核对它写的数（{{#did_it_make_that_up}}）。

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
Always taking the most likely token is called {{temperature}} 0. On your own computer, the same text then gives the same answer every time. With a higher temperature the model rolls dice, and unlikely tokens get a turn as well:
""",
            """
每次都选最可能的，这叫 {{temperature|温度}} 0：在你自己的电脑上，同样的输入每次都是同样的回答。温度调高，模型就开始掷骰子，不太可能的词也有机会：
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
        enable_thinking=False,                              # «no long thinking aloud before the answer|回答之前，不要先写一大段思考»
    )

messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "What is NVDA trading at?"}]
text = as_text(messages)
print(text)
print("«tokens|token 数»:", len(tokenizer(text).input_ids))
"""),
        md(
            """
Five words from the customer, 311 tokens for the model: most of it describes the tools. It is *one long text* with a few special marks. The roles, the tools, your instructions, a web page that the customer pasted: all of it is text in the same stream. Remember that for {{#instructions_in_a_filing}}.

Now let it answer:
""",
            """
客户只说了 5 个词，模型却要读 311 个 token，大半都在介绍工具。整个就是**一段长长的文字**，中间夹几个特殊记号。角色、工具、你的说明、客户贴进来的网页，全混在同一串文字里。记住这一点，到{{#instructions_in_a_filing}}用得着。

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
(Eleven seconds for 21 tokens: that is the speed of two rented processor cores. More cores are faster, and a graphics card needs less than a second.)

There is no “tool call” inside a model. There is only this text. A few lines of ordinary code, the {{parser-tool-call|parser}}, have to recognise it and turn it into the dictionary your loop understands. If the parser expects another form, nothing happens, and the customer sees the raw text: that is the accident of {{#a_bad_day_at_the_provider}}.
""",
            """
（21 个 token 花了 11 秒：租来的两个处理器核，就是这个速度。核多会快一些；放到显卡上，不到一秒。）

模型内部并没有什么“工具调用”，只有这么一段文字。得靠几行普通代码，也就是{{parser-tool-call|解析器}}，把它认出来，变成你的循环看得懂的字典。要是解析器等的是另一种格式，就什么都不会发生，客户还会看到这段原文：{{#a_bad_day_at_the_provider}}的事故就是这么来的。
""",
        ),
        code("""
import json
import re

def read_tool_calls(raw):
    \"\"\"«From the model's text to the wishes our loop understands.|把模型写的文字，变成循环看得懂的愿望。»\"\"\"
    wishes = []
    for found in re.findall(r"<tool_call>(.*?)</tool_call>", raw, flags=re.S):
        try:
            wish = json.loads(found)
        except json.JSONDecodeError:                        # «not the form we know: it stays ordinary text|不是我们认识的写法，就当普通文字»
            continue
        wishes.append({"id": f"call-{len(wishes)}", "name": wish["name"], "arguments": json.dumps(wish["arguments"])})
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

But read the second answer again. Every figure in it is correct, and it is no answer: the customer wants to know what *their* shares are worth, and the model never looked at how many they have. No check of the figures would notice that.

## Step 6 · The exam

One good answer proves nothing. Here are twelve messages in the way customers really write, each with what should happen. Does the model choose the right tool *and* fill it in correctly?
""",
            """
一个真的 agent，跑在两个处理器核上。没有厂商，没有密钥，没有账单。

不过，把第二个回答再读一遍。里面的数字全对，可它答非所问：客户想知道**自己手上那些**值多少钱，模型却根本没去查他有几股。光核对数字，是发现不了这种错的。

## 第 6 步 · 考试

答对一次说明不了什么。下面十二句话，都是客户真会写的那种，每句后面是应该怎么做。模型工具选对了吗？参数**也**填对了吗？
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

def take_exam(system=SYSTEM):
    \"\"\"«Asks all twelve questions and keeps what the model wrote, word for word.|十二句全问一遍，模型写了什么，一字不差留下来。»\"\"\"
    texts, tokens, seconds = [], 0, 0.0
    for question, expected in exam:
        raw, n, s = answer(as_text([{"role": "system", "content": system}, {"role": "user", "content": question}]))
        texts.append(raw)
        tokens, seconds = tokens + n, seconds + s
    print(f"{tokens / seconds:.1f} «tokens per second|个 token 每秒»")
    return texts

first_texts = take_exam()
"""),
        code("""
from tradeassist.notebook import table

def mark(texts, parser=read_tool_calls):
    rows = []
    for (question, expected), raw in zip(exam, texts):
        wishes = parser(raw)
        did = None
        if wishes:
            arguments = {key: str(value) for key, value in json.loads(wishes[0]["arguments"]).items()}
            did = (wishes[0]["name"], arguments)
        shown = f"{did[0]} {', '.join(did[1].values())}" if did else f"“{raw.strip()[:110]}”"
        rows.append([question, "✓" if did == expected else "✗", shown])
    print(sum(row[1] == "✓" for row in rows), "/", len(rows))
    colors = ["good" if row[1] == "✓" else "bad" for row in rows]
    return table(["«customer|客户»", "", "«what the model did|模型做了什么»"], rows, colors)

mark(first_texts)
"""),
        md(
            """
Eleven of twelve, from a model that would fit on a phone. It can read “px SPY”, and “oder” does not bother it either. The one it misses is “Dump 23 META”: “dump” is slang for “sell”. Instead of an order, the customer would see a list of their holdings. No harm done this time. But remember what such a mistake looks like: no error, no warning, it simply does something else.

## Step 7 · A newer model is out

Now Sofia's question. [Qwen3.5-0.8B](https://huggingface.co/Qwen/Qwen3.5-0.8B) came out ten months later, from the same makers, and it is bigger. Switching really does take one line. So let it take the same exam.
""",
            """
十二道对了十一道，而这个模型小得能装进手机。“px SPY”它看得懂，“oder”这种错字也难不倒它。唯一没答对的是 “Dump 23 META”：dump 是行话，意思是“抛掉、卖出”。客户等来的不是订单，而是自己的持仓列表。这次没造成损失，可你要记住这种错长什么样：不报错，也没有警告，它只是去做了另外一件事。

## 第 7 步 · 出了个更新的模型

现在来回答 Sofia。[Qwen3.5-0.8B](https://huggingface.co/Qwen/Qwen3.5-0.8B) 晚十个月发布，同一家公司，个头更大。换过去确实只要一行。那就让它也来考这一场。
""",
        ),
        code("""
older = (tokenizer, model)                                  # «we will need it again|一会儿还要用»
tokenizer, model = load("Qwen/Qwen3.5-0.8B")

newer_texts = take_exam()
mark(newer_texts)
"""),
        md(
            """
A result like that is suspicious. When *nothing* works, first look at your own code. What did the model really write?
""",
            """
这种结果就很可疑。**什么都不行**的时候，先怀疑自己的代码。模型到底写了什么？
""",
        ),
        code("""
print(newer_texts[6])
"""),
        md(
            """
The new model *does* ask for a tool, in **another form**. Our parser looks for `{"name": …}` and finds nothing. That is what happens when you exchange a model and forget the parser. The new form needs a new one:
""",
            """
新模型明明**有**要用工具，只是写法**不一样**。我们的解析器找的是 `{"name": …}`，当然什么都找不到。换了模型却忘了换解析器，就会这样。新写法要配一个新的解析器：
""",
        ),
        code("""
def read_newer_calls(raw):
    wishes = []
    for name, body in re.findall(r"<function=(\\w+)>(.*?)</function>", raw, flags=re.S):
        arguments = dict(re.findall(r"<parameter=(\\w+)>\\s*(.*?)\\s*</parameter>", body, flags=re.S))
        wishes.append({"id": f"call-{len(wishes)}", "name": name, "arguments": json.dumps(arguments)})
    return wishes

mark(newer_texts, parser=read_newer_calls)                  # «the same texts, read again: no need to ask twice|还是那些文字，重新读一遍，不用再问»
"""),
        md(
            """
Four of twelve, and this time it really is the model. Read what it writes: “I cannot sell shares directly”, “Please provide your account number”. The tools are right there, and mostly it does not use them. Newer, bigger, from the same makers, and worse at *this* job.

That does not make it a bad model. Its makers write that it is meant for prototypes and for training it further, and its relative with 4 billion numbers runs our product. It only shows what a name, a date and a size are worth before a model has taken *your* exam: nothing.

So the answer to Sofia is no, and it did not take an opinion, only twelve questions.

## In a real company

| Today | In production |
|---|---|
| a model with 600 million numbers | from 4 billion on your own card up to the giants you rent. The question is always: how small can it be and still pass *your* exam? |
| twelve questions | hundreds, taken from real conversations, repeated for every new model, every new instruction, every new version of the server |
| one customer at a time | a server such as {{vllm}} answers dozens at once on one graphics card |
| you wrote the parser | the server brings one for each family of models, and you choose it. The wrong choice gives no error message |

How we chose the model of our product, with seven candidates and 120 simulated customers each: [model selection](../../docs/model-selection.md).

## Change one thing

The instruction to the model is only one sentence long. Surely a clearer one helps? Here is a longer version. **Guess the result before you run it.**
""",
            """
十二道对四道，这回真的是模型的问题了。看看它写的：“我不能直接卖股票”“请提供你的账号”。工具就在手边，它多半不用。更新，更大，同一家公司出的，偏偏干不好**这份**活。

这不说明它是个坏模型。厂家自己写了，它是拿来做原型、拿来再训练的；它那个 40 亿的亲戚，正在我们产品里干活。这只说明一件事：名字、日期、个头，在考过**你的**试之前，都不算数。

所以给 Sofia 的回答是：不换。而且用不着争论，十二道题就够了。

## 真公司里是什么样

| 今天 | 生产环境 |
|---|---|
| 6 亿个数字的模型 | 从自己显卡上的 40 亿，到租来的巨无霸都有。永远要问的是：最小能小到多少，还过得了**你自己的**考试？ |
| 十二道题 | 几百道，取自真实的对话。换模型、改说明、升级服务器，每次都重考 |
| 一次只服务一位客户 | {{vllm}} 这样的服务器，一块显卡同时回答几十位 |
| 解析器是你写的 | 服务器自带每一家模型的解析器，由你来选。选错了，不会有任何报错 |

我们产品里的模型是怎么选的（七个候选，每个接待 120 位模拟客户）：[选模型](../../docs/model-selection.md)。

## 你来改一处

现在给模型的说明只有一两句话。写清楚一点，总会更好吧？下面是一个更长的版本。**先猜结果，再运行。**
""",
        ),
        code("""
LONGER = SYSTEM + (
    " You cannot place orders yourself, but you can write them: when the customer wants to buy or sell, call draft_order."
    " The customer confirms it afterwards. When a tool can answer, call it instead of asking."
)
tokenizer, model = older                                    # «back to the model that passed|换回考得好的那个»
mark(take_exam(LONGER))
"""),
        md(
            """
Nine. Not one sentence in the longer instruction is wrong, it sounds more careful, and it cost two answers: once the model forgot the marks around its call, so that our parser did not see it, and with “portfolio” it no longer knew what to do.

Did you guess right? Nobody can. That is why every change is a new version, and every version takes the exam.

## Check yourself

1. Two runs at temperature 0 give the same text. Does that make the answer more likely to be true?
2. A customer pastes 30 pages into the chat. What does that cost before the first word appears?
3. After an upgrade your model never calls a tool any more, and customers see `<tool_call>` in the chat. What do you check first?
4. “Newer, bigger, same makers. I changed one line, and all tests are green.” What do you ask before you approve?

<details><summary>Answers</summary>

1. No. It makes it repeatable. A wrong answer is then wrong every time.
2. The model has to read all of it first, on every call: about a thousand tokens a page, so some 30,000 tokens.
3. The parser. The model is writing its calls in a form that nobody reads. Look at the raw text.
4. “How did it do in the exam?” The tests of our product run with a stand-in for the model, so they would be green with any model. And: “Is the parser that belongs to it in there?” The same goes for a changed instruction. Every sentence is a new version.

</details>
""",
            """
九道。这段说明没有一句是错的，听上去还更周到，结果丢了两分：有一题，模型忘了在调用外面加上那对记号，我们的解析器没认出来；还有 “portfolio”，它反而不知道该怎么办了。

你猜对了吗？谁都猜不准。所以每改一处，都是一个新版本；每个新版本，都要重考。

## 自测

1. 温度 0，跑两次文字一模一样。这说明答案更可能是对的吗？
2. 客户往聊天里贴了 30 页内容。第一个字出来之前，要付出什么？
3. 升级以后，模型再也不调用工具了，客户在聊天里看见 `<tool_call>`。先查什么？
4. “更新、更大、同一家公司。我只改了一行，测试全绿。”批准之前，你要问什么？

<details><summary>答案</summary>

1. 不说明。只说明它可以重复。错的话，就是次次都错。
2. 模型得先把它们全读一遍，而且每次调用都要读：一页大约一千个 token，也就是三万左右。
3. 查解析器。模型按另一种写法写了调用，没人认得。去看原始文字。
4. “考试考了多少？”产品的测试用的是替身，换成什么模型都会是绿的。还要问：“它配套的解析器带上了吗？”改说明也一样，每改一句话，都是一个新版本。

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

> I ran a real model on two processor cores. Inside there is only one step: give every token a chance, take one, go on. A tool call is just text in a special form, and our parser turns it into a call. Should we switch to the newer, bigger one? Of our twelve questions the old one gets eleven right, the new one four. It also writes its calls in another form: with our old parser it would have been one. So we stay. I also tried a clearer instruction, and it took the old model down to nine, so I threw it away. And one thing I will not forget: it calculates a next word for *every* question, whether it knows the answer or not. Nothing in there stops it.
""",
            """
## 明天站会上怎么说

> 我在两个处理器核上跑了一个真模型。里面其实只有一个动作：给每个 token 算一个可能性，选一个，接着来。所谓工具调用，就是一段特定格式的文字，由我们的解析器变成真正的调用。要不要换成那个更新更大的？我们的十二道题，旧的对十一道，新的对四道。而且新的连工具调用的写法都变了，要是还用原来的解析器，只对一道。所以不换。我还试着把说明写得更清楚，旧模型反而掉到九道，那段我扔了。还有一件事我忘不了：不管知不知道答案，**什么**问题它都算得出下一个字，里面没有哪一步会拦住它。
""",
        ),
    ],
    cards=[
        Card(
            ("A newer, bigger model is out. What do you do?", "出了个更新、更大的模型，你怎么办？"),
            (
                "Give it *our* exam, with the parser it needs, and compare case by case. Then read what it got wrong. Name, date and size decide nothing. The same goes for a changed instruction.",
                "拿**我们自己的**题考它，配上它要的解析器，逐题比较，再去读它错的那些。名字、日期、个头都不算数。改了提示词，也一样要重考。",
            ),
        ),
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
                "0: always the most likely token, so the same input gives the same output. (On a busy server: nearly always. Tiny rounding differences can turn a close call.) 1: dice, by the calculated chances. For tool calls and figures use 0.",
                "0：每次都选最可能的，同样的输入得到同样的输出。（服务器很忙时，只能说“几乎总是”：两个选项很接近，一点点舍入误差就能让它们换位。）1：按算出来的可能性掷骰子。工具调用和数字，用 0。",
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
                "Because they always calculate a likely next token, also when they do not know. No step stops and says “I am not sure”. So give them sources and tools, and check.",
                "因为不管知不知道，它总会算出一个“像样的”下一个 token，没有哪一步会停下来说“我拿不准”。所以要给它资料和工具，还要检查。",
            ),
        ),
    ],
    review=Review(
        title=("Temperature 0 for orders", "下单用温度 0"),
        says=(
            "The model now always takes the most likely word. Its answers get a little boring. And when it is wrong, it is wrong in the same way every time.",
            "模型以后每次都选最可能的那个词。话会说得有点闷。而且它一旦错，每次都错得一模一样。",
        ),
        diff="""
-out = model.generate(**inputs, max_new_tokens=120, do_sample=True, temperature=0.7)
+out = model.generate(**inputs, max_new_tokens=120, do_sample=False)
""",
        answer=(
            "Boring is what we want here: “buy 10 NVDA” must not turn into another order once in a while. And a mistake that comes back in the same way every time is the better kind of mistake. It shows up in the exam, we can look at it, repair it, and see that it is gone. One that happens in one case of twenty is found by a customer. Only do not expect the answers to become *truer*. Temperature 0 makes them repeatable, nothing more.",
            "这里要的就是闷：“买 10 股 NVDA”不能隔三差五变成另一张单。每次都错得一样，也是比较好的那种错：考试里看得见，能拿来研究、修好，再确认它没了。二十次才出一次的错，往往是客户先碰上。只是别指望回答会因此更**对**：温度 0 只让它可以重复，别的什么都不保证。",
        ),
        approve=True,
    ),
    source=(
        "Recorded on 2026-12-24 on a Google Colab machine with two processor cores and no graphics card: Qwen3-0.6B and Qwen3.5-0.8B (both Apache 2.0), transformers 5.27.1, temperature 0, without thinking. The maker describes Qwen3.5-0.8B as meant for prototypes, fine-tuning and research; the exam above says nothing about its larger relatives.",
        "2026-12-24 在一台 Google Colab 机器上录的，两个处理器核，没有显卡：Qwen3-0.6B 和 Qwen3.5-0.8B（都是 Apache 2.0），transformers 5.27.1，温度 0，不开思考。厂家自己写明，Qwen3.5-0.8B 的用途是做原型、微调和研究；上面这场考试，不代表它那些更大的亲戚。",
    ),
)
