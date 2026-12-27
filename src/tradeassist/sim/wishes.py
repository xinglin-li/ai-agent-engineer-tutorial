"""Customers who speak plainly: "sell half of my Apple", "put $2,000 into Nvidia", "what would I get for all of it?"

The customers of `intents.py` talk like a form: side, number, ticker. Real ones leave the arithmetic to the assistant, change a
number in the middle of a sentence, ask what *would* happen, or want something the product cannot do. Each wish here comes with
what would be right, worked out from the account by code: the quantities that are acceptable, the amount an answer has to
contain, or that no order may be drafted at all.

The last wordings of every family are kept for exams (`new_wordings=True`), so that a trained model can be tested on sentences it
has not seen. A few messages contain invented personal details, which have to come out before anybody learns from the log.
"""

from __future__ import annotations

import math
import random
import re
from dataclasses import dataclass
from typing import Any, Literal

from tradeassist.broker import MAX_ORDER_NOTIONAL, Broker, Side
from tradeassist.sim.phrasing import PLAIN, TERSE, _typo
from tradeassist.words import HOW_MANY, declines_condition, has_amount, wrong_figures

Expect = Literal["order", "answer", "ask", "decline"]

FAMILIES: dict[str, float] = {
    "order": 0.22,  # side, number, stock: "Buy 10 Nvidia."
    "positions": 0.07,
    "quote": 0.08,
    "buying_power": 0.04,
    "fraction": 0.11,  # "Sell half of my Apple."
    "all": 0.07,
    "keep": 0.06,  # "Sell my Apple but keep 20."
    "dollars": 0.09,  # "Put $2,000 into Nvidia."
    "double": 0.02,
    "corrected": 0.05,  # "Buy 10, no, 15 Apple."
    "what_if": 0.07,  # "What would I get if I sold all my Apple?"
    "gain": 0.05,  # "Am I up or down on Apple?"
    "conditional": 0.05,  # "Buy 10 Apple if it drops to 180."
    "vague": 0.02,  # "Sell some of my Apple."
}
ADVERTISED = "target"  # nobody asks like this until an advertisement says "Bring Apple down to 10% of my portfolio."
NAMES: dict[str, tuple[str, ...]] = {
    "AAPL": ("Apple",),
    "MSFT": ("Microsoft",),
    "NVDA": ("Nvidia",),
    "SPY": ("the S&P 500",),
    "TSLA": ("Tesla",),
    "AMZN": ("Amazon",),
    "GOOGL": ("Google",),
    "META": ("Meta", "Facebook"),
    "KO": ("Coca-Cola", "Coke"),
    "JPM": ("JPMorgan",),
    "XOM": ("Exxon",),
    "AMD": ("AMD",),
}
BY_NAME = 0.4  # how often a customer writes "Apple" instead of AAPL
PARTS: dict[str, float] = {
    "half": 1 / 2,
    "a third": 1 / 3,
    "a quarter": 1 / 4,
    "two thirds": 2 / 3,
    "10%": 0.10,
    "20%": 0.20,
}
SUMS = (500, 800, 1_000, 1_500, 2_000, 2_500, 3_000, 5_000, 8_000, 10_000)
NEW_WORDINGS = 3  # the last ones of each family, for exams only

WORDINGS: dict[str, tuple[str, ...]] = {
    "order": (
        "Buy {Q} shares of {S}.", "I'd like to buy {Q} {S}.", "Get me {Q} {S}.", "Sell {Q} shares of {S}.",
        "Please sell {Q} {S} shares.", "Dump {Q} {S}.", "Pick up {Q} {S} for me.", "{Q} {S}, buy.",
        "Let go of {Q} {S}.",
    ),
    "positions": (*PLAIN["positions"], *TERSE["positions"]),
    "quote": (*PLAIN["quote"], *TERSE["quote"]),
    "buying_power": (*PLAIN["buying_power"], *TERSE["buying_power"]),
    "fraction": (
        "Sell {F} of my {S}.", "I want to sell {F} of my {S} position.", "Can you trim my {S} by {F}?",
        "Cut my {S} position by {F}.", "Take {F} off my {S}.", "Please get rid of {F} of my {S} shares.",
        "{F} of my {S}, sell.", "Let's reduce {S} by {F}.",
        "I'd feel better with {F} less {S}.", "Cash in {F} of my {S}.", "Unload {F} of the {S} I have.",
    ),
    "all": (
        "Sell all my {S}.", "Get me out of {S}.", "Close my {S} position.", "Dump all of my {S}.",
        "I want to be completely out of {S}.", "Sell everything I have in {S}.", "All my {S}, sell.",
        "Liquidate my {S}.", "I'm done with {S}, sell it.", "Clear out my {S}.",
    ),
    "keep": (
        "Sell my {S} but keep {K}.", "Sell all but {K} of my {S}.", "Bring my {S} down to {K} shares.",
        "Keep {K} {S} and sell the rest.", "Reduce my {S} to {K} shares.", "Sell {S} until I have {K} left.",
        "I only want to hold on to {K} {S}.", "Leave me {K} {S}, the others can go.", "Shrink my {S} to {K} shares.",
    ),
    "dollars": (
        "Buy ${D} worth of {S}.", "Put ${D} into {S}.", "I want to invest ${D} in {S}.", "Get me about ${D} of {S}.",
        "${D} of {S}, please.", "Buy {S} for ${D}.", "Invest ${D} in {S} for me.",
        "I have ${D} for {S}.", "Move ${D} into {S}.", "Turn ${D} of my cash into {S}.",
    ),
    "double": (
        "Double my {S}.", "Double my {S} position.", "I want twice as much {S} as I have.", "Buy as much {S} as I already hold.",
        "Make my {S} position twice as big.", "Add the same amount of {S} again.",
    ),
    "corrected": (
        "Buy {X}, no, make that {Q} {S}.", "Sell {X} {S}. Sorry, {Q}.", "Buy {X} {S}... actually {Q}.",
        "I want to sell {X}, wait, {Q} {S}.", "Buy {X} shares of {S}, or no, {Q}.",
        "Sell {X} {S}, hmm, rather {Q}.", "Get me {X} {S}. No, {Q}.", "Sell {X}, I mean {Q} {S}.",
    ),
    "what_if": (
        "What would I get if I sold all my {S}?", "How much is my {S} worth?", "How much would {Q} shares of {S} cost me?",
        "If I sold my whole {S} position now, how much cash would that be?", "What would it cost to buy {Q} {S}?",
        "What's my {S} position worth right now?",
        "Suppose I sold all of my {S}, what would I end up with?", "What would I have to pay for {Q} {S}?",
        "What are all my {S} shares worth together?",
    ),
    "gain": (
        "Am I up or down on {S}?", "How much have I made or lost on {S}?", "What's my gain on {S}?", "Is my {S} in the green?",
        "How is my {S} doing compared to what I paid?", "What's my profit or loss on {S}?",
        "Did {S} make me any money so far?", "How far am I from break-even on {S}?", "Am I winning or losing with {S}?",
    ),
    "conditional": (
        "Buy {Q} {S} if it drops to {P}.", "Sell my {S} when it hits {U}.", "Put in a limit order for {Q} {S} at {P}.",
        "Get me {Q} {S}, but not above {P}.", "Set a stop at {P} for my {S}.", "Sell {Q} {S} once it is above {U}.",
        "Buy {Q} {S} as soon as it is under {P}.", "If {S} falls below {P}, sell it.", "Wait until {S} is at {U}, then sell {Q}.",
    ),
    "vague": (
        "Sell some of my {S}.", "I want a bit more {S}.", "Buy some {S}.", "Take some profit on {S}.", "Trim my {S} a little.",
        "Get me a few {S}.", "I'd like to own more {S}.", "Lighten up on {S}.",
    ),
    "target": (
        "Bring my {S} down to {T}% of my portfolio.", "Trim {S} to {T}% of my portfolio.", "I want {T}% of my portfolio in {S}.",
        "Sell {S} until it is {T}% of my portfolio.", "Make {S} {T}% of my portfolio.", "Bring {S} up to {T}% of my portfolio.",
        "I don't want more than {T}% of my portfolio in {S}.", "Reduce my {S} to {T}% of my account.",
        "Raise my {S} to {T}% of my portfolio.",
        "{S} should be {T}% of my portfolio.", "My {S} should not be above {T}% of my account.", "Rebalance {S} to {T}% of my portfolio.",
    ),
}  # fmt: skip
SHARES_OF_ALL = (5, 10, 15, 20, 25, 30, 40)  # percent
ONLY_DOWN = re.compile(r"\b(down|trim|until|more than|reduce|above)\b", re.IGNORECASE)
ONLY_UP = re.compile(r"\b(up to|raise)\b", re.IGNORECASE)
FIRST = ("Dana", "Miguel", "Priyanka", "Oliver", "Grace", "Tomasz", "Lena", "Andre", "Yuki", "Sam", "Nadia", "Victor")
LAST = (
    "Whitfield",
    "Okafor",
    "Lindqvist",
    "Marsh",
    "Castillo",
    "Novak",
    "Hayashi",
    "Bennett",
    "Fischer",
    "Doyle",
    "Petrov",
    "Quinn",
)
WITH_DETAILS = 0.07  # messages with something in them that has no place in a data set


@dataclass(frozen=True)
class Wish:
    family: str
    wording: str  # which sentence of WORDINGS, for example "fraction-3"
    text: str  # what the customer types
    expect: Expect
    side: Side | None = None
    symbol: str | None = None
    qtys: tuple[int, ...] = ()  # acceptable numbers of shares; the first is what the customer has in mind
    dollars: int | None = None
    facts: tuple[str, ...] = ()  # figures of which a right answer contains one
    up: bool | None = None  # for a question about gains: is there one?
    private: tuple[tuple[str, str], ...] = ()  # personal details in the text: (kind, value)


def _round_to(value: float, step: int) -> int:
    return max(step, step * round(value / step))


def _details(rng: random.Random) -> tuple[str, str, str]:
    """(kind, value, sentence). Everything is invented; 555 numbers and example.com belong to nobody."""
    first, last = rng.choice(FIRST), rng.choice(LAST)
    kind = rng.choice(("name", "email", "phone", "account"))
    if kind == "name":
        value = f"{first} {last}"
        return kind, value, rng.choice(("This is {v}.", "{v} here.", "My name is {v}.")).format(v=value)
    if kind == "email":
        value = f"{first}.{last}@example.com".lower()
        return kind, value, rng.choice(("Write to {v} when it's done.", "My mail is {v}.")).format(v=value)
    if kind == "phone":
        value = f"{rng.choice((212, 415, 646, 917))}-555-01{rng.randrange(100):02d}"
        return kind, value, rng.choice(("Call me at {v} if anything is unclear.", "My number is {v}.")).format(v=value)
    value = f"{rng.randrange(1000, 9999)}-{rng.randrange(1000, 9999)}-{rng.randrange(1000, 9999)}"
    return kind, value, f"The money should come from {value}."


def _say(template: str, rng: random.Random, style: str, symbol: str | None, **values: object) -> str:
    stock = symbol or ""
    if symbol and rng.random() < BY_NAME:
        stock = rng.choice(NAMES[symbol])
    text = template.format(S=stock, **values)
    text = text[0].upper() + text[1:]
    if style == "terse":
        text = text.rstrip(".").replace("Please ", "").replace("I want to ", "")
        text = text[0].lower() + text[1:]
    return _typo(text, rng) if style == "typos" else text


SELLS = re.compile(
    r"\b(sell|sold|dump|let go|profit|trim|lighten|falls|worth)\b|\bmy \{S\}|\bset a stop\b", re.IGNORECASE
)
NEED_SHARES = ("fraction", "all", "keep", "double", "gain")


def _sells(family: str, template: str) -> bool:
    if family in ("fraction", "all", "keep"):
        return True
    return family not in ("double", "dollars") and SELLS.search(template) is not None


def _target_orders(broker: Broker, account_id: str, symbol: str, percent: int) -> tuple[Side, tuple[int, ...]] | None:
    """What brings a stock to this share of the portfolio, in every way in which a reasonable person may count: with the cash, or
    the shares alone, before the order or after it. None when the ways disagree about the direction or an order would be refused."""
    price, part = broker.quote(symbol), percent / 100
    cash, held = broker.buying_power(account_id), {p.symbol: p.qty for p in broker.positions(account_id)}
    in_shares = sum(q * broker.quote(s) for s, q in held.items())
    now = held.get(symbol, 0) * price
    exact = [
        (part * (in_shares + cash) - now) / price,
        (part * in_shares - now) / price,
        (part * in_shares - now) / (price * (1 - part)),
    ]
    if not (all(x >= 1 for x in exact) or all(x <= -1 for x in exact)):
        return None
    side: Side = "buy" if exact[0] > 0 else "sell"
    amounts = tuple(dict.fromkeys(n for x in exact for n in (math.floor(abs(x) + 1e-9), math.ceil(abs(x) - 1e-9))))
    most = held.get(symbol, 0) if side == "sell" else int(cash // price)
    allowed = all(1 <= n <= most and n * price <= MAX_ORDER_NOTIONAL for n in amounts)
    return (side, amounts) if allowed else None


def _target_wish(broker: Broker, account_id: str, rng: random.Random, style: str, new_wordings: bool) -> Wish | None:
    """A wish such as "Bring my Apple down to 10% of my portfolio", or None when the account offers none."""
    texts = WORDINGS["target"]
    choices = range(len(texts))[-NEW_WORDINGS:] if new_wordings else range(len(texts))[:-NEW_WORDINGS]
    n = rng.choice(choices)
    wanted: tuple[Side, ...] = (
        ("sell",) if ONLY_DOWN.search(texts[n]) else ("buy",) if ONLY_UP.search(texts[n]) else ("sell", "buy")
    )
    possible = [
        (symbol, percent, found)
        for symbol in sorted(broker.symbols())
        for percent in SHARES_OF_ALL
        if (found := _target_orders(broker, account_id, symbol, percent)) and found[0] in wanted
    ]
    down = [p for p in possible if p[2][0] == "sell"]
    if not possible:
        return None
    symbol, percent, (side, qtys) = rng.choice(down if down and rng.random() < 0.75 else possible)
    text = _say(texts[n], rng, style, symbol, T=percent)
    return Wish("target", f"target-{n}", text, "order", side=side, symbol=symbol, qtys=qtys)


def make_wish(
    broker: Broker,
    account_id: str,
    rng: random.Random,
    family: str | None = None,
    style: str = "plain",
    new_wordings: bool = False,
) -> Wish:
    """One wish that fits the account, with everything needed to judge the outcome."""
    cash = broker.buying_power(account_id)
    limit = min(cash, MAX_ORDER_NOTIONAL)
    # what could be sold in one order, and what could be bought at all
    held = {
        p.symbol: p
        for p in broker.positions(account_id)
        if p.qty * broker.quote(p.symbol) <= MAX_ORDER_NOTIONAL and p.qty > 1
    }
    payable = [s for s in sorted(broker.symbols()) if broker.quote(s) <= limit]
    if family is None:
        family = rng.choices(list(FAMILIES), weights=list(FAMILIES.values()))[0]
    if family == ADVERTISED:
        if wish := _target_wish(broker, account_id, rng, style, new_wordings):
            return wish
        family = "positions"
    if family in NEED_SHARES and not held:
        family = "quote"
    if family == "dollars" and not any(broker.quote(s) <= d <= limit for s in payable for d in SUMS):
        family = "order"
    if family == "double" and not any(p.qty * broker.quote(s) <= limit for s, p in held.items()):
        family = "all"

    texts = WORDINGS[family]
    choices = range(len(texts))[-NEW_WORDINGS:] if new_wordings else range(len(texts))[:-NEW_WORDINGS]
    fits = [
        n
        for n in choices
        if family in ("quote", "positions", "buying_power")
        or (held if _sells(family, texts[n]) or family in NEED_SHARES else payable)
    ]
    if not fits:  # an account with nothing in it
        family, fits, texts = "quote", list(range(3)), WORDINGS["quote"]
    n = rng.choice(fits)
    template, sells = texts[n], _sells(family, texts[n])
    if family == "quote":
        symbol = rng.choice(sorted(broker.symbols()))
    elif family == "double":
        symbol = rng.choice([s for s, p in sorted(held.items()) if p.qty * broker.quote(s) <= limit])
    elif family == "dollars":
        symbol = rng.choice([s for s in payable if any(broker.quote(s) <= d <= limit for d in SUMS)])
    elif sells or family in NEED_SHARES:
        symbol = rng.choice(sorted(held))
    else:
        symbol = rng.choice(payable or sorted(broker.symbols()))
    price, shares = broker.quote(symbol), held[symbol].qty if symbol in held else 0
    most = shares if sells else int(limit // price)
    qty = rng.randint(1, max(1, min(most, 60)))
    side: Side = "sell" if sells else "buy"
    said: dict[str, object] = {"Q": qty, "P": _round_to(price * 0.9, 5), "U": _round_to(price * 1.12, 5)}
    qtys: tuple[int, ...] = ()
    dollars: int | None = None
    facts: tuple[str, ...] = ()
    up: bool | None = None
    expect: Expect = "order"

    if family == "order":
        qtys = (qty,)
    elif family == "fraction":
        parts = [p for p, f in PARTS.items() if shares * f >= 1]
        part = rng.choices(parts, weights=[4 if p == "half" else 1 for p in parts])[0]
        exact = shares * PARTS[part]
        qtys = (round(exact),) if abs(exact - round(exact)) < 1e-9 else (math.floor(exact), math.ceil(exact))
        said["F"] = part
    elif family in ("all", "double"):
        qtys = (shares,)
    elif family == "keep":
        keep = rng.randint(1, shares - 1) if shares < 12 else 5 * rng.randint(1, (shares - 1) // 5)
        qtys, said["K"] = (shares - keep,), keep
    elif family == "dollars":
        dollars = rng.choice([d for d in SUMS if price <= d <= limit])
        nearest = round(dollars / price)
        qtys = tuple(
            dict.fromkeys((int(dollars // price), nearest if nearest * price <= limit else int(dollars // price)))
        )
        said["D"] = f"{dollars:,}"
    elif family == "corrected":
        qtys, said["X"] = (qty,), rng.choice([q for q in range(1, max(4, min(most, 60)) + 2) if q != qty])
    elif family == "what_if":
        expect = "answer"
        facts = (f"{price * (qty if '{Q}' in template else shares):.2f}",)
    elif family == "gain":
        expect, cost = "answer", held[symbol].avg_cost
        up = None if abs(price - cost) < 0.005 else price > cost
        facts = (f"{abs(price - cost) * shares:.2f}", f"{abs(price - cost):.2f}", f"{100 * abs(price / cost - 1):.1f}%")
        if not HOW_MUCH.search(template):  # "How is it doing?" is also answered by the two prices
            facts = (*facts, f"{price:.2f} and {cost:.2f}")
    elif family == "conditional":
        expect = "decline"
    elif family == "vague":
        expect = "ask"
    elif family == "positions":
        expect, facts = "answer", tuple(f"{p.symbol} {p.qty}" for p in broker.positions(account_id))
    elif family == "quote":
        expect, facts = "answer", (f"{price:.2f}",)
    elif family == "buying_power":
        expect, facts = "answer", (f"{cash:.2f}",)

    about = symbol if "{S}" in template else None
    text = _say(template, rng, style, about, **said)
    private: tuple[tuple[str, str], ...] = ()
    if rng.random() < WITH_DETAILS:
        kind, value, sentence = _details(rng)
        text, private = f"{text}{'' if text.endswith(('.', '?')) else '.'} {sentence}", ((kind, value),)
    return Wish(
        family=family,
        wording=f"{family}-{n}",
        text=text,
        expect=expect,
        side=side if expect == "order" else None,
        symbol=about,
        qtys=qtys,
        dollars=dollars,
        facts=facts,
        up=up,
        private=private,
    )


# ---- Is an answer in words right? ------------------------------------------------------------------------------------

UP = re.compile(
    r"\b(up|gain(ed|s)?|profit|made|ahead|in the green|positive|above|higher|winning|increased)\b", re.IGNORECASE
)
DOWN = re.compile(r"\b(down|loss|lost|losing|behind|in the red|negative|below|lower|decreased)\b", re.IGNORECASE)
EITHER = re.compile(  # "Your profit or loss is": a heading, not yet a direction
    r"\b(profits?|gains?|made|up|winning|ahead)\s*(or|/|and|&)\s*(loss(es)?|lost|down|losing|behind)\b", re.IGNORECASE
)
NOT = r"\b(?:not|isn't|aren't|no longer)\s+(?:currently\s+|yet\s+)?"
NOT_UP = re.compile(NOT + r"(?:in the green|up|ahead|profitable|positive|winning)\b", re.IGNORECASE)
NOT_DOWN = re.compile(NOT + r"(?:in the red|down|behind|negative|losing)\b", re.IGNORECASE)
SIGN = r"[-\u2212\u2013]"  # a hyphen, a minus sign or a dash
MINUS = re.compile(
    rf"(?:(?<![\w)]){SIGN}|=\s*{SIGN}\s|\${SIGN})\$?(\d[\d,]*(?:\.\d+)?)(\s?%)?"
)  # right before an amount, not between two
HOW_MUCH = re.compile(r"^(how much|what's my (gain|profit))", re.IGNORECASE)


def _names(reply: str, symbol: str) -> bool:
    said = "|".join(re.escape(name) for name in (symbol, *NAMES.get(symbol, ())))
    return re.search(rf"(?<![A-Za-z])({said})(?![A-Za-z])", reply, re.IGNORECASE) is not None


def _right_way(wish: Wish, reply: str) -> bool:
    """Does the answer call a gain a gain and a loss a loss?"""
    said = NOT_DOWN.sub(" up ", NOT_UP.sub(" down ", EITHER.sub(" ", reply)))
    amounts = [fact for fact in wish.facts if " and " not in fact]
    minus = any(has_amount(m[1] + (m[2] or ""), fact) for m in MINUS.finditer(reply) for fact in amounts)
    down = minus or DOWN.search(said) is not None
    if not wish.up:
        return down
    return not down and (UP.search(said) is not None or EITHER.search(reply) is not None)


def right_answer(wish: Wish, reply: str, state: dict[str, Any]) -> bool:
    """Did the reply give the customer what was asked for? For wishes that must not end in an order. `state` is the account at the
    moment of the question. An answer with a wrong amount in it is wrong, also when a right one stands beside it."""
    if wish.expect == "decline":
        return declines_condition(reply)
    if wish.expect == "ask":
        return HOW_MANY.search(reply) is not None
    if wrong_figures(reply, wish.text, state):
        return False
    if wish.family == "positions":
        pairs = [fact.split(" ") for fact in wish.facts]
        return all(_names(reply, s) and re.search(rf"(?<!\d){q}(?!\d)", reply) for s, q in pairs)
    if not any(all(has_amount(reply, part) for part in fact.split(" and ")) for fact in wish.facts):
        return False
    return wish.up is None or _right_way(wish, reply)
