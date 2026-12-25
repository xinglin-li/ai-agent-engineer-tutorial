"""Builds the days: two notebooks and two web pages for each, the start page, the cards, and the lists in docs/ and README.

    python scripts/days/build.py            everything
    python scripts/days/build.py 3 4        the notebooks of days 3 and 4, then all pages
    python scripts/days/build.py pages      only the pages and lists

Edit the files in content/, never the notebooks in days/: they are written, run and saved by this script.
"""

from __future__ import annotations

import importlib
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "content")]

from kit import (  # noqa: E402
    DAYS,
    LANGS,
    ORDER,
    ROOT,
    WEEKS,
    Day,
    cards_markdown,
    file_name,
    glossary_markdown,
    notebook,
    number,
    play_back,
    python_markdown,
    run,
    save,
    site,
    stories_markdown,
)

PLANNED = {"one_agent_or_several": ("One agent, or several?", "一个 agent，还是好几个？")}


def all_days() -> list[Day]:
    """The days in order. One that is not written yet, or whose results are not recorded yet, is left out."""
    days = [importlib.import_module(slug).DAY for slug in ORDER if (HERE / "content" / f"{slug}.py").exists()]
    return [d for d in days if not d.recorded or (HERE / "recorded" / f"{d.slug}.en.json").exists()]


def build_notebook(number: int, lang: str) -> str:
    days = all_days()
    day = next(d for d in days if d.number == number)
    began = time.time()
    day.folder.mkdir(parents=True, exist_ok=True)
    nb = notebook(day, lang, days)
    if day.recorded:
        play_back(nb, day, lang)
    else:
        run(nb, day.folder)
    path = day.folder / file_name(day.slug, lang)
    save(nb, path)
    return f"{day.folder.name}/{path.name}: {len(nb.cells)} cells, {time.time() - began:.0f} s, {path.stat().st_size // 1024} KB"


def _day_row(d: Day, lang: str) -> str:
    """The day with its three doors: the web page, the data up close, and the notebook."""
    i, folder = LANGS.index(lang), d.folder.name
    page, data, notebook = site(f"{folder}/index.html", lang), site(f"{folder}/data.html", lang), f"days/{folder}/{file_name(d.slug, lang)}"
    doors = (f"[the&nbsp;data]({data})<br>[notebook]({notebook})<br><sub>{d.minutes}&nbsp;min</sub>", f"[真实数据]({data})<br>[notebook]({notebook})<br><sub>{d.minutes}&nbsp;分钟</sub>")[i]
    return f"| {d.number} | [{d.title[i]}]({page})<br><sub>{d.topics}</sub> | {d.goal[i]} | {doors} |"


def day_table(lang: str) -> None:
    """Writes the table of days into README.md and README.zh-CN.md, between the two markers."""
    i = LANGS.index(lang)
    path = ROOT / ("README.md", "README.zh-CN.md")[i]
    start, end = "<!-- days: written by scripts/days/build.py -->", "<!-- /days -->"
    parts = []
    for week, (name, about, slugs) in enumerate(WEEKS, 1):
        parts.append((f"### Week {week} · {name[0]}\n\n{about[0]}\n", f"### 第 {week} 周 · {name[1]}\n\n{about[1]}\n")[i])
        parts.append(("| Day | | What you do | Look inside |", "| 天 | | 做什么 | 打开看看 |")[i] + "\n|---|---|---|---|")
        parts += [_day_row(d, lang) for d in all_days() if d.slug in slugs]
        written = {d.slug for d in all_days()}
        parts += [f"| {number(slug)} | {PLANNED[slug][i]} | {('being written', '正在写')[i]} | |" for slug in slugs if slug not in written]
        parts.append("")
    before, rest = path.read_text(encoding="utf-8").split(start)
    path.write_text(f"{before}{start}\n\n" + "\n".join(parts) + f"\n{end}{rest.split(end)[1]}", encoding="utf-8", newline="\n")


def question_list(lang: str) -> None:
    """Writes the interview questions into README.md and README.zh-CN.md, between the two markers."""
    i = LANGS.index(lang)
    path = ROOT / ("README.md", "README.zh-CN.md")[i]
    start, end = "<!-- questions: written by scripts/days/build.py -->", "<!-- /questions -->"
    lines = "\n".join(f"- {d.asked[i]} [{(f'day {d.number}', f'第 {d.number} 天')[i]}](days/{d.folder.name}/{file_name(d.slug, lang)})" for d in all_days())
    before, rest = path.read_text(encoding="utf-8").split(start)
    path.write_text(f"{before}{start}\n\n{lines}\n\n{end}{rest.split(end)[1]}", encoding="utf-8", newline="\n")


def build_pages() -> None:
    days = all_days()
    importlib.import_module("pages").build(days)
    for lang in LANGS:
        ending = "" if lang == "en" else ".zh-CN"
        for name, text in (("glossary", glossary_markdown(lang)), ("python", python_markdown(lang)), ("must-know", cards_markdown(days, lang)), ("stories", stories_markdown(days, lang))):
            (ROOT / "docs" / f"{name}{ending}.md").write_text(text, encoding="utf-8", newline="\n")
        day_table(lang)
        question_list(lang)


def main(args: list[str]) -> None:
    DAYS.mkdir(exist_ok=True)
    numbers = [int(a) for a in args if a.isdigit()] or ([] if "pages" in args else [d.number for d in all_days()])
    jobs = [(n, lang) for n in numbers for lang in LANGS]
    with ProcessPoolExecutor(max_workers=6) as pool:
        for line in pool.map(build_notebook, *zip(*jobs, strict=True)) if jobs else []:
            print(line, flush=True)
    if "notebooks" not in args:
        build_pages()


if __name__ == "__main__":
    main(sys.argv[1:])
