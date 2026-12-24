"""Writes a lesson once, in English and Chinese, and builds two notebooks from it, run and saved with their outputs.

A lesson module (`l01_one_conversation.py` ...) defines LESSON. Its cells hold both languages:

- `md(en, zh)` is a text cell; `{{bm25}}` or `{{bm25|keyword search}}` links a word to the glossary, `{{!key}}` shows {{key}};
- `code(source)` is a code cell shared by both; `«English|中文»` inside it picks one;
- `*exercise(...)` is a small task: what to do, a function to fill in with a check, and a solution to unfold.

Everything a reader sees in both languages comes from the same source, so the code and the numbers cannot drift apart.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field
from pathlib import Path

import nbformat
from nbclient import NotebookClient

from glossary import GROUPS, TERMS
from python_notes import NOTES, Note

ROOT = Path(__file__).resolve().parents[2]
LESSONS = ROOT / "lessons"
LANGS = ("en", "zh")
FILE = {"en": "lesson.ipynb", "zh": "lesson.zh-CN.ipynb"}
GLOSSARY = {"en": "../../docs/glossary.md", "zh": "../../docs/glossary.zh-CN.md"}
LOCAL_PATH = re.compile(r"[A-Za-z]:\\\\?(?:Users|AI Agent)|/(?:home|Users)/\w+|AppData")

Pair = tuple[str, str]


@dataclass(frozen=True)
class Cell:
    kind: str  # "markdown" or "code"
    text: Pair
    check: str = ""  # only in the cell of an exercise: the lines that check the answer ...
    solution: str = ""  # ... and code that passes the check


@dataclass(frozen=True)
class Lesson:
    number: int
    slug: str
    title: Pair
    question: Pair  # one sentence: what you will find out
    minutes: int
    real: Pair  # what is real in this lesson and what is simulated
    words: list[str]  # glossary keys explained at the top
    cells: list[Cell]
    source: Pair  # where the data came from and how to make it again
    notebooks: list[str] = field(default_factory=list)  # GPU notebooks that produced it
    python: list[str] = field(default_factory=list)  # Python patterns that appear here for the first time

    @property
    def folder(self) -> Path:
        return LESSONS / f"{self.number:02}_{self.slug}"


def md(en: str, zh: str) -> Cell:
    return Cell("markdown", (en.strip("\n"), zh.strip("\n")))


def code(source: str) -> Cell:
    pick = [re.sub(r"«(.*?)\|(.*?)»", lambda m, i=i: m[i], source.strip("\n")) for i in (1, 2)]
    return Cell("code", (pick[0], pick[1]))


def exercise(task: Pair, start: str, check: str, solution: str) -> list[Cell]:
    """Three cells: the task, an empty function followed by its check, and a solution that can be unfolded."""
    head = ("## Write it yourself\n\n", "## 自己写一段\n\n")
    runnable = code(start.strip("\n") + "\n\n\n" + check.strip("\n"))
    shown = code(solution)
    fold = [f"<details><summary>{title}</summary>\n\n```python\n{text}\n```\n\n</details>" for title, text in zip(("One solution", "一种写法"), shown.text, strict=True)]
    return [md(head[0] + task[0].strip("\n"), head[1] + task[1].strip("\n")), Cell("code", runnable.text, check=check, solution=solution), Cell("markdown", (fold[0], fold[1]))]


def link_terms(text: str, lang: str) -> str:
    """{{key}} and {{key|shown}} become links to the glossary."""

    def one(m: re.Match[str]) -> str:
        term = TERMS[m[1]]
        return f"[{m[2] or (term.en if lang == 'en' else term.zh)}]({GLOSSARY[lang]}#{term.key})"

    linked = re.sub(r"\{\{([\w-]+)(?:\|([^}]*))?\}\}", one, text)
    return re.sub(r"\{\{!([^}]*)\}\}", r"{{\1}}", linked)  # {{!key}} is shown as {{key}}


def words_table(keys: list[str], lang: str) -> str:
    i = LANGS.index(lang)
    head = ("| Word | What it means | In this project |", "| 词 | 意思 | 在这个项目里 |")[i]
    rows = [f"| [{(t.en, t.zh)[i]}]({GLOSSARY[lang]}#{k}) | {(t.means_en, t.means_zh)[i]} | {(t.example_en, t.example_zh)[i]} |" for k in keys for t in [TERMS[k]]]
    return "\n".join([head, "|---|---|---|", *rows])


def _example(note: Note) -> str:
    lines = [html.escape(x, quote=False).replace(" ", "&nbsp;").replace("|", "&#124;") for x in note.example.splitlines()]
    return "<code>" + "<br>".join(lines) + "</code>"


def python_rows(notes: list[Note], lang: str) -> list[str]:
    i = LANGS.index(lang)
    return [f"| **{(n.name_en, n.name_zh)[i]}** | {(n.means_en, n.means_zh)[i]} | {_example(n)} | `{n.result}` |" for n in notes]


def python_table(keys: list[str], lang: str) -> str:
    """The Python patterns a lesson uses for the first time."""
    i = LANGS.index(lang)
    head = ("## Python you will meet\n\n| | What it does | Example | Gives |", "## 会用到的 Python 写法\n\n| | 做什么 | 例子 | 得到 |")[i]
    more = ("Patterns from earlier lessons: [Python notes](../../docs/python.md).", "前面几课讲过的写法：[Python 小抄](../../docs/python.zh-CN.md)。")[i]
    return "\n".join([head, "|---|---|---|---|", *python_rows([NOTES[k] for k in keys], lang)]) + f"\n\n{more}"


def python_markdown(lang: str) -> str:
    """docs/python.md and docs/python.zh-CN.md: all patterns."""
    i = LANGS.index(lang)
    title = ("# Python notes\n\n[中文](python.zh-CN.md)\n\n", "# Python 小抄\n\n[English](python.md)\n\n")[i]
    intro = (
        "What the lessons use beyond loops, functions, lists and dictionaries, each with a small example. Every lesson lists the patterns that are new in it.",
        "课里除了循环、函数、列表、字典以外，还用到这些写法，每个配一个小例子。每一课开头会列出新出现的几个。",
    )[i]
    head = ("| | What it does | Example | Gives |", "| | 做什么 | 例子 | 得到 |")[i]
    return f"{title}{intro}\n\n" + "\n".join([head, "|---|---|---|---|", *python_rows(list(NOTES.values()), lang)]) + "\n"


def _top(lesson: Lesson, total: int, lang: str) -> str:
    i, other = LANGS.index(lang), ("zh", "en")[LANGS.index(lang)]
    title = lesson.title[i]
    if lang == "en":
        links = f"[中文版]({FILE[other]}) · [see the data as a web page](data.html) · [glossary]({GLOSSARY[lang]})"
        facts = (
            f"| Lesson | Time | You need | Real or invented? |\n|---|---|---|---|\n| {lesson.number} of {total} | about {lesson.minutes} minutes | a laptop; no GPU, no account | {lesson.real[0]} |"
        )
        return f"# {lesson.number} · {title}\n\n{links}\n\n**{lesson.question[0]}**\n\n{facts}"
    links = f"[English]({FILE[other]}) · [用网页看数据](data.html) · [名词表]({GLOSSARY[lang]})"
    facts = f"| 第几课 | 时间 | 需要什么 | 哪些是真的 |\n|---|---|---|---|\n| {lesson.number} / {total} | 约 {lesson.minutes} 分钟 | 一台电脑；不用显卡，不用注册账号 | {lesson.real[1]} |"
    return f"# {lesson.number} · {title}\n\n{links}\n\n**{lesson.question[1]}**\n\n{facts}"


def _bottom(lesson: Lesson, before: Lesson | None, after: Lesson | None, lang: str) -> str:
    i = LANGS.index(lang)
    head = ("## Where this data came from", "## 这些数据是怎么来的")[i]
    parts = [f"{head}\n\n{lesson.source[i]}"]
    if lesson.notebooks:
        names = ", ".join(f"[{n}](../../notebooks/{n}.ipynb)" for n in lesson.notebooks)
        parts.append(("Made with: ", "用这些 notebook 做出来的：")[i] + names + (". They need a GPU.", "。它们需要显卡。")[i])
    way = []
    if before:
        way.append(f"← [{before.number} · {before.title[i]}](../{before.folder.name}/{FILE[lang]})")
    if after:
        way.append(f"[{after.number} · {after.title[i]}](../{after.folder.name}/{FILE[lang]}) →")
    parts.append(" &nbsp;|&nbsp; ".join(way))
    return "\n\n".join(parts)


def notebook(lesson: Lesson, lang: str, before: Lesson | None, after: Lesson | None, total: int) -> nbformat.NotebookNode:
    i = LANGS.index(lang)
    words = ("## Words you will meet\n\n", "## 先认识这几个词\n\n")[i] + words_table(lesson.words, lang)
    new_md, new_code = nbformat.v4.new_markdown_cell, nbformat.v4.new_code_cell
    cells = [new_md(link_terms(_top(lesson, total, lang), lang)), new_md(words)]
    if lesson.python:
        cells.append(new_md(python_table(lesson.python, lang)))
    cells += [new_md(link_terms(c.text[i], lang)) if c.kind == "markdown" else new_code(c.text[i]) for c in lesson.cells]
    cells.append(new_md(link_terms(_bottom(lesson, before, after, lang), lang)))
    nb = nbformat.v4.new_notebook(cells=cells)
    nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
    nb.metadata["language_info"] = {"name": "python"}
    for n, cell in enumerate(nb.cells):
        cell["id"] = f"c{n:02}"
    return nb


def run(nb: nbformat.NotebookNode, folder: Path) -> None:
    """Runs every code cell in the lesson's own folder, as a reader would."""
    NotebookClient(nb, timeout=180, kernel_name="python3", coalesce_streams=True, resources={"metadata": {"path": str(folder)}}).execute()
    for cell in nb.cells:
        cell.metadata.pop("execution", None)
    nb.metadata["language_info"] = {"name": "python"}


def save(nb: nbformat.NotebookNode, path: Path) -> None:
    text = nbformat.writes(nb, indent=1) + "\n"
    found = LOCAL_PATH.search(text)
    if found:
        raise ValueError(f"{path.name}: a local path is in the notebook: ...{text[max(0, found.start() - 80) : found.end() + 80]}")
    path.write_bytes(text.encode("utf-8"))


def glossary_markdown(lang: str) -> str:
    """docs/glossary.md and docs/glossary.zh-CN.md: every term with an anchor, so that notebooks can link to it."""
    i = LANGS.index(lang)
    out = [
        ("# Glossary", "# 名词表")[i],
        ("English · [中文](glossary.zh-CN.md)", "[English](glossary.md) · 中文")[i],
        (
            f"Every technical word used in the lessons: {len(TERMS)} terms in plain language, each with an example from this project. The same list as a page you can search: `lessons/glossary.html`.",
            f"课里用到的每个技术词，一共 {len(TERMS)} 个，用大白话解释，各配一个这个项目里的例子。能搜索的网页版：`lessons/glossary.html`。",
        )[i],
        " · ".join(f"[{name[i]}](#{key})" for key, name in GROUPS.items()),
    ]
    for key, name in GROUPS.items():
        out.append(f'<a id="{key}"></a>\n\n## {name[i]}')
        head = ("| Word | What it means | In this project |", "| 词 | 意思 | 在这个项目里 |")[i]
        rows = [f'| <a id="{t.key}"></a>**{(t.en, t.zh)[i]}** | {(t.means_en, t.means_zh)[i]} | {(t.example_en, t.example_zh)[i]} |' for t in TERMS.values() if t.group == key]
        out.append("\n".join([head, "|---|---|---|", *rows]))
    return "\n\n".join(out) + "\n"
