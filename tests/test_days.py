"""The tutorial holds together: what is saved in days/ and docs/ is what the sources say, and no link or word leads nowhere.

These tests run no day. `scripts/days/build.py` does that, and refuses to save one that fails.
"""

from __future__ import annotations

import ast
import contextlib
import dataclasses
import importlib
import io
import json
import re
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest

nbformat = pytest.importorskip("nbformat", reason="needs the packages of the days: uv run --group days pytest")
pytest.importorskip("mistune")

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts" / "days"), str(ROOT / "scripts" / "days" / "content")]

build = importlib.import_module("build")
kit = importlib.import_module("kit")
experiments = importlib.import_module("experiments")
experimentpages = importlib.import_module("experimentpages")
python_notes = importlib.import_module("python_notes")

DAYS: list[Any] = build.all_days()
LANGS = ("en", "zh")


def _saved(day: Any, lang: str) -> list[dict[str, Any]]:
    path = day.folder / kit.file_name(day.slug, lang)
    cells: list[dict[str, Any]] = json.loads(path.read_text(encoding="utf-8"))["cells"]
    return cells


def _text(cell: dict[str, Any]) -> str:
    return "".join(cell["source"])


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("day", DAYS, ids=lambda d: d.slug)
def test_a_saved_day_is_what_its_source_says_and_ran_without_an_error(day: Any, lang: str) -> None:
    expected = [(c.cell_type, c.source) for c in kit.notebook(day, lang, DAYS).cells]
    saved = _saved(day, lang)
    assert [(c["cell_type"], _text(c)) for c in saved] == expected, "run scripts/days/build.py"
    outputs = [o for c in saved if c["cell_type"] == "code" for o in c["outputs"]]
    assert outputs
    assert not [o for o in outputs if o["output_type"] == "error"]


@pytest.mark.parametrize("day", DAYS, ids=lambda d: d.slug)
def test_a_day_has_everything_a_day_needs(day: Any) -> None:
    text = "\n".join(c.text[0] for c in day.cells)
    for part in (
        "## In a real company",
        "## Change one thing",
        "## Check yourself",
        "## Write it yourself",
        "stand-up",
        "Answers</summary>",
    ):
        assert part in text, part
    assert day.inbox
    assert 3 <= len(day.cards) <= 8
    assert day.source[0]
    assert day.source[1]


@pytest.mark.parametrize("day", DAYS, ids=lambda d: d.slug)
def test_a_day_has_a_pull_request_to_review(day: Any) -> None:
    """A colleague's change that looks harmless, shown as a diff, before the stand-up; the comment to write is folded away."""
    review = day.review
    assert all([*review.title, *review.says, *review.answer])
    lines = review.diff.strip("\n").splitlines()
    assert all(line == "" or line[0] in " +-" for line in lines), "every line of a diff begins with a space, + or -"
    assert any(line.startswith("+") for line in lines)
    for lang, name in (("en", f"day{day.number:02}.ipynb"), ("zh", f"day{day.number:02}.zh-CN.ipynb")):
        cells = [_text(c) for c in json.loads((day.folder / name).read_text(encoding="utf-8"))["cells"]]
        at = next(i for i, text in enumerate(cells) if "```diff" in text)
        assert review.title[lang == "zh"] in cells[at]
        assert cells[at].index("```diff") < cells[at].index("<details>")
        assert any(("stand-up" in text or "站会" in text) for text in cells[at + 1 :])


def test_a_day_runs_in_a_copy_of_its_folder_so_that_two_languages_at_once_do_not_meet(tmp_path: Path) -> None:
    day, data = tmp_path / "04_a_day", tmp_path / "data"
    day.mkdir()
    data.mkdir()
    (day / "helper.txt").write_text("from the day's folder", encoding="utf-8")
    (data / "sample.txt").write_text("and its data", encoding="utf-8")
    code = """from pathlib import Path
print(Path("helper.txt").read_text(), Path("../data/sample.txt").read_text())
Path("left_behind.txt").write_text("x")"""
    nb = nbformat.v4.new_notebook(cells=[nbformat.v4.new_code_cell(code)])
    kit.run(nb, day)
    assert nb.cells[0].outputs[0]["text"] == "from the day's folder and its data\n"
    assert sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*.*")) == [
        "04_a_day/helper.txt",
        "data/sample.txt",
    ]


def test_a_day_opened_on_colab_installs_what_the_days_need() -> None:
    """On Colab there is no uv: the first cell installs the package with the extra `days`. It must match the group used by uv."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    extra, group = set(project["project"]["optional-dependencies"]["days"]), set(project["dependency-groups"]["days"])
    assert extra == {p for p in group if not p.startswith("jupyterlab")}
    assert '%pip install -q "../..[days]"' in kit.SETUP


def test_no_placeholder_is_left() -> None:
    for path in [*(ROOT / "scripts/days/content").glob("*.py"), ROOT / "README.md", ROOT / "README.zh-CN.md"]:
        assert not re.findall(r"\b[A-Z0-9]+(?:_[A-Z0-9]+)*_(?:EN|ZH)\b", path.read_text(encoding="utf-8")), path.name


def test_the_examples_of_the_python_notes_give_the_results_they_claim() -> None:
    for note in python_notes.NOTES.values():
        lines, printed = ast.parse(note.example).body, io.StringIO()
        names: dict[str, Any] = {}
        last = lines.pop() if isinstance(lines[-1], ast.Expr) else None
        with contextlib.redirect_stdout(printed):
            exec(compile(ast.Module(lines, []), note.name_en, "exec"), names)  # our own examples
            value = eval(compile(ast.Expression(last.value), note.name_en, "eval"), names) if last else None
            if value is not None:  # like a notebook, which shows the value of the last line
                print(repr(value))
        assert printed.getvalue().strip() == note.result.strip(), note.name_en


def test_source_code_that_a_day_prints_uses_only_python_explained_by_then() -> None:
    explained: set[str] = set()
    for day in DAYS:
        explained |= {note.key for note in kit.new_patterns(day, DAYS)}
        cells = [
            c for c in _saved(day, "en") if c["cell_type"] == "code" and re.search(r"excerpt\(|\.py\"\)", _text(c))
        ]
        printed = "\n".join("".join(o.get("text", "")) for c in cells for o in c["outputs"])
        missing = [
            n.key
            for n in python_notes.NOTES.values()
            if n.key not in explained and re.search(n.looks_like, printed, flags=re.M)
        ]
        assert not missing, f"{day.slug}: add these to python=[...]"


@pytest.mark.parametrize("lang", LANGS)
def test_each_day_ends_with_the_interview_question_it_answers(lang: str) -> None:
    i = LANGS.index(lang)
    readme = (ROOT / ("README.md", "README.zh-CN.md")[i]).read_text(encoding="utf-8")
    page = (ROOT / "days" / "stories.html").read_text(encoding="utf-8")
    for day in DAYS:
        question = day.asked[i]
        assert question.endswith(("?", ".", "？", "。")), day.slug
        heading = ("## What you say in tomorrow's stand-up", "## 明天站会上怎么说")[i]
        stand_up = next(_text(c) for c in _saved(day, lang) if _text(c).startswith(heading))
        assert question in stand_up, day.slug
        assert question in readme, day.slug
        assert question in page, day.slug


@pytest.mark.parametrize("lang", LANGS)
def test_only_the_last_day_says_what_to_do_after_the_month(lang: str) -> None:
    heading = ("## The month is over", "## 一个月过完了")[LANGS.index(lang)]
    last = dataclasses.replace(DAYS[-1], slug=kit.ORDER[-1])
    end = kit._bottom(last, DAYS[-2], None, lang)
    assert heading in end
    for link in re.findall(r"\]\(\.\./\.\./([^)#]+)\)", end):
        assert (ROOT / link).exists(), link
    assert heading not in kit._bottom(DAYS[0], None, DAYS[1], lang)


def test_a_pull_request_is_a_real_question_because_some_are_fine() -> None:
    assert 1 / 6 < sum(day.review.approve for day in DAYS) / len(DAYS) < 1 / 2


@pytest.mark.parametrize("lang", LANGS)
def test_the_lists_in_docs_are_up_to_date(lang: str) -> None:
    ending = "" if lang == "en" else ".zh-CN"
    for name, text in (
        ("glossary", kit.glossary_markdown(lang)),
        ("python", kit.python_markdown(lang)),
        ("must-know", kit.cards_markdown(DAYS, lang)),
        ("stories", kit.stories_markdown(DAYS, lang)),
    ):
        assert (ROOT / "docs" / f"{name}{ending}.md").read_text(encoding="utf-8") == text, name


@pytest.mark.parametrize("lang", LANGS)
def test_the_readme_lists_every_day(lang: str) -> None:
    """Each with its three doors: the web page, the data up close, and the notebook."""
    readme = (ROOT / ("README.md" if lang == "en" else "README.zh-CN.md")).read_text(encoding="utf-8")
    for day in DAYS:
        row = next(line for line in readme.splitlines() if line.startswith(f"| {day.number} | "))
        folder = day.folder.name
        assert f"[{day.title[LANGS.index(lang)]}]({kit.site(f'{folder}/index.html', lang)})" in row
        assert f"]({kit.site(f'{folder}/data.html', lang)})" in row
        assert f"](days/{folder}/{kit.file_name(day.slug, lang)})" in row


@pytest.mark.parametrize("lang", LANGS)
def test_the_readme_counts_what_is_there(lang: str) -> None:
    glossary = importlib.import_module("glossary")
    readme = (ROOT / ("README.md" if lang == "en" else "README.zh-CN.md")).read_text(encoding="utf-8")
    line = next(
        x for x in readme.splitlines() if x.startswith("**") and ("cards to know by heart" in x or "张必背卡片" in x)
    )
    cards, runs = sum(len(d.cards) for d in DAYS), len(experiments.EXPERIMENTS)
    assert [int(n) for n in re.findall(r"\d+", line)] == [len(DAYS), cards, len(glossary.TERMS), runs]
    assert re.findall(r"(\d+) (?:things you should|件张口)", readme) == [str(cards)]
    said = re.findall(
        r"(\d+) (?:long ones|experiments|large experiments)" if lang == "en" else r"(\d+) 个(?:大实验|实验|，用租来)",
        readme,
    )
    assert len(said) >= 3
    assert set(said) == {str(runs)}


@pytest.mark.parametrize("lang", LANGS)
def test_the_readme_begins_with_a_button_that_opens_the_website(lang: str) -> None:
    readme = (ROOT / ("README.md" if lang == "en" else "README.zh-CN.md")).read_text(encoding="utf-8")
    top = readme.split("\n## ")[0]
    picture = "docs/images/open.svg" if lang == "en" else "docs/images/open.zh-CN.svg"
    assert f'<a href="{kit.site("index.html", lang)}"><img src="{picture}"' in top[:900]


def test_every_sample_file_is_described_with_the_days_that_use_it() -> None:
    readme = (ROOT / "days/data/README.md").read_text(encoding="utf-8")
    rows = {
        name: row
        for row in readme.splitlines()
        for name in re.findall(
            r"`([\w.]+\.(?:json|jsonl|csv|txt)(?:\.gz)?)`", row.split("|")[1] if row.startswith("|") else ""
        )
    }
    files = {p.name for p in (ROOT / "days/data").iterdir()} - {"README.md", "OpenMDW-1.1.txt"}
    assert files == set(rows)
    for day in DAYS:
        source = "\n".join(c.text[0] for c in day.cells if c.kind == "code")
        for name in files:
            if name in source:
                assert str(day.number) in rows[name].split("|")[3].replace(",", " ").split(), (
                    f"{name}: day {day.number}"
                )


@pytest.mark.parametrize("e", experiments.EXPERIMENTS, ids=lambda e: e.file)
def test_an_experiment_opens_with_its_question_and_its_answer(e: Any) -> None:
    first = _text(json.loads((ROOT / "notebooks" / f"{e.file}.ipynb").read_text(encoding="utf-8"))["cells"][0])
    assert first.startswith(f"# {e.number} · {e.title[0]}\n")
    assert e.question[0] in first
    assert e.answer[0] in first


def test_the_list_of_experiments_is_complete_and_up_to_date() -> None:
    assert [e.file for e in experiments.EXPERIMENTS] == sorted(p.stem for p in (ROOT / "notebooks").glob("*.ipynb"))
    assert {d for e in experiments.EXPERIMENTS for d in e.days} <= set(kit.ORDER)
    for lang, name in (("en", "README.md"), ("zh", "README.zh-CN.md")):
        assert (ROOT / "notebooks" / name).read_text(encoding="utf-8") == experimentpages.readme(DAYS, lang), name


def _markdown_files() -> list[tuple[Path, str]]:
    skip = {".venv", "node_modules", ".git"}
    files = [
        (p, p.read_text(encoding="utf-8")) for p in ROOT.rglob("*.md") if not skip & set(p.relative_to(ROOT).parts)
    ]
    for p in [*(ROOT / "days").rglob("*.ipynb"), *(ROOT / "notebooks").glob("*.ipynb")]:
        if ".ipynb_checkpoints" not in p.parts:
            cells = json.loads(p.read_text(encoding="utf-8"))["cells"]
            files.append((p, "\n\n".join(_text(c) for c in cells if c["cell_type"] == "markdown")))
    return files


def test_bold_text_is_bold_on_github() -> None:
    """`**…。**` followed at once by a Chinese character is not bold on GitHub: the stars are shown. A space repairs it."""
    broken = [
        f"{path.relative_to(ROOT)}: {text[max(0, m.start() - 8) : m.end() + 8]!r}"
        for path, text in _markdown_files()
        for m in kit.unmarked(text)
    ]
    assert broken == []


def test_the_repair_of_bold_text_touches_nothing_else() -> None:
    assert kit.mark("**只想读。**就在这里") == "**只想读。** 就在这里"
    assert kit.mark("也就是**“对”**的意思") == "也就是 **“对”** 的意思"
    same = "**好的** 写法，**这样**也行。`a**b。**c` 2 ** 3\n```\n**x。**y\n```\n* 一项。\n* 又一项"
    assert kit.mark(same) == same


def _anchors(text: str) -> set[str]:
    heads = [
        re.sub(r"[^\w\- ]", "", re.sub(r"[`*]", "", h).strip().lower()).replace(" ", "-")
        for h in re.findall(r"^#+ (.+)$", text, flags=re.M)
    ]
    return {*heads, *re.findall(r'(?:id|name)="([^"]+)"', text)}


def test_no_chinese_sentence_is_broken_over_two_lines() -> None:
    # Browsers show a line break between two Chinese characters as a gap in the sentence.
    gap = re.compile(r"[一-鿿，。；：！？、）”》]\n(?:> )?(?=[一-鿿（“《])")
    broken = [
        f"{path.relative_to(ROOT)}: {text[max(0, m.start() - 8) : m.end() + 8]!r}"
        for path, text in _markdown_files()
        for m in gap.finditer(text)
    ]
    assert broken == []


def test_joining_chinese_lines_leaves_lists_headings_and_code_alone() -> None:
    assert kit.mark("第一行，\n接着说。") == "第一行，接着说。"
    assert kit.mark("> 第一行，\n> 接着说。\n>\n> 新的一段") == "> 第一行，接着说。\n>\n> 新的一段"
    same = "## 标题\n\n第一段\n\n- 一\n- 二\n\n| 甲 | 乙 |\n|---|---|\n| 丙 | 丁 |\n\n```python\n# 注释\n变量 = 1\n```\n\nIt ends here\nand goes on"
    assert kit.mark(same) == same


def test_every_link_leads_somewhere() -> None:
    broken = []
    for path, text in _markdown_files():
        text = re.sub(r"```.*?```", "", text, flags=re.S)
        for url in re.findall(r"\]\(([^)\s]+)\)", text):
            if re.match(r"(https?|mailto):", url):
                continue
            target, _, anchor = url.partition("#")
            file = (path.parent / target).resolve() if target else path
            if not file.exists():
                broken.append(f"{path.relative_to(ROOT)}: {url}")
            elif anchor and file.suffix == ".md" and anchor not in _anchors(file.read_text(encoding="utf-8")):
                broken.append(f"{path.relative_to(ROOT)}: {url} (no such heading)")
    assert broken == []


def test_a_link_to_a_web_page_leads_to_the_website() -> None:
    """GitHub shows an .html file as source code. Who should see a page needs its address on the website, in the language they read."""
    wrong = []
    for path, text in _markdown_files():
        text = re.sub(r"```.*?```", "", text, flags=re.S)
        for url in re.findall(r"\]\(([^)\s]+)\)", text):
            page = url.partition("#")[0].partition("?")[0]
            if page.startswith(kit.SITE):
                there = ROOT / page.removeprefix(kit.SITE).strip("/")
                if not (there / "index.html" if there.is_dir() else there).is_file():
                    wrong.append(f"{path.relative_to(ROOT)}: {url} (no such page)")
                if ".zh-CN." in path.name and "?lang=zh" not in url:
                    wrong.append(f"{path.relative_to(ROOT)}: {url} (opens in English)")
            elif page.endswith(".html") and not page.startswith("http"):
                wrong.append(f"{path.relative_to(ROOT)}: {url} (GitHub shows its source)")
    assert wrong == []


def test_the_web_pages_also_work_from_a_folder_on_disk() -> None:
    for path in (ROOT / "days").rglob("*.html"):
        assert f'href="{kit.SITE}' not in path.read_text(encoding="utf-8").split("</head>")[1], path.relative_to(ROOT)


def test_a_formula_is_shown_and_not_its_source() -> None:
    daypages = importlib.import_module("daypages")
    shown = daypages.formulas(
        "Together:\n\n$$\\sum_{\\text{all of them}} \\frac{31}{95} \\times p_e = 48\\%$$\n\nIt costs $5."
    )
    small = daypages.formulas("$$(1 - x)$$")
    assert '<mo stretchy="false">(</mo><mn>1</mn><mo>−</mo><mi>x</mi><mo stretchy="false">)</mo>' in small
    assert "<munder><mo>∑</mo><mrow><mtext>all of them</mtext></mrow></munder>" in shown
    assert (
        "<mfrac><mrow><mn>31</mn></mrow><mrow><mn>95</mn></mrow></mfrac><mo>×</mo><msub><mi>p</mi><mrow><mi>e</mi></mrow></msub><mo>=</mo><mn>48</mn><mo>%</mo>"
        in shown
    )
    assert shown.endswith("It costs $5.")
    power = daypages.formulas("$$0.88^8 = 0.36$$")
    assert "<msup><mn>0.88</mn><mrow><mn>8</mn></mrow></msup><mo>=</mo><mn>0.36</mn>" in power
    for page in kit.DAYS.rglob("*.html"):
        text = re.sub(r"<pre>.*?</pre>|<script>.*?</script>", "", page.read_text(encoding="utf-8"), flags=re.S)
        assert "$$" not in text, page.name
        assert "<mo>^</mo>" not in text, page.name
        assert not re.search(r"\\(?:frac|text|sum|times)\b", text), page.name


def test_the_page_for_labelling_begins_with_the_shortest_answer() -> None:
    """Fifty answers are work. The first one must not be the longest of them all."""
    items = json.loads((ROOT / "days/data/answers_to_label.json").read_text(encoding="utf-8"))["items"]
    page = (kit.DAYS / kit.folder_name("be_the_judge") / "label.html").read_text(encoding="utf-8")
    shown = re.findall(r'<section class="item" id="(L\d+)"', page)
    assert sorted(shown) == sorted(x["id"] for x in items)
    assert shown[0] == min(items, key=lambda x: len(x["question"] + x["reference"] + x["answer"]))["id"]


def test_the_web_pages_have_no_link_inside_a_link_and_no_raw_quotation_mark() -> None:
    for path in (ROOT / "days").rglob("*.html"):
        page = re.sub(r"<script.*?</script>|<pre>.*?</pre>", "", path.read_text(encoding="utf-8"), flags=re.S)
        assert not re.search(r"<a [^>]*>(?:(?!</a>).)*<a ", page, re.S), path.relative_to(ROOT)
        assert "<p>&gt; " not in page, path.relative_to(ROOT)


def test_a_shared_link_shows_what_it_leads_to() -> None:
    """Chat programs and social networks read these lines and show a title, a sentence and a picture."""
    for path in (ROOT / "days").rglob("*.html"):
        head = path.read_text(encoding="utf-8").split("</head>")[0]
        for needed in (
            'name="description" content="',
            'property="og:title" content="',
            'property="og:image" content="https://',
            '<link rel="icon"',
        ):
            assert needed in head, (path.relative_to(ROOT), needed)
    assert (ROOT / "docs/images/social.png").exists()


def test_every_link_of_the_web_pages_leads_somewhere() -> None:
    broken = []
    for path in (ROOT / "days").rglob("*.html"):
        page = re.sub(r"<script.*?</script>", "", path.read_text(encoding="utf-8"), flags=re.S)
        links = {
            u.partition("#")[0].partition("?")[0]
            for u in re.findall(r'(?:href|src)="([^"]+)"', page)
            if not re.match(r"(https?|data|mailto):", u)
        }
        broken += [f"{path.relative_to(ROOT)}: {u}" for u in links if u and not (path.parent / u).resolve().exists()]
    assert broken == []
