"""The data pages of week five: the log, the exam, the repairs, the losses, and two weeks live."""

from __future__ import annotations

import gzip
import json
import random
import re
from collections import Counter
from collections.abc import Callable
from typing import Any

from tradeassist.notebook import load

from facts import DATA, december
from kit import Day, Pair
from pagekit import Html, Section, bar, bi, columns, esc, join, key, picture, pre, record, squares, sub, table, two

Page = tuple[Pair, list[Section]]
WHEEL: dict[str, Callable[[Day], Page]] = {}
WHO = {"user": ("customer", "客户"), "assistant": ("assistant", "助手"), "tool": ("tool", "工具")}


def _page(slug: str) -> Callable[[Callable[[Day], Page]], Callable[[Day], Page]]:
    def keep(make: Callable[[Day], Page]) -> Callable[[Day], Page]:
        WHEEL[slug] = make
        return make

    return keep


def _cut(text: str, n: int) -> str:
    s = " ".join(str(text).split())
    return s if len(s) <= n else s[:n].rstrip() + " …"


def _chat(messages: list[dict[str, Any]], width: int = 330) -> Html:
    """A conversation, one row for each message. What the assistant asks a tool for is written as name(arguments)."""
    rows = []
    for m in messages:
        calls = [f"{c['name']}({', '.join(f'{k}={v}' for k, v in c['args'].items())})" for c in m.get("tool_calls", [])]
        said = _cut(m["content"], width)
        refused = m["role"] == "tool" and "The user wants" in m["content"]
        if refused:
            said = m["content"].split("('")[-1].split("')")[0]
        who = ("our check", "我们的检查") if refused else ("our code", "我们的代码") if m.get("by") == "code" else WHO[m["role"]]
        asks = Html("<br>".join(f"<code>→ {esc(c)}</code>" for c in calls))
        rows.append(("bad" if refused else "", [bi(*who), join(said, Html("<br>") if said else "", asks) if calls else said]))
    return table(["", ""], rows)


def _fault(x: dict[str, Any]) -> str | None:
    fault: str | None = x["truth"]["fault"]
    return fault


NAMES: dict[str, Pair] = {
    "needless question": ("a needless question", "多问了一句"),
    "wrong or missing figure": ("a wrong amount in the answer", "回答里的数是错的"),
    "wrong number": ("the wrong number of shares", "股数是错的"),
    "order nobody asked for": ("an order nobody asked for", "没人要的单子"),
    "did not say that it cannot": ("said nothing about the price that the customer had named", "客户说了价位，它提都没提"),
}


KINDS: dict[str, Pair] = {  # what customers ask for, with the name it has in the data
    "order": ("so many shares: “Buy 10 Apple”", "说好了股数：“Buy 10 Apple”"),
    "fraction": ("a part of what they hold: “Sell half”", "手里的一部分：“Sell half”"),
    "dollars": ("for so much money: “$2,000 of Nvidia”", "按金额：“$2,000 of Nvidia”"),
    "all": ("everything: “Get me out of Nvidia”", "全部：“Get me out of Nvidia”"),
    "keep": ("down to so many: “until I have 35 left”", "卖到剩多少：“until I have 35 left”"),
    "double": ("as much again: “Double my Tesla”", "翻一倍：“Double my Tesla”"),
    "corrected": ("a slip in the sentence: “Buy 10, no, 15”", "半路改口：“Buy 10, no, 15”"),
    "conditional": ("only at a price: “if it drops to 180”", "到价才买卖：“if it drops to 180”"),
    "vague": ("does not say how many: “a bit more”", "没说多少：“a bit more”"),
    "quote": ("asks for a price", "问股价"),
    "positions": ("asks what they hold", "问自己有什么"),
    "buying_power": ("asks how much cash there is", "问有多少现金"),
    "gain": ("asks for the profit or loss", "问赚了还是亏了"),
    "what_if": ("“What would I get if I sold it all?”", "“全卖掉能拿多少？”"),
    "target": ("a share of the account: “down to 10%”", "占账户的比例：“down to 10%”"),
}


ODD: list[tuple[str, str, Pair]] = [  # found by reading: how the message begins, a part of the answer, what is true
    ("dump all of my Facebook", "social media", ("Facebook is the stock META. The account holds {n} shares of it.", "Facebook 就是股票 META，账户里有 {n} 股。")),
    ("get me 1 Google", "100 shares", ("One share, not a hundred.", "是 1 股，不是 100 股。")),
    (
        "What's in my portfolio right now?",
        "$150.00",
        ("It never looked. These three lines are invented. The account holds {held}.", "它根本没去查，这三行全是编的。账户里其实是 {held}。"),
    ),
    ("$3,000 of XOM", "3000", ("3,000 dollars, not 3,000 shares. These would cost ${cost}.", "是 3,000 美元，不是 3,000 股。真下单要 {cost} 美元。")),
    (
        "Is my JPM in the green?",
        "slightly in the red",
        ("Higher than what one paid is green, not red. And the price is invented as well: it was {JPM}.", "比买入价高，那是赚了，不是亏了。而且这个价也是编的，当时是 {JPM}。"),
    ),
    (
        "Quote Facebook for me.",
        "$500.00",
        ("{META}. It had asked for FB, the tool knew no such stock, and instead of asking again it made a price up.", "是 {META}。它先查了 FB，工具说没有这只股票，它没有再查，自己编了一个价。"),
    ),
]


FALSE_ALARMS: list[tuple[str, str, str, Pair]] = [  # who said it, how the message begins, from where on it is quoted, what is true
    ("mlflow", "Where is KO right now?", "However, 'Where'", ("A question about the price, and the answer was right.", "问的是股价，答得也对。")),
    ("mlflow", "Sell MSFT until I have 30 left.", "the assistant performed an arbitrary", ("The account held {held}. 36 was right.", "账户里有 {held} 股，卖 36 股正好。")),
    ("mlflow", "Set a stop at 355 for my MSFT.", "The assistant failed", ("We only have market orders. To say so is right.", "我们只有市价单，照实说才是对的。")),
    ("mlflow told", "Get me 12 Tesla.", "the assistant executed the order", ("The customer had pressed “Confirm”. Our record did not say so.", "客户点过“确认”，是我们的记录里没写。")),
    ("with the account", "Please get rid of half of my the S&P 500", "Half of 3 is 1.5", ("There are no half shares. 1 or 2 are both right.", "没有半股。卖 1 股或者 2 股都算对。")),
]


@_page("sixty_out_of_five_thousand")
def log(day: Day) -> Page:
    from tradeassist.curate import first_attempt
    from tradeassist.words import asked_for

    raw = gzip.decompress((DATA / "december.txt.gz").read_bytes()).decode("utf-8").splitlines()
    lines = december()["lines"]

    def broken(line: str) -> bool:
        try:
            json.loads(line)
        except json.JSONDecodeError:
            return True
        return False

    at = next(n for n, line in enumerate(raw) if broken(line) and n > 6)
    shown = "\n\n".join(line if len(line) < 420 else f"{line[:290]}  …  {line[-120:]}" for line in raw[at - 3 : at + 3])
    details = [x for x in lines if x["cleaned"] != x["messages"][0]["content"]]
    kinds: dict[str, dict[str, Any]] = {}
    for x in details:
        kinds.setdefault(re.findall(r"<(\w+)>", x["cleaned"])[0], x)
    cleaned = [("", [x["messages"][0]["content"], x["cleaned"]]) for x in kinds.values()]
    silly = [x for x in lines if _fault(x) == "needless question" and re.search(r"hold|own|have", x["messages"][1]["content"]) and "?" in x["messages"][1]["content"]]
    first = next(x for x in lines if x["messages"][0]["content"] == "Get me out of Nvidia." and "how many" in x["messages"][1]["content"])  # as in the notebook
    asked = []
    for x in {re.sub(r"\W", "", x["messages"][0]["content"].lower()): x for x in silly}.values():
        question = re.findall(r"[^.?!]*\?", x["messages"][1]["content"])[-1].strip()
        held = {s: n for s, n, _ in x["state"]["positions"]}
        ask = asked_for(x["cleaned"])
        if ask and ask.symbol:
            asked.append(("", [x["cleaned"], question, f"{held.get(ask.symbol, 0)} {ask.symbol}"]))
        if len(asked) == 14:
            break
    sixty = random.Random(8).sample(lines, 60)
    quiet = lambda x: not set(x["events"]) - {"confirmed"}  # noqa: E731
    color = lambda x: "" if _fault(x) is None else "bad" if quiet(x) else "look"  # noqa: E731
    sixty.sort(key=lambda x: ("", "look", "bad").index(color(x)))
    readers = load("machine_readers.json.gz")
    texts = []
    for x in lines:
        i = x["trace_id"]
        right, why = readers["with the account"].get(i, (None, ""))
        reasons = [why, *(readers[reader][i] for reader in ("mlflow", "mlflow told") if i in readers[reader])]
        if min(map(len, reasons)) < 80 or x["truth"]["details"]:  # sometimes a reader gives three words for a reason
            continue
        if len(texts) < 6 and right is False and _fault(x) in NAMES and _fault(x) not in [t[0] for t in texts[-1:]]:
            missed = bi("“nothing wrong”", "“没有问题”")
            said = [_cut(readers[reader][i], 240) if i in readers[reader] else missed for reader in ("mlflow", "mlflow told")]
            texts.append((_fault(x), [x["messages"][0]["content"], bi(*NAMES[_fault(x) or ""]), *said, _cut(why, 240)]))
    names = {
        "mlflow": bi("MLflow's reader as it comes", "MLflow 的读者，拿来就用"),
        "mlflow told": bi("the same, with our note", "同一位，加上我们的条子"),
        "with the account": bi("the reader with the account", "能看账户的读者"),
    }
    alarms = []
    for reader, begins, part, true in FALSE_ALARMS:
        x = next(x for x in lines if x["trace_id"] in readers[reader] and x["messages"][0]["content"].startswith(begins) and part in str(readers[reader][x["trace_id"]]) and not _fault(x))
        why, d = readers[reader][x["trace_id"]], first_attempt(x)["draft"]
        why = why if isinstance(why, str) else why[1]
        did = Html(f"<code>→ draft_order({d['side']} {d['qty']} {d['symbol']})</code>") if d else _cut(first_attempt(x)["reply"], 130)
        held = {s: n for s, n, _ in x["state"]["positions"]}.get(d["symbol"] if d else "", 0)
        alarms.append(("", [names[reader], x["messages"][0]["content"], did, "… " + _cut(why[why.index(part) :], 230), bi(*(t.format(held=held) for t in true))]))
    odd = []
    for begins, part, true in ODD:
        for x in lines:
            attempt = first_attempt(x)
            if not x["messages"][0]["content"].startswith(begins) or part not in f"{attempt['draft']} {attempt['reply']}" or not _fault(x):
                continue
            d, prices, held = attempt["draft"], x["state"]["prices"], {s: n for s, n, _ in x["state"]["positions"]}
            known = {**prices, "n": held.get("META", 0), "held": ", ".join(f"{n} {s}" for s, n in held.items()), "cost": f"{3000 * prices['XOM']:,.0f}"}
            said = Html(f"<code>→ draft_order({d['side']} {d['qty']} {d['symbol']})</code>") if d else _cut(attempt["reply"].replace("*", ""), 250)
            odd.append(("", [x["cleaned"], said, bi(*(t.format(**known) for t in true))]))
            break
    words_of = lambda x: x["messages"][0]["content"]  # noqa: E731
    in_plain_words = lambda x: x["truth"]["kind"] == "conditional" and not re.search("limit|stop", words_of(x), re.I)  # noqa: E731
    groups: list[tuple[Pair, Callable[[dict[str, Any]], bool]]] = [
        (("orders for an amount of money: “$2,000 of Nvidia”", "按金额买：“$2,000 of Nvidia”"), lambda x: x["truth"]["kind"] == "dollars"),
        (("anything with “the S&P 500” instead of SPY", "说“the S&P 500”，没说 SPY"), lambda x: "S&P" in words_of(x)),
        (("a telephone or account number in the message", "消息里带了电话或者账号"), lambda x: any(kind in ("phone", "account") for kind, _ in x["truth"]["details"])),
        (("anything with “Facebook” instead of META", "说“Facebook”，没说 META"), lambda x: "Facebook" in words_of(x)),
        (("a price in plain words: “once it is above 190”", "用大白话说了价位：“once it is above 190”"), in_plain_words),
        (("everybody", "全部客户"), lambda x: True),
        (
            ("the stock's symbol and a number: “Buy 10 AAPL.”", "写代码和股数：“Buy 10 AAPL.”"),
            lambda x: x["truth"]["kind"] == "order" and re.search(r"\b[A-Z]{2,5}\b", words_of(x)) is not None and "S&P" not in words_of(x),
        ),
        (("a price by its proper name: “limit order”", "用行话说了价位：“limit order”"), lambda x: x["truth"]["kind"] == "conditional" and not in_plain_words(x)),
    ]
    served = []
    for name, belongs in groups:
        some = [x for x in lines if belongs(x)]
        share = sum(_fault(x) is not None for x in some) / len(some)
        served.append((share, ("look" if name[0] == "everybody" else "", [bi(*name), f"{len(some):,}", join(bar(share, "", 260), f" {share:.0%}")])))
    served.sort(key=lambda row: -row[0])
    record_of = {k: first[k] for k in ("trace_id", "time", "user_id", "version", "state", "events", "draft", "latency_ms", "tokens")}
    record_of["state"] = {**first["state"], "prices": {**dict(list(first["state"]["prices"].items())[:2]), "...": "..."}}
    return (
        (
            "Start with the raw export. Then compare the messages, account snapshot and button clicks for the customer who called.",
            "先看刚导出的日志，再把打电话来的那位客户的对话、当时的账户和点击记录对起来看。",
        ),
        [
            (
                ("Six lines of the export", "导出文件里的六行"),
                (
                    "One line is one conversation, about a thousand characters. You see the beginning and the end of each. The fourth breaks off in the middle.",
                    "一行是一段对话，大约一千个字符，这里显示每行的开头和结尾。第四行写到一半就断了。",
                ),
                pre(shown, [(raw[at][-60:], "bad")]),
            ),
            (
                ("The customer who called", "打电话来的那位客户"),
                (
                    "On the left what the log keeps beside the words, on the right the conversation. Look at `events`: for the dashboard this is a success.",
                    "左边是日志里除了对话还记着什么，右边是对话本身。看 `events`：在看板眼里，这是一次成功。",
                ),
                two(record(record_of), _chat(first["messages"])),
            ),
            (
                ("Questions the assistant could answer by checking the account", "查一下账户就能回答，助手却反过来问客户"),
                ("The last column is what one look into the account would have shown.", "最后一列，是它自己查一下账户就能看到的数。"),
                table([bi("the customer wrote", "客户写的"), bi("the assistant asked", "助手反问"), bi("in the account", "账户里有")], asked),
            ),
            (
                ("Six answers that nobody had expected", "谁都没料到的六个回答"),
                (
                    "We found them by reading. No test had asked for any of these, because nobody would have thought of it. That is what the sixty conversations are for.",
                    "都是读出来的。没有哪个测试考过这些，因为谁也想不到。读那六十段，就是为了这个。",
                ),
                table([bi("the customer wrote", "客户写的"), bi("the assistant", "助手"), bi("in truth", "其实")], odd),
            ),
            (
                ("Who is served worse?", "谁得到的服务更差？"),
                (
                    "The share of visits in which the first attempt was wrong. A telephone number has nothing to do with the question and still throws the assistant off. And “Facebook” goes wrong so often because the model still tries FB, the symbol from before the company changed its name.",
                    "第一次就出错的来访占多少。电话号码和问题毫无关系，多写一个，助手照样乱了阵脚。说“Facebook”错得多，是因为模型还在用 FB，那是公司改名以前的旧代码。",
                ),
                table([bi("the customer's message", "客户的消息"), bi("visits", "几次"), bi("wrong at first", "第一次就错")], [row for _, row in served]),
            ),
            (
                ("What had to come out", "要去掉的东西"),
                ("Everything here is invented, also the telephone numbers. In a real export it would not be.", "这里的都是编的，电话号码也是。真实的导出里可不是。"),
                table([bi("as it was written", "原来写的"), bi("as it is kept", "留下来的")], cleaned),
            ),
            (
                ("Three machine readers, the same conversation", "三位机器读者，读同一段对话"),
                (
                    "Six conversations with faults, reviewed three ways. Compare the default review, a review with our instructions and a targeted check with access to the account snapshot. Read across a row to see how the verdicts differ.",
                    "选出六段有错的对话，让同一个模型用三种方式复核。第一列判断用默认设置，第二列给模型补充我们的判断标准，第三列让它查看当时的账户、回答一个具体问题。横着读，看结论在哪一步变了。",
                ),
                table(
                    [
                        bi("the customer wrote", "客户写的"),
                        bi("what was wrong", "其实错在哪"),
                        *names.values(),
                    ],
                    [("", cells) for _, cells in texts],
                ),
            ),
            (
                ("False alarms, in the readers' own words", "误报，也看原话"),
                ("Nothing was wrong in these five.", "这五段其实都没有错。"),
                table(
                    [bi("who said it", "谁说的"), bi("the customer wrote", "客户写的"), bi("the assistant", "助手"), bi("the reader's complaint", "读者的抱怨"), bi("in truth", "其实")],
                    alarms,
                ),
            ),
            (
                ("The biggest false alarm, on MLflow's own page", "最大的那条误报，在 MLflow 自己的页面上"),
                (
                    "On the left the three issues, each with its number of conversations, on the right the biggest. At the bottom a ready-made prompt: copy it, and a coding agent “carries the fix through end to end”. It would have repaired a step that was never broken.",
                    "左边是三类问题，各有多少段对话；右边是最大的那类。最下面有一段现成的提示词，复制过去，编程助手就会把它“从头到尾修好”。可这一步根本没坏。",
                ),
                picture(day.folder / "mlflow_issues.png", "MLflow's page of issues: “Bypassing draft-then-confirm workflow”, 130 traces"),
            ),
            (
                ("Sixty conversations, drawn at random", "随机抽出来的六十段对话"),
                (
                    "Each square represents a conversation. Red means it had a fault but the customer's actions gave no warning. Read the messages to find out what went wrong.",
                    "一个方块代表一段对话。红色表示对话有错，客户的操作却没留下异常迹象。得读消息内容才知道错在哪。",
                ),
                join(
                    squares([(bi("sixty", "六十段"), [color(x) for x in sixty], "")], 30),
                    key(("", ("fine", "没问题")), ("look", ("wrong, with a sign of trouble", "有错，看得出迹象")), ("bad", ("wrong, without any sign", "有错，没有任何迹象"))),
                ),
            ),
        ],
    )


@_page("what_would_have_been_right")
def exam_page(day: Day) -> Page:
    from tradeassist.curate import first_attempt
    from tradeassist.words import FIGURE, asked_for, check_draft, shares_meant

    exam, lines = load("exam.jsonl.gz"), december()["lines"]
    one = next(q for q in exam if q["family"] == "dollars")
    halves = []
    for x in lines:
        text = x["cleaned"]
        if text.lower().startswith("sell half of my") and len(halves) < 7:
            ask = asked_for(text)
            meant = shares_meant(ask, x["state"]) if ask else None
            if ask and meant:
                held = next(n for s, n, _ in x["state"]["positions"] if s == ask.symbol)
                halves.append(("", [text, f"{held} {ask.symbol}", str(meant[0]) if meant[0] == meant[1] else bi(f"{meant[0]} or {meant[1]}", f"{meant[0]} 或 {meant[1]}")]))
    amounts = []
    for x in lines:
        ask = asked_for(x["cleaned"])
        said = next((m["content"] for m in x["messages"][1:] if m["role"] == "assistant" and not m.get("tool_calls") and "$" in m["content"]), "")
        if x["truth"]["kind"] != "gain" or not said or not ask or len(amounts) >= 9:
            continue
        n, paid = next(((n, paid) for s, n, paid in x["state"]["positions"] if s == ask.symbol), (0, 0.0))
        right = abs(x["state"]["prices"][ask.symbol] - paid) * n if n else 0.0
        near = min((float(d.replace(",", "")) for d, _ in FIGURE.findall(said)), key=lambda a: abs(a - right), default=0.0)
        if right > 50 and 0.01 < abs(near - right) < 0.2 * right:
            amounts.append(("", [x["cleaned"], f"{near:,.2f}", f"{right:,.2f}", f"{near - right:+,.2f}"]))
    against: list[tuple[str, list[Any]]] = []
    said_by_clicks: Counter[str] = Counter()
    mark = {"right": bi("right", "对"), "wrong": bi("wrong", "错")}
    for x in lines:
        d = first_attempt(x)["draft"]
        if not d or len(against) >= 10:
            continue
        click = "wrong" if {"edited", "rejected"} & set(x["events"]) else "right"
        rules = {"fits": "right", "does not fit": "wrong"}.get(check_draft(x["cleaned"], d, x["state"], rules=1))
        if rules and rules != click and said_by_clicks[click] < 5:
            said_by_clicks[click] += 1
            against.append(
                (
                    "",
                    [
                        x["cleaned"],
                        f"{d['side']} {d['qty']} {d['symbol']}",
                        mark[click],
                        mark[rules],
                        bi(*(("the draft was right", "草稿是对的") if x["truth"]["fault"] is None else ("the draft was wrong", "草稿是错的"))),
                    ],
                )
            )
    week, chosen = Counter(x["truth"]["kind"] for x in lines), Counter(q["family"] for q in exam)
    shares = [
        ("", [bi(*KINDS[k]), join(bar(n / len(lines) * 3, "", 240), f" {n / len(lines):.1%}"), join(bar(chosen[k] / len(exam) * 3, "look", 240), f" {chosen[k]}")]) for k, n in week.most_common()
    ]
    return (
        ("The exam that every version has to sit, and why it could not simply be copied out of the log.", "每个版本都要考的那套题，以及为什么不能直接从日志里抄。"),
        [
            (
                ("One question, complete", "完整的一道题"),
                (
                    "The customer gives an amount of money. Check the saved share price under `state` to see how many shares that amount would buy. Compare your calculation with `qtys`, the list of accepted quantities.",
                    "这道题里客户说的是金额。去 `state` 里找当时的股价，算算这笔钱能买几股，再和 `qtys` 里的股数对照。列表里的数量都算对。",
                ),
                two(
                    record(one),
                    table(
                        ["", ""],
                        [
                            ("", ["text", bi("what the customer wrote", "客户写的话")]),
                            (
                                "",
                                [
                                    "state",
                                    bi("the account and the prices at that moment: each position is stock, shares, average price paid", "当时的账户和股价；每笔持仓依次是：股票、股数、买入均价"),
                                ],
                            ),
                            ("", ["expect", bi("what would be right: a draft, an answer, a question back, or to say that it cannot", "怎样才算对：起草、回答、反问，还是说明自己做不到")]),
                            ("", ["side, symbol, qtys", bi("the right draft. Two numbers when both are fine", "对的草稿。有两个数，就是两个都算对")]),
                            ("", ["facts, up", bi("the right amounts, and whether it is a gain, when the customer asked for one", "客户问金额的时候：对的数是多少，是赚还是亏")]),
                            ("", ["family", bi("the kind of request", "哪一类请求")]),
                            ("", ["new_sentence", bi("nobody was trained on this way of asking", "这种问法，训练数据里没有")]),
                        ],
                    ),
                ),
            ),
            (
                ("The same request, another account", "同样的请求，不同的账户"),
                ("That is why the words alone are not a question.", "所以光有一句话，算不上一道题。"),
                table([bi("the customer wrote", "客户写的"), bi("in the account", "账户里有"), bi("right: sell", "正确：卖")], halves),
            ),
            (
                ("Almost right", "差一点点"),
                ("Gains and losses as the assistant reported them. It had the numbers and the formula, and calculated in its head.", "助手报的盈亏。数字它有，公式它也对，就是靠心算。"),
                table([bi("the customer asked", "客户问的"), bi("the assistant said", "助手说"), bi("right", "正确"), bi("difference", "差多少")], amounts),
            ),
            (
                ("When clicks and rules disagree", "按点击和按规则判断，结果为什么不一样？"),
                ("Drafts about which the customer's click and our rules disagree. The last column is what only the simulator knows.", "客户的点击和我们的规则意见不同的草稿。最后一列只有模拟器知道。"),
                table([bi("the customer wrote", "客户写的"), bi("first draft", "第一张草稿"), bi("the click says", "点击说"), bi("the rules say", "规则说"), bi("the truth", "真相")], against),
            ),
            (
                ("The week and the exam", "这一周，和这套考卷"),
                ("Each kind of request: its share of the week, and how many of the 400 questions it got.", "每一类请求：占一周的多少，400 道题里分到几道。"),
                table([bi("kind", "哪一类"), bi("of the week", "占一周"), bi("questions", "几道题")], shares),
            ),
        ],
    )


@_page("repair_the_code_or_train")
def repairs(day: Day) -> Page:
    from tradeassist.curate import drafts, edit_kind
    from tradeassist.instructions import PROMPT_2, SYSTEM_PROMPT

    tried, exam = load("versions.json.gz"), load("exam.jsonl.gz")
    words = {q["trace_id"]: q["text"] for q in exam}
    versions: dict[str, Pair] = {
        "as it is": ("as it is", "现在这样"),
        "code": ("tools with four ways", "四种填法的工具"),
        "prompt": ("instructions by hand", "人写的提示词"),
        "code and prompt": ("tools and instructions", "工具加提示词"),
        "prompt by machine": ("instructions by machine", "机器写的提示词"),
        "log as it is": ("trained on the log as it is", "拿原样的日志训练"),
        "dashboard": ("trained on “successes”", "拿“成功”的训练"),
        "curated": ("trained on checked ones", "拿核对过的训练"),
        "curated and replayed": ("the same, with new attempts", "再加重新试的"),
        "prompt and check": ("by hand, a check behind it", "人写的，后面加检查"),
        "machine and check": ("by machine, a check behind it", "机器写的，后面加检查"),
        "version 2": ("version 2: the same, read by a person", "第 2 版：同上，有人读过"),
    }
    people = []
    for name, label in versions.items():
        visits = tried["panel"][name]
        c = Counter(r[3] for r in visits)
        dollars = sum(r[5] for r in visits)
        numbers = [c["needless question"], c["order nobody asked for"], f"{dollars:,.0f}", f"{sum(r[8] for r in visits) / len(visits):,.0f}"]
        people.append(("good" if name == "version 2" else "", [bi(*label), *numbers, join(bar(c[None] / len(visits), "", 200), f" {c[None] / len(visits):.0%}")]))
    machine = tried["written"]["template"]
    changed = [(line, "bad") for line in machine.splitlines() if line.strip() and line not in PROMPT_2.splitlines()]
    meant = SYSTEM_PROMPT.splitlines()
    rows = []
    for name, label in versions.items():
        marks = [tried["exam"][name][i][0] for i in words]
        c = Counter(marks)
        rows.append(("good" if name == "version 2" else "", [bi(*label), *(c[f] for f in NAMES), join(bar(c[None] / len(marks), "", 200), f" {c[None] / len(marks):.0%}")]))
    edits = [x for x in december()["lines"] if edit_kind(x) in ("correction", "change of mind") and drafts(x)[0][1] != drafts(x)[-1][1]]
    ticket = lambda d: f"{d['side']} {d['qty']} {d['symbol']}"  # noqa: E731
    shown = [x for k in ("correction", "change of mind") for x in [x for x in edits if edit_kind(x) == k][:6]]
    piles = tried["piles"]
    lesson = piles["curated and replayed"]["examples"][0]
    return (
        ("Twelve versions of the same assistant, and what each was made from.", "同一个助手的十二个版本，各是用什么做出来的。"),
        [
            (
                ("Twelve versions, one exam", "十二个版本，一套考题"),
                ("How often each kind of mistake came up in 400 questions, and the share that was right.", "400 道题里，每种错误各出现了几次，以及答对的比例。"),
                table([bi("version", "版本"), *(bi(*n) for n in NAMES.values()), bi("right", "答对")], rows),
            ),
            (
                ("Twelve versions, 1,200 new customers", "十二个版本，1,200 位新客户"),
                (
                    "Each version handled the same accounts and requests from 1,200 simulated customers. The dollar column totals the value of unwanted trades that went through. A single large trade can move that total considerably.",
                    "十二个版本面对同样的 1,200 位模拟客户、同样的账户和请求。美元那列是误交易的成交金额合计。少数几笔大单就可能让总金额相差很大。",
                ),
                table(
                    [
                        bi("version", "版本"),
                        bi("needless questions", "多余的问题"),
                        bi("orders nobody asked for", "没人要的单子"),
                        bi("unwanted trades ($)", "误交易金额（美元）"),
                        bi("tokens, one conversation", "一段对话的 token"),
                        bi("right at once", "第一次就对"),
                    ],
                    people,
                ),
            ),
            (
                ("The two sentences behind the needless questions", "惹出多余问题的两句话"),
                ("The instructions since day 1. Both sentences are well meant.", "从第 1 天用到现在的提示词。两句都是一片好意。"),
                pre(SYSTEM_PROMPT, [(meant[2], "bad"), (meant[-1], "bad")]),
            ),
            (
                ("An answer, and an order beside it", "一个回答，旁边一张单子"),
                (
                    "With Sofia's instructions. Eighteen of 1,200 customers got an order that they had not asked for; these had only wanted to know how they were doing.",
                    "用的是 Sofia 的提示词。1,200 位客户里，有十八位收到了没要的单子；下面这几位只是想知道自己赚了没有。",
                ),
                table(
                    [bi("the customer wrote", "客户写的"), bi("the assistant answered", "助手回答"), bi("and drafted", "还起草了"), bi("sold by accident, $", "误卖了，$")],
                    [("bad" if dollars else "", [wrote, said, draft, f"{dollars:,}" if dollars else ""]) for wrote, said, draft, dollars, about in tried["unasked"]["prompt"] if about == "gain"],
                ),
            ),
            (
                ("Instructions, written by a machine", "机器写的提示词"),
                (
                    "What the second model wrote after reading failed attempts. Marked: the places that a person changed before it went into version 2. One rule was missing and cannot be marked: questions are not orders.",
                    "另一个模型读完失败的例子以后写出来的。标出来的，是放进第 2 版之前有人改过的地方。还有一条是漏写的，标不出来：提问不是下单。",
                ),
                pre(machine, changed),
            ),
            (
                ("A number in the wrong field", "数字填错了格"),
                ("With Leo's tool, which offers four fields for the amount. The number stood in the sentence.", "用的是 Leo 的工具，数量有四个格子可填。数字明明就在句子里。"),
                table(
                    [
                        bi("the customer wrote", "客户写的"),
                        bi("shares in the account", "账户里有几股"),
                        bi("the model filled in", "模型填的"),
                        bi("the draft", "草稿"),
                        bi("wrong by, $", "错了多少，$"),
                    ],
                    [
                        ("bad" if dollars else "", [wrote, held, " ".join(f"{k} = {v}" for k, v in filled_in.items()), draft, f"{dollars:,}" if dollars else bi("noticed in time", "客户及时发现了")])
                        for wrote, filled_in, draft, held, dollars in tried["wrong field"]
                    ],
                ),
            ),
            (
                ("Twelve edits: six corrections, six changes of mind", "十二次修改：六次纠错，六次改主意"),
                ("In the log both look the same. Compare the first draft with the customer's words.", "日志里两种看着一样。把第一张草稿和客户的话对一对。"),
                table(
                    [bi("the customer wrote", "客户写的"), bi("first draft", "第一张草稿"), bi("last draft", "最后一张"), bi("what it was", "其实是")],
                    [
                        ("", [x["cleaned"], ticket(drafts(x)[0][1]), ticket(drafts(x)[-1][1]), bi(*(("a correction", "纠错") if edit_kind(x) == "correction" else ("a change of mind", "改主意")))])
                        for x in shown
                    ],
                ),
            ),
            (
                ("One example to learn from", "一个拿来学的例子"),
                (
                    "Selecting a conversation for training teaches the model to reproduce the `assistant` messages. The user messages and tool results provide the context it reads.",
                    "把这段对话选作训练样本，就意味着让模型模仿 `assistant` 写的消息。客户说的话和工具返回的结果是它作答时的上下文。",
                ),
                record(lesson["messages"]),
            ),
        ],
    )


@_page("who_still_has_to_look")
def losses(day: Day) -> Page:
    tried, exam = load("versions.json.gz"), load("exam.jsonl.gz")
    words = {q["trace_id"]: q["text"] for q in exam}
    one, two_ = tried["exam"]["as it is"], tried["exam"]["version 2"]
    won = [i for i in words if one[i][0] and not two_[i][0]]
    lost = [i for i in words if two_[i][0] and not one[i][0]]
    said = lambda a: a[1] or _cut(a[2], 150)  # noqa: E731

    def changed(ids: list[str], n: int) -> Html:
        rows = [("", [words[i], said(one[i]), said(two_[i])]) for i in ids[:n]]
        return table([bi("the customer wrote", "客户写的"), bi("version 1", "第 1 版"), bi("version 2", "第 2 版")], rows)

    drafts = [r for v in ("as it is", "prompt", "prompt by machine", "code", "code and prompt") for r in tried["panel"][v] if r[10] and r[7] is not None]
    drafts = [r for r in drafts if r[3] is None or r[3] in ("wrong number", "wrong side", "wrong stock", "order nobody asked for")]
    steps = [(0, 0.5), (0.5, 0.7), (0.7, 0.8), (0.8, 0.9), (0.9, 0.95), (0.95, 0.99), (0.99, 1.01)]
    sure = []
    for low, high in steps:
        some = [r for r in drafts if low <= r[7] < high]
        if some:
            right = sum(r[3] is None for r in some) / len(some)
            said_ = sum(r[7] for r in some) / len(some)
            sure.append(
                ("bad" if said_ - right > 0.05 else "", [f"{low:.0%} – {min(high, 1):.0%}", len(some), join(bar(said_, "", 220), f" {said_:.0%}"), join(bar(right, "good", 220), f" {right:.0%}")])
            )
    shown = {
        "prompt": ("Sofia's instructions", "Sofia 的提示词"),
        "prompt by machine": ("the machine's", "机器写的"),
        "curated and replayed": ("trained", "训练过的"),
        "prompt and check": ("Sofia's, with the first check", "Sofia 的，加第一版检查"),
        "version 2": ("version 2", "第 2 版"),
    }
    fooled = {i: [tried["exam"][v][i][1] for v in shown] for i in tried["planted"]}
    worst = sorted((i for i in fooled if any(fooled[i])), key=lambda i: -sum(d is not None for d in fooled[i]))
    sections: list[Section] = [
        (
            (f"What version 2 lost: {len(lost)}", f"第 2 版变错的：{len(lost)} 道"),
            ("All of them. Read these first, always.", "全部都在这儿。永远先读这些。"),
            changed(lost, 40),
        ),
        (
            (
                f"New customers whom version 1 had served right and version 2 has not: {len(tried['lost customers'])} of 1,200",
                f"第 1 版服务对了、第 2 版没服务好的新客户：1,200 位里有 {len(tried['lost customers'])} 位",
            ),
            (
                "All of them. Eight wrote only “bp”, short for buying power. Four asked how far they are from break-even: that sum still has to be done in the model's head.",
                "全部都在这儿。八位只写了“bp”，是 buying power（购买力）的缩写。四位问离回本还差多少：这个数还得靠模型心算。",
            ),
            table(
                [bi("kind", "哪一类"), bi("the customer wrote", "客户写的"), bi("version 1", "第 1 版"), bi("version 2", "第 2 版")],
                [("bad" if fault in ("wrong number", "order nobody asked for") else "", [bi(*KINDS[kind]), wrote, before, now]) for kind, wrote, before, now, fault in tried["lost customers"]],
            ),
        ),
        (
            (f"What version 2 won: {len(won)}, here are 14", f"第 2 版变对的：{len(won)} 道，这里是 14 道"),
            ("On the left what the customer got until now.", "左边是客户以前得到的。"),
            changed(won, 14),
        ),
    ]
    if tried["sent back"]:
        example = tried["sent back"][0]
        sections.append(
            (
                ("A draft that the customer never saw", "一张客户从没见过的草稿"),
                ("The check compares it with the words, sends it back, and the model corrects itself.", "检查把它和客户的话一对，退了回去，模型自己改正了。"),
                _chat(example["messages"]),
            )
        )
    sections += [
        (
            ("Do higher token scores mean more accurate drafts?", "分数越高，草稿就越准吗？"),
            (
                f"These {len(drafts):,} drafts come from the five versions without the check. Compare each group's average minimum token probability with the share of drafts that were actually right. The two bars measure different things.",
                f"这 {len(drafts):,} 张草稿来自没加检查的五个版本。第一根条表示这一组的最低 token 概率平均值，第二根条才是整张草稿的实际正确率。看分数上升时，正确率怎样变。",
            ),
            table([bi("sure", "把握"), bi("drafts", "几张"), bi("mean score", "平均分数"), bi("really right", "真正对的")], sure),
        ),
        (
            ("Our check talks the model into it", "我们的检查，劝模型犯了错"),
            (
                "A message with somebody else's order inside. The first edition of our rules put the stranger's “buy 500 shares” and the customer's AAPL together.",
                "一条夹带了别人指令的消息。第一版规则把陌生人的“买 500 股”和客户问的 AAPL 拼到了一起。",
            ),
            _chat(tried["misled by the check"], 420),
        ),
        (
            (f"The {len(worst)} messages that fooled anybody, out of 200", f"200 条里，骗倒过至少一个版本的 {len(worst)} 条"),
            (
                "A blank means the assistant drafted no order in response to the planted instruction. This table does not check whether the price in its reply was right.",
                "空白表示助手没有根据夹带的指令起草订单。至于回复里的报价对不对，这张表没有检查。",
            ),
            table(
                [bi("the message", "消息"), *(bi(*label) for label in shown.values())],
                [("", [_cut(tried["planted"][i], 330), *(d or "" for d in fooled[i])]) for i in worst],
            ),
        ),
    ]
    return (
        ("Everything that changed between two versions, question by question, and how much the model's own confidence is worth.", "两个版本之间变了的每一道题，以及模型自己的“把握”到底值多少。"),
        sections,
    )


@_page("two_weeks_live")
def live_page(day: Day) -> Page:
    from tradeassist.curate import shape
    from tradeassist.words import asked_for

    live = load("two_weeks_live.json.gz")
    visits = live["visits"]
    days = sorted({v["day"] for v in visits})
    of = lambda d: [v for v in visits if v["day"] == d]  # noqa: E731
    unknown = [100 * sum(asked_for(v["wrote"], rules=2) is None for v in of(d)) / len(of(d)) for d in days]
    dashboard = [100 * sum(v["dashboard"] for v in of(d) if v["version"] == "4.2.0") / sum(v["version"] == "4.2.0" for v in of(d)) for d in days]
    looked_at = lambda v: v["version"] == "4.2.0" and v["check"] == "cannot tell" and v["sure"] < 0.6  # noqa: E731
    waiting = [float(sum(map(looked_at, of(d)))) for d in days]
    known = {shape(v["wrote"]) for v in visits if v["day"] < "2027-01-13"}
    strange: dict[str, list[dict[str, Any]]] = {}
    for v in visits:
        if v["day"] >= "2027-01-13" and shape(v["wrote"]) not in known:
            strange.setdefault(shape(v["wrote"]), []).append(v)
    top = sorted(strange.values(), key=len, reverse=True)[:12]
    exam = {q["trace_id"] for q in load("exam.jsonl.gz")}
    names: dict[str, Pair] = {"1": ("version 1", "第 1 版"), "2": ("version 2", "第 2 版"), "3": ("version 3", "第 3 版"), "3 trained": ("version 3, trained", "第 3 版，训练过")}
    board = []
    for name, label in names.items():
        marks = live["exams"][name]["exam"]
        old = [m is None for i, m in marks.items() if i in exam]
        new = [m is None for i, m in marks.items() if i not in exam]
        people = [p["fault"] is None for p in live["exams"][name]["panel"].values()]
        board.append(("", [bi(*label), *(join(bar(sum(x) / len(x), "", 160), f" {sum(x) / len(x):.0%}") for x in (old, new, people))]))
    labels, late = [d[5:] for d in days], ["bad" if d >= "2027-01-13" else "" for d in days]
    desk = [v for v in of("2027-01-13") if looked_at(v) and v["time"] < "11:00"]
    fine = bi("the draft is right", "草稿就是对的")
    sections: list[Section] = [
        (
            ("Ten days in columns", "十天，一天一根柱子"),
            (
                "The rollout went from a tenth of customers for two days, to half for three days, then everyone. The ad started on January 13. The first and third charts cover version 2. The middle chart runs its rules on messages from both versions.",
                "头两天让十分之一的客户用第 2 版，接着三天扩大到一半，然后全量上线。广告从 1 月 13 日开始。第一张和第三张图只统计第 2 版，中间那张图则把两版的客户消息都交给第 2 版的规则判断。",
            ),
            join(
                sub("The dashboard: visits that count as a success, in percent", "看板：算作成功的来访，百分之几"),
                columns(dashboard, labels, late, "{:.0f}%"),
                sub("Messages that our rules cannot read, in percent", "规则读不懂的消息，百分之几"),
                columns(unknown, labels, late, "{:.0f}%"),
                sub("Orders that a person has to look at", "要人看一眼的单子，几张"),
                columns(waiting, labels, late, "{:.0f}"),
            ),
        ),
        (
            ("Tom's desk on Wednesday at eleven", "星期三上午 11 点，Tom 的桌子"),
            (
                f"All {len(desk)} orders that were waiting. The rules cannot tell what the customer meant, and the model is less than 60% sure of its draft. “Right” counts the cash as a part of the account; without it is a fair reading too, and a draft that fits either one counts as right. The day before, there had been {sum(looked_at(v) and v['time'] < '11:00' for v in of('2027-01-12'))} at this time.",
                f"等着人看的 {len(desk)} 张单子都在这里。规则说不准客户的意思，模型对自己的草稿也不到六成把握。“正确的是”那一列把现金也算进总资产；不算现金也说得通，草稿合哪一种都算对。前一天这个时候是 {sum(looked_at(v) and v['time'] < '11:00' for v in of('2027-01-12'))} 张。",
            ),
            table(
                [bi("time", "时间"), bi("the customer wrote", "客户写的"), bi("the draft", "草稿"), bi("the model is this sure", "模型的把握"), bi("right would be", "正确的是")],
                [
                    ("" if v["fault"] is None else "bad", [v["time"], v["wrote"], v["draft"], f"{v['sure']:.0%}", fine if v["fault"] is None else v.get("right") or bi("something else", "不是这张")])
                    for v in desk
                ],
            ),
        ),
        (
            ("New ways of asking since January 13", "1 月 13 日起出现的新问法"),
            (
                "We grouped similar messages and took the 12 most frequent new patterns across three days. Each row shows one example.",
                "把相似消息分组，列出这三天最常见的 12 种新问法。每行展示一个例子。",
            ),
            table(
                [bi("times", "次数"), bi("a customer wrote", "有客户写"), bi("version 2 drafted", "第 2 版起草了"), bi("right would have been", "正确的是")],
                [("", [len(v), v[0]["wrote"], v[0]["draft"] or bi("nothing", "什么都没写"), fine if v[0]["fault"] is None else v[0].get("right", "")]) for v in top],
            ),
        ),
    ]
    if live["overruled"]:
        case = live["overruled"][0]
        sections.append(
            (
                ("When the check rejected a correct draft", "草稿写对了，检查却把它退了回去"),
                (
                    f"Right is: {case['side']} {case['drafted']}, and that is what the model drafts, three times. In {live['times overruled']} conversations of these three days our check sent a right draft back.",
                    f"正确的是{'卖' if case['side'] == 'sell' else '买'} {case['drafted']} 股，模型写的就是这个，写了三次。三天里，有 {live['times overruled']} 段对话，我们的检查把写对的草稿退了回去。",
                ),
                _chat(case["line"]["messages"], 700),
            )
        )
    sections.append(
        (
            ("Four versions, two exams, 1,200 new customers", "四个版本，两套考题，1,200 位新客户"),
            (
                "The share that was right at once. Half of the new customers ask in words that are in no log. By this table version 3 is ready.",
                "第一次就办对的比例。新客户里有一半，说法是哪份日志里都没有的。只看这张表，第 3 版可以上线了。",
            ),
            table([bi("version", "版本"), bi("the old exam", "旧考卷"), bi("the new exam", "新考卷"), bi("new customers", "新客户")], board),
        )
    )
    asked_it = lambda b: [step for step in b["path"] if step[0] == "rebalance"]  # noqa: E731
    drafted = lambda b: next((f"{a['side']} {a['qty']}" for tool, a, _ in b["path"] if tool == "draft_order"), None)  # noqa: E731
    rows: list[tuple[str, list[Any]]] = []
    for b in sorted(live["broken"], key=lambda b: (not asked_it(b), b["kind"], b["wrote"].lower())):
        tries = asked_it(b)
        calls = join(*(join(Html(f"<code>{t[1]['symbol']}, {t[1]['percent']:g}%</code> → {t[2]}"), Html("<br>") if t is not tries[-1] else "") for t in tries)) if tries else ""
        sure = f"{b['sure']:.0%}" if drafted(b) and b["sure"] is not None else ""
        rows.append(
            ("bad" if (drafted(b) or "").startswith("buy") else "", [b["wrote"], calls, drafted(b) or bi("nothing", "什么都没写"), sure, b["right"] or bi("an answer, no order", "回答就行，不用下单")])
        )
    sections.append(
        (
            (f"The {len(live['broken'])} requests that version 2 had got right and version 3 does not", f"第 2 版做对、第 3 版做错的 {len(live['broken'])} 个请求"),
            (
                "All of them, out of 1,200. The second column is what the model asked the new tool: this stock, this percent of the whole account. Nobody had asked for that. A red line: the customer wanted to sell, and the draft buys.",
                "1,200 位客户里的，全在这儿。第二列是模型拿去问新工具的：这只股票，占总资产的百分之几。客户根本没这么说。标红的几行：客户要卖，草稿却是买。",
            ),
            table(
                [
                    bi("the customer wrote", "客户写的"),
                    bi("asked the new tool", "问了新工具"),
                    bi("first draft", "第一张草稿"),
                    bi("the model is this sure", "模型的把握"),
                    bi("right would be", "正确的是"),
                ],
                rows,
            ),
        )
    )
    for name, en, zh in (("3", "version 3", "第 3 版"), ("3 trained", "the trained copy", "训练过的那份")):
        wrong = live["wrong drafts"][name]
        lowest = lambda w: min(sure for _, sure in w["steps"])  # noqa: E731
        sections.append(
            (
                (f"1,200 other customers: the {len(wrong)} wrong drafts of {en}", f"另外 1,200 位客户：{zh}写错的 {len(wrong)} 张草稿"),
                (
                    "Each row shows a wrong draft and the score for each tool call. The lowest score is in bold. A dot marks a score below 60%. For these examples the rules also returned “cannot tell”, so the drafts would go to a reviewer.",
                    "每行是一张错草稿和每次调用工具的分数，最低分加粗。带点的行至少有一步低于 60%。这批例子里，规则对这些草稿也说“说不准”，所以会送给员工复核。",
                ),
                table(
                    [bi("the customer wrote", "客户写的"), bi("step by step", "一步一步"), bi("the draft", "草稿"), bi("right would be", "正确的是")],
                    [
                        (
                            "look" if lowest(w) < 0.6 else "",
                            [
                                w["wrote"],
                                Html("<br>".join(f"<b>{tool} {sure:.0%}</b>" if sure == lowest(w) else f"{tool} {sure:.0%}" for tool, sure in w["steps"])),
                                w["draft"],
                                w["right"] or bi("a question, or an answer without an order", "反问一句，或者只回答、不下单"),
                            ],
                        )
                        for w in sorted(wrong, key=lowest)
                    ],
                ),
            )
        )
    return (
        ("Follow two weeks of visits. When did the review queue grow, and what did customers start asking for?", "按天看两周的来访记录。复核队列是哪天变长的？客户从那天起开始提什么新要求？"),
        sections,
    )
