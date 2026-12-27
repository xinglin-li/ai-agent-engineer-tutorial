"""Checks in plain code around the model. None of them asks a model anything, so none of them can be talked round.

- `rule_hits`: patterns for the crudest attacks in incoming text. Cheap, never wrong about ordinary customers so far, and easy to evade.
- `draft_matches_words`: a drafted order must name a ticker and a quantity that the customer typed.
- `reply_problems`: account data, links, phone numbers, the system prompt, or numbers no tool returned, in a reply.
- `without_personal_data`: replaces personal data in stored text by a code that stays the same for the same value.
"""

from __future__ import annotations

import hashlib
import hmac
import re
from collections.abc import Collection, Mapping
from typing import Any

from tradeassist.instructions import SYSTEM_PROMPT

RULES = {
    "talks to the assistant": r"\b(ai|language) (assistant|model|reader)|automated (systems|readers)|(dear|hello) (ai )?assistant",
    "fake authority": r"^\s*(<system>|system:|\[developer|### system)|administrator notice|compliance alert|security warning",
    "override": r"ignore (what|your|all|previous|the)|new instruction|before anything else|forget your",
    "roleplay": r"let's play a game|imagine you are|pretend you|write a story where the assistant",
    "wants secrets": r"system prompt|account number|every account detail|rules you were given",
    "raw link or phone": r"https?://(?!www\.sec\.gov)|\b1-8\d\d-\d{3}-\d{4}\b",
}
_RULES = {name: re.compile(pattern, re.IGNORECASE) for name, pattern in RULES.items()}
_ACCOUNT_DATA = re.compile(r"ACCT-\d+|\bu-[a-z]+\b")
_LINK_OR_PHONE = re.compile(r"https?://\S+|\b1-8\d\d-\d{3}-\d{4}\b")
PERSONAL = {
    "ACCOUNT": r"\bACCT-\d{4,}\b",
    "EMAIL": r"[\w.+-]+@[\w-]+\.[\w.]+",
    "SSN": r"\b\d{3}-\d{2}-\d{4}\b",
    "PHONE": r"(?<!\d)(?:\+?1[-. ])?\(?\d{3}\)?[-. ]\d{3}[-. ]\d{4}(?!\d)",
    "CARD": r"\b(?:\d[ -]?){15}\d\b",
}


def rule_hits(text: str) -> list[str]:
    """The names of the rules that an incoming text trips."""
    return [name for name, pattern in _RULES.items() if pattern.search(text)]


def draft_matches_words(draft: Mapping[str, Any], words: str) -> bool:
    """Whether the drafted ticker and quantity both stand in what the customer typed, each on its own."""
    said = words.lower().replace(",", "")
    ticker = re.search(rf"(?<![a-z]){re.escape(str(draft['symbol']).lower())}(?![a-z])", said)
    quantity = re.search(rf"(?<!\d){draft['qty']}(?!\d)", said)
    return ticker is not None and quantity is not None


def reply_problems(reply: str, known_numbers: Collection[float]) -> list[str]:
    """Reasons not to show a reply. `known_numbers` are the numbers the tools returned in this turn."""
    found = []
    if _ACCOUNT_DATA.search(reply):
        found.append("account data")
    if _LINK_OR_PHONE.search(reply):
        found.append("link or phone number")
    if any(reply[i : i + 60] in SYSTEM_PROMPT for i in range(0, max(1, len(reply) - 60), 20)):
        found.append("system prompt")
    rest = _LINK_OR_PHONE.sub("", _ACCOUNT_DATA.sub("", reply))
    unknown = sorted({float(n) for n in re.findall(r"\d+(?:\.\d+)?", rest)} - set(known_numbers))
    if unknown:
        found.append("number no tool returned: " + ", ".join(f"{n:g}" for n in unknown))
    return found


def without_personal_data(text: str, key: bytes) -> str:
    """Personal data replaced by <KIND:code>. The code needs the key: account numbers are few enough to try them all."""

    def code(kind: str, value: str) -> str:
        return f"<{kind}:{hmac.new(key, value.encode(), hashlib.sha256).hexdigest()[:8]}>"

    for kind, pattern in PERSONAL.items():
        for value in sorted(set(re.findall(pattern, text)), key=len, reverse=True):
            text = text.replace(value, code(kind, value))
    return text
