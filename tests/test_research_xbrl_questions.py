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
