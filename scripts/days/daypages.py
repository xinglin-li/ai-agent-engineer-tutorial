"""The web version of the tutorial: each day as a page with its code and results, the start page, and the cards to learn by heart.

The pages are made from the finished notebooks, so they show exactly what the notebooks show. Progress is kept in the reader's own
browser (localStorage) and is sent nowhere.
"""

from __future__ import annotations

import html
import json
import re
from collections.abc import Callable, Sequence
from typing import Any

import mistune
import nbformat
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer

from kit import COLLEAGUES, DAYS, LANGS, REPO, ROOT, SITE, STORIES, WEEKS, Day, file_name, folder_name, link_terms, refs, story
from pagekit import ABOUT, bi, esc, shared, shell

SOURCE = f"https://github.com/xinglin-li/{REPO}/blob/main/"
DOTS = {"🟢": "good", "🔴": "bad", "🟡": "look", "🔵": "other"}

STYLE = """<style>
article{max-width:960px} article>p,article>ul,article>ol,article>details{max-width:800px} article h1{margin-bottom:4px} article p,article li{max-width:none} article h2{margin-top:52px} article table{width:auto;min-width:50%}
article li{margin:5px 0} article td,article th{overflow-wrap:break-word} blockquote{margin:14px 0;padding:12px 18px;border:1px solid var(--line);border-radius:4px 14px 14px 14px;max-width:640px} blockquote p:first-child{margin-top:0;color:var(--soft);font-size:14px}
blockquote p:last-child{margin-bottom:0} .cell{margin:18px 0} .code{position:relative} .code pre{background:#fafbfc;margin:0;font-size:13.5px;overflow-x:auto;white-space:pre}
.diff .gone{color:#b3372b} .diff .new{color:#1f7a46} .code button{position:absolute;top:7px;right:7px;font:12px system-ui;padding:3px 9px;border:1px solid var(--line);border-radius:5px;background:#fff;color:var(--soft);cursor:pointer;opacity:0} .code:hover button,.code button:focus{opacity:1}
.out{margin:8px 0 0 14px;padding-left:14px;border-left:2px solid #dbe2ea;overflow-x:auto} .out pre{border:0;padding:2px 0;margin:0} .out table{margin:4px 0} .out td{overflow-wrap:break-word} .out td:last-child{overflow-wrap:anywhere} .out td:empty{padding:8px 4px}
.k,.kn,.kc,.kd,.ow{color:#0b5cad}.s1,.s2,.sd,.sa,.si,.se,.sr{color:#8a4b12}.c1{color:#5f7a68}.mi,.mf,.mh{color:#7a4fb5}.nf,.nc,.fm{color:#1d2430;font-weight:600}.nb,.bp{color:#0f6b6b}.nd{color:#7a4fb5}
details{margin:10px 0;border:1px solid var(--line);border-radius:8px;padding:8px 16px} details[open]{padding-bottom:12px} details p{margin:6px 0}
.finish{margin:46px 0 0;padding:22px 0;border-top:1px solid var(--line);display:flex;gap:16px;align-items:center;flex-wrap:wrap} .finish button,.big{font:inherit;padding:10px 22px;border:1px solid var(--blue);border-radius:8px;background:#fff;color:var(--blue);cursor:pointer;text-decoration:none}
.finish button.yes{background:var(--blue);color:#fff}
</style>"""
COPY_ONLY = """<script>
document.querySelectorAll('.code button').forEach(b=>b.onclick=()=>{navigator.clipboard.writeText(b.nextElementSibling.innerText);b.textContent='✓';setTimeout(()=>b.textContent=b.dataset.t,1200)});
</script>"""
COPY = f"""{COPY_ONLY}<script>
const done=()=>{{try{{return JSON.parse(localStorage.getItem('done')||'{{}}')}}catch(e){{return {{}}}}}};const f=document.getElementById('finish');
const paint=()=>{{const y=!!done()[f.dataset.slug];f.classList.toggle('yes',y);f.querySelectorAll('span').forEach(s=>s.textContent=s.dataset[y?'yes':'no'])}};
f.onclick=()=>{{const d=done();d[f.dataset.slug]?delete d[f.dataset.slug]:d[f.dataset.slug]=1;try{{localStorage.setItem('done',JSON.stringify(d))}}catch(e){{}}paint()}};paint();
</script>"""


def _target(url: str) -> str:
    """Where a link of a notebook leads on the web pages. A page that stands beside them needs no network."""
    if url.startswith(f"{SITE}/days/"):
        return "../" + url.removeprefix(f"{SITE}/days/").partition("?")[0]
    if m := re.fullmatch(r"\.\./\.\./docs/glossary(?:\.zh-CN)?\.md(#[\w-]+)?", url):
        return "../glossary.html" + (m[1] or "")
    if re.fullmatch(r"\.\./\.\./docs/python(?:\.zh-CN)?\.md", url):
        return "../python.html"
    for file, page in (("docs/stories", "stories"), ("docs/must-know", "cards"), ("notebooks/README", "experiments")):
        if re.fullmatch(rf"\.\./\.\./{file}(?:\.zh-CN)?\.md", url):
            return f"../{page}.html"
    if m := re.fullmatch(r"(\.\./\w+/)day\d\d(?:\.zh-CN)?\.ipynb", url):
        return m[1] + "index.html"
    if re.fullmatch(r"day\d\d(?:\.zh-CN)?\.ipynb", url):
        return url
    if url.startswith("../../"):
        return SOURCE + url[6:]
    return url


class _Renderer(mistune.HTMLRenderer):
    def __init__(self, target: Callable[[str], str]) -> None:
        super().__init__(escape=False)
        self.target = target

    def link(self, text: str, url: str, title: str | None = None) -> str:
        target = self.target(url)
        if m := re.fullmatch(r"\.\./glossary\.html#([\w-]+)", target):
            return f'<span class="word" role="button" tabindex="0" data-w="{m[1]}">{text}</span>'
        return f'<a href="{html.escape(target)}">{text}</a>'

    def block_code(self, code: str, info: str | None = None) -> str:
        if info == "diff":
            kinds = {"-": "gone", "+": "new"}
            lines = [(kinds.get(line[:1], ""), html.escape(line, quote=False)) for line in code.rstrip("\n").split("\n")]
            return '<div class="code diff"><pre>' + "\n".join(f'<span class="{kind}">{line}</span>' if kind else line for kind, line in lines) + "</pre></div>"
        return _code(code) if info == "python" else f"<pre>{html.escape(code, quote=False)}</pre>"


def renderer(target: Callable[[str], str]) -> Callable[[str], str]:
    """Markdown to HTML, with `target` deciding where a link leads. A table that is wider than a phone scrolls on its own."""
    markdown = mistune.create_markdown(renderer=_Renderer(target), plugins=["table", "strikethrough"])
    return lambda text: str(markdown(text)).replace("<table>", '<div class="scroll"><table>').replace("</table>", "</table></div>")


_markdown = renderer(_target)
SYMBOLS = {"sum": "∑", "times": "×", "kappa": "κ", "%": "%"}  # the only ones the notebooks use


def _mathml(tex: str) -> str:
    """The little LaTeX that the notebooks use, as MathML: browsers show that by themselves, also without the internet."""
    out: list[str] = []
    at = 0

    def group(start: int) -> tuple[str, int]:
        """What stands between the bracket at `start` and its partner, and the position behind it. Without a bracket: one sign."""
        if tex[start] != "{":
            return tex[start], start + 1
        depth = 0
        for end in range(start, len(tex)):
            depth += (tex[end] == "{") - (tex[end] == "}")
            if depth == 0:
                return tex[start + 1 : end], end + 1
        raise ValueError(f"a bracket is open: {tex}")

    while at < len(tex):
        if tex[at].isspace():
            at += 1
        elif tex.startswith(r"\frac", at):
            above, at = group(at + 5)
            below, at = group(at)
            out.append(f"<mfrac><mrow>{_mathml(above)}</mrow><mrow>{_mathml(below)}</mrow></mfrac>")
        elif tex.startswith(r"\text", at):
            words, at = group(at + 5)
            out.append(f"<mtext>{html.escape(words)}</mtext>")
        elif tex[at] == "_":
            low, at = group(at + 1)
            base = out.pop()
            tag = "munder" if "∑" in base else "msub"
            out.append(f"<{tag}>{base}<mrow>{_mathml(low)}</mrow></{tag}>")
        else:
            m = re.compile(r"\\([a-z]+|.)|([\d.]+)|([a-zA-Z])|(.)").match(tex, at)
            assert m
            at = m.end()
            sign = SYMBOLS[m[1]] if m[1] else m[0].replace("-", "−")
            tag = "mn" if m[2] else "mi" if m[3] or m[1] == "kappa" else "mo"
            flat = ' stretchy="false"' if sign in "()" else ""  # brackets as high as the text
            out.append(f"<{tag}{flat}>{html.escape(sign)}</{tag}>")
    return "".join(out)


def formulas(text: str) -> str:
    """$$...$$ on a line of its own becomes a formula."""
    return re.sub(r"\$\$(.+?)\$\$", lambda m: f'<div class="scroll"><math display="block">{_mathml(m[1])}</math></div>', text, flags=re.S)


def _code(source: str) -> str:
    colored = highlight(source, PythonLexer(stripnl=False), HtmlFormatter(nowrap=True)).rstrip("\n")
    return f'<div class="code"><button data-t="copy">copy</button><pre>{colored}</pre></div>'


def _output(output: Any) -> str:
    if output.output_type == "stream":
        return f"<pre>{html.escape(output.text.rstrip(), quote=False)}</pre>"
    data = output.get("data", {})
    if "text/html" in data:
        text = re.sub(r"<style.*?</style>", "", data["text/html"], flags=re.S)
        text = re.sub(r' (?:style|border|class)="[^"]*"', "", text)
        for mark, color in DOTS.items():
            text = text.replace(f"<td>{mark}</td>", f'<td><span class="dot {color}"></span></td>')
        return text
    for kind in ("image/png", "image/jpeg"):
        if kind in data:
            return f'<img alt="" src="data:{kind};base64,{data[kind].strip()}">'
    return f"<pre>{html.escape(data.get('text/plain', ''), quote=False)}</pre>"


def code_cell(cell: Any, fold: int = 0) -> str:
    """A code cell with what it printed. Code longer than `fold` lines is folded away; its results never are."""
    results = "".join(_output(o) for o in cell.outputs)
    code, lines = _code(cell.source), cell.source.count("\n") + 1
    if fold and lines > fold:
        code = f"<details><summary>{bi(f'{lines} lines of code', f'{lines} 行代码')}</summary>{code}</details>"
    return f'<div class="cell">{code}{f"<div class=out>{results}</div>" if results else ""}</div>'


def _article(day: Day, lang: str) -> str:
    nb = nbformat.read(day.folder / file_name(day.slug, lang), as_version=4)
    out = []
    for n, cell in enumerate(nb.cells):
        if "setup" in cell.metadata.get("tags", []):
            continue
        if cell.cell_type == "markdown":
            source = cell.source
            if n == 0:  # the links under the title are in the page's own head
                source = re.sub(r"\n\n\[[^\n]*colab[^\n]*\n", "\n", source, count=1)
            out.append(_markdown(formulas(source)))
        else:
            out.append(code_cell(cell))
    return f'<article lang="{"en" if lang == "en" else "zh-CN"}">' + "".join(out) + "</article>"


def day_links(day: Day, before: Day | None, after: Day | None, here: str) -> str:
    """The line at the top of a day's two pages."""
    out = [f'<a href="../index.html">{bi("All days", "全部日程")}</a>']
    if here == "data":
        out.append(f'<a href="index.html">{bi("Back to day " + str(day.number), f"回到第 {day.number} 天")}</a>')
    else:
        out.append(f'<a href="data.html">{bi("Today’s data", "今天的数据")}</a>')
    out += [f'<a href="../cards.html">{bi("Know by heart", "必背卡片")}</a>', f'<a href="../glossary.html">{bi("Glossary", "名词表")}</a>']
    page = "data.html" if here == "data" else "index.html"
    if before:
        out.append(f'<a href="../{before.folder.name}/{page}">← {before.number}</a>')
    if after:
        out.append(f'<a href="../{after.folder.name}/{page}">{after.number} →</a>')
    return "".join(out)


def day_page(day: Day, before: Day | None, after: Day | None) -> None:
    colab = f"https://colab.research.google.com/github/xinglin-li/{REPO}/blob/main/days/{folder_name(day.slug)}/"
    ways = "".join(
        f'<p lang="{tag}">{text}</p>'
        for tag, text in (
            ("en", f'Run it yourself: <a href="{file_name(day.slug, "en")}">the notebook</a>, or <a href="{colab}{file_name(day.slug, "en")}">in Google Colab</a>, without installing anything.'),
            ("zh-CN", f'想自己跑：<a href="{file_name(day.slug, "zh")}">这一天的 notebook</a>，或者<a href="{colab}{file_name(day.slug, "zh")}">在 Google Colab 里打开</a>，什么都不用装。'),
        )
    )
    finish = "".join(
        f'<span lang="{tag}" data-no="{no}" data-yes="{yes}"></span>'
        for tag, no, yes in (("en", f"Mark day {day.number} as done", f"✓ Day {day.number} is done"), ("zh-CN", f"标记第 {day.number} 天已完成", f"✓ 第 {day.number} 天已完成"))
    )
    go_on = f'<a class="big" href="../{after.folder.name}/index.html">{bi(f"Go on to day {after.number}", f"继续第 {after.number} 天")}</a>' if after else ""
    body = f'{STYLE}{_article(day, "en")}{_article(day, "zh")}{ways}<div class="finish"><button id="finish" data-slug="{day.slug}">{finish}</button>{go_on}</div>{COPY}'
    title = (f"Day {day.number} · {day.title[0]}", f"第 {day.number} 天 · {day.title[1]}")
    shell(day.folder / "index.html", title, body, day_links(day, before, after, "day"), day.goal[0])


HOME = """<style>
.hero{max-width:760px;margin:20px 0 8px} .hero h1{font-size:36px;margin-bottom:12px} .hero p{font-size:18px} .hero .big{display:inline-block;margin-top:14px}
.steps{display:grid;grid-template-columns:repeat(4,1fr);gap:0 28px;margin:44px 0 6px;padding:0;list-style:none} .steps li{border-top:2px solid var(--line);padding-top:10px;margin:0;font-size:15px} .steps b{display:block;margin-bottom:2px} .bar1{height:6px;border-radius:3px;background:#e9ecf1;max-width:420px;margin:18px 0 4px;overflow:hidden} .bar1 i{display:block;height:100%;background:var(--good);width:0}
.week{margin-top:46px} .week h2{margin:0} .days{display:grid;grid-template-columns:repeat(auto-fill,minmax(204px,1fr));gap:14px;margin-top:14px}
.days a{display:flex;flex-direction:column;border:1px solid var(--line);border-radius:10px;padding:14px 16px;color:inherit;text-decoration:none;min-height:150px} .days a:hover{border-color:var(--blue)}
.days small{color:var(--soft)} .days .topics{color:var(--blue);line-height:1.45;margin-bottom:10px} .days small:last-child{margin-top:auto} .days b{margin:3px 0 6px;line-height:1.4} .days a.yes{border-color:#a9cdb7} .days a.yes small:first-child:after{content:' ✓';color:var(--good);font-weight:700} .more a{margin-right:22px}
.top{display:grid;grid-template-columns:3fr 2fr;gap:50px;align-items:center} .chat a{display:block;border:1px solid var(--line);border-radius:4px 14px 14px 14px;padding:12px 16px;margin:12px 0;color:inherit;text-decoration:none;font-size:15px} .chat a:nth-child(2){margin-left:26px} .chat a:hover{border-color:var(--blue)} .chat small{color:var(--soft);display:block}
@media(max-width:820px){.top{grid-template-columns:1fr;gap:10px} .steps{grid-template-columns:1fr 1fr;gap:18px 24px}}
</style>"""


def home_page(days: Sequence[Day]) -> None:
    total = len(days)
    weeks = ""
    for week, (name, about, slugs) in enumerate(WEEKS, 1):
        cards = "".join(
            f'<a href="{d.folder.name}/index.html" data-slug="{d.slug}"><small>{bi(f"Day {d.number}", f"第 {d.number} 天")}</small><b>{bi(*d.title)}</b><small class="topics">{html.escape(d.topics)}</small><small>{bi(f"{d.minutes} min", f"{d.minutes} 分钟")}</small></a>'
            for d in days
            if d.slug in slugs
        )
        weeks += f'<section class="week"><h2>{bi(f"Week {week} · {name[0]}", f"第 {week} 周 · {name[1]}")}</h2><p>{bi(*about)}</p><div class="days">{cards}</div></section>'
    hero = (
        f'<div class="hero"><h1>{bi("Your first month as an AI agent engineer", "当 AI Agent 工程师的第一个月")}</h1><p>'
        + str(
            bi(
                "A tutorial that simulates the job. Every day begins with messages from your colleagues and ends with what you tell the team. In between: real data, real code, real models.",
                "一门模拟上班的教程。每一天从同事发来的消息开始，到你向团队交代结论结束。中间是真实的数据、真实的代码、真实的模型。",
            )
        )
        + f'</p><p><a class="big" id="start" href="{days[0].folder.name}/index.html">{bi("Start day 1", "从第 1 天开始")}</a></p><div class="bar1"><i id="bar"></i></div><small id="count"></small></div>'
    )
    more = (
        f'<p class="more"><a href="cards.html">{bi("Know by heart: the cards", "必背卡片")}</a><a href="stories.html">{bi("Interview questions, with a story for each", "面试问题，每个都有故事可讲")}</a><a href="glossary.html">{bi("Every word explained", "每个名词的解释")}</a>'
        f'<a href="python.html">{bi("Python notes", "Python 小抄")}</a><a href="experiments.html">{bi("The experiments behind it", "背后的大实验")}</a><a href="https://github.com/xinglin-li/{REPO}">GitHub</a></p>'
    )
    steps = "".join(
        f"<li><b>{bi(*head)}</b>{bi(*text)}</li>"
        for head, text in (
            (("A message arrives", "来了一条消息"), ("A customer has bought twice. The score jumped. A supplier has an offer.", "客户的单子成交了两次；分数突然涨了；供应商来推销。")),
            (("You look at the real data", "先看真实的数据"), ("Conversations, logs, prices, wrong answers, company reports.", "对话、日志、价格、答错的题、公司财报。")),
            (("You write and run the code", "写代码，跑起来"), ("Short, explained line by line, with the result under it.", "很短，逐行讲清楚，结果就在下面。")),
            (("You say what you found", "说出你的结论"), ("In three sentences, to people who have to decide.", "三句话，讲给要拍板的人听。")),
        )
    )
    chat = "".join(
        f'<a href="{d.folder.name}/index.html"><small>{bi(COLLEAGUES[m.sender][0], COLLEAGUES[m.sender][1])} · {bi(f"day {d.number}", f"第 {d.number} 天")}</small>{bi(*m.text)}</a>'
        for slug, at in (("read_the_failures_first", 0), ("the_process_dies", 1), ("ways_to_search", 0))
        for d in days
        if d.slug == slug
        for m in [d.inbox[at]]
    )
    script = (
        "<script>let d={};try{d=JSON.parse(localStorage.getItem('done')||'{}')}catch(e){}const all=[...document.querySelectorAll('.days a')];let n=0;all.forEach(a=>{if(d[a.dataset.slug]){a.classList.add('yes');n++}});"
        f"document.getElementById('bar').style.width=100*n/{total}+'%';if(n)document.getElementById('count').textContent=n+' / {total}';</script>"
    )
    title = ("Your first month as an AI agent engineer", "当 AI Agent 工程师的第一个月")
    shell(
        DAYS / "index.html",
        title,
        f'{STYLE}{HOME}<div class="top">{hero}<div class="chat">{chat}</div></div><ul class="steps">{steps}</ul>{weeks}<section class="week"><h2>{bi("To look things up", "随时查")}</h2>{more}</section>{script}',
        f'<a href="index.html"><b>TradeAssist</b></a><a href="cards.html">{bi("Know by heart", "必背卡片")}</a><a href="glossary.html">{bi("Glossary", "名词表")}</a>',
    )
    (ROOT / "index.html").write_text(
        f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><title>{title[0]}</title>{shared(DAYS / "index.html", title[0], ABOUT)}'
        '<meta http-equiv="refresh" content="0; url=days/index.html"></head>\n'
        f'<body><p><a href="days/index.html">{title[0]} · {title[1]}</a></p></body></html>\n',
        encoding="utf-8",
        newline="\n",
    )


CARDS = """<style>
.deck{max-width:680px} .card{border:1px solid #cdd6e1;border-radius:14px;padding:26px 30px;min-height:230px;margin:18px 0;cursor:pointer;display:flex;flex-direction:column;gap:12px} .card h2{margin:0;font-size:22px} .card .a{font-size:17px} .card small{color:var(--soft)}
.deck button,.deck select{font:inherit;padding:8px 18px;border:1px solid #b9c6d6;border-radius:8px;background:#fff;cursor:pointer;margin-right:8px} .deck .row{margin:6px 0;display:flex;flex-wrap:wrap;gap:6px;align-items:center}
</style>"""
CARDS_JS = """<script>
const L=()=>document.documentElement.dataset.lang==='zh'?1:0,$=i=>document.getElementById(i);let known={};try{known=JSON.parse(localStorage.getItem('known')||'{}')}catch(e){}
let deck=[],at=0,open=false;const key=c=>c.q[0];
function fill(){const w=$('week').value;deck=DECK.filter(c=>w==='all'||w==='open'&&!known[key(c)]||String(c.week)===w);at=0;open=false;draw()}
function draw(){const c=deck[at],l=L();$('left').textContent=deck.length?(at+1)+' / '+deck.length:'0';$('know').textContent=Object.keys(known).length+' / '+DECK.length;
$('q').textContent=c?c.q[l]:['Nothing left here.','这一组都会了。'][l];$('a').innerHTML=c&&open?c.a[l]:'';$('hint').textContent=c&&!open?['Say it aloud, then click.','先说出来，再点一下。'][l]:'';
$('from').innerHTML=c?'<a href="'+c.link+'">'+c.day[l]+'</a>':''}
function go(n){if(!deck.length)return;at=(at+n+deck.length)%deck.length;open=false;draw()}
$('flip').onclick=e=>{if(e.target.tagName!=='A'){open=!open;draw()}};$('yes').onclick=()=>{const c=deck[at];if(!c)return;known[key(c)]=1;save();go(1)};$('no').onclick=()=>{const c=deck[at];if(!c)return;delete known[key(c)];save();go(1)};
function save(){try{localStorage.setItem('known',JSON.stringify(known))}catch(e){}}
$('mix').onclick=()=>{for(let i=deck.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[deck[i],deck[j]]=[deck[j],deck[i]]}at=0;open=false;draw()};
$('week').onchange=fill;document.addEventListener('keydown',e=>{if(e.key===' '){e.preventDefault();open=!open;draw()}if(e.key==='ArrowRight')go(1);if(e.key==='ArrowLeft')go(-1)});
document.getElementById('lang').addEventListener('click',()=>setTimeout(()=>{words();draw()},0));function words(){[...$('week').options].forEach(o=>o.textContent=o.dataset[L()?'zh':'en'])}addEventListener('DOMContentLoaded',()=>{words();fill();if(location.hash==='#open'){open=true;draw()}});
</script>"""


def cards_page(days: Sequence[Day]) -> None:
    def answer(text: str, lang: str) -> str:
        text = html.escape(refs(text, lang, None), quote=False)
        return re.sub(r"`([^`]+)`", r"<code>\1</code>", re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<i>\1</i>", text)))

    deck = [
        {
            "week": d.week,
            "q": [c.question[0], c.question[1]],
            "a": [answer(c.answer[i], lang) for i, lang in enumerate(LANGS)],
            "day": [f"Day {d.number} · {d.title[0]}", f"第 {d.number} 天 · {d.title[1]}"],
            "link": f"{d.folder.name}/index.html",
        }
        for d in days
        for c in d.cards
    ]
    options = "".join(
        f'<option value="{value}" data-en="{en}" data-zh="{zh}"></option>'
        for value, en, zh in (("all", "all cards", "全部卡片"), ("open", "only those I do not know yet", "只看还不会的"), *((str(w), f"week {w}", f"第 {w} 周") for w in range(1, len(WEEKS) + 1)))
    )
    body = (
        f"{CARDS}<h1>{bi('Know by heart', '必背')}</h1><p>{bi(f'{len(deck)} things an AI agent engineer should be able to say without looking them up. Each comes from a day on which you saw it happen.', f'AI agent 工程师张口就该说得出来的 {len(deck)} 件事。每一条，都来自你亲眼见过它发生的那一天。')}</p>"
        f'<div class="deck"><div class="row"><select id="week">{options}</select><button id="mix">{bi("shuffle", "打乱")}</button><span id="left"></span></div>'
        '<div class="card" id="flip"><small id="from"></small><h2 id="q"></h2><div class="a" id="a"></div><small id="hint"></small></div>'
        f'<div class="row"><button id="yes"><span class="dot good"></span>{bi("I knew it", "会了")}</button><button id="no"><span class="dot look"></span>{bi("again", "再来")}</button><span>{bi("known:", "已会：")} <span id="know"></span></span></div>'
        f"<p>{bi('Keys: space turns the card, the arrows go on and back.', '按键：空格翻面，左右方向键换卡。')}</p></div><script>const DECK={json.dumps(deck, ensure_ascii=False)}</script>{CARDS_JS}"
    )
    shell(DAYS / "cards.html", ("Know by heart", "必背"), body, f'<a href="index.html">{bi("All days", "全部日程")}</a><a href="glossary.html">{bi("Glossary", "名词表")}</a>')


def stories_page(days: Sequence[Day]) -> None:
    """An interview question for each day. The story that answers it is folded away, so that one tells it first."""

    def target(url: str) -> str:
        there = _target(url)
        return there if there.startswith("../glossary") else there.removeprefix("../")  # this page stands one folder higher than a day

    say = renderer(target)
    parts = []
    for week, (name, _, slugs) in enumerate(WEEKS, 1):
        parts.append(f"<h2>{bi(f'Week {week} · {name[0]}', f'第 {week} 周 · {name[1]}')}</h2>")
        for d in days:
            if d.slug in slugs:
                told = "".join(f'<div lang="{tag}">{say(link_terms(story(d, lang), lang))}</div>' for tag, lang in (("en", "en"), ("zh-CN", "zh")))
                where = f'<p><a href="{d.folder.name}/index.html">{bi(f"Day {d.number} · {d.title[0]}", f"第 {d.number} 天 · {d.title[1]}")}</a></p>'
                parts.append(f"<details><summary>{bi(*d.asked)}</summary>{told}{where}</details>")
    title = (f"{len(days)} interview questions, and a story for each", f"{len(days)} 个面试问题，每个都有故事可讲")
    intro = "".join(f"<p>{bi(en, zh)}</p>" for en, zh in zip(*STORIES, strict=True))
    body = f"{STYLE}<h1>{bi(*title)}</h1>{intro}<article>{''.join(parts)}</article>"
    shell(
        DAYS / "stories.html",
        title,
        body,
        f'<a href="index.html">{bi("All days", "全部日程")}</a><a href="cards.html">{bi("Know by heart", "必背卡片")}</a><a href="glossary.html">{bi("Glossary", "名词表")}</a>',
    )


def python_page() -> None:
    from python_notes import NOTES

    rows = "".join(f'<h2>{bi(n.name_en, n.name_zh)}</h2><p>{bi(n.means_en, n.means_zh)}</p>{_code(n.example)}<div class="out"><pre>{esc(n.result)}</pre></div>' for n in NOTES.values())
    intro = bi(
        "What the tutorial uses beyond loops, functions, lists and dictionaries, each with a small example.",
        "教程里除了循环、函数、列表、字典以外，还用到这些写法，每个配一个小例子。",
    )
    body = f"{STYLE}<h1>{bi('Python notes', 'Python 小抄')}</h1><p>{intro}</p><article>{rows}</article>"
    shell(DAYS / "python.html", ("Python notes", "Python 小抄"), body, f'<a href="index.html">{bi("All days", "全部日程")}</a><a href="glossary.html">{bi("Glossary", "名词表")}</a>')
