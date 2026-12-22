"""Graders: numbers with units, key-number match against a reference, rubric scoring and judge agreement."""

import math
from typing import Any

import pytest
from langchain_core.messages import AIMessage

from tradeassist.models import ScriptedChatModel
from tradeassist.research.grade import (
    ChatRubricJudge,
    Number,
    extract_numbers,
    judge_agreement,
    key_numbers,
    numeric_match,
    score_rubric,
)


def test_extract_numbers_with_units_scales_and_signs() -> None:
    assert extract_numbers("18.2% vs 26.3%, Delta: -810bps") == [
        Number(18.2, "%"),
        Number(26.3, "%"),
        Number(-810.0, "bps"),
    ]
    assert extract_numbers("pre-tax income of $1,233.5 million") == [Number(1.2335e9, "usd")]
    assert extract_numbers("a loss of ($9,517,854) and (4)% growth") == [Number(-9517854.0, "usd"), Number(-4.0, "%")]
    assert extract_numbers("up 15.77 percentage points, 1.70 times cover") == [Number(15.77, "pp"), Number(1.7, "x")]
    assert extract_numbers("In the 10-K for fiscal 2023 (ended 5/28/2023), Q4 and FY24") == []


def test_dates_pages_and_section_numbers_are_not_amounts() -> None:
    text = "**$19,621 million** (Page 36), Note 8, Section 16(a), a 401(k) plan, January 31, 2019 and 30 April 2019"
    assert extract_numbers(text) == [Number(1.9621e10, "usd")]
    # the same words next to an amount change nothing
    assert extract_numbers("in May 5% and in March $12 million, page 3.5x") == [
        Number(5.0, "%"),
        Number(1.2e7, "usd"),
        Number(3.5, "x"),
    ]
    assert numeric_match("**$191,655** in the 10-K for the year ended **January 31, 2020**", "It was $191,655.") == 1.0


def test_digits_inside_web_addresses_are_not_amounts() -> None:
    # The date in the file name read as 20,241,231 and passed for $20,105,753, 0.7% away.
    answer = "Total severance: $20,400,000.\nhttps://www.sec.gov/Archives/edgar/data/4962/000000496225000016/axp-20241231.htm"
    assert numeric_match("**$20,105,753**", answer) == 0.0
    assert [
        n.value for n in extract_numbers("Net sales $5,161 million (https://www.sec.gov/a/pep-20220319.htm), up 9%")
    ] == [5.161e9, 9.0]


def test_key_numbers_prefer_bold() -> None:
    reference = "Income was $772.9 million.\n### Delta: **-810bps**\nRates: **18.2%** in FY 2023"
    assert key_numbers(reference) == [Number(-810.0, "bps"), Number(18.2, "%")]
    assert key_numbers("No bold here: 42.5%") == [Number(42.5, "%")]


def test_numeric_match_tolerates_rounding_scale_and_unit_changes() -> None:
    reference = "**18.2%** and **26.3%**; Delta: **-810bps**; pre-tax **$1,233.5 million**"
    assert numeric_match(reference, "18.2% vs 26.3%, a decline of 8.1 percentage points; $1.23 billion") == 1.0
    assert numeric_match(reference, "18.18% vs 26.30%, down 810 bps, pre-tax income 1,233.5 (in millions)") == 1.0
    assert numeric_match(reference, "18.2% vs 25.0%; Delta: -720bps; $1.0 billion") == pytest.approx(0.25)
    assert math.isnan(numeric_match("No numbers at all.", "anything"))


def test_rubric_scoring_and_an_llm_judge() -> None:
    rubric = [
        {"criterion": "States revenue of $4.8B", "severity": 2.0, "must_pass": True},
        {"criterion": "Mentions AI risk", "severity": 1.0, "must_pass": False},
    ]
    score = score_rubric([True, False], rubric)
    assert (score.points, score.max_points, score.must_pass_ok) == (2.0, 3.0, True)
    assert score_rubric([False, True], rubric).must_pass_ok is False
    judge = ChatRubricJudge(
        ScriptedChatModel(responses=[AIMessage("PASS - revenue is stated."), AIMessage("FAIL: no risk discussed.")])
    )
    judged = judge.score("What about CRWD?", "Revenue was $4.8B.", rubric)
    assert judged.verdicts == [True, False] and judged.points == 2.0


def test_judge_agreement() -> None:
    expert = [True, False] * 20
    same = judge_agreement(expert, expert, seed=0)
    assert same["accuracy"] == 1.0 and same["kappa"] == 1.0
    constant = judge_agreement([True] * 40, expert, seed=0)
    assert constant["accuracy"] == 0.5 and constant["kappa"] == 0.0
    noisy = judge_agreement(expert[:30] + [not e for e in expert[30:]], expert, seed=0)
    assert noisy["accuracy"] == 0.75 and noisy["kappa_ci"][0] < noisy["kappa"] < noisy["kappa_ci"][1]


def test_short_numbers_do_not_match_by_accident() -> None:
    # list numbering and short mantissas: found as false matches between unrelated real answers
    assert key_numbers("**1. Revenue:** **$4.2 billion**, **2. Margin:** **31.5%**") == [
        Number(4.2e9, "usd"),
        Number(31.5, "%"),
    ]
    assert key_numbers("**3**") == [Number(3.0, "")]  # kept when it is the only key number
    assert numeric_match("**$2 billion**", "We list 2 reasons.") == 0.0
    assert numeric_match("**2** stores", "a 200% increase") == 0.0  # a whole number is not a fraction of 100%
    assert numeric_match("**2.0**", "200%") == 1.0  # 2.0 and 200% are the same quantity
    assert numeric_match("**50** stores", "revenue of $50,232") == 0.0
    assert numeric_match("**58.69%**", "a ratio of 0.5869") == 1.0
    assert numeric_match("**$1,233.5 million**", "1,233.5 (in millions)") == 1.0


def test_correctness_judge_reads_the_evidence() -> None:
    from tradeassist.research.grade import ChatCorrectnessJudge

    model = ScriptedChatModel(
        responses=[AIMessage("CORRECT. The 4.6% matches the filing."), AIMessage("Incorrect: wrong year.")]
    )
    judge = ChatCorrectnessJudge(model)
    assert judge.judge("How big is X?", ["[1] X was 4.6% of interest expense."], "4.6%") is True
    assert judge.judge("How big is X?", ["[1] X was 4.6%."], "5.1%") is False


def test_explicit_opposite_signs_do_not_match() -> None:
    # review finding: magnitudes alone let a wrong-direction answer score
    assert numeric_match("Delta: **-5.00%**", "rose by +5.00%") == 0.0
    assert numeric_match("Delta: **+5.00%**", "changed by -5.00%") == 0.0
    assert numeric_match("Delta: **-5.00%**", "fell 5.00%") == 1.0  # direction in words: left to the judge
    assert numeric_match("**-810bps**", "Delta: -810bps") == 1.0


def test_a_runaway_answer_is_cut_before_it_reaches_the_judge() -> None:
    """A student once repeated itself for 59,000 characters, which overflowed the judge's context and stopped grading."""
    from tradeassist.research.grade import MAX_ANSWER_CHARS, ChatCorrectnessJudge, ChatRubricJudge

    seen: list[str] = []

    class Spy(ScriptedChatModel):
        def _generate(self, messages: Any, stop: Any = None, run_manager: Any = None, **kwargs: Any) -> Any:
            seen.append(str(messages[0].content))
            return super()._generate(messages, stop, run_manager, **kwargs)

    answer = "Revenue was $5.9B. " * 3_000
    model = Spy(responses=[AIMessage("FAIL: it repeats itself"), AIMessage("INCORRECT: it repeats itself")])
    ChatRubricJudge(model).score("q", answer, [{"criterion": "c", "severity": 1, "must_pass": True}])
    ok, reply = ChatCorrectnessJudge(model).read("q", ["[1] p"], answer)
    assert not ok and reply.startswith("INCORRECT")
    assert all(len(s) < MAX_ANSWER_CHARS + 1_500 and "cut here" in s for s in seen) and len(seen) == 2


def test_judge_variants_are_chosen_on_one_half_and_reported_on_the_other() -> None:
    from tradeassist.research.grade import choose_judge

    expert = [i % 2 == 0 for i in range(80)]
    groups = [f"filing-{i // 4}" for i in range(80)]
    good = [not e if i % 10 == 0 else e for i, e in enumerate(expert)]
    result = choose_judge({"always yes": [True] * 80, "good": good}, expert, groups, seed=1)
    assert result["chosen"] == "good"
    dev, test = set(result["dev_groups"]), set(result["test_groups"])
    assert not dev & test and dev | test == set(groups) and len(dev) == len(test)
    assert result["dev"]["good"]["kappa"] > result["dev"]["always yes"]["kappa"]
    assert result["test"]["n"] == sum(g in test for g in groups) and result["test"]["kappa"] > 0.5


def test_an_empty_answer_fails_without_a_judge_call() -> None:
    from tradeassist.research.grade import REFERENCE_PROMPT, ChatCorrectnessJudge

    model = ScriptedChatModel(responses=[AIMessage("CORRECT. Same result.")])
    judge = ChatCorrectnessJudge(model, REFERENCE_PROMPT)
    assert judge.read("Q", ["Reference: 4.6%"], "  \n") == (False, "no answer")
    assert (
        judge.judge("Q", ["Reference: 4.6%"], "4.6%") is True
    )  # the scripted reply was still there: no call was spent
