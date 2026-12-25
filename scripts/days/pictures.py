"""The pictures around the tutorial, made from the finished pages: the start page, one day in half a minute, and the card that is
shown when somebody shares a link.

    uv run --with playwright --with pillow python scripts/days/pictures.py [home] [day] [social] [--browser chrome]

It needs Edge, Chrome or another Chromium that is installed already (`--browser`). Run it again when the pages it shows have changed:
the start page, day 17, its data page, and the cards.
"""

from __future__ import annotations

import argparse
import functools
import io
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops
from playwright.sync_api import Browser, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "images"
LANGS = ("en", "zh")
DAY = "17_the_process_dies/index.html"
DATA = "17_the_process_dies/data.html"

# caption in both languages, page, which piece of it, seconds on the screen, enlargement
SCENES: list[tuple[tuple[str, str], str, str, float, float]] = [
    (("A message arrives", "早上来了消息"), DAY, "inbox", 3.4, 1.42),
    (("You look at what went wrong", "你先看哪里出了错"), DAY, "code 0", 3.8, 1.42),
    (("You repair it, and run it again", "你改好它，再跑一遍"), DAY, "code 1", 4.4, 1.36),
    (("You kill the program on purpose, and read the data", "你故意把程序杀掉，再看留下的数据"), DATA, "data", 4.0, 1.12),
    (("You tell the team what you found", "你把结论讲给团队听"), DAY, "stand-up", 5.0, 1.32),
    (("A card keeps what matters", "要点留在一张卡片上"), "cards.html", "card", 2.2, 1.45),
    (("A card keeps what matters", "要点留在一张卡片上"), "cards.html", "open card", 3.6, 1.45),
]
WIDTH, HEIGHT, SCALE = 900, 440, 1.35
CARD = "idempotency key"

# Finds the piece of the page and returns its HTML.
PICK = r"""([what, lang]) => {
  const shown = e => e.offsetParent !== null, all = q => [...document.querySelectorAll(q)].filter(shown);
  const after = (h, n) => { const out = []; for (let e = h.nextElementSibling; e && out.length < n; e = e.nextElementSibling) out.push(e); return out };
  const head = (en, zh) => all('h2').find(e => e.textContent.trim().startsWith(lang === 'en' ? en : zh));
  let got = [];
  if (what === 'inbox') got = after(head('Your inbox', '早上收到'), 2);
  if (what.startsWith('code')) got = [all('.cell').filter(c => c.querySelector('.code'))[+what.slice(5)]];
  if (what === 'stand-up') got = after(head('What you say', '明天站会'), 1);
  if (what === 'data') { const t = all('table')[0], box = t.closest('.scroll') || t; let e = box.previousElementSibling; while (!shown(e)) e = e.previousElementSibling; got = [e, box] }
  if (what.endsWith('card')) got = [document.getElementById('flip')];
  return got.map(e => e.outerHTML).join('');
}"""

# Shows that piece alone, large, under its caption. Of a code cell only the decisive lines, and comments only where the line stays short.
STAGE = r"""([inner, caption, n, total, size]) => {
  const dots = Array.from({length: total}, (_, k) => `<i style="display:inline-block;width:8px;height:8px;border-radius:50%;margin-left:7px;background:${k === n ? '#0b6e4f' : '#d5dbe1'}"></i>`).join('');
  document.body.innerHTML = `<div style="position:fixed;inset:0;background:#fff;display:flex;flex-direction:column">
    <div style="display:flex;align-items:center;justify-content:space-between;padding:20px 34px 12px;border-bottom:1px solid #e3e7eb">
      <b style="font-size:23px;color:#17202a">${caption}</b><span style="white-space:nowrap">${dots}</span></div>
    <div id="stage" style="flex:1;overflow:hidden;padding:18px 34px 0;zoom:${size}">${inner}</div></div>`;
  document.querySelectorAll('#stage button').forEach(b => b.remove());
  const FROM = ['broker = TinyBroker()', 'broker = SafeBroker()'];
  document.querySelectorAll('#stage .code pre').forEach(pre => {
    let lines = pre.innerHTML.split('\n').map(line => { const box = document.createElement('div'); box.innerHTML = line;
      const c = box.querySelector('.c1'); if (!c || box.textContent.trim() === c.textContent.trim()) return [box.textContent, line];
      const note = c.textContent; while (c.nextSibling) c.nextSibling.remove(); c.remove();
      const code = box.textContent.trimEnd(), html = box.innerHTML.replace(/(<span class="w">\s*<\/span>|\s)+$/, '');
      const wide = [...note].reduce((n, x) => n + (x.charCodeAt(0) > 255 ? 2 : 1), code.length + 3);
      return [code, wide <= 72 ? `${html}   <span class="c1">${note}</span>` : html] });
    const at = lines.findIndex(([text]) => FROM.some(f => text.includes(f)));
    pre.innerHTML = lines.slice(Math.max(at, 0)).map(([, h]) => h).join('\n').trimEnd() });
  const css = document.createElement('style');
  css.textContent = `#stage blockquote{border:1px solid #dfe4e8;border-radius:12px;padding:10px 18px;margin:0 0 12px;max-width:none;color:#17202a;background:#fff} #stage blockquote p{margin:3px 0}
    #stage .card{border:1px solid #dfe4e8;border-radius:14px;padding:18px 22px;min-height:150px} #stage .card h2{margin:12px 0 8px} #stage p{max-width:none}`;
  document.head.append(css);
  const s = document.getElementById('stage'); return s.scrollHeight - s.clientHeight;
}"""


@contextmanager
def served(folder: Path) -> Iterator[str]:
    """The pages as a small web server on this computer."""

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *args: Any) -> None: ...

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
    page.goto(f"{site}/index.html?lang={lang}")
    page.wait_for_timeout(500)
    top, end = page.evaluate("[document.querySelector('header'), document.querySelector('.week .days')].map(e => e.getBoundingClientRect().bottom + scrollY)")
    shot = page.screenshot(full_page=True, clip={"x": 0, "y": top, "width": 1200, "height": end - top + 24})
    picture = Image.open(io.BytesIO(shot)).convert("RGB")
    used = ImageChops.difference(picture, Image.new("RGB", picture.size, "white")).getbbox()
    assert used
    picture = picture.crop((max(0, used[0] - 24), max(0, used[1] - 24), min(picture.width, used[2] + 24), min(picture.height, used[3] + 24)))
    picture.quantize(128, dither=Image.Dither.NONE).save(name("home", lang, "png"), optimize=True)


def day(browser: Browser, site: str, lang: str) -> None:
    """One day in half a minute, as a moving picture."""
    i = LANGS.index(lang)
    captions = list(dict.fromkeys(caption[i] for caption, *_ in SCENES))
    frames: list[tuple[Image.Image, int]] = []
    page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=SCALE)
    for caption, url, what, seconds, size in SCENES:
        page.goto(f"{site}/{url}?lang={lang}")
        page.wait_for_timeout(400)
        if what.endswith("card"):
            place = page.evaluate("word => DECK.findIndex(card => card.q[0].includes(word))", CARD)
            for _ in range(place):
                page.keyboard.press("ArrowRight")
            if what == "open card":
                page.click("#flip")
            page.wait_for_timeout(150)
        piece = page.evaluate(PICK, [what, lang])
        too_much = page.evaluate(STAGE, [piece, caption[i], captions.index(caption[i]), len(captions), size])
        if too_much > 1:
            raise SystemExit(f"“{caption[i]}”: {too_much} pixels do not fit into the picture")
        page.wait_for_timeout(150)
        frames.append((screenshot(page), int(seconds * 1000)))

    pictures, times = [], []
    for (picture, milliseconds), (following, _) in zip(frames, frames[1:] + frames[:1], strict=True):
        pictures += [picture, Image.blend(picture, following, 0.35), Image.blend(picture, following, 0.7)]
        times += [milliseconds, 60, 60]
    colors = few_colors([picture for picture, _ in frames])
    small = [picture.quantize(palette=colors, dither=Image.Dither.NONE) for picture in pictures]
    small[0].save(name("day", lang, "gif"), save_all=True, append_images=small[1:], duration=times, loop=0, optimize=True, disposal=1)


SOCIAL = """<style>*{box-sizing:border-box}body{margin:0;width:1280px;height:640px;background:#fff;font-family:"Segoe UI","Microsoft YaHei",system-ui,sans-serif;color:#1d2430;display:grid;grid-template-columns:660px 1fr;gap:44px;padding:78px 64px 56px}
h1{font-size:58px;line-height:1.12;margin:0 0 18px;letter-spacing:-.5px}h2{font-size:30px;font-weight:600;margin:0 0 26px;color:#5b6675}p{font-size:25px;line-height:1.45;margin:0 0 30px}
.row{display:flex;gap:34px;font-size:21px;color:#5b6675}.row b{display:block;font-size:34px;color:#0b5cad}
.m{border:1.5px solid #dbe2ea;border-radius:5px 18px 18px 18px;padding:16px 20px;margin:0 0 18px;font-size:21px;line-height:1.42}.m small{display:block;color:#5b6675;font-size:17px;margin-bottom:4px}.m:nth-child(2){margin-left:28px}</style>
<div><h1>Your first month as an AI&nbsp;agent engineer</h1><h2>当 AI Agent 工程师的第一个月</h2><p>A tutorial that simulates the job: real data, real code, real models. No graphics card, no API key.</p>
<div class="row"><span><b>20</b>workdays</span><span><b>CARDS</b>cards to know by heart</span><span><b>EXPERIMENTS</b>experiments</span></div></div>
<div><div class="m"><small>Tom · customer support</small>A customer bought 10 shares last night. This morning there are <b>20</b> in the account.</div>
<div class="m"><small>Sofia · product</small>Our agent gets <b>21 of 177</b> questions right. The supplier says: buy the bigger model.</div>
<div class="m"><small>Mei · team lead</small>Nobody touches anything until we know what it is. You have the log.</div></div>"""


def social(browser: Browser, site: str, lang: str) -> None:
    """The card for shared links; one for both languages."""
    if lang != "en":
        return
    page = browser.new_page(viewport={"width": 1280, "height": 640})
    page.goto(f"{site}/cards.html")
    cards = page.evaluate("DECK.length")
    experiments = len(list((ROOT / "notebooks").glob("*.ipynb")))
    page.set_content(SOCIAL.replace("CARDS", str(cards)).replace("EXPERIMENTS", str(experiments)))
    page.wait_for_timeout(300)
    screenshot(page).quantize(128, dither=Image.Dither.NONE).save(OUT / "social.png", optimize=True)


def few_colors(pictures: list[Image.Image], n: int = 120) -> Image.Image:
    """A palette for all pictures together, in which white, black and the colors with a meaning are exact."""
    together = Image.new("RGB", (pictures[0].width, pictures[0].height * len(pictures)))
    for k, picture in enumerate(pictures):
        together.paste(picture, (0, k * picture.height))
    common = [color for _, color in sorted(together.getcolors(1 << 24) or [], reverse=True)]
    exact = [(255, 255, 255), (11, 110, 79), (213, 219, 225), (23, 32, 42)]
    exact.append(next((r, g, b) for r, g, b in common if r > 130 and g < 50 and b < 50))  # red letters
    exact.append(next((r, g, b) for r, g, b in common if r > 180 and g < 90 and b < 90))  # the line under them
    exact.append(next((r, g, b) for r, g, b in common if b > 150 and r < 50))  # links
    table = (together.quantize(n, method=Image.Quantize.MEDIANCUT, kmeans=2).getpalette() or [])[: 3 * n]
    for k in range(0, len(table), 3):
        nearest = min(exact, key=lambda color: sum((x - y) ** 2 for x, y in zip(color, table[k : k + 3], strict=True)))
        if sum((x - y) ** 2 for x, y in zip(nearest, table[k : k + 3], strict=True)) < 200:
            table[k : k + 3] = nearest
    table += [value for color in exact for value in color]
    palette = Image.new("P", (1, 1))
    palette.putpalette(table + [0] * (768 - len(table)))
    return palette


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("which", nargs="*", help="home, day, social; without a name all of them")
    args.add_argument("--browser", default="msedge", help="msedge, chrome, or chromium after `playwright install chromium`")
    options = args.parse_args()
    with served(ROOT / "days") as site, sync_playwright() as p:
        channel = None if options.browser == "chromium" else options.browser
        browser = p.chromium.launch(channel=channel, args=["--disable-gpu"])
        for make in (home, day, social):
            if not options.which or make.__name__ in options.which:
                for lang in LANGS:
                    make(browser, site, lang)
        browser.close()
    for path in sorted(OUT.iterdir()):
        print(f"{path.name}: {path.stat().st_size / 1024:,.0f} KB")
