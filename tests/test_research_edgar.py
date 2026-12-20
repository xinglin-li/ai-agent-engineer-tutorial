"""EDGAR client: contact from the environment, cache, rate limit, retries, filing lists."""

import json
from datetime import date
from pathlib import Path

import pytest

from tradeassist.research.edgar import EdgarClient, MissingContact, sec_contact

CONTACT = "research@example.org"
TICKERS = {"0": {"cik_str": 12345, "ticker": "TEST", "title": "Test Corp"}}
SUBMISSIONS = {
    "cik": "12345",
    "filings": {
        "recent": {
            "accessionNumber": ["0000012345-25-000002", "0000012345-24-000010", "0000012345-24-000001"],
            "form": ["10-K", "8-K", "10-K"],
            "filingDate": ["2025-02-01", "2024-05-01", "2024-02-01"],
            "reportDate": ["2024-12-31", "", "2023-12-31"],
            "primaryDocument": ["test-2024.htm", "ex99.htm", "test-2023.htm"],
        },
        "files": [{"name": "CIK0000012345-submissions-001.json"}],
    },
}
OLDER = {
    "accessionNumber": ["0000012345-19-000001"],
    "form": ["10-K"],
    "filingDate": ["2019-02-01"],
    "reportDate": ["2018-12-31"],
    "primaryDocument": ["test-2018.htm"],
}


class FakeTransport:
    def __init__(self, responses: dict[str, list[bytes | int]]) -> None:
        self.responses = responses
        self.calls: list[tuple[str, dict[str, str]]] = []

    def __call__(self, url: str, headers: dict[str, str]) -> bytes:
        self.calls.append((url, headers))
        reply = self.responses[url].pop(0)
        if isinstance(reply, int):
            from tradeassist.research.edgar import HttpStatus

            raise HttpStatus(reply)
        return reply


def _client(
    tmp_path: Path, responses: dict[str, list[bytes | int]], **kw: object
) -> tuple[EdgarClient, FakeTransport, list[float]]:
    transport = FakeTransport(responses)
    slept: list[float] = []
    client = EdgarClient(tmp_path, transport=transport, sleep=slept.append, **kw)  # type: ignore[arg-type]
    return client, transport, slept


@pytest.fixture(autouse=True)
def _contact(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TRADEASSIST_SEC_CONTACT", CONTACT)


def test_contact_comes_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    assert sec_contact() == CONTACT
    monkeypatch.delenv("TRADEASSIST_SEC_CONTACT")
    monkeypatch.setattr("tradeassist.research.edgar._registry_contact", lambda: None)
    with pytest.raises(MissingContact, match="TRADEASSIST_SEC_CONTACT"):
        sec_contact()


def test_user_agent_cache_and_retry(tmp_path: Path) -> None:
    url = "https://www.sec.gov/Archives/x.htm"
    client, transport, slept = _client(tmp_path, {url: [429, b"<html>ok</html>"]})
    assert client.get(url) == b"<html>ok</html>"
    assert client.get(url) == b"<html>ok</html>"  # second read comes from the disk cache
    assert len(transport.calls) == 2  # one 429, one success, no third call
    assert CONTACT in transport.calls[0][1]["User-Agent"]
    assert slept  # backed off after the 429


def test_rate_limit_spaces_requests(tmp_path: Path) -> None:
    urls = [f"https://www.sec.gov/a{i}" for i in range(3)]
    now = [0.0]
    client, _, slept = _client(tmp_path, {u: [b"x"] for u in urls}, max_rps=2.0, clock=lambda: now[0])
    for u in urls:
        client.get(u)
    assert sum(slept) >= 0.99  # three requests at 2 per second need about a second of waiting


def test_filings_by_ticker_filters_forms_and_dates(tmp_path: Path) -> None:
    responses: dict[str, list[bytes | int]] = {
        "https://www.sec.gov/files/company_tickers.json": [json.dumps(TICKERS).encode()],
        "https://data.sec.gov/submissions/CIK0000012345.json": [json.dumps(SUBMISSIONS).encode()],
        "https://data.sec.gov/submissions/CIK0000012345-submissions-001.json": [json.dumps(OLDER).encode()],
    }
    client, _, _ = _client(tmp_path, responses)
    assert client.cik_for("test") == "0000012345"
    found = client.filings("TEST", forms=["10-K"], start=date(2020, 1, 1))
    assert [f.accession for f in found] == [
        "0000012345-25-000002",
        "0000012345-24-000001",
    ]  # newest first, 2019 dropped
    first = found[0]
    assert first.filed == date(2025, 2, 1) and first.report_date == date(2024, 12, 31)
    assert first.url == "https://www.sec.gov/Archives/edgar/data/12345/000001234525000002/test-2024.htm"
    every = client.filings("TEST")
    assert len(every) == 4 and every[-1].filed == date(2019, 2, 1)  # older page included


def test_filing_for_url_recovers_the_metadata(tmp_path: Path) -> None:
    responses: dict[str, list[bytes | int]] = {
        "https://www.sec.gov/files/company_tickers.json": [json.dumps(TICKERS).encode()],
        "https://data.sec.gov/submissions/CIK0000012345.json": [json.dumps(SUBMISSIONS).encode()],
        "https://data.sec.gov/submissions/CIK0000012345-submissions-001.json": [json.dumps(OLDER).encode()],
    }
    client, _, _ = _client(tmp_path, responses)
    ref = client.filing_for_url("https://www.sec.gov/Archives/edgar/data/12345/000001234524000001/test-2023.htm")
    assert ref is not None and ref.ticker == "TEST" and ref.accession == "0000012345-24-000001" and ref.form == "10-K"
    assert client.filing_for_url("https://example.com/not-edgar.htm") is None


def test_network_errors_are_retried(tmp_path: Path) -> None:
    # review finding: timeouts and connection resets were not retried
    url = "https://www.sec.gov/Archives/y.htm"
    calls: list[str] = []

    def flaky(u: str, headers: dict[str, str]) -> bytes:
        calls.append(u)
        if len(calls) == 1:
            raise TimeoutError("timed out")
        if len(calls) == 2:
            raise ConnectionResetError("reset")
        return b"ok"

    slept: list[float] = []
    client = EdgarClient(tmp_path, transport=flaky, sleep=slept.append)
    assert client.get(url) == b"ok" and len(calls) == 3 and len(slept) >= 2
