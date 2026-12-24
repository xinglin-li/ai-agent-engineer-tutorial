"""Builds the lessons: two notebooks and one data page per lesson, the page index and the glossary.

    python scripts/lessons/build.py            everything
    python scripts/lessons/build.py 3 4        lessons 3 and 4 only
    python scripts/lessons/build.py pages      only the data pages, the index and the glossary

Edit the lesson modules here, never the notebooks in lessons/: they are written, run and saved by this script.
"""

from __future__ import annotations

import importlib
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from kit import FILE, GLOSSARY, LANGS, ROOT, Lesson, glossary_markdown, notebook, run, save  # noqa: E402


def modules() -> list[str]:
    return sorted(p.stem for p in HERE.glob("l[0-9][0-9]_*.py"))


def all_lessons() -> list[Lesson]:
    return [importlib.import_module(name).LESSON for name in modules()]


def build_notebook(number: int, lang: str) -> str:
    lessons = all_lessons()
    at = next(i for i, lesson in enumerate(lessons) if lesson.number == number)
    before = lessons[at - 1] if at else None
    after = lessons[at + 1] if at + 1 < len(lessons) else None
    lesson, began = lessons[at], time.time()
    lesson.folder.mkdir(parents=True, exist_ok=True)
    nb = notebook(lesson, lang, before, after, len(lessons))
    run(nb, lesson.folder)
    path = lesson.folder / FILE[lang]
    save(nb, path)
    return f"{lesson.folder.name}/{path.name}: {len(nb.cells)} cells, {time.time() - began:.0f} s, {path.stat().st_size // 1024} KB"


def main(args: list[str]) -> None:
    numbers = [int(a) for a in args if a.isdigit()] or ([] if "pages" in args else [x.number for x in all_lessons()])
    jobs = [(n, lang) for n in numbers for lang in LANGS]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for line in pool.map(build_notebook, *zip(*jobs, strict=True)) if jobs else []:
            print(line, flush=True)
    importlib.import_module("pages").build(all_lessons())
    for lang in LANGS:
        (ROOT / "docs" / GLOSSARY[lang].rsplit("/", 1)[1]).write_text(glossary_markdown(lang), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1:])
