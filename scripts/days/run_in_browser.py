"""Presses "Run" on every code cell of the days in a real browser, and compares what appears with what the notebook has saved.

    uv run --group days --with playwright python scripts/days/run_in_browser.py [day numbers] [--lang en zh] [--browser chrome]

It needs Edge, Chrome or another Chromium that is installed already, and the internet: the pages fetch Python itself from a CDN. With
`--site https://xinglin-li.github.io/ai-agent-engineer-tutorial` it tries the published pages instead of the files here.
"""

from __future__ import annotations

import argparse
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "content")]

from playwright.sync_api import sync_playwright  # noqa: E402

from browser import NOT_HERE, SKIP  # noqa: E402
from build import all_days  # noqa: E402
from kit import ROOT, Day  # noqa: E402
from pictures import served  # noqa: E402

# What a cell shows: its text without differences in white space, and how many pictures.
SHOWN = "box => { const o = box.querySelector('.out'); return o ? o.innerText.replace(/\\s+/g, ' ').trim() + ' ' + o.querySelectorAll('img').length : '' }"


def try_day(site: str, channel: str | None, day: Day, lang: str) -> tuple[bool, str]:
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=channel, args=["--disable-gpu"])
        page = browser.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)[:200]))
        page.goto(f"{site}/days/{day.folder.name}/index.html?lang={lang}")
        cells = page.locator(f"article[lang={'en' if lang == 'en' else 'zh-CN'}] .cell[data-cell]")
        began, right, wrong = time.time(), 0, []
        for n in range(cells.count()):
            if n in SKIP.get(day.slug, {}):
                continue
            cell = cells.nth(n)
            saved = cell.evaluate(SHOWN)
            cell.locator(".play").click()
            page.wait_for_function("box => !box.classList.contains('busy')", arg=cell.element_handle(), timeout=120_000)
            now = cell.evaluate(SHOWN)
            if now == saved:
                right += 1
            else:
                wrong.append(f"    cell {n}: {cell.locator('.note').first.inner_text()}\n      saved {saved[:300]!r}\n      now   {now[:300]!r}")
        browser.close()
    line = f"day {day.number} {lang}: {right} of {right + len(wrong)} cells show what is saved, {time.time() - began:.0f} s"
    return not wrong and not errors, "\n".join([line, *wrong, *errors])


def main() -> int:
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("days", nargs="*", type=int)
    args.add_argument("--lang", nargs="*", default=["en", "zh"])
    args.add_argument("--site", help="the address of published pages; without it the files here")
    args.add_argument("--browser", default="msedge", help="msedge, chrome, or chromium after `playwright install chromium`")
    args.add_argument("--at-once", type=int, default=5)
    options = args.parse_args()
    days = [d for d in all_days() if d.slug not in NOT_HERE and (not options.days or d.number in options.days)]
    jobs = [(d, lang) for d in days for lang in options.lang]
    channel = None if options.browser == "chromium" else options.browser
    good = True
    with served(ROOT) as here, ThreadPoolExecutor(options.at_once) as pool:
        site: Any = (options.site or here).rstrip("/")
        for fine, text in pool.map(lambda job: try_day(site, channel, *job), jobs):
            print(text, flush=True)
            good = good and fine
    print("all as saved" if good else "NOT all as saved")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
