"""Builds the data pages: plain HTML files that show the records behind a day, in English and Chinese on one page.

A page needs nothing but a browser. A button switches the language, and every glossary word opens a short explanation.

Color is an accent here, never a surface: a row gets a thin edge, a figure a mark, a case one small square. "good", "bad",
"look" and "other" name the four accents.
"""

from __future__ import annotations

import html
import json
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from glossary import GROUPS, TERMS
from kit import DAYS, REPO, SITE, Day, Pair, folder_name, refs

ACCENT = {"good": "var(--good)", "bad": "var(--bad)", "look": "var(--look)", "other": "var(--other)", "": "var(--plain)"}  # edges, dots, bars
SMALL = {name: f"var(--p-{name or 'plain'})" for name in ACCENT}  # squares: the normal case is pale, so that the exceptions stand out

CSS = """
:root{--bg:#fff;--panel:#fafbfc;--ink:#1d2430;--soft:#5b6675;--line:#e4e8ee;--edge:#b9c6d6;--blue:#0b5cad;--on-blue:#fff;--good:#2e8b57;--bad:#cf4437;--look:#dfae0a;--other:#2f7bd0;--plain:#8fa3bb;
--p-good:#c3dccb;--p-bad:#d8685a;--p-look:#ecc24a;--p-other:#6f9fd8;--p-plain:#e3e7ed;--u-good:#8fc4a5;--t-bad:#a5281d;--shade:#1d243022;--gone:#b3372b;--new:#1f7a46;
--c-word:#0b5cad;--c-text:#8a4b12;--c-note:#5f7a68;--c-number:#7a4fb5;--c-name:#0f6b6b}
:root[data-theme=dark]{--bg:#11161d;--panel:#171e27;--ink:#dfe5ec;--soft:#98a5b5;--line:#27303c;--edge:#465365;--blue:#79b2ee;--on-blue:#0d1520;--good:#58b983;--bad:#ef7a6d;--look:#e0b63c;--other:#6ea8ea;--plain:#62748a;
--p-good:#2f5a42;--p-bad:#c95d50;--p-look:#c39a2c;--p-other:#4777ad;--p-plain:#2b3542;--u-good:#4c8f69;--t-bad:#f59d92;--shade:#00000088;--gone:#f0897d;--new:#6fc795;
--c-word:#79b2ee;--c-text:#dba777;--c-note:#8aa896;--c-number:#b99be6;--c-name:#63bdbd}
*{box-sizing:border-box} html{scroll-padding-top:76px} html[data-lang=en] [lang=zh-CN],html[data-lang=zh] [lang=en]{display:none!important}
body{margin:0;font:16px/1.65 "Segoe UI",system-ui,"PingFang SC","Microsoft YaHei",sans-serif;color:var(--ink);background:var(--bg)}
header,.tabs,footer{background:var(--bg)} header{position:sticky;top:0;z-index:5;border-bottom:1px solid var(--line)} .wide header{position:static}
header>div,.tabs>div,footer>div{max-width:1160px;margin:0 auto;padding:10px 20px;display:flex;gap:8px 20px;align-items:center} .wide header>div,.wide .tabs>div,.wide footer>div{max-width:1260px}
header a,footer a{color:var(--blue);text-decoration:none} header a:hover,footer a:hover{text-decoration:underline} header .brand{font-weight:700;color:var(--ink);display:flex;gap:9px;align-items:center;white-space:nowrap} header .brand svg{width:22px;height:22px}
header nav{display:flex;gap:18px;flex:1;white-space:nowrap;overflow-x:auto;scrollbar-width:none} header nav a.on{color:var(--ink);font-weight:600}
button{font:inherit;color:var(--blue);background:var(--bg);cursor:pointer} header button,header .star{padding:4px 12px;border:1px solid var(--edge);border-radius:7px;line-height:1.5;white-space:nowrap}
footer{border-top:1px solid var(--line);color:var(--soft);font-size:14px} footer>div{padding:22px 20px 34px;flex-wrap:wrap;gap:6px 26px}
main{max-width:1160px;margin:0 auto;padding:26px 20px 80px} .wide main{max-width:1260px} a{color:var(--blue)}
h1{font-size:28px;line-height:1.3;margin:0 0 8px} h2{font-size:21px;margin:56px 0 8px} h3{font-size:15px;margin:16px 0 6px;color:var(--soft)}
p{margin:8px 0;max-width:80ch} code{font:0.92em Consolas,Menlo,monospace} .real{border-left:2px solid var(--edge);padding:2px 0 2px 16px;margin:18px 0;max-width:80ch;color:var(--soft)}
pre{margin:8px 0;padding:12px 16px;border:1px solid var(--line);border-radius:8px;font:13px/1.6 Consolas,Menlo,monospace;white-space:pre-wrap;overflow-wrap:anywhere}
.scroll{overflow-x:auto} table{border-collapse:collapse;width:100%;font-size:14px;margin:10px 0}
th,td{border-bottom:1px solid var(--line);padding:8px 12px;text-align:left;vertical-align:top;overflow-wrap:anywhere;white-space:pre-line}
th{border-bottom:1px solid var(--edge);font-weight:600;color:var(--soft)} td.n,th.n{white-space:nowrap}
tr.good td:first-child{box-shadow:inset 3px 0 0 var(--good)} tr.bad td:first-child{box-shadow:inset 3px 0 0 var(--bad)}
tr.look td:first-child{box-shadow:inset 3px 0 0 var(--look)} tr.other td:first-child{box-shadow:inset 3px 0 0 var(--other)}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:7px;background:var(--edge)} .dot.good{background:var(--good)} .dot.bad{background:var(--bad)} .dot.look{background:var(--look)} .dot.other{background:var(--other)}
.key{color:var(--soft);font-size:14px} .key i{display:inline-block;width:10px;height:10px;border-radius:2px;margin:0 6px 0 0} .key>span{display:inline-block;margin-right:26px}
mark{color:inherit;background:none} mark.good{border-bottom:2px solid var(--u-good)} mark.bad{color:var(--t-bad);border-bottom:2px solid var(--bad);font-weight:700} mark.look{border-bottom:2px solid var(--look);font-weight:700}
.two{display:grid;grid-template-columns:1fr 1fr;gap:26px} .two>div{min-width:0} main img{width:100%;border:1px solid var(--line);border-radius:6px;display:block}
.bar{display:inline-block;height:8px;border-radius:0 3px 3px 0;vertical-align:middle}
.word{border-bottom:1px dotted var(--blue);cursor:pointer}
#card{position:absolute;z-index:9;max-width:360px;background:var(--bg);border:1px solid var(--edge);border-radius:10px;box-shadow:0 8px 28px var(--shade);padding:14px 16px;font-size:15px}
#card b{display:block;margin-bottom:4px} #card i{display:block;margin-top:8px;color:var(--soft);font-style:normal;font-size:14px}
input{font:inherit;padding:8px 12px;width:min(420px,100%);border:1px solid var(--edge);border-radius:8px;background:var(--bg);color:var(--ink)}
.paper{border:1px solid var(--line);border-radius:8px;padding:6px 16px;font-size:15px;overflow-wrap:anywhere} .paper p{margin:7px 0}
dt{font-weight:600;margin-top:18px} dd{margin:2px 0 0;max-width:80ch} dd.ex{color:var(--soft)} summary{cursor:pointer;color:var(--blue)}
.big{display:inline-block;font:inherit;padding:10px 22px;border:1px solid var(--blue);border-radius:9px;background:var(--bg);color:var(--blue);cursor:pointer;text-decoration:none} .big.first{background:var(--blue);color:var(--on-blue);font-weight:600} .big:hover{text-decoration:underline}
.tabs{position:sticky;top:0;z-index:4;border-bottom:1px solid var(--line)} .tabs>div{padding-top:0;padding-bottom:0;gap:4px} .tabs a{color:var(--soft);text-decoration:none;padding:13px 14px 11px;border-bottom:3px solid transparent;white-space:nowrap} .tabs a:hover{color:var(--ink)}
.tabs a.on{color:var(--ink);font-weight:600;border-color:var(--blue)} .tabs a.data{color:var(--blue);font-weight:600} .tabs a.data.on{color:var(--ink)} .tabs svg{width:17px;height:17px;vertical-align:-3px;margin-right:7px} .tabs .space{flex:1}
.peek{position:relative;height:230px;overflow:hidden;border:1px solid var(--line);border-radius:10px;background:var(--bg)} .peek>div{transform:scale(.7);transform-origin:0 0;width:142.8%;padding:12px 20px;pointer-events:none} .peek:after{content:"";position:absolute;inset:60% 0 0;background:linear-gradient(transparent,var(--bg))}
.invite{border:1px solid var(--edge);border-radius:12px;padding:20px 24px 22px;margin:34px 0 0;position:relative;display:grid;grid-template-columns:minmax(0,5fr) minmax(0,6fr);gap:10px 34px;align-items:center} .invite h2,.invite h3{margin:0;font-size:19px;color:var(--ink)} .invite ol{margin:8px 0 16px;padding-left:22px} .invite li{margin:3px 0} .invite p{margin:4px 0 0} .invite small{color:var(--soft)}
@media(max-width:700px){td.w{min-width:210px} td.m{min-width:120px}} @media(max-width:900px){.two,.invite{grid-template-columns:minmax(0,1fr)!important} .peek{height:190px} h1{font-size:23px} header>div{flex-wrap:wrap} header nav{order:9;flex-basis:100%} header .space{flex:1} .tabs>div{overflow-x:auto;scrollbar-width:none;padding-left:8px} html{scroll-padding-top:64px}}
@media(max-width:560px){header>div{gap:9px 10px;padding:9px 16px} header button,header .star{padding:3px 9px} .tabs a{padding:12px 10px 10px} .tabs a small{display:none} main{padding-left:16px;padding-right:16px}}
@media print{header,.tabs,footer,.tools{display:none!important}}
"""
JS = """
const root=document.documentElement, set=l=>{root.dataset.lang=l;root.lang=l==='zh'?'zh-CN':'en';try{localStorage.setItem('lang',l)}catch(e){}
document.title=document.body.dataset[l]||document.title};
let l=new URLSearchParams(location.search).get('lang');try{l=l||localStorage.getItem('lang')}catch(e){}
set(l||(navigator.language.startsWith('zh')?'zh':'en'));
document.getElementById('lang').onclick=()=>{close();set(root.dataset.lang==='zh'?'en':'zh')};
document.getElementById('theme').onclick=()=>{const t=root.dataset.theme==='dark'?'light':'dark';root.dataset.theme=t;try{localStorage.setItem('theme',t)}catch(e){}};
let card=null;function close(){if(card){card.remove();card=null}}
document.addEventListener('click',e=>{const b=e.target.closest('.word');const again=card&&b&&card.dataset.w===b.dataset.w+b.offsetTop;
if(card&&!e.target.closest('#card'))close();if(!b||again)return;const t=WORDS[b.dataset.w][root.dataset.lang];
card=document.createElement('div');card.id='card';card.dataset.w=b.dataset.w+b.offsetTop;card.setAttribute('role','note');
[['b',t[0]],['span',t[1]],['i',t[2]]].forEach(([k,v])=>{const n=document.createElement(k);n.textContent=v;card.append(n)});document.body.append(card);
const r=b.getBoundingClientRect();card.style.top=(r.bottom+scrollY+8)+'px';card.style.left=Math.max(10,Math.min(r.left+scrollX,scrollX+innerWidth-card.offsetWidth-16))+'px'});
document.addEventListener('keydown',e=>{if(e.key==='Escape')close();if(e.key==='Enter'&&e.target.matches&&e.target.matches('.word'))e.target.click()});
"""
# Before anything is drawn: the reader's choice, or else what the computer is set to.
THEME = "<script>try{document.documentElement.dataset.theme=localStorage.getItem('theme')||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light')}catch(e){}</script>"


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


NEAR = '<img src="'  # a picture that lies beside its page


def picture(path: Path, alt: str) -> Html:
    return Html(f'{NEAR}{path.name}" alt="{html.escape(alt)}">')


def table(head: Sequence[Any], rows: Sequence[tuple[str, Sequence[Any]]]) -> Html:
    """Each row is (color, cells); the color shows as a thin edge on the left."""

    def cell(v: Any, tag: str = "td") -> str:
        parts = (re.findall(r"<span lang=[^>]*>(.*?)</span>(?=<span lang=|$)", v) if isinstance(v, Html) else []) or [str(v).replace("&nbsp;", " ")]
        seen = [re.sub(r"<[^>]+>", "", p) for p in parts]
        wide = max(sum(1 + (ord(c) > 0x2E7F) for c in s) for s in seen)  # a Chinese character is as wide as two letters
        size = " class=n" if wide <= 24 else " class=w" if wide > 70 else " class=m"  # short, long, in between: long ones keep some width on a phone
        return f"<{tag}{size}>{esc(v)}</{tag}>"

    top = "".join(cell(h, "th") for h in head)
    body = "".join(f'<tr class="{color}">{"".join(map(cell, cells))}</tr>' for color, cells in rows)
    if not rows:
        body = f'<tr><td colspan="{len(head)}">{bi("none", "一条也没有")}</td></tr>'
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
        f'<line x1="{left}" x2="{w - 16}" y1="{fy(share):.0f}" y2="{fy(share):.0f}" stroke="var(--line)"/><text x="{left - 8}" y="{fy(share) + 5:.0f}" text-anchor="end" fill="var(--soft)">{share:.0%}</text>'
        for share in (0, 0.25, 0.5, 0.75, 1)
    ]
    out += [f'<text x="{fx(x):.0f}" y="{h - bottom + 22}" text-anchor="middle" fill="var(--soft)">{x}</text>' for x in range(int(x_max) + 1)]
    if line:
        out.append('<polyline fill="none" stroke="var(--soft)" stroke-width="1.5" points="' + " ".join(f"{fx(x):.1f},{fy(y):.1f}" for x, y in line) + '"/>')
    out += [
        f'<circle cx="{fx(x):.1f}" cy="{fy(y):.1f}" r="{5.5 if c else 2.8}" fill="{ACCENT[c]}" {"stroke=var(--bg) stroke-width=2" if c else "fill-opacity=0.55"}><title>{html.escape(t)}</title></circle>'
        for x, y, c, t in sorted(points, key=lambda p: bool(p[2]))
    ]
    for lang, i in (("en", 0), ("zh-CN", 1)):
        out.append(
            f'<text lang="{lang}" x="{w - 16}" y="{h - 4}" text-anchor="end" fill="var(--soft)">{x_label[i]}</text><text lang="{lang}" x="{left + 8}" y="30" fill="var(--soft)">{y_label[i]}</text>'
        )
    return Html("".join(out) + "</svg>")


def ranges(rows: Sequence[tuple[float, float]], limit: float) -> Html:
    """Many 95% ranges under each other; those that miss zero are red."""
    w, step = 480, 9
    fx = lambda v: w / 2 + v / limit * (w / 2 - 8)  # noqa: E731
    h = step * len(rows) + 10
    out = [f'<svg viewBox="0 0 {w} {h}" role="img" style="width:100%;height:auto"><line x1="{w / 2}" x2="{w / 2}" y1="0" y2="{h}" stroke="var(--ink)"/>']
    for n, (low, high) in enumerate(rows):
        color = ACCENT["bad"] if low > 0 or high < 0 else "var(--edge)"
        out.append(f'<line x1="{fx(low):.1f}" x2="{fx(high):.1f}" y1="{step * n + 8}" y2="{step * n + 8}" stroke="{color}" stroke-width="2.5" stroke-linecap="round"/>')
    return Html("".join(out) + "</svg>")


def columns(values: Sequence[float], labels: Sequence[str], colors: Sequence[str] | None = None, form: str = "{:,.0f}", every: int = 1, height: int = 170, top: float | None = None) -> Html:
    """A column chart: thin bars from one baseline, the value above when there is room, a label below every n-th."""
    w, base, most = 1000, height - 24, (top or max(values)) or 1
    step = w / len(values)
    thick = min(24.0, 0.7 * step)
    out = [f'<svg viewBox="0 0 {w} {height}" role="img" style="width:100%;height:auto;font:13px system-ui"><line x1="0" x2="{w}" y1="{base}" y2="{base}" stroke="var(--edge)"/>']
    for i, v in enumerate(values):
        h, middle = (base - 20) * v / most, (i + 0.5) * step
        r = min(3.0, thick / 2, h)
        shape = f"M{middle - thick / 2:.1f} {base}v{-(h - r):.1f}q0 {-r:.1f} {r:.1f} {-r:.1f}h{thick - 2 * r:.1f}q{r:.1f} 0 {r:.1f} {r:.1f}v{h - r:.1f}z"
        out.append(f'<path d="{shape}" fill="{ACCENT[colors[i] if colors else ""]}"><title>{html.escape(labels[i])}: {form.format(v)}</title></path>')
        if step > 34:
            out.append(f'<text x="{middle:.1f}" y="{base - h - 5:.1f}" text-anchor="middle" fill="var(--ink)">{form.format(v)}</text>')
        if i % every == 0:
            out.append(f'<text x="{middle:.1f}" y="{height - 7}" text-anchor="middle" fill="var(--soft)">{html.escape(labels[i])}</text>')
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


ABOUT = "A tutorial that simulates the job of an AI agent engineer: 25 workdays with real data, real code and real models. No graphics card, no API key."
ICON = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%230b5cad'/%3E"
    "%3Cpath d='M8 17l5 5 11-12' fill='none' stroke='white' stroke-width='3.5' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E"
)


def shared(path: Path, title: str, about: str) -> str:
    """What a chat program or a social network shows when somebody shares the link."""
    lines = {"og:type": "website", "og:title": title, "og:description": about, "og:url": f"{SITE}/days/{path.relative_to(DAYS).as_posix()}", "og:image": f"{SITE}/docs/images/social.png"}
    tags = "".join(f'<meta property="{name}" content="{html.escape(text)}">' for name, text in lines.items())
    return f'<meta name="description" content="{html.escape(about)}">{tags}<meta name="twitter:card" content="summary_large_image"><link rel="icon" href="{ICON}">'


MENU: tuple[tuple[str, Pair], ...] = (
    ("index", ("The days", "全部日程")),
    ("real_data", ("Real data", "真实数据")),
    ("decisions", ("Decisions", "全部决定")),
    ("cards", ("Cards", "必背卡片")),
    ("stories", ("Interview questions", "面试问题")),
    ("glossary", ("Words", "名词表")),
    ("experiments", ("Experiments", "大实验")),
)
GITHUB = f"https://github.com/xinglin-li/{REPO}"
MARK = '<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="7" fill="var(--blue)"/><path d="M8 17l5 5 11-12" fill="none" stroke="var(--on-blue)" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/></svg>'
FOOT = (
    f'<span>{{by}} <a href="https://github.com/xinglin-li">Xinglin Li</a> · <a href="https://www.linkedin.com/in/xinglin-li">LinkedIn</a></span><a href="{GITHUB}">★ {{star}}</a>'
    f'<a href="{GITHUB}/issues/new/choose">{{tell}}</a><a href="{{up}}python.html">{{python}}</a><span>{{no}}</span>'
)


def _menu(up: str, here: str) -> str:
    """The same line at the top of every page. `here` is the part of the website that the page belongs to."""
    links = "".join(f'<a{" class=on" if name == here else ""} href="{up}{name}.html">{bi(*text)}</a>' for name, text in MENU)
    brand = f'<a class="brand" href="{up}index.html">{MARK}<span>{bi("First month", "第一个月")}</span></a>'
    theme = f'<button id="theme" title="{html.escape("light or dark / 浅色或深色")}" aria-label="light or dark">◐</button>'
    lang = '<button id="lang"><span lang="en">中文</span><span lang="zh-CN">English</span></button>'
    return f'<header><div>{brand}<nav>{links}</nav><span class="space"></span><a class="star" href="{GITHUB}">★ GitHub</a>{theme}{lang}</div></header>'


def _foot(up: str) -> str:
    return FOOT.format(
        up=up,
        by=bi("Made by", "作者"),
        star=bi("Worth your time? Give it a star", "觉得有用，就给个 star"),
        tell=bi("Something wrong, or hard to understand? Tell us", "有错，或者哪里没看懂？告诉我们"),
        python=bi("Python notes", "Python 小抄"),
        no=bi("Nothing here is investment advice.", "这里的内容都不是投资建议。"),
    )


def shell(path: Path, title: Pair, body: str, here: str, about: str = ABOUT, tabs: str = "") -> None:
    """The frame of every page: the menu, the foot, the glossary cards. Only the words a page uses travel with it.

    `tabs` is a second line that stays in view while the page is read; then the menu scrolls away.
    """
    up = "../" * (len(path.relative_to(DAYS).parts) - 1)
    if not up:  # links to days are written for the pages one folder down
        body = body.replace('href="../', 'href="')
    used = sorted(set(re.findall(r'data-w="([\w-]+)"', body)))
    words = {k: {lang: [refs(x, lang, None) for x in texts] for lang, texts in (("en", (t.en, t.means_en, t.example_en)), ("zh", (t.zh, t.means_zh, t.example_zh)))} for k in used for t in [TERMS[k]]}
    text = (
        f'<!doctype html>\n<html lang="en" data-lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{html.escape(title[0])}</title>{shared(path, title[0], about)}{THEME}<style>{CSS}</style></head>\n"
        f'<body{" class=wide" if tabs else ""} data-en="{html.escape(title[0])}" data-zh="{html.escape(title[1])}">\n{_menu(up, here)}\n{tabs}<main>\n{body}\n</main>\n'
        f"<footer><div>{_foot(up)}</div></footer>\n<script>const WORDS={json.dumps(words, ensure_ascii=False)};{JS}</script></body></html>\n"
    )
    path.write_text(text, encoding="utf-8", newline="\n")


# ---- A day and its data ------------------------------------------------------------------------------------------------

LENS = '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5L21 21"/></svg>'


def day_tabs(day: Day, before: Day | None, after: Day | None, here: str, views: int) -> str:
    """The line that stays in view on a day's two pages: the day, its data, and the neighbours."""
    page = "data" if here == "data" else "index"
    step = lambda d, text: f'<a href="../{d.folder.name}/{page}.html" title="{html.escape(d.title[0])}">{text}</a>'  # noqa: E731
    seen = bi(f"{views} views", f"{views} 处")
    return (
        '<div class="tabs"><div>'
        f'<a{" class=on" if here == "day" else ""} href="index.html">{bi(f"Day {day.number}", f"第 {day.number} 天")}</a>'
        f'<a class="data{" on" if here == "data" else ""}" href="data.html">{LENS}{bi("Today’s real data", "今天的真实数据")} <small>· {seen}</small></a><span class="space"></span>'
        f"{step(before, f'← {before.number}') if before else ''}{step(after, f'{after.number} →') if after else ''}</div></div>\n"
    )


def peek(content: str) -> Html:
    """A look at a piece of a data page, small and fading out. It cannot be clicked; the link beside it can."""
    still = re.sub(r"<(/?)a\b[^>]*>", r"<\1span>", re.sub(r' (?:id|role|tabindex|data-w)="[^"]*"', "", content))
    return Html(f'<div class="peek" aria-hidden="true"><div>{still}</div></div>')


def look(day: Day, intro: Pair, sections: Sequence[Section], shown: int, title: Pair, base: str = "", number: bool = False) -> Html:
    """An invitation to a data page: what is on it, and a glimpse. `shown` is the section for the glimpse, counted from 1."""
    items = "".join(f'<li><a href="{base}data.html#{n}">{bi(*head)}</a></li>' for n, (head, _, _) in enumerate(sections, 1))
    small, place = (f"<small>{bi(f'Day {day.number}', f'第 {day.number} 天')}</small>", f' id="day-{day.number}"') if number else ("", "")
    told = re.sub(r'href="([\w-]+\.html)', rf'href="{base}\1', bi(*intro))
    return Html(
        f'<section class="invite"{place}><div>{small}<h3>{bi(*title)}</h3><p>{told}</p><ol>{items}</ol><a class="big first" href="{base}data.html">{bi("Look at the data", "看真实数据")}</a></div>'
        f"{peek(sections[shown - 1][2].replace(NEAR, NEAR + base))}</section>"
    )


def data_page(day: Day, tabs: str, intro: Pair, sections: Sequence[Section], after: Day | None) -> Path:
    head = (
        f"<h1>{bi(f'Day {day.number}: the data', f'第 {day.number} 天：数据')} · {bi(*day.title)}</h1><p>{bi(*intro)}</p>"
        f'<div class="real">{bi("**Real or invented?** " + day.real[0] + ".", "**哪些是真的？** " + day.real[1] + "。")}</div>'
    )
    body = "".join(f'<h2 id="{n}">{n}. {bi(*title)}</h2><p>{bi(*text)}</p>{content}' for n, (title, text, content) in enumerate(sections, 1))
    onward = f'<a class="big" href="../{after.folder.name}/data.html">{bi(f"The data of day {after.number}", f"第 {after.number} 天的数据")}</a>' if after else ""
    end = f'<p class="onward"><a class="big first" href="index.html">{bi(f"Work through day {day.number}", f"开始做第 {day.number} 天")}</a> {onward} <a class="big" href="../real_data.html">{bi("All the data", "全部真实数据")}</a></p>'
    path = day.folder / "data.html"
    style = "<style>.onward{margin-top:60px;max-width:none;display:flex;flex-wrap:wrap;gap:12px}</style>"
    shell(path, (f"Day {day.number}: the data · {day.title[0]}", f"第 {day.number} 天：数据 · {day.title[1]}"), style + head + body + end, "real_data", day.goal[0], tabs)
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
    shell(path, ("Glossary", "名词表"), "".join(parts), "glossary")
    return path
