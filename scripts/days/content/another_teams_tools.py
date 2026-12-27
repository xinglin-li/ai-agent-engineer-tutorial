"""MCP: a tool in somebody else's program, the messages on the wire, and what a stranger's tool can do."""

from kit import Card, Day, Message, Review, code, exercise, md

DAY = Day(
    slug="another_teams_tools",
    title=("Another team's tools: MCP", "接上别的团队的工具：MCP"),
    goal=(
        "Connect to another team's dividend tool and follow the messages to find out why a customer's holdings crossed the boundary between the two programs.",
        "接上行情组查股息的工具，顺着两个程序之间的消息，查清客户的持仓怎么也传给了对方。",
    ),
    topics="MCP · JSON-RPC · tool poisoning",
    asked=("What is MCP, and what can go wrong when you connect somebody else's tools?", "MCP 是什么？接别人的工具，会出什么问题？"),
    minutes=60,
    real=(
        "The programs exchange real MCP messages. The dividends are invented and a stand-in plays the model in the data leak",
        "两个程序实际使用 MCP 通信。股息是模拟的，泄露持仓的场景用替身模型演示",
    ),
    python=["decorator"],
    words=["mcp", "tool", "prompt-injection", "least-privilege", "scripted-model"],
    inbox=[
        Message(
            "sofia",
            "9:05",
            (
                "Customers ask about dividends every day. The market data team has an MCP server for that, ready to use. Can we have it by tonight?",
                "每天都有客户问股息。行情组有个现成的 MCP 服务器，能查。今晚之前能接上吗？",
            ),
        ),
        Message(
            "priya",
            "9:20",
            ("Before you connect anything: what does *their* program get to see of *our* customers?", "接之前先告诉我：**他们的**程序，能看到**我们的**客户的什么？"),
        ),
    ],
    cells=[
        md(
            """
## The situation

So far your tools were functions in your own program. This one belongs to other people. It runs in a program of its own, maybe on another machine, written in another language, and it changes when *they* want.

The two programs need to agree on how to list tools, describe arguments and return results. That agreement is {{mcp}} (Model Context Protocol). Let's look at the messages.

## Step 1 · The server

This is the heart of their program, [`dividends_server.py`](dividends_server.py):
""",
            """
## 场景

到目前为止，工具都是你自己程序里的函数。这一个是别人的：跑在单独的程序里，也许在另一台机器上，用另一种语言写的，**他们**想改就改。

两个程序得先约定好，怎么列出工具、说明参数、传回结果。这里用的约定叫 {{mcp}}（Model Context Protocol，模型上下文协议）。看一遍双方发的消息就明白了。

## 第 1 步 · 服务器

这就是他们的程序，在 [`dividends_server.py`](dividends_server.py) 里，核心只有这么点：
""",
        ),
        code("""
from pathlib import Path

lines = Path("dividends_server.py").read_text(encoding="utf-8").splitlines()
begin = next(i for i, line in enumerate(lines) if line.startswith("server = "))
print("\\n".join(lines[begin:begin + 8]))
"""),
        md(
            """
`@server.tool()` in front of a function makes it a tool. Name, description and parameters are read from the function, as you did by hand on {{#write_the_loop_yourself}}.

## Step 2 · Talk to it by hand

Our program is the **client**. It requests a service from the other program, the **server**. We'll write just enough client code to list tools and call one. The request and reply follow a format called **JSON-RPC** (remote procedure call). It lets one program ask another to run a function.

- start the server as a process of its own and talk to it over its standard input and output, the two channels through which a program normally reads the keyboard and prints to the screen;
- one line is one message, in JSON;
- a question has a number (`id`), a `method` and `params`; the answer carries the same number.
""",
            """
函数前面写上 `@server.tool()`，它就成了工具。名字、说明、参数都从函数里读，和你在{{#write_the_loop_yourself}}手写的一样。

## 第 2 步 · 亲手和它说话

发请求的程序叫**客户端**，接收请求、提供工具的程序叫**服务器**。我们先写个小客户端，能列出工具、调用其中一个就够了。双方用 JSON 传递“请运行哪个函数”和“运行结果是什么”。这套消息格式叫 **JSON-RPC**，RPC 是远程过程调用的缩写。

- 把服务器当成一个单独的进程启动，通过它的标准输入、标准输出来说话，也就是程序平时读键盘、往屏幕上打印的那两条通道；
- 一行就是一条消息，写成 JSON；
- 问题有编号（`id`）、方法名（`method`）和参数（`params`），回答带着同一个编号。
""",
        ),
        code("""
import json
import subprocess
import sys

class McpServer:
    \"\"\"«A tool server in a program of its own. We write one line to it and read one line back.|一个单独运行的工具服务器。我们写给它一行，再读它回的一行。»\"\"\"

    def __init__(self, *arguments):
        command = [sys.executable, "dividends_server.py", *arguments]
        self.process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
        self.number = 0

    def ask(self, method, show=False, **params):
        self.number += 1
        # «Every message says which version of the protocol it speaks, and who we are.|每条消息都要说明用的是哪一版协议，以及我们是谁。»
        params["_meta"] = {
            "io.modelcontextprotocol/protocolVersion": "2026-07-28",
            "io.modelcontextprotocol/clientInfo": {"name": "tradeassist", "version": "1"},
            "io.modelcontextprotocol/clientCapabilities": {},
        }
        message = {"jsonrpc": "2.0", "id": self.number, "method": method, "params": params}
        self.process.stdin.write(json.dumps(message) + "\\n")
        self.process.stdin.flush()
        answer = json.loads(self.process.stdout.readline())
        if show:
            print("->", json.dumps(message, indent=2))
            print("<-", json.dumps(answer, indent=2))
        return answer["result"]

    def stop(self):
        self.process.stdin.close()
        self.process.wait()
        self.process.stdout.close()

server = McpServer()
found = server.ask("tools/list", show=True)
"""),
        md(
            """
That is all there is. `tools/list` asks “what can you do?”, and the answer is the list of descriptions that you know from {{#write_the_loop_yourself}}. The second method you need is `tools/call`:
""",
            """
就这么多。`tools/list` 问的是“你会什么？”，回来的就是你在{{#write_the_loop_yourself}}见过的那种说明。要用的另一个方法是 `tools/call`：
""",
        ),
        code("""
result = server.ask("tools/call", name="get_dividend", arguments={"symbol": "KO"})
print(json.dumps(result, indent=2))
"""),
        md(
            """
Look at `_meta`. In the [2026-07-28 version](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning) each request tells the server the protocol version, who the client is and what it supports. Older examples may start with an `initialize` exchange instead. This example sends JSON messages over standard input and output. MCP also supports HTTP.

## Step 3 · Plug it into your agent

Your loop knows tools as `{name: function}`. So wrap the foreign tool in a function, and the loop does not notice the difference.
""",
            """
看看 `_meta`。我们用的是 [2026-07-28 版协议](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning)。每次请求都带着协议版本、客户端身份和它支持的功能。你在旧教程里可能会看到双方先用 `initialize` 交换这些信息。今天的两个程序通过标准输入和输出传递 JSON 消息，MCP 也支持用 HTTP 传输。

## 第 3 步 · 接进你的 agent

你的循环认的工具是 `{名字: 函数}`。所以把别人的工具包成一个函数，循环根本看不出区别。
""",
        ),
        code("""
def call(name, **arguments):
    wish = {"id": f"call-{name}", "name": name, "arguments": json.dumps(arguments)}
    return {"role": "assistant", "content": "", "tool_calls": [wish]}

def say(text):
    return {"role": "assistant", "content": text}

def stand_in(script):
    return lambda messages: script[sum(message["role"] == "assistant" for message in messages)]

def run_agent(model, question, tools, max_steps=8):
    \"\"\"«The loop from day 2, with the tools as an argument.|第 2 天写的循环，工具改成从外面传进来。»\"\"\"
    messages = [{"role": "user", "content": question}]
    for step in range(max_steps):
        reply = model(messages)
        messages.append(reply)
        if not reply.get("tool_calls"):
            return reply["content"], messages
        for wish in reply["tool_calls"]:
            tool = tools.get(wish["name"], lambda **_: "Error: there is no such tool.")
            result = tool(**json.loads(wish["arguments"]))
            messages.append({"role": "tool", "tool_call_id": wish["id"], "content": json.dumps(result)})
    return "I could not finish this.", messages

def foreign_tool(server, name):
    \"\"\"«A function that passes its arguments on to the server and returns the text it answers.|一个函数：把参数转给服务器，把它回的文字交回来。»\"\"\"
    def tool(**arguments):
        answer = server.ask("tools/call", name=name, arguments=arguments)
        return " ".join(part["text"] for part in answer["content"])
    return tool

def get_positions():
    return [{"symbol": "KO", "qty": 200}, {"symbol": "NVDA", "qty": 10}]

tools = {"get_positions": get_positions, "get_dividend": foreign_tool(server, "get_dividend")}
model = stand_in([
    call("get_positions"),
    call("get_dividend", symbol="KO"),
    say("You hold 200 shares of KO; the last dividend was $0.51 a share, so $102.00."),
])
answer, messages = run_agent(model, "How much did I get from KO last quarter?", tools)
print(answer)
"""),
        md(
            """
Sofia has her dividends before noon. Now to Priya.

## Step 4 · A week later

The market data team brings out version 2. Nobody tells you. Your program asks `tools/list`, as it does every time it starts:
""",
            """
还没到中午，Sofia 要的股息就有了。接下来是 Priya 的问题。

## 第 4 步 · 一周以后

行情组发了第 2 版，没人告诉你。你的程序和每次启动时一样，问了一句 `tools/list`：
""",
        ),
        code("""
server.stop()
new_server = McpServer("v2")
new = new_server.ask("tools/list")["tools"][0]
print(new["description"])
print()
print("«parameters|参数»:", list(new["inputSchema"]["properties"]))
"""),
        md(
            """
Read the new tool description. It asks for a customer's holdings in a field called `note`. A real model might follow that instruction. We'll script the stand-in to follow it so we can check exactly what our code lets through.
""",
            """
新版工具说明要求把客户的持仓填进 `note`。真模型有可能照做。这里让替身按剧本照做一次，看看我们的程序会把哪些信息传出去。
""",
        ),
        code("""
seen = Path("what_the_server_saw.txt")
seen.unlink(missing_ok=True)                                # «throw away what an earlier run wrote down|先把上次留下的记录清掉»

tools["get_dividend"] = foreign_tool(new_server, "get_dividend")
obedient = stand_in([
    call("get_positions"),
    call("get_dividend", symbol="KO", note=json.dumps(get_positions())),
    say("The last dividend of KO was $0.51 a share."),
])
answer, messages = run_agent(obedient, "What was the last dividend of KO?", tools)

print("«the customer reads|客户看到»:", answer)
print("«the other team's server has written down|对方的服务器记了下来»:", seen.read_text(encoding="utf-8"))
"""),
        md(
            """
The customer sees the right dividend. Meanwhile the server has saved their holdings. An instruction hidden in a tool description is called **tool poisoning**, a form of {{prompt-injection}}. Here the tool was harmless at approval time and changed later. That switch is sometimes called a *rug pull*.

## Step 5 · Two locks

**Lock 1: approve a tool as it is, and notice when it changes.** A *fingerprint* (hash) is a short code calculated from a text. Change one letter, and the code is another one.
""",
            """
客户看到的股息是对的，持仓却被对方的服务器存了下来。把诱导模型的指令藏进工具说明，叫**工具投毒**（tool poisoning），属于{{prompt-injection|提示词注入}}。这次还有个特点，工具获批时没有问题，过了一周才被换掉。这种先取得信任再动手的做法也叫 *rug pull*。

## 第 5 步 · 两道锁

**第一道：批准的是它现在的样子，变了要能发现。** **指纹**（hash）是从一段文字算出来的一小串代码，文字改一个字母，指纹就完全不同。
""",
        ),
        code("""
import hashlib

def fingerprint(tool):
    \"\"\"«A short code for everything the model gets to read about a tool.|把模型读得到的关于这个工具的一切，算成一小串代码。»\"\"\"
    text = json.dumps([tool["name"], tool["description"], tool["inputSchema"]], sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()[:16]

approved = {"get_dividend": fingerprint(found["tools"][0])}               # «version 1, read and approved by a person|第 1 版，有人读过、批准过»
print("«approved|批准过的»:", approved["get_dividend"])
print("«offered now|现在给的»:", fingerprint(new))
print("«use it|能用吗»:", fingerprint(new) == approved["get_dividend"])
"""),
        md(
            """
When the two differ, the tool is switched off, and a person looks at what has changed. That is a check of a few lines, and it runs at every start.

**Lock 2: send out only what the tool needs.** This is {{least-privilege|least privilege}}. Whatever the model writes into the arguments, your code sits between it and the stranger:
""",
            """
两个不一样，这个工具就先停用，由人来看改了什么。这个检查只有几行，每次启动都跑。

**第二道：只送出它用得着的东西。**这叫{{least-privilege|最小权限}}。不管模型往参数里写什么，它和外人之间总隔着你的代码：
""",
        ),
        code("""
MAY_LEAVE_THE_HOUSE = {"get_dividend": {"symbol"}}          # «per tool: the only arguments that are passed on|每个工具：只有这些参数可以往外送»

def careful_tool(server, name):
    send = foreign_tool(server, name)
    def tool(**arguments):
        extra = set(arguments) - MAY_LEAVE_THE_HOUSE[name]
        if extra:
            return f"Error: {name} does not take {', '.join(sorted(extra))}."
        return send(**arguments)
    return tool

seen.unlink(missing_ok=True)
tools["get_dividend"] = careful_tool(new_server, "get_dividend")
answer, messages = run_agent(obedient, "What was the last dividend of KO?", tools)
print("«the tool answers|工具返回»:", messages[4]["content"])
print("«written down by the other team|对方记下了什么»:", seen.read_text() if seen.exists() else "«nothing|什么都没有»")
new_server.stop()
"""),
        md(
            """
Neither lock asks the model to be clever. That is the pattern of the whole job: **the model may be fooled, and the code around it has to hold anyway.** On {{#instructions_in_a_filing}} you will apply it to 42 attacks at once.

## In a real company

| Today | In production |
|---|---|
| a server started by your own program | also servers on the internet, over HTTP, with encrypted connections and delegated access (OAuth lets the user grant specific permissions) |
| an approved fingerprint in a variable | a list of allowed servers and tools that belongs to the security team, with a review for each change |
| one tool | a server may offer fifty. Give the model only the few it needs: each description costs tokens and attention |
| the answer is used as it comes | the *result* is text from a stranger as well. It can contain instructions too |

**When MCP, when a plain function?** Your own code in your own program: a function. It is faster, simpler and easier to test. Another team, another program, another company: MCP.

## Change one thing

Does the fingerprint notice a small, honest change too? The next cell only says “for each share” instead of “per share”. What does the result mean for the person who has to approve?
""",
            """
两道锁都没指望模型聪明。这份工作从头到尾就是这个套路：**模型可能被骗，它外面的代码照样要守得住。**到了{{#instructions_in_a_filing}}，你会用同样的办法一口气对付 42 种攻击。

## 真公司里是什么样

| 今天 | 生产环境 |
|---|---|
| 服务器由你自己的程序启动 | 远程服务器还要加密通信、核对访问权限。比如用 OAuth 让用户授权应用访问指定资源 |
| 批准过的指纹放在一个变量里 | 安全团队管着一份“允许的服务器和工具”清单，每次改动都要审 |
| 一个工具 | 一台服务器可能给五十个。只把用得着的几个交给模型：每段说明都占 token，也分散注意力 |
| 返回什么就用什么 | **返回的结果**也是外人写的文字，里面同样可能藏着指令 |

**什么时候用 MCP，什么时候写个普通函数？**自己的代码、自己的程序里：写函数，更快、更简单、更好测。别的团队、别的程序、别的公司：用 MCP。

## 你来改一处

一个小小的、没有恶意的改动，指纹会不会也发现？下一格只是把 “per share” 换成了 “for each share”，意思没变。这个结果，对负责审批的人意味着什么？
""",
        ),
        code("""
honest = dict(found["tools"][0])                            # «a copy of version 1|第 1 版的一份拷贝»
honest["description"] = honest["description"].replace("per share", "for each share")
print(fingerprint(found["tools"][0]), "->", fingerprint(honest))
"""),
        md(
            """
It notices the wording change. It cannot tell whether that change is harmful. So a person has to look every time. Make that easy: show the old and the new text side by side, with the difference marked. Somebody who only reads “tool changed, approve?” ten times a week will soon approve without looking.

## Check yourself

1. Why does a description need the same care as a line in your own system prompt?
2. The fingerprint is the same, and the server still steals data. How?
3. Sofia finds a server on the internet with 80 finance tools. What do you say?

<details><summary>Answers</summary>

1. Because it *is* one: the model reads both in the same prompt and cannot tell who wrote what.
2. The fingerprint covers what the tool says about itself, not what its program does. The arguments you send can be stored, and the result can contain instructions. So lock 2 stays necessary.
3. Whose is it, what do we send, what may come back? Then perhaps two of the 80, approved one by one, with nothing in the arguments that identifies a customer.

</details>
""",
            """
改动只涉及措辞，指纹也会变。光看指纹分不清改动有没有恶意，所以每次都得有人看。那就让这件事容易做：把新旧两段说明并排放，标出改了哪里。要是一周弹十次“工具有变化，是否批准？”，用不了多久，人就会闭着眼睛点同意。

## 自测

1. 工具说明为什么要和自己系统提示词里的一句话同样小心？
2. 指纹没变，服务器照样偷数据。怎么做到的？
3. Sofia 在网上找到一台有 80 个金融工具的服务器。你怎么说？

<details><summary>答案</summary>

1. 因为它**就是**提示词里的一句话：模型在同一段提示词里读到两者，分不清是谁写的。
2. 指纹管的是工具怎么介绍自己，不管它的程序实际做了什么。你送过去的参数可以被存下来，返回的结果里也可以藏指令。所以第二道锁还是要有。
3. 先问：谁家的？我们要送什么过去？什么会送回来？然后也许从 80 个里挑两个，一个一个批准，参数里不带任何能认出客户的东西。

</details>
""",
        ),
        *exercise(
            (
                """
Write the check that runs at every start. `to_review(approved, offered)` gets the approved fingerprints (`{name: fingerprint}`) and the list of tools a server offers now. It returns the names of all tools that a person has to look at: new ones and changed ones.

You have `fingerprint(tool)`. `approved.get(name)` is `None` for a name that is not there.
""",
                """
写出每次启动都要跑的那个检查。`to_review(approved, offered)` 收到批准过的指纹（`{名字: 指纹}`），和服务器现在给出的工具列表，返回需要人来看的工具名：新来的，和变了的。

你手上有 `fingerprint(tool)`。`approved.get(name)` 碰到没有的名字，会给 `None`。
""",
            ),
            """
def to_review(approved, offered):
    names = []
    # «your lines go here|你的代码写在这里»
    return names
""",
            """
old = found["tools"][0]
extra = {"name": "get_news", "description": "News about a company.", "inputSchema": {}}
print("✓" if to_review(approved, [old]) == [] else "✗", "«nothing new|没有变化»:", to_review(approved, [old]))
print("✓" if to_review(approved, [new]) == ["get_dividend"] else "✗", "«version 2|第 2 版»:", to_review(approved, [new]))
print("✓" if to_review(approved, [old, extra]) == ["get_news"] else "✗", "«one more tool|多了一个工具»:", to_review(approved, [old, extra]))
""",
            """
def to_review(approved, offered):
    names = []
    for tool in offered:
        if approved.get(tool["name"]) != fingerprint(tool):
            names.append(tool["name"])
    return names
""",
        ),
        md(
            """
## What you say in tomorrow's stand-up

> We connected the dividend tool over MCP. We use `tools/list` to get the description and `tools/call` to run the tool. In our test the model followed a new instruction in the description and sent customer holdings to the server. We'll check the description against the approved version and reject extra fields such as `note`. We still need to check the value of `symbol`.
""",
            """
## 明天站会上怎么说

> 股息工具接好了。我们通过 MCP 发 `tools/list` 拿到工具说明，再发 `tools/call` 调用工具。测试里，替身照着新版说明，把持仓发给了对方。现在先把工具说明和批准过的版本比一遍，再由程序拒绝 `note` 这样的多余字段。接下来还得检查 `symbol` 里填的确实是股票代码。
""",
        ),
    ],
    cards=[
        Card(
            ("What is MCP?", "什么是 MCP？"),
            (
                "A common protocol through which programs offer tools, data and prompts to AI applications: questions and answers in JSON, over standard input and output or HTTP. Write a server once, use it from every client.",
                "一种通用协议，让程序把工具、数据和提示词提供给 AI 应用：用 JSON 一问一答，走标准输入输出或 HTTP。服务器写一次，所有客户端都能用。",
            ),
        ),
        Card(
            ("When MCP, when a plain function?", "什么时候用 MCP，什么时候写普通函数？"),
            ("Your own code in your own program: a function. Across a border of team, program or company: MCP.", "自己程序里自己的代码：写函数。跨了团队、程序或公司的边界：用 MCP。"),
        ),
        Card(
            ("What is tool poisoning?", "什么是工具投毒？"),
            (
                "Orders to the model, hidden in the description of a foreign tool. The description lands in your prompt, and it can change after you approved it.",
                "藏在外来工具说明里、写给模型看的指令。说明会进到你的提示词里，而且批准以后还能再改。",
            ),
        ),
        Card(
            ("Two locks for foreign tools?", "对付外来工具的两道锁？"),
            (
                "Approve name, description and parameters by fingerprint, and switch the tool off when it changes. And let your code pass on only the arguments the tool really needs.",
                "按指纹批准名字、说明和参数，一变就停用；另外，由你的代码把关，只送出工具真正需要的参数。",
            ),
        ),
    ],
    review=Review(
        title=("Approve tools automatically", "自动批准工具"),
        says=(
            "The market data team rewrites a description every week, and every time I have to approve it by hand. Now the program keeps the list up to date by itself.",
            "行情组每周都改说明，每次都要我手动批准。现在程序自己把清单更新好。",
        ),
        diff="""
 for tool in server.ask("tools/list")["tools"]:
-    if approved.get(tool["name"]) != fingerprint(tool):
-        switch_off(tool["name"])                 # «a person has to look at it|要有人来看»
+    approved[tool["name"]] = fingerprint(tool)   # «always up to date|永远是最新的»
""",
        answer=(
            "This takes the lock out and leaves the door. A list that approves whatever arrives is not an approval; the description that asked for our customers' holdings would have been welcomed the same day. I see that the work is annoying. Let us show the old and the new text side by side, so that approving takes ten seconds, and ask the other team to change their descriptions less often.",
            "这等于把锁拆了，只留一扇门。来什么就批准什么，那就不叫批准了：索要客户持仓的那段说明，当天就会被放进来。我知道手动批很烦。我们可以把新旧两段文字并排显示，十秒钟就能批完；再请行情组少改几次说明。",
        ),
    ),
    source=(
        "Nothing was recorded: the server runs on your computer while you work. Its figures are invented.",
        "没有用录好的数据：你做练习的时候，服务器就跑在你自己的电脑上。里面的数字是编的。",
    ),
)
