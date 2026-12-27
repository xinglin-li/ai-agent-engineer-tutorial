"""The decisions of the job, in the order in which the wheel meets them, and the page that shows them all: days/decisions.html.

Every decision has a day in which it is made with real numbers. Where that day has a box with buttons, the page also shows what the
reader chose there (kept in the browser) and what we did.
"""

from __future__ import annotations

import html
import math
from collections.abc import Sequence
from dataclasses import dataclass

from kit import DAYS, Day, Pair
from pagekit import Html, bi, shell

MLFLOW = "https://mlflow.org/docs/latest/genai/"
PHASES: tuple[Pair, ...] = (("Read", "读"), ("Measure", "量"), ("Repair", "修"), ("Decide", "定"), ("Watch", "盯"))


@dataclass(frozen=True)
class Stop:
    phase: int
    question: Pair
    called: Pair  # what people call it, for whoever wants to look it up or is asked about it
    days: tuple[str, ...]  # where it is made; the first is the main one
    key: str = ""  # the box with buttons there
    tool: tuple[str, str] = ("", "")  # what MLflow calls its tool for it, and the page of its documentation (read 2026-12-25)
    did: Pair = ("", "")  # what we did, where that is none of the choices in the box


STOPS = (
    Stop(0, ("Which conversations do you read?", "先读哪些对话？"), ("stratified sampling · weighting · precision and recall of a signal", "分层抽样 · 加权 · 信号的精确率和召回率"), ("sixty_out_of_five_thousand", "a_day_of_customers"), "which-sixty", tool=("Automatic Issue Detection", "eval-monitor/ai-insights/detect-issues/")),
    Stop(0, ("What do you repair first?", "先修什么？"), ("error analysis · expected cost", "错误分析 · 期望损失"), ("sixty_out_of_five_thousand", "read_the_failures_first"), "what-first"),
    Stop(1, ("Who decides what counts as correct?", "谁来定标准答案？"), ("answer key · labels · implicit feedback", "标准答案 · 标注 · 隐式反馈"), ("what_would_have_been_right",), "who-says", tool=("Annotation", "assessments/feedback/")),
    Stop(1, ("Which questions go into the exam?", "考哪些题？"), ("evaluation set · oversampling · contamination", "评估集 · 过采样 · 数据污染"), ("what_would_have_been_right",), "which-400", tool=("Evaluation Datasets", "datasets/")),
    Stop(1, ("When is an answer right?", "什么样的回答才算对？"), ("end state · grounding · reconciling numbers", "最终状态 · 有据可查 · 数字对账"), ("what_would_have_been_right", "did_it_make_that_up"), "one-dollar", tool=("Judges and Scorers", "eval-monitor/scorers/")),
    Stop(1, ("How reliable is the model grading the answers?", "模型评委的打分可靠吗？"), ("LLM judge · kappa · judge drift", "LLM 评委 · kappa · 评委漂移"), ("be_the_judge", "the_score_went_up"), tool=("Judge Alignment", "eval-monitor/scorers/llm-judge/alignment/")),
    Stop(2, ("Did it not find the page, or not understand it?", "是没找到那一页，还是没读懂？"), ("recall@k · oracle passages · reranking", "recall@k · 直接给原文的对照 · 重排"), ("is_the_answer_in_there", "finding_the_right_page", "ways_to_search"), tool=("RetrievalSufficiency, RetrievalGroundedness", "eval-monitor/scorers/llm-judge/predefined/")),
    Stop(2, ("Change the code, the instructions or the model?", "改代码、改提示词，还是训练模型？"), ("repair ladder (what to try first) · tool design · prompt optimization · fine-tuning", "先试哪种修法 · 工具设计 · 提示词优化 · 微调"), ("repair_the_code_or_train", "read_the_failures_first"), "your-bet", tool=("Optimize Prompts", "prompt-registry/optimize-prompts/"), did=("We bet on the tools, and then took something from each: instructions that a machine had written and a person had read, a simple order form, code for the sums, and a check behind the model.", "我们押的是工具，最后每样取了一点：机器写的、有人读过的提示词，下单的表格只留一格，算账交给代码，模型后面再加一道检查。")),
    Stop(2, ("Which conversations should we train on?", "哪些对话可以拿来训练？"), ("data curation · preference pairs (which answer is better?) · reward hacking (scoring well without doing the task)", "数据筛选与整理 · 偏好对（两个答案哪个更好） · 奖励作弊（拿了高分却没办对事）"), ("repair_the_code_or_train", "a_smaller_cheaper_model"), "which-pile"),
    Stop(2, ("Can it be cheaper without getting worse?", "能不能更便宜，又不变差？"), ("cost per finished task · quantization · routing", "每办成一件事的成本 · 量化 · 分流"), ("a_smaller_cheaper_model", "a_bad_day_at_the_provider"), tool=("AI Gateway", "governance/ai-gateway/")),
    Stop(3, ("Is the new version better, and for whom is it worse?", "新版真的更好吗？对谁反而更差？"), ("paired comparison · confidence interval · multiple testing", "配对比较 · 置信区间 · 多重检验"), ("who_still_has_to_look", "is_the_new_version_better", "a_bad_day_at_the_provider", "two_weeks_live"), "release-version-2", tool=("Comparing Evaluation Runs", "eval-monitor/comparing-evaluation-runs/")),
    Stop(3, ("Is it safe?", "安全吗？"), ("prompt injection · false blocks · rule of three", "提示词注入 · 误拦 · 3/n 法则"), ("instructions_in_a_filing", "who_still_has_to_look"), tool=("Guardrails", "governance/ai-gateway/guardrails/")),
    Stop(3, ("Which drafts need a second review?", "哪些草稿需要员工额外复核？"), ("calibration · threshold · human in the loop", "校准 · 阈值 · 人工把关"), ("who_still_has_to_look", "the_process_dies"), "who-looks"),
    Stop(4, ("Who gets it first, and does it help them?", "先给谁用？对他们真有帮助吗？"), ("canary · A/B test · sample ratio · CUPED", "灰度 · A/B 实验 · 样本比例检查 · CUPED"), ("two_weeks_live",), "who-gets-it", tool=("Traffic Routing", "governance/ai-gateway/traffic-routing-fallbacks/")),
    Stop(4, ("The numbers move. What has changed?", "数字动了，是什么变了？"), ("mix and rate · fixed questions · drift", "占比和比率 · 固定题 · 漂移"), ("more_customers_want_a_person", "two_weeks_live"), "roll-back", tool=("Automatic Evaluation", "eval-monitor/automatic-evaluations/")),
)  # fmt: skip

STYLE = """<style>
.ring{display:grid;grid-template-columns:minmax(0,430px) minmax(0,1fr);gap:0 44px;align-items:center;margin:8px 0 26px} .ring svg{width:100%;height:auto} .ring text{fill:var(--ink);font-size:15px;text-anchor:middle} .ring .n{font-size:13px;fill:var(--soft)}
.ring circle{fill:var(--bg);stroke:var(--edge);stroke-width:1.5} .ring .wheel{fill:none;stroke:var(--edge)} .ring a:hover circle,.ring .chosen circle{stroke:var(--blue);stroke-width:2.5} .ring .chosen .n{fill:var(--blue);font-weight:600} .ring .phase{font-weight:600}
.stop{display:grid;grid-template-columns:34px minmax(0,1fr);gap:0 14px;border-top:1px solid var(--line);padding:16px 0 18px;max-width:860px;scroll-margin-top:80px} .stop>b{color:var(--soft);font-weight:600;font-size:17px;line-height:1.5} .stop h3{margin:0 0 2px;font-size:18px;color:var(--ink)}
.stop small{color:var(--soft);display:block} .stop p{margin:8px 0 0} .stop .you{border-left:2px solid var(--blue);padding-left:12px} .stop .you span[data-same]{color:var(--soft)}
@media(max-width:760px){.ring{display:block} .ring svg{max-width:360px;display:block;margin:0 auto}}
</style>"""
SCRIPT = """<script>
let chosen={};try{chosen=JSON.parse(localStorage.getItem('choices')||'{}')}catch(e){}
let n=0;document.querySelectorAll('.stop[data-key]').forEach(s=>{const v=chosen[s.dataset.key];if(!v)return;n++;s.querySelector('.you').hidden=false;s.querySelector('.ask').hidden=true;
s.querySelectorAll('[data-v]').forEach(e=>e.hidden=e.dataset.v!==v);s.querySelectorAll('[data-same]').forEach(e=>e.hidden=e.dataset.same!==String(v===s.dataset.ours));document.getElementById('dot-'+s.dataset.n).classList.add('chosen')});
document.querySelectorAll('.count').forEach(e=>e.textContent=e.dataset.text.replace('#',n));
</script>"""


def _ring(days: dict[str, Day]) -> str:
    """The fifteen decisions on a circle, clockwise from the top, with the name of each phase outside."""
    size, radius = 460, 150
    middle = size / 2

    def at(part: float, r: float) -> tuple[float, float]:
        angle = 2 * math.pi * part - math.pi / 2
        return round(middle + r * math.cos(angle), 1), round(middle + r * math.sin(angle), 1)

    n = len(STOPS)
    out = [f'<svg viewBox="0 0 {size} {size}" role="img" aria-label="a wheel of {n} decisions"><circle class="wheel" cx="{middle}" cy="{middle}" r="{radius}"/>']
    for i, _ in enumerate(STOPS):
        x, y = at((i + 0.5) / n, radius)
        out.append(f'<a href="#d{i + 1}" id="dot-{i + 1}"><circle cx="{x}" cy="{y}" r="15"/><text class="n" x="{x}" y="{y + 4.5}">{i + 1}</text></a>')
    for p, name in enumerate(PHASES):
        places = [i for i, s in enumerate(STOPS) if s.phase == p]
        x, y = at((sum(places) / len(places) + 0.5) / n, radius + 50)
        out += [f'<text class="phase" lang="{tag}" x="{x}" y="{y + 5}">{html.escape(text)}</text>' for tag, text in zip(("en", "zh-CN"), name, strict=True)]
    turn = ("one turn of the wheel", "飞轮转一圈")
    out += [f'<text class="n" lang="{tag}" x="{middle}" y="{middle + 5}">{text}</text>' for tag, text in zip(("en", "zh-CN"), turn, strict=True)]
    return "".join(out) + "</svg>"


def _stop(n: int, stop: Stop, days: dict[str, Day]) -> str:
    there = [days[slug] for slug in stop.days if slug in days]
    if not there:
        return ""
    box = next((c.decision for d in there for c in d.cells if c.decision and c.decision.key == stop.key), None) if stop.key else None
    links = " · ".join(f'<a href="{d.folder.name}/index.html">{bi(f"Day {d.number}: {d.title[0]}", f"第 {d.number} 天：{d.title[1]}")}</a>' for d in there)
    middle = ""
    extra = f' id="d{n}" data-n="{n}"'
    if box:
        home = next(d for d in there if any(c.decision is box for c in d.cells))
        ours = next("abcdef"[k] for k, c in enumerate(box.choices) if c.ours)
        labels = "".join(f'<span data-v="{"abcdef"[k]}" hidden>{bi(*c.label)}</span>' for k, c in enumerate(box.choices))
        same = (
            bi(*stop.did)
            if stop.did[0]
            else f'<span data-same="true" hidden>{bi("We did the same.", "我们也是这么做的。")}</span><span data-same="false" hidden>{bi("We did something else: ", "我们做的不一样：")}{bi(*next(c.label for c in box.choices if c.ours))}</span>'
        )
        middle = f'<p class="you" hidden>{bi("You chose: ", "你选的是：")}<b>{labels}</b><br>{same}</p>'
        ask = "".join(
            f'<a lang="{tag}" href="{home.folder.name}/index.html#decide-{stop.key}-{lang}">{text}</a>'
            for tag, lang, text in (("en", "en", "Decide it yourself, on real data"), ("zh-CN", "zh", "用真实数据，自己定一次"))
        )
        middle += f'<p class="ask">{ask}</p>'
        extra += f' data-key="{stop.key}" data-ours="{ours}"'
    name, where = stop.tool
    tool = f'<small>{bi("in MLflow: ", "MLflow 里叫：")}<a href="{MLFLOW}{where}">{name}</a></small>' if name else ""
    return f'<div class="stop"{extra}><b>{n}</b><div><h3>{bi(*stop.question)}</h3><small>{bi(*stop.called)}</small>{middle}<p>{links}</p>{tool}</div></div>'


def decisions_page(days: Sequence[Day]) -> None:
    by_slug = {d.slug: d for d in days}
    title = (f"The {len(STOPS)} decisions of the job", f"这份工作里的 {len(STOPS)} 个决定")
    boxes = sum(bool(s.key) for s in STOPS)
    count = "".join(
        f'<p class="count" lang="{tag}" data-text="{text}">{text.replace("#", "0")}</p>'
        for tag, text in (("en", f"You’ve answered # of {boxes} interactive questions."), ("zh-CN", f"共 {boxes} 道可以点选的决策题，你已回答 # 道。"))
    )
    intro = bi(
        "Start with one complaint. Which conversations should you read? How will you know a fix helped? Follow the decisions in order or pick a question below to revisit the day you worked on it.",
        "从一通投诉开始，先读哪些对话？改完怎么知道有没有用？你可以按顺序回顾这 15 个决定，也可以选一个问题，回到当天的案例。",
    )
    tools = bi(
        "Under each question you'll find the terms used in interviews and links to the relevant days. Where we used MLflow, the link shows how its tools work.",
        "每个问题下面都列出了面试时可能听到的术语和对应的课程。用到 MLflow 的地方，还附了相关工具的说明链接。",
    )
    parts = []
    for p, name in enumerate(PHASES):
        parts.append(f"<h2>{bi(*name)}</h2>")
        parts += [_stop(n, s, by_slug) for n, s in enumerate(STOPS, 1) if s.phase == p]
    body = f'{STYLE}<h1>{bi(*title)}</h1><div class="ring">{_ring(by_slug)}<div><p>{intro}</p><p>{tools}</p>{count}</div></div>{"".join(parts)}{SCRIPT}'
    shell(DAYS / "decisions.html", title, Html(body), "decisions")
