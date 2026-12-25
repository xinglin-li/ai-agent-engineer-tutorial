# Helping out · 参与

**A sentence you had to read twice is a bug.** So is a word nobody explained, a number that does not match, a cell that does not run. Please [open an issue](https://github.com/xinglin-li/ai-agent-engineer-tutorial/issues/new/choose) and say which day and which sentence. You do not need to know how to fix it. Chinese and English are both fine.

**读了两遍才懂的句子，就是 bug。** 没人解释的词、对不上的数字、跑不起来的格子，也都是。请[提一个 issue](https://github.com/xinglin-li/ai-agent-engineer-tutorial/issues/new/choose)，说明是哪一天、哪一句。不知道怎么改也没关系，中文英文都行。

## Changing a day

The notebooks and pages in `days/` are written by a script. Edit the source, never the result:

| You want to change | Edit |
|---|---|
| the text or code of a day | `scripts/days/content/<name of the day>.py` (both languages stand next to each other) |
| the page “the data up close” | `scripts/days/pages.py` |
| the explanation of a word | `scripts/days/glossary.py` |
| a Python note | `scripts/days/python_notes.py` |
| the list of experiments | `scripts/days/experiments.py` |

Then build and look:

```
uv run --group days python scripts/days/build.py 5      # runs day 5 in both languages, then writes all pages
uv run --group days python scripts/days/build.py pages  # only the pages and lists
uv run pytest
```

Day 3 needs a real model, so its results are recorded: `scripts/days/record.py` explains how.

The pictures in the READMEs show the website. When it changes, `scripts/days/pictures.py` takes them again. When the code of a day changes, `scripts/days/run_in_browser.py` presses *Run* on every cell of its web page and tells you whether the same results appear there.

## How we write

- Say what happens before you name it. The technical term comes second, and it is linked to the glossary.
- Every number stands in a file or comes out of a cell. No “about 10 times faster” without a measurement.
- Say what is real and what is invented, and what a result does *not* show.
- Short code. One idea per cell, and a comment where a beginner would stop.
- Both languages say the same thing, each in its own way. No translation word by word.

## Rules for the data

No records of real customers. Pieces of other people's data keep their license; add them to the table in [`days/data/README.md`](days/data/README.md). Nothing here is trained on the output of models whose terms forbid it.
