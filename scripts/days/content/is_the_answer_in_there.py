"""From a PDF to searchable pieces, and what gets lost on the way."""

from kit import Card, Day, Message, Review, code, exercise, md

DAY = Day(
    slug="is_the_answer_in_there",
    title=("Is the answer in there at all? From a PDF to searchable pieces", "答案到底在不在里面？从 PDF 到能搜的小块"),
    goal=(
        "Turn a real annual report into pieces a computer can search, and catch the two places where answers get lost.",
        "把一份真实的年报变成电脑能搜的小块，抓住答案最容易丢的两个地方。",
    ),
    topics="RAG · PDF parsing · chunking",
    asked=("Your RAG system gives poor answers. Where do you look first?", "RAG 的答案很差，你先查哪里？"),
    minutes=50,
    real=(
        "We use published financial statements, the original questions and the recorded output of five parsers",
        "财报和考题来自公开资料，解析结果由五个程序实际运行得出",
    ),
    words=["knowledge-base", "filing", "rag", "pdf-parser", "chunk", "evidence", "financebench"],
    inbox=[
        Message(
            "tom",
            "9:05",
            (
                "A customer asked about Amazon's net service sales in 2017. The assistant said 118,573. The report says 59,293. Both are in millions of dollars. Did the model mix up two rows?",
                "有位客户问亚马逊 2017 年的服务收入。年报用百万美元作单位，服务收入那行写着 59,293，助手却答了 118,573。它是不是看串行了？",
            ),
        ),
        Message("mei", "9:12", ("Leave the model alone for now. First look at what we *give* it to read.", "先别动模型。先看看我们**喂给它**的是什么。")),
    ],
    cells=[
        md(
            """
## The situation

Customers also ask questions like “How much did 3M spend on new equipment in 2018?” The answer is in a 160-page {{filing|annual report}}.
We search the reports for relevant passages, then give those passages to the model to write an answer. This is {{rag|retrieval-augmented generation (RAG)}}.

Most teams start by improving the search. But a search cannot find a word that was lost when the PDF was read, and it cannot return a table in one
piece if the table was cut in two. So the first question comes before any search:

> **Is the answer in our {{knowledge-base}}, and is it in one piece?**

Two steps build the knowledge base, and each can break something:

```text
PDF file  ──(1) parse──►  plain text  ──(2) cut──►  chunks  ──►  search ({{#finding_the_right_page}})
              a table may                a table may
              fall apart                 be cut in half
```
""",
            """
## 场景

客户还会问“3M 2018 年买新设备花了多少钱？”答案在一份 160 页的{{filing|年报}}里。我们先从财报中找出相关段落，再把这些段落交给模型，让它据此生成回答。这叫{{rag|检索增强生成（RAG）}}。

多数团队一上来就去改进搜索。可是读 PDF 的时候已经丢掉的字，再好的搜索也找不回来；一张表被切成了两半，搜索也没法完整地交还给你。所以在搜索之前，要先问一句：

> **答案在不在我们的{{knowledge-base|知识库}}里？是不是完整的一块？**

建知识库分两步，每一步都可能弄坏东西：

```text
PDF 文件  ──(1) 解析──►  纯文字  ──(2) 切块──►  一块一块  ──►  搜索（{{#finding_the_right_page}}）
              表格可能                  表格可能
              被拆散                    被切成两半
```
""",
        ),
        md(
            """
## Step 1 · Look at a page

Here is page 38 of Amazon's 2017 annual report. A person reads it without trouble: labels on the left, three years on the right.
""",
            """
## 第 1 步 · 先看一页

这是 Amazon 2017 年年报的第 38 页。人看毫不费力：左边是项目名，右边是三年的数。
""",
        ),
        code("""
from IPython.display import Image

Image("amazon_2017_page_38.jpg", width=720)
"""),
        md(
            """
On the page you can see a row. A {{pdf-parser|parser}} may only have the words and their positions to go on.
It must work out which numbers belong to each label. Compare two programs reading the same table.
""",
            """
人一眼能看出哪些数属于同一行。{{pdf-parser|解析器}}拿到的却可能只有文字和它们在页面上的位置，得自己判断每组数字对应哪个项目。下面是两个免费程序读同一张表的结果。
""",
        ),
        code("""
from tradeassist.notebook import excerpt, load, table

parsers = load("five_parsers.json")
page = parsers["example"]["text"]                           # «{"pypdf": "the text it read", "pdfplumber": "...", ...}|{"pypdf": "它读出来的文字", "pdfplumber": "……", ...}»

def part(text, first, last):
    \"\"\"«The lines from the one that holds `first` to the one that holds `last`.|从含有 first 的那行，到含有 last 的那行。»\"\"\"
    lines = text.splitlines()
    begin = next(i for i, line in enumerate(lines) if first in line)
    end = next(i for i, line in enumerate(lines) if last in line)
    return "\\n".join(lines[begin:end + 1])

for name in ("pypdf", "pdfplumber"):
    print("=====", name)
    print(part(page[name], "Year Ended December 31", "118,573"))
    print()
"""),
        md(
            """
Every character is there in both. But look where `Net product sales` ended up in the first version: at the end of the line with the years, while its three numbers
stand on the next line. The label and the numbers have come apart by one line.

A model that reads this can easily connect a label with the wrong row. The answer it writes will look perfectly normal.

## Step 2 · Two ways to measure, and one of them is blind

The obvious test: how many of the page's words and numbers are still there? To count that, somebody has to know what stands on the page. {{financebench}} helps: with each answer it also holds the text of the page where the answer stands, 168 pages in all. Code compares each parser's text with that.
""",
            """
两边一个字都没少。可是在第一个版本里，`Net product sales` 挂到了年份那一行的末尾，它的三个数却在下一行：项目名和数字错开了一行。

模型读到这样的文字，很容易把项目名和别的一行数字配到一起。它写出来的答案，看上去完全正常。

## 第 2 步 · 两种量法，有一种看不见问题

最容易想到的办法：这一页的字和数，还剩多少？要数这个，先得有人知道这一页本来写了什么。正好，{{financebench}} 给每个答案都附上了它所在那一页的文字，一共 168 页。拿每个解析器读出来的去和它比，这件事代码就能做。
""",
        ),
        code("""
names = ["pypdf", "pdfplumber", "Docling", "granite-docling 2B", "PaddleOCR-VL 0.9B"]
pages = parsers["scores"]                                   # «168 pages; for each program five numbers. Their names are printed first|168 页，每页每个程序五个数；先把五个数的名字打印出来»
print(parsers["columns"])
print("pypdf:", pages[0]["pypdf"])

rows = []
for name in names:
    kept = [page_scores[name][4] for page_scores in pages]  # «number 4 is "words kept"; counting starts at 0|第 4 个是“还在的字”，从 0 开始数»
    rows.append([name, f"{sum(kept) / len(kept):.1%}"])
table(["«parser|解析器»", "«words still there|字还在»"], rows)
"""),
        md(
            """
By this measure the first two are almost perfect, and the three modern programs, which look at the page as a picture, are slightly worse. Now a second measure: is a label **still on the same line** as its numbers? For each row of the tables, code looks for one line in the parser's text that holds the label and all of its numbers, in the right order.
""",
            """
按这个量法，前两个几乎满分，后面三个新程序（它们把整页当图片看）反而差一点。换第二种量法：项目名和它的几个数，**还在不在同一行**？代码拿着表格的每一行，到读出来的文字里去找：有没有哪一行，把项目名和它的几个数按顺序都装下了。
""",
        ),
        code("""
rows = []
for name in names:
    total = sum(page_scores[name][0] for page_scores in pages)
    whole = sum(page_scores[name][1] for page_scores in pages)
    seconds = parsers["seconds per page"][name]
    rows.append([name, f"{whole / total:.1%}", f"{seconds:.2f}"])

table(["«parser|解析器»", "«table rows still whole|表格的行还完整»", "«seconds per page|每页秒数»"], rows, ["bad", "", "good", "", ""])
"""),
        md(
            """
`pypdf` scored 99.7% on the first test, and it keeps only 64% of the table rows. **A measure can be correct and still blind to the thing you care about.**

Which one would you pick? `pdfplumber` keeps 96% for a quarter of a second per page, without a graphics card. Docling keeps 99% and needs six times as long. For reports that were made on a computer and never scanned,
the cheap one is a good start. For scanned pages, where there is no text inside the file at all, only the programs that look at the picture work.

## Step 3 · Now cut

The text of a report is far too long to hand over whole. It is cut into {{chunk|chunks}}. A common recipe is a fixed length: every 1,500 characters, with an overlap of 200. Take AMD's annual report for 2022:
""",
            """
按第一种量法，`pypdf` 得了 99.7%；可它读出来的表格，只有 64% 的行还完整。**一个指标可以算得很对，却完全看不见你真正在意的事。**

你会选哪个？`pdfplumber` 留住 96%，每页只要四分之一秒，不用显卡。Docling 留住 99%，时间要六倍。电脑直接生成的财报，先用便宜的就很好。扫描件不一样，文件里根本没有文字，只有会“看图”的程序才读得了。

## 第 3 步 · 切块

年报的文字太长，不能整份交给模型，要切成{{chunk|小块}}。常见的切法是固定长度：每 1,500 个字符一块，相邻两块重叠 200 个。拿 AMD 2022 年的年报来切：
""",
        ),
        code("""
from tradeassist.rag.chunk import chunk_fixed, chunk_pages
from tradeassist.rag.parse import Page

report = []
for record in load("amd_2022_annual_report.jsonl.gz"):      # «one record per page: {"page": 0, "text": "..."}|一页一条：{"page": 0, "text": "……"}»
    report.append(Page("AMD_2022_10K", record["page"], record["text"]))

fixed = chunk_fixed(report)
print(len(report), "«pages|页»,", len(fixed), "«chunks|块»")
print()
print(fixed[177].text[:300])
"""),
        md(
            """
One question asks for AMD's *quick ratio*. Add cash, short-term investments and receivables, then divide by current liabilities. The balance sheet lists all four amounts. Where did they end up after we cut the text?
""",
            """
有一道题问 AMD 的**速动比率**，也就是容易变成现金的资产能覆盖多少短期债务。这道题要把现金及现金等价物、短期投资、应收账款相加，再除以流动负债。资产负债表里有这四个数，切完以后，它们各落在哪一块？
""",
        ),
        code("""
needed = [
    "Cash and cash equivalents $ 4,835",
    "Short-term investments 1,020",
    "Accounts receivable, net 4,126",
    "Total current liabilities 6,369",
]

def where(text, chunks):
    \"\"\"«The names of all chunks that hold this text.|含有这段文字的块，都叫什么名字。»\"\"\"
    return [chunk.chunk_id for chunk in chunks if text in chunk.text]

for text in needed:
    print(f"{text:36}", where(text, fixed))
"""),
        md(
            """
Three numbers in one chunk, the fourth in the next. Returning just one of those chunks would leave out part of the calculation. Try one chunk per page.
""",
            """
三个数在一块，第四个在下一块。只取其中一块，算式就缺了数。要么把相邻两块都找回来，要么换个切法。试试一页一块。
""",
        ),
        code("""
by_page = chunk_pages(report)
print(len(by_page), "«chunks|块»")
for text in needed:
    print(f"{text:36}", where(text, by_page))
"""),
        md(
            """
All on one page. In a report, one page usually *is* one table. The same count over all 150 questions and 84 reports (12,013 pages, 65 of them empty; it was computed beforehand):
""",
            """
全在同一页。财报里，一页往往就是一张完整的表。同样的事，对全部 150 道题、84 份财报数一遍（一共 12,013 页，其中 65 页是空的；是提前算好的）：
""",
        ),
        code("""
cuts = {"page": "«one page|一页一块»", "fixed": "«1,500 characters|1,500 字符»", "paragraph": "«paragraphs|按段落»"}

rows, colors = [], []
for r in load("chunk_table.json"):
    whole = r["in one chunk"]                               # «0.67 means: 67% of the answers are in one piece|0.67 的意思是：67% 的答案在同一块里»
    rows.append([r["parser"], cuts[r["cut"]], f"{r['chunks']:,}", f"{r['median length']:,}", f"{whole:.0%}"])
    colors.append("good" if whole == 1 else "bad" if whole < 0.7 else "")

table(["«parser|解析器»", "«cut by|怎么切»", "«chunks|块数»", "«typical length|一般多长»", "«answer in one piece|答案是完整的一块»"], rows, colors)
"""),
        md(
            """
With fixed-length chunks, about a third of the questions need evidence that no single chunk contains. That evidence may still be available across several chunks.
Keeping each page intact avoids these splits in our sample, but the chunks are more than twice as long. On {{#ways_to_search}} we'll measure how much extra reading time that costs.

(Look at “paragraphs”: 92% with one parser, 100% with the other. `pdfplumber` leaves almost no blank lines, so nothing marks a paragraph, and the program falls back to whole pages. Two steps that look independent are not.)

## Step 4 · The code that cuts
""",
            """
固定长度切块后，约三分之一的题要跨块找证据。原文还在，但只搜回其中一块就不够。在这批题上，一页一块能把每道题需要的证据放在一起，代价是每块的典型长度增加了一倍多。{{#ways_to_search}}会量一量模型要多花多少时间来读。

（看“按段落”那两行：一个解析器是 92%，另一个是 100%。`pdfplumber` 几乎不留空行，没有东西标出段落在哪，程序只好退回到整页一块。看上去互不相干的两步，其实连在一起。）

## 第 4 步 · 切块的代码
""",
        ),
        code("""
print(excerpt(chunk_fixed, "while start < len(text)"))
"""),
        md(
            """
| Line | What it does |
|---|---|
| `end = min(start + size, len(text))` | the window is 1,500 long, or shorter at the end of the report |
| `page_at[start]`, `page_at[end - 1]` | a list that remembers the page of every character. The chunk keeps its pages, so an answer can say where it was found |
| `if end == len(text): break` | stop at the end. Without this line the loop never finishes: the next window would begin 200 characters before the end, reach the end, step back by 200 once more, and so on for ever |
| `start = end - overlap` | Repeat 200 characters at the start of the next chunk. That keeps a sentence of up to 200 characters intact in at least one chunk. Longer sentences can still be split. |

## In a real company

| Here | In production |
|---|---|
| 84 reports, parsed once | documents arrive all the time, and old ones are replaced. The knowledge base is rebuilt in the background |
| the same layout everywhere | scans, slides, spreadsheets, e-mails; often several parsers, chosen by the kind of file |
| the pages with the answers are known | you build such a list yourself: 50 real questions, and for each the page that answers it. It takes a day and is worth it |
""",
            """
| 代码 | 做什么 |
|---|---|
| `end = min(start + size, len(text))` | 窗口长 1,500；到了末尾，剩多少算多少 |
| `page_at[start]`、`page_at[end - 1]` | 一个列表，记着每个字符原来在第几页。块里带着页码，答案才说得出自己是从哪来的 |
| `if end == len(text): break` | 到末尾就停。没有这一行，循环永远不会结束：下一个窗口从末尾往回 200 个字符开始，又走到末尾，再退 200，没完没了 |
| `start = end - overlap` | 下一块从前一块结束前 200 个字符开始。这样，不超过 200 个字符的句子至少有一处是完整的。更长的句子仍可能被切断。 |

## 真公司里是什么样

| 这里 | 生产环境 |
|---|---|
| 84 份财报，解析一次就完了 | 一直有新文件进来，旧的会被替换，知识库在后台不停地重建 |
| 版式都差不多 | 扫描件、幻灯片、表格、邮件都有；常常备着好几个解析器，按文件种类来挑 |
| 哪一页有答案是现成的 | 要自己做这张单子：50 个真实的问题，各标上能回答它的那一页。花一天，很值 |
""",
        ),
        md(
            """
## Change one thing

Set the overlap to 0. The number of chunks goes down. And how many sentences are still in one piece?
""",
            """
## 你来改一处

把重叠改成 0，块数会变少。还有多少句话是完整的？
""",
        ),
        code("""
import re

def flat(text):
    \"\"\"«Line breaks and double spaces become one space.|换行和多余的空格，都变成一个空格。»\"\"\"
    return " ".join(text.split())

whole_text = flat(" ".join(page.text for page in report))
sentences = re.split(r"(?<=[.])\\s+", whole_text)            # «cut at every space that follows a full stop|在每个句号后面的空格处切开»
sentences = [s for s in sentences if 60 < len(s) < 180][::3]

for overlap in (200, 0):
    chunks = [flat(chunk.text) for chunk in chunk_fixed(report, overlap=overlap)]
    whole = sum(any(sentence in chunk for chunk in chunks) for sentence in sentences)
    print(f"«overlap|重叠» {overlap:3}: {len(chunks)} «chunks|块», {whole} / {len(sentences)} «sentences are whole somewhere|句话在某一块里是完整的»")
"""),
        md(
            """
Without the overlap, about one sentence in twelve is cut in two. Saving them costs 42 more chunks. But look back at the balance sheet: it was cut *in spite of* the overlap. Two hundred characters save a sentence, not a table.

## Check yourself

1. Both simple parsers score 99.7% on “words still there”. Why did that number not warn us about the first one?
2. Someone tells you: “Our search finds the right document 95% of the time, but the answers are poor.” What do you look at first?
3. Cutting by page kept 100% of the answers. Name a kind of document where it would be a bad idea.
4. One of the five programs read `1,244.5` as `1,246.5` on one page. Why is that worse than a row that falls apart?
5. “Let us cut into pieces of 500 characters instead of 1,500. Small chunks are easier to find.” What do you ask?

<details><summary>Answers</summary>

1. It counts words anywhere on the page. The first parser loses hardly any words. It loses which words belong together, and nothing in that number can show it.
2. Take ten poor answers. Look for the evidence in the text given to the model. If it's missing, check whether it survived parsing and chunking. If the index contains an intact answer, investigate why search did not return it.
3. A contract or a manual where one topic runs over several pages, or a web page without any pages at all.
4. A row that fell apart looks odd, and you can notice it. A wrong digit looks exactly like a right one, and every later step trusts it. The only defence is to compare
   with a second source, for example with the figures the company files as data ({{xbrl}}).
5. How many answers are then still in one piece? The four numbers for AMD's quick ratio are spread over two chunks with 1,500 characters, and with 500 as well. And this one report becomes 1,374 chunks instead of 317. Easy to find is worth nothing when half of the answer is missing.

</details>
""",
            """
去掉重叠，大约每十二句话就有一句被切断。为了保住它们，要多存 42 块。不过回头看看那张资产负债表：**有**重叠，它照样被切开了。两百个字符救得了一句话，救不了一张表。

## 自测

1. 两个简单的解析器，“字还在”都是 99.7%。为什么这个数没有提醒我们第一个有问题？
2. 有人说：“我们的搜索 95% 能找到对的文件，可是答案很差。”你先看哪里？
3. 一页一块保住了 100% 的答案。举一种不适合这么切的文件。
4. 五个程序里，有一个把某页的 `1,244.5` 读成了 `1,246.5`。为什么这比“一行被拆散”更糟？
5. “切成 500 个字符一块吧，别用 1,500 了。小块更好搜。”你要问什么？

<details><summary>答案</summary>

1. 它数的是字在不在这一页上，不管在哪。第一个解析器几乎没有丢字，它丢的是“谁和谁是一起的”，这个数里看不出来。
2. 挑十道答得差的题，先看交给模型的文字有没有完整证据。没有，就回知识库查。库里也没有，检查解析和切块。库里有，模型没拿到，再查搜索和结果筛选。
3. 合同、说明书这种一个话题连着好几页的；还有网页，本来就没有“页”。
4. 拆散的行看着别扭，能发现。错了一个数字，看上去和对的一模一样，后面每一步都会信它。唯一的办法是拿第二个来源去对，比如公司自己以数据形式提交的数（{{xbrl}}）。
5. 那还有多少答案是完整的一块？AMD 速动比率要用的四个数，1,500 个字符一块时散在两块里，500 个一块照样散在两块里；而光是这一份年报，就从 317 块变成 1,374 块。好搜，可是答案只有半截，那就白搜了。

</details>
""",
        ),
        *exercise(
            (
                """
Write `figures_of("Fulfillment", text)`. Find the row beginning with “Fulfillment” and return the three amounts as strings, keeping the commas. Return an empty list if no line starts with that label.

Useful: `line.startswith(label)`, `line[len(label):]` (the line without the label) and `.split()`.
""",
                """
请写出 `figures_of("Fulfillment", text)`。找到以“Fulfillment”开头的那一行，把后面的三个金额作为字符串放进列表，保留千位逗号。如果没有一行以这个词开头，就返回空列表。

用得上的：`line.startswith(label)`、`line[len(label):]`（去掉名字以后剩下的部分）、`.split()`。
""",
            ),
            """
def figures_of(label, text):
    # «your lines go here|你的代码写在这里»
    return []
""",
            """
right = ["13,410", "17,619", "25,249"]
print("✓ «right|对了»" if figures_of("Fulfillment", page["pdfplumber"]) == right else "«not yet|还不对»")
print("«and in the text of pypdf|换成 pypdf 的文字»:", figures_of("Fulfillment", page["pypdf"]))
""",
            """
def figures_of(label, text):
    for line in text.splitlines():
        if line.startswith(label):
            return line[len(label):].split()
    return []                      # «pypdf: no line begins with this word, although it is on the page|pypdf：这个词明明在页面上，却没有一行以它开头»
""",
        ),
        md(
            """
## What you say in tomorrow's stand-up

> Before I improved the search, I checked whether the answers were in the knowledge base at all. Two things had gone wrong. One parser kept 99.7% of the words but pushed table labels one line away from their numbers;
> only 64% of the rows were still whole. A simple “are the words there” test saw nothing wrong. And cutting the text every 1,500 characters split a third of the answers in two. Reading with a layout-aware parser and
> cutting by page fixed both, with no change to the search.
""",
            """
## 明天站会上怎么说

> 改进搜索之前，我先查答案到底在不在知识库里。有两个地方出了问题。一个解析器的字几乎一个没丢，却把表格的项目名推到了离数字一行远的地方，只有 64% 的行还完整；只看“字在不在”，完全看不出毛病。
> 另一个是每 1,500 个字符切一刀，把三分之一的答案切成了两半。换一个看得懂版面的解析器，再改成一页一块，两个问题都没了，搜索一个字都没动。
""",
        ),
    ],
    cards=[
        Card(
            ("RAG in one sentence?", "一句话：什么是 RAG？"),
            (
                "Search first, then answer: find the passages that matter, put them into the prompt, and let the model answer from them, with sources.",
                "先搜，再答：找到相关的段落，放进提示词，让模型照着它们回答，并写明出处。",
            ),
        ),
        Card(
            ("Which two questions come before any work on search?", "动手改搜索之前，先问哪两个问题？"),
            (
                "Is the answer still in the text after parsing? Is it in one piece after cutting? What is lost there, no search can bring back.",
                "解析以后，答案还在文字里吗？切块以后，它还是完整的一块吗？在这里丢掉的，再好的搜索也找不回来。",
            ),
        ),
        Card(
            ("Why are tables the hard part of a PDF?", "PDF 里为什么表格最难？"),
            (
                "The parser may have to infer rows from positions. In this sample the simplest parser kept 99.7% of the text but only 64% of the rows intact.",
                "解析器可能得靠文字的位置推断哪些内容属于同一行。这里最简单的解析器留住了 99.7% 的文字，表格却只有 64% 的行还完整。",
            ),
        ),
        Card(
            ("Small pieces or large ones?", "切小块还是大块？"),
            (
                "Small ones are easy to find and lack context. Large ones keep the context, cost more tokens and blur the search. Do not guess: count on your own questions.",
                "小块好找，但缺上下文；大块上下文全，但费 token，搜起来也更模糊。别猜，拿自己的题去数。",
            ),
        ),
        Card(
            ("What is overlap between pieces for?", "块和块之间为什么要重叠？"),
            (
                "Repeating the end of one chunk at the start of the next can keep a short sentence together. A long sentence or table can still cross the overlap.",
                "把一块的结尾在下一块开头再放一遍，能保住跨过边界的短句。长句或表格超过重叠的范围，仍可能被切开。",
            ),
        ),
    ],
    review=Review(
        title=("A parser that is six times slower", "换一个慢六倍的解析器"),
        says=(
            "I know: 1.41 seconds for a page instead of 0.23. But 98.9% of the table rows stay whole. So far it was 96.1%.",
            "我知道，它读一页要 1.41 秒，原来只要 0.23 秒。可是表格的行有 98.9% 保持完整，原来是 96.1%。",
        ),
        diff="""
-pages = [read_with_pdfplumber(path) for path in reports]
+pages = [read_with_docling(path) for path in reports]     # «needs a graphics card|要用显卡»
""",
        answer=(
            "It looks like a step back, but a report is read *once* and asked about for years. All 12,013 pages take almost five hours instead of 46 minutes: one night on a rented graphics card, and no customer waits for it. In return, almost three of four broken rows are whole again, and every broken row was a wrong number waiting for somebody. One request before you merge: put ten pages side by side. Docling keeps slightly fewer words (99.0% instead of 99.7%), and I would like to know which ones are missing.",
            "看着像倒退，可是一份财报只要读**一遍**，之后会被问上好几年。全部 12,013 页，从 46 分钟变成将近五个小时：租一晚上显卡就行，没有哪位客户在等它。换来的是，原来断开的行，四条里有将近三条接上了；每一条断行，都是一个等着害人的错数。合并之前请再做一件事：挑十页，新旧两份对着看看。Docling 留住的字少一点点（99.0% 对 99.7%），我想知道少的是哪些。",
        ),
        approve=True,
    ),
    source=(
        "FinanceBench (Patronus AI, CC BY-NC 4.0): 150 questions on 84 company reports, with the page that answers each. The five programs read the 168 answer pages on 2026-12-21; "
        "the three that look at pictures ran on a graphics card. AMD's report was read with `pdfplumber`.",
        "FinanceBench（Patronus AI，CC BY-NC 4.0）：84 份公司财报上的 150 道题，每题标了答案在哪一页。五个程序在 2026-12-21 读了那 168 页，会“看图”的三个是在显卡上跑的。AMD 的年报是用 `pdfplumber` 读的。",
    ),
    notebooks=["03_knowledge_base", "12_parsing_tables"],
)
