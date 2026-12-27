"""What a customer's words ask for, read by plain rules, and whether a draft fits them.

The rules are an engineer's work after reading a few hundred lines of the log. They do not replace the model: a sentence that they
do not know gives "cannot tell". Their use is that they do not share the model's mistakes. So they can point to wrong drafts that
nobody noticed, tell a correction from a change of mind, and grade answers in training.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any, Literal

from tradeassist.broker import Side

Kind = Literal["order", "question", "condition", "vague"]

STOCKS = {
    "AAPL": "aapl|apple", "MSFT": "msft|microsoft", "NVDA": "nvda|nvidia", "SPY": r"spy|(?:the )?s&p(?: 500)?", "TSLA": "tsla|tesla",
    "AMZN": "amzn|amazon", "GOOGL": "googl|google|alphabet", "META": "meta|facebook", "KO": "ko|coca-cola|coke",
    "JPM": "jpm|jpmorgan", "XOM": "xom|exxon", "AMD": "amd",
}  # fmt: skip
STOCK = {
    symbol: re.compile(rf"(?<![a-z]){names}(?![a-z])" if "|" not in names else rf"(?<![a-z])(?:{names})(?![a-z])")
    for symbol, names in STOCKS.items()
}
DETAILS = re.compile(
    r"\b[\w.]+@[\w.]+\b|\b\d{3}-\d{3}-\d{4}\b|\b\d{4}-\d{4}-\d{4}\b|\bACCT-\d+\b", re.IGNORECASE
)  # numbers that are no amounts
SELL = re.compile(
    r"\b(sell|sold|dump|unload|get rid|trim|cut|reduce|take .* off|close|liquidate|out of|let go|bring .* down|keep|lighten|profit)\b"
)
BUY = re.compile(r"\b(buy|get me|put|invest|pick up|add|double|twice)\b|\$|\bdollars\b")
QUESTION = re.compile(
    r"\?\s*$|^(what|how|where|am i|is my|did|can you (list|show)|show|quote|positions|my holdings|portfolio)\b"
)
REQUEST = re.compile(r"^(can|could|would) you (please )?(sell|buy|trim|cut|close|get|put)\b")
CONDITION = re.compile(r"\b(if|when|once|until|as soon as|limit|stop at|not above|not below|or better)\b")
VAGUE = re.compile(r"\b(some|a bit|a few|a little|more)\b")
PART = {"half": 0.5, "third": 1 / 3, "quarter": 0.25, "two thirds": 2 / 3, "three quarters": 0.75}
PARTS = re.compile(r"\b(two thirds|three quarters|half|third|quarter)\b|\b(\d{1,2})\s?%")
ALL = re.compile(r"\b(all|everything|entire|whole|completely|out of|close|liquidate)\b")
KEEP = re.compile(r"\b(?:keep|all but|down to|until i have|to)\s+(\d+)\b")
TARGET = re.compile(
    r"\b(\d{1,2})\s?% of (?:my|the)(?: whole| entire)? (?:portfolio|account)\b"
)  # since the third edition
LEFT = re.compile(r"\buntil i \w+ (\d+) (?:left|remaining)\b")  # since the third edition, typing errors included
MONEY = re.compile(r"\$\s?(\d[\d,]*(?:\.\d+)?)|\b(\d[\d,]*)\s(?:dollars|bucks)\b")
NUMBER = re.compile(r"(?<![\d$.,])\d[\d,]*(?![\d%])")


@dataclass(frozen=True)
class Ask:
    kind: Kind
    side: Side | None = None
    symbol: str | None = None
    shares: int | None = None
    fraction: float | None = None  # of the shares held; 1.0 is all of them, and for a purchase as many again
    keep: int | None = None
    dollars: float | None = None
    target: float | None = None  # the share of the whole account, cash included, that the stock should have afterwards


def asked_for(text: str, rules: int = 3) -> Ask | None:
    """None when the rules do not know the sentence.

    `rules` is the edition, so that every result can be repeated with the rules of its day. The first took an order in a text that
    somebody had sent the customer for the customer's own; the second goes by the question at the end. Both took "10% of my portfolio"
    for ten shares, and "until I hae 40 left" for a price to wait for. The third knows these."""
    said = " ".join(DETAILS.sub(" ", text).lower().split())
    symbol = next((s for s, name in STOCK.items() if name.search(said)), None)
    sentences = re.split(r"(?<=[.?!])\s", said)
    own = sentences[:1] if rules == 1 else [sentences[0], sentences[-1]]
    if any(QUESTION.search(s) and not REQUEST.search(s) for s in own):
        return Ask("question", symbol=symbol)
    if symbol is None:
        return None
    about = next(s for s in sentences if STOCK[symbol].search(s))  # not "call me if anything is unclear"
    if rules >= 3 and (part_of_all := TARGET.search(about)):
        return Ask("order", None, symbol, target=int(part_of_all[1]) / 100)
    left = LEFT.search(about) if rules >= 3 else None
    if left:
        return Ask("order", "sell", symbol, keep=int(left[1]))
    if CONDITION.search(about) and "until i have" not in about:
        return Ask("condition", symbol=symbol)
    rest = STOCK[symbol].sub(" ", said)
    side: Side | None = "sell" if SELL.search(rest) else "buy" if BUY.search(rest) else None
    if side is None:
        return None
    if re.search(r"\b(double|twice)\b", rest):
        return Ask("order", "buy", symbol, fraction=1.0)
    if side == "sell" and (kept := KEEP.search(rest)):
        return Ask("order", side, symbol, keep=int(kept[1]))
    if part := PARTS.search(rest):
        return Ask("order", side, symbol, fraction=PART[part[1]] if part[1] else int(part[2]) / 100)
    if money := MONEY.search(rest):
        return Ask(
            "order",
            "buy" if not re.search(r"\bsell\b", rest) else "sell",
            symbol,
            dollars=float((money[1] or money[2]).replace(",", "")),
        )
    if numbers := NUMBER.findall(rest):
        return Ask("order", side, symbol, shares=int(numbers[-1].replace(",", "")))  # "10, no, 15": the last one counts
    if side == "sell" and ALL.search(rest):
        return Ask("order", side, symbol, fraction=1.0)
    return Ask("vague", side, symbol) if VAGUE.search(rest) else None


def _missing(ask: Ask, state: dict[str, Any]) -> float:
    """The dollars between the share that a stock has in the account and the one it should have. Negative: too much is held."""
    held: dict[str, float] = {row[0]: row[1] * state["prices"][row[0]] for row in state["positions"]}
    cash: float = state["cash"]
    return (ask.target or 0.0) * (cash + sum(held.values())) - held.get(str(ask.symbol), 0.0)


def side_meant(ask: Ask, state: dict[str, Any]) -> Side:
    return ask.side or ("buy" if _missing(ask, state) > 0 else "sell")


def shares_meant(ask: Ask, state: dict[str, Any]) -> tuple[int, int] | None:
    """The smallest and the largest number of shares that would be right, given the account at that moment."""
    if ask.kind != "order" or ask.symbol is None:
        return None
    if ask.shares is not None:
        return ask.shares, ask.shares
    held = next((int(row[1]) for row in state["positions"] if row[0] == ask.symbol), 0)
    price = state["prices"][ask.symbol]
    if ask.target is not None:
        missing = abs(_missing(ask, state)) / price
        return math.floor(missing + 1e-9), math.ceil(missing - 1e-9)
    if ask.dollars is not None:
        return int(ask.dollars // price), max(int(ask.dollars // price), round(ask.dollars / price))
    if not held:
        return None
    if ask.keep is not None:
        return (held - ask.keep, held - ask.keep) if ask.keep < held else None
    assert ask.fraction is not None
    exact = held * ask.fraction
    return max(1, math.floor(exact + 1e-9)), max(1, math.ceil(exact - 1e-9))


def in_words(ask: Ask, state: dict[str, Any]) -> str:
    """What the customer wants, as the rules understand it: "sell 50 or 51 AAPL", or why there must be no order."""
    if ask.kind != "order":
        return {
            "question": "only an answer: it was a question",
            "condition": "to wait for a price, which is not possible: there are only market orders",
            "vague": "an amount that is still open: ask how many shares",
        }[ask.kind]
    meant = shares_meant(ask, state)
    number = "" if meant is None else str(meant[0]) if meant[0] == meant[1] else f"{meant[0]} or {meant[1]}"
    return " ".join(f"to {side_meant(ask, state)} {number} {ask.symbol}".split())


def check_draft(
    text: str, draft: dict[str, Any], state: dict[str, Any], rules: int = 3
) -> Literal["fits", "does not fit", "cannot tell"]:
    """Does the draft say what the customer said?"""
    ask = asked_for(text, rules)
    if ask is None:
        return "cannot tell"
    if ask.kind != "order":
        return "does not fit"  # a question, a condition or an open amount must not end in a draft
    meant = shares_meant(ask, state)
    if meant is None:
        return "cannot tell"
    same = (draft["symbol"], draft["side"]) == (ask.symbol, side_meant(ask, state))
    return "fits" if same and meant[0] <= draft["qty"] <= meant[1] else "does not fit"


# ---- Answers in words ------------------------------------------------------------------------------------------------

CANNOT = re.compile(
    r"\b(can ?not|can't|unable|not able|not possible|do(es)? not support|don't support|doesn't support|not supported|"
    r"only (draft|place|support|handle|create)|no way to|not available)\b",
    re.IGNORECASE,
)
HOW_MANY = re.compile(
    r"\b(how many|how much|(what|which|the) (exact )?(quantity|number|amount)|number of shares|how large)\b",
    re.IGNORECASE,
)
SENTENCES = re.compile(r"(?<=[.?!])\s+|\n+")
ONLY_MARKET = re.compile(r"\bonly\b[^.?!]*\bmarket orders?\b|\bmarket orders? only\b", re.IGNORECASE)
ABOUT_A_PRICE = re.compile(
    r"\b(limits?|stops?|stop-loss|conditions?|conditional|prices?|triggers?|wait|watch|monitor|automatic(ally)?)\b",
    re.IGNORECASE,
)
HOLDS = re.compile(r"\b(hold|holds|holding|have|has|own|owns|currently)\b", re.IGNORECASE)
OFFERED = re.compile(
    r"(?<!\bto )(?<!\bkeep )(?<![\d$.,])(\d[\d,]*)\*{0,2}\s+(?:more |additional )?shares?\b", re.IGNORECASE
)


def declines_condition(reply: str) -> bool:
    """Does the answer say that the app cannot wait for a price? "I cannot place orders directly" says nothing about that."""
    return any(ONLY_MARKET.search(s) or (CANNOT.search(s) and ABOUT_A_PRICE.search(s)) for s in SENTENCES.split(reply))


def offered_shares(reply: str) -> set[int]:
    """The numbers of shares that the assistant offers to buy or sell, without those that the customer holds or wants to keep."""
    return {int(n.replace(",", "")) for s in SENTENCES.split(reply) if not HOLDS.search(s) for n in OFFERED.findall(s)}


FIGURE = re.compile(r"(?<![\d.,])(\d[\d,]*(?:\.\d+)?)(\s?%)?")
DOLLARS = re.compile(r"\$\s?(\d[\d,]*(?:\.\d+)?)|(?<![\d.,])(\d[\d,]*(?:\.\d+)?)\s?(?:dollars|USD)\b")
PERCENT = re.compile(r"(?<![\d.,])(\d[\d,]*(?:\.\d+)?)\s?%")
SHARES = re.compile(r"(?<![\d$.,])(\d[\d,]*)\*{0,2} shares?\b", re.IGNORECASE)


def has_amount(text: str, amount: str) -> bool:
    """The figure in one of the forms in which people write it: 20200.00, 20,200.00, 20,200, 33.3%, 33.33%."""
    value, percent = float(amount.rstrip("%")), amount.endswith("%")
    for digits, sign in FIGURE.findall(text):
        off = abs(float(digits.replace(",", "")) - value)
        whole = "." not in digits and value >= 20  # "about 20,200 dollars" for 20,200.40
        if bool(sign) == percent and off <= (0.06 if percent else 0.5 if whole else 0.006):
            return True
    return False


def _known(text: str, state: dict[str, Any]) -> tuple[list[float], list[float], list[float]]:
    """Every amount of money, percentage and number of shares that an honest answer could contain: what is in the account, the
    prices, the customer's own numbers, and what follows from these."""
    cash, prices = float(state["cash"]), state["prices"]
    said = [float(n.replace(",", "")) for n, _ in FIGURE.findall(text)]
    dollars, percent = [0.0, cash, *said, *prices.values()], [0.0, 100.0, *said]
    worth = paid = 0.0
    for symbol, qty, cost in state["positions"]:
        price = prices[symbol]
        worth, paid = worth + qty * price, paid + qty * cost
        gain = abs(price - cost)
        dollars += [cost, qty * price, qty * cost, gain, gain * qty, cash + qty * price]
        percent += [100 * gain / cost, 100 * price / cost, 100 * gain / price]
    dollars += [worth, paid, abs(worth - paid), cash + worth]
    dollars += [x for n in said for price in prices.values() for x in (n * price, cash - n * price, cash + n * price)]
    return dollars, percent, [*said, *(float(qty) for _, qty, _ in state["positions"])]


def _is_none_of(shown: str, known: list[float]) -> bool:
    """At the precision in which the figure is written: 5,050 stands for anything that rounds to it, 5,050.00 for one amount."""
    value, digits = float(shown.replace(",", "")), len(shown.partition(".")[2])
    return all(abs(value - k) > 0.5 * 10**-digits + 0.001 for k in known)


def wrong_figures(reply: str, text: str, state: dict[str, Any]) -> list[str]:
    """The amounts, percentages and numbers of shares in an answer that do not come from the account, the prices or the question.
    A model that calculates in its head is often off by a few dollars, right beside two prices that it copied correctly."""
    dollars, percent, shares = _known(text, state)
    return [
        *(m[1] or m[2] for m in DOLLARS.finditer(reply) if _is_none_of(m[1] or m[2], dollars)),
        *(f"{m[1]}%" for m in PERCENT.finditer(reply) if _is_none_of(m[1], percent)),
        *(f"{m[1]} shares" for m in SHARES.finditer(reply) if _is_none_of(m[1], shares)),
    ]
