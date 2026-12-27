"""The pictures around the tutorial, made from the finished pages: the start page, the website in half a minute, and the card that is
shown when somebody shares a link.

    uv run --with playwright --with pillow python scripts/days/pictures.py [home] [tour] [social] [--browser chrome]

It needs Edge, Chrome or another Chromium that is installed already (`--browser`), and for `tour` the internet, because it really runs
code in a page. Run it again when the pages it shows have changed: the start page, days 1 and 17, and the cards.
"""

from __future__ import annotations

import argparse
import functools
import io
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops
from playwright.sync_api import Browser, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "images"
LANGS = ("en", "zh")
ADDRESS = "xinglin-li.github.io/ai-agent-engineer-tutorial"


@contextmanager
def served(folder: Path) -> Iterator[str]:
    """The pages as a small web server on this computer."""

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *args: Any) -> None: ...

    Quiet.extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript"}
    ThreadingHTTPServer.request_queue_size = 128  # a page asks for twenty files at once
    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(folder)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()


def name(stem: str, lang: str, ending: str) -> Path:
    return OUT / f"{stem}{'' if lang == 'en' else '.zh-CN'}.{ending}"


def screenshot(page: Any) -> Image.Image:
    return Image.open(io.BytesIO(page.screenshot())).convert("RGB")


def home(browser: Browser, site: str, lang: str) -> None:
    """The start page down to the end of the first week, without the menu."""
    page = browser.new_page(viewport={"width": 1200, "height": 905}, device_scale_factor=1.5)
    page.goto(f"{site}/days/index.html?lang={lang}")
    page.wait_for_timeout(500)
    top, end = page.evaluate("[document.querySelector('header'), document.querySelector('.week .days')].map(e => e.getBoundingClientRect().bottom + scrollY)")
    shot = page.screenshot(full_page=True, clip={"x": 0, "y": top, "width": 1200, "height": end - top + 24})
    picture = Image.open(io.BytesIO(shot)).convert("RGB")
    used = ImageChops.difference(picture, Image.new("RGB", picture.size, "white")).getbbox()
    assert used
    picture = picture.crop((max(0, used[0] - 24), max(0, used[1] - 24), min(picture.width, used[2] + 24), min(picture.height, used[3] + 24)))
    picture.quantize(128, dither=Image.Dither.NONE).save(name("home", lang, "png"), optimize=True)


# ---- The website in half a minute ----------------------------------------------------------------------------------------

WIDTH, HEIGHT, BAR, SCALE = 1060, 590, 58, 1.25
POINTER = """([x, y]) => { document.getElementById('pointer')?.remove(); const p = document.createElement('div'); p.id = 'pointer';
  p.style.cssText = `position:fixed;left:${x}px;top:${y}px;width:26px;height:26px;z-index:99;pointer-events:none`;
  p.innerHTML = '<svg viewBox="0 0 24 24"><path d="M4 2l15 11-7 1-4 7z" fill="#111" stroke="#fff" stroke-width="1.6"/></svg>'; document.body.append(p) }"""
SELECT = """(pre) => { pre.focus(); const walk = document.createTreeWalker(pre, NodeFilter.SHOW_TEXT); let node;
  while ((node = walk.nextNode())) if (node.data.startsWith('# ')) break;
  const range = document.createRange(); range.selectNodeContents(node); getSelection().removeAllRanges(); getSelection().addRange(range) }"""
Show = Callable[[int], None]


def _point(page: Any, thing: Any) -> None:
    box = thing.bounding_box()
    page.evaluate(POINTER, [box["x"] + box["width"] * 0.62, box["y"] + box["height"] * 0.55])


def _scroll(page: Any, thing: Any, top: int) -> None:
    thing.evaluate("(e, top) => scrollBy({top: e.getBoundingClientRect().top - top, behavior: 'instant'})", top)
    page.wait_for_timeout(250)


def _decide(page: Any, site: str, lang: str, show: Show) -> None:
    page.goto(f"{site}/days/index.html?lang={lang}")
    button = page.locator(".try button").first
    _scroll(page, page.locator(".top"), 82)
    _point(page, button)
    show(2600)
    button.click()
    _scroll(page, page.locator(".try"), 72)
    _point(page, button)
    show(4600)


def _data(page: Any, site: str, lang: str, show: Show) -> None:
    page.goto(f"{site}/days/17_the_process_dies/index.html?lang={lang}")
    door = page.locator(f"article[lang^={lang}] .invite .big")
    _scroll(page, page.locator(f"article[lang^={lang}] .invite"), 92)
    _point(page, door)
    show(2400)
    door.click()
    page.wait_for_load_state()
    _scroll(page, page.locator("h2").first, 78)
    show(3800)


def _run(page: Any, site: str, lang: str, show: Show) -> None:
    page.goto(f"{site}/days/01_one_conversation/index.html?lang={lang}")
    cell = page.locator(f"article[lang^={lang}] .cell[data-cell='15']")
    _scroll(page, cell, 150)
    code, button = cell.locator("pre").first, cell.locator(".play")
    code.evaluate(SELECT)
    show(1700)
    page.keyboard.type("for p in broker.positions(account_id):")
    show(700)
    page.keyboard.press("Enter")
    page.keyboard.type("    total += p.qty * broker.quote(p.symbol)")
    show(900)
    _point(page, button)
    show(900)
    button.click()
    page.wait_for_function("cell => !cell.classList.contains('busy')", arg=cell.element_handle(), timeout=120_000)
    if "✓" not in cell.locator(".out").inner_text():
        raise SystemExit("the exercise of day 1 was not solved: " + cell.inner_text()[:400])
    show(3400)


def _review(page: Any, site: str, lang: str, show: Show) -> None:
    page.goto(f"{site}/days/01_one_conversation/index.html?lang={lang}")
    choice = page.locator(f"article[lang^={lang}] .decide")
    _scroll(page, choice, 330)
    _point(page, choice.locator("button").first)
    show(3000)
    choice.locator("button").first.click()
    _scroll(page, choice, 220)
    page.evaluate("document.getElementById('pointer').remove()")
    show(4600)


def _card(page: Any, site: str, lang: str, show: Show) -> None:
    page.goto(f"{site}/days/cards.html?lang={lang}")
    for _ in range(page.evaluate("DECK.findIndex(card => card.q[0].includes('idempotency key'))")):
        page.keyboard.press("ArrowRight")
    _point(page, page.locator("#flip"))
    show(1900)
    page.locator("#flip").click()
    show(3600)


SCENES: tuple[tuple[tuple[str, str], Callable[[Any, str, str, Show], None]], ...] = (
    (("Make a decision", "做一个决定"), _decide),
    (("See what real data looks like", "看看真实数据长什么样"), _data),
    (("Write code, and run it in the page", "写代码，在网页里直接跑"), _run),
    (("Review a colleague’s change", "审同事的改动"), _review),
    (("Keep what matters", "把要点记住"), _card),
)
FRAME = """<body style="margin:0;background:#fff;font:600 21px 'Segoe UI','Microsoft YaHei',system-ui;color:#1d2430"><div style="height:57px;border-bottom:1px solid #d5dce5;display:flex;align-items:center;gap:26px;padding:0 24px;box-sizing:border-box">
<span style="white-space:nowrap">CAPTION</span><span style="flex:1"></span><span style="white-space:nowrap">DOTS</span><span style="font:15px 'Segoe UI',system-ui;color:#5b6675;border:1px solid #d5dce5;border-radius:20px;padding:4px 16px;white-space:nowrap">ADDRESS</span></div></body>"""


def tour(browser: Browser, site: str, lang: str) -> None:
    """What one can do on the website, as a moving picture: somebody decides, looks, writes code and runs it, reviews, and keeps a card."""
    i = LANGS.index(lang)
    frames: list[tuple[Image.Image, int, int]] = []  # picture, milliseconds, scene
    for n, (caption, act) in enumerate(SCENES):
        bar = browser.new_page(viewport={"width": WIDTH, "height": BAR}, device_scale_factor=SCALE)
        dots = "".join(f'<i style="display:inline-block;width:8px;height:8px;border-radius:50%;margin-left:7px;background:{"#0b5cad" if k == n else "#d5dce5"}"></i>' for k in range(len(SCENES)))
        bar.set_content(FRAME.replace("CAPTION", caption[i]).replace("DOTS", dots).replace("ADDRESS", ADDRESS))
        top = screenshot(bar)
        bar.close()
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=SCALE, color_scheme="light")

        def show(milliseconds: int, page: Any = page, top: Image.Image = top, n: int = n) -> None:
            page.wait_for_timeout(250)
            below = screenshot(page)
            whole = Image.new("RGB", (below.width, top.height + below.height), "white")
            whole.paste(top, (0, 0))
            whole.paste(below, (0, top.height))
            frames.append((whole, milliseconds, n))

        act(page, site, lang, show)
        page.close()
    colors = few_colors([picture for picture, *_ in frames])
    small = [picture.quantize(palette=colors, dither=Image.Dither.NONE) for picture, *_ in frames]
    small[0].save(name("tour", lang, "gif"), save_all=True, append_images=small[1:], duration=[ms for _, ms, _ in frames], loop=0, optimize=True, disposal=1)


SOCIAL = """<style>*{box-sizing:border-box}body{margin:0;width:1280px;height:640px;background:#fff;font-family:"Segoe UI","Microsoft YaHei",system-ui,sans-serif;color:#1d2430;display:grid;grid-template-columns:660px 1fr;gap:44px;padding:78px 64px 56px}
h1{font-size:58px;line-height:1.12;margin:0 0 18px;letter-spacing:-.5px}h2{font-size:30px;font-weight:600;margin:0 0 26px;color:#5b6675}p{font-size:25px;line-height:1.45;margin:0 0 30px}
.row{display:flex;gap:34px;font-size:21px;color:#5b6675}.row b{display:block;font-size:34px;color:#0b5cad}
.m{border:1.5px solid #dbe2ea;border-radius:5px 18px 18px 18px;padding:16px 20px;margin:0 0 18px;font-size:21px;line-height:1.42}.m small{display:block;color:#5b6675;font-size:17px;margin-bottom:4px}.m:nth-child(2){margin-left:28px}</style>
<div><h1>Your first month as an AI&nbsp;agent engineer</h1><h2>当 AI Agent 工程师的第一个月</h2><p>A tutorial that simulates the job: real data, real code, real models. No graphics card, no API key.</p>
<div class="row"><span><b>25</b>workdays</span><span><b>CARDS</b>cards to know by heart</span><span><b>EXPERIMENTS</b>experiments</span></div></div>
<div><div class="m"><small>Tom · customer support</small>A customer bought 10 shares last night. This morning there are <b>20</b> in the account.</div>
<div class="m"><small>Sofia · product</small>Our agent gets <b>21 of 177</b> questions right. The supplier says: buy the bigger model.</div>
<div class="m"><small>Priya · compliance</small>Nobody was ever sued for an average. Show me what got <b>worse</b>.</div></div>"""


def social(browser: Browser, site: str, lang: str) -> None:
    """The card for shared links; one for both languages."""
    if lang != "en":
        return
    page = browser.new_page(viewport={"width": 1280, "height": 640})
    page.goto(f"{site}/days/cards.html")
    cards = page.evaluate("DECK.length")
    experiments = len(list((ROOT / "notebooks").glob("*.ipynb")))
    page.set_content(SOCIAL.replace("CARDS", str(cards)).replace("EXPERIMENTS", str(experiments)))
    page.wait_for_timeout(300)
    screenshot(page).quantize(128, dither=Image.Dither.NONE).save(OUT / "social.png", optimize=True)


def few_colors(pictures: list[Image.Image], n: int = 128) -> Image.Image:
    """A palette for all pictures together, in which the colors with a meaning are exact."""
    together = Image.new("RGB", (pictures[0].width, pictures[0].height * len(pictures)))
    for k, picture in enumerate(pictures):
        together.paste(picture, (0, k * picture.height))
    exact = [(255, 255, 255), (29, 36, 48), (11, 92, 173), (228, 232, 238), (91, 102, 117), (207, 68, 55), (179, 55, 43), (31, 122, 70)]
    table = (together.quantize(n, method=Image.Quantize.MEDIANCUT, kmeans=2).getpalette() or [])[: 3 * n]
    for k in range(0, len(table), 3):
        if min(table[k : k + 3]) > 243:  # nearly white is white: a tinted page would look dirty
            table[k : k + 3] = (255, 255, 255)
        nearest = min(exact, key=lambda color: sum((x - y) ** 2 for x, y in zip(color, table[k : k + 3], strict=True)))
        if sum((x - y) ** 2 for x, y in zip(nearest, table[k : k + 3], strict=True)) < 60:
            table[k : k + 3] = nearest
    table += [value for color in exact for value in color]
    palette = Image.new("P", (1, 1))
    palette.putpalette(table + [0] * (768 - len(table)))
    return palette


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("which", nargs="*", help="home, tour, social; without a name all of them")
    args.add_argument("--browser", default="msedge", help="msedge, chrome, or chromium after `playwright install chromium`")
    options = args.parse_args()
    with served(ROOT) as site, sync_playwright() as p:
        channel = None if options.browser == "chromium" else options.browser
        browser = p.chromium.launch(channel=channel, args=["--disable-gpu"])
        for make in (home, tour, social):
            if not options.which or make.__name__ in options.which:
                for lang in LANGS:
                    make(browser, site, lang)
        browser.close()
    for path in sorted(OUT.iterdir()):
        print(f"{path.name}: {path.stat().st_size / 1024:,.0f} KB")
