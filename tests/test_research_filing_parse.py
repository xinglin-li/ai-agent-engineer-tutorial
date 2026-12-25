"""Filing HTML parser: body sections (not the table of contents), tables as markdown, inline XBRL text."""

from tradeassist.research.filing_parse import parse_filing_html

FILLER = "Revenue grew because of strong demand across regions and products. " * 12
HTML = f"""<html><body>
<div style="display:none"><ix:header><ix:hidden>dei:EntityName Secret</ix:hidden></ix:header></div>
<p>TABLE OF CONTENTS</p>
<table><tr><td>Item 1.</td><td>Business</td><td>3</td></tr>
<tr><td>Item 1A.</td><td>Risk Factors</td><td>9</td></tr>
<tr><td>Item 7.</td><td>Management's Discussion and Analysis</td><td>20</td></tr></table>
<p><b>Item 1. Business</b></p><p>We make widgets. {FILLER}</p>
<table><tr><td><b>Item 1A.</b></td><td><b>Risk Factors</b></td></tr></table>
<p>Competition is intense. {FILLER}</p>
<p>Item 7. Management's Discussion and Analysis</p>
<p>Net sales by segment were as follows:</p>
<p>Test Corp | 2025 Form 10-K | 21</p>
<table>
<tr><th>Segment</th><th>2025</th><th>2024</th></tr>
<tr><td>Americas</td><td>$<ix:nonFraction name="us-gaap:Revenues">1,234</ix:nonFraction></td><td>$1,100</td></tr>
<tr><td>Europe</td><td>$900</td><td>$850</td></tr>
</table>
<p>{FILLER}</p>
</body></html>"""


def test_sections_come_from_the_body_not_the_table_of_contents() -> None:
    parsed = parse_filing_html(HTML, "10-K")
    items = [s.item for s in parsed.sections]
    assert items == ["1", "1A", "7"]
    for s in parsed.sections:
        assert parsed.text[s.start : s.end].lstrip().lower().startswith(f"item {s.item.lower()}")
    business = parsed.sections[0]
    assert "We make widgets" in parsed.text[business.start : business.end]
    assert "Risk Factors" in parsed.sections[1].title


def test_tables_become_markdown_with_a_caption_and_hidden_xbrl_is_dropped() -> None:
    parsed = parse_filing_html(HTML, "10-K")
    data = [t for t in parsed.tables if "Americas" in t.markdown]
    assert len(data) == 1
    table = data[0]
    assert "| Segment | 2025 | 2024 |" in table.markdown
    assert "| Americas | $1,234 | $1,100 |" in table.markdown
    assert table.caption == "Net sales by segment were as follows:"
    assert parsed.text[table.start : table.end] == table.markdown
    assert "Secret" not in parsed.text


def test_a_header_without_a_row_label_lines_up_with_the_data_columns() -> None:
    html = """<p>Net sales by category (dollars in millions):</p><table>
    <tr><td></td><td>2026</td><td>Change</td><td>2025</td></tr>
    <tr><td>iPhone</td><td>$</td><td>254,098</td><td>21</td><td>%</td><td>$</td><td>209,586</td></tr>
    <tr><td>Mac</td><td>37,929</td><td>13</td><td>%</td><td>33,708</td></tr></table>"""
    table = parse_filing_html(html, "10-K").tables[0]
    lines = table.markdown.splitlines()
    assert lines[0] == "|  | 2026 | Change | 2025 |"
    assert lines[2] == "| iPhone | $254,098 | 21% | $209,586 |"
    assert lines[3] == "| Mac | 37,929 | 13% | 33,708 |"


def test_zero_width_spaces_are_empty_cells() -> None:
    html = """<p>Income taxes:</p><table>
    <tr><td>\u200b</td><td>Fiscal 2023</td><td>\u200b</td><td>Fiscal 2022</td></tr>
    <tr><td>Effective tax rate</td><td>18.2</td><td>%\u200b</td><td>26.3 %</td></tr></table>"""
    table = parse_filing_html(html, "10-K").tables[0]
    assert "\u200b" not in table.markdown
    assert table.markdown.splitlines()[0] == "|  | Fiscal 2023 | Fiscal 2022 |"
    assert table.markdown.splitlines()[2] == "| Effective tax rate | 18.2% | 26.3 % |"


def test_lines_in_a_table_cell_do_not_run_together() -> None:
    """Heads of columns are often set in two lines: "September 30," over "2026"."""
    html = """<p>Net sales:</p><table>
    <tr><td></td><td><div>Three Months</div><div>Ended</div></td><td>September 30,<br/>2026</td><td>June 30,<br>2026</td></tr>
    <tr><td>Americas</td><td><div>1,234</div></td><td>$<br/></td><td>900</td><td>850</td></tr></table>"""
    lines = parse_filing_html(html, "10-Q").tables[0].markdown.splitlines()
    assert lines[0] == "|  | Three Months Ended | September 30, 2026 | June 30, 2026 |"
    assert lines[2] == "| Americas | 1,234 | $900 | 850 |"


def test_a_tag_without_an_end_neither_ends_nor_opens_a_hidden_block() -> None:
    for tag in ("<br/>", "<br>", "</br>", '<img src="x"/>', "<hr/>"):
        html = f'<div style="display:none">hidden one{tag}hidden two</div><p>visible</p>'
        assert parse_filing_html(html, "8-K").text == "visible", tag
    html = '<p>before</p><img style="display:none" src="x"/><br style="display: none"><p>after</p>'
    assert parse_filing_html(html, "8-K").text == "before\nafter"


def test_10q_items_are_keyed_by_part() -> None:
    body = "Text of the section goes on for a while. " * 12
    html = f"""<p>PART I — FINANCIAL INFORMATION</p><p>Item 1. Financial Statements</p><p>{body}</p>
    <p>Item 2. Management's Discussion and Analysis</p><p>{body}</p>
    <p>PART II — OTHER INFORMATION</p><p>Item 1. Legal Proceedings</p><p>{body}</p>
    <p>Item 1A. Risk Factors</p><p>{body}</p>"""
    parsed = parse_filing_html(html, "10-Q")
    assert [s.item for s in parsed.sections] == ["I-1", "I-2", "II-1", "II-1A"]
    assert parsed.sections[2].title == "Part II, Item 1. Legal Proceedings"


def test_a_short_body_item_beats_its_table_of_contents_line() -> None:
    # review finding: the last TOC entry's span ran to the first body heading and won over a short body item
    body = "Text of the section goes on for a while. " * 12
    cover = "Cover page text about the registrant and its securities. " * 12
    html = (
        "<p>Item 1. Business</p><p>Item 7. Management's Discussion</p><p>Item 16. Form 10-K Summary</p>"
        f"<p>{cover}</p><p>Item 1. Business</p><p>{body}</p><p>Item 7. Management's Discussion</p><p>{body}</p>"
        "<p>Item 16. Form 10-K Summary</p><p>None.</p>"
    )
    parsed = parse_filing_html(html, "10-K")
    sixteen = next(s for s in parsed.sections if s.item == "16")
    assert "Cover page" not in parsed.text[sixteen.start : sixteen.end]
    assert parsed.text[sixteen.start : sixteen.end].strip().endswith("None.")
    assert [s.item for s in parsed.sections] == ["1", "7", "16"]


def test_nested_tables_keep_the_outer_cells() -> None:
    # review finding: inner rows and cells overwrote the outer ones
    html = """<p>Results:</p><table>
    <tr><td>Segment</td><td>2025</td><td>2024</td></tr>
    <tr><td>Revenue <table><tr><td>(note 3)</td></tr></table></td><td>$5</td><td>$4</td></tr>
    <tr><td>Cost</td><td>$3</td><td>$2</td></tr></table>"""
    table = parse_filing_html(html, "10-K").tables[0]
    assert "| Revenue (note 3) | $5 | $4 |" in table.markdown and "| Cost | $3 | $2 |" in table.markdown
