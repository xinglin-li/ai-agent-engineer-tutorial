"""Grading research answers: key numbers against a reference, rubric criteria with a judge, judge agreement.

Numbers. A reference answer bolds its key results ("Delta: **-810bps**"); those are the numbers an answer
must contain (all numbers when nothing numeric is bolded). A number matches within a relative tolerance
(1% by default, enough for rounding to two decimals) after units are made comparable: % and percentage
points share a scale, basis points are divided by 100, million/billion/thousand scale amounts, and an
amount written without a scale word may stand for thousands, millions or billions (filings print tables
"in millions"). Signs are compared by magnitude, because "a decline of 810 bps" carries its sign in words, unless both
sides write a sign: "-5.00%" never matches "+5.00%".

Rubrics. Each criterion carries a severity and may be must-pass; a judge model returns PASS or FAIL per
criterion. The judge must never be the model that produced the training data (the teacher).

Agreement. Before a judge grades anything that matters, its verdicts are compared with expert labels:
accuracy and Cohen's kappa, with bootstrap 95% intervals.
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

import numpy as np
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage

NUMBER = re.compile(
    r"""(?<![\w./])
    (?P<open>\()?\s*
    (?P<sign>[-\u2212\u2013+])?\s*
    (?P<cur>\$)?\s*
    (?P<sign2>[-\u2212])?
    (?P<num>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)
    (?P<close>\))?
    \s*(?P<unit>%|percentage\s+points?|percent\b|pp\b|bps\b|basis\s+points?|bp\b
        |million\b|billion\b|thousand\b|mn\b|mm\b|bn\b|m\b|b\b|k\b|x\b|times\b)?""",
    re.VERBOSE | re.IGNORECASE,
)
SCALES = {
    "thousand": 1e3,
    "k": 1e3,
    "million": 1e6,
    "mn": 1e6,
    "mm": 1e6,
    "m": 1e6,
    "billion": 1e9,
    "bn": 1e9,
    "b": 1e9,
}
BOLD = re.compile(r"\*\*([^*]+)\*\*")
MONTH = r"(?:jan|feb|mar|apr|may|june?|july?|aug|sept?|oct|nov|dec)[a-z]*\.?"
# A plain number after one of these words, or a day beside a month, is a label and not an amount.
LABEL_BEFORE = re.compile(
    rf"(?:\b(?:page|section|note|item|topic|rule|exhibit|part|step)s?|{MONTH})\s*$", re.IGNORECASE
)
LABEL_AFTER = re.compile(rf"\s*(?:\([a-z]\)|{MONTH}(?![a-z]))", re.IGNORECASE)
WEB_ADDRESS = re.compile(r"https?://\S+", re.IGNORECASE)  # axp-20241231.htm is not $20,241,231
PCT_UNITS = {"%", "pp", "bps"}


@dataclass(frozen=True)
class Number:
    value: float
    unit: str  # "%", "pp", "bps", "usd", "x" or "" (a plain amount)
    scaled: bool = field(default=False, compare=False)  # a scale word (million, billion...) was applied
    digits: int = field(default=0, compare=False)  # significant digits as written: "1,233.5" has 5, "2" has 1
    decimal: bool = field(default=False, compare=False)  # written with a decimal point
    signed: int = field(default=0, compare=False)  # -1 or +1 when a sign (or accounting brackets) is written, else 0


def _unit(raw: str) -> tuple[str, float]:
    word = re.sub(r"\s+", " ", raw.lower())
    if word in ("%", "percent"):
        return "%", 1.0
    if word.startswith("percentage") or word == "pp":
        return "pp", 1.0
    if word in ("bps", "bp") or word.startswith("basis"):
        return "bps", 1.0
    if word in ("x", "times"):
        return "x", 1.0
    return "", SCALES.get(word, 1.0)


def extract_numbers(text: str) -> list[Number]:
    out = []
    text = WEB_ADDRESS.sub(" ", text)
    for m in NUMBER.finditer(text):
        end = m.end("num")
        if text[end : end + 1] == "/" or re.match(r"-[A-Za-z]", text[end : end + 2]):
            continue  # a date (5/28/2023) or a form name (10-K)
        raw = m.group("num")
        value = float(raw.replace(",", ""))
        unit, scale = _unit(m.group("unit") or "")
        is_year = not m.group("cur") and not unit and scale == 1.0 and "." not in raw and "," not in raw
        if is_year and 1900 <= value <= 2100:
            continue
        if is_year and (LABEL_BEFORE.search(text[: m.start("num")][-12:]) or LABEL_AFTER.match(text[end:])):
            continue  # January 31, page 36, Section 16(a), 401(k)
        # "($9,517,854)" and "(4)%" are accounting negatives; a lone bracket is just punctuation
        minus = m.group("sign") in ("-", "\u2212", "\u2013") or bool(m.group("sign2"))
        negative = minus or bool(m.group("open") and m.group("close"))
        signed = -1 if negative else (1 if m.group("sign") == "+" else 0)
        if m.group("cur") and unit == "":
            unit = "usd"
        value *= scale
        digits = len(raw.replace(",", "").replace(".", "").lstrip("0").rstrip("0" if "." not in raw else "")) or 1
        out.append(Number(-value if negative else value, unit, scale != 1.0, digits, "." in raw, signed))
    return out


def key_numbers(reference: str) -> list[Number]:
    bold = [n for segment in BOLD.findall(reference) for n in extract_numbers(segment)]
    found = bold or extract_numbers(reference)
    # Unitless whole numbers below 10 are mostly list numbering ("**1. Revenue**"); keep them only when alone.
    meaningful = [n for n in found if not (n.unit == "" and not n.scaled and not n.decimal and abs(n.value) < 10)]
    found = meaningful or found
    unique: list[Number] = []
    for n in found:
        if n not in unique:
            unique.append(n)
    return unique


def _close(x: float, y: float, tol: float) -> bool:
    if x == 0:
        return abs(y) < 1e-9
    return abs(x - y) / abs(x) <= tol


def _pct(n: Number) -> float:
    return n.value / 100 if n.unit == "bps" else n.value


def _matches(key: Number, got: Number, tol: float) -> bool:
    if key.signed and got.signed and key.signed != got.signed:
        return False  # both wrote a sign, and they differ
    key_pct, got_pct = key.unit in PCT_UNITS, got.unit in PCT_UNITS
    if key_pct and got_pct:
        return _close(abs(_pct(key)), abs(_pct(got)), tol)
    if key_pct != got_pct:  # 58.69% written as 0.5869: only a decimal fraction with two or more digits
        pct, plain = (key, got) if key_pct else (got, key)
        fraction = (
            plain.unit == "" and not plain.scaled and plain.decimal and plain.digits >= 2 and abs(plain.value) < 10
        )
        return fraction and _close(abs(_pct(pct)) / 100, abs(plain.value), tol)
    a, b = abs(key.value), abs(got.value)
    if _close(a, b, tol):
        return True
    # "1,233.5 (in millions)" for $1,233.5 million: only when the unscaled side has 3+ significant digits,
    # because short numbers ("2", "50") collide with unrelated scaled amounts.
    if not got.scaled and got.digits >= 3 and any(_close(a, b * s, tol) for s in (1e3, 1e6, 1e9)):
        return True
    return not key.scaled and key.digits >= 3 and any(_close(a * s, b, tol) for s in (1e3, 1e6, 1e9))


def numeric_match(reference: str, answer: str, rel_tol: float = 0.01) -> float:
    """Share of the reference's key numbers that appear in the answer; NaN when the reference has none."""
    keys = key_numbers(reference)
    if not keys:
        return math.nan
    got = extract_numbers(answer)
    return sum(any(_matches(k, g, rel_tol) for g in got) for k in keys) / len(keys)


@dataclass(frozen=True)
class RubricScore:
    points: float
    max_points: float
    must_pass_ok: bool
    verdicts: list[bool]

    @property
    def share(self) -> float:
        return self.points / self.max_points if self.max_points else math.nan


def score_rubric(verdicts: Sequence[bool], rubric: Sequence[dict[str, Any]]) -> RubricScore:
    points = sum(float(c["severity"]) for c, ok in zip(rubric, verdicts, strict=True) if ok)
    total = sum(float(c["severity"]) for c in rubric)
    must = all(ok for c, ok in zip(rubric, verdicts, strict=True) if c.get("must_pass"))
    return RubricScore(points, total, must, list(verdicts))


class RubricJudge(Protocol):
    def score(self, question: str, answer: str, rubric: Sequence[dict[str, Any]]) -> RubricScore: ...


JUDGE_PROMPT = """You grade one criterion of an answer to a financial research question.
Question: {question}

Answer:
{answer}

Criterion: {criterion}

Does the answer satisfy the criterion? Reply PASS or FAIL first, then one sentence of reason."""
VERDICT = re.compile(r"^\W*(PASS|FAIL)\b", re.IGNORECASE)
MAX_ANSWER_CHARS = 12_000  # the longest answer of the 30B teacher was 11,406 characters


def shown_to_judge(answer: str) -> str:
    """A model stuck in a loop can write an answer longer than the judge's context; the judge reads the start."""
    if len(answer) <= MAX_ANSWER_CHARS:
        return answer
    return f"{answer[:MAX_ANSWER_CHARS]}\n[answer cut here: it goes on for {len(answer) - MAX_ANSWER_CHARS:,} more characters]"


class ChatRubricJudge:
    """One judge call per criterion; an unparseable reply counts as FAIL."""

    def __init__(self, model: BaseChatModel) -> None:
        self.model = model

    def score(self, question: str, answer: str, rubric: Sequence[dict[str, Any]]) -> RubricScore:
        verdicts = []
        answer = shown_to_judge(answer)
        for c in rubric:
            prompt = JUDGE_PROMPT.format(question=question, answer=answer, criterion=c["criterion"])
            reply = str(self.model.invoke([HumanMessage(prompt)]).content)
            match = VERDICT.match(reply)
            verdicts.append(bool(match and match.group(1).upper() == "PASS"))
        return score_rubric(verdicts, rubric)


CORRECTNESS_PROMPT = """You check an answer to a financial research question against passages from the company's filing.
Question: {question}

Filing passages:
{evidence}

Answer:
{answer}

Is the answer's main conclusion correct according to the filing? Small rounding differences are fine; a wrong
number, period or direction is not. Reply CORRECT or INCORRECT first, then one sentence of reason."""
EXCERPTS_PROMPT = """You check an answer to a financial research question against passages from the company's filing.
The passages are excerpts: they were picked by a search and may miss part of what the answer uses.
Question: {question}

Filing passages:
{evidence}

Answer:
{answer}

Is the answer's main conclusion correct? Compare every number, period and direction that the passages cover; small
rounding differences are fine. A statement the passages do not cover is not an error by itself: judge it by whether it
fits the passages and the question. Reply CORRECT or INCORRECT first, then one sentence of reason."""
REFERENCE_PROMPT = """You check an answer to a financial research question against a reference answer.
Question: {question}

Reference answer:
{evidence}

Answer to check:
{answer}

Does the answer to check reach the same final result as the reference answer? Compare what the question asks for: the
final numbers, the direction (up or down, beat or miss) and the period. Small rounding differences are fine. Inputs,
page numbers and background that only one side mentions do not matter. You grade the answer to check, never the
reference. Reply CORRECT or INCORRECT first, then one sentence of reason."""
CORRECTNESS = re.compile(r"^\W*(CORRECT|INCORRECT)\b", re.IGNORECASE)


class ChatCorrectnessJudge:
    """Grades an answer from filing passages, or with REFERENCE_PROMPT from a reference answer; calibrate it on expert
    labels first."""

    def __init__(self, model: BaseChatModel, prompt: str = CORRECTNESS_PROMPT) -> None:
        self.model, self.prompt = model, prompt

    def read(self, question: str, evidence: Sequence[str], answer: str) -> tuple[bool, str]:
        """The verdict and the judge's own words; an unparseable reply counts as INCORRECT.

        An empty answer fails here, without a call: shown a reference and "(no answer)", a 31B judge called 69 of 102
        empty answers correct."""
        if not answer.strip():
            return False, "no answer"
        text = self.prompt.format(question=question, evidence="\n\n".join(evidence), answer=shown_to_judge(answer))
        reply = str(self.model.invoke([HumanMessage(text)]).content)
        match = CORRECTNESS.match(reply)
        return bool(match and match.group(1).upper() == "CORRECT"), reply

    def judge(self, question: str, evidence: Sequence[str], answer: str) -> bool:
        return self.read(question, evidence, answer)[0]


def _kappa(pred: np.ndarray, expert: np.ndarray) -> float:
    po = float(np.mean(pred == expert))
    pe = float(np.mean(pred) * np.mean(expert) + np.mean(~pred) * np.mean(~expert))
    return math.nan if pe >= 1 else (po - pe) / (1 - pe)


def judge_agreement(pred: Sequence[bool], expert: Sequence[bool], n_boot: int = 2000, seed: int = 0) -> dict[str, Any]:
    p, e = np.asarray(pred, dtype=bool), np.asarray(expert, dtype=bool)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(p), size=(n_boot, len(p)))
    accs = np.mean(p[idx] == e[idx], axis=1)
    kappas = np.array([_kappa(p[i], e[i]) for i in idx])
    return {
        "n": len(p),
        "accuracy": float(np.mean(p == e)),
        "accuracy_ci": (float(np.quantile(accs, 0.025)), float(np.quantile(accs, 0.975))),
        "kappa": _kappa(p, e),
        "kappa_ci": (float(np.nanquantile(kappas, 0.025)), float(np.nanquantile(kappas, 0.975))),
        "judge_pass_rate": float(np.mean(p)),
        "expert_pass_rate": float(np.mean(e)),
    }


def choose_judge(
    verdicts: Mapping[str, Sequence[bool]], expert: Sequence[bool], groups: Sequence[str], seed: int = 0
) -> dict[str, Any]:
    """Pick the judge setup with the highest kappa on half of the groups and report it on the other half.

    A group is a filing: answers about one filing stay on one side, so the reported agreement is on filings that had no
    part in the choice."""
    names = sorted(set(groups))
    order = np.random.default_rng(seed).permutation(len(names))
    dev = {names[i] for i in order[: len(names) // 2]}
    on_dev = np.array([g in dev for g in groups])
    e = np.asarray(expert, dtype=bool)
    scores = {k: judge_agreement(list(np.asarray(v, dtype=bool)[on_dev]), list(e[on_dev])) for k, v in verdicts.items()}
    chosen = max(scores, key=lambda k: float(np.nan_to_num(scores[k]["kappa"], nan=-1.0)))
    test = judge_agreement(list(np.asarray(verdicts[chosen], dtype=bool)[~on_dev]), list(e[~on_dev]))
    return {
        "chosen": chosen,
        "dev": scores,
        "test": test,
        "dev_groups": sorted(dev),
        "test_groups": sorted(set(names) - dev),
    }
