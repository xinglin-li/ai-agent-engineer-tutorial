"""Builds the data pages: plain HTML files that show the records behind a day, in English and Chinese on one page.

A page needs nothing but a browser. A button switches the language, and every glossary word opens a short explanation.

Color is an accent here, never a surface: a row gets a thin edge, a figure a mark, a case one small square. "good", "bad",
"look" and "other" name the four accents.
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
from kit import DAYS, Day, Pair, folder_name, refs

ACCENT = {"good": "#2e8b57", "bad": "#cf4437", "look": "#dfae0a", "other": "#2f7bd0", "": "#8fa3bb"}  # edges, dots, bars
SMALL = {"good": "#c3dccb", "bad": "#d8685a", "look": "#ecc24a", "other": "#6f9fd8", "": "#e3e7ed"}  # squares: the normal case is pale, so that the exceptions stand out

CSS = """
:root{--ink:#1d2430;--soft:#5b6675;--line:#e4e8ee;--blue:#0b5cad;--good:#2e8b57;--bad:#cf4437;--look:#dfae0a;--other:#2f7bd0}
*{box-sizing:border-box} html[data-lang=en] [lang=zh-CN],html[data-lang=zh] [lang=en]{display:none!important}
body{margin:0;font:16px/1.65 "Segoe UI",system-ui,"PingFang SC","Microsoft YaHei",sans-serif;color:var(--ink);background:#fff}
header{position:sticky;top:0;z-index:5;background:#fff;border-bottom:1px solid var(--line)}
header div{max-width:1120px;margin:0 auto;padding:10px 20px;display:flex;gap:18px;align-items:center;flex-wrap:wrap}
header a{color:var(--blue);text-decoration:none} header .space{flex:1}
header button{font:inherit;padding:4px 14px;border:1px solid #b9c6d6;border-radius:6px;background:#fff;color:var(--blue);cursor:pointer}
main{max-width:1120px;margin:0 auto;padding:26px 20px 90px} a{color:var(--blue)}
h1{font-size:28px;line-height:1.3;margin:0 0 8px} h2{font-size:21px;margin:56px 0 8px} h3{font-size:15px;margin:16px 0 6px;color:var(--soft)}
p{margin:8px 0;max-width:80ch} code{font:0.92em Consolas,Menlo,monospace} .real{border-left:2px solid #cdd6e1;padding:2px 0 2px 16px;margin:18px 0;max-width:80ch;color:var(--soft)}
pre{margin:8px 0;padding:12px 16px;border:1px solid var(--line);border-radius:8px;font:13px/1.6 Consolas,Menlo,monospace;white-space:pre-wrap;overflow-wrap:anywhere}
.scroll{overflow-x:auto} table{border-collapse:collapse;width:100%;font-size:14px;margin:10px 0}
th,td{border-bottom:1px solid var(--line);padding:8px 12px;text-align:left;vertical-align:top;overflow-wrap:anywhere;white-space:pre-line}
th{border-bottom:1px solid #b9c6d6;font-weight:600;color:var(--soft)} td.n,th.n{white-space:nowrap}
tr.good td:first-child{box-shadow:inset 3px 0 0 var(--good)} tr.bad td:first-child{box-shadow:inset 3px 0 0 var(--bad)}
tr.look td:first-child{box-shadow:inset 3px 0 0 var(--look)} tr.other td:first-child{box-shadow:inset 3px 0 0 var(--other)}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:7px;background:#b9c4d3} .dot.good{background:var(--good)} .dot.bad{background:var(--bad)} .dot.look{background:var(--look)} .dot.other{background:var(--other)}
.key{color:var(--soft);font-size:14px} .key i{display:inline-block;width:10px;height:10px;border-radius:2px;margin:0 6px 0 0} .key>span{display:inline-block;margin-right:26px}
mark{color:inherit;background:none} mark.good{border-bottom:2px solid #8fc4a5} mark.bad{color:#a5281d;border-bottom:2px solid var(--bad);font-weight:700} mark.look{border-bottom:2px solid var(--look);font-weight:700}
.two{display:grid;grid-template-columns:1fr 1fr;gap:26px} .two>div{min-width:0} img{width:100%;border:1px solid var(--line);border-radius:6px;display:block}
.bar{display:inline-block;height:8px;border-radius:0 3px 3px 0;vertical-align:middle}
.word{border-bottom:1px dotted var(--blue);cursor:pointer}
#card{position:absolute;z-index:9;max-width:360px;background:#fff;border:1px solid #b9c6d6;border-radius:10px;box-shadow:0 8px 28px #0002;padding:14px 16px;font-size:15px}
#card b{display:block;margin-bottom:4px} #card i{display:block;margin-top:8px;color:var(--soft);font-style:normal;font-size:14px}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:16px;margin:16px 0}
.cards a{display:block;border:1px solid var(--line);border-radius:10px;padding:14px 16px;color:inherit;text-decoration:none} .cards a:hover{border-color:var(--blue)}
.cards b{display:block} .cards small{color:var(--soft)} input{font:inherit;padding:8px 12px;width:min(420px,100%);border:1px solid #b9c6d6;border-radius:8px}
.paper{border:1px solid var(--line);border-radius:8px;padding:6px 16px;font-size:15px;overflow-wrap:anywhere} .paper p{margin:7px 0}
dt{font-weight:600;margin-top:18px} dd{margin:2px 0 0;max-width:80ch} dd.ex{color:var(--soft)} summary{cursor:pointer;color:var(--blue)}
@media(max-width:820px){.two{grid-template-columns:1fr!important} h1{font-size:23px}}
"""
JS = """
const root=document.documentElement, set=l=>{root.dataset.lang=l;root.lang=l==='zh'?'zh-CN':'en';try{localStorage.setItem('lang',l)}catch(e){}
document.title=document.body.dataset[l]||document.title};
let l=new URLSearchParams(location.search).get('lang');try{l=l||localStorage.getItem('lang')}catch(e){}
set(l||(navigator.language.startsWith('zh')?'zh':'en'));
document.getElementById('lang').onclick=()=>{close();set(root.dataset.lang==='zh'?'en':'zh')};
let card=null;function close(){if(card){card.remove();card=null}}
document.addEventListener('click',e=>{const b=e.target.closest('.word');const again=card&&b&&card.dataset.w===b.dataset.w+b.offsetTop;
if(card&&!e.target.closest('#card'))close();if(!b||again)return;const t=WORDS[b.dataset.w][root.dataset.lang];
card=document.createElement('div');card.id='card';card.dataset.w=b.dataset.w+b.offsetTop;card.setAttribute('role','note');
[['b',t[0]],['span',t[1]],['i',t[2]]].forEach(([k,v])=>{const n=document.createElement(k);n.textContent=v;card.append(n)});document.body.append(card);
const r=b.getBoundingClientRect();card.style.top=(r.bottom+scrollY+8)+'px';card.style.left=Math.max(10,Math.min(r.left+scrollX,scrollX+innerWidth-card.offsetWidth-16))+'px'});
document.addEventListener('keydown',e=>{if(e.key==='Escape')close();if(e.key==='Enter'&&e.target.matches&&e.target.matches('.word'))e.target.click()});
"""


class Html(str):
    """Text that is HTML already and must not be escaped again."""


def esc(value: Any) -> str:
    return value if isinstance(value, Html) else html.escape(str(value), quote=False)


# ---- Text ------------------------------------------------------------------------------------------------------------


def _words(text: str, lang: str) -> str:
    """{{key}} and {{key|shown}} open the glossary; [text](file), `code` and **bold** work as in Markdown."""

    def button(m: re.Match[str]) -> str:
        term = TERMS[m[1]]
        return f'<span class="word" role="button" tabindex="0" data-w="{m[1]}">{m[2] or (term.en if lang == "en" else term.zh)}</span>'

    def day_link(m: re.Match[str]) -> str:
        return f'<a href="../{folder_name(m[1])}/index.html">{refs(m[0], lang, None)}</a>'

    text = re.sub(r"\{\{[#^](\w+)\}\}", day_link, html.escape(text, quote=False))
    text = re.sub(r"\{\{([\w-]+)(?:\|([^}]*))?\}\}", button, text)
    text = re.sub(r"\[([^\]]+)\]\(([\w./#-]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)


def bi(en: str, zh: str) -> Html:
    return Html(f'<span lang="en">{_words(en, "en")}</span><span lang="zh-CN">{_words(zh, "zh")}</span>')


def sub(en: str, zh: str) -> Html:
    return Html(f"<h3>{bi(en, zh)}</h3>")


def dot(color: str, text: Any) -> Html:
    """A small colored dot in front of a word."""
    return Html(f'<span class="dot {color}"></span>{esc(text)}')


def verdict(right: bool, text: Any) -> Html:
    return dot("good" if right else "bad", text)


def join(*parts: Any) -> Html:
    return Html("".join(esc(p) for p in parts))


def two(left: Any, right: Any, wide_left: bool = False) -> Html:
    style = ' style="grid-template-columns:3fr 2fr"' if wide_left else ""
    return Html(f'<div class="two"{style}><div>{esc(left)}</div><div>{esc(right)}</div></div>')


def folded(title: Pair, content: Any) -> Html:
    return Html(f"<details><summary>{bi(*title)}</summary>{esc(content)}</details>")


def pre(text: str, marks: Sequence[tuple[str, str]] = ()) -> Html:
    """Text as it is. `marks` are pieces of it to point out: (piece, color). Longer pieces win."""
    if not marks:
        return Html(f"<pre>{esc(text)}</pre>")
    colors, out, at = dict(marks), [], 0
    for m in re.finditer("|".join(re.escape(p) for p in sorted(colors, key=len, reverse=True)), text):
        out += [esc(text[at : m.start()]), f'<mark class="{colors[m[0]]}">{esc(m[0])}</mark>']
        at = m.end()
    return Html("<pre>" + "".join(out) + esc(text[at:]) + "</pre>")


def record(data: Any) -> Html:
    return pre(json.dumps(data, ensure_ascii=False, indent=2))


def picture(path: Path, alt: str) -> Html:
    return Html(f'<img alt="{html.escape(alt)}" src="data:image/jpeg;base64,{base64.b64encode(path.read_bytes()).decode()}">')


def table(head: Sequence[Any], rows: Sequence[tuple[str, Sequence[Any]]]) -> Html:
    """Each row is (color, cells); the color shows as a thin edge on the left."""

    def cell(v: Any, tag: str = "td") -> str:
        parts = (re.findall(r"<span lang=[^>]*>(.*?)</span>(?=<span lang=|$)", v) if isinstance(v, Html) else []) or [str(v).replace("&nbsp;", " ")]
        seen = [re.sub(r"<[^>]+>", "", p) for p in parts]
        wide = max(sum(1 + (ord(c) > 0x2E7F) for c in s) for s in seen)  # a Chinese character is as wide as two letters
        return f"<{tag}{' class=n' if wide <= 24 else ''}>{esc(v)}</{tag}>"

    top = "".join(cell(h, "th") for h in head)
    body = "".join(f'<tr class="{color}">{"".join(map(cell, cells))}</tr>' for color, cells in rows)
    return Html(f'<div class="scroll"><table><tr>{top}</tr>{body}</table></div>')


# ---- Charts ----------------------------------------------------------------------------------------------------------


def bar(share: float, color: str = "", width: int = 260) -> Html:
    return Html(f'<span class="bar" style="width:{max(2, round(share * width))}px;background:{ACCENT[color]}"></span>')


def key(*items: tuple[str, Pair]) -> Html:
    """What the colors of the squares mean."""
    return Html('<p class="key">' + "".join(f'<span><i style="background:{SMALL[color]}"></i>{bi(*text)}</span>' for color, text in items) + "</p>")


def squares(rows: Sequence[tuple[Any, Sequence[str], Any]], per_line: int = 50) -> Html:
    """One small square per case; each row is (label, colors, what comes behind). Long rows wrap."""
    out = []
    for label, colors, after in rows:
        lines = -(-len(colors) // per_line)
        rects = "".join(f'<rect x="{13 * (i % per_line)}" y="{13 * (i // per_line)}" width="9" height="9" rx="2" fill="{SMALL[c]}"/>' for i, c in enumerate(colors))
        svg = f'<svg viewBox="0 0 {13 * per_line} {13 * lines}" role="img" style="width:100%;max-width:{13 * per_line}px;height:auto;display:block;margin-top:6px">{rects}</svg>'
        out.append(f'<tr><td>{esc(label)}</td><td style="width:66%">{svg}</td><td class="n">{esc(after)}</td></tr>')
    return Html(f'<div class="scroll"><table>{"".join(out)}</table></div>')


def dots(points: Sequence[tuple[float, float, str, str]], x_label: Pair, y_label: Pair, x_max: float, line: Sequence[tuple[float, float]] = ()) -> Html:
    """A scatter chart: (x, share from 0 to 1, color, text on hover). `line` joins the best points."""
    w, h, left, bottom = 1000, 430, 60, 46
    fx = lambda x: left + (w - left - 16) * min(x, x_max) / x_max  # noqa: E731
    fy = lambda y: 12 + (h - bottom - 12) * (1 - y)  # noqa: E731
    out = [f'<svg viewBox="0 0 {w} {h}" role="img" style="width:100%;height:auto;font:15px system-ui">']
    out += [
        f'<line x1="{left}" x2="{w - 16}" y1="{fy(share):.0f}" y2="{fy(share):.0f}" stroke="#e9ecf1"/><text x="{left - 8}" y="{fy(share) + 5:.0f}" text-anchor="end" fill="#5b6675">{share:.0%}</text>'
        for share in (0, 0.25, 0.5, 0.75, 1)
    ]
    out += [f'<text x="{fx(x):.0f}" y="{h - bottom + 22}" text-anchor="middle" fill="#5b6675">{x}</text>' for x in range(int(x_max) + 1)]
    if line:
        out.append('<polyline fill="none" stroke="#5b6675" stroke-width="1.5" points="' + " ".join(f"{fx(x):.1f},{fy(y):.1f}" for x, y in line) + '"/>')
    out += [
        f'<circle cx="{fx(x):.1f}" cy="{fy(y):.1f}" r="{5.5 if c else 2.8}" fill="{ACCENT[c]}" {"stroke=white stroke-width=2" if c else "fill-opacity=0.55"}><title>{html.escape(t)}</title></circle>'
        for x, y, c, t in sorted(points, key=lambda p: bool(p[2]))
    ]
    for lang, i in (("en", 0), ("zh-CN", 1)):
        out.append(f'<text lang="{lang}" x="{w - 16}" y="{h - 4}" text-anchor="end" fill="#5b6675">{x_label[i]}</text><text lang="{lang}" x="{left + 8}" y="30" fill="#5b6675">{y_label[i]}</text>')
    return Html("".join(out) + "</svg>")


def ranges(rows: Sequence[tuple[float, float]], limit: float) -> Html:
    """Many 95% ranges under each other; those that miss zero are red."""
    w, step = 480, 9
    fx = lambda v: w / 2 + v / limit * (w / 2 - 8)  # noqa: E731
    h = step * len(rows) + 10
    out = [f'<svg viewBox="0 0 {w} {h}" role="img" style="width:100%;height:auto"><line x1="{w / 2}" x2="{w / 2}" y1="0" y2="{h}" stroke="#1d2430"/>']
    for n, (low, high) in enumerate(rows):
        color = ACCENT["bad"] if low > 0 or high < 0 else "#b9c4d3"
        out.append(f'<line x1="{fx(low):.1f}" x2="{fx(high):.1f}" y1="{step * n + 8}" y2="{step * n + 8}" stroke="{color}" stroke-width="2.5" stroke-linecap="round"/>')
    return Html("".join(out) + "</svg>")


def columns(values: Sequence[float], labels: Sequence[str], colors: Sequence[str] | None = None, form: str = "{:,.0f}", every: int = 1, height: int = 170, top: float | None = None) -> Html:
    """A column chart: thin bars from one baseline, the value above when there is room, a label below every n-th."""
    w, base, most = 1000, height - 24, (top or max(values)) or 1
    step = w / len(values)
    thick = min(24.0, 0.7 * step)
    out = [f'<svg viewBox="0 0 {w} {height}" role="img" style="width:100%;height:auto;font:13px system-ui"><line x1="0" x2="{w}" y1="{base}" y2="{base}" stroke="#cdd6e1"/>']
    for i, v in enumerate(values):
        h, middle = (base - 20) * v / most, (i + 0.5) * step
        r = min(3.0, thick / 2, h)
        shape = f"M{middle - thick / 2:.1f} {base}v{-(h - r):.1f}q0 {-r:.1f} {r:.1f} {-r:.1f}h{thick - 2 * r:.1f}q{r:.1f} 0 {r:.1f} {r:.1f}v{h - r:.1f}z"
        out.append(f'<path d="{shape}" fill="{ACCENT[colors[i] if colors else ""]}"><title>{html.escape(labels[i])}: {form.format(v)}</title></path>')
        if step > 34:
            out.append(f'<text x="{middle:.1f}" y="{base - h - 5:.1f}" text-anchor="middle" fill="#1d2430">{form.format(v)}</text>')
        if i % every == 0:
            out.append(f'<text x="{middle:.1f}" y="{height - 7}" text-anchor="middle" fill="#5b6675">{html.escape(labels[i])}</text>')
    return Html("".join(out) + "</svg>")


# ---- A model's answer, readable --------------------------------------------------------------------------------------


def _formula(text: str) -> str:
    """LaTeX as it appears in the answers, written on one line: \\frac{a}{b} becomes a / b."""
    for _ in range(3):
        text = re.sub(r"\\d?frac\{([^{}]*)\}\{([^{}]*)\}", lambda m: " / ".join(f"({p.strip()})" if re.search(r"\s[-+−]\s", p) else p.strip() for p in m.groups()), text)
        text = re.sub(r"\\(?:text|textbf|mathbf|mathrm|boxed|operatorname)\{([^{}]*)\}", r"\1", text)
    for tex, plain in (("\\times", "×"), ("\\approx", "≈"), ("\\cdot", "·"), ("\\div", "÷"), ("\\left", ""), ("\\right", ""), ("\\quad", "  ")):
        text = text.replace(tex, plain)
    for tex, plain in (("\\,", " "), ("\\;", " "), ("\\!", ""), ("\\%", "%"), ("\\$", "$"), ("\\\\", "\n"), ("&=", "=")):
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
        elif m := re.match(r">\s*(.*)", line):
            out.append(f'<p style="margin-left:18px;color:var(--soft)">{inline(m[1])}</p>' if m[1] else "")
        elif m := re.match(r"[-*•]\s+(.*)", line):
            out.append(f'<p style="margin:3px 0 3px 18px">• {inline(m[1])}</p>')
        else:
            out.append(f"<p>{inline(line)}</p>")
    close()
    return Html('<div class="paper">' + "".join(out) + "</div>" if box else "".join(out))


# ---- Pages -----------------------------------------------------------------------------------------------------------

Section = tuple[Pair, Pair, Html]


SITE = "https://xinglin-li.github.io/ai-agent-engineer-tutorial"
ABOUT = "A tutorial that simulates the job of an AI agent engineer: 20 workdays with real data, real code and real models. No graphics card, no API key."
ICON = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%230b5cad'/%3E"
    "%3Cpath d='M8 17l5 5 11-12' fill='none' stroke='white' stroke-width='3.5' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E"
)


def shared(path: Path, title: str, about: str) -> str:
    """What a chat program or a social network shows when somebody shares the link."""
    lines = {"og:type": "website", "og:title": title, "og:description": about, "og:url": f"{SITE}/days/{path.relative_to(DAYS).as_posix()}", "og:image": f"{SITE}/docs/images/social.png"}
    tags = "".join(f'<meta property="{name}" content="{html.escape(text)}">' for name, text in lines.items())
    return f'<meta name="description" content="{html.escape(about)}">{tags}<meta name="twitter:card" content="summary_large_image"><link rel="icon" href="{ICON}">'


def shell(path: Path, title: Pair, body: str, links: str, about: str = ABOUT) -> None:
    """The frame of every page: top line, language button, glossary cards. Only the words a page uses travel with it."""
    if path.parent == DAYS:  # links to days are written for the pages one folder down
        body = body.replace('href="../', 'href="')
    used = sorted(set(re.findall(r'data-w="([\w-]+)"', body)))
    words = {k: {lang: [refs(x, lang, None) for x in texts] for lang, texts in (("en", (t.en, t.means_en, t.example_en)), ("zh", (t.zh, t.means_zh, t.example_zh)))} for k in used for t in [TERMS[k]]}
    text = (
        f'<!doctype html>\n<html lang="en" data-lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{html.escape(title[0])}</title>{shared(path, title[0], about)}<style>{CSS}</style></head>\n"
        f'<body data-en="{html.escape(title[0])}" data-zh="{html.escape(title[1])}">\n<header><div>{links}<span class="space"></span>'
        f'<button id="lang"><span lang="en">中文</span><span lang="zh-CN">English</span></button></div></header>\n<main>\n{body}\n</main>\n'
        f"<script>const WORDS={json.dumps(words, ensure_ascii=False)};{JS}</script></body></html>\n"
    )
    path.write_text(text, encoding="utf-8", newline="\n")


def data_page(day: Day, links: str, intro: Pair, sections: Sequence[Section]) -> Path:
    head = (
        f"<h1>{bi(f'Day {day.number}: the data', f'第 {day.number} 天：数据')} · {bi(*day.title)}</h1><p>{bi(*intro)}</p>"
        f'<div class="real">{bi("**Real or invented?** " + day.real[0] + ".", "**哪些是真的？** " + day.real[1] + "。")}</div>'
    )
    body = "".join(f"<h2>{n}. {bi(*title)}</h2><p>{bi(*text)}</p>{content}" for n, (title, text, content) in enumerate(sections, 1))
    path = day.folder / "data.html"
    shell(path, (f"Day {day.number}: the data · {day.title[0]}", f"第 {day.number} 天：数据 · {day.title[1]}"), head + body, links, day.goal[0])
    return path


def glossary_page() -> Path:
    parts = [
        f"<h1>{bi('Glossary', '名词表')}</h1><p>{bi('Every technical word of the tutorial in plain language, with an example from this project.', '教程里用到的每个技术词，用大白话解释，再配一个这个项目里的例子。')}</p>",
        '<p><input id="find" type="search" aria-label="search" placeholder="Search / 搜索"></p>',
    ]
    for group, (en, zh) in GROUPS.items():
        parts.append(f"<section><h2>{bi(en, zh)}</h2><dl>")
        parts += [
            f'<div class="term" id="{t.key}"><dt>{bi(t.en, t.zh)}</dt><dd>{bi(t.means_en, t.means_zh)}</dd><dd class="ex">{bi("Example: " + t.example_en, "例：" + t.example_zh)}</dd></div>'
            for t in TERMS.values()
            if t.group == group
        ]
        parts.append("</dl></section>")
    parts.append(
        "<script>document.getElementById('find').oninput=e=>{const q=e.target.value.toLowerCase();document.querySelectorAll('.term').forEach(t=>t.hidden=!t.textContent.toLowerCase().includes(q));"
        "document.querySelectorAll('section').forEach(s=>s.hidden=![...s.querySelectorAll('.term')].some(t=>!t.hidden))}</script>"
    )
    path = DAYS / "glossary.html"
    shell(path, ("Glossary", "名词表"), "".join(parts), f'<a href="index.html">{bi("All days", "全部日程")}</a><a href="cards.html">{bi("Know by heart", "必背卡片")}</a>')
    return path
