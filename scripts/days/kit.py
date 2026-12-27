"""The parts a day is made of, and the notebook built from them, in English and in Chinese, run and saved with its results.

Each day is one file in content/. Its cells hold both languages:

- `md(en, zh)` is a text cell; `code(source)` a code cell shared by both, in which `«English|中文»` picks one;
- `*exercise(...)` is a small task: what to do, a function to fill in with a check, and a solution to unfold;
- `{{bm25}}` or `{{bm25|keyword search}}` links a word to the glossary, `{{!key}}` shows {{key}};
- `{{#be_the_judge}}` becomes “day 12”, `{{^be_the_judge}}` “Day 12”: days are named, never numbered, so they can be moved.

Both languages come from one source, so the code and the figures cannot drift apart.
"""

from __future__ import annotations

import html
import io
import json
import re
import shutil
import tempfile
import tokenize
import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import nbformat
from nbclient import NotebookClient

from facts import fill
from glossary import GROUPS, TERMS
from python_notes import NOTES, Note

Pair = tuple[str, str]

ROOT = Path(__file__).resolve().parents[2]
DAYS = ROOT / "days"
REPO = "ai-agent-engineer-tutorial"
SITE = f"https://xinglin-li.github.io/{REPO}"
LANGS = ("en", "zh")
LOCAL_PATH = re.compile(r"[A-Za-z]:\\\\?(?:Users|AI Agent)|/(?:home|Users)/\w+|AppData")

WEEKS: list[tuple[Pair, Pair, list[str]]] = [
    (
        ("The product works", "产品跑起来"),
        ("Follow a buy request from the chat to the broker. Then write the loop that lets the assistant use tools.", "从客户说要买股票开始，跟到券商成交。再自己写一个循环，让助手学会调用工具。"),
        ["one_conversation", "write_the_loop_yourself", "a_real_model", "another_teams_tools", "a_day_of_customers"],
    ),
    (
        ("Finding the facts", "找对资料"),
        (
            "Trace an answer back to a financial report. Check which page the model saw and what it remembered about the customer.",
            "顺着回答查回财报原文，看看模型读到了哪一页，又把客户的哪些话存进了记忆。",
        ),
        ["is_the_answer_in_there", "finding_the_right_page", "did_it_make_that_up", "ways_to_search", "a_memory_nobody_asked_for"],
    ),
    (
        ("Is it any good?", "它到底行不行"),
        ("Find out why a higher score might mean the grading changed. Compare versions and measure what they cost.", "分数涨了，是助手进步了，还是评分标准变了？动手比较新旧版本，再算算成本。"),
        ["read_the_failures_first", "be_the_judge", "the_score_went_up", "is_the_new_version_better", "a_smaller_cheaper_model"],
    ),
    (
        ("Keeping it alive", "线上别出事"),
        (
            "Investigate a duplicate purchase and a spike in support calls. Test a backup service and decide when to use a team of agents.",
            "查一笔重复成交，找出转人工率突然上升的原因。试试备用服务，再决定什么时候值得用多个 agent。",
        ),
        ["instructions_in_a_filing", "the_process_dies", "more_customers_want_a_person", "a_bad_day_at_the_provider", "one_agent_or_several"],
    ),
    (
        ("The wheel", "飞轮"),
        (
            "Turn a customer complaint into an exam question. Try three fixes, roll out a new version and check what happens on the next two weeks of traffic.",
            "把一通投诉变成一道考题，比较三种修法。新版分批上线后，再用两周的来访记录检查效果。",
        ),
        ["sixty_out_of_five_thousand", "what_would_have_been_right", "repair_the_code_or_train", "who_still_has_to_look", "two_weeks_live"],
    ),
]
ORDER = [slug for _, _, slugs in WEEKS for slug in slugs]

COLLEAGUES: dict[str, Pair] = {
    "mei": ("Mei · team lead", "Mei · 组长"),
    "tom": ("Tom · customer support", "Tom · 客服主管"),
    "priya": ("Priya · compliance", "Priya · 合规"),
    "jonas": ("Jonas · servers", "Jonas · 运维"),
    "sofia": ("Sofia · product", "Sofia · 产品经理"),
    "leo": ("Leo · engineer", "Leo · 工程师"),
    "alarm": ("Alarm", "报警系统"),
}


def number(slug: str) -> int:
    return ORDER.index(slug) + 1


def folder_name(slug: str) -> str:
    return f"{number(slug):02}_{slug}"


def file_name(slug: str, lang: str) -> str:
    return f"day{number(slug):02}{'' if lang == 'en' else '.zh-CN'}.ipynb"


@dataclass(frozen=True)
class Choice:
    """One of the things the reader could do, and what would follow from it."""

    label: Pair
    then: Pair
    ours: bool = False  # what we did


@dataclass(frozen=True)
class Decision:
    key: str  # the browser keeps the reader's choice under this name
    question: Pair
    choices: tuple[Choice, ...]


@dataclass(frozen=True)
class Cell:
    kind: str  # "markdown" or "code"
    text: Pair
    check: str = ""  # only in the cell of an exercise: the lines that check the answer ...
    solution: str = ""  # ... and code that passes the check
    decision: Decision | None = None  # a text cell in which the reader has to choose


@dataclass(frozen=True)
class Message:
    sender: str  # a key of COLLEAGUES
    time: str
    text: Pair


@dataclass(frozen=True)
class Review:
    """A pull request of a colleague. The reader decides whether it goes in. Most of them must not; a few should, although they look odd."""

    title: Pair
    says: Pair  # what the author writes about it
    diff: str  # every line begins with a space, + or -; «English|中文» in comments
    answer: Pair  # the comment one would write
    approve: bool = False
    author: str = "leo"


@dataclass(frozen=True)
class Card:
    """One thing to know by heart: a question and a short answer."""

    question: Pair
    answer: Pair


@dataclass(frozen=True)
class Day:
    slug: str
    title: Pair
    goal: Pair  # one sentence: what you will do and find out
    topics: str  # what somebody would search for, the same in both languages
    asked: Pair  # the question of an interviewer that the words for the stand-up answer
    minutes: int
    real: Pair  # what is real today and what is invented
    words: list[str]  # glossary keys explained at the top
    cells: list[Cell]
    source: Pair  # where the data came from and how to make it again
    review: Review
    inbox: list[Message] = field(default_factory=list)
    cards: list[Card] = field(default_factory=list)
    notebooks: list[str] = field(default_factory=list)  # GPU notebooks that produced the data
    python: list[str] = field(default_factory=list)  # notes the reader needs although no code cell shows the pattern, but a printed file does
    recorded: bool = False  # the results were recorded on another machine and are kept in recorded/<slug>.json
    needs: Pair = ("a laptop; no GPU, no account", "一台电脑；不用显卡，不用注册账号")

    @property
    def number(self) -> int:
        return number(self.slug)

    @property
    def folder(self) -> Path:
        return DAYS / folder_name(self.slug)

    @property
    def week(self) -> int:
        return next(i for i, (_, _, slugs) in enumerate(WEEKS, 1) if self.slug in slugs)


def md(en: str, zh: str) -> Cell:
    return Cell("markdown", (en.strip("\n"), zh.strip("\n")))


def decide(key: str, en: str, zh: str, *choices: Choice) -> Cell:
    """The reader chooses before reading on. In a notebook every choice is folded; on the web page it is a button."""
    decision = Decision(key, (en.strip(), zh.strip()), choices)
    heads = ("**Your decision.**", "**你来定。**")
    asks = ("Open the one that you would choose.", "你会选哪个，就点开哪个。")
    texts = [
        f"<!-- decide:{key} -->\n{heads[i]} {decision.question[i]} {asks[i]}\n\n"
        + "\n\n".join(f"<details><summary>{letter} · {c.label[i]}</summary>\n\n{c.then[i].strip()}\n\n</details>" for letter, c in zip("ABCDEF", choices, strict=False))
        for i in range(2)
    ]
    return Cell("markdown", (texts[0], texts[1]), decision=decision)


def pick(source: str, lang: str) -> str:
    """The code in one language: `«English|中文»` becomes one of the two, a named day becomes its number."""
    i = LANGS.index(lang)
    return refs(re.sub(r"«(.*?)\|(.*?)»", lambda m: m[i + 1], source.strip("\n")), lang, None)


def width(text: str) -> int:
    return sum(1 + (ord(c) > 0x2E7F) for c in text)  # a Chinese character is as wide as two letters


def roomy(source: str, most: int = 112) -> str:
    """A comment that does not fit behind its line moves to a line of its own, above it."""
    try:
        comments = {t.start[0]: t.start[1] for t in tokenize.generate_tokens(io.StringIO(source).readline) if t.type == tokenize.COMMENT}
    except (tokenize.TokenError, SyntaxError):  # notebook commands such as %cd
        return source
    out = []
    for n, line in enumerate(source.splitlines(), 1):
        at = comments.get(n)
        if at and line[:at].strip() and width(line) > most:
            indent = re.match(r" *", line)
            out += [(indent[0] if indent else "") + line[at:], line[:at].rstrip()]
        else:
            out.append(line)
    return "\n".join(out)


def code(source: str) -> Cell:
    return Cell("code", (roomy(pick(source, "en")), roomy(pick(source, "zh"))))


def exercise(task: Pair, start: str, check: str, solution: str) -> list[Cell]:
    """Three cells: the task, an empty function followed by its check, and a solution that can be unfolded."""
    head = ("## Write it yourself\n\n", "## 自己写一段\n\n")
    runnable = code(start.strip("\n") + "\n\n\n" + check.strip("\n"))
    shown = code(solution)
    fold = [f"<details><summary>{title}</summary>\n\n```python\n{text}\n```\n\n</details>" for title, text in zip(("One solution", "一种写法"), shown.text, strict=True)]
    return [md(head[0] + task[0].strip("\n"), head[1] + task[1].strip("\n")), Cell("code", runnable.text, check=check, solution=solution), Cell("markdown", (fold[0], fold[1]))]


# ---- Bold text -------------------------------------------------------------------------------------------------------

# GitHub follows the rules of CommonMark: stars next to a punctuation mark only count when there is a space or another mark on their
# other side. Chinese is written without spaces, so `**好。**接着` shows its stars. A space after (or before) the stars repairs it.
_CODE = re.compile(r"```.*?```|`[^`\n]*`", re.S)
_BOLD = re.compile(r"(?<![*\\])(\*{1,2})(?![\s*])([^\n]*?)(?<![\s*\\])\1(?!\*)")
# A line break inside a Chinese sentence is shown as a gap.
_GAP = re.compile(r"(?<=[一-鿿，。；：！？、）”》])\n(?:> )?(?=[一-鿿（“《])")


def _without_code(text: str) -> str:
    """The same text at the same length, with an x for every character of code."""
    return _CODE.sub(lambda m: "`" + re.sub(r"[^\n]", "x", m[0][1:-1]) + "`", text)


def _alone(inner: str, outer: str) -> bool:
    """A punctuation mark inside the stars and a letter outside: the stars would be shown."""
    return unicodedata.category(inner)[0] in "PS" and outer != "" and not outer.isspace() and unicodedata.category(outer)[0] not in "PS"


def _stars(text: str) -> Iterator[tuple[re.Match[str], bool, bool]]:
    hidden = _without_code(text)
    for m in _BOLD.finditer(hidden):
        opens, closes = _alone(m[2][0], hidden[max(0, m.start() - 1) : m.start()]), _alone(m[2][-1], hidden[m.end() : m.end() + 1])
        if opens or closes:
            yield m, opens, closes


def unmarked(text: str) -> list[re.Match[str]]:
    """Places where GitHub would show the stars instead of bold or slanted text."""
    return [m for m, _, _ in _stars(text)]


def mark(text: str) -> str:
    """The same text with a space where GitHub needs one, and Chinese sentences on one line."""
    whole, at = "", 0
    for m in _GAP.finditer(_without_code(text)):
        whole, at = whole + text[at : m.start()], m.end()
    text = whole + text[at:]
    out, at = "", 0
    for m, opens, closes in _stars(text):
        out += text[at : m.start()] + " " * opens + text[m.start() : m.end()] + " " * closes
        at = m.end()
    return out + text[at:]


# ---- Links -----------------------------------------------------------------------------------------------------------


def refs(text: str, lang: str, base: str | None) -> str:
    """{{#slug}} and {{^slug}}: the day's number, as a link when `base` says where the days folder is. {{=name}}: a number of facts.py."""

    def one(m: re.Match[str]) -> str:
        slug = m[2]
        name = f"第 {number(slug)} 天" if lang == "zh" else f"{'Day' if m[1] == '^' else 'day'} {number(slug)}"
        return name if base is None else f"[{name}]({base}{folder_name(slug)}/{file_name(slug, lang)})"

    return re.sub(r"\{\{([#^])(\w+)\}\}", one, fill(text))


def link_terms(text: str, lang: str, glossary: str = "../../docs/", days: str = "../") -> str:
    """Glossary words and named days become links."""
    page = glossary + ("glossary.md" if lang == "en" else "glossary.zh-CN.md")

    def one(m: re.Match[str]) -> str:
        term = TERMS[m[1]]
        return f"[{m[2] or (term.en if lang == 'en' else term.zh)}]({page}#{term.key})"

    linked = re.sub(r"\{\{([\w-]+)(?:\|([^}]*))?\}\}", one, refs(text, lang, days))
    return re.sub(r"\{\{!([^}]*)\}\}", r"{{\1}}", linked)  # {{!key}} is shown as {{key}}


# ---- Python that is new today ----------------------------------------------------------------------------------------


def new_patterns(day: Day, all_days: list[Day]) -> list[Note]:
    """The Python patterns in today's code that no earlier day has used."""

    def used(d: Day) -> set[str]:
        source = "\n".join(c.text[0] + "\n" + c.solution for c in d.cells if c.kind == "code")
        return {n.key for n in NOTES.values() if n.key in d.python or re.search(n.looks_like, source, flags=re.M)}

    earlier: set[str] = set()
    for d in all_days:
        if d.number < day.number:
            earlier |= used(d)
    return [NOTES[k] for k in NOTES if k in used(day) - earlier]


def _example(note: Note) -> str:
    lines = [html.escape(x, quote=False).replace(" ", "&nbsp;").replace("|", "&#124;") for x in note.example.splitlines()]
    return "<code>" + "<br>".join(lines) + "</code>"


def python_rows(notes: list[Note], lang: str) -> list[str]:
    i = LANGS.index(lang)
    return [f"| **{(n.name_en, n.name_zh)[i]}** | {(n.means_en, n.means_zh)[i]} | {_example(n)} | `{n.result}` |" for n in notes]


def python_table(notes: list[Note], lang: str) -> str:
    i = LANGS.index(lang)
    names = (", ".join(n.name_en for n in notes), "、".join(n.name_zh for n in notes))[i]
    stop = "" if names.endswith(("?", "？")) else (".", "。")[i]
    if len(notes) > 9:  # a long list would only frighten a beginner
        new = (f"{len(notes)} ways of writing things are new today. You need not learn them first.", f"今天有 {len(notes)} 种新写法，不用先学。")[i]
    else:
        new = (f"New today: {names}{stop}", f"今天新出现的：{names}{stop}")[i]
    title = (f"## Python you will meet\n\n{new}", f"## 会用到的 Python 写法\n\n{new}")[i]
    summary = ("Open this when you get stuck: what each one does, with an example", "看不懂的时候点开：每一种做什么，配一个例子")[i]
    head = ("| | What it does | Example | Gives |", "| | 做什么 | 例子 | 得到 |")[i]
    more = ("Everything explained on earlier days: [Python notes](../../docs/python.md).", "前几天讲过的写法：[Python 小抄](../../docs/python.zh-CN.md)。")[i]
    table = "\n".join([head, "|---|---|---|---|", *python_rows(notes, lang)])
    return f"{title}\n\n<details><summary>{summary}</summary>\n\n{table}\n\n</details>\n\n{more}"


# ---- A notebook ------------------------------------------------------------------------------------------------------

SETUP = f"""
# «Only for Google Colab: this fetches the project (about a minute). A red line about pandas may appear; it does no harm.|只给 Google Colab 用：把项目下载过来（大约一分钟）。可能会冒出一行关于 pandas 的红字，不影响。»
# «On your own computer the cell does nothing.|在自己电脑上，这一格什么也不做。»
import sys

if "google.colab" in sys.modules:
    !git clone -q https://github.com/xinglin-li/{REPO}
    %cd {REPO}/days/FOLDER
    %pip install -q "../..[days]"
"""


def site(page: str, lang: str) -> str:
    """The address of a web page. GitHub would show the file itself as source code."""
    return f"{SITE}/days/{page}" + ("" if lang == "en" else "?lang=zh")


def inbox(day: Day, lang: str) -> str:
    i = LANGS.index(lang)
    out = [("## Your inbox this morning", "## 早上收到的消息")[i]]
    out += [f"> **{COLLEAGUES[m.sender][i]}** &nbsp; {m.time}\n>\n> " + m.text[i].strip().replace("\n", "\n> ") for m in day.inbox]
    return "\n\n".join(out)


def cards(day: Day, lang: str) -> str:
    i = LANGS.index(lang)
    head = (
        f"## Know by heart\n\nCover the answer, say it aloud, then open it. [All cards of all days]({site('cards.html', 'en')}), to turn over one by one.",
        f"## 必背\n\n先别点开，自己说一遍，再看答案。[全部卡片都在这里]({site('cards.html', 'zh')})，可以一张张翻。",
    )[i]
    return "\n\n".join([head, *[f"<details><summary><b>{c.question[i]}</b></summary>\n\n{c.answer[i].strip()}\n\n</details>" for c in day.cards]])


def words_table(keys: list[str], lang: str) -> str:
    i = LANGS.index(lang)
    page = ("../../docs/glossary.md", "../../docs/glossary.zh-CN.md")[i]
    head = ("## Words you will meet\n\n| Word | What it means | In this project |", "## 先认识这几个词\n\n| 词 | 意思 | 在这个项目里 |")[i]
    rows = [f"| [{(t.en, t.zh)[i]}]({page}#{k}) | {(t.means_en, t.means_zh)[i]} | {(t.example_en, t.example_zh)[i]} |" for k in keys for t in [TERMS[k]]]
    return "\n".join([head, "|---|---|---|", *rows])


def _top(day: Day, lang: str) -> str:
    i, other = LANGS.index(lang), ("zh", "en")[LANGS.index(lang)]
    badge = f"[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/xinglin-li/{REPO}/blob/main/days/{folder_name(day.slug)}/{file_name(day.slug, lang)})"
    week, here = WEEKS[day.week - 1][0][i], folder_name(day.slug)
    page, data = site(f"{here}/index.html", lang), site(f"{here}/data.html", lang)
    if lang == "en":
        links = f"[中文版]({file_name(day.slug, other)}) · [as a web page]({page}) · [the data up close]({data}) · [glossary](../../docs/glossary.md) &nbsp; {badge}"
        facts = f"| Week {day.week} | Time | You need | Real or invented? |\n|---|---|---|---|\n| {week} | about {day.minutes} minutes | {day.needs[0]} | {day.real[0]} |"
        return f"# Day {day.number} · {day.title[0]}\n\n{links}\n\n**{day.goal[0]}**\n\n{facts}"
    links = f"[English]({file_name(day.slug, other)}) · [网页版]({page}) · [用网页看数据]({data}) · [名词表](../../docs/glossary.zh-CN.md) &nbsp; {badge}"
    facts = f"| 第 {day.week} 周 | 时间 | 需要什么 | 哪些是真的 |\n|---|---|---|---|\n| {week} | 约 {day.minutes} 分钟 | {day.needs[1]} | {day.real[1]} |"
    return f"# 第 {day.number} 天 · {day.title[1]}\n\n{links}\n\n**{day.goal[1]}**\n\n{facts}"


FAREWELL = (
    f"""## The month is over

On the first day you followed one sentence through a system. In the last week you followed one mistake all the way round: out of the log, into an exam, through three repairs, and into a release that customers tried out for two weeks. In between you found out why somebody bought twice, why a score rose when nothing had improved, and why four researchers all came back with the wrong company. And each time you looked at the data first.

What now?

1. **Tell the stories.** [One interview question for each day](../../docs/stories.md). Aloud, in your own words, with the numbers.
2. **Go through [the cards](../../docs/must-know.md)** again in a week, and again in a month.
3. **Turn the wheel once with data of your own.** Take any agent that you use or have built, and fifty of its conversations. Read them as on {{{{#sixty_out_of_five_thousand}}}}, count *what went wrong first*, make an exam of twenty questions from them, and repair one thing. [The fifteen decisions]({site("decisions.html", "en")}) say what to ask on the way.
4. **Look behind it.** The [26 experiments](../../notebooks/README.md) are the long version of this month. With a graphics card and a free evening you can repeat one of them, and then change something.

If anything was unclear or wrong, [tell us](../../CONTRIBUTING.md). Both count as bugs here. And if the month was worth your time, a star on GitHub helps the next person to find it.""",
    f"""## 一个月过完了

第一天，你跟着一句话走完了一个系统。最后这一周，你跟着一个错误转完了整整一圈：从日志里找到它，把它变成考题，试了三种修法，再交到客户手里，盯了两个星期。中间你还查清楚了：客户为什么买了两次，分数为什么涨了却什么都没变好，四个研究员为什么带回来的都是同一家不相干的公司。每一次，你都是先看数据。

接下来呢？

1. **把故事讲出来。** [每天一个面试问题](../../docs/stories.zh-CN.md)。出声讲，用自己的话，带上数字。
2. **[必背卡片](../../docs/must-know.zh-CN.md)**一个星期后再过一遍，一个月后再来一遍。
3. **拿你自己的数据，也转一圈。** 随便找一个你在用的、或者自己写的 agent，拿它的五十段对话，照{{{{#sixty_out_of_five_thousand}}}}的办法读一遍，数一数**第一处错在哪**，从里面出二十道考题，再修好一样。路上该问什么，[十五个决定]({site("decisions.html", "zh")})那一页都写着。
4. **看看背后。** [26 个大实验](../../notebooks/README.zh-CN.md)是这个月的完整版。有显卡、有一个空闲的晚上，就挑一个重做一遍，再改一处试试。

哪里没讲清楚、哪里错了，请[告诉我们](../../CONTRIBUTING.md)，两种在这里都算 bug。要是这一个月没有白花，在 GitHub 上点个 star，下一个人就更容易找到它。""",
)


def _bottom(day: Day, before: Day | None, after: Day | None, lang: str) -> str:
    i = LANGS.index(lang)
    parts = [("## Where today's data came from", "## 今天的数据是怎么来的")[i], day.source[i]]
    if day.notebooks:
        names = (", ", "、")[i].join(f"[{n}](../../notebooks/{n}.ipynb)" for n in day.notebooks)
        many = len(day.notebooks) > 1
        parts.append(f"Made with: {names}. {'They need' if many else 'It needs'} a GPU." if lang == "en" else f"做出这些数据的 notebook：{names}。要用显卡。")
    if day.slug == ORDER[-1]:
        parts.append(link_terms(FAREWELL[i], lang))
    way = []
    if before:
        way.append(f"← [{('Day', '第')[i]} {before.number}{('', ' 天')[i]} · {before.title[i]}](../{before.folder.name}/{file_name(before.slug, lang)})")
    if after:
        way.append(f"[{('Day', '第')[i]} {after.number}{('', ' 天')[i]} · {after.title[i]}](../{after.folder.name}/{file_name(after.slug, lang)}) →")
    return "\n\n".join([*parts, " &nbsp;|&nbsp; ".join(way)])


def pull_request(day: Day, lang: str) -> str:
    """The colleague's change, the question, and the comment to write, folded away."""
    i, r = LANGS.index(lang), day.review
    head = ("## A pull request to review", "## 同事的一个 PR，请你审")[i]
    what = (
        "A colleague wants to merge a code change into the product. That proposal is a **pull request** (PR). You're the reviewer. Lines starting with `-` would be removed and lines starting with `+` would be added. Every day you'll decide whether to approve a change or ask for a revision. Some changes are fine as written. When our reply gives test results, we tried the change.",
        "同事想把一处代码改动合并到产品里，于是发来一份合并请求，叫 **PR**（pull request）。你负责审查。行首的 `-` 表示要删除，`+` 表示要新增。每天都有一份 PR 等你判断，能直接批准，还是要请同事先改一改？我们在点评中引用的测试结果，都来自实际尝试。",
    )[i]
    wants = ("would like to merge", "想合并")[i]
    ask = ("Approve it, or ask for changes? Decide before you open the answer.", "批准，还是要求修改？先自己决定，再打开答案。")[i]
    summary = ("What I would write", "我会这样回")[i]
    parts = [head, *([what] if day.number == 1 else [])]
    parts.append(f"> **{COLLEAGUES[r.author][i]}** {wants}{(': ', '：')[i]}**{r.title[i]}**\n>\n> {r.says[i]}")
    parts += [f"```diff\n{pick(r.diff, lang)}\n```", ask]
    verdict = (("**Ask for changes.**", "**要求修改。**"), ("**Approve.**", "**批准。**"))[r.approve][i]
    parts.append(f"<details><summary>{summary}</summary>\n\n{verdict} {r.answer[i].strip()}\n\n</details>")
    return "\n\n".join(parts)


def _is_stand_up(cell: Cell) -> bool:
    return cell.kind == "markdown" and cell.text[0].lstrip().startswith("## What you say in tomorrow's stand-up")


def _asked(day: Day, lang: str) -> str:
    """The line under the words for the stand-up: the question of an interviewer that they answer."""
    if lang == "en":
        return f"In an interview, these words answer: **“{day.asked[0]}”** ([all questions](../../docs/stories.md))"
    return f"面试里问到**“{day.asked[1]}”**，讲的就是这一段。（[全部问题](../../docs/stories.zh-CN.md)）"


def story(day: Day, lang: str) -> str:
    """The words for the stand-up: the quoted lines of that cell, without the marks at the side."""
    said = next(c for c in day.cells if _is_stand_up(c)).text[LANGS.index(lang)]
    return "\n".join(line.removeprefix(">").strip() for line in said.splitlines() if line.startswith(">")).strip()


def notebook(day: Day, lang: str, all_days: list[Day]) -> nbformat.NotebookNode:
    i = LANGS.index(lang)
    at = all_days.index(day)
    before, after = all_days[at - 1] if at else None, all_days[at + 1] if at + 1 < len(all_days) else None
    text, new_code = (lambda s: nbformat.v4.new_markdown_cell(mark(link_terms(s, lang)))), nbformat.v4.new_code_cell
    cells: list[Any] = [text(_top(day, lang))]
    if day.inbox:
        cells.append(text(inbox(day, lang)))
    cells.append(text(words_table(day.words, lang)))
    if notes := new_patterns(day, all_days):
        cells.append(text(python_table(notes, lang)))
    setup_done = False
    for c in day.cells:
        if c.kind == "code" and not setup_done:
            cells.append(new_code(pick(SETUP, lang).replace("FOLDER", folder_name(day.slug)), metadata={"tags": ["setup"]}))
            setup_done = True
        if _is_stand_up(c):
            cells += [text(pull_request(day, lang)), text(c.text[i] + "\n\n" + _asked(day, lang))]
        else:
            cells.append(text(c.text[i]) if c.kind == "markdown" else new_code(c.text[i]))
    if day.cards:
        cells.append(text(cards(day, lang)))
    cells.append(text(_bottom(day, before, after, lang)))
    nb = nbformat.v4.new_notebook(cells=cells)
    nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
    nb.metadata["language_info"] = {"name": "python"}
    for n, cell in enumerate(nb.cells):
        cell["id"] = f"c{n:02}"
    return nb


def run(nb: nbformat.NotebookNode, folder: Path) -> None:
    """Runs every code cell in a copy of the day's folder beside it, so that two languages at once do not write into one file."""
    with tempfile.TemporaryDirectory(dir=folder.parent, prefix=".run-", ignore_cleanup_errors=True) as own:
        for path in folder.iterdir():
            if path.is_file() and path.suffix not in (".ipynb", ".html"):
                shutil.copy(path, own)
        for attempt in range(3):
            try:
                NotebookClient(nb, timeout=180, kernel_name="python3", coalesce_streams=True, resources={"metadata": {"path": own}}).execute()
                break
            except RuntimeError as error:  # several kernels starting at once now and then pick the same port
                if "Kernel died before replying" not in str(error) or attempt == 2:
                    raise
    for cell in nb.cells:
        cell.metadata.pop("execution", None)
    nb.metadata["language_info"] = {"name": "python"}


def play_back(nb: nbformat.NotebookNode, day: Day, lang: str) -> None:
    """Puts results in place that were recorded on another machine. Fails when the code has changed since."""
    saved = json.loads((Path(__file__).parent / "recorded" / f"{day.slug}.{lang}.json").read_text(encoding="utf-8"))
    codes = [c for c in nb.cells if c.cell_type == "code" and "setup" not in c.metadata.get("tags", [])]
    if [c.source for c in codes] != [s["source"] for s in saved]:
        raise ValueError(f"{day.slug} ({lang}): the code is not the code that was recorded; run it again on a machine with the model")
    for n, (cell, s) in enumerate(zip(codes, saved, strict=True), 1):
        cell["outputs"], cell["execution_count"] = [nbformat.from_dict(o) for o in s["outputs"]], n


def save(nb: nbformat.NotebookNode, path: Path) -> None:
    text = nbformat.writes(nb, indent=1) + "\n"
    found = LOCAL_PATH.search(text)
    if found:
        raise ValueError(f"{path.name}: a local path is in the notebook: ...{text[max(0, found.start() - 80) : found.end() + 80]}")
    path.write_bytes(text.encode("utf-8"))


# ---- Pages in docs/ --------------------------------------------------------------------------------------------------


def glossary_markdown(lang: str) -> str:
    """docs/glossary.md and docs/glossary.zh-CN.md: every term with an anchor, so that notebooks can link to it."""
    i = LANGS.index(lang)
    out = [
        ("# Glossary", "# 名词表")[i],
        ("English · [中文](glossary.zh-CN.md)", "[English](glossary.md) · 中文")[i],
        (
            f"Every technical word used in the tutorial: {len(TERMS)} terms in plain language, each with an example from this project. [As a page you can search]({site('glossary.html', 'en')}).",
            f"教程里用到的每个技术词，一共 {len(TERMS)} 个，用大白话解释，各配一个这个项目里的例子。[能搜索的网页版]({site('glossary.html', 'zh')})。",
        )[i],
        " · ".join(f"[{name[i]}](#{key})" for key, name in GROUPS.items()),
    ]
    for key, name in GROUPS.items():
        out.append(f'<a id="{key}"></a>\n\n## {name[i]}')
        head = ("| Word | What it means | In this project |", "| 词 | 意思 | 在这个项目里 |")[i]
        rows = [f'| <a id="{t.key}"></a>**{(t.en, t.zh)[i]}** | {(t.means_en, t.means_zh)[i]} | {(t.example_en, t.example_zh)[i]} |' for t in TERMS.values() if t.group == key]
        out.append("\n".join([head, "|---|---|---|", *rows]))
    return mark(refs("\n\n".join(out), lang, "../days/")) + "\n"


def python_markdown(lang: str) -> str:
    """docs/python.md and docs/python.zh-CN.md: all patterns."""
    i = LANGS.index(lang)
    title = ("# Python notes\n\nEnglish · [中文](python.zh-CN.md)\n\n", "# Python 小抄\n\n[English](python.md) · 中文\n\n")[i]
    intro = (
        "What the tutorial uses beyond loops, functions, lists and dictionaries, each with a small example. Every day lists the patterns that are new in it.",
        "教程里除了循环、函数、列表、字典以外，还用到这些写法，每个配一个小例子。每一天的开头会列出当天新出现的几个。",
    )[i]
    head = ("| | What it does | Example | Gives |", "| | 做什么 | 例子 | 得到 |")[i]
    return mark(f"{title}{intro}\n\n" + "\n".join([head, "|---|---|---|---|", *python_rows(list(NOTES.values()), lang)])) + "\n"


STORIES = (
    (
        "Interviewers seldom ask for a definition. They want to hear what you did when something broke. Here is one question for each day, and what you said in the stand-up as the answer. "
        "Tell it aloud in your own words before you open it.",
        "Say where a story comes from: “In a simulation I worked through, …”. It is a good story because you know every number in it, not because it happened to real customers.",
    ),
    (
        "面试官很少考定义，他们想听的是：东西坏了的时候，你做了什么。这里每天一个问题，答案就是你在站会上说的那段话。先用自己的话讲一遍，再打开看。",
        "讲的时候说清楚它从哪来：“在我做过的一个模拟项目里……”。它好讲，是因为里面每个数你都清楚，不是因为真有客户碰上过。",
    ),
)


def stories_markdown(all_days: list[Day], lang: str) -> str:
    """docs/stories.md and docs/stories.zh-CN.md: an interview question for each day, with an answer to unfold."""
    i = LANGS.index(lang)
    out = [
        (f"# {len(all_days)} interview questions, and a story for each", f"# {len(all_days)} 个面试问题，每个都有故事可讲")[i],
        ("English · [中文](stories.zh-CN.md)", "[English](stories.md) · 中文")[i],
        *STORIES[i],
    ]
    for week, (name, _, slugs) in enumerate(WEEKS, 1):
        out.append((f"## Week {week} · {name[0]}", f"## 第 {week} 周 · {name[1]}")[i])
        for d in all_days:
            if d.slug in slugs:
                label = (f"day {d.number}", f"第 {d.number} 天")[i]
                link = f"[{label}](../days/{folder_name(d.slug)}/{file_name(d.slug, lang)})"
                fold = ("One way to tell it", "可以这样讲")[i]
                out.append(f"### {d.asked[i]}\n\n{link} · {d.topics}\n\n<details><summary>{fold}</summary>\n\n{story(d, lang)}\n\n</details>")
    return mark(link_terms("\n\n".join(out), lang, "", "../days/")) + "\n"


def cards_markdown(all_days: list[Day], lang: str) -> str:
    """docs/must-know.md and docs/must-know.zh-CN.md: every card, week by week."""
    i = LANGS.index(lang)
    total = sum(len(d.cards) for d in all_days)
    out = [
        ("# Know by heart", "# 必背")[i],
        ("English · [中文](must-know.zh-CN.md)", "[English](must-know.md) · 中文")[i],
        (
            f"{total} things an AI agent engineer should be able to say without looking them up. Each belongs to the day on which you see it happen. [As flip cards]({site('cards.html', 'en')}).",
            f"AI agent 工程师张口就该说得出来的 {total} 件事。每一条都来自你亲眼见过它发生的那一天。[能翻面的卡片]({site('cards.html', 'zh')})。",
        )[i],
    ]
    for week, (name, _, slugs) in enumerate(WEEKS, 1):
        out.append((f"## Week {week} · {name[0]}", f"## 第 {week} 周 · {name[1]}")[i])
        for d in all_days:
            if d.slug in slugs and d.cards:
                label = (f"Day {d.number}", f"第 {d.number} 天")[i]
                out.append(f"### [{label}](../days/{folder_name(d.slug)}/{file_name(d.slug, lang)}) · {d.title[i]}")
                out.append("\n\n".join(f"**{c.question[i]}**\n\n{c.answer[i].strip()}" for c in d.cards))
    return mark(link_terms("\n\n".join(out), lang, "", "../days/")) + "\n"
