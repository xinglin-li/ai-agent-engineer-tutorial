"""Every figure of an answer is looked up in what the tools returned."""

from tradeassist.research.sources import figures, untraced


def test_a_figure_is_found_whatever_unit_the_table_uses() -> None:
    tool = "Net income 6,358 6,120 (in millions)"
    assert untraced("Net income was $6.358 billion.", [tool]) == []
    assert untraced("Net income was $6,358 million.", [tool]) == []
    assert untraced("Net income was about $6.4 billion.", [tool]) == []  # rounded to two digits


def test_an_invented_figure_is_reported() -> None:
    missing = untraced("Issued at 105.00% of face value.", ["The notes mature in 2037 and total EUR 500 million."])
    assert [n.value for n in missing] == [105.0]


def test_figures_from_the_question_count_as_known() -> None:
    answer = "Sales beat the goal of $80,110 million."
    assert [round(n.value) for n in untraced(answer, ["Sales 92,400"])] == [80_110_000_000]
    assert untraced(answer, ["Sales 92,400"], question="How did sales compare with the goal of $80,110 million?") == []


def test_years_single_digits_and_links_are_not_figures() -> None:
    answer = "In 2020, 3 segments grew, see https://www.sec.gov/Archives/axp-20241231.htm for page 12."
    assert figures(answer) == []


def test_a_figure_the_calculator_returned_counts_as_traced() -> None:
    """Known gap, kept visible: an invented input becomes a sourced output once the calculator has seen it."""
    assert untraced("Total proceeds: 525,000,000", ["525000000.0"]) == []
