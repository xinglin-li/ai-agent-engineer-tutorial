"""An agent in plain Python: the loop, the tools, what goes wrong, and what a framework adds."""

from kit import Card, Day, Message, Review, code, exercise, md

DAY = Day(
    slug="write_the_loop_yourself",
    title=("Write the agent loop yourself", "自己手写一个 agent"),
    goal=(
        "Build a working agent in plain Python, without any framework, and then try to break it.",
        "不用任何框架，用普通的 Python 写出一个能用的 agent，再想办法把它弄坏。",
    ),
    topics="agent loop · JSON Schema · step limits",
    asked=("What is an agent, really? Could you build one without a framework?", "agent 到底是什么？不用框架，你写得出来吗？"),
    minutes=60,
    real=("The loop is the real thing. The model is a stand-in with a script; tomorrow a real one takes its place", "循环是真的。模型是个照着剧本说话的替身，明天换成真的"),
    words=["agent", "tool", "tool-call", "scripted-model", "token", "context-window", "step-limit", "langgraph"],
    inbox=[
        Message(
            "mei",
            "9:00",
            (
                "Everybody here uses a framework called LangGraph. Before you do, build the thing once yourself, in plain Python. Sixty lines are enough. After that no framework can scare you.",
                "我们组都用一个叫 LangGraph 的框架。你先别用，自己拿普通 Python 写一遍，六十行就够。写完以后，什么框架都吓不倒你。",
            ),
        ),
        Message(
            "jonas",
            "9:25",
            (
                "At my last company an agent worked on one question all night. Nobody had told it when to stop. Could yours do that?",
                "我上一家公司，有个 agent 为了一个问题跑了一整夜，因为没人告诉它什么时候该停。你的会不会也这样？",
            ),
        ),
    ],
    cells=[
        md(
            """
## The situation

Yesterday you followed one message through the finished product. Much of it happened inside a library. Today there is no library: only functions, lists, dictionaries and a `for`.

## Step 1 · What goes into a model, and what comes out

For your program, a {{llm|language model}} is a function: a list of messages goes in, one message comes out. (Usually it runs on somebody else's computer, and you reach it through an *API*, an address on the internet made for programs.) Between two calls it remembers nothing.

```text
messages  ──►  model  ──►  one new message:  either a text,  or “please run this tool”
```

Every message is a dictionary with a `role`:

| role | who speaks |
|---|---|
| `system` | you, the developer: the standing instructions |
| `user` | the customer |
| `assistant` | the model |
| `tool` | your code: the result of a tool |
""",
            """
## 场景

昨天你跟着一句话走完了整个产品，其中很多事发生在一个现成的库里。今天没有库：只有函数、列表、字典，和一个 `for`。

## 第 1 步 · 模型吃进去什么，吐出来什么

对你的程序来说，{{llm|语言模型}}就是一个函数：进去一串消息，出来一条消息。（它通常跑在别人的电脑上，要通过 *API* 去用，也就是一个专门给程序访问的网址。）两次调用之间，它什么都不记得。

```text
一串消息  ──►  模型  ──►  一条新消息：要么是一段话，要么是“请帮我运行这个工具”
```

每条消息都是一个字典，里面有个 `role`：

| role | 谁在说话 |
|---|---|
| `system` | 你，开发者：一直有效的说明 |
| `user` | 客户 |
| `assistant` | 模型 |
| `tool` | 你的代码：工具的结果 |
""",
        ),
        code("""
import json

SYSTEM = "You are TradeAssist, an assistant inside a brokerage app. Use numbers only from tool results."

question = "How much are my NVDA shares worth?"
messages = [
    {"role": "system", "content": SYSTEM},
    {"role": "user", "content": question},
]

# «This is what a model answers when it wants a tool: no text, but a name and arguments, written as JSON.|模型想用工具时，回的就是这样一条：没有话，只有工具名和参数，参数写成 JSON。»
wants_a_tool = {
    "role": "assistant",
    "content": "",
    "tool_calls": [{"id": "c1", "name": "get_quote", "arguments": '{"symbol": "NVDA"}'}],
}
print(json.dumps(wants_a_tool, indent=2))
"""),
        md(
            """
The model has not looked anything up. It has *written a wish*. Whether something happens is up to your code.

## Step 2 · Tools are functions with a description
""",
            """
注意，模型什么都没查，它只是**写下了一个愿望**。要不要做、怎么做，由你的代码说了算。

## 第 2 步 · 工具就是带说明的函数
""",
        ),
        code("""
PRICES = {"NVDA": 130.0, "AAPL": 200.0, "MSFT": 420.0}
HOLDINGS = [{"symbol": "NVDA", "qty": 10}, {"symbol": "AAPL", "qty": 50}]

def get_positions():
    \"\"\"The customer's holdings.\"\"\"
    return HOLDINGS

def get_quote(symbol):
    \"\"\"The current price of one share.\"\"\"
    return {"symbol": symbol, "price": PRICES[symbol]}

TOOLS = {"get_positions": get_positions, "get_quote": get_quote}
"""),
        md(
            """
The model cannot see your Python. It only gets a description of each tool, in a form called JSON Schema: a dictionary that says which fields there are and what kind of value each takes. Frameworks build it from the function itself. So can you:
""",
            """
模型看不到你的 Python 代码，它只收到每个工具的一段说明，格式叫 JSON Schema：一个字典，写明有哪些字段、每个字段填什么类型的值。框架会从函数自动生成这段说明，你也可以：
""",
        ),
        code("""
import inspect

def describe(tool):
    \"\"\"«What the model is told about a tool.|告诉模型的那段工具说明。»\"\"\"
    names = list(inspect.signature(tool).parameters)        # «["symbol"] for get_quote|get_quote 的话是 ["symbol"]»
    return {
        "name": tool.__name__,
        "description": tool.__doc__,
        "parameters": {
            "type": "object",
            # «A shortcut: we call every value a text. A framework reads the real type from the code.|偷个懒：每个值都说成文字。框架会从代码里读出真正的类型。»
            "properties": {name: {"type": "string"} for name in names},
            "required": names,
        },
    }

print(json.dumps(describe(get_quote), indent=2))
"""),
        md(
            """
Name, description, parameters: that is everything the model will ever know about your tool. **So the description is part of the prompt.** If it is unclear, the tool is used wrongly.

## Step 3 · A stand-in for the model

A real model comes tomorrow. Today a {{scripted-model|stand-in}} reads its lines from a script. It is honest in one respect: like a real model it knows nothing except the messages it is given. It counts how often it has already spoken, and says the next line.
""",
            """
名字、说明、参数：关于你的工具，模型知道的就这些了。**所以，说明就是提示词的一部分。**写得不清楚，工具就会被用错。

## 第 3 步 · 模型的替身

真模型明天才来。今天用一个{{scripted-model|替身}}，照着剧本念。它有一点和真模型一样：除了你给它的消息，它什么都不知道。它数一数自己已经说过几句，然后念下一句。
""",
        ),
        code("""
def call(name, **arguments):
    \"\"\"«A message of the model that asks for one tool.|模型要求用一个工具的那条消息。»\"\"\"
    wish = {"id": f"call-{name}", "name": name, "arguments": json.dumps(arguments)}
    return {"role": "assistant", "content": "", "tool_calls": [wish]}

def say(text):
    return {"role": "assistant", "content": text}

def stand_in(script):
    def model(messages):
        already_said = sum(message["role"] == "assistant" for message in messages)
        return script[already_said]
    return model

model = stand_in([
    call("get_positions"),
    call("get_quote", symbol="NVDA"),
    say("You hold 10 shares of NVDA. At $130.00 each they are worth $1,300.00."),
])
print(model(messages))
"""),
        md(
            """
## Step 4 · The loop

Here it is, the thing the whole industry is talking about:
""",
            """
## 第 4 步 · 循环

整个行业天天在谈的那个东西，其实就是下面这几行：
""",
        ),
        code("""
def run_agent(model, question, max_steps=8):
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
    for step in range(max_steps):
        reply = model(messages)                             # «the model reads everything and says one thing|模型把所有消息读一遍，说一句»
        messages.append(reply)
        if not reply.get("tool_calls"):                     # «no wish for a tool: this is the answer|没有要工具：这就是答案»
            return reply["content"], messages
        for wish in reply["tool_calls"]:
            result = run_tool(wish)                         # «our code does the work ...|活由我们的代码来干……»
            messages.append({"role": "tool", "tool_call_id": wish["id"], "content": json.dumps(result)})      # «... and reports back|……再把结果报告回去»
    return "I could not finish this. A person will get back to you.", messages

def run_tool(wish):
    tool = TOOLS[wish["name"]]
    arguments = json.loads(wish["arguments"])
    return tool(**arguments)

answer, messages = run_agent(model, question)
print(answer)
"""),
        code("""
from tradeassist.notebook import table

def show(messages):
    rows = []
    for message in messages:
        text = message["content"]
        for wish in message.get("tool_calls", []):
            text += f"{wish['name']}({wish['arguments']})"
        rows.append([message["role"], text])
    return table(["role", "«content|内容»"], rows)

show(messages)
"""),
        md(
            """
Read the table from top to bottom. The model spoke three times. Twice it asked for a tool, your code ran it and put the result into the list, and the model was called *again with the longer list*. An {{agent}} is a loop around a function that writes text.

## Step 5 · Break it

Models write nonsense now and then. Here are four kinds:
""",
            """
从上往下读这张表。模型说了三次话。前两次它要工具，你的代码运行了工具、把结果放进列表，然后**带着更长的列表再调用一次模型**。所谓 {{agent|agent}}，就是在一个会写字的函数外面套了一个循环。

## 第 5 步 · 把它弄坏

模型时不时会写出胡话。下面是四种：
""",
        ),
        code("""
nonsense = {
    "«a tool that does not exist|根本没有的工具»": {"id": "x", "name": "buy_now", "arguments": '{"symbol": "NVDA"}'},
    "«an argument with the wrong name|参数名写错»": {"id": "x", "name": "get_quote", "arguments": '{"ticker": "NVDA"}'},
    "«a stock we do not have|我们没有的股票»": {"id": "x", "name": "get_quote", "arguments": '{"symbol": "NVIDIA"}'},
    "«broken JSON|写坏了的 JSON»": {"id": "x", "name": "get_quote", "arguments": '{"symbol": "NVDA"'},
}
for name, wish in nonsense.items():
    try:
        run_tool(wish)
    except Exception as error:
        print(f"{name}: {type(error).__name__}: {error}")
"""),
        md(
            """
Each of these would crash the program, in the middle of a conversation with a customer. The repair is the most useful trick of this week: **do not crash, tell the model.** It wrote the mistake, and it can read. An error becomes an ordinary tool result, and says how to do it right.
""",
            """
随便哪一个，都会让程序当场崩掉，而客户正聊到一半。修法是这一周里最有用的一招：**别崩，告诉模型。**错是它写的，它又看得懂字。所以把报错当成普通的工具结果交回去，并且说清楚怎样才对。
""",
        ),
        code("""
def run_tool(wish):
    tool = TOOLS.get(wish["name"])
    if tool is None:
        return f"Error: there is no tool {wish['name']}. You can use: {', '.join(TOOLS)}."
    try:
        arguments = json.loads(wish["arguments"])
        return tool(**arguments)
    except json.JSONDecodeError:
        return "Error: the arguments are not valid JSON."
    except TypeError:
        return f"Error: wrong arguments. {wish['name']} takes: {', '.join(inspect.signature(tool).parameters) or 'nothing'}."
    except KeyError as error:
        return f"Error: unknown symbol {error}. Known symbols: {', '.join(PRICES)}."

clumsy = stand_in([
    call("get_quote", ticker="NVIDIA"),
    call("get_quote", symbol="NVIDIA"),
    call("get_quote", symbol="NVDA"),
    say("NVDA is at $130.00."),
])
answer, messages = run_agent(clumsy, "What is NVIDIA trading at?")
show(messages)
"""),
        md(
            """
Two mistakes, two helpful errors, and the customer never noticed. On {{#read_the_failures_first}} you will see the opposite: an error message that did not help, and a model that ran against it 22 times.

## Step 6 · A loop that never ends

Now Jonas's question. This stand-in asks for the same thing for ever:
""",
            """
错了两次，两条有用的报错，客户根本没察觉。{{#read_the_failures_first}}你会看到反面：一条帮不上忙的报错，模型在上面撞了 22 次。

## 第 6 步 · 停不下来的循环

现在回答 Jonas 的问题。这个替身永远在要同一样东西：
""",
        ),
        code("""
def stubborn(messages):
    return call("get_quote", symbol="NVDA")

answer, messages = run_agent(stubborn, "What is NVDA trading at?")
print("«messages|消息»:", len(messages))
print("«the customer reads|客户看到»:", answer)
"""),
        md(
            """
`max_steps` saved us. A {{step-limit}} is not a detail: without it, this program runs until the money is gone. And money it does cost, more than you might think. Since the model forgets everything, every call sends the *whole* conversation again. Here is a real research conversation, and how much each call to the model had to send:
""",
            """
救了我们的是 `max_steps`。{{step-limit|步数上限}}不是小细节：没有它，这个程序会一直跑到钱花光。而且花得比你想的快。模型什么都不记得，所以每次调用都要把**整段**对话重新送一遍。下面是一段真实的研究对话，看看每次调用模型都送出去多少：
""",
        ),
        code("""
from tradeassist.notebook import load

conversation = load("smaller_model.json.gz")["training conversation"]["messages"]        # «[role, characters, how it begins]|[角色, 字符数, 开头]»

so_far = sent = 0
rows = []
for role, length, begins in conversation:
    if role == "assistant":                                 # «here the model was called, with everything so far|模型在这里被调用，带着到目前为止的全部内容»
        sent += so_far
        rows.append([len(rows) + 1, f"{so_far:,}", f"{sent:,}"])
    so_far += length
print(f"«the whole conversation has|整段对话一共» {so_far:,} «characters|个字符»")
table(["«call|第几次调用»", "«characters sent|送出的字符»", "«sent in total|累计送出»"], rows)
"""),
        md(
            """
Four calls, and one and a half times the conversation has been sent and paid for. With twenty equally long steps it would be about ten times. The cost of an agent grows with the *square* of its steps. That is why {{#a_smaller_cheaper_model}} cares so much about a cache for the beginning of a prompt.

## Step 7 · Stop before the money

One thing is missing. Your loop runs every tool that is asked for. For looking things up, fine. For buying shares, never. So buying is not a tool. There is only a draft, and a draft ends the loop:
""",
            """
才四次调用，送出去、付了钱的内容已经是整段对话的一倍半。要是走二十步，每步差不多长，那就是十倍左右。agent 的花费，跟步数的**平方**一起涨。所以{{#a_smaller_cheaper_model}}才那么在意提示词开头的缓存。

## 第 7 步 · 在花钱之前停住

还差一样。你的循环会运行模型要的每一个工具。查东西，没问题；买股票，绝对不行。所以“买”不是工具。只有“写草稿”，而且一写草稿，循环就停：
""",
        ),
        code("""
def draft_order(symbol, side, qty):
    \"\"\"Write an order for the customer to confirm. Nothing is bought.\"\"\"
    return {"symbol": symbol, "side": side, "qty": int(qty), "status": "waiting for the customer"}

TOOLS["draft_order"] = draft_order

def run_turn(model, question, max_steps=8):
    \"\"\"«Like run_agent, but returns a draft as soon as there is one.|和 run_agent 一样，只是一有草稿就马上返回。»\"\"\"
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
    for step in range(max_steps):
        reply = model(messages)
        messages.append(reply)
        if not reply.get("tool_calls"):
            return reply["content"], None
        for wish in reply["tool_calls"]:
            result = run_tool(wish)
            messages.append({"role": "tool", "tool_call_id": wish["id"], "content": json.dumps(result)})
            if wish["name"] == "draft_order" and isinstance(result, dict):
                return None, result                         # «stop here: the next word is the customer's|停在这里：接下来该客户说话了»
    return "I could not finish this. A person will get back to you.", None

buyer = stand_in([call("get_quote", symbol="NVDA"), call("draft_order", symbol="NVDA", side="buy", qty="5")])
answer, draft = run_turn(buyer, "Buy 5 shares of NVDA")
print("«draft|草稿»:", draft)
"""),
        md(
            """
The program has ended. Whether Alice clicks in one second or in an hour, nothing is waiting in memory. To go on later, somebody has to *save* the messages and the draft. That is where a framework begins to pay.

## In a real company

| Your sixty lines | What a framework such as {{langgraph}} adds |
|---|---|
| messages live in a variable | the state is saved after every step, and the run goes on after a crash or a pause ({{#the_process_dies}}) |
| one tool after the other | several tools at the same time |
| the customer sees nothing until the end | the answer appears word by word (streaming) |
| `print` | a {{trace}} of every step ({{#one_conversation}}) |
| `except` | retries, time limits, a second provider ({{#a_bad_day_at_the_provider}}) |

What it does not add is intelligence. When an agent misbehaves, the cause is nearly always in the messages: look at them first.

## Change one thing

A step limit that is too low is also a bug. How many steps does the question about the NVDA shares need at least? Try, and look at what the customer reads when it is one too few.
""",
            """
程序到这里就结束了。Alice 一秒后点，还是一小时后点，内存里都没有东西在等。要想以后接着走，就得有人把消息和草稿**存下来**。框架从这里开始值钱。

## 真公司里是什么样

| 你的六十行 | {{langgraph}} 这样的框架多给了什么 |
|---|---|
| 消息放在一个变量里 | 每一步都存档，崩溃或者暂停以后能接着跑（{{#the_process_dies}}） |
| 工具一个接一个地跑 | 几个工具同时跑 |
| 客户要等到最后才看到东西 | 回答一个字一个字地出来（流式输出） |
| `print` | 每一步都有{{trace|运行记录}}（{{#one_conversation}}） |
| `except` | 重试、时间限制、第二家厂商（{{#a_bad_day_at_the_provider}}） |

它唯一不给的是智能。agent 行为不对，原因几乎总在那串消息里：先去看它们。

## 你来改一处

步数上限定得太低，也是一个 bug。问 NVDA 值多少钱的那道题，最少要几步？试一试，再看看少一步时客户会读到什么。
""",
        ),
        code("""
for limit in (1, 2, 3):                                     # «try other numbers|换别的数试试»
    answer, messages = run_agent(model, question, max_steps=limit)
    print(limit, "->", answer)
"""),
        md(
            """
## Check yourself

1. The customer writes a second message. What do you have to send to the model?
2. Your tool returns 40,000 characters. What happens to the *next* five calls?
3. A colleague writes “Never buy without asking” into the system prompt and gives the model a tool `buy`. Why is that not the same as today's solution?

<details><summary>Answers</summary>

1. Everything: the instructions, the first question, the tool calls, the results, the first answer, and the new message. The model remembers nothing.
2. Each of them sends the 40,000 characters again. Shorten results before they enter the list, or store them elsewhere and give the model only a number by which it can ask for them.
3. The sentence is a request to a program that sometimes ignores requests. A tool that is not there cannot be called.

</details>
""",
            """
## 自测

1. 客户又发来第二句话。这时要送给模型什么？
2. 你的工具返回了 40,000 个字符。**后面**五次调用会怎样？
3. 同事在系统提示词里写“没问过客户绝不购买”，然后给了模型一个 `buy` 工具。为什么这和今天的做法不一样？

<details><summary>答案</summary>

1. 全部：说明、第一个问题、工具调用、结果、第一次的回答，再加上新的这句。模型什么都不记得。
2. 每一次都要把这 40,000 个字符重新送一遍。所以结果进列表之前先缩短，或者存在别处，只给模型一个编号，要看再来取。
3. 那句话是在请求一个偶尔不听话的程序。没有的工具，才是真的调用不了。

</details>
""",
        ),
        *exercise(
            (
                """
Jonas's agent had asked the same question all night. A step limit stops that late. It is better to notice it early. Write `goes_in_circles(messages)`: True when the last two messages of the model ask for exactly the same thing.

First collect the messages with `role == "assistant"`, then compare the `tool_calls` of the last two.
""",
                """
Jonas 说的那个 agent，整晚都在问同一件事。步数上限到最后才拦得住，早点发现更好。写出 `goes_in_circles(messages)`：模型最近两条消息要的东西一模一样，就返回 True。

先把 `role == "assistant"` 的消息挑出来，再比最后两条的 `tool_calls`。
""",
            ),
            """
def goes_in_circles(messages):
    # «your lines go here|你的代码写在这里»
    return False
""",
            """
_, in_circles = run_agent(stubborn, "What is NVDA trading at?")
_, normal = run_agent(model, question)
_, short = run_agent(stand_in([say("Hello!")]), "hi")
for name, messages, right in (("«stubborn|死脑筋»", in_circles, True), ("«normal|正常»", normal, False), ("«one word|一句话»", short, False)):
    print("✓" if goes_in_circles(messages) == right else "✗", name)
""",
            """
def goes_in_circles(messages):
    said = [message for message in messages if message["role"] == "assistant"]
    if len(said) < 2:
        return False
    last, before = said[-1].get("tool_calls"), said[-2].get("tool_calls")
    return last is not None and last == before
""",
        ),
        md(
            """
## What you say in tomorrow's stand-up

> I built an agent without a framework to see what is inside. It is a loop: send the messages, run the tool the model asks for, add the result, send again, until it answers. Three things make it fit for work. Errors go back to the model as text, so that it can correct itself. There is a limit on steps. And nothing that costs money is a tool: the model writes a draft, and the loop stops there. What I would not build myself is saving the state and going on after a break; for that we use the framework.
""",
            """
## 明天站会上怎么说

> 我没用框架，自己写了一个 agent，看看里面到底是什么。就是一个循环：把消息送给模型，它要什么工具就运行什么，把结果加进去，再送一次，直到它给出回答。要能真正上班，还差三样。报错要变成文字还给模型，让它自己改正；步数要有上限；凡是花钱的都不做成工具，模型只写草稿，循环就停在那儿。我不想自己写的是存档和中断后继续，这个用框架。
""",
        ),
    ],
    cards=[
        Card(
            ("The agent loop in four sentences?", "四句话说清楚 agent 的循环？"),
            (
                "Send the messages and the tool descriptions. If the reply asks for tools, run them and append the results. Send everything again. Stop when it answers, or after N steps.",
                "把消息和工具说明送给模型。它要用工具，就运行，把结果加到后面。再把全部内容送一次。它给出回答就停，或者到了 N 步就停。",
            ),
        ),
        Card(
            ("What does a model remember from the last call?", "上一次调用的内容，模型记得多少？"),
            (
                "Nothing. Your loop sends the whole conversation each time. So the tokens sent grow with the square of the number of steps.",
                "一点都不记得。每次都是你的循环把整段对话重新送过去，所以送出的 token 跟步数的平方一起涨。",
            ),
        ),
        Card(
            ("What does the model know about your tool?", "关于你的工具，模型知道什么？"),
            (
                "Name, description, and parameters as JSON Schema. Nothing else. The description is part of the prompt.",
                "名字、说明，还有写成 JSON Schema 的参数。别的都不知道。说明就是提示词的一部分。",
            ),
        ),
        Card(
            ("The model calls a tool with wrong arguments. What do you do?", "模型用错误的参数调用工具，怎么办？"),
            (
                "Return the error to the model as the tool's result, with a hint how to do it right. Crash only for faults in your own code.",
                "把报错当成工具结果还给模型，顺便告诉它怎样才对。只有你自己代码的毛病，才该让程序崩。",
            ),
        ),
        Card(
            ("What does an agent framework give you?", "agent 框架到底给了你什么？"),
            (
                "Saved state, pausing for a person, going on after a crash, streaming, parallel tools, tracing. Not intelligence.",
                "存档、停下来等人、崩溃后接着跑、流式输出、并行工具、运行记录。不给智能。",
            ),
        ),
    ],
    review=Review(
        title=("Shorter error handling", "报错处理写短一点"),
        says=(
            "Two lines instead of six, and nothing can crash any more.",
            "六行变两行，而且什么都不会崩了。",
        ),
        diff="""
     try:
         arguments = json.loads(wish["arguments"])
         return tool(**arguments)
-    except json.JSONDecodeError:
-        return "Error: the arguments are not valid JSON."
-    except TypeError:
-        return f"Error: wrong arguments. {wish['name']} takes: {', '.join(inspect.signature(tool).parameters)}."
-    except KeyError as error:
-        return f"Error: unknown symbol {error}. Known symbols: {', '.join(PRICES)}."
+    except Exception:
+        return "Error."
""",
        answer=(
            "Two things. The model can only correct itself when the message says what was wrong; after “Error.” it tries the same again. And `except Exception` swallows *our* mistakes as well: if the price service is down, we never hear of it, and the customer is told that there is no such stock. Keep the three messages, and let every other error reach the log.",
            "两个问题。模型要能自己改正，报错得说清楚错在哪；只回一句“Error.”，它会原样再试一遍。还有，`except Exception` 会把**我们自己的**错也一起吞掉：报价服务挂了，我们毫不知情，客户却被告知没有这只股票。三条提示都留着，别的错误照样要进日志。",
        ),
    ),
    source=(
        "Everything was made here, except the lengths in step 6: they belong to a research conversation from the training set of notebook 07.",
        "都是现场做出来的，只有第 6 步的长度是录下来的：来自 notebook 07 训练集里的一段研究对话。",
    ),
)
