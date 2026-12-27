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

from browser import NOT_HERE, SKIP, WEB, plan
from decisions import STOPS
from glossary import TERMS
from kit import COLLEAGUES, DAYS, LANGS, REPO, ROOT, SITE, STORIES, WEEKS, Day, Pair, file_name, folder_name, link_terms, mark, refs, story
from pagekit import ABOUT, LENS, NEAR, Section, bi, esc, look, peek, shared, shell

SOURCE = f"https://github.com/xinglin-li/{REPO}/blob/main/"
DOTS = {"🟢": "good", "🔴": "bad", "🟡": "look", "🔵": "other"}

STYLE = """<style>
article{max-width:960px} article>p,article>ul,article>ol,article>details{max-width:800px} article h1{margin-bottom:4px} article p,article li{max-width:none} article h2{margin-top:52px} article table{width:auto;min-width:50%}
article li{margin:5px 0} article td,article th{overflow-wrap:break-word} blockquote{margin:14px 0;padding:12px 18px;border:1px solid var(--line);border-radius:4px 14px 14px 14px;max-width:640px} blockquote p:first-child{margin-top:0;color:var(--soft);font-size:14px}
blockquote p:last-child{margin-bottom:0} .cell{margin:18px 0} .code{border:1px solid var(--line);border-radius:8px;background:var(--panel)} .code pre{border:0;margin:0;font-size:13.5px;overflow-x:auto;white-space:pre;outline:0} .code:focus-within{border-color:var(--blue)}
.diff .gone{color:var(--gone)} .diff .new{color:var(--new)} .tools{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;padding:7px 10px 0 12px} .tools button{font-size:13px;line-height:1.5;padding:1px 11px;border:1px solid var(--edge);border-radius:6px} .tools .copy{margin-left:auto;border-color:transparent;color:var(--soft)}
.tools .play{border-color:var(--blue);font-weight:600} .tools .play:before{content:"▶";font-size:10px;margin-right:6px;vertical-align:1px} .busy .tools .play:before{content:"■"} .tools .note{font-size:13px;color:var(--soft)} .wrong,.tools .wrong{color:var(--t-bad)}
.out{margin:8px 0 0 14px;padding-left:14px;border-left:2px solid var(--line);overflow-x:auto} .out pre{border:0;padding:2px 0;margin:0} .out table{margin:4px 0} .out td{overflow-wrap:break-word} .out td:last-child{overflow-wrap:anywhere} .out td:empty{padding:8px 4px}
.k,.kn,.kc,.kd,.ow{color:var(--c-word)}.s1,.s2,.sd,.sa,.si,.se,.sr{color:var(--c-text)}.c1{color:var(--c-note)}.mi,.mf,.mh{color:var(--c-number)}.nf,.nc,.fm{color:var(--ink);font-weight:600}.nb,.bp{color:var(--c-name)}.nd{color:var(--c-number)}
details{margin:10px 0;border:1px solid var(--line);border-radius:8px;padding:8px 16px} details[open]{padding-bottom:12px} details p{margin:6px 0}
</style>"""
DAY_STYLE = """<style>
.read{display:grid;grid-template-columns:222px minmax(0,1fr);gap:0 48px} .toc{position:sticky;top:74px;max-height:calc(100vh - 96px);overflow-y:auto;font-size:14px;line-height:1.45;margin-top:6px;scrollbar-width:thin} .toc details{border:0;padding:0;margin:0} .toc summary{color:var(--soft);font-weight:600;list-style:none;cursor:default;padding:0 0 6px 13px}
.toc ol{list-style:none;margin:0;padding:0;border-left:1px solid var(--line)} .toc li{margin:0} .toc a{display:block;padding:5px 8px 5px 13px;margin-left:-1px;border-left:2px solid transparent;color:var(--soft);text-decoration:none} .toc a:hover{color:var(--ink)} .toc a.on{color:var(--ink);border-color:var(--blue)} .toc a.data{color:var(--blue);font-weight:600}
.facts{color:var(--soft)} .hint{border-left:2px solid var(--edge);padding:2px 0 2px 16px;color:var(--soft)} .hint.here{display:none} .runs .hint.here{display:block} .runs .hint.away{display:none}
.decide .said{color:var(--soft)} .decide button{margin:6px 10px 6px 0;padding:8px 18px;border:1px solid var(--edge);border-radius:8px} .decide button.on{border-color:var(--blue);box-shadow:inset 0 0 0 1px var(--blue);font-weight:600} .decide details{max-width:800px}
.choose{scroll-margin-top:80px;border:1px solid var(--edge);border-radius:12px;padding:16px 22px 18px;margin:26px 0;max-width:800px} .choose small{color:var(--soft);font-weight:600} .choose>p{margin:4px 0 12px;font-size:17px} .choose button{margin:4px 10px 4px 0;padding:8px 18px;border:1px solid var(--edge);border-radius:8px;text-align:left}
.choose button.on{border-color:var(--blue);box-shadow:inset 0 0 0 1px var(--blue);font-weight:600} .choose .then{border-left:2px solid var(--edge);padding:2px 0 2px 16px;margin:14px 0 0} .choose .then.mine{border-color:var(--blue)} .choose .after{color:var(--soft);margin:14px 0 0;font-size:15px} .choose .rest{padding:3px 12px;font-size:14px}
.finish{margin:46px 0 0;padding:22px 0;border-top:1px solid var(--line)} .finish .yes{border-color:var(--good);color:var(--good)} .next{border:1px solid var(--edge);border-radius:12px;padding:18px 24px 22px;max-width:800px} .next h3{margin:2px 0;font-size:19px;color:var(--ink)} .next p{margin:4px 0 16px} .next small{color:var(--soft)}
@media(max-width:1080px){.read{display:block} .toc{position:static;max-height:none;border:1px solid var(--line);border-radius:8px;padding:8px 14px;margin:0 0 20px} .toc summary{padding:0;cursor:pointer;color:var(--blue);font-weight:400;list-style:revert} .toc ol{margin-top:6px}}
</style>"""
COPY_ONLY = """<script>
document.querySelectorAll('.tools .copy').forEach(b=>b.onclick=()=>{navigator.clipboard.writeText(b.closest('.code').querySelector('pre').innerText);const t=b.innerHTML;b.textContent='✓';setTimeout(()=>b.innerHTML=t,1200)});
</script>"""
DAY_SCRIPT = f"""{COPY_ONLY}<script>
const kept=k=>{{try{{return JSON.parse(localStorage.getItem(k)||'{{}}')}}catch(e){{return {{}}}}}},keep=(k,v)=>{{try{{localStorage.setItem(k,JSON.stringify(v))}}catch(e){{}}}};
const f=document.getElementById('finish'),paint=()=>{{const y=!!kept('done')[f.dataset.slug];f.classList.toggle('yes',y);f.querySelectorAll('span').forEach(s=>s.textContent=s.dataset[y?'yes':'no'])}};
f.onclick=()=>{{const d=kept('done');d[f.dataset.slug]?delete d[f.dataset.slug]:d[f.dataset.slug]=1;keep('done',d);paint()}};paint();
const all=[...document.querySelectorAll('.decide')],choose=(v,open)=>all.forEach(box=>{{box.querySelectorAll('button').forEach(b=>b.classList.toggle('on',b.dataset.v===v));box.querySelectorAll('.said span').forEach(s=>s.hidden=s.dataset.same!==String(v===box.dataset.right));box.querySelector('details').open=open}});
all.forEach(box=>box.querySelectorAll('button').forEach(b=>b.onclick=()=>{{const r=kept('reviews');r[f.dataset.slug]=b.dataset.v;keep('reviews',r);choose(b.dataset.v,true)}}));if(kept('reviews')[f.dataset.slug])choose(kept('reviews')[f.dataset.slug],false);
const picks=(key,v,all)=>document.querySelectorAll('.choose[data-key="'+key+'"]').forEach(box=>{{box.querySelectorAll('button[data-v]').forEach(b=>b.classList.toggle('on',b.dataset.v===v));box.querySelectorAll('.then').forEach(t=>{{t.hidden=!all&&t.dataset.for!==v;t.classList.toggle('mine',t.dataset.for===v)}});
const a=box.querySelector('.after');a.hidden=false;a.querySelectorAll('[data-same]').forEach(s=>s.hidden=s.dataset.same!==String(v===box.dataset.ours));a.querySelector('.rest').hidden=!!all}});
document.querySelectorAll('.choose').forEach(box=>{{const key=box.dataset.key;box.querySelectorAll('button[data-v]').forEach(b=>b.onclick=()=>{{const c=kept('choices');c[key]=b.dataset.v;keep('choices',c);picks(key,b.dataset.v)}});box.querySelector('.rest').onclick=()=>picks(key,kept('choices')[key],true);if(kept('choices')[key])picks(key,kept('choices')[key])}});
if(innerWidth<=1080)document.querySelectorAll('.toc details').forEach(d=>d.open=false);
const marks=[...document.querySelectorAll('.toc a[href^="#"]')].map(a=>[a,document.getElementById(a.hash.slice(1))]);let soon=0;
const spy=()=>{{soon=0;let now=null;for(const [a,h] of marks)if(h.offsetParent&&h.getBoundingClientRect().top<150)now=a;marks.forEach(([a])=>a.classList.toggle('on',a===now))}};
addEventListener('scroll',()=>{{soon=soon||requestAnimationFrame(spy)}},{{passive:true}});spy();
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
        elif tex[at] in "_^":
            up = tex[at] == "^"
            small, at = group(at + 1)
            base = out.pop()
            tag = "msup" if up else "munder" if "∑" in base else "msub"
            out.append(f"<{tag}>{base}<mrow>{_mathml(small)}</mrow></{tag}>")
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


def _code(source: str, note: str = "") -> str:
    colored = highlight(source, PythonLexer(stripnl=False), HtmlFormatter(nowrap=True)).rstrip("\n")
    return f'<div class="code"><div class="tools">{note}<button class="copy">{bi("copy", "复制")}</button></div><pre>{colored}</pre></div>'


def _output(output: Any) -> str:
    if output.output_type == "stream":
        return f"<pre>{html.escape(output.text.rstrip(), quote=False)}</pre>"
    data = output.get("data", {})
    if "text/html" in data:
        text = re.sub(r"<style.*?</style>", "", data["text/html"], flags=re.S)
        text = re.sub(r' (?:style|border|class)="[^"]*"', "", text)
        for circle, color in DOTS.items():
            text = text.replace(f"<td>{circle}</td>", f'<td><span class="dot {color}"></span></td>')
        return text
    for kind in ("image/png", "image/jpeg"):
        if kind in data:
            return f'<img alt="" src="data:{kind};base64,{data[kind].strip()}">'
    return f"<pre>{html.escape(data.get('text/plain', ''), quote=False)}</pre>"


def code_cell(cell: Any, fold: int = 0, number: int | None = None, why_not: Pair | None = None) -> str:
    """A code cell with what it printed. Code longer than `fold` lines is folded away; its results never are.

    A cell with a `number` can be run in the page, unless there is a reason `why_not`.
    """
    results = "".join(_output(o) for o in cell.outputs)
    code, lines = _code(cell.source, f'<span class="note">{bi(*why_not)}</span>' if why_not else ""), cell.source.count("\n") + 1
    if fold and lines > fold:
        code = f"<details><summary>{bi(f'{lines} lines of code', f'{lines} 行代码')}</summary>{code}</details>"
    place = "" if number is None else f' data-cell="{number}"'
    return f'<div class="cell"{place}>{code}{f"<div class=out>{results}</div>" if results else ""}</div>'


RUN_HERE = (
    "You can change the code and run it right here: press **Run**, or click into the code and press Shift + Enter. Python starts inside this page. Nothing is installed, and nothing you type leaves your computer.",
    "代码可以直接在这里改、直接跑：点**运行**，或者点进代码里，按 Shift + Enter。Python 就在这个网页里启动，不用装任何东西，你写的代码也不会传出去。",
)


def _colab(day: Day, lang: str) -> str:
    return f"https://colab.research.google.com/github/xinglin-li/{REPO}/blob/main/days/{folder_name(day.slug)}/{file_name(day.slug, lang)}"


def _how_to_run(day: Day, lang: str) -> str:
    """What the reader is told above the first code cell."""
    i = LANGS.index(lang)
    if day.slug in NOT_HERE:
        there = (f'You can read everything here, and <a href="{_colab(day, lang)}">run it in Google Colab</a>.', f'这里可以读，想运行就<a href="{_colab(day, lang)}">在 Google Colab 里打开</a>。')[i]
        return f'<p class="hint">{NOT_HERE[day.slug][i]} {there}</p>'
    return '<p class="hint here">' + re.sub(r"[*][*](.+?)[*][*]", r"<b>\1</b>", RUN_HERE[i]) + "</p>"


def _facts(day: Day, lang: str) -> str:
    """How long, what for, and what is real: the table under the title of the notebook, as two lines."""
    i, week = LANGS.index(lang), WEEKS[day.week - 1][0]
    needs = day.needs[i] if day.slug in NOT_HERE else ("you need nothing but this page", "有这个网页就够了")[i]
    where = (f"Week {day.week}: {week[0]}", f"第 {day.week} 周：{week[1]}")[i]
    long = (f"about {day.minutes} minutes", f"约 {day.minutes} 分钟")[i]
    real = ("Real or invented?", "哪些是真的？")[i]
    return f'<p class="facts">{where} · {long} · {needs}</p><div class="real"><b>{real}</b> {day.real[i]}{(".", "。")[i]}</div>'


def _decision(page: str, day: Day, lang: str) -> str:
    """The pull request: two buttons first, then what we would write."""
    i = LANGS.index(lang)
    buttons = "".join(f'<button data-v="{v}">{text}</button>' for v, text in (("yes", ("Approve", "批准")[i]), ("no", ("Ask for changes", "要求修改")[i])))
    same, other = (("That is what we decided too.", "We decided otherwise. Read why, and see whether you agree."), ("我们也是这么定的。", "我们定的不一样。看看理由，再想想你同不同意。"))[i]
    said = f'<p class="said"><span data-same="true" hidden>{same}</span><span data-same="false" hidden>{other}</span></p>'
    before, answer = page.rsplit("<details>", 1)
    return f'{before}<div class="decide" data-right="{"yes" if day.review.approve else "no"}">{buttons}{said}<details>{answer}</div>'


def _choices(day: Day, key: str, lang: str) -> str:
    """A decision with buttons. What follows is shown for the choice that was made, then for the others if one wants."""
    i = LANGS.index(lang)
    decision = next(c.decision for c in day.cells if c.decision and c.decision.key == key)
    say = lambda text: _markdown(mark(link_terms(text.strip(), lang)))  # noqa: E731
    ours = next("abcdef"[n] for n, c in enumerate(decision.choices) if c.ours)
    buttons = "".join(f'<button data-v="{"abcdef"[n]}">{html.escape(c.label[i], quote=False)}</button>' for n, c in enumerate(decision.choices))
    then = "".join(f'<div class="then" hidden data-for="{"abcdef"[n]}"><b>{html.escape(c.label[i], quote=False)}</b>{say(c.then[i])}</div>' for n, c in enumerate(decision.choices))
    head, same, other, more = (
        ("Your decision", "We did the same.", "We did something else.", "What would have followed from the others?"),
        ("你来定", "我们也是这么做的。", "我们做的不一样。", "选别的会怎样？"),
    )[i]
    return (
        f'<div class="choose" id="decide-{key}-{lang}" data-key="{key}" data-ours="{ours}"><small>{head}</small>{say(decision.question[i])}<div>{buttons}</div>{then}'
        f'<p class="after" hidden><span data-same="true">{same}</span><span data-same="false">{other}</span> <button class="rest">{more}</button></p></div>'
    )


def _article(day: Day, lang: str, invitation: str) -> tuple[str, str]:
    """The day in one language, and its table of contents."""
    i = LANGS.index(lang)
    nb = nbformat.read(day.folder / file_name(day.slug, lang), as_version=4)
    out: list[str] = []
    heads: list[tuple[str, str]] = []
    codes = 0

    def head(m: re.Match[str]) -> str:
        heads.append((f"{'sz'[i]}-{len(heads) + 1}", re.sub(r"<[^>]+>", "", m[1])))
        return f'<h2 id="{heads[-1][0]}">{m[1]}</h2>'

    for n, cell in enumerate(nb.cells):
        if "setup" in cell.metadata.get("tags", []):
            continue
        if cell.cell_type == "code":
            if not codes:
                out.append(_how_to_run(day, lang))
            out.append(code_cell(cell, number=codes, why_not=SKIP.get(day.slug, {}).get(codes)))
            codes += 1
            continue
        source = cell.source
        if m := re.match(r"<!-- decide:([\w-]+) -->", source):
            out.append(_choices(day, m[1], lang))
            continue
        if n == 0:  # the links under the title stand in the line above, and the table of facts would be too wide for a phone
            source = re.sub(r"\n\n\[[^\n]*colab[^\n]*\n", "\n", source, count=1).split("\n\n|")[0]
        page = re.sub(r"<h2>(.*?)</h2>", head, _markdown(formulas(source)))
        if n == 0:
            page += _facts(day, lang)
        out.append(_decision(page, day, lang) if source.startswith(("## A pull request to review", "## 同事的一个 PR")) else page)
        if n == (1 if day.inbox else 0):
            out.append(invitation)
    links = "".join(f'<li><a href="#{where}">{text}</a></li>' for where, text in heads)
    data = ("Today’s real data", "今天的真实数据")[i]
    tag = ("en", "zh-CN")[i]
    contents = f'<nav class="toc" lang="{tag}"><details open><summary>{("On this page", "这一页")[i]}</summary><ol><li><a class="data" href="data.html">{data}</a></li>{links}</ol></details></nav>'
    return f'<article lang="{tag}">' + "".join(out) + "</article>", contents


def day_page(day: Day, tabs: str, invitation: str, after: Day | None) -> None:
    (english, contents_en), (chinese, contents_zh) = (_article(day, lang, invitation) for lang in LANGS)
    ways = "".join(
        f'<p lang="{tag}">{text}</p>'
        for tag, text in (
            ("en", f'Take it with you: <a href="{file_name(day.slug, "en")}">the notebook</a>, or <a href="{_colab(day, "en")}">the day in Google Colab</a>.'),
            ("zh-CN", f'想带走：<a href="{file_name(day.slug, "zh")}">这一天的 notebook</a>，或者<a href="{_colab(day, "zh")}">在 Google Colab 里打开</a>。'),
        )
    )
    finish = "".join(
        f'<span lang="{tag}" data-no="{no}" data-yes="{yes}"></span>'
        for tag, no, yes in (("en", f"Mark day {day.number} as done", f"✓ Day {day.number} is done"), ("zh-CN", f"标记第 {day.number} 天已完成", f"✓ 第 {day.number} 天已完成"))
    )
    tomorrow = ""
    if after:
        tomorrow = (
            f'<section class="next"><small>{bi("Tomorrow", "明天")}</small><h3>{bi(f"Day {after.number} · {after.title[0]}", f"第 {after.number} 天 · {after.title[1]}")}</h3><p>{bi(*after.goal)}</p>'
            f'<a class="big first" href="../{after.folder.name}/index.html">{bi(f"Go on to day {after.number}", f"继续第 {after.number} 天")}</a></section>'
        )
    needs = plan(day)
    run = f'<script id="run" type="application/json">{json.dumps(needs, ensure_ascii=False)}</script><script src="../../{WEB}/run.js"></script>' if needs else ""
    body = (
        f'{STYLE}{DAY_STYLE}<div class="read"><aside>{contents_en}{contents_zh}</aside><div>{english}{chinese}{ways}'
        f'<div class="finish"><button class="big" id="finish" data-slug="{day.slug}">{finish}</button></div>{tomorrow}</div></div>{DAY_SCRIPT}{run}'
    )
    title = (f"Day {day.number} · {day.title[0]}", f"第 {day.number} 天 · {day.title[1]}")
    shell(day.folder / "index.html", title, body, "index", day.goal[0], tabs)


HOME = """<style>
.top{display:grid;grid-template-columns:11fr 9fr;gap:30px 64px;align-items:start;margin-top:22px} .hero h1{font-size:42px;line-height:1.18;margin:0 0 14px;letter-spacing:-.4px} .hero p{font-size:18px;margin:0 0 20px} .hero .free{font-size:15px;color:var(--soft);margin:16px 0 0} .hero .big{padding:13px 26px;font-size:18px;margin:0 10px 8px 0}
.bar1{height:6px;border-radius:3px;background:var(--p-plain);max-width:360px;margin:20px 0 4px;overflow:hidden} .bar1 i{display:block;height:100%;background:var(--good);width:0}
.msg{display:block;border:1px solid var(--line);border-radius:4px 14px 14px 14px;padding:13px 17px;margin:12px 0;color:inherit;text-decoration:none;font-size:15px;background:var(--bg)} .msg small{color:var(--soft);display:block} a.msg:hover{border-color:var(--blue)}
.try .msg{font-size:16px;margin:0 0 12px} .try table{margin:4px 0 8px} .try button{padding:9px 20px;border:1px solid var(--edge);border-radius:9px;margin:6px 10px 6px 0} .try button.on{border-color:var(--blue);box-shadow:inset 0 0 0 1px var(--blue);font-weight:600} .try .more1{border-left:2px solid var(--blue);padding:2px 0 2px 18px;margin-top:14px} .try h2{margin:0 0 12px;font-size:19px}
.has{display:grid;grid-template-columns:repeat(4,1fr);gap:0 30px;margin:58px 0 0} .has a{color:inherit;text-decoration:none;border-top:2px solid var(--line);padding:12px 0 26px} .has a:hover{border-color:var(--blue)} .has b{display:block;font-size:17px;color:var(--blue)} .has span{color:var(--soft);font-size:15px;line-height:1.5} .has b span{color:inherit;font-size:inherit}
.week{margin-top:46px} .week h2{margin:0} .days{display:grid;grid-template-columns:repeat(auto-fill,minmax(208px,1fr));gap:14px;margin-top:14px}
.day{position:relative;display:flex;flex-direction:column;border:1px solid var(--line);border-radius:10px;padding:14px 16px 12px;min-height:176px} .day:hover{border-color:var(--blue)} .day small{color:var(--soft)} .day b{margin:3px 0 6px;line-height:1.4} .day b a{color:inherit;text-decoration:none} .day b a:after{content:"";position:absolute;inset:0}
.day .topics{line-height:1.45;margin-bottom:12px} .day .foot{margin-top:auto;display:flex;justify-content:space-between;gap:8px;font-size:14px} .day .foot a{position:relative;z-index:1;text-decoration:none} .day .foot a:hover{text-decoration:underline} .day .foot svg{width:14px;height:14px;vertical-align:-2px;margin-right:5px} .day.yes{border-color:var(--u-good)} .day.yes>small:first-child:after{content:" ✓";color:var(--good);font-weight:700}
.show{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:22px;margin:16px 0 14px} .show>div{position:relative} .show b a{color:inherit;text-decoration:none} .show b a:after{content:"";position:absolute;inset:0} .show .peek{height:250px;margin-bottom:10px} .show .peek>div{transform:scale(.56);width:178.5%} .show>div:hover .peek{border-color:var(--blue)}
@media(max-width:900px){.top{grid-template-columns:minmax(0,1fr)} .hero h1{font-size:31px} .has{grid-template-columns:1fr 1fr;gap:0 22px} .show{grid-template-columns:minmax(0,1fr)}}
@media(max-width:480px){.top{margin-top:8px;gap:22px}.hero h1{font-size:28px}.hero p{font-size:16px;margin-bottom:14px}.hero .big{font-size:16px;padding:10px 12px;margin-right:6px}.hero .free{margin-top:5px}.try .msg{padding:10px 13px}.try button{min-height:44px}}
</style>"""
HOME_SCRIPT = """<script>
let d={};try{d=JSON.parse(localStorage.getItem('done')||'{}')}catch(e){}const all=[...document.querySelectorAll('.day')];let n=0;all.forEach(a=>{if(d[a.dataset.slug]){a.classList.add('yes');n++}});
if(n){document.getElementById('so-far').hidden=false;document.getElementById('bar').style.width=100*n/all.length+'%';document.getElementById('count').textContent=n+' / '+all.length;
const next=all.find(a=>!a.classList.contains('yes'));if(next){const s=document.getElementById('start');s.href=next.querySelector('b a').getAttribute('href');s.querySelectorAll('span').forEach(x=>x.textContent=x.dataset.go.replace('#',all.indexOf(next)+1))}}
document.querySelectorAll('.try button').forEach(b=>b.onclick=()=>{document.querySelectorAll('.try button').forEach(x=>x.classList.toggle('on',x===b));const m=document.querySelector('.try .more1');m.hidden=false;m.querySelectorAll('[data-for]').forEach(x=>x.hidden=x.dataset.for!==b.dataset.v)});
</script>"""


def _hook(days: Sequence[Day]) -> str:
    """One decision from day 19, right on the start page. The numbers and the two answers are that day's."""
    last = next((d for d in days if d.slug == "a_bad_day_at_the_provider"), None)
    if last is None:
        return ""
    rows = "".join(
        f"<tr><td>{bi(*name)}</td><td>{bi(*served)}</td></tr>"
        for name, served in ((("old version", "旧版"), ("351 of 360", "360 位里 351 位")), (("new version", "新版"), ("350 of 360", "360 位里 350 位")))
    )
    head = f"<tr><th></th><th>{bi('customers who got what they wanted', '办成了事的客户')}</th></tr>"
    buttons = f'<button data-v="ship">{bi("Release it", "上线")}</button><button data-v="wait">{bi("Not yet", "先等等")}</button>'
    first = f'<p data-for="ship" hidden>{bi("The totals differ by just one. But did the same people succeed?", "总数只差一位。可两次办成事的是同一批人吗？")}</p><p data-for="wait" hidden>{bi("What would you check before saying yes? Try grouping requests by wording.", "等到什么时候可以上？先按客户的问法分组看看。")}</p>'
    told = bi(
        "Four customers asked for a price using `px` and a ticker, for example `px SPY`. The old version quoted all four prices. The new one drafted four **buy** orders. Nobody asked to buy anything.",
        "有 4 次，客户用 `px` 加股票代码询价，比如 `px SPY` 就是问“SPY 现在多少钱？”旧版 4 次都报了价格。新版却起草了 4 张**买单**。客户一次也没说要买。",
    )
    on = f'<a href="{last.folder.name}/index.html">{bi(f"Day {last.number}: how to find such a thing before your customers do", f"第 {last.number} 天：怎样抢在客户之前发现它")}</a>'
    return (
        f'<div class="try"><h2>{bi("Your first decision", "你的第一个决定")}</h2><div class="msg"><small>{bi(*COLLEAGUES["leo"])}</small>{bi("The new model is trained and tested. Shall we release it?", "新模型训练好了，也测过了。上线吗？")}</div>'
        f'<table>{head}{rows}</table>{buttons}<div class="more1" hidden>{first}<p>{told}</p><p>{on}</p></div></div>'
    )


def home_page(days: Sequence[Day], contents: dict[str, tuple[Pair, list[Section], int]]) -> None:
    weeks = ""
    for week, (name, about, slugs) in enumerate(WEEKS, 1):
        cards = "".join(
            f'<div class="day" data-slug="{d.slug}"><small>{bi(f"Day {d.number}", f"第 {d.number} 天")}</small><b><a href="{d.folder.name}/index.html">{bi(*d.title)}</a></b><small class="topics">{html.escape(d.topics)}</small>'
            f'<div class="foot"><a href="{d.folder.name}/data.html">{LENS}{bi("the data", "真实数据")}</a><small>{bi(f"{d.minutes} min", f"{d.minutes} 分钟")}</small></div></div>'
            for d in days
            if d.slug in slugs
        )
        weeks += f'<section class="week"><h2>{bi(f"Week {week} · {name[0]}", f"第 {week} 周 · {name[1]}")}</h2><p>{bi(*about)}</p><div class="days">{cards}</div></section>'
    go = "".join(f'<span lang="{tag}" data-go="{again}">{text}</span>' for tag, text, again in (("en", "Start day 1", "Go on with day #"), ("zh-CN", "从第 1 天开始", "继续第 # 天")))
    hero = (
        f'<div class="hero"><h1>{bi("Your first month as an AI agent engineer", "当 AI Agent 工程师的第一个月")}</h1><p>'
        + bi(
            f"A tutorial that simulates the job: {len(days)} workdays on a broker’s AI team, with real data, code and models. First question: can the AI buy shares without the customer’s approval?",
            f"一门模拟上班的教程：到券商的 AI 助手团队上 {len(days)} 天班，用真实的数据、真实的代码、真实的模型。第一个问题：客户没点确认，AI 能自己买股票吗？",
        )
        + f'</p><a class="big first" id="start" href="{days[0].folder.name}/index.html">{go}</a><a class="big" href="real_data.html">{bi("See the real data", "看真实数据")}</a>'
        f'<p class="free">{bi("Basic Python is enough. Free, no sign-up. Most code runs here.", "会基础 Python 就能开始。免费，免注册，大部分代码可直接运行。")}</p>'
        '<div id="so-far" hidden><div class="bar1"><i id="bar"></i></div><small id="count"></small></div></div>'
    )
    cards_total, runnable = sum(len(d.cards) for d in days), sum(d.slug not in NOT_HERE for d in days)
    views = sum(len(sections) for _, sections, _ in contents.values())
    has = "".join(
        f'<a href="{page}"><b>{bi(*title)}</b>{bi(*text)}</a>'
        for page, title, text in (
            (
                "real_data.html",
                ("The real data, laid out", "摊开来看的真实数据"),
                (f"{views} pieces: what a log, an annual report or a wrong answer looks like before anybody has made it pretty.", f"{views} 处：日志、年报、答错的题，在没人美化之前长什么样。"),
            ),
            (
                f"{days[0].folder.name}/index.html",
                ("Code that runs in the page", "网页里就能跑的代码"),
                (f"Change it, run it, see what happens. On {runnable} of the {len(days)} days.", f"改一改，跑一下，看看会怎样。{len(days)} 天里有 {runnable} 天都行。"),
            ),
            ("cards.html", (f"{cards_total} cards", f"{cards_total} 张必背卡片"), ("What you should be able to say without looking it up.", "张口就该说得出来的东西。")),
            (
                "decisions.html",
                (f"{len(STOPS)} decisions", f"{len(STOPS)} 个决定"),
                ("What the job consists of, on one page: what you chose, and what we did.", "这份工作里要做的决定都在一页上：你怎么选，我们怎么做。"),
            ),
            ("stories.html", (f"{len(days)} interview questions", f"{len(days)} 个面试问题"), ("Each with the story that answers it.", "每个都配着能回答它的故事。")),
            (
                "experiments.html",
                (f"{len(list((ROOT / 'notebooks').glob('*.ipynb')))} experiments", f"{len(list((ROOT / 'notebooks').glob('*.ipynb')))} 个大实验"),
                ("See how we ran each comparison and measured the results.", "看每场实验怎么做、结果怎么量。"),
            ),
            (
                "glossary.html",
                (f"{len(TERMS)} words explained", f"{len(TERMS)} 个名词的解释"),
                ("In plain language. On every page you can also click a dotted word.", "用大白话。每一页上，带虚线的词也都能点。"),
            ),
            ("python.html", ("Python notes", "Python 小抄"), ("Every way of writing things that goes beyond loops and lists.", "除了循环和列表，还用到的每一种写法。")),
        )
    )
    shown = [d for slug in ("one_conversation", "is_the_answer_in_there", "sixty_out_of_five_thousand") for d in days if d.slug == slug]
    show = "".join(
        f'<div>{peek(contents[d.slug][1][contents[d.slug][2] - 1][2].replace(NEAR, NEAR + d.folder.name + "/"))}<b><a href="{d.folder.name}/data.html#{contents[d.slug][2]}">{bi(*contents[d.slug][1][contents[d.slug][2] - 1][0])}</a></b><br><small>{bi(f"Day {d.number}", f"第 {d.number} 天")}</small></div>'
        for d in shown
    )
    gallery = (
        f'<section class="week"><h2>{bi("What you will look at", "你会亲眼看到什么")}</h2><p>{bi("Production data is what one never gets to see as a beginner. Each day has a page that lays its data out.", "生产环境里的数据，新手最难见到。这里每一天都有一页，把当天的数据摊开来给你看。")}</p>'
        f'<div class="show">{show}</div><p><a class="big" href="real_data.html">{bi(f"All {len(days)} pages of data", f"全部 {len(days)} 页真实数据")}</a></p></section>'
    )
    title = ("Your first month as an AI agent engineer", "当 AI Agent 工程师的第一个月")
    shell(DAYS / "index.html", title, f'{STYLE}{HOME}<div class="top">{hero}{_hook(days)}</div><div class="has">{has}</div>{gallery}{weeks}{HOME_SCRIPT}', "index")
    (ROOT / "index.html").write_text(
        f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><title>{title[0]}</title>{shared(DAYS / "index.html", title[0], ABOUT)}'
        '<meta http-equiv="refresh" content="0; url=days/index.html"></head>\n'
        f'<body><p><a href="days/index.html">{title[0]} · {title[1]}</a></p></body></html>\n',
        encoding="utf-8",
        newline="\n",
    )


def real_data_page(days: Sequence[Day], contents: dict[str, tuple[Pair, list[Section], int]]) -> None:
    """All data pages on one: what each shows, with a glimpse."""
    parts = []
    for week, (name, _, slugs) in enumerate(WEEKS, 1):
        parts.append(f"<h2>{bi(f'Week {week} · {name[0]}', f'第 {week} 周 · {name[1]}')}</h2>")
        parts += [look(d, *contents[d.slug], d.title, base=f"{d.folder.name}/", number=True) for d in days if d.slug in slugs]
    intro = bi(
        "What does the data of an AI agent look like in production? Here it is, before anybody has made it pretty: conversations as the log stores them, pages of annual reports and what programs made of them, every step of a wrong answer. "
        "The models and their answers are real; what is invented is said on each page.",
        "生产环境里，AI agent 的数据长什么样？都在这儿，没有美化过：日志里存着的对话，年报的一页和程序把它读成的样子，一个错误答案的每一步。模型和它们的回答是真的；凡是编的，每一页上都写明了。",
    )
    shell(DAYS / "real_data.html", ("Real data of an AI agent, day by day", "AI agent 的真实数据，一天一页"), f"<h1>{bi('The real data', '真实数据')}</h1><p>{intro}</p>{''.join(parts)}", "real_data")


CARDS = """<style>
.deck{max-width:680px} .card{border:1px solid var(--edge);border-radius:14px;padding:26px 30px;min-height:230px;margin:18px 0;cursor:pointer;display:flex;flex-direction:column;gap:12px} .card h2{margin:0;font-size:22px} .card .a{font-size:17px} .card small{color:var(--soft)}
.deck button,.deck select{font:inherit;padding:8px 18px;border:1px solid var(--edge);border-radius:8px;background:var(--bg);color:var(--ink);cursor:pointer;margin-right:8px} .deck .row{margin:6px 0;display:flex;flex-wrap:wrap;gap:6px;align-items:center}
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
    shell(DAYS / "cards.html", ("Know by heart", "必背"), body, "cards")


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
    shell(DAYS / "stories.html", title, body, "stories")


def python_page() -> None:
    from python_notes import NOTES

    rows = "".join(f'<h2>{bi(n.name_en, n.name_zh)}</h2><p>{bi(n.means_en, n.means_zh)}</p>{_code(n.example)}<div class="out"><pre>{esc(n.result)}</pre></div>' for n in NOTES.values())
    intro = bi(
        "What the tutorial uses beyond loops, functions, lists and dictionaries, each with a small example.",
        "教程里除了循环、函数、列表、字典以外，还用到这些写法，每个配一个小例子。",
    )
    body = f"{STYLE}<h1>{bi('Python notes', 'Python 小抄')}</h1><p>{intro}</p><article>{rows}</article>"
    shell(DAYS / "python.html", ("Python notes", "Python 小抄"), body, "glossary")
