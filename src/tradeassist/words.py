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
)  # since the second edition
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


def asked_for(text: str, rules: int = 2) -> Ask | None:
    """None when the rules do not know the sentence.

    `rules=1` is the first edition, from before customers asked for "10% of my portfolio". It took that for ten shares."""
    said = " ".join(DETAILS.sub(" ", text).lower().split())
    symbol = next((s for s, name in STOCK.items() if name.search(said)), None)
    sentences = re.split(r"(?<=[.?!])\s", said)
    if QUESTION.search(sentences[0]) and not REQUEST.search(sentences[0]):
        return Ask("question", symbol=symbol)
    if symbol is None:
        return None
    about = next(s for s in sentences if STOCK[symbol].search(s))  # not "call me if anything is unclear"
    if rules >= 2 and (part_of_all := TARGET.search(about)):
        return Ask("order", None, symbol, target=int(part_of_all[1]) / 100)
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


def check_draft(
    text: str, draft: dict[str, Any], state: dict[str, Any], rules: int = 2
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
    side = ask.side or ("buy" if _missing(ask, state) > 0 else "sell")
    same = (draft["symbol"], draft["side"]) == (ask.symbol, side)
    return "fits" if same and meant[0] <= draft["qty"] <= meant[1] else "does not fit"


# ---- Answers in words ------------------------------------------------------------------------------------------------

CANNOT = re.compile(
    r"\b(can ?not|can't|unable|not able|not possible|do(es)? not support|don't support|doesn't support|not supported|"
    r"only (draft|place|support|handle|create)|no way to|not available)\b",
    re.IGNORECASE,
)
HOW_MANY = re.compile(r"\b(how many|how much|what quantity|which quantity|number of shares|how large)\b", re.IGNORECASE)

FIGURE = re.compile(r"(?<![\d.,])(\d[\d,]*(?:\.\d+)?)(\s?%)?")


def has_amount(text: str, amount: str) -> bool:
    """The figure in one of the forms in which people write it: 20200.00, 20,200.00, 20,200, 33.3%, 33.33%."""
    value, percent = float(amount.rstrip("%")), amount.endswith("%")
    for digits, sign in FIGURE.findall(text):
        off = abs(float(digits.replace(",", "")) - value)
        whole = "." not in digits and value >= 20  # "about 20,200 dollars" for 20,200.40
        if bool(sign) == percent and off <= (0.06 if percent else 0.5 if whole else 0.006):
            return True
    return False
