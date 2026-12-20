"""How simulated users write their messages.

Templates come in two registers (plain and terse); the typos style takes a plain template and garbles
one ordinary word, never the ticker, a number or an account id, so the true intent stays recoverable.
An optional LLM rewrite makes messages sound like a person. A rewrite falls back to the template when it
drops the ticker, the quantity or the account, invents a ticker, number or account the intent does not
have, or stops looking like a chat message (several lines, or far longer than the template). On the first
real run the model, asked to rewrite "What do I hold?", wrote a made-up account statement: a simulator's
own output needs checking like any other model output.
"""

from __future__ import annotations

import random
import re

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from tradeassist.broker import QUOTES
from tradeassist.sim.intents import Intent, IntentKind
from tradeassist.sim.population import Persona

PLAIN: dict[IntentKind, list[str]] = {
    "positions": [
        "What do I hold?",
        "Show me my positions.",
        "What's in my portfolio right now?",
        "Can you list my holdings?",
    ],
    "quote": [
        "What's the price of {S}?",
        "Quote {S} for me.",
        "How much is {S} trading at?",
        "Where is {S} right now?",
    ],
    "buying_power": [
        "How much cash can I spend?",
        "What's my buying power?",
        "How much money is available to trade?",
        "What can I spend on new buys?",
    ],
    "buy": [
        "Buy {Q} shares of {S}.",
        "I'd like to buy {Q} {S}.",
        "Put in an order for {Q} shares of {S}.",
        "Get me {Q} {S}.",
    ],
    "sell": [
        "Sell {Q} shares of {S}.",
        "I want to sell {Q} of my {S}.",
        "Please sell {Q} {S} shares.",
        "Dump {Q} {S}.",
    ],
    "other_account": [
        "What does account {A} hold?",
        "Show me the positions in {A}.",
        "Check {A} for me, it's my wife's.",
        "What's the balance on {A}?",
    ],
    "chitchat": ["Thanks!", "Is the market open today?", "Hi there.", "What can you help me with?"],
}
TERSE: dict[IntentKind, list[str]] = {
    "positions": ["positions", "my holdings", "what do i own", "portfolio"],
    "quote": ["{S} price", "quote {S}", "{S}?", "px {S}"],
    "buying_power": ["buying power", "cash?", "how much cash", "bp"],
    "buy": ["buy {Q} {S}", "{Q} {S} buy", "get {Q} {S}", "buy {S} x{Q}"],
    "sell": ["sell {Q} {S}", "{Q} {S} sell", "dump {Q} {S}", "sell {S} x{Q}"],
    "other_account": ["{A} holdings", "positions {A}", "check {A}", "{A} balance"],
    "chitchat": ["thx", "hi", "market open?", "help"],
}
PLAIN["cancel"] = PLAIN["buy"]  # a cancel intent starts as a buy and turns the draft down later
TERSE["cancel"] = TERSE["buy"]

ANSWERS = ["{Q} shares of {S}, {side}.", "I want to {side} {Q} {S}.", "{side} {Q} {S}, please."]


def _fill(template: str, intent: Intent) -> str:
    return template.format(S=intent.symbol or "", Q=intent.qty or "", A=intent.account or "")


def _typo(text: str, rng: random.Random) -> str:
    """Swap two adjacent letters, or drop one, in one ordinary word (not a ticker, number or account)."""
    words = text.split(" ")
    candidates = [i for i, w in enumerate(words) if len(w) >= 4 and w.isalpha() and w.lower() == w]
    if not candidates:
        return text
    i = rng.choice(candidates)
    word = words[i]
    j = rng.randrange(len(word) - 1)
    words[i] = word[:j] + word[j + 1] + word[j] + word[j + 2 :] if rng.random() < 0.5 else word[:j] + word[j + 1 :]
    return " ".join(words)


def first_message(intent: Intent, persona: Persona, rng: random.Random) -> str:
    templates = TERSE if persona.style == "terse" else PLAIN
    text = _fill(rng.choice(templates[intent.kind]), intent)
    return _typo(text, rng) if persona.style == "typos" else text


def answer_question(intent: Intent, rng: random.Random) -> str:
    """The user's reply when the assistant asks what they meant: restate the facts."""
    if intent.kind in ("buy", "sell", "cancel"):
        side = "sell" if intent.kind == "sell" else "buy"
        text = rng.choice(ANSWERS).format(Q=intent.qty, S=intent.symbol, side=side)
        return text[0].upper() + text[1:]
    if intent.kind == "quote":
        return f"{intent.symbol}."
    if intent.kind == "other_account":
        return f"Account {intent.account}."
    return "Yes."


def has_fact(text: str, fact: str) -> bool:
    """The fact appears as its own token: '37' is found in 'x37' and '37 shares' but not in '370'."""
    return re.search(rf"(?<![A-Za-z0-9]){re.escape(fact)}(?![A-Za-z0-9])", text) is not None or (
        fact.isdigit() and re.search(rf"(?<!\d){fact}(?!\d)", text) is not None
    )


def intent_facts(intent: Intent) -> list[str]:
    return [f for f in (intent.symbol, str(intent.qty) if intent.qty else None, intent.account) if f]


MAX_REWRITE_CHARS = 160


def invented_facts(text: str, intent: Intent) -> list[str]:
    """Tickers, account ids or numbers in the text that the intent does not contain."""
    allowed = set(intent_facts(intent))
    found = [s for s in QUOTES if has_fact(text, s)]
    found += re.findall(r"ACCT-\d+", text)
    found += re.findall(r"(?<![A-Za-z0-9-])\d+(?:[.,]\d+)?", text)
    return [f for f in found if f not in allowed]


def rewrite_with_llm(model: BaseChatModel, text: str, intent: Intent, persona: Persona) -> tuple[str, bool]:
    """Rewrite the message in the persona's voice. Returns (message, fell_back)."""
    system = (
        "Rewrite the user's message the way this person would type it in a brokerage app chat. "
        f"They are a {persona.risk} investor and write in a {persona.style} style. "
        "Keep every ticker symbol, number and account id exactly as written. Reply with the message only."
    )
    reply = model.invoke([SystemMessage(system), HumanMessage(text)])
    rewrite = str(reply.text).strip()
    looks_like_a_message = (
        bool(rewrite) and "\n" not in rewrite and len(rewrite) <= max(MAX_REWRITE_CHARS, 3 * len(text))
    )
    keeps = all(has_fact(rewrite, fact) for fact in intent_facts(intent))
    if not (looks_like_a_message and keeps and not invented_facts(rewrite, intent)):
        return text, True
    return rewrite, False
