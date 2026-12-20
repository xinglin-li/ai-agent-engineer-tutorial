"""SEC EDGAR access: filing lists, documents and XBRL company facts, cached on disk and rate limited.

The SEC asks every automated client to name a contact in its User-Agent and to stay under ten requests
per second. The contact is read from the environment variable TRADEASSIST_SEC_CONTACT (on Windows also
from the user's registry environment, so a value set with `setx` works before the shell is restarted);
it is never stored in code or data. Every response is cached by URL, so a rebuild after an interruption
re-downloads nothing it already has.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

CONTACT_VAR = "TRADEASSIST_SEC_CONTACT"
TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/{name}"
FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
ARCHIVE_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{accession}/{doc}"
RETRY_STATUSES = {429, 500, 502, 503, 504}
ARCHIVE_PATH = re.compile(r"/Archives/edgar/data/(\d+)/(\d{18})/")


class MissingContact(RuntimeError):
    pass


class HttpStatus(Exception):
    def __init__(self, status: int) -> None:
        super().__init__(f"HTTP {status}")
        self.status = status


def _registry_contact() -> str | None:
    if sys.platform != "win32":
        return None
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            value, _ = winreg.QueryValueEx(key, CONTACT_VAR)
            return str(value) or None
    except OSError:
        return None


def sec_contact() -> str:
    value = os.environ.get(CONTACT_VAR) or _registry_contact()
    if not value:
        raise MissingContact(
            f"SEC EDGAR requires a contact address in the User-Agent. Set the environment variable {CONTACT_VAR} "
            "(Windows: setx; Colab: a secret with that name) and try again."
        )
    return value


@dataclass(frozen=True)
class FilingRef:
    cik: str
    ticker: str
    form: str
    accession: str
    filed: date
    report_date: date | None
    primary_doc: str
    url: str


Transport = Callable[[str, dict[str, str]], bytes]


def _urllib_transport(url: str, headers: dict[str, str]) -> bytes:
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return bytes(response.read())
    except urllib.error.HTTPError as exc:
        raise HttpStatus(exc.code) from exc


class EdgarClient:
    def __init__(
        self,
        cache_dir: Path,
        transport: Transport | None = None,
        max_rps: float = 8.0,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        retries: int = 5,
    ) -> None:
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.transport = transport or _urllib_transport
        self.min_interval = 1.0 / max_rps
        self.sleep = sleep
        self.clock = clock
        self.retries = retries
        self._last = -1e9
        self._tickers: dict[str, str] | None = None
        self._ciks: dict[str, str] = {}

    def _cache_path(self, url: str) -> Path:
        return self.cache_dir / hashlib.sha256(url.encode()).hexdigest()[:32]

    def _wait_turn(self) -> None:
        now = self.clock()
        wait = self._last + self.min_interval - now
        if wait > 0:
            self.sleep(wait)
        self._last = max(now, self._last + self.min_interval)

    def get(self, url: str) -> bytes:
        path = self._cache_path(url)
        if path.exists():
            return path.read_bytes()
        headers = {"User-Agent": f"tradeassist-sim research {sec_contact()}", "Accept-Encoding": "identity"}
        body = self._fetch(url, headers)
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(body)
        tmp.replace(path)
        return body

    def _fetch(self, url: str, headers: dict[str, str]) -> bytes:
        for attempt in range(self.retries):
            self._wait_turn()
            try:
                return self.transport(url, headers)
            except HttpStatus as exc:
                if exc.status not in RETRY_STATUSES:
                    raise
            except (TimeoutError, ConnectionError, urllib.error.URLError):
                pass  # a timeout, reset or DNS hiccup: wait and try again
            self.sleep(min(60.0, 2.0**attempt))
        self._wait_turn()
        return self.transport(url, headers)  # last attempt: let the error through

    def get_json(self, url: str) -> Any:
        return json.loads(self.get(url))

    def cik_for(self, ticker: str) -> str:
        try:
            return self._load_tickers()[ticker.upper()]
        except KeyError as exc:
            raise KeyError(f"unknown ticker {ticker!r}") from exc

    def _load_tickers(self) -> dict[str, str]:
        """Ticker → zero-padded CIK, and CIK → the company's first listed (main) ticker."""
        if self._tickers is None:
            table = self.get_json(TICKERS_URL)
            self._tickers = {row["ticker"].upper(): f"{int(row['cik_str']):010d}" for row in table.values()}
            for row in table.values():
                self._ciks.setdefault(f"{int(row['cik_str']):010d}", row["ticker"].upper())
        return self._tickers

    def filings(
        self,
        ticker: str,
        forms: list[str] | None = None,
        start: date | None = None,
        end: date | None = None,
        cik: str | None = None,
    ) -> list[FilingRef]:
        """A company's filings, newest first. Pass `cik` for companies no longer in the SEC ticker table."""
        cik = f"{int(cik):010d}" if cik else self.cik_for(ticker)
        data = self.get_json(SUBMISSIONS_URL.format(name=f"CIK{cik}.json"))
        pages = [data["filings"]["recent"]]
        pages += [self.get_json(SUBMISSIONS_URL.format(name=f["name"])) for f in data["filings"].get("files", [])]
        wanted = {f.upper() for f in forms} if forms else None
        out = []
        for page in pages:
            for i, accession in enumerate(page["accessionNumber"]):
                form = page["form"][i]
                filed = date.fromisoformat(page["filingDate"][i])
                if wanted is not None and form.upper() not in wanted:
                    continue
                if (start and filed < start) or (end and filed > end):
                    continue
                report = page["reportDate"][i]
                doc = page["primaryDocument"][i]
                url = ARCHIVE_URL.format(cik=int(cik), accession=accession.replace("-", ""), doc=doc)
                out.append(
                    FilingRef(
                        cik,
                        ticker.upper(),
                        form,
                        accession,
                        filed,
                        date.fromisoformat(report) if report else None,
                        doc,
                        url,
                    )
                )
        return sorted(out, key=lambda f: (f.filed, f.accession), reverse=True)

    def filing_for_url(self, url: str) -> FilingRef | None:
        """The filing an EDGAR archive URL belongs to, or None if the URL is not an EDGAR filing document."""
        match = ARCHIVE_PATH.search(url)
        if match is None:
            return None
        self._load_tickers()
        ticker = self._ciks.get(f"{int(match.group(1)):010d}")
        if ticker is None:
            return None
        accession = match.group(2)
        for ref in self.filings(ticker):
            if ref.accession.replace("-", "") == accession:
                return ref
        return None

    def companyfacts(self, cik: str) -> dict[str, Any]:
        facts: dict[str, Any] = self.get_json(FACTS_URL.format(cik=cik))
        return facts
