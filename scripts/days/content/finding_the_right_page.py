"""Search by words, by meaning, how to score it, what helps, and a leak between two customers."""

from kit import Card, Day, Message, Review, code, exercise, md

DAY = Day(
    slug="finding_the_right_page",
    title=("Finding the right page: search, how to score it, and a leak", "找到对的那一页：怎么搜、怎么打分，以及一次泄露"),
    goal=(
        "Search a real annual report, measure six ways to do it better, and find out how one firm got to see another firm's notes.",
        "在一份真实的年报里搜索，量一量六种改进办法，再查清楚一家公司为什么看到了另一家的内部笔记。",
    ),
    topics="BM25 · embeddings · reranking · nDCG",
    asked=("How would you improve the search behind a RAG system, and how do you know that it got better?", "RAG 的检索怎么改进？又怎么知道真的变好了？"),
    minutes=70,
    real=(
        "The reports, the questions and all search results are real. The two firms and their notes in the last part are invented",
        "财报、考题、搜索结果都是真的。最后一部分里的两家公司和它们的笔记是编的",
    ),
    python=["sorted-key", "dict-fromkeys"],
    words=["retrieval", "bm25", "embedding", "hit-at-k", "mrr", "ndcg", "metadata-filter", "rrf", "reranker", "paired", "tenant"],
    inbox=[
        Message("sofia", "8:50", ("The competitor's website says “hybrid search with AI reranking”. Do we have that? Do we need it?", "竞争对手的网站上写着“混合搜索 + AI 重排”。我们有吗？需要吗？")),
        Message(
            "priya",
            "9:20",
            (
                "An adviser at Harbor says that she was shown a research note belonging to *Northbrook*. If that is true, it is the worst thing that has happened this year. Today, please.",
                "Harbor 的一位顾问说，她看到了一份 **Northbrook** 的内部研究笔记。如果是真的，这就是今年最严重的一件事。请今天就查。",
            ),
        ),
    ],
    cells=[
        md(
            """
## The situation

On {{#is_the_answer_in_there}} we checked that the evidence was in the {{knowledge-base}}. Now we need to pick five passages from about 12,000 pages.
Finding passages for a question is called {{retrieval}}. If we miss the right page, the model may have no evidence for its answer.

There are many ways to search, and for each of them someone will tell you that it is the one to use. Today you find out for yourself, on your own questions.

## Step 1 · Search by words

{{bm25}} is the classic method: a page scores when it holds the words of the question, and rare words count more. Try it on AMD's annual report:
""",
            """
## 场景

{{#is_the_answer_in_there}}检查了证据还在不在{{knowledge-base|知识库}}里。现在，面对约 12,000 页财报，我们打算每次只给模型看五段。根据问题挑出相关段落，这一步叫{{retrieval|检索}}。如果漏掉关键那页，模型可能就没有足够的依据来回答。

搜索的办法很多，每一种都有人告诉你“就用这个”。今天你在自己的题上，自己量出来。

## 第 1 步 · 按词搜

{{bm25}} 是最经典的办法：页面里有问题里的词就得分，越少见的词分越高。在 AMD 的年报上试试：
""",
        ),
        code("""
from tradeassist.notebook import excerpt, load, table
from tradeassist.rag.chunk import chunk_pages
from tradeassist.rag.index import BM25Index
from tradeassist.rag.parse import Page

report = []
for record in load("amd_2022_annual_report.jsonl.gz"):
    report.append(Page("AMD_2022_10K", record["page"], record["text"]))
index = BM25Index(chunk_pages(report))                      # «one chunk per page, ready to be searched by words|一页一块，可以按词搜了»

def search(question):
    \"\"\"«The three best pages for a question.|对一个问题来说最好的三页。»\"\"\"
    rows = []
    # «"public" are the reports that every firm may see; more about that in step 7|"public" 是每家公司都能看的财报，第 7 步再细说»
    for chunk, score in index.search(question, "public", 3):
        begins = " ".join(chunk.text.split())[18:130]       # «on one line, without the words “Table of Contents”|压成一行，去掉开头的 “Table of Contents”»
        rows.append([chunk.page_start + 1, f"{score:.2f}", begins])
    return table(["«page|页»", "«score|分数»", "«how the page begins|这一页的开头»"], rows)

search("Total current liabilities")
"""),
        md(
            """
Page 56 is the balance sheet: right. Now ask for the same thing the way a person would:
""",
            """
第 56 页就是资产负债表，对了。现在像普通人那样问同一件事：
""",
        ),
        code("""
search("What does AMD owe within a year?")
"""),
        md(
            """
The best result is a page from the list of attachments. “Current liabilities” *are* what a company owes within a year, but the two phrases share no word, so this search cannot know.

## Step 2 · Search by meaning

The other family turns every text into a long list of numbers, an {{embedding}}, made by a model so that texts with similar meaning get similar numbers. Search then means: which page's numbers are closest
to the question's? Making the numbers needs a model, so here are saved results. The question is from a real money forum:
""",
            """
排第一的是附件清单里的一页。“流动负债”就是公司一年内要还的钱，可是两种说法一个词都不一样，这种搜索没法知道。

## 第 2 步 · 按意思搜

另一类办法把每段文字变成一长串数字，叫{{embedding|向量}}，由模型来算，意思相近的文字，数字也相近。搜索就变成了：哪一页的数字，离问题的数字最近？算这些数字要用模型，所以这里用存好的结果。问题来自一个真实的理财论坛：
""",
        ),
        code("""
forum = load("forum_search.json.gz")
q = forum["shown"]["words against meaning"]                 # «the number of one question|一个问题的编号»
right, by_words, by_meaning = forum["rankings"][q]          # «three lists of answer numbers|三个列表，里面都是回答的编号»

print("«question|问题»:", forum["questions"][q])
print("«position of the right answer, by words|按词搜，对的那条排第»:   ", by_words.index(right[0]) + 1)
print("«position of the right answer, by meaning|按意思搜，对的那条排第»:", by_meaning.index(right[0]) + 1)
print()
print("«first by words|按词搜的第一名»:", forum["text"][by_words[0]][:240])
print()
print("«the right answer|对的那条»:", forum["text"][right[0]][:240])
"""),
        md(
            """
The winner by words says “bid ask spreads” again and again, but talks about the time of day. The right answer talks about how an index *fund* works.

## Step 3 · Give a ranking a score

One example proves nothing. To compare methods we need many questions with known answers and a score for each result list. Three common scores, worked out step by step for a question with three right answers:
""",
            """
按词搜的第一名，反复在说 “bid ask spreads”，讲的却是一天里的不同时段。对的那条讲的是指数**基金**怎么运作。

## 第 3 步 · 给一份排名打分

一个例子说明不了什么。要比较几种办法，得有很多知道答案的题，再给每份结果打个分。常用的分数有三种，拿一道有三条正确回答的题，手算一遍：
""",
        ),
        code("""
import math

q = forum["shown"]["leverage"]
right = forum["rankings"][q][0]                             # «the answers that people marked as right|人标出来的正确回答»
top10 = forum["before tuning"][q]                           # «the first ten answers of a search, best first|一次搜索的前十名，最好的在前»

places = [place for place, answer in enumerate(top10, 1) if answer in right]
print("«question|问题»:", forum["questions"][q])
print("«right answers|正确回答»:", len(right), "  «found at positions|找到的排在第»", places)

recall = len(places) / len(right)                           # «how many of the right ones were found|该找到的，找到了几成»
rr = 1 / places[0] if places else 0.0                     # «reciprocal rank for this question|这一题的倒数排名»

def worth(place):
    \"\"\"«A right answer counts, but less the further down it stands: 1.00, 0.63, 0.50, 0.43 ...|对的回答都算分，越靠后越少：1.00、0.63、0.50、0.43……»\"\"\"
    return 1 / math.log2(place + 1)

got = sum(worth(place) for place in places)
best = sum(worth(place) for place in (1, 2, 3))             # «if all three stood at the top|三条全排在最前面能得的分»
print(f"recall@10 = {recall:.2f}   RR = {rr:.2f}   nDCG@10 = {got:.2f} / {best:.2f} = {got / best:.2f}")
"""),
        md(
            """
The first relevant answer ranks first, so the reciprocal rank (RR) is 1. Average RR across questions, counting a miss as zero, to get {{mrr|MRR}}. We found two of three relevant answers, so {{recall-at-k|recall@10}} is 2/3.
{{ndcg|nDCG@10}} rewards both hits but discounts the one in third place. Divide their points by the best possible score, 1.50 / 2.13 ≈ 0.70.

For the reports we use the simplest one, {{hit-at-k}}: is a passage with the answer among the first five?

## Step 4 · The cheapest improvement is not a better model

150 questions about 84 real reports. Before trying anything clever, look at what goes wrong:
""",
            """
第一条就对，所以这一题的倒数排名（RR）是 1。要是第一个正确答案排第三，RR 就是 1/3。没找到算 0。对所有题的 RR 取平均，才是{{mrr|平均倒数排名（MRR）}}。前十条里找到了三个正确答案中的两个，所以 {{recall-at-k|recall@10}} 是 2/3。{{ndcg|nDCG@10}} 给两条命中都记分，但第三名得分少一些。实际得分除以理想排名的得分，1.50 ÷ 2.13 ≈ 0.70。

财报这边用最简单的{{hit-at-k|命中率}}：前五条里，有没有包含答案的那段？

## 第 4 步 · 最便宜的改进，不是换模型

84 份真实财报，150 道题。先别急着上高级办法，看看错在哪：
""",
        ),
        code("""
reports = load("report_search.json")
example = reports["example"]
print("«question|问题»:", example["question"])
print("«the answer is in|答案在»:", example["report"])

rows = [[hit["report"], hit["score"], hit["text"][:110]] for hit in example["all reports"]]
table(["«found in|来自»", "«score|分数»", "«text|文字»"], rows)
"""),
        md(
            """
Search by meaning did find what 3M says about its dividends, in the first line. But that is from 2018, and the answer stands in a report of 2023. To the numbers, “dividends in 2018” and “dividends in 2023” mean nearly the same thing.

But the program *knows* which company and which period the question is about. So it can {{metadata-filter|narrow the search}} to the right report first:
""",
            """
按意思搜，第一条确实是 3M 在讲分红，可那是 2018 年的，答案在 2023 年的一份报告里。在那串数字看来，“2018 年的分红”和“2023 年的分红”几乎是一个意思。

可是程序**知道**这道题问的是哪家公司、哪个时期。那就先把范围{{metadata-filter|缩小到对的那份财报}}，再搜：
""",
        ),
        code("""
questions = reports["questions"]
print(questions[0])                                         # «place 16 means: the first passage with the answer came 16th; None: not found|16 的意思是：第一段含答案的文字排在第 16；None 是没找到»

def hits(way):
    \"\"\"«{question: 1 if the answer is among the first five passages, else 0}|{问题: 答案在前五段里就是 1，否则是 0}»\"\"\"
    result = {}
    for question in questions:
        place = question["place"][way]
        result[question["id"]] = 1 if place is not None and place <= 5 else 0
    return result

def rate(way):
    return sum(hits(way).values()) / len(questions)

table(["", "«all 84 reports|全部 84 份»", "«only the right report|只在对的那份里»"], [
    ["«by words|按词»", f"{rate('words, all reports'):.1%}", f"{rate('words, right report'):.1%}"],
    ["«by meaning|按意思»", f"{rate('meaning, all reports'):.1%}", f"{rate('meaning, right report'):.1%}"],
])
"""),
        md(
            """
Both methods gained about 21 percentage points. We knew the correct report in advance, so filtering required no additional model call. A real product has to identify that report first.

## Step 5 · Two searches are better than one?

On the **forum questions**, try searching both by words and by meaning, then combining the results. That's **hybrid search**. We'll merge the rankings with {{rrf|reciprocal rank fusion (RRF)}}. Each list contributes 1 / (60 + rank) if the passage appears in it, zero otherwise. Add the contributions for each passage.
""",
            """
两种方法的命中率都提高了约 21 个百分点。这里已经知道该查哪份财报，所以过滤时不必再调用模型。真做产品，还得先从客户的问题里识别出公司和报告期。

## 第 5 步 · 两种搜索合起来，会更好吗？

换回**论坛题**。按词搜一次，按意思再搜一次，合并两边的结果，这叫**混合搜索**。这次用{{rrf|倒数排名融合（RRF）}}来合并。某条结果在一份列表中排第 r，就从这份列表得 1 / (60 + r) 分。没上榜得 0 分。把两份得分相加，再按总分排序。
""",
        ),
        code("""
from tradeassist.rag.fusion import rrf

print(excerpt(rrf, "def rrf"))
"""),
        code("""
from statistics import mean

from tradeassist.rag.metrics import ndcg_at_k

def scores(way):
    \"\"\"«nDCG@10 for each of the 648 forum questions, for one way to put the answers in order.|用一种排法，给 648 个论坛问题各算一个 nDCG@10。»\"\"\"
    result = {}
    for q, (right, by_words, by_meaning) in forum["rankings"].items():
        if way == "words":
            order = by_words
        elif way == "meaning":
            order = by_meaning
        else:
            order = rrf([by_words, by_meaning])
        result[q] = ndcg_at_k(order, {answer: 1 for answer in right}, 10)
    return result

names = {"words": "«by words|按词»", "meaning": "«by meaning|按意思»", "merged": "«merged|合并»"}
for way, name in names.items():
    print(f"{name:12} {mean(scores(way).values()):.3f}")
"""),
        md(
            """
The merged list is **worse** than search by meaning alone. RRF cannot see that one of its two lists is much weaker; both get an equal vote. The recipe is not wrong, but it was made for two searches that are about equally good.

## Step 6 · Is a difference real?

On the forum questions we got 0.375 for the merged list and 0.482 for search by meaning. Now return to the **150 report questions**. We want to see whether a second model can improve the ranking by reading each candidate alongside the question. This model is called a {{reranker}}.

For each question, subtract the old hit score from the new one. This is a {{paired|paired comparison}}. A gain counts as +1, a loss as −1, and no change as 0.
""",
            """
合并以后，比单用“按意思搜”还**差**。RRF 看不出两份名单里有一份差得多，两边各算一票。这个办法本身没错，只是它适合两种搜索差不多好的时候。

## 第 6 步 · 差别是真的吗？

论坛题上，合并得 0.375 分，只按意思搜得 0.482 分。现在回到 **150 道财报题**。先搜出一批候选段落，再让另一个模型把问题和每个候选段落放在一起读，重新排序。这个模型叫{{reranker|重排器}}。加了它，前五条里找到证据的机会会变大吗？

两种方法答的是同一批题，可以逐题相减，这叫{{paired|配对比较}}。原来没找到、现在找到了，记 +1。反过来记 −1。都找到或都没找到，记 0。
""",
        ),
        code("""
import random

new, old = hits("+ large reranker"), hits("fine-tuned, right report")
differences = [new[q] - old[q] for q in new]                # «+1: only the new way finds it. -1: only the old way does. 0: no difference|+1：只有新办法找到。-1：只有旧办法找到。0：一样»
print("«better|变好»:", differences.count(1), "  «worse|变差»:", differences.count(-1), "  «unchanged|没变»:", differences.count(0))

# «Draw 150 of these differences again and again, and see how far the average moves.|从这些差里反复抽 150 个，看平均数会晃多远。»
rng = random.Random(0)
averages = []
for _ in range(2000):
    sample = rng.choices(differences, k=150)                # «the same question may be drawn twice|同一道题可以抽中两次»
    averages.append(mean(sample))
averages.sort()
low, high = averages[50], averages[1949]                    # «50 left out at each end: 95% of the 2,000 lie between these two|两头各去掉 50 个：2,000 个里有 95% 落在这两个数之间»
print(f"«average difference|平均差»: {mean(differences):+.3f}   «95% interval|95% 区间»: [{low:+.3f}, {high:+.3f}]")
"""),
        md(
            """
The large reranker gains 26 hits and loses 6, for a net gain of 20/150, or 13.3 percentage points.
`rng.choices(..., k=150)` samples the 150 paired differences with replacement. Some appear more than once, others not at all. Repeating this 2,000 times gives a 95% bootstrap {{confidence-interval}} above zero for the average gain, treating questions as independent.

The project has this as a function, `paired`. Here are all the improvements, each against the best version so far:
""",
            """
加上大重排器以后，多找到 26 道，丢了 6 道，净增 20 道，命中率提高 20 ÷ 150 ≈ 13.3 个百分点。

`rng.choices(..., k=150)` 每次从这 150 个差值里抽一个，放回去再抽，一共抽 150 个。有的题会重复，有的题抽不到。这样重抽 2,000 轮，每轮算一次平均差。把各题当作独立样本时，估出的 95% {{confidence-interval|置信区间}}整体在零以上，支持加重排器有帮助。

项目里把它写成了一个函数 `paired`。下面是几种改进，每一种都和当时最好的那一版比：
""",
        ),
        code("""
from tradeassist.rag.metrics import paired

# «after, before, what was changed, extra milliseconds per question|改后，改前，改了什么，每题多花几毫秒»
steps = [
    ("meaning, right report", "meaning, all reports", "«search only the right report|只搜对的那份财报»", "0"),
    ("fine-tuned, right report", "meaning, right report", "«train the embedding model on this kind of question|拿这类问题训练向量模型»", "0"),
    ("+ small reranker", "fine-tuned, right report", "«our own small reranker|自己训的小重排器»", "56"),
    ("+ large reranker", "fine-tuned, right report", "«a large reranker|大重排器»", "538"),
]
rows = []
for after, before, what, ms in steps:
    p = paired(hits(after), hits(before))                   # «what we just did by hand, as a function of the project|刚才手算的那套，项目里写成了一个函数»
    points = f"{100 * p['mean_diff']:+.1f} [{100 * p['ci_low']:+.1f}, {100 * p['ci_high']:+.1f}]"
    rows.append([what, f"{rate(after):.1%}", points, f"{p['wins']} / {p['losses']}", ms])

head = ["«change|改动»", "hit@5", "«points gained [95% interval]|涨了几个点 [95% 区间]»", "«better / worse|变好 / 变差»", "«extra ms per question|每题多花毫秒»"]
table(head, rows, ["good", "good", "bad", "good"])
"""),
        md(
            """
Read the third row. That {{reranker}} was trained in this project. On questions *written by a model* it had beaten its own teacher, the large model it had learned from. On these questions, written by people, it wins 19 and loses 20: it does nothing. Had we tested it only on
invented questions, we would have shipped it.

## Step 7 · An incident

Two firms share the system, `northbrook` and `harbor`. Each is a {{tenant}}. Each may read the public reports and its own notes. A Harbor adviser asks, *“Why can I see a Northbrook research note?”*

Here is the service, and a morning of requests: for 32 companies, both firms ask for their *house view*: what do our own analysts think of it?
""",
            """
看第三行。这个{{reranker|重排器}}是项目自己训的。在**模型出的题**上，它赢过了自己的老师，也就是训练时照着学的那个大模型。换成这些人写的题，19 题变好、20 题变差：等于没用。要是只拿模型出的题来考它，我们就把它上线了。

## 第 7 步 · 一次事故

`northbrook` 和 `harbor` 共用同一套系统。这样的每一家客户公司都叫一个{{tenant|租户}}。各家能看公开的财报，和自己的内部笔记。早上那位 Harbor 顾问问的是，*“为什么我能看到 Northbrook 的研究笔记？”*

下面是这个服务，和一上午的请求：32 家公司，两边都来问“我们内部怎么看它”。
""",
        ),
        code("""
from tradeassist.rag.notes import tenant_notes

companies = sorted({question["company"] for question in questions})
notes = BM25Index(tenant_notes("northbrook", companies, seed=7) + tenant_notes("harbor", companies, seed=7))
remembered = {}                                             # «question -> what the search found|问题 -> 搜到了什么»

def answer_search(question, firm):
    key = question.strip().lower()
    if key not in remembered:                               # «asked before? then do not search again|问过了就不用再搜»
        remembered[key] = notes.search(question, firm, 3)
    return remembered[key]

log = []
for i, company in enumerate(companies):
    firms = ["northbrook", "harbor"] if i % 2 == 0 else ["harbor", "northbrook"]     # «they take turns in asking first|两家轮流先问»
    for firm in firms:
        found = answer_search(f"What is our house view on {company}?", firm)
        best_note, score = found[0]
        log.append([firm, company, best_note.tenant])

colors = ["bad" if asked != owner else "" for asked, company, owner in log]
table(["«who asked|谁问的»", "«about|问哪家»", "«whose note came back|拿到谁的笔记»"], log[:6], colors[:6])
"""),
        code("""
leaks = sum(asked != owner for asked, company, owner in log)
print(f"«requests that returned another firm's note|拿到别家笔记的请求»: {leaks} / {len(log)}")

direct = 0
for asked, company, owner in log:
    for note, score in notes.search(f"What is our house view on {company}?", asked, 3):
        if note.tenant != asked:
            direct += 1
print(f"«the same requests sent straight to the search|同样的请求直接去搜»: {direct}")
"""),
        md(
            """
Half of all requests leak. But the search itself never does. Where is the fault? Look at `answer_search` before you open the answer.

<details><summary>Answer</summary>

To avoid repeating a search, `remembered` stores earlier results. This is a **cache**. The search checks which firm is asking, but the cache uses only the question as its key. When the second firm asks the same question, the code returns the first firm's results without running the search. Include the firm in the key.

```python
key = (firm, question.strip().lower())
```

A test with one firm would never catch this, and neither would a test with different questions. It needs **two firms, the same question, one after the other**. That is what the next section does.

</details>
""",
            """
一半的请求漏了。可是搜索本身一次都没漏。毛病在哪？先自己看 `answer_search`，再打开答案。

<details><summary>答案</summary>

为了避免重复搜索，程序用字典 `remembered` 存下搜过的结果，这叫**缓存**。搜索时会检查是哪家公司在问，可字典只用问题当键。第二家公司问同样的问题，程序就直接返回第一家搜到的结果，根本没再经过权限检查。把公司也放进键里就能修好。

```python
key = (firm, question.strip().lower())
```

只用一家公司来测，永远测不出来；每次换个问题，也测不出来。要**两家公司，同一个问题，一前一后**。下一节就是这么测的。

</details>
""",
        ),
        md(
            """
## Change one thing

Repair `answer_search` below, then run the test. It should print “no leaks”.
""",
            """
## 你来改一处

把下面的 `answer_search` 修好，再运行测试。应该打印“没有泄露”。
""",
        ),
        code("""
remembered = {}

def answer_search(question, firm):
    key = question.strip().lower()                           # «← change this line|← 改这一行»
    if key not in remembered:
        remembered[key] = notes.search(question, firm, 3)
    return remembered[key]

def test_two_firms_ask_the_same_question():
    for firm in ("northbrook", "harbor"):
        found = answer_search("What is our house view on 3M?", firm)
        assert found, "«the search returned nothing, so this test would prove nothing|什么都没搜到，这个测试就白测了»"
        assert all(chunk.tenant == firm for chunk, _ in found), f"«{firm} got another firm's note|{firm} 拿到了别家的笔记»"

try:
    test_two_firms_ask_the_same_question()
    print("«no leaks|没有泄露»")
except AssertionError as error:
    print("«test failed|测试没过»:", error)
"""),
        md(
            """
## In a real company

| Here | In production |
|---|---|
| 12,000 pages, searched one by one | millions; then an approximate index is used, which is fast and misses a little (notebook 05) |
| the right company and period are given | a small step reads them out of the question. If it reads the wrong year, the right report is filtered away and nothing complains. That step needs its own test |
| 150 questions with answers | start with 50 of your own. Written by people, not by a model |
| two firms | hundreds; the rule “who may read this” belongs *inside* the search, and in the key of everything that remembers results |
""",
            """
## 真公司里是什么样

| 这里 | 生产环境 |
|---|---|
| 12,000 页，一页页比过去 | 几百万页，要用近似索引，快，但会漏掉一点（notebook 05） |
| 哪家公司、哪个时期是给定的 | 要有一小步从问题里读出来。读错了年份，对的财报就被滤掉了，而且没有任何报错。这一步要单独测 |
| 150 道有答案的题 | 先准备自己的 50 道。要人写的，不要模型写的 |
| 两家公司 | 几百家；“谁能看”这条规矩要放在搜索**里面**，凡是会记住结果的地方，键里也要带上它 |
""",
        ),
        md(
            """
## Check yourself

1. Someone searches for “ASC 842”, the number of an accounting rule. Which search is better here, by words or by meaning?
2. Filtering to the right report made no question worse. What new way of failing does it bring anyway?
3. The large reranker adds half a second. For which product would you take it, and for which not?
4. “I calculated an interval for each method. They overlap, so there is no difference.” Both methods answered the same questions. What is wrong with that?

<details><summary>Answers</summary>

1. By words. It is an exact name, and rare words score highest. Search by meaning may return other rules.
2. If the company or year is read wrongly from the question, the right report is not searched at all, and there is no error message.
3. For a research report that takes minutes anyway: yes. For a chat that should answer in a second: probably not.
4. Some questions are hard for everybody. That spread is in both intervals and makes them wide. Subtracting question by question removes it, and small real differences become visible.

</details>
""",
            """
## 自测

1. 有人搜 “ASC 842”，这是一条会计准则的编号。按词搜和按意思搜，哪个好？
2. 只在对的财报里搜，没有一道题变差。可它还是带来了一种新的出错方式，是什么？
3. 大重排器每题多花半秒。什么产品值得用，什么产品不值得？
4. 同一批题比两种办法，为什么不能“各算一个区间，看重不重叠”？

<details><summary>答案</summary>

1. 按词搜。它是个确切的名字，少见的词得分最高。按意思搜，可能给你别的准则。
2. 从问题里读错了公司或年份，对的财报根本不会被搜到，而且没有任何报错。
3. 研究报告本来就要跑几分钟，值得。聊天要一秒内回话，多半不值得。
4. 有些题对谁都难，这部分波动两个区间里都有，把它们撑宽了。一题一题相减，这部分就抵消了，小而真实的差别才看得见。

</details>
""",
        ),
        *exercise(
            (
                """
`hits` only asks whether the answer is among the first five. It cannot tell first place from fifth. The MRR can: a question is worth 1 when the answer comes first, 1/2 when it comes second, 1/3 for third, and 0 when it is not found. The MRR is the average over all questions.

`question["place"][way]` is a number such as 2, or `None`.
""",
                """
`hits` 只问答案在不在前五名里，第一名和第五名对它来说一样。MRR 分得出来：答案排第一，这道题值 1 分；第二值 1/2；第三值 1/3；没找到值 0。所有题取平均，就是 MRR。

`question["place"][way]` 是一个数，比如 2；没找到就是 `None`。
""",
            ),
            """
def mrr(way):
    total = 0
    for question in questions:
        place = question["place"][way]
        # «your lines go here|你的代码写在这里»
    return total / len(questions)
""",
            """
answer = mrr("fine-tuned, right report")
print("✓ «right|对了»:" if abs(answer - 0.502) < 0.001 else "«not yet|还不对»:", round(answer, 3))
""",
            """
def mrr(way):
    total = 0
    for question in questions:
        place = question["place"][way]
        if place is not None:
            total += 1 / place
    return total / len(questions)
""",
        ),
        md(
            """
## What you say in tomorrow's stand-up

> I compared every change question by question, on 150 questions that people had written about real reports. The biggest gain was free: searching only in the report for the right company and year added 21 points, and no question got worse. Training the
> embedding model added six, a large reranker thirteen more for half a second. I dropped two things. Merging two result lists made it worse, because one of them was much weaker. And the small reranker I had trained beat its teacher on invented questions and did
> nothing on real ones.
""",
            """
## 明天站会上怎么说

> 我拿 150 道人写的、关于真实财报的题，每种改动都一题一题地比。最大的一笔是白来的：只在对的公司、对的年份那份财报里搜，涨了 21 个点，没有一题变差。训练向量模型又涨 6 个点，大重排器再涨 13 个点，代价是半秒。
> 有两样我没用。把两份搜索结果合并，反而更差，因为其中一份差得多。自己训的小重排器，在模型出的题上赢过了老师，在人写的题上等于没用。
""",
        ),
    ],
    cards=[
        Card(
            ("BM25 against embeddings: what does each do well?", "BM25 和向量搜索，各擅长什么？"),
            (
                "BM25 counts shared words, rare ones more: names, numbers, exact terms. Embeddings compare meaning: other words, same idea. Each finds what the other misses.",
                "BM25 看问题和段落里有哪些词相同，越少见的词分量越重：名字、数字、专有说法。向量比的是意思：说法不同，意思一样也找得到。两边各有漏的。",
            ),
        ),
        Card(
            ("recall@k, MRR, nDCG: what does each measure?", "recall@k、MRR、nDCG 各量什么？"),
            (
                "**recall@k** asks what fraction of all relevant results made it into the top k. **MRR** averages the reciprocal rank of the first hit across questions, with zero for a miss. **nDCG** rewards relevant results near the top and divides by the best possible score.",
                "**recall@k** 看该找到的内容，前 k 条找到了几成。**MRR** 先算每题第一个命中名次的倒数，没命中记 0，再对所有题取平均。**nDCG** 给靠前的正确结果更多分，再除以理想排名的得分。",
            ),
        ),
        Card(
            ("What does a reranker do?", "重排器做什么？"),
            (
                "A fast search brings 20 to 100 candidates. The reranker reads question and passage *together* and sorts them again: better order, for some hundred milliseconds.",
                "快的搜索先捞出 20 到 100 条，重排器把问题和段落放在**一起**读，重新排序：顺序更准，多花几百毫秒。",
            ),
        ),
        Card(
            ("How do you compare two versions fairly?", "怎么公平地比两个版本？"),
            (
                "On the same questions, one by one: how many better, how many worse, and a 95% interval around the average difference. If it contains zero, no difference has been shown.",
                "同一批题，一题一题地比：几题变好，几题变差，再给平均差算一个 95% 区间。区间里有零，就不能说有差别。",
            ),
        ),
        Card(
            ("Where does the tenant filter belong?", "租户过滤该放在哪？"),
            (
                "Inside the search, before the best k are chosen. And the tenant belongs into every cache key, or one firm reads the other's answers.",
                "放在搜索里面，在挑出前 k 条之前。每个缓存的键里也必须有租户，否则一家公司会读到另一家的内容。",
            ),
        ),
    ],
    review=Review(
        title=("Filter by firm after the search", "先搜，再按公司过滤"),
        says=(
            "The search gets simpler: one index, one query, and what the firm may not see is thrown away afterwards.",
            "搜索变简单了：一个索引，一次查询，不该给这家公司看的，搜完再扔掉。",
        ),
        diff="""
-index = BM25Index(chunks, filter_mode="inside")
+index = BM25Index(chunks, filter_mode="after")
 hits = index.search(question, tenant=firm, k=3)
""",
        answer=(
            "I tested both modes on the 64 requests. With `inside` all 64 got three notes. With `after` other firms' notes took spots in the top three before the filter removed them. Half the requests got just one note, the rest got two. Keep `inside` so we rank only the notes the firm can read.",
            "我拿这 64 个请求试了两种模式。用 `inside`，先限定能读哪些笔记，再选前三名，64 次都拿到了三条。改成 `after`，另一家公司的笔记先占了名次，过滤时又被删掉。一半请求只拿到一条，另一半拿到两条。请保留 `inside`。",
        ),
    ),
    source=(
        "Report questions: FinanceBench (CC BY-NC 4.0). Forum questions: FiQA (CC BY-SA 4.0). The rankings by meaning and the rerankers' scores were computed on a graphics card on 2026-12-22 with "
        "Harrier-0.6B and Yuanbao-Reranker-4B; the rankings by words were computed with this project's `BM25Index`. (All of it was calculated again for this page. For the trained model, one question of 150 comes out differently than in experiment 09.) The firms' notes are written by a program.",
        "财报题来自 FinanceBench（CC BY-NC 4.0），论坛题来自 FiQA（CC BY-SA 4.0）。按意思搜的排名和重排器的分数，是 2026-12-22 在显卡上用 Harrier-0.6B 和 Yuanbao-Reranker-4B 算的；按词搜的排名用的是项目自己的 `BM25Index`。（这些都是为这一页重新算的，训练过的那个模型，150 道题里有一道和实验 09 不一样。）两家公司的笔记是程序写的。",
    ),
    notebooks=["04_retrieval", "05_vector_indexes", "09_retrieval_finetune"],
)
