"""Questions about one to eight companies, and questions whose second step needs the first: truth from XBRL, graded per part."""

from datetime import date

import pytest

from tradeassist.research.store import CorpusStore
from tradeassist.research.wide_questions import (
    PartsTask,
    figures_only,
    generate_steps,
    generate_wide,
    grade_parts,
    margins,
    measures,
    with_truth,
)
from tradeassist.research.xbrl_questions import OTHER_TOTALS

AS_OF = date(2025, 6, 30)
TAG = "RevenueFromContractWithCustomerExcludingAssessedTax"


def _year(year: int, value: float) -> dict[str, object]:
    filed = f"{year + 1}-02-01"
    return {
        "start": f"{year}-01-01",
        "end": f"{year}-12-31",
        "val": value,
        "accn": f"a-{year}",
        "fy": year,
        "fp": "FY",
        "form": "10-K",
        "filed": filed,
    }


def _balance(year: int, value: float) -> dict[str, object]:
    row = _year(year, value)
    del row["start"]
    return row


def _store(more: dict[str, dict[str, list[dict[str, object]]]] | None = None) -> CorpusStore:
    """Six companies, 2021 to 2024: revenue grows 10%, then 30%, then 5% plus the company's number in percent. `more` are
    figures a company files under further names."""
    store = CorpusStore()
    for i, ticker in enumerate(["AAA", "BBB", "CCC", "DDD", "EEE", "FFF"], 1):
        revenue = [100e6, 110e6, 143e6, 143e6 * (1.05 + i / 100)]
        facts = {
            TAG: [_year(2021 + k, v) for k, v in enumerate(revenue)],
            "NetIncomeLoss": [_year(2024, revenue[-1] * i / 50)],
            "AssetsCurrent": [_balance(2022 + k, 50e6 * (1 + k + i / 10)) for k in range(3)],
            "LiabilitiesCurrent": [_balance(2022 + k, 50e6) for k in range(3)],
            **(more or {}).get(ticker, {}),
        }
        units = {tag: {"label": tag, "units": {"USD": rows}} for tag, rows in facts.items()}
        store.add_facts(str(i), ticker, {"facts": {"us-gaap": units}})
    return store


TICKERS = ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF"]


def _known() -> dict[str, dict[str, float]]:
    store = _store()
    return {t: measures(store, t, AS_OF) for t in TICKERS}


def _margins() -> PartsTask:
    tasks = generate_wide(_known(), AS_OF, width=3, n=12, seed=1)
    return next(t for t in tasks if "net profit margin" in t.task.question)


def test_a_wide_question_names_its_companies_and_carries_one_figure_for_each() -> None:
    item = _margins()
    assert item.task.qtype == "wide-3" and len(item.task.tickers) == 3 and item.task.as_of == AS_OF
    assert set(item.truth) == set(item.task.tickers)
    assert all(ticker in item.task.question for ticker in item.task.tickers)
    number = {t: i for i, t in enumerate(TICKERS, 1)}
    assert item.truth == {t: f"{number[t] * 2:.2f}%" for t in item.task.tickers}  # net income is i/50 of revenue
    assert item.best == max(item.task.tickers, key=lambda t: number[t])


def test_the_measures_take_turns_and_no_question_comes_twice() -> None:
    tasks = generate_wide(_known(), AS_OF, width=2, n=9, seed=0)
    names = ["revenue growth", "net profit margin", "current ratio"]
    assert [sum(n in t.task.question for t in tasks) for n in names] == [3, 3, 3]
    assert len({t.task.task_id for t in tasks}) == len(tasks) == 9


def test_one_company_is_asked_without_a_ranking() -> None:
    item = generate_wide(_known(), AS_OF, width=1, n=1, seed=0)[0]
    assert item.best is None and "Highest" not in item.task.question


def test_every_company_is_graded_on_its_own_figure() -> None:
    item = _margins()
    a, b, c = item.task.tickers
    right = f"| {a} | {item.truth[a]} |\n| {b} | {item.truth[b]} |\n| {c} | {item.truth[c]} |\nHighest: {item.best}"
    assert grade_parts(item, right).right == {a: True, b: True, c: True}
    assert grade_parts(item, right).all_right and grade_parts(item, right).best_right
    swapped = f"{a}: {item.truth[b]}, {b}: {item.truth[a]}, {c}: {item.truth[c]}. Highest: {a}"
    graded = grade_parts(item, swapped)
    assert graded.right == {a: False, b: False, c: True} and not graded.all_right
    assert graded.share == pytest.approx(1 / 3)


def test_a_percentage_may_be_written_without_its_sign() -> None:
    # The question says “in percent”, so 6.70 is the same answer as 6.70%. It is not the same as $6.70 or 6.70 million.
    item = generate_wide(_known(), AS_OF, width=1, n=2, seed=0)[1]
    ticker, figure = next(iter(item.truth.items()))
    assert "net profit margin" in item.task.question and figure.endswith("%")
    assert grade_parts(item, figure.rstrip("%")).all_right
    assert grade_parts(item, f"{ticker}: {figure.rstrip('%')}").all_right
    assert not grade_parts(item, f"${figure.rstrip('%')}").all_right
    assert not grade_parts(item, f"{figure.rstrip('%')} million").all_right


def test_a_figure_with_two_readings_is_never_asked_for() -> None:
    # Some companies file two revenue figures for one year. Then two answers are right and only one would be counted.
    more = {
        "AAA": {"Revenues": [_year(2023, 143e6), _year(2024, 170e6)]},  # for 2024 this one is 12% higher
        "BBB": {"Revenues": [_year(2023, 143e6), _year(2024, 143e6 * 1.07)]},  # this one says the same
        "CCC": {"ProfitLoss": [_year(2024, 143e6 * 1.08 * 3 / 50 * 1.2)]},  # profit with the share of minority owners
    }
    store = _store(more)
    assert set(measures(store, "AAA", AS_OF)) == {"ratio"}
    assert measures(store, "BBB", AS_OF) == _known()["BBB"] and len(_known()["BBB"]) == 3
    assert set(measures(store, "CCC", AS_OF)) == {"growth", "ratio"}
    asked = {t for item in generate_steps(store, TICKERS, AS_OF, n=6, seed=0) for t in item.task.tickers}
    assert asked == set(TICKERS) - {"AAA"}  # one of AAA's three growth rates has two readings


def test_a_company_the_answer_leaves_out_is_wrong() -> None:
    item = _margins()
    a, b, c = item.task.tickers
    graded = grade_parts(item, f"{a} had {item.truth[a]} and {b} had {item.truth[b]}.")
    assert graded.right[c] is False and graded.best_right is False
    assert grade_parts(item, "").share == 0.0


def test_the_named_winner_is_read_from_the_last_line() -> None:
    item = _margins()
    listed = ", ".join(f"{t} {v}" for t, v in item.truth.items())
    loser = next(t for t in item.task.tickers if t != item.best)
    assert grade_parts(item, f"{listed}\n**Highest: {item.best}**").best_right
    assert grade_parts(item, f"{listed}\nHighest: {loser}").best_right is False


def test_a_step_question_needs_the_year_before_the_ratio() -> None:
    items = generate_steps(_store(), TICKERS, AS_OF, n=6, seed=0)
    item = next(t for t in items if t.task.tickers == ("BBB",))
    assert item.task.qtype == "steps" and item.best is None
    assert item.truth == {"growth": "30.00%", "ratio": "2.20"}  # fastest in 2023, whose year end shows 50 * 2.2 / 50
    assert "2023" not in item.task.question  # the question must not give the year away
    assert grade_parts(item, "Revenue grew fastest in 2023, by 30.0%; the current ratio was 2.20.").all_right
    assert grade_parts(item, "Growth was 30.0%; the current ratio was 1.20.").right == {"growth": True, "ratio": False}


def test_a_store_with_only_the_needed_figures_gives_the_same_questions() -> None:
    full = _store()
    full.add_facts(
        "1", "AAA", {"facts": {"us-gaap": {"Goodwill": {"label": "g", "units": {"USD": [_balance(2024, 1.0)]}}}}}
    )
    small = figures_only(full)
    assert small.con.execute("SELECT count(*) FROM facts WHERE concept = 'Goodwill'").fetchone() == (0,)
    assert {t: measures(small, t, AS_OF) for t in TICKERS} == {t: measures(full, t, AS_OF) for t in TICKERS}
    steps = [t.truth for t in generate_steps(small, TICKERS, AS_OF, n=6, seed=0)]
    assert steps == [t.truth for t in generate_steps(full, TICKERS, AS_OF, n=6, seed=0)]


@pytest.mark.parametrize("name", OTHER_TOTALS)
def test_the_revenue_is_the_total_and_not_the_part_from_contracts(name: str) -> None:
    """American Express files 37 billion from contracts with customers for 2023. Its total is 61 billion, under a name of its
    own. So does American Water Works, a utility: 4,656 million for 2024, and 4,684 in all."""
    total = [_year(2021 + k, v) for k, v in enumerate([200e6, 220e6, 240e6, 300e6])]
    store = _store({"AAA": {name: total}})
    for facts in (store, figures_only(store)):
        found = measures(facts, "AAA", AS_OF)
        assert found["growth"] == pytest.approx(25.0)
        assert found["margin"] == pytest.approx(143e6 * 1.06 / 50 / 300e6 * 100)
    steps = {t.task.tickers[0]: t.truth for t in generate_steps(store, TICKERS, AS_OF, n=6, seed=1)}
    assert steps["AAA"]["growth"] == "25.00%"
    assert steps["BBB"]["growth"] == "30.00%"


def test_a_total_after_interest_that_a_company_stopped_filing_does_not_count() -> None:
    old = [_year(2021, 200e6), _year(2022, 220e6)]
    assert measures(_store({"AAA": {"RevenuesNetOfInterestExpense": old}}), "AAA", AS_OF) == _known()["AAA"]


def test_the_truth_can_be_worked_out_again_without_drawing_other_questions() -> None:
    """Notebook 23 drew its questions while the revenue of a card company was still taken from its contracts."""
    total = [_year(2021 + k, v) for k, v in enumerate([200e6, 220e6, 240e6, 300e6])]
    store = _store({"AAA": {"RevenuesNetOfInterestExpense": total}})
    before = {t: measures(store, t, AS_OF, total=False) for t in TICKERS}
    assert before == _known()
    drawn = generate_wide(before, AS_OF, width=3, n=12, seed=1)
    now = {t: measures(store, t, AS_OF) for t in TICKERS}
    again = [with_truth(item, now) for item in drawn]
    assert [a.task.question for a in again] == [d.task.question for d in drawn]
    growth = next(a for a in again if "revenue growth" in a.task.question and "AAA" in a.truth)
    assert growth.truth["AAA"] == "25.00%" and growth.best == "AAA"
    assert "AAA **25.00%**" in growth.task.expected
    assert all(a == d for a, d in zip(again, drawn, strict=True) if "AAA" not in a.truth)


def test_a_profit_repeated_in_a_proxy_statement_does_not_replace_the_annual_report() -> None:
    # FedEx, August 2026: the proxy statement for the shareholders' meeting tags a profit of 4,433 million dollars as 4,433 dollars
    profit = _year(2024, 15e6)
    proxy = {**profit, "val": 15.0, "form": "DEF 14A", "accn": "p-2024", "filed": "2025-05-20"}
    alone = measures(_store({"AAA": {"NetIncomeLoss": [profit]}}), "AAA", AS_OF)
    assert measures(_store({"AAA": {"NetIncomeLoss": [profit, proxy]}}), "AAA", AS_OF) == alone
    assert (
        measures(_store({"AAA": {"NetIncomeLoss": [profit, proxy]}}), "AAA", AS_OF, reports_first=False)["margin"]
        < 1e-4
    )
    only = _store(
        {"AAA": {"NetIncomeLoss": [{**proxy, "val": 15e6}]}}
    )  # no report has the figure: the proxy statement will do
    assert measures(only, "AAA", AS_OF) == alone


def test_a_profit_with_and_without_the_other_owners_gives_two_right_margins() -> None:
    # Verizon, 2025: 17,174 million dollars for its own shareholders, 17,608 with the share of the other owners of its subsidiaries
    store = _store({"AAA": {"NetIncomeLoss": [_year(2024, 15e6)], "ProfitLoss": [_year(2024, 18e6)]}})
    revenue = 143e6 * 1.06
    two = margins(store, "AAA", AS_OF)
    assert two == pytest.approx([15e6 / revenue * 100, 18e6 / revenue * 100])
    assert "margin" not in measures(store, "AAA", AS_OF)
    item = _margins()
    ticker = item.task.tickers[0]
    known = {t: {"margin": v} for t, v in zip(item.task.tickers, (9.9, 4.0, 6.0), strict=True)}
    strict, both = with_truth(item, known), with_truth(item, known, {ticker: [9.9, 11.87]})
    answer = "\n".join(f"{t}: {v}%" for t, v in zip(item.task.tickers, (11.87, 4.0, 6.0), strict=True))
    assert not grade_parts(strict, answer).right[ticker]
    assert grade_parts(both, answer).all_right and grade_parts(both, answer.replace("11.87", "9.90")).all_right
    assert not grade_parts(both, answer.replace("11.87", "10.90")).right[ticker]
