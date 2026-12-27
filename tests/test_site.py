"""The website: what is good can be found, and the code of a day can be run inside its page.

Like test_days.py, these tests read what is saved in days/ and start no browser. scripts/days/run_in_browser.py does that.
"""

from __future__ import annotations

import importlib
import json
import re
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("nbformat", reason="needs the packages of the days: uv run --group days pytest")
pytest.importorskip("mistune")

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts" / "days"), str(ROOT / "scripts" / "days" / "content")]

build = importlib.import_module("build")
browser = importlib.import_module("browser")
kit = importlib.import_module("kit")
pages = importlib.import_module("pages")

DAYS: list[Any] = build.all_days()
IDS = [d.slug for d in DAYS]
SITE = sorted((ROOT / "days").rglob("*.html"))


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _day(day: Any) -> str:
    return _read(day.folder / "index.html")


# ---- Finding things --------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("path", SITE, ids=lambda p: p.relative_to(ROOT / "days").as_posix())
def test_every_page_has_the_whole_menu(path: Path) -> None:
    menu = _read(path).split("<header>")[1].split("</header>")[0]
    up = "../" * (len(path.relative_to(ROOT / "days").parts) - 1)
    for page in ("index", "real_data", "cards", "stories", "glossary", "experiments"):
        assert f'href="{up}{page}.html"' in menu
    assert "https://github.com/xinglin-li/" in menu


@pytest.mark.parametrize("day", DAYS, ids=IDS)
def test_the_data_of_a_day_is_announced_right_after_the_inbox(day: Any) -> None:
    """A link in the menu alone is as good as hidden: only its author would find it."""
    page, data = _day(day), _read(day.folder / "data.html")
    for lang in ("en", "zh-CN"):
        article = page.split(f'<article lang="{lang}">')[1].split("</article>")[0]
        after_the_inbox = article.split("<h2")[2] if day.inbox else article.split("<h2")[1]
        assert '<section class="invite"' in article
        assert article.index('<section class="invite"') < article.index(after_the_inbox[:60])
    titles = re.findall(r'<h2 id="(\d+)">', data)
    assert titles == [str(n) for n in range(1, len(titles) + 1)]
    assert len(titles) >= 3
    for n in titles:
        assert f'href="data.html#{n}"' in page


def test_one_page_shows_all_the_data_pages() -> None:
    page = _read(ROOT / "days" / "real_data.html")
    for day in DAYS:
        folder = day.folder.name
        sections = re.findall(r'<h2 id="(\d+)">', _read(day.folder / "data.html"))
        assert all(f'href="{folder}/data.html#{n}"' in page for n in sections), day.slug
    assert page.count('class="peek"') == len(DAYS)
    assert set(pages.PEEK) <= set(IDS)


def test_the_start_page_leads_to_everything() -> None:
    page = _read(ROOT / "days" / "index.html").split("<main>")[1]
    for day in DAYS:
        assert f'href="{day.folder.name}/index.html"' in page
        assert f'href="{day.folder.name}/data.html"' in page
    for name in ("real_data", "cards", "stories", "glossary", "experiments", "python"):
        assert f'href="{name}.html"' in page


@pytest.mark.parametrize("day", DAYS, ids=IDS)
def test_a_day_has_a_table_of_contents(day: Any) -> None:
    page = _day(day)
    ids = re.findall(r'\bid="([^"]+)"', page.split("<main>")[1].split("<script")[0])
    assert len(ids) == len(set(ids))
    for mark, lang in (("s", "en"), ("z", "zh-CN")):
        article = page.split(f'<article lang="{lang}">')[1].split("</article>")[0]
        heads = re.findall(rf'<h2 id="({mark}-\d+)">', article)
        assert len(heads) == article.count("<h2")
        contents = page.split(f'<nav class="toc" lang="{lang}"')[1].split("</nav>")[0]
        assert re.findall(r'href="#([^"]+)"', contents) == heads


@pytest.mark.parametrize("day", DAYS, ids=IDS)
def test_the_reader_decides_about_the_pull_request_before_the_answer_opens(day: Any) -> None:
    page = _day(day)
    assert (
        page.count(f'<div class="decide" data-right="{"yes" if day.review.approve else "no"}">') == 2
    )  # once in each language
    for part in page.split('<div class="decide"')[1:]:
        assert part.index("<button") < part.index("<details")


DECISIONS = [(d, c.decision) for d in DAYS for c in d.cells if c.decision]


def test_the_reader_has_to_decide_now_and_then() -> None:
    keys = [decision.key for _, decision in DECISIONS]
    assert len(keys) == len(set(keys))
    assert {d.slug for d, _ in DECISIONS} >= {"more_customers_want_a_person", "a_bad_day_at_the_provider"}


@pytest.mark.parametrize(("day", "decision"), DECISIONS, ids=[decision.key for _, decision in DECISIONS])
def test_a_decision_shows_what_follows_only_after_the_choice(day: Any, decision: Any) -> None:
    assert sum(c.ours for c in decision.choices) == 1
    page = _day(day)
    ours = "abcdef"[next(k for k, c in enumerate(decision.choices) if c.ours)]
    starts = [f' id="decide-{decision.key}-{lang}" data-key="{decision.key}" data-ours="{ours}"' for lang in kit.LANGS]
    boxes = [box for box in page.split('<div class="choose"') if box.startswith(tuple(starts))]
    assert [box.startswith(start) for box, start in zip(boxes, starts, strict=True)] == [
        True,
        True,
    ]  # once in each language
    for i, box in enumerate(boxes):
        box = box.split("</section>")[0]
        assert len(re.findall(r'<button data-v="[a-z]"', box)) == len(decision.choices)
        assert box.count('class="then" hidden') == len(decision.choices)
        notebook = _read(day.folder / kit.file_name(day.slug, kit.LANGS[i]))
        for c in decision.choices:
            assert json.dumps(c.label[i], ensure_ascii=False)[1:-1] in notebook


def test_what_is_skipped_in_the_browser_is_what_cannot_run_there() -> None:
    by_slug = {d.slug: [c.text[0] for c in d.cells if c.kind == "code"] for d in DAYS}
    for slug, cells in browser.SKIP.items():
        for n, why in cells.items():
            assert ("mlflow" in by_slug[slug][n]) == (why is browser.MLFLOW), (slug, n)
    for slug, codes in by_slug.items():  # MLflow writes into a database, which a page has not got
        if slug not in browser.NOT_HERE and slug != "one_conversation":
            assert {n for n, c in enumerate(codes) if "import mlflow" in c or "mlflow_for_an_hour" in c} <= set(
                browser.SKIP.get(slug, {})
            ), slug


def test_the_page_of_decisions_knows_every_decision() -> None:
    from decisions import PHASES, STOPS, decisions_page  # noqa: F401

    page = _read(kit.DAYS / "decisions.html")
    keys = {decision.key for _, decision in DECISIONS}
    on_page = {s.key for s in STOPS if s.key}
    assert on_page <= keys
    assert len(STOPS) == 15
    assert sorted({s.phase for s in STOPS}) == list(range(len(PHASES)))
    assert [s.phase for s in STOPS] == sorted(s.phase for s in STOPS)  # in the order of the wheel
    assert sum(not s.tool[0] for s in STOPS) == 3  # as the page says
    for s in STOPS:
        assert set(s.days) <= set(kit.ORDER)
    for key in on_page:
        day = next(d for d, decision in DECISIONS if decision.key == key)
        for lang in kit.LANGS:
            assert f"{day.folder.name}/index.html#decide-{key}-{lang}" in page
            assert f'id="decide-{key}-{lang}"' in _day(day)


def test_colors_have_names_so_that_the_dark_page_can_change_them() -> None:
    for name in ("pages", "daypages", "labelpage", "experimentpages"):
        source = _read(ROOT / "scripts" / "days" / f"{name}.py")
        assert not re.findall(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b(?!\w)", source), name
    style = _read(ROOT / "scripts" / "days" / "pagekit.py").split('CSS = """')[1].split('"""')[0]
    light, dark = (
        re.search(rf"{re.escape(start)}{{(.*?)}}", style, re.S) for start in (":root", ":root[data-theme=dark]")
    )
    assert light
    assert dark
    names = [set(re.findall(r"(--[\w-]+):", m[1])) for m in (light, dark)]
    assert names[0] == names[1]
    rest = style.replace(light[0], "").replace(dark[0], "")
    assert not re.findall(r"#[0-9a-fA-F]{3,8}\b", rest)


# ---- Running code in the page ----------------------------------------------------------------------------------------


def _plan(day: Any) -> dict[str, Any]:
    found = re.search(r'<script id="run" type="application/json">(.*?)</script>', _day(day), re.S)
    return dict(json.loads(found[1])) if found else {}


def test_most_days_run_in_the_page_and_the_others_say_why_not() -> None:
    cannot = {d.slug for d in DAYS if not _plan(d)}
    assert cannot == set(browser.NOT_HERE) == {"a_real_model", "another_teams_tools"}
    for day in DAYS:
        if day.slug in cannot:
            assert browser.NOT_HERE[day.slug][0] in _day(day)


@pytest.mark.parametrize("day", [d for d in DAYS if d.slug not in browser.NOT_HERE], ids=lambda d: d.slug)
def test_the_page_brings_everything_its_code_needs(day: Any) -> None:
    plan = _plan(day)
    assert plan == browser.plan(day)
    assert all((ROOT / name).is_file() for name in plan["files"])
    locked = {w["url"] for p in tomllib.loads(_read(ROOT / "uv.lock"))["package"] for w in p.get("wheels", [])}
    assert set(plan["wheels"]) <= locked
    cells = [c for c in day.cells if c.kind == "code"]
    assert all(0 <= int(n) < len(cells) for n in plan["skip"])
    assert _day(day).count('data-cell="') == 2 * len(cells)


def test_a_cell_needs_only_files_that_travel_with_the_page() -> None:
    for day in DAYS:
        if day.slug in browser.NOT_HERE:
            continue
        files = browser.plan(day)["files"]
        for cell in [c.text[0] for c in day.cells if c.kind == "code"]:
            for name in re.findall(r'load\("([^"]+)"', cell):
                assert f"days/data/{name}" in files, day.slug
