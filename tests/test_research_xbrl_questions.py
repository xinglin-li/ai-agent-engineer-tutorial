"""Questions generated from XBRL facts: answers computed from what was filed by the question date."""

from datetime import date

from tradeassist.research.grade import numeric_match
from tradeassist.research.store import CorpusStore
from tradeassist.research.xbrl_questions import generate, split_by_company


def _fy(start: str, end: str, val: float, filed: str, accn: str) -> dict[str, object]:
    return {
        "start": start,
        "end": end,
        "val": val,
        "accn": accn,
        "fy": int(filed[:4]),
        "fp": "FY",
        "form": "10-K",
        "filed": filed,
    }


def _instant(end: str, val: float, filed: str, accn: str) -> dict[str, object]:
    return {"end": end, "val": val, "accn": accn, "fy": int(filed[:4]), "fp": "FY", "form": "10-K", "filed": filed}


def _store(restated: bool = False) -> CorpusStore:
    store = CorpusStore()
    for ticker, cik, scale in (("AAA", "1", 1.0), ("BBB", "2", 2.0), ("CCC", "3", 0.5), ("DDD", "4", 3.0)):
        y23, y24, y25 = ("2023-01-01", "2023-12-31"), ("2024-01-01", "2024-12-31"), ("2025-01-01", "2025-12-31")
        revenue = [
            _fy(*y23, 200e6, "2024-02-01", f"{ticker}-24"),  # same prior year, different growth per company
            _fy(*y23, 210e6 if restated and ticker == "AAA" else 200e6, "2025-02-01", f"{ticker}-25"),
            _fy(*y24, 250e6 * scale, "2025-02-01", f"{ticker}-25"),
            _fy(*y25, 400e6 * scale, "2026-02-01", f"{ticker}-26"),  # filed after the question date
        ]
        facts = {
            "facts": {
                "us-gaap": {
                    "RevenueFromContractWithCustomerExcludingAssessedTax": {
                        "label": "Revenue",
                        "units": {"USD": revenue},
                    },
                    "NetIncomeLoss": {
                        "label": "Net income",
                        "units": {"USD": [_fy(*y24, 50e6 * scale, "2025-02-01", f"{ticker}-25")]},
                    },
                    "AssetsCurrent": {
                        "label": "Current assets",
                        "units": {"USD": [_instant("2024-12-31", 150e6, "2025-02-01", f"{ticker}-25")]},
                    },
                    "LiabilitiesCurrent": {
                        "label": "Current liabilities",
                        "units": {"USD": [_instant("2024-12-31", 120e6, "2025-02-01", f"{ticker}-25")]},
                    },
                }
            }
        }
        store.add_facts(cik, ticker, facts)
    return store


AS_OF = date(2025, 6, 30)


def test_families_and_answers() -> None:
    tasks = {t.task_id: t for t in generate(_store(), ["AAA", "BBB", "CCC", "DDD"], AS_OF)}
    yoy = tasks["xbrl:yoy:AAA:2024-12-31"]
    assert "**25.00%**" in yoy.expected and yoy.as_of == AS_OF and yoy.tickers == ("AAA",)
    assert numeric_match(yoy.expected, "Revenue grew 25.0% from $200.0 million to $250.0 million.") == 1.0
    assert "**20.00%**" in tasks["xbrl:margin:AAA:2024-12-31"].expected  # 50 / 250, same period
    assert "**1.25**" in tasks["xbrl:ratio:AAA:2024-12-31"].expected  # 150 / 120
    assert "**$250.0 million**" in tasks["xbrl:lookup:AAA:2024-12-31"].expected
    compare = next(t for t in tasks.values() if t.qtype == "xbrl-compare")
    assert len(compare.tickers) == 2 and "**25.00%**" in compare.expected
    assert not any("2025-12-31" in t.task_id or "400" in t.expected for t in tasks.values())


def test_growth_uses_the_latest_filing_comparative() -> None:
    tasks = {t.task_id: t for t in generate(_store(restated=True), ["AAA"], AS_OF)}
    assert "**19.05%**" in tasks["xbrl:yoy:AAA:2024-12-31"].expected  # 250 / 210 - 1, as the 2024 10-K shows


def _two_figures(tags: dict[str, tuple[float | None, float]]) -> dict[str, str]:
    """The keys for a company that files its sales under several names, each with (year before, year) in millions."""
    store = CorpusStore()
    y23, y24 = ("2023-01-01", "2023-12-31"), ("2024-01-01", "2024-12-31")
    facts = {}
    for tag, (before, now) in tags.items():
        years = [_fy(*y24, now * 1e6, "2025-02-01", "T-25")]
        if before is not None:
            years.append(_fy(*y23, before * 1e6, "2025-02-01", "T-25"))
        facts[tag] = {"label": tag, "units": {"USD": years}}
    facts["NetIncomeLoss"] = {"label": "", "units": {"USD": [_fy(*y24, 281.6e6, "2025-02-01", "T-25")]}}
    store.add_facts("8", "TWO", {"facts": {"us-gaap": facts}})
    return {t.qtype: t.expected for t in generate(store, ["TWO"], AS_OF)}


def test_total_revenue_is_the_whole_and_not_a_part_of_it() -> None:
    """Many companies file two figures: total revenue, and the part that comes from contracts with customers."""
    contracts, total = "RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues"
    keys = _two_figures({contracts: (1384, 1404), total: (1397, 1408)})  # Wyndham, 2024
    assert "**$1.41 billion**" in keys["xbrl-lookup"] and "XBRL Revenues" in keys["xbrl-lookup"]
    assert "**0.79%**" in keys["xbrl-yoy"]
    assert "**20.00%**" in keys["xbrl-margin"]
    keys = _two_figures({contracts: (20094.2, 19857.2), total: (1957.4, 2037.8)})  # General Mills: the reverse
    assert "**-1.18%**" in keys["xbrl-yoy"]
    keys = _two_figures({contracts: (37218, 38825), "RevenuesNetOfInterestExpense": (60515, 65949)})  # American Express
    assert "**8.98%**" in keys["xbrl-yoy"] and "**$65.95 billion**" in keys["xbrl-lookup"]
    keys = _two_figures({contracts: (4220, 4656), "RegulatedAndUnregulatedOperatingRevenue": (4234, 4684)})  # a utility
    assert "**10.63%**" in keys["xbrl-yoy"]


def test_a_figure_with_no_year_before_it_loses_to_one_that_has_it() -> None:
    keys = _two_figures({"RevenueFromContractWithCustomerExcludingAssessedTax": (2.1, 11.1), "Revenues": (None, 1235)})
    assert "**$11.1 million**" in keys["xbrl-lookup"]  # IonQ, 2022: the other figure is a slip in the filing


def test_the_repair_of_the_keys_draws_no_new_questions() -> None:
    """Block, 2018: the name for contracts was new that year, so nobody was asked for the growth. That stays so."""
    contracts = "RevenueFromContractWithCustomerExcludingAssessedTax"
    keys = _two_figures({contracts: (None, 3206), "Revenues": (2214, 3298)})
    assert "**$3.30 billion**" in keys["xbrl-lookup"]
    assert "xbrl-yoy" not in keys


def test_split_by_company_keeps_companies_apart() -> None:
    tasks = generate(_store(), ["AAA", "BBB", "CCC", "DDD"], AS_OF)
    train, test = split_by_company(tasks, test_share=0.5, seed=0)
    train_cos = {c for t in train for c in t.tickers}
    test_cos = {c for t in test for c in t.tickers}
    assert train and test and not train_cos & test_cos


def test_growth_needs_consecutive_years() -> None:
    # review finding: FY2023 against FY2021 was labelled year-over-year growth
    store = CorpusStore()
    revenue = [
        _fy("2021-01-01", "2021-12-31", 100e6, "2022-02-01", "X-22"),
        _fy("2023-01-01", "2023-12-31", 150e6, "2024-02-01", "X-24"),
    ]
    store.add_facts("9", "GAP", {"facts": {"us-gaap": {"Revenues": {"label": "Revenue", "units": {"USD": revenue}}}}})
    tasks = generate(store, ["GAP"], date(2024, 6, 30))
    assert not any(t.qtype in ("xbrl-yoy", "xbrl-compare") for t in tasks)
    assert any(t.qtype == "xbrl-lookup" for t in tasks)
