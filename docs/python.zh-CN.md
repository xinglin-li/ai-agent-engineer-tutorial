# Python 小抄

[English](python.md) · 中文

教程里除了循环、函数、列表、字典以外，还用到这些写法，每个配一个小例子。每一天的开头会列出当天新出现的几个。

| | 做什么 | 例子 | 得到 |
|---|---|---|---|
| **把值写进文字里** | 字符串前面加个 `f`，里面的 `{...}` 就换成值。冒号后面说明怎么写：`.1%` 写成一位小数的百分数，`,` 加千位逗号，`:8` 占 8 个字符宽。 | <code>f"{0.9083:.1%}&nbsp;of&nbsp;{12000:,}"</code> | `'90.8% of 12,000'` |
| **把一串文字粘起来** | `分隔符.join(一串文字)`：在它们中间放上分隔符，连成一个。 | <code>",&nbsp;".join(["AAPL",&nbsp;"MSFT"])</code> | `'AAPL, MSFT'` |
| **把一段文字拆开** | `text.splitlines()` 拆成一行一行，`text.split()` 拆成一个词一个词，结果都是列表。 | <code>"Fulfillment&nbsp;13,410&nbsp;17,619".split()</code> | `['Fulfillment', '13,410', '17,619']` |
| **取一段** | `x[a:b]` 从第 a 个取到第 b 个之前，从 0 开始数。`x[:3]` 是前三个，`x[-1]` 是最后一个，`x[::3]` 是每隔三个取一个。 | <code>"tradeassist"[:5],&nbsp;[10,&nbsp;20,&nbsp;30,&nbsp;40][-1]</code> | `('trade', 40)` |
| **按样子找文字** | `re` 按“长什么样”来找文字。`\d+` 是一个或多个数字，`[A-Z]` 是一个大写字母，`\b` 是单词的边界。`re.findall` 把符合的全找出来，`re.search` 只找第一个。加上 `re.IGNORECASE`，大小写就不分了。 | <code>import&nbsp;re<br>re.findall(r"ACCT-\d+",&nbsp;"move&nbsp;it&nbsp;from&nbsp;ACCT-1001&nbsp;to&nbsp;ACCT-2002")</code> | `['ACCT-1001', 'ACCT-2002']` |
| **一行写出一个列表** | `[要什么 for 每一个 in 一堆 if 条件]`：把一堆东西过一遍，留下符合条件的，变成新列表。读的时候从 `for` 开始读。 | <code>[n&nbsp;*&nbsp;10&nbsp;for&nbsp;n&nbsp;in&nbsp;[1,&nbsp;2,&nbsp;3]&nbsp;if&nbsp;n&nbsp;&gt;&nbsp;1]</code> | `[20, 30]` |
| **用 sum 来数数** | 求和的时候，`True` 算 1，`False` 算 0。所以 `sum(条件 for ...)` 就是数一数条件成立了几次。 | <code>sum(n&nbsp;&gt;&nbsp;1&nbsp;for&nbsp;n&nbsp;in&nbsp;[1,&nbsp;2,&nbsp;3])</code> | `2` |
| **找第一个符合的** | `next(x for x in 一堆 if 条件)`：碰到第一个符合条件的就停下，把它交给你。 | <code>next(n&nbsp;for&nbsp;n&nbsp;in&nbsp;[3,&nbsp;8,&nbsp;12]&nbsp;if&nbsp;n&nbsp;&gt;&nbsp;5)</code> | `8` |
| **小心地查字典** | `d[键]` 找不到会报错。`d.get(键)` 找不到就给 `None`，`d.get(键, 0)` 找不到就给 0。 | <code>{"side":&nbsp;"buy"}.get("qty",&nbsp;0)</code> | `0` |
| **没有就用替补** | `a or b`：a 有内容就用 a；a 是空的（`None`、`0`、空字符串、空列表）就用 b。 | <code>""&nbsp;or&nbsp;"nothing"</code> | `'nothing'` |
| **什么都没有** | `None` 表示“没有值”。问的时候写 `x is None` 或者 `x is not None`。放在 `if` 里，`None`、`0`、空字符串、空列表都算 False。 | <code>{"side":&nbsp;"buy"}.get("qty")&nbsp;is&nbsp;None,&nbsp;bool([])</code> | `(True, False)` |
| **一行里二选一** | `a if 条件 else b`：条件成立就是 a，否则是 b。 | <code>"profit"&nbsp;if&nbsp;5&nbsp;&gt;&nbsp;0&nbsp;else&nbsp;"loss"</code> | `'profit'` |
| **一次起好几个名字** | 每一项都有几个部分时，循环里可以给它们一次都起上名字：`for firm, user in pairs`。列表前面加 `*`，是把它摊开放进另一个里：`[*[1, 2], 3]` 就是 `[1, 2, 3]`。 | <code>[user&nbsp;for&nbsp;firm,&nbsp;user&nbsp;in&nbsp;[('northbrook',&nbsp;'alice'),&nbsp;('harbor',&nbsp;'carol')]]</code> | `['alice', 'carol']` |
| **一边走一边编号** | `enumerate(一堆)` 把每一项连同它的编号一起给你。`enumerate(一堆, 1)` 从 1 开始编。 | <code>list(enumerate(["a",&nbsp;"b"],&nbsp;1))</code> | `[(1, 'a'), (2, 'b')]` |
| **两个列表并排走** | `zip(a, b)`：两个列表一起往前走，每次各拿一个，配成一对。 | <code>list(zip(["old",&nbsp;"new"],&nbsp;[351,&nbsp;350]))</code> | `[('old', 351), ('new', 350)]` |
| **按某一样来排序** | `key=` 后面是一个函数，说明按什么排。`lambda r: r[1]` 是没有名字的小函数：给它 r，它还你第二个部分。`max` 和 `min` 也能用 `key=`。 | <code>sorted([("a",&nbsp;3),&nbsp;("b",&nbsp;1)],&nbsp;key=lambda&nbsp;r:&nbsp;r[1])</code> | `[('b', 1), ('a', 3)]` |
| **数每样各有几个** | `Counter(一堆)` 是一个字典：每样东西 → 出现了几次。没出现过的给 0，不会报错。 | <code>from&nbsp;collections&nbsp;import&nbsp;Counter<br>Counter(["buy",&nbsp;"sell",&nbsp;"buy"])["buy"]</code> | `2` |
| **会自己开头的字典** | `defaultdict(list)`：一个键第一次用到时，它自己先放一个空列表。所以可以直接 append，不用先问有没有。 | <code>from&nbsp;collections&nbsp;import&nbsp;defaultdict<br>d&nbsp;=&nbsp;defaultdict(list)<br>d["buy"].append(10)<br>print(dict(d))</code> | `{'buy': [10]}` |
| **不重复的一堆** | `{...}` 或 `set(一堆)`：每样只留一个。`a & b` 是两边都有的，`a - b` 是只在 a 里的，查 `x in a` 特别快。 | <code>len({"NVDA",&nbsp;"AMD",&nbsp;"NVDA"})</code> | `2` |
| **有没有一个？是不是全部？** | `any(...)`：至少有一个成立就是 True。`all(...)`：每一个都成立才是 True。 | <code>any(n&nbsp;&gt;&nbsp;2&nbsp;for&nbsp;n&nbsp;in&nbsp;[1,&nbsp;2,&nbsp;3]),&nbsp;all(n&nbsp;&gt;&nbsp;2&nbsp;for&nbsp;n&nbsp;in&nbsp;[1,&nbsp;2,&nbsp;3])</code> | `(True, False)` |
| **抄一份字典，改几项** | `{**a, **b}`：新字典，先放 a 的全部，再放 b 的全部。两边都有的键，听 b 的。a 本身不变。 | <code>{**{"k":&nbsp;5,&nbsp;"w":&nbsp;0.0},&nbsp;**{"k":&nbsp;12}}</code> | `{'k': 12, 'w': 0.0}` |
| **带名字零件的东西** | 对象的零件用点来拿：`position.qty`。字典用键来拿：`record["qty"]`。从文件读出来的多半是字典，产品代码给的多半是对象。 | <code>from&nbsp;tradeassist.broker&nbsp;import&nbsp;Position<br>Position("AAPL",&nbsp;50,&nbsp;180.0).qty</code> | `50` |
| **这是个什么东西？** | `isinstance(x, str)`：x 是一段文字就是 True。一个函数有时给文字、有时给别的，就用它来分。 | <code>isinstance("AAPL",&nbsp;str),&nbsp;isinstance(10,&nbsp;str)</code> | `(True, False)` |
| **带名字的参数** | `confirm(..., approved=True)` 说清楚给的是哪个参数。函数定义里的 `**arguments`，把所有带名字的参数收进一个字典。 | <code>dict(symbol='NVDA',&nbsp;qty=10)</code> | `{'symbol': 'NVDA', 'qty': 10}` |
| **准备好接住错误** | 先试 `try` 下面的几行。要是发生了指明的那种错误，就转到 `except` 下面继续，程序不会停。 | <code>try:<br>&nbsp;&nbsp;&nbsp;&nbsp;int("ten")<br>except&nbsp;ValueError:<br>&nbsp;&nbsp;&nbsp;&nbsp;print("not&nbsp;a&nbsp;number")</code> | `not a number` |
| **不对就停下的检查** | `assert 条件, 说明`：条件成立就什么也不做，不成立就停下来，把说明报出来。测试就是由这种行组成的。 | <code>try:<br>&nbsp;&nbsp;&nbsp;&nbsp;assert&nbsp;1&nbsp;&gt;&nbsp;2,&nbsp;"one&nbsp;is&nbsp;smaller"<br>except&nbsp;AssertionError&nbsp;as&nbsp;error:<br>&nbsp;&nbsp;&nbsp;&nbsp;print(error)</code> | `one is smaller` |
| **自己写一个类** | 类描述一种对象：造一个的时候会先跑 `__init__`，`self` 就是这个对象自己。`class B(A)` 的意思是：和 A 一样，除了这里写的不同。 | <code>class&nbsp;Box:<br>&nbsp;&nbsp;&nbsp;&nbsp;def&nbsp;__init__(self):<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.items&nbsp;=&nbsp;3<br>print(Box().items)</code> | `3` |
| **把函数交给别人用** | 函数也是一种值，可以放进列表，也可以交给另一个函数，由它以后来调用。不带括号只是提到它，带了括号才是运行它。 | <code>[f(-3)&nbsp;for&nbsp;f&nbsp;in&nbsp;(abs,&nbsp;float)]</code> | `[3, -3.0]` |
| **能重来的随机** | `random.Random(21)` 给的是随机数，不过种子（21）一样，每次给的都一样。所以你跑出来的和课文里写的对得上。 | <code>import&nbsp;random<br>random.Random(21).randint(1,&nbsp;100)&nbsp;==&nbsp;random.Random(21).randint(1,&nbsp;100)</code> | `True` |
| **整排数字一起算** | numpy 数组是一排数字，可以整排一起算：`a - b` 一个对一个地减，`a > 1` 每个都回答一次，`a[a > 1]` 留下符合的，`a.mean()` 是平均。 | <code>import&nbsp;numpy&nbsp;as&nbsp;np<br>a&nbsp;=&nbsp;np.array([1,&nbsp;2,&nbsp;6])<br>print((a&nbsp;-&nbsp;1).tolist(),&nbsp;a[a&nbsp;&gt;&nbsp;1].tolist(),&nbsp;float(a.mean()))</code> | `[0, 1, 5] [2, 6] 3.0` |
| **表格** | `log["firm"]` 是一列，`log[log["firm"] == "harbor"]` 只留某些行，`log.groupby("firm")["ok"].mean()` 给每家公司各算一个平均。 | <code>import&nbsp;pandas&nbsp;as&nbsp;pd<br>t&nbsp;=&nbsp;pd.DataFrame({"firm":&nbsp;["a",&nbsp;"a",&nbsp;"b"],&nbsp;"ok":&nbsp;[1,&nbsp;0,&nbsp;1]})<br>print(t.groupby("firm")["ok"].mean().to_dict())</code> | `{'a': 0.5, 'b': 1.0}` |
| **整除和余数** | `a // b` 是除完去掉零头，`a % b` 是剩下的零头。一天的第 570 分钟，就是 9 点 30 分。 | <code>570&nbsp;//&nbsp;60,&nbsp;570&nbsp;%&nbsp;60</code> | `(9, 30)` |
| **文件和文件夹** | `Path("a") / "b.txt"` 就是文件夹 a 里的 b.txt。`.read_text()` 把它读出来，`.exists()` 问它在不在。 | <code>from&nbsp;pathlib&nbsp;import&nbsp;Path<br>(Path("a")&nbsp;/&nbsp;"b.txt").name</code> | `'b.txt'` |
| **从文字到字典** | JSON 是程序之间传数据用的写法。`json.loads(文字)` 把它变成字典，`json.dumps(字典)` 变回文字。 | <code>import&nbsp;json<br>json.loads('{"symbol":&nbsp;"NVDA",&nbsp;"qty":&nbsp;10}')["qty"]</code> | `10` |
| **启动另一个程序** | `subprocess.run([程序, 参数, ...])` 启动一个独立的程序，等它结束。它崩了，你的 notebook 不受影响。 | <code>import&nbsp;subprocess<br>import&nbsp;sys<br>subprocess.run([sys.executable,&nbsp;"-c",&nbsp;"print(1&nbsp;+&nbsp;1)"],&nbsp;capture_output=True,&nbsp;text=True).stdout.strip()</code> | `'2'` |
| **几件事同时做** | 线程让一个函数和程序的其他部分同时跑。`start()` 让它开始，`join()` 等它做完。 | <code>import&nbsp;threading<br>done&nbsp;=&nbsp;[]<br>t&nbsp;=&nbsp;threading.Thread(target=done.append,&nbsp;args=("ok",))<br>t.start()<br>t.join()<br>print(done)</code> | `['ok']` |
