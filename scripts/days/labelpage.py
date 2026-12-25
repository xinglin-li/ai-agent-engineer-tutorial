"""The page on which a reader labels the fifty answers of the day `be_the_judge`. It saves `labels.json` for the notebook.

The page must not give anything away: neither the model that wrote an answer nor the judge's verdict is in its source.
"""

from __future__ import annotations

import json

from kit import Day
from pagekit import bi, readable, shell

STYLE = """<style>
.item{display:none} .item.on{display:block} .bar1{position:sticky;top:52px;background:var(--bg);border-bottom:1px solid var(--line);padding:10px 0;display:flex;gap:10px;flex-wrap:wrap;align-items:center;z-index:3}
.bar1 button,.go button{font:inherit;padding:7px 18px;border:1px solid var(--edge);border-radius:8px;background:var(--bg);cursor:pointer} .bar1 button.sel{outline:2px solid var(--blue);font-weight:600}
.bar1 .sel.r{outline-color:var(--good)} .bar1 .sel.f{outline-color:var(--bad)} .bar1 .sel.u{outline-color:var(--look)} textarea{font:inherit;width:100%;min-height:64px;border:1px solid var(--edge);border-radius:8px;padding:8px 12px}
.q{font-size:18px;font-weight:600} .q p{max-width:none} .dots{display:flex;flex-wrap:wrap;gap:4px} .dots i{width:14px;height:14px;border-radius:3px;background:var(--p-plain);cursor:pointer} .dots i.right{background:var(--u-good)} .dots i.wrong{background:var(--bad)}
.dots i.unsure{background:var(--look)} .dots i.now{outline:2px solid var(--ink)}
</style>"""

SCRIPT = """<script>
const items=[...document.querySelectorAll('.item')], ids=items.map(x=>x.id); let at=0, labels={};
try{labels=JSON.parse(localStorage.getItem('labels')||'{}')}catch(e){}
const keep=()=>{try{localStorage.setItem('labels',JSON.stringify(labels))}catch(e){}};
const dots=document.querySelector('.dots'); ids.forEach((id,i)=>{const d=document.createElement('i');d.title=id;d.onclick=()=>show(i);dots.append(d)});
function show(i){at=Math.max(0,Math.min(ids.length-1,i));items.forEach((x,k)=>x.classList.toggle('on',k===at));paint();document.getElementById('why').value=(labels[ids[at]]||{}).why||'';scrollTo(0,0)}
function paint(){const l=labels[ids[at]]||{};document.querySelectorAll('.bar1 [data-v]').forEach(b=>b.classList.toggle('sel',b.dataset.v===l.v));
[...dots.children].forEach((d,k)=>{d.className=((labels[ids[k]]||{}).v||'')+(k===at?' now':'')});document.getElementById('n').textContent=Object.values(labels).filter(x=>x.v).length+' / '+ids.length;document.getElementById('id').textContent=ids[at]}
function mark(v){labels[ids[at]]={v,why:document.getElementById('why').value};keep();paint()}
document.querySelectorAll('.bar1 [data-v]').forEach(b=>b.onclick=()=>mark(b.dataset.v));
document.getElementById('why').oninput=e=>{const l=labels[ids[at]]||{};labels[ids[at]]={...l,why:e.target.value};keep()};
document.getElementById('back').onclick=()=>show(at-1);document.getElementById('next').onclick=()=>show(at+1);
document.addEventListener('keydown',e=>{if(e.target.tagName==='TEXTAREA'||e.ctrlKey||e.metaKey||e.altKey)return;const v={1:'right',2:'wrong',3:'unsure'}[e.key];if(v)mark(v);if(e.key==='ArrowRight')show(at+1);if(e.key==='ArrowLeft')show(at-1)});
document.getElementById('save').onclick=()=>{const out=Object.fromEntries(Object.entries(labels).filter(([k,x])=>x.v&&ids.includes(k)));const a=document.createElement('a');
a.href=URL.createObjectURL(new Blob([JSON.stringify(out,null,1)],{type:'application/json'}));a.download='labels.json';a.click()};
show(Math.max(0,ids.findIndex(id=>!(labels[id]||{}).v)));
</script>"""


def label_page(day: Day) -> None:
    items = json.loads((day.folder.parent / "data" / "answers_to_label.json").read_text(encoding="utf-8"))["items"]
    shortest = min(items, key=lambda x: len(x["question"] + x["reference"] + x["answer"]))  # to begin with; the others keep their order
    cards = "".join(
        f'<section class="item" id="{x["id"]}"><div class="q">{readable(x["question"], box=False)}</div><div class="two"><div><h3>{bi("reference answer", "参考答案")}</h3>{readable(x["reference"])}</div>'
        f"<div><h3>{bi('answer to judge', '要你判的回答')}</h3>{readable(x['answer'])}</div></div></section>"
        for x in [shortest, *(x for x in items if x is not shortest)]
    )
    body = (
        f"{STYLE}<h1>{bi('50 answers for you to judge', '50 个回答，由你来判')}</h1>"
        f"<p>{bi('Does the answer reach the same result as the reference, for the right company and period? Another form of the same number is fine (0.32 and 32%). Extra facts do not matter. If you cannot tell, say so.', '这个回答和参考答案的结论一样吗？公司对不对，时间对不对？同一个数换个写法没关系（0.32 和 32%）。多写了别的内容也不要紧。拿不准就选“拿不准”。')}</p>"
        f'<div class="bar1"><b id="id"></b><button class="r" data-v="right"><span class="dot good"></span>1 · {bi("right", "对")}</button><button class="f" data-v="wrong"><span class="dot bad"></span>2 · {bi("wrong", "错")}</button><button class="u" data-v="unsure"><span class="dot look"></span>3 · {bi("cannot tell", "拿不准")}</button>'
        f'<span id="n"></span><span class="space" style="flex:1"></span><button id="back" aria-label="back">←</button><button id="next" aria-label="next">→</button><button id="save">{bi("save labels.json", "保存 labels.json")}</button></div>'
        f'<div class="dots" style="margin:12px 0"></div>{cards}<h3>{bi("why? (one line, for yourself)", "为什么？（一句话，写给自己）")}</h3><textarea id="why"></textarea>'
        f"<p>{bi('Keys: 1, 2, 3 to judge, arrow keys to move. Your labels stay in this browser. The notebook looks for the saved file in your Downloads.', '按键：1、2、3 判对错，左右方向键翻页。标签留在这个浏览器里。存下来的文件，notebook 会去“下载”文件夹里找。')}</p>{SCRIPT}"
    )
    back = f'<p><a href="index.html">← {bi(f"Day {day.number}", f"第 {day.number} 天")}</a></p>'
    shell(day.folder / "label.html", ("50 answers for you to judge", "50 个回答，由你来判"), back + body, "index")
