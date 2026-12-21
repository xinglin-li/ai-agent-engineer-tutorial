"""Did a parser keep a table's rows whole?"""

from decimal import Decimal

from tradeassist.rag.tables import (
    Row,
    drop_page_number,
    evidence_rows,
    flatten_html_tables,
    numbers,
    page_score,
    row_kept,
)

# FinanceBench's evidence text has one table cell per line (3M's 2018 cash-flow statement, shortened).
EVIDENCE = (
    "Consolidated Statement of Cash Flow s\n(Millions)\n \n2018\n \n2017\n \n2016\n \n"
    "Net income including noncontrolling interest\n \n$\n5,363 \n$\n4,869 \n$\n5,058 \n"
    "Adjustments to reconcile net income including noncontrolling interest to net cash\n"
    "provided by operating activities\n \n \n"
    "Purchases of property, plant and equipment (PP&E)\n \n(1,577)\n \n(1,373)\n \n(1,420)\n"
)


def test_numbers_read_money_negatives_and_percents() -> None:
    assert numbers("$ 5,363 (1,577) 12.5% -3 and 2018") == [
        Decimal("5363"),
        Decimal("-1577"),
        Decimal("12.5"),
        Decimal("-3"),
        Decimal("2018"),
    ]
    assert numbers("(Millions) PP&E — $") == []
    assert numbers("1,577.00") == [Decimal("1577")]


def test_a_dash_before_a_space_is_a_separator_not_a_minus() -> None:
    # Docling joins two header levels with " - "; the year must stay positive
    assert numbers("| For the Years Ended December 31, - 2019 |") == [Decimal(31), Decimal(2019)]
    assert numbers("-$7 and -$ 7 and - 7") == [Decimal(-7), Decimal(-7), Decimal(7)]
    assert numbers("F-5") == [Decimal(5)]


def test_a_bare_page_number_on_the_first_or_last_line_is_dropped() -> None:
    page = "60\nTotal net revenues\n6,489\n7,500\nThe accompanying notes are an integral part.\nF-5\n"
    assert (
        drop_page_number(page) == "\nTotal net revenues\n6,489\n7,500\nThe accompanying notes are an integral part.\n"
    )
    # without dropping it, the last page number would join the last row as one more value
    assert evidence_rows("Diluted\n771\n766\n58") == [Row("diluted", (Decimal(771), Decimal(766)))]
    assert drop_page_number("Net sales\n34,229") == "Net sales\n34,229"  # four digits: a value, not a page


def test_with_the_page_index_a_page_number_under_a_running_header_is_dropped_too() -> None:
    page = "Table of Contents\n62\nADOBE SYSTEMS INCORPORATED\nTotal\n504,299\n507\n"
    assert drop_page_number(page, page=61).splitlines()[:3] == ["Table of Contents", "", "ADOBE SYSTEMS INCORPORATED"]
    assert drop_page_number(page, page=61).splitlines()[-1] == "507"  # far from page 62: a value
    assert drop_page_number(page).splitlines()[1] == "62"  # without the index only the first and last lines count
    assert evidence_rows("Total\n771\n766\nSee notes.\nF-5", page=68) == [Row("total", (Decimal(771), Decimal(766)))]


def test_evidence_rows_rebuild_label_and_values() -> None:
    rows = evidence_rows(EVIDENCE)
    assert rows == [
        Row("millions", (Decimal(2018), Decimal(2017), Decimal(2016))),
        Row("netincomeincludingnoncontrollinginterest", (Decimal(5363), Decimal(4869), Decimal(5058))),
        Row("purchasesofpropertyplantandequipmentppe", (Decimal(-1577), Decimal(-1373), Decimal(-1420))),
    ]


def test_values_on_the_label_line_count_when_there_are_two_or_more() -> None:
    assert evidence_rows("Net sales $ 34,229 $ 35,355\nOther 7") == [Row("netsales", (Decimal(34229), Decimal(35355)))]
    # one number inside a label is part of the label, not a value
    assert evidence_rows("Accounts receivable net of allowances of $95 and $103\n5,020\n4,911") == [
        Row("accountsreceivablenetofallowancesofand", (Decimal(5020), Decimal(4911)))
    ]


def test_a_row_is_kept_only_with_label_and_values_on_one_line_in_order() -> None:
    row = Row("netincomeincludingnoncontrollinginterest", (Decimal(5363), Decimal(4869), Decimal(5058)))
    assert row_kept(row, "Net income including noncontrolling interest $ 5,363 $ 4,869 $ 5,058")
    assert row_kept(row, "| Net income including noncontrolling interest | $ | 5,363 | 4,869 | 5,058 |")
    assert row_kept(row, "Netincome includingnoncontrolling interest 5,363 4,869 5,058")  # lost spaces still match
    assert not row_kept(row, "Net income including noncontrolling interest\n5,363\n4,869\n5,058")  # split
    assert not row_kept(row, "Net income including noncontrolling interest 4,869 5,363 5,058")  # wrong order
    assert not row_kept(row, "Net income 5,363 4,869 5,058")  # label lost


def test_html_tables_become_one_line_per_row() -> None:
    html = (
        "Intro\n<table><tr><th>(Millions)</th><th>2018</th></tr>\n<tr><td>Net income</td><td>$5,363</td></tr></table>"
    )
    assert flatten_html_tables(html) == "Intro\n\n| (Millions) | 2018 |\n\n| Net income | $5,363 |"
    row = Row("netincome", (Decimal(5363),))
    assert not row_kept(row, html.replace("</td><td>", "</td>\n<td>"))
    assert row_kept(row, flatten_html_tables(html.replace("</td><td>", "</td>\n<td>")))


def test_page_score_counts_rows_and_values() -> None:
    page = (
        "(Millions) 2018 2017 2016\n"
        "Net income including noncontrolling interest $ 5,363 $ 4,869 $ 5,058\n"
        "Purchases of property, plant and equipment (PP&E)\n(1,577) (1,373) (1,420)\n"
    )
    score = page_score(EVIDENCE, page)
    assert score == {"rows": 3, "rows_kept": 2, "values": 9, "values_kept": 9}
    assert page_score("no table here", page) == {"rows": 0, "rows_kept": 0, "values": 0, "values_kept": 0}
