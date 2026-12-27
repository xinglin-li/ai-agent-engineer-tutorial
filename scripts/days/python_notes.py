"""The Python that the days use beyond loops, functions, lists and dictionaries: each pattern once, with an example.

`looks_like` finds a pattern in the code of a day. So each day can begin with a small table of what is new in it, whatever the
order of the days. All patterns together are in docs/python.md. `example` is run by a test, and must give `result`.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Note:
    key: str
    name_en: str
    name_zh: str
    means_en: str
    means_zh: str
    example: str
    result: str
    looks_like: str  # a pattern that finds it in code


NOTES: dict[str, Note] = {}


def _add(key: str, name_en: str, name_zh: str, means_en: str, means_zh: str, example: str, result: str, looks_like: str) -> None:
    assert key not in NOTES, key
    NOTES[key] = Note(key, name_en, name_zh, means_en, means_zh, example, result, looks_like)


# ---- Text ------------------------------------------------------------------------------------------------------------
_add(
    "f-string",
    "values inside a text",
    "把值写进文字里",
    "In a text with `f` in front, `{...}` is replaced by a value. After the colon stands how to write it: `.1%` as a percentage with one decimal, `,` with thousands separators, `:8` eight characters wide.",
    "字符串前面加个 `f`，里面的 `{...}` 就换成值。冒号后面说明怎么写：`.1%` 写成一位小数的百分数，`,` 加千位逗号，`:8` 占 8 个字符宽。",
    'f"{0.9083:.1%} of {12000:,}"',
    "'90.8% of 12,000'",
    r"""\bf"|\bf\'""",
)
_add(
    "join",
    "gluing texts together",
    "把一串文字粘起来",
    "`separator.join(texts)` puts the separator between the texts.",
    "`分隔符.join(一串文字)`：在它们中间放上分隔符，连成一个。",
    '", ".join(["AAPL", "MSFT"])',
    "'AAPL, MSFT'",
    r"\.join\(",
)
_add(
    "split",
    "splitting a string",
    "拆分字符串",
    "`text.splitlines()` splits at line breaks. `text.split()` splits at whitespace, such as spaces or tabs. Both give a list of strings.",
    "`text.splitlines()` 按行拆，`text.split()` 按空格、制表符等空白拆。两者都返回字符串列表。中文词语之间没有空格时，`split()` 不会自动分词。",
    '"Fulfillment 13,410 17,619".split()',
    "['Fulfillment', '13,410', '17,619']",
    r"\.split\(|\.splitlines\(",
)
_add(
    "slice",
    "a part of a list or text",
    "取一段",
    "`x[a:b]` starts at index a and stops before b. Counting starts at 0. `x[:3]` takes the first three items, `x[-1]` the last item and `x[::3]` the items at indices 0, 3, 6 and so on.",
    "`x[a:b]` 从下标 a 取到 b 之前。下标从 0 开始。`x[:3]` 取前三项，`x[-1]` 取最后一项，`x[::3]` 取下标为 0、3、6……的项。",
    '"tradeassist"[:5], [10, 20, 30, 40][-1]',
    "('trade', 40)",
    r"\[-1\]|\[[\w -]*:[\w +-]*\]|\[::",
)
_add(
    "regex",
    "searching with a pattern",
    "按样子找文字",
    r"`re` finds text by its form. `\d+` means one or more digits, `[A-Z]` a capital letter, `\b` the edge of a word. `re.findall` returns all places that fit, `re.search` only the first. With `re.IGNORECASE`, capital and small letters count as the same.",
    r"`re` 按“长什么样”来找文字。`\d+` 是一个或多个数字，`[A-Z]` 是一个大写字母，`\b` 是单词的边界。`re.findall` 把符合的全找出来，`re.search` 只找第一个。加上 `re.IGNORECASE`，大小写就不分了。",
    ('import re\nre.findall(r"ACCT-\\d+", "move it from ACCT-1001 to ACCT-2002")'),
    "['ACCT-1001', 'ACCT-2002']",
    r"\bre\.\w+\(",
)
_add(
    "regex-groups",
    "taking out one part of what was found",
    "只取其中一段",
    r"In a pattern, round brackets mark the part you want: `<b>(.*?)</b>` gives only what stands between the two marks. `.*?` means “anything, but as little as possible”. `[0]` after `re.search(...)` is the text it found. With `flags=re.S` the dot stands for line breaks too.",
    r"规则里的圆括号圈出你要的那一段：`<b>(.*?)</b>` 只给你两个标记中间的内容。`.*?` 的意思是“什么都行，但越短越好”。`re.search(...)` 后面的 `[0]` 就是它找到的那段文字。加上 `flags=re.S`，点号连换行也算。",
    'import re\nre.findall(r"<b>(.*?)</b>", "<b>buy</b> or <b>sell</b>")',
    "['buy', 'sell']",
    r"re\.S\b|\(\.\*\?\)|re\.search\([^\n]*\)\[0\]",
)
# ---- Lists and dictionaries ------------------------------------------------------------------------------------------
_add(
    "comprehension",
    "list, set and dictionary comprehensions",
    "列表、集合和字典推导式",
    "Read `[n * 10 for n in numbers if n > 1]` from the `for`. Take each number, keep it if it exceeds 1, then multiply it by 10. `{n for n in numbers}` builds a set. `{n: n * 10 for n in numbers}` builds a dictionary.",
    "读 `[n * 10 for n in numbers if n > 1]` 时，从 `for` 开始。逐个取数，留下大于 1 的，再乘以 10，结果放进列表。`{n for n in numbers}` 生成集合。写成键值对 `{n: n * 10 for n in numbers}` 才是字典。",
    "[n * 10 for n in [1, 2, 3] if n > 1]",
    "[20, 30]",
    r"[\[{][^\[\]{}\n]* for \w",
)
_add(
    "sum-true",
    "counting with sum",
    "用 sum 来数数",
    "In a sum, `True` counts as 1 and `False` as 0. So `sum(condition for ...)` counts how often the condition holds.",
    "求和的时候，`True` 算 1，`False` 算 0。所以 `sum(条件 for ...)` 就是数一数条件成立了几次。",
    "sum(n > 1 for n in [1, 2, 3])",
    "2",
    r"\bsum\([^\n]* for ",
)
_add(
    "next-for",
    "the first one that fits",
    "找第一个符合的",
    "`next(item for item in items if condition)` returns the first match. With no match it raises `StopIteration`. Use `next((item for item in items if condition), None)` to get `None` in that case.",
    "`next(x for x in items if 条件)` 返回第一个符合条件的元素。一个也找不到就会报 `StopIteration`。如果希望找不到时返回 `None`，写成 `next((x for x in items if 条件), None)`。",
    "next(n for n in [3, 8, 12] if n > 5)",
    "8",
    r"\bnext\(",
)
_add(
    "dict-get",
    "dictionary lookup with a default",
    "查字典时给个默认值",
    "`d[key]` stops with an error when the key is missing. `d.get(key)` returns `None` instead, and `d.get(key, 0)` returns 0.",
    "`d[键]` 找不到会报错。`d.get(键)` 找不到就给 `None`，`d.get(键, 0)` 找不到就给 0。",
    '{"side": "buy"}.get("qty", 0)',
    "0",
    r"\.get\(",
)
_add(
    "or-default",
    "using a fallback value",
    "用 or 设置备用值",
    "`a or b` returns a if it counts as true. Otherwise it returns b. Be careful if 0 is a meaningful value. `0 or 10` returns 10.",
    "`a or b` 在 a 为真时返回 a，否则返回 b。注意 0、`False`、空字符串、空列表和 `None` 都算假。比如 `0 or 10` 会得到 10。如果 0 是有效的数量，就要另行判断。",
    '"" or "nothing"',
    "'nothing'",
    r""" or ''| or \"""",
)
_add(
    "big-number",
    "large numbers",
    "大数字的写法",
    "The underscore only helps the eye: `10_083` is 10083.",
    "下划线只是方便看：`10_083` 就是 10083。",
    "10_083 + 1",
    "10084",
    r"\b\d{1,3}(?:_\d{3})+\b",
)
_add(
    "none",
    "nothing there",
    "什么都没有",
    "`None` stands for “no value”. Ask with `x is None` or `x is not None`. In an `if`, `None`, `0`, an empty text and an empty list all count as False.",
    "`None` 表示“没有值”。问的时候写 `x is None` 或者 `x is not None`。放在 `if` 里，`None`、`0`、空字符串、空列表都算 False。",
    '{"side": "buy"}.get("qty") is None, bool([])',
    "(True, False)",
    r"\bis (?:not )?None\b",
)
_add(
    "if-else",
    "choosing in one line",
    "一行里二选一",
    "`a if condition else b` is a when the condition holds, otherwise b.",
    "`a if 条件 else b`：条件成立就是 a，否则是 b。",
    '"profit" if 5 > 0 else "loss"',
    "'profit'",
    r"\S if [^\n]* else ",
)
_add(
    "unpacking",
    "several names at once",
    "一次起好几个名字",
    "When each item has several parts, a loop can name them all: `for firm, user in pairs`. A `*` spreads a list out inside another: `[*[1, 2], 3]` is `[1, 2, 3]`.",
    "每一项都有几个部分时，循环里可以给它们一次都起上名字：`for firm, user in pairs`。列表前面加 `*`，是把它摊开放进另一个里：`[*[1, 2], 3]` 就是 `[1, 2, 3]`。",
    "[user for firm, user in [('northbrook', 'alice'), ('harbor', 'carol')]]",
    "['alice', 'carol']",
    r"\bfor \(?\w+, \w|\[\*|, \*\w",
)
_add(
    "enumerate",
    "counting along",
    "一边走一边编号",
    "`enumerate(items)` gives each item together with its number. `enumerate(items, 1)` starts at 1.",
    "`enumerate(一堆)` 把每一项连同它的编号一起给你。`enumerate(一堆, 1)` 从 1 开始编。",
    'list(enumerate(["a", "b"], 1))',
    "[(1, 'a'), (2, 'b')]",
    r"\benumerate\(",
)
_add(
    "zip",
    "two lists side by side",
    "两个列表并排走",
    "`zip(a, b)` pairs items at the same position. By default it stops when the shorter list runs out.",
    "`zip(a, b)` 把两个列表中相同位置的元素配成一对。默认情况下，较短的列表用完就停，较长列表多出的部分不参与配对。",
    'list(zip(["old", "new"], [351, 350]))',
    "[('old', 351), ('new', 350)]",
    r"\bzip\(",
)
_add(
    "sorted-key",
    "sorting by something",
    "按某一样来排序",
    "`key=` is a function that says what to sort by: here, by the second part of each pair. `max` and `min` understand `key=` too.",
    "`key=` 后面是一个函数，说明按什么排：这里是按每一对的第二个。`max` 和 `min` 也能用 `key=`。",
    'sorted([("a", 3), ("b", 1)], key=lambda r: r[1])',
    "[('b', 1), ('a', 3)]",
    r"\bkey=",
)
_add(
    "counter",
    "counting how often each occurs",
    "数每样各有几个",
    "`Counter(items)` is a dictionary from item to count. An item that never occurs gives 0, not an error.",
    "`Counter(一堆)` 是一个字典：每样东西 → 出现了几次。没出现过的给 0，不会报错。",
    ('from collections import Counter\nCounter(["buy", "sell", "buy"])["buy"]'),
    "2",
    r"\bCounter\(",
)
_add(
    "defaultdict",
    "a dictionary with default values",
    "自动补默认值的字典",
    "With `d = defaultdict(list)`, reading `d[key]` for a missing key creates and stores an empty list. You can append to it straight away.",
    "有了 `d = defaultdict(list)`，读取不存在的 `d[key]` 时，字典会先为这个键存入空列表。所以可以直接写 `d[key].append(10)`。",
    ('from collections import defaultdict\nd = defaultdict(list)\nd["buy"].append(10)\nprint(dict(d))'),
    "{'buy': [10]}",
    r"\bdefaultdict\(",
)
_add(
    "dict-fromkeys",
    "without duplicates, in the same order",
    "去掉重复，顺序不变",
    "`dict.fromkeys(items)` makes a dictionary with the items as keys. A key exists only once and the order stays, so going through it gives each item once.",
    "`dict.fromkeys(一堆)` 拿这些东西当键，做成一个字典。键不会重复，顺序也不变，所以再过一遍，每样就只出现一次。",
    'list(dict.fromkeys(["p9", "p2", "p9"]))',
    "['p9', 'p2']",
    r"dict\.fromkeys",
)
_add(
    "setdefault",
    "an entry that is made when it is needed",
    "没有就先建一个",
    "`d.setdefault(key, [])` gives the entry of that key. If there is none, it first makes one: here an empty list.",
    "`d.setdefault(键, [])` 给你这个键的内容；要是还没有，就先建一个，这里建的是空列表。",
    'd = {}\nd.setdefault("buy", []).append(10)\nprint(d)',
    "{'buy': [10]}",
    r"\.setdefault\(",
)
_add(
    "set",
    "a set of distinct values",
    "集合与去重",
    "`set(items)` keeps each distinct item once. `a & b` keeps items common to both sets and `a - b` keeps those in a but not b. Write `set()` for an empty set. `{}` makes a dictionary.",
    "`set(items)` 把重复的元素合并成一份。`a & b` 取两边都有的元素，`a - b` 取只在 a 中的元素。空集合要写 `set()`，`{}` 是空字典。",
    'len({"NVDA", "AMD", "NVDA"})',
    "2",
    r"\bset\(",
)
_add(
    "any-all",
    "does one fit? do all?",
    "有没有一个？是不是全部？",
    "`any(...)` is True when at least one is true, `all(...)` when every one is.",
    "`any(...)`：至少有一个成立就是 True。`all(...)`：每一个都成立才是 True。",
    "any(n > 2 for n in [1, 2, 3]), all(n > 2 for n in [1, 2, 3])",
    "(True, False)",
    r"\b(?:any|all)\(",
)
_add(
    "merge-dicts",
    "copying a dictionary with changes",
    "抄一份字典，改几项",
    "`{**a, **b}` is a new dictionary with everything from a, then everything from b. Where both have a key, b wins. a itself stays as it was.",
    "`{**a, **b}`：新字典，先放 a 的全部，再放 b 的全部。两边都有的键，听 b 的。a 本身不变。",
    '{**{"k": 5, "w": 0.0}, **{"k": 12}}',
    "{'k': 12, 'w': 0.0}",
    r"\{\*\*",
)
# ---- Functions and objects -------------------------------------------------------------------------------------------
_add(
    "object",
    "object attributes",
    "对象的属性",
    '`position.qty` reads the attribute named `qty` on a position object. For a dictionary with a key called `qty`, use `record["qty"]`.',
    '同样是取股数，持仓对象用点号读属性，写成 `position.qty`。如果拿到的是字典，就按键取值，写成 `record["qty"]`。',
    ('from tradeassist.broker import Position\nPosition("AAPL", 50, 180.0).qty'),
    "50",
    r"\.(?:qty|user_id|content|text)\b",
)
_add(
    "isinstance",
    "checking a value’s type",
    "检查值的类型",
    "`isinstance(x, str)` is True when x is a text. Useful when a function may return a text or something else.",
    "`isinstance(x, str)`：x 是一段文字就是 True。一个函数有时给文字、有时给别的，就用它来分。",
    'isinstance("AAPL", str), isinstance(10, str)',
    "(True, False)",
    r"\bisinstance\(",
)
_add(
    "keywords",
    "arguments with names",
    "带名字的参数",
    "`approved=True` in a call tells Python which parameter gets the value. In a definition like `def f(name, **arguments)`, the extra keyword arguments go into the dictionary `arguments`. The value for `name` stays separate.",
    "调用时写 `approved=True`，就是按名字指定参数。定义函数时写 `def f(name, **arguments)`，额外的关键字参数会收进字典 `arguments`。已经传给 `name` 的值不在这个字典里。",
    "dict(symbol='NVDA', qty=10)",
    "{'symbol': 'NVDA', 'qty': 10}",
    r"approved=True|\*\*\w+\)",
)
_add(
    "try-except",
    "expecting an error",
    "准备好接住错误",
    "Python tries the lines under `try`. If the named kind of error happens there, it goes on under `except` instead of stopping the program.",
    "先试 `try` 下面的几行。要是发生了指明的那种错误，就转到 `except` 下面继续，程序不会停。",
    'try:\n    int("ten")\nexcept ValueError:\n    print("not a number")',
    "not a number",
    r"^\s*except\b",
)
_add(
    "raise",
    "reporting an error yourself",
    "自己报一个错",
    "`raise ValueError(...)` stops here and hands an error to whoever called the function. Under `except`, `raise` alone passes on the error that was just caught.",
    "`raise ValueError(...)` 就在这里停下，把错误交给调用这个函数的人。写在 `except` 下面、单独一个 `raise`，是把刚接住的那个错误原样再抛出去。",
    'try:\n    raise ValueError("no shares left")\nexcept ValueError as error:\n    print(error)',
    "no shares left",
    r"^\s*raise\b",
)
_add(
    "with",
    "a block that tidies up after itself",
    "用完自动收拾的一段",
    "`with X:` gets something ready before the lines below it and puts it back afterwards, even if there is an error: a file is closed, a lock is opened, a setting is what it was before.",
    "`with X:` 在下面几行开始之前做好准备，跑完以后自动收尾，中途出错也一样：文件会关上，锁会打开，设置会恢复原样。",
    'import tempfile\nwith tempfile.TemporaryFile("w") as file:\n    inside = file.closed\nprint(inside, file.closed)',
    "False True",
    r"^\s*with \w",
)
_add(
    "assert",
    "checking an assumption with assert",
    "用 assert 检查假设",
    "`assert condition, message` raises `AssertionError` with that message if the condition is false. The example catches the error so the program can continue.",
    "`assert 条件, 说明` 在条件不成立时抛出 `AssertionError`。例子里用 `except` 接住这个异常，打印说明后程序还能继续。",
    'try:\n    assert 1 > 2, "one is smaller"\nexcept AssertionError as error:\n    print(error)',
    "one is smaller",
    r"^\s*assert ",
)
_add(
    "class",
    "a class of your own",
    "自己写一个类",
    "A class describes a kind of object: `__init__` runs when one is made, `self` is the object itself. `class B(A)` means: like A, except for what is written here. `super().f()` calls f as A has it.",
    "类描述一种对象：造一个的时候会先跑 `__init__`，`self` 就是这个对象自己。`class B(A)` 的意思是：和 A 一样，除了这里写的不同。`super().f()` 调用的是 A 原来的那个 f。",
    "class Box:\n    def __init__(self):\n        self.items = 3\nprint(Box().items)",
    "3",
    r"^class ",
)
_add(
    "lambda",
    "a small function without a name",
    "没有名字的小函数",
    "`lambda x: x + 1` is a function: it takes x and gives back x + 1. People write it this way when it is needed in one place only.",
    "`lambda x: x + 1` 就是一个函数：给它 x，它还你 x + 1。只在一个地方用的小函数，常这么写。",
    "plus_one = lambda x: x + 1\nprint(plus_one(4))",
    "5",
    r"\blambda\b",
)
_add(
    "about-a-function",
    "what a function knows about itself",
    "函数自己的名字和说明",
    "`f.__name__` is its name, `f.__doc__` the text in quotes under its first line, and `inspect.signature(f).parameters` the arguments it takes.",
    "`f.__name__` 是它的名字，`f.__doc__` 是第一行下面引号里的说明，`inspect.signature(f).parameters` 是它要的参数。",
    'def double(x):\n    """Twice x."""\n    return 2 * x\nprint(double.__name__, "-", double.__doc__)',
    "double - Twice x.",
    r"\.__doc__|\.__name__|inspect\.signature",
)
_add(
    "decorator",
    "a line with @ above a function",
    "函数上面带 @ 的一行",
    "`@tool` above `def f(...)` hands the finished function to `tool`, which can put it on a list or change how it behaves. That is how a library learns which of your functions it should use.",
    "在 `def f(...)` 上面写一行 `@tool`，就是把写好的函数交给 `tool`：它可以把函数登记到清单上，也可以改变它的行为。库就是这样知道该用你的哪些函数的。",
    "tools = []\ndef tool(f):\n    tools.append(f.__name__)\n    return f\n@tool\ndef get_price():\n    return 130\nprint(tools)",
    "['get_price']",
    r"^\s*@\w",
)
_add(
    "function-as-value",
    "handing a function over",
    "把函数交给别人用",
    "A function is a value like any other: it can stand in a list or be given to another function, which calls it later. Without brackets it is only named, with brackets it is called.",
    "函数也是一种值，可以放进列表，也可以交给另一个函数，由它以后来调用。不带括号只是提到它，带了括号才是运行它。",
    "[f(-3) for f in (abs, float)]",
    "[3, -3.0]",
    r'": lambda|": \w+(?:_\w+)+[,}]',
)
# ---- Chance, numbers, tables -----------------------------------------------------------------------------------------
_add(
    "seed",
    "reproducing a random sequence",
    "用种子复现随机序列",
    "`random.Random(21)` creates a random number generator. Two generators started with the same seed produce the same sequence if you make the same calls in the same order.",
    "`random.Random(21)` 创建一个随机数生成器。两个生成器用相同的种子启动，按相同顺序调用，就会得到相同的数列。连续向同一个生成器取数，结果可以不同。",
    ("import random\nrandom.Random(21).randint(1, 100) == random.Random(21).randint(1, 100)"),
    "True",
    r"random\.Random\(|default_rng\(",
)
_add(
    "numpy",
    "calculating with whole rows of numbers",
    "整排数字一起算",
    "A numpy array is a row of numbers that calculates as one: `a - b` subtracts item by item, `a > 1` answers for each, `a[a > 1]` keeps those that fit, `a.mean()` is the average.",
    "numpy 数组是一排数字，可以整排一起算：`a - b` 一个对一个地减，`a > 1` 每个都回答一次，`a[a > 1]` 留下符合的，`a.mean()` 是平均。",
    ("import numpy as np\na = np.array([1, 2, 6])\nprint((a - 1).tolist(), a[a > 1].tolist(), float(a.mean()))"),
    "[0, 1, 5] [2, 6] 3.0",
    r"\bnp\.",
)
_add(
    "numpy-table",
    "a whole table of numbers",
    "一整张数字表",
    "An array can have rows and columns. `t[:, 0]` is the first column (every row, column 0), `t[1]` the second row, and `t.mean(axis=1)` gives one average for each row.",
    "数组可以有行有列。`t[:, 0]` 是第一列（每一行的第 0 个），`t[1]` 是第二行，`t.mean(axis=1)` 给每一行各算一个平均。",
    "import numpy as np\nt = np.array([[1, 3], [5, 7]])\nprint(t[:, 0].tolist(), t.mean(axis=1).tolist())",
    "[1, 5] [2.0, 6.0]",
    r"\baxis=|\w\[:, ",
)
_add(
    "pandas",
    "tables",
    "表格",
    '`log["firm"]` is a column, `log[log["firm"] == "harbor"]` keeps some rows, and `log.groupby("firm")["ok"].mean()` calculates the average for each firm.',
    '`log["firm"]` 是一列，`log[log["firm"] == "harbor"]` 只留某些行，`log.groupby("firm")["ok"].mean()` 给每家公司各算一个平均。',
    ('import pandas as pd\nt = pd.DataFrame({"firm": ["a", "a", "b"], "ok": [1, 0, 1]})\nprint(t.groupby("firm")["ok"].mean().to_dict())'),
    "{'a': 0.5, 'b': 1.0}",
    r"\bpd\.",
)
_add(
    "pandas-grid",
    "a table with one column for each week",
    "每周一列的表",
    '`groupby(["firm", "week"])` makes a group for each pair, and `.unstack("week")` turns the weeks into columns. `pivot_table(index=..., columns=..., values=...)` does both at once and gives averages. `.agg(["mean", "size"])` calculates two things for each group; `.idxmax()` is the name of the row with the largest value.',
    '`groupby(["firm", "week"])` 给每一对“公司、星期”各分一组，`.unstack("week")` 再把星期变成列。`pivot_table(index=..., columns=..., values=...)` 把这两步一次做完，给出平均值。`.agg(["mean", "size"])` 给每组同时算两样；`.idxmax()` 是最大的那一行叫什么名字。',
    (
        'import pandas as pd\nt = pd.DataFrame({"firm": ["a", "a", "b", "b"], "week": [1, 2, 1, 2], "n": [5, 7, 4, 9]})\ngrid = t.groupby(["firm", "week"])["n"].sum().unstack("week")\nprint(grid[2].to_dict(), (grid[2] - grid[1]).idxmax())'
    ),
    "{'a': 7, 'b': 9} b",
    r"\.unstack\(|pivot_table\(",
)
_add(
    "floor-division",
    "whole parts and what is left",
    "整除和余数",
    "`a // b` rounds the quotient down and `a % b` gives the remainder. For example, 570 minutes after midnight is 9 hours and 30 minutes. With negative numbers, `-3 // 2` is −2.",
    "`a // b` 是商向下取整，`a % b` 是余数。比如从零点起过了 570 分钟，正好是 9 小时 30 分钟。负数也向下取整，`-3 // 2` 得到 −2。",
    "570 // 60, 570 % 60",
    "(9, 30)",
    r" // | % ",
)
# ---- Files and other programs ----------------------------------------------------------------------------------------
_add(
    "path",
    "files and folders",
    "文件和文件夹",
    '`Path("a") / "b.txt"` is the file b.txt in the folder a. `.read_text()` reads it, `.exists()` asks whether it is there.',
    '`Path("a") / "b.txt"` 就是文件夹 a 里的 b.txt。`.read_text()` 把它读出来，`.exists()` 问它在不在。',
    ('from pathlib import Path\n(Path("a") / "b.txt").name'),
    "'b.txt'",
    r"\bPath\(",
)
_add(
    "json",
    "reading and writing JSON",
    "读写 JSON",
    "JSON is a text format for exchanging data. `json.loads(text)` turns a JSON object into a dictionary and a JSON array into a list. `json.dumps(value)` converts a Python value to JSON text.",
    "JSON 是用文字传递数据的一种格式。`json.loads(text)` 把 JSON 对象转成字典，把 JSON 数组转成列表。`json.dumps(value)` 把 Python 的值转成 JSON 字符串。",
    ('import json\njson.loads(\'{"symbol": "NVDA", "qty": 10}\')["qty"]'),
    "10",
    r"\bjson\.\w+\(",
)
_add(
    "subprocess",
    "starting another program",
    "启动另一个程序",
    "`subprocess.run([program, argument, ...])` starts another program and waits until it ends. If it crashes, your notebook goes on.",
    "`subprocess.run([程序, 参数, ...])` 启动一个独立的程序，等它结束。它崩了，你的 notebook 不受影响。",
    ('import subprocess\nimport sys\nsubprocess.run([sys.executable, "-c", "print(1 + 1)"], capture_output=True, text=True).stdout.strip()'),
    "'2'",
    r"\bsubprocess\.run",
)
_add(
    "popen",
    "talking to a program while it runs",
    "和正在运行的程序对话",
    "`subprocess.Popen(...)` starts another program and does not wait for it. With `stdin=subprocess.PIPE` and `stdout=subprocess.PIPE` you hold both ends: `.stdin.write(...)` sends it text, `.stdin.flush()` makes the text leave at once, and `.stdout.readline()` waits for one line back.",
    "`subprocess.Popen(...)` 启动另一个程序，但不等它结束。加上 `stdin=subprocess.PIPE` 和 `stdout=subprocess.PIPE`，两头就都在你手里：`.stdin.write(...)` 给它发文字，`.stdin.flush()` 让文字马上送出去，`.stdout.readline()` 等它回一行。",
    (
        'import subprocess\nimport sys\np = subprocess.Popen([sys.executable, "-c", "print(input() * 2)"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)\nprint(p.communicate("ab")[0].strip())'
    ),
    "abab",
    r"\bsubprocess\.Popen",
)
_add(
    "threads",
    "several things at the same time",
    "几件事同时做",
    "A thread runs a function beside the rest of the program. `start()` sets it going, `join()` waits until it is done.",
    "线程让一个函数和程序的其他部分同时跑。`start()` 让它开始，`join()` 等它做完。",
    ('import threading\ndone = []\nt = threading.Thread(target=done.append, args=("ok",))\nt.start()\nt.join()\nprint(done)'),
    "['ok']",
    r"\bthreading\.",
)
_add(
    "waiting-threads",
    "threads that wait for each other",
    "线程互相等",
    "`threading.Barrier(5)`: whoever calls `.wait()` stands still until five have arrived; then all start at the same moment. `with lock:` lets one thread in at a time, and the others wait at the door.",
    "`threading.Barrier(5)`：谁调用 `.wait()` 谁就停在那里，等满五个再同时出发。`with lock:` 一次只放一个线程进去，别的在门口等。",
    (
        "import threading\nlock, seen = threading.Lock(), []\ndef work():\n    with lock:\n        seen.append(len(seen))\nthreads = [threading.Thread(target=work) for _ in range(3)]\nfor thread in threads:\n    thread.start()\nfor thread in threads:\n    thread.join()\nprint(seen)"
    ),
    "[0, 1, 2]",
    r"Barrier\(|\b_?lock\b:|\bLock\(",
)
