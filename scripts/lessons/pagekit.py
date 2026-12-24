"""Builds the data pages: plain HTML files that show the records behind a lesson, in English and Chinese on one page.

A page needs nothing but a browser. A button switches the language, and every glossary word opens a short explanation.
"""

from __future__ import annotations

import base64
import html
import json
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from glossary import GROUPS, TERMS
from kit import LESSONS, Lesson, Pair

CSS = """
:root{--ink:#1d2430;--soft:#5b6675;--line:#dbe1ea;--back:#f4f6f9;--blue:#0b5cad;--good:#cdeec3;--bad:#ffd3cc;--look:#ffe39c;--other:#b9e3ff}
*{box-sizing:border-box} html[data-lang=en] [lang=zh-CN],html[data-lang=zh] [lang=en]{display:none!important}
body{margin:0;font:16px/1.65 "Segoe UI",system-ui,"PingFang SC","Microsoft YaHei",sans-serif;color:var(--ink);background:#fff}
header{position:sticky;top:0;z-index:5;background:#fff;border-bottom:1px solid var(--line)}
header div{max-width:1120px;margin:0 auto;padding:10px 20px;display:flex;gap:18px;align-items:center;flex-wrap:wrap}
header a{color:var(--blue);text-decoration:none} header .space{flex:1}
header button{font:inherit;padding:4px 14px;border:1px solid var(--blue);border-radius:6px;background:#fff;color:var(--blue);cursor:pointer}
main{max-width:1120px;margin:0 auto;padding:26px 20px 90px}
h1{font-size:28px;line-height:1.3;margin:0 0 8px} h2{font-size:21px;margin:46px 0 8px} h3{font-size:15px;margin:16px 0 6px;color:var(--soft)}
p{margin:8px 0;max-width:80ch} code{font:0.92em Consolas,Menlo,monospace} .real{background:var(--back);border-radius:8px;padding:10px 16px;margin:16px 0;max-width:80ch}
pre{margin:8px 0;padding:12px 14px;background:var(--back);border:1px solid var(--line);border-radius:8px;font:13px/1.6 Consolas,Menlo,monospace;white-space:pre-wrap;overflow-wrap:anywhere}
.scroll{overflow-x:auto} table{border-collapse:collapse;width:100%;font-size:14px;margin:8px 0}
th,td{border:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top;overflow-wrap:anywhere;white-space:pre-line}
th{background:var(--back);font-weight:600} td.n,th.n{white-space:nowrap}
.none{background:#d5dbe4} .good,tr.good td{background:var(--good)} .bad,tr.bad td{background:var(--bad)} .look,tr.look td{background:var(--look)} .other,tr.other td{background:var(--other)}
pre span.good,pre span.bad,pre span.look,pre span.other{display:inline-block;width:100%}
.two{display:grid;grid-template-columns:1fr 1fr;gap:18px} .two>div{min-width:0} img{width:100%;border:1px solid #cfd6e0;border-radius:6px;display:block}
.bar{display:inline-block;height:12px;border-radius:2px;background:#7aa6d8;vertical-align:middle} .bar.look{background:#e0a100} .bar.bad{background:#d9634f}
.w{border-bottom:2px dotted var(--blue);cursor:pointer}
#card{position:absolute;z-index:9;max-width:360px;background:#fff;border:1px solid #9fb3cc;border-radius:10px;box-shadow:0 8px 28px #0003;padding:14px 16px;font-size:15px}
#card b{display:block;margin-bottom:4px} #card i{display:block;margin-top:8px;color:var(--soft);font-style:normal;font-size:14px}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:16px;margin:16px 0}
.cards a{display:block;border:1px solid var(--line);border-radius:10px;padding:14px 16px;color:inherit;text-decoration:none} .cards a:hover{border-color:var(--blue)}
.cards b{display:block;color:var(--blue)} .cards small{color:var(--soft)} input{font:inherit;padding:8px 12px;width:min(420px,100%);border:1px solid #9fb3cc;border-radius:8px}
.paper{border:1px solid var(--line);border-radius:8px;padding:6px 16px;font-size:15px;overflow-wrap:anywhere} .paper p{margin:7px 0}
dt{font-weight:600;margin-top:18px} dd{margin:2px 0 0;max-width:80ch} dd.ex{color:var(--soft)}
@media(max-width:820px){.two{grid-template-columns:1fr!important} h1{font-size:23px}}
"""
JS = """
const root=document.documentElement, set=l=>{root.dataset.lang=l;root.lang=l==='zh'?'zh-CN':'en';try{localStorage.setItem('lang',l)}catch(e){}
document.title=document.body.dataset[l]||document.title};
let l=new URLSearchParams(location.search).get('lang');try{l=l||localStorage.getItem('lang')}catch(e){}
set(l||(navigator.language.startsWith('zh')?'zh':'en'));
document.getElementById('lang').onclick=()=>{close();set(root.dataset.lang==='zh'?'en':'zh')};
let card=null;function close(){if(card){card.remove();card=null}}
document.addEventListener('click',e=>{const b=e.target.closest('.w');const again=card&&b&&card.dataset.w===b.dataset.w+b.offsetTop;
if(card&&!e.target.closest('#card'))close();if(!b||again)return;const t=WORDS[b.dataset.w][root.dataset.lang];
card=document.createElement('div');card.id='card';card.dataset.w=b.dataset.w+b.offsetTop;card.setAttribute('role','note');
[['b',t[0]],['span',t[1]],['i',t[2]]].forEach(([k,v])=>{const n=document.createElement(k);n.textContent=v;card.append(n)});document.body.append(card);
const r=b.getBoundingClientRect();card.style.top=(r.bottom+scrollY+8)+'px';card.style.left=Math.max(10,Math.min(r.left+scrollX,scrollX+innerWidth-card.offsetWidth-16))+'px'});
document.addEventListener('keydown',e=>{if(e.key==='Escape')close();if(e.key==='Enter'&&e.target.matches&&e.target.matches('.w'))e.target.click()});
"""


class Html(str):
    """Text that is HTML already and must not be escaped again."""


def esc(value: Any) -> str:
    return value if isinstance(value, Html) else html.escape(str(value), quote=False)


def _words(text: str, lang: str) -> str:
    """{{key}} and {{key|shown}} open the glossary; [text](file), `code` and **bold** work as in Markdown."""

    def button(m: re.Match[str]) -> str:
        term = TERMS[m[1]]
        return f'<span class="w" role="button" tabindex="0" data-w="{m[1]}">{m[2] or (term.en if lang == "en" else term.zh)}</span>'

    text = re.sub(r"\{\{([\w-]+)(?:\|([^}]*))?\}\}", button, html.escape(text, quote=False))
    text = re.sub(r"\[([^\]]+)\]\(([\w./#-]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)


def bi(en: str, zh: str) -> Html:
    return Html(f'<span lang="en">{_words(en, "en")}</span><span lang="zh-CN">{_words(zh, "zh")}</span>')


def table(head: Sequence[Any], rows: Sequence[tuple[str, Sequence[Any]]]) -> Html:
    """Each row is (color, cells); the color is "good", "bad", "look", "other" or ""."""

    def cell(v: Any, tag: str = "td") -> str:
        parts = re.findall(r"<span lang=[^>]*>(.*?)</span>(?=<span lang=|$)", v) if isinstance(v, Html) else [str(v)]
        seen = [re.sub(r"<[^>]+>", "", p) for p in parts]
        wide = max((sum(1 + (ord(c) > 0x2E7F) for c in s) for s in seen), default=99)  # a Chinese character is as wide as two letters
        return f"<{tag}{' class=n' if wide <= 24 else ''}>{esc(v)}</{tag}>"

    top = "".join(cell(h, "th") for h in head)

    body = "".join(f'<tr class="{color}">{"".join(map(cell, cells))}</tr>' for color, cells in rows)
    return Html(f'<div class="scroll"><table><tr>{top}</tr>{body}</table></div>')


def pre(text: str, marks: dict[str, str] | None = None) -> Html:
    """Text as it is; a line that holds a key of `marks` gets that color."""
    out = []
    for line in text.splitlines():
        color = next((c for word, c in (marks or {}).items() if word in line), "")
        out.append(f'<span class="{color}">{esc(line)}</span>' if color else esc(line))
    return Html("<pre>" + "\n".join(out) + "</pre>")


def record(data: Any) -> Html:
    return pre(json.dumps(data, ensure_ascii=False, indent=2))


def two(left: Any, right: Any, wide_left: bool = False) -> Html:
    style = ' style="grid-template-columns:3fr 2fr"' if wide_left else ""
    return Html(f'<div class="two"{style}><div>{esc(left)}</div><div>{esc(right)}</div></div>')


def sub(en: str, zh: str) -> Html:
    return Html(f"<h3>{bi(en, zh)}</h3>")


def join(*parts: Any) -> Html:
    return Html("".join(esc(p) for p in parts))


def bar(share: float, color: str = "", width: int = 260) -> Html:
    return Html(f'<span class="bar {color}" style="width:{max(2, round(share * width))}px"></span>')


def picture(path: Path, alt: str) -> Html:
    return Html(f'<img alt="{html.escape(alt)}" src="data:image/jpeg;base64,{base64.b64encode(path.read_bytes()).decode()}">')


Section = tuple[Pair, Pair, Html]


def shell(path: Path, title: Pair, body: str, links: str) -> None:
    """The frame of every page: top line, language button, glossary cards. Only the words a page uses travel with it."""
    used = sorted(set(re.findall(r'data-w="([\w-]+)"', body)))
    words = {k: {"en": [t.en, t.means_en, t.example_en], "zh": [t.zh, t.means_zh, t.example_zh]} for k in used for t in [TERMS[k]]}
    text = (
        f'<!doctype html>\n<html lang="en" data-lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{html.escape(title[0])}</title><style>{CSS}</style></head>\n"
        f'<body data-en="{html.escape(title[0])}" data-zh="{html.escape(title[1])}">\n<header><div>{links}<span class="space"></span>'
        f'<button id="lang"><span lang="en">中文</span><span lang="zh-CN">English</span></button></div></header>\n<main>\n{body}\n</main>\n'
        f"<script>const WORDS={json.dumps(words, ensure_ascii=False)};{JS}</script></body></html>\n"
    )
    path.write_text(text, encoding="utf-8", newline="\n")


def lesson_links(lesson: Lesson, before: Lesson | None, after: Lesson | None) -> str:
    out = [f'<a href="../index.html">{bi("All data pages", "全部数据网页")}</a>', f'<a href="../glossary.html">{bi("Glossary", "名词表")}</a>']
    for other, arrow in ((before, "←"), (after, "→")):
        if other:
            name = f"{arrow} {other.number}" if arrow == "←" else f"{other.number} {arrow}"
            out.append(f'<a href="../{other.folder.name}/data.html">{name}</a>')
    return "".join(out)


def lesson_page(lesson: Lesson, before: Lesson | None, after: Lesson | None, intro: Pair, sections: Sequence[Section]) -> Path:
    head = (
        f"<h1>{lesson.number} · {bi(*lesson.title)}</h1><p>{bi(*intro)}</p>"
        f'<div class="real">{bi("**Real or invented?** " + lesson.real[0] + ".", "**哪些是真的？** " + lesson.real[1] + "。")}</div>'
        f"<p>{bi('This page only shows the records. To work with them, open the lesson: ', '这一页只给你看数据。想动手，打开这一课：')}"
        f'<a href="lesson.ipynb" lang="en">lesson.ipynb</a><a href="lesson.zh-CN.ipynb" lang="zh-CN">lesson.zh-CN.ipynb</a></p>'
    )
    body = "".join(f"<h2>{n}. {bi(*title)}</h2><p>{bi(*text)}</p>{content}" for n, (title, text, content) in enumerate(sections, 1))
    path = lesson.folder / "data.html"
    title = (f"{lesson.number} · {lesson.title[0]}: the data", f"{lesson.number} · {lesson.title[1]}：数据")
    shell(path, title, head + body, lesson_links(lesson, before, after))
    return path


def index_page(cards: Sequence[tuple[Lesson, Pair]]) -> Path:
    body = (
        f"<h1>{bi('What the data of a running AI assistant looks like', '一个上线的 AI 助手，数据长什么样')}</h1>"
        f"<p>{bi('One page for each lesson. Each shows the actual records: conversations, logs, pages of documents, search results, labels, experiment tables. Words with a dotted line open an explanation.', '每一课一页，给你看真正的记录：对话、日志、文件的页面、搜索结果、标签、实验表。带虚线的词，点一下就有解释。')}</p>"
        '<div class="cards">' + "".join(f'<a href="{x.folder.name}/data.html"><b>{x.number} · {bi(*x.title)}</b><small>{bi(*what)}</small></a>' for x, what in cards) + "</div>"
    )
    path = LESSONS / "index.html"
    shell(path, ("What the data of a running AI assistant looks like", "一个上线的 AI 助手，数据长什么样"), body, f'<a href="glossary.html">{bi("Glossary", "名词表")}</a>')
    return path


def glossary_page() -> Path:
    parts = [
        f"<h1>{bi('Glossary', '名词表')}</h1><p>{bi('Every technical word of the lessons in plain language, with an example from this project.', '课里用到的每个技术词，用大白话解释，再配一个这个项目里的例子。')}</p>",
        '<p><input id="find" type="search" aria-label="search" placeholder="Search / 搜索"></p>',
    ]
    for key, (en, zh) in GROUPS.items():
        parts.append(f"<section><h2>{bi(en, zh)}</h2><dl>")
        parts += [
            f'<div class="term" id="{t.key}"><dt>{bi(t.en, t.zh)}</dt><dd>{bi(t.means_en, t.means_zh)}</dd><dd class="ex">{bi("Example: " + t.example_en, "例：" + t.example_zh)}</dd></div>'
            for t in TERMS.values()
            if t.group == key
        ]
        parts.append("</dl></section>")
    parts.append(
        "<script>document.getElementById('find').oninput=e=>{const q=e.target.value.toLowerCase();document.querySelectorAll('.term').forEach(t=>t.hidden=!t.textContent.toLowerCase().includes(q));"
        "document.querySelectorAll('section').forEach(s=>s.hidden=![...s.querySelectorAll('.term')].some(t=>!t.hidden))}</script>"
    )
    path = LESSONS / "glossary.html"
    shell(path, ("Glossary", "名词表"), "".join(parts), f'<a href="index.html">{bi("All data pages", "全部数据网页")}</a>')
    return path


def dots(points: Sequence[tuple[float, float, str]], x_label: Pair, y_label: Pair, x_max: float, line: Sequence[tuple[float, float]] = ()) -> Html:
    """A scatter chart: (x, share from 0 to 1, color). `line` joins some of the points."""
    w, h, left, bottom = 1000, 430, 60, 46
    fx = lambda x: left + (w - left - 16) * min(x, x_max) / x_max  # noqa: E731
    fy = lambda y: 12 + (h - bottom - 12) * (1 - y)  # noqa: E731
    colors = {"": "#9db8d6", "good": "#2f8f46", "bad": "#c9412b", "look": "#e0a100"}
    out = [f'<svg viewBox="0 0 {w} {h}" role="img" style="width:100%;height:auto;font:15px system-ui">']
    out += [
        f'<line x1="{left}" x2="{w - 16}" y1="{fy(share):.0f}" y2="{fy(share):.0f}" stroke="#e3e8ef"/><text x="{left - 8}" y="{fy(share) + 5:.0f}" text-anchor="end" fill="#5b6675">{share:.0%}</text>'
        for share in (0, 0.25, 0.5, 0.75, 1)
    ]
    step = 1 if x_max <= 10 else 5
    out += [f'<text x="{fx(x):.0f}" y="{h - bottom + 22}" text-anchor="middle" fill="#5b6675">{x}</text>' for x in range(0, int(x_max) + 1, step)]
    if line:
        out.append('<polyline fill="none" stroke="#2f8f46" stroke-width="2" points="' + " ".join(f"{fx(x):.1f},{fy(y):.1f}" for x, y in line) + '"/>')
    out += [f'<circle cx="{fx(x):.1f}" cy="{fy(y):.1f}" r="{4 if c else 2.6}" fill="{colors[c]}" fill-opacity="{1 if c else 0.6}"/>' for x, y, c in sorted(points, key=lambda p: bool(p[2]))]
    for lang, i in (("en", 0), ("zh-CN", 1)):
        out.append(f'<text lang="{lang}" x="{w - 16}" y="{h - 4}" text-anchor="end">{x_label[i]}</text><text lang="{lang}" x="{left + 8}" y="26">{y_label[i]}</text>')
    return Html("".join(out) + "</svg>")


def ranges(rows: Sequence[tuple[float, float]], limit: float) -> Html:
    """Many 95% ranges under each other; those that do not contain zero are red."""
    w, step = 480, 9
    fx = lambda v: w / 2 + v / limit * (w / 2 - 8)  # noqa: E731
    h = step * len(rows) + 10
    out = [f'<svg viewBox="0 0 {w} {h}" role="img" style="width:100%;height:auto"><line x1="{w / 2}" x2="{w / 2}" y1="0" y2="{h}" stroke="#1d2430"/>']
    for n, (low, high) in enumerate(rows):
        color = "#c9412b" if low > 0 or high < 0 else "#7aa6d8"
        out.append(f'<line x1="{fx(low):.1f}" x2="{fx(high):.1f}" y1="{step * n + 8}" y2="{step * n + 8}" stroke="{color}" stroke-width="4"/>')
    return Html("".join(out) + "</svg>")


def squares(rows: Sequence[tuple[Any, Sequence[str], Any]], per_line: int = 50) -> Html:
    """One small square per case, colored; each row is (label, colors, what comes behind). Long rows wrap."""
    fills = {"good": "#5fb35f", "bad": "#e2705e", "look": "#f0b93a", "other": "#7db9e8", "": "#d5dbe4"}
    out = []
    for label, colors, after in rows:
        lines = -(-len(colors) // per_line)
        rects = "".join(f'<rect x="{12 * (i % per_line)}" y="{12 * (i // per_line)}" width="10" height="10" fill="{fills[c]}"/>' for i, c in enumerate(colors))
        svg = f'<svg viewBox="0 0 {12 * per_line} {12 * lines}" role="img" style="width:100%;max-width:{12 * per_line}px;height:auto;display:block">{rects}</svg>'
        out.append(f'<tr><td>{esc(label)}</td><td style="width:66%">{svg}</td><td>{esc(after)}</td></tr>')
    return Html(f'<div class="scroll"><table>{"".join(out)}</table></div>')


def legend(*items: tuple[str, Pair]) -> Html:
    return Html("<p>" + " &nbsp; ".join(f'<span class="{color or "none"}" style="padding:1px 9px;border-radius:3px">{bi(*text)}</span>' for color, text in items) + "</p>")


def folded(title: Pair, content: Any) -> Html:
    return Html(f'<details><summary style="cursor:pointer;color:var(--blue)">{bi(*title)}</summary>{esc(content)}</details>')


def marked(text: str, marks: Sequence[tuple[str, str]]) -> Html:
    """Text with some exact pieces colored: marks = [(piece, color)]. Longer pieces win."""
    if not marks:
        return pre(text)
    colors = dict(marks)
    pattern = "|".join(re.escape(p) for p in sorted(colors, key=len, reverse=True))
    out, at = [], 0
    for m in re.finditer(pattern, text):
        out += [esc(text[at : m.start()]), f'<mark class="{colors[m[0]]}" style="color:inherit">{esc(m[0])}</mark>']
        at = m.end()
    return Html("<pre>" + "".join(out) + esc(text[at:]) + "</pre>")


def columns(values: Sequence[float], labels: Sequence[str], colors: Sequence[str] | None = None, form: str = "{:,.0f}", every: int = 1, height: int = 170, top: float | None = None) -> Html:
    """A column chart: one bar per value, the value above it, a label below every n-th."""
    w, base, most = 1000, height - 24, (top or max(values)) or 1
    step = w / len(values)
    fills = {"": "#7aa6d8", "good": "#5fb35f", "bad": "#d9634f", "look": "#e0a100", "other": "#b9c4d3"}
    out = [f'<svg viewBox="0 0 {w} {height}" role="img" style="width:100%;height:auto;font:13px system-ui"><line x1="0" x2="{w}" y1="{base}" y2="{base}" stroke="#9aa6b5"/>']
    for i, v in enumerate(values):
        h, color = (base - 20) * v / most, fills[colors[i] if colors else ""]
        out.append(f'<rect x="{i * step + 0.12 * step:.1f}" y="{base - h:.1f}" width="{0.76 * step:.1f}" height="{h:.1f}" fill="{color}"/>')
        if step > 34:
            out.append(f'<text x="{(i + 0.5) * step:.1f}" y="{base - h - 5:.1f}" text-anchor="middle" fill="#1d2430">{form.format(v)}</text>')
        if i % every == 0:
            out.append(f'<text x="{(i + 0.5) * step:.1f}" y="{height - 7}" text-anchor="middle" fill="#5b6675">{html.escape(labels[i])}</text>')
    return Html("".join(out) + "</svg>")


def _formula(text: str) -> str:
    """LaTeX as it appears in the answers, written on one line: \\frac{a}{b} becomes a / b."""
    for _ in range(3):
        text = re.sub(r"\\d?frac\{([^{}]*)\}\{([^{}]*)\}", lambda m: " / ".join(f"({p.strip()})" if re.search(r"\s[-+−]\s", p) else p.strip() for p in m.groups()), text)
        text = re.sub(r"\\(?:text|textbf|mathbf|mathrm|boxed|operatorname)\{([^{}]*)\}", r"\1", text)
    for tex, plain in (
        ("\\times", "×"),
        ("\\approx", "≈"),
        ("\\cdot", "·"),
        ("\\div", "÷"),
        ("\\left", ""),
        ("\\right", ""),
        ("\\quad", "  "),
        ("\\,", " "),
        ("\\;", " "),
        ("\\!", ""),
        ("\\%", "%"),
        ("\\$", "$"),
        ("\\\\", "\n"),
        ("&=", "="),
    ):
        text = text.replace(tex, plain)
    return re.sub(r"\\(?:begin|end)\{[^}]*\}", "", text)


def readable(text: str, box: bool = True) -> Html:
    """Markdown of a model's answer as HTML: headings, bold, lists, tables and simple formulas. Everything else is escaped."""
    text = re.sub(r"\n\s*\{\{?\s*\"sources\".*\Z", "", text, flags=re.S)  # some reference answers end with a machine-readable list
    text = re.sub(r"\$\$(.+?)\$\$|\\\[(.+?)\\\]", lambda m: "\n" + _formula(m[1] or m[2]).strip() + "\n", text, flags=re.S)
    text = re.sub(r"\\\((.+?)\\\)|(?<![\\\w])\$([^$\n]*\\[^$\n]*?)(?<!\\)\$", lambda m: _formula(m[1] or m[2]), text)
    out: list[str] = []
    rows: list[list[str]] = []

    def inline(s: str) -> str:
        s = html.escape(_formula(s), quote=False)
        return re.sub(r"`([^`]+)`", r"<code>\1</code>", re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s))

    def close() -> None:
        if rows:
            body = "".join("<tr>" + "".join(f"<{tag}>{inline(c)}</{tag}>" for c in r) + "</tr>" for i, r in enumerate(rows) for tag in ["th" if i == 0 else "td"])
            out.append(f'<div class="scroll"><table>{body}</table></div>')
            rows.clear()

    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("|") and line.endswith("|") and len(line) > 1:
            cells = [c.strip() for c in line[1:-1].split("|")]
            if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                rows.append(cells)
            continue
        close()
        if not line or re.fullmatch(r"[-*_]{3,}", line):
            continue
        if m := re.match(r"#{1,6}\s+(.*)", line):
            out.append(f"<h3>{inline(m[1])}</h3>")
        elif m := re.match(r"[-*•]\s+(.*)", line):
            out.append(f'<p style="margin:3px 0 3px 18px">• {inline(m[1])}</p>')
        else:
            out.append(f"<p>{inline(line)}</p>")
    close()
    return Html('<div class="paper">' + "".join(out) + "</div>" if box else "".join(out))
