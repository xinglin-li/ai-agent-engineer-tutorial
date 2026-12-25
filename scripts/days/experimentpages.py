"""The experiments on the web pages and in notebooks/README: one list, and each notebook as a page with its results."""

from __future__ import annotations

import re
from collections.abc import Sequence

import nbformat

import daypages
from experiments import EXPERIMENTS, GROUPS, Experiment
from kit import DAYS, LANGS, REPO, ROOT, Day, file_name, mark, site
from pagekit import bi, shell

INTRO = (
    "The results you work with on the days were not made up. They come from these experiments: real models, real company reports, a rented graphics card. Each asks one question. All are saved with their results, so you can read them without running anything.",
    "每一天用到的结果都不是编的，它们来自下面这些实验：真模型、真财报、租来的显卡。每个实验只问一个问题。结果都存在里面了，不用运行就能读。",
)


def _target(url: str) -> str:
    """Where a link of a notebook in notebooks/ leads on its web page."""
    if m := re.fullmatch(r"(\d\d_\w+)\.ipynb", url):
        return f"{m[1]}.html"
    if url == "README.md":
        return "../experiments.html"
    if url.startswith("README.md#"):  # how to run one: only told on GitHub
        return f"{daypages.SOURCE}notebooks/{url}"
    if m := re.fullmatch(r"\.\./days/(\w+)/day\d\d\.ipynb", url):
        return f"../{m[1]}/index.html"
    return daypages.SOURCE + url[3:] if url.startswith("../") else url


def _formulas(text: str) -> str:
    """Formulas on a line of their own, and $x$ within a sentence. An amount of money such as $98.76 billion is none."""
    short = re.compile(r"(?<![\\\w$])\$(?!\d)([^$\n]{1,30}?)\$(?!\d)|(?<![\\\w$])\$(\d/n)\$")
    return short.sub(lambda m: f"<math>{daypages._mathml(m[1] or m[2])}</math>", daypages.formulas(text))


def _day_links(e: Experiment, days: Sequence[Day], lang: str, base: str) -> str:
    i = LANGS.index(lang)
    found = [d for d in days if d.slug in e.days]
    return ", ".join(f"[{('Day', '第')[i]} {d.number}{('', ' 天')[i]}]({base}{d.folder.name}/{file_name(d.slug, lang)})" for d in found)


def _machine(e: Experiment, lang: str) -> str:
    if e.machine == "none":
        return ("no graphics card", "不用显卡")[LANGS.index(lang)]
    return e.machine if lang == "en" else e.machine.replace("small model:", "小模型：")


def readme(days: Sequence[Day], lang: str) -> str:
    """notebooks/README.md and README.zh-CN.md."""
    i = LANGS.index(lang)
    out = [
        (
            f"# The experiments\n\n[中文](README.zh-CN.md) · [As web pages]({site('experiments.html', 'en')}) · [The tutorial](../README.md)\n",
            f"# 大实验\n\n[English](README.md) · [网页版]({site('experiments.html', 'zh')}) · [教程首页](../README.zh-CN.md)\n",
        )[i],
        INTRO[i] + "\n",
        (
            "**You do not need any of this for the 20 days.** Read an experiment when you want to know where a number came from, or run one when you have a graphics card and an evening.\n",
            "**走完那 20 天，完全用不到这里。**想知道某个数字是怎么来的，就来读一读；手边有显卡、又有一个晚上，就挑一个跑跑看。\n",
        )[i],
    ]
    for name, group in GROUPS:
        out.append(f"## {name[i]}\n")
        out.append(("| | The question | What came out | Our run | Day |", "| | 问题 | 结果 | 我们跑的 | 哪一天用到 |")[i] + "\n|---|---|---|---|---|")
        out += [f"| [{e.number} · {e.title[i]}]({e.file}.ipynb) | {e.question[i]} | {e.answer[i]} | {_machine(e, lang)}, {e.time[i]} | {_day_links(e, days, lang, '../days/')} |" for e in group]
        out.append("")
    out.append(
        (
            f"""## Run one yourself

Open a notebook in Google Colab (the link is at its top) and choose a graphics card under *Runtime → Change runtime type*. L4 and A100 are the names of the cards we rented; a card like ours, or a larger one, works. The first cells download the code and install the packages.

- **01 and 02** need nothing else. 04 and 05 download their public data themselves. 03 says at its top what to run first.
- **From 06 on** you need more data, which these three commands get, once. `DATA` stands for `/content/tradeassist-sim-data`, or for a folder on your Google Drive.

  ```
  python scripts/download_data.py --out DATA/raw --research
  python scripts/build_research_corpus.py --companies data/research_companies.txt --cache DATA/edgar-cache --db DATA/research/research.duckdb
  python scripts/embed_corpus.py --db DATA/research/research.duckdb --out DATA/vectors/harrier-oss-v1-0.6b
  ```

  The first gets the questions. The second collects 3,117 company reports from the website of the SEC, which takes a few hours and 10 GB. The SEC asks automated visitors for a contact address: set `TRADEASSIST_SEC_CONTACT` to yours. The third turns the reports into vectors, about eight hours on an L4. Only 09 cannot do without it; the others are slower.
- Many notebooks **read the results of earlier ones**; the table at the top of each says which. The files are not in this repository, so you have to run those first. To keep a model that you trained, together with its recipe: `python scripts/register_models.py --registry DATA/registry FOLDER`.
- Results go to `/content/tradeassist-sim-data`, which disappears together with the rented machine. To keep them, mount your Google Drive and set `TRADEASSIST_DATA_HOME` to a folder there.
- `scripts/` and `src/` are ordinary Python; `docs/` explains [how the models were chosen](../docs/model-selection.md) and [what the trained model can and cannot do](../docs/model-card-student.md).

*This page is written by `python scripts/days/build.py pages` from `scripts/days/experiments.py`. Repository: [{REPO}](https://github.com/xinglin-li/{REPO}).*
""",
            f"""## 自己跑一个

在 Google Colab 里打开（链接在每本的开头），在“代码执行程序 → 更改运行时类型”里选一块显卡。L4、A100 是我们租的显卡型号，用同样的或更大的都行。前几格会下载代码、装好需要的包。

- **01 和 02** 什么都不用另外准备。04 和 05 会自己下载公开数据。03 开头写着要先跑什么。
- **从 06 开始**，要的数据多一些，下面三条命令各跑一次就齐了。`DATA` 是 `/content/tradeassist-sim-data`，或者你 Google Drive 上的一个文件夹。

  ```
  python scripts/download_data.py --out DATA/raw --research
  python scripts/build_research_corpus.py --companies data/research_companies.txt --cache DATA/edgar-cache --db DATA/research/research.duckdb
  python scripts/embed_corpus.py --db DATA/research/research.duckdb --out DATA/vectors/harrier-oss-v1-0.6b
  ```

  第一条下载考题。第二条从 SEC 网站收集 3,117 份公司财报，要几个小时，占 10 GB；SEC 要求自动访问者留下联系方式，把 `TRADEASSIST_SEC_CONTACT` 设成你自己的。第三条把财报变成向量，在 L4 上大约八小时。只有 09 离不开它，别的实验没有它只是慢一些。
- 很多实验要**读前面实验的结果**，每本开头的表里写着是哪几本。这些文件不在仓库里，得先把前面的跑出来。自己训练出来的模型想连同配方一起留着：`python scripts/register_models.py --registry DATA/registry 模型文件夹`。
- 结果写在 `/content/tradeassist-sim-data`，租来的机器一关就没了。想留下来，就挂上你的 Google Drive，把 `TRADEASSIST_DATA_HOME` 设成那里的一个文件夹。
- 实验里的解说是英文的。[模型是怎么选的](../docs/model-selection.md)、[训练出来的模型能做什么、不能做什么](../docs/model-card-student.md)，见 `docs/`。

*本页由 `python scripts/days/build.py pages` 根据 `scripts/days/experiments.py` 生成。仓库：[{REPO}](https://github.com/xinglin-li/{REPO})。*
""",
        )[i]
    )
    return mark("\n".join(out))


STYLE = """<style>
.exp{display:grid;grid-template-columns:minmax(200px,3fr) minmax(280px,6fr) minmax(130px,2fr);gap:6px 34px;padding:20px 0;border-top:1px solid var(--line)} .exp h3{margin:0;font-size:17px;line-height:1.4} .exp p{margin:0 0 8px} .exp small{color:var(--soft);display:block;margin:0 0 6px} .exp .q{color:var(--soft)}
@media(max-width:820px){.exp{grid-template-columns:1fr}}
</style>"""


def list_page(days: Sequence[Day]) -> None:
    parts = [STYLE, f"<h1>{bi('The experiments behind it', '背后的大实验')}</h1><p>{bi(*INTRO)}</p>"]
    for name, group in GROUPS:
        parts.append(f"<h2>{bi(*name)}</h2>")
        for e in group:
            used = "".join(f'<small><a href="{d.folder.name}/index.html">{bi(f"Day {d.number}", f"第 {d.number} 天")}</a></small>' for d in days if d.slug in e.days)
            parts.append(
                f'<div class="exp"><h3><a href="experiments/{e.file}.html">{e.number} · {bi(*e.title)}</a></h3><div><p class="q">{bi(*e.question)}</p><p>{bi(*e.answer)}</p></div>'
                f"<div><small>{bi(_machine(e, 'en'), _machine(e, 'zh'))}, {bi(*e.time)}</small>{used}</div></div>"
            )
    links = f'<a href="index.html">{bi("All days", "全部日程")}</a><a href="cards.html">{bi("Know by heart", "必背卡片")}</a><a href="glossary.html">{bi("Glossary", "名词表")}</a>'
    shell(DAYS / "experiments.html", ("The experiments", "大实验"), "".join(parts), links)


def experiment_page(e: Experiment) -> None:
    markdown = daypages.renderer(_target)
    nb = nbformat.read(ROOT / "notebooks" / f"{e.file}.ipynb", as_version=4)
    out = []
    for cell in nb.cells:
        if cell.cell_type == "markdown":
            out.append(markdown(_formulas(cell.source)))
        else:
            out.append(daypages.code_cell(cell, fold=30))
    note = bi("", "解说是英文的；这个实验问了什么、结果是什么，中文版见")
    chinese = f'<p lang="zh-CN">{note}<a href="../experiments.html">大实验总表</a>。</p>'
    links = f'<a href="../index.html">{bi("All days", "全部日程")}</a><a href="../experiments.html">{bi("All experiments", "全部大实验")}</a><a href="../glossary.html">{bi("Glossary", "名词表")}</a>'
    (DAYS / "experiments").mkdir(exist_ok=True)
    shell(
        DAYS / "experiments" / f"{e.file}.html",
        (f"{e.number} · {e.title[0]}", f"{e.number} · {e.title[1]}"),
        f'{daypages.STYLE}{chinese}<article lang="en-US">{"".join(out)}</article>{daypages.COPY_ONLY}',
        links,
    )


def build(days: Sequence[Day]) -> None:
    list_page(days)
    for e in EXPERIMENTS:
        experiment_page(e)
    for lang in LANGS:
        (ROOT / "notebooks" / ("README.md" if lang == "en" else "README.zh-CN.md")).write_text(readme(days, lang), encoding="utf-8", newline="\n")
