"""The research corpus in one DuckDB file: filings, chunks and XBRL facts, all with their filing dates.

Point in time: every query can take an `as_of` date, and nothing filed after it is returned. Facts keep
every report of a value, so a question can ask for the number as first reported (what an analyst knew
then) or as most recently restated.

Chunks follow sections, keep tables whole up to `table_max` characters (larger tables are split by rows
with their header and caption repeated), and start with a context line naming the company, form, filing
date and section, so a chunk read alone still says where it came from.
"""

from __future__ import annotations

import re
import threading
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd

from tradeassist.research.edgar import FilingRef
from tradeassist.research.filing_parse import ParsedFiling

SCHEMA = """
CREATE TABLE IF NOT EXISTS filings (
    accession VARCHAR PRIMARY KEY, cik VARCHAR, ticker VARCHAR, form VARCHAR, filed DATE, report_date DATE,
    primary_doc VARCHAR, url VARCHAR, tenant VARCHAR);
CREATE TABLE IF NOT EXISTS chunks (
    chunk_id VARCHAR PRIMARY KEY, accession VARCHAR, ticker VARCHAR, form VARCHAR, filed DATE, section VARCHAR,
    is_table BOOLEAN, start_pos INTEGER, end_pos INTEGER, text VARCHAR, tenant VARCHAR);
CREATE TABLE IF NOT EXISTS facts (
    cik VARCHAR, ticker VARCHAR, taxonomy VARCHAR, concept VARCHAR, unit VARCHAR, value DOUBLE, period_start DATE,
    period_end DATE, fy INTEGER, fp VARCHAR, form VARCHAR, filed DATE, accession VARCHAR, frame VARCHAR);
CREATE TABLE IF NOT EXISTS documents (accession VARCHAR PRIMARY KEY, text VARCHAR);
CREATE TABLE IF NOT EXISTS concepts (cik VARCHAR, ticker VARCHAR, taxonomy VARCHAR, concept VARCHAR, label VARCHAR, description VARCHAR);
"""


@dataclass(frozen=True)
class ResearchChunk:
    chunk_id: str
    accession: str
    ticker: str
    form: str
    filed: date
    section: str
    is_table: bool
    start: int
    end: int
    text: str
    tenant: str


@dataclass(frozen=True)
class Fact:
    ticker: str
    concept: str
    unit: str
    value: float
    start: date | None
    end: date
    fy: int | None
    fp: str | None
    form: str
    filed: date
    accession: str


def _segments(parsed: ParsedFiling, lo: int, hi: int) -> list[tuple[int, int, bool, str]]:
    """Split [lo, hi) into prose and table pieces: (start, end, is_table, caption)."""
    pieces = []
    pos = lo
    for t in sorted(parsed.tables, key=lambda t: t.start):
        if t.end <= lo or t.start >= hi:
            continue
        if t.start > pos:
            pieces.append((pos, t.start, False, ""))
        pieces.append((t.start, t.end, True, t.caption))
        pos = t.end
    if pos < hi:
        pieces.append((pos, hi, False, ""))
    return pieces


def _prose_chunks(text: str, start: int, target: int) -> list[tuple[int, int]]:
    out, chunk_start, pos = [], start, start
    for line in text.split("\n"):
        line_end = pos + len(line) + 1
        if line_end - chunk_start > target and pos > chunk_start:
            out.append((chunk_start, pos))
            chunk_start = pos
        pos = line_end
    if pos > chunk_start:
        out.append((chunk_start, min(pos, start + len(text))))
    return out


def chunk_filing(
    ref: FilingRef, parsed: ParsedFiling, tenant: str, target: int = 1200, table_max: int = 4000
) -> list[ResearchChunk]:
    sections = parsed.sections or []
    spans = [(s.start, s.end, s.title) for s in sections] or [(0, len(parsed.text), ref.form)]
    chunks: list[ResearchChunk] = []

    def add(start: int, end: int, title: str, body: str, is_table: bool) -> None:
        if not body.strip():
            return
        head = f"{ref.ticker} {ref.form} filed {ref.filed.isoformat()} | {title}"
        chunks.append(
            ResearchChunk(
                f"{ref.accession}#{len(chunks)}",
                ref.accession,
                ref.ticker,
                ref.form,
                ref.filed,
                title,
                is_table,
                start,
                end,
                head + "\n" + body,
                tenant,
            )
        )

    for lo, hi, title in spans:
        for seg_start, seg_end, is_table, caption in _segments(parsed, lo, hi):
            body = parsed.text[seg_start:seg_end]
            if not is_table:
                for a, b in _prose_chunks(body, seg_start, target):
                    add(a, b, title, parsed.text[a:b].strip(), False)
                continue
            prefix = (caption + "\n") if caption else ""
            if len(body) <= table_max:
                add(seg_start, seg_end, title, prefix + body, True)
                continue
            lines = body.split("\n")
            header, rows = lines[:2], lines[2:]
            part: list[str] = []
            part_start = seg_start + len("\n".join(header)) + 1
            pos = part_start
            for row in rows:
                if part and len(prefix) + len("\n".join(header + part)) + len(row) + 1 > table_max:
                    add(part_start, pos, title, prefix + "\n".join(header + part), True)
                    part, part_start = [], pos
                part.append(row)
                pos += len(row) + 1
            if part:
                add(part_start, seg_end, title, prefix + "\n".join(header + part), True)
    return chunks


def _date(value: Any) -> date | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


class CorpusStore:
    def __init__(self, path: Path | str = ":memory:", read_only: bool = False) -> None:
        """read_only=True opens a built corpus for reading; threads can share it."""
        self._con = duckdb.connect(str(path), read_only=read_only)
        self._thread = threading.local()
        self.read_only = read_only
        if not read_only:
            self.con.execute(SCHEMA)

    @property
    def con(self) -> duckdb.DuckDBPyConnection:
        """The connection; on a read-only store every thread gets its own cursor, because the tool calls of one agent
        turn run in parallel and a DuckDB connection refuses a second caller. Writes keep one connection."""
        if not self.read_only:
            return self._con
        if not hasattr(self._thread, "con"):
            self._thread.con = self._con.cursor()
        cursor: duckdb.DuckDBPyConnection = self._thread.con
        return cursor

    def add_filing(self, ref: FilingRef, parsed: ParsedFiling, tenant: str = "public") -> int:
        """Store a filing, its text and its chunks in one transaction. The filings row goes in last, so a
        build that is interrupted never leaves a filing marked stored without its chunks."""
        chunks = chunk_filing(ref, parsed, tenant)
        frame = pd.DataFrame(
            [
                (
                    c.chunk_id,
                    c.accession,
                    c.ticker,
                    c.form,
                    c.filed,
                    c.section,
                    c.is_table,
                    c.start,
                    c.end,
                    c.text,
                    c.tenant,
                )
                for c in chunks
            ],
            columns=[
                "chunk_id",
                "accession",
                "ticker",
                "form",
                "filed",
                "section",
                "is_table",
                "start_pos",
                "end_pos",
                "text",
                "tenant",
            ],
        )
        self.con.execute("BEGIN TRANSACTION")
        try:
            for table in ("filings", "chunks", "documents"):
                self.con.execute(f"DELETE FROM {table} WHERE accession = ?", [ref.accession])
            self.con.execute("INSERT INTO documents VALUES (?, ?)", [ref.accession, parsed.text])
            if chunks:
                self.con.register("new_chunks", frame)
                self.con.execute("INSERT INTO chunks SELECT * FROM new_chunks")
                self.con.unregister("new_chunks")
            self.con.execute(
                "INSERT INTO filings VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    ref.accession,
                    ref.cik,
                    ref.ticker,
                    ref.form,
                    ref.filed,
                    ref.report_date,
                    ref.primary_doc,
                    ref.url,
                    tenant,
                ],
            )
            self.con.execute("COMMIT")
        except BaseException:
            self.con.execute("ROLLBACK")
            raise
        return len(chunks)

    def add_facts(self, cik: str, ticker: str, companyfacts: dict[str, Any]) -> int:
        rows = [
            (
                cik,
                ticker.upper(),
                taxonomy,
                concept,
                unit,
                float(e["val"]),
                e.get("start"),
                e["end"],
                e.get("fy"),
                e.get("fp"),
                e.get("form", ""),
                e["filed"],
                e.get("accn", ""),
                e.get("frame"),
            )
            for taxonomy, concepts in companyfacts.get("facts", {}).items()
            for concept, body in concepts.items()
            for unit, entries in body.get("units", {}).items()
            for e in entries
        ]
        self.con.execute("DELETE FROM facts WHERE cik = ?", [cik])
        self.con.execute("DELETE FROM concepts WHERE cik = ?", [cik])
        labels = [
            (cik, ticker.upper(), taxonomy, concept, body.get("label") or "", body.get("description") or "")
            for taxonomy, concepts in companyfacts.get("facts", {}).items()
            for concept, body in concepts.items()
        ]
        if labels:
            self.con.executemany("INSERT INTO concepts VALUES (?, ?, ?, ?, ?, ?)", labels)
        if rows:
            frame = pd.DataFrame(
                rows,
                columns=[
                    "cik",
                    "ticker",
                    "taxonomy",
                    "concept",
                    "unit",
                    "value",
                    "period_start",
                    "period_end",
                    "fy",
                    "fp",
                    "form",
                    "filed",
                    "accession",
                    "frame",
                ],
            )
            for col in ("period_start", "period_end", "filed"):
                frame[col] = pd.to_datetime(frame[col]).dt.date
            frame["fy"] = frame["fy"].astype("Int64")
            self.con.register("new_facts", frame)
            self.con.execute("INSERT INTO facts SELECT * FROM new_facts")
            self.con.unregister("new_facts")
        return len(rows)

    def tickers(self) -> list[str]:
        """Every company that has a filing here."""
        return sorted(t for (t,) in self.con.execute("SELECT DISTINCT ticker FROM filings").fetchall())

    def filings(
        self,
        ticker: str | None = None,
        forms: list[str] | None = None,
        start: date | None = None,
        end: date | None = None,
        as_of: date | None = None,
        tenant: str = "public",
    ) -> list[FilingRef]:
        sql = "SELECT cik, ticker, form, accession, filed, report_date, primary_doc, url FROM filings WHERE tenant IN ('public', ?)"
        args: list[Any] = [tenant]
        if ticker:
            sql += " AND ticker = ?"
            args.append(ticker.upper())
        if forms:
            sql += f" AND upper(form) IN ({', '.join('?' for _ in forms)})"
            args += [f.upper() for f in forms]
        for op, value in ((">=", start), ("<=", end), ("<=", as_of)):
            if value is not None:
                sql += f" AND filed {op} ?"
                args.append(value)
        rows = self.con.execute(sql + " ORDER BY filed DESC, accession DESC", args).fetchall()
        return [FilingRef(r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7]) for r in rows]

    def chunks(
        self,
        tickers: list[str] | None = None,
        accessions: list[str] | None = None,
        as_of: date | None = None,
        tenant: str = "public",
    ) -> list[ResearchChunk]:
        sql = "SELECT * FROM chunks WHERE tenant IN ('public', ?)"
        args: list[Any] = [tenant]
        if tickers:
            sql += f" AND ticker IN ({', '.join('?' for _ in tickers)})"
            args += [t.upper() for t in tickers]
        if accessions:
            sql += f" AND accession IN ({', '.join('?' for _ in accessions)})"
            args += list(accessions)
        if as_of is not None:
            sql += " AND filed <= ?"
            args.append(as_of)
        rows = self.con.execute(sql + " ORDER BY filed DESC, accession, start_pos", args).fetchall()
        return [ResearchChunk(r[0], r[1], r[2], r[3], r[4], r[5], bool(r[6]), r[7], r[8], r[9], r[10]) for r in rows]

    def has_filing(self, accession: str) -> bool:
        return self.con.execute("SELECT 1 FROM filings WHERE accession = ?", [accession]).fetchone() is not None

    def document_text(self, accession: str, tenant: str = "public") -> str | None:
        """A filing's full text, if the tenant may read it (public filings, or the tenant's own)."""
        row = self.con.execute(
            "SELECT d.text FROM documents d JOIN filings f USING (accession) WHERE d.accession = ? AND f.tenant IN ('public', ?)",
            [accession, tenant],
        ).fetchone()
        return None if row is None else str(row[0])

    def filing_by_url(self, url: str, tenant: str = "public") -> FilingRef | None:
        row = self.con.execute(
            "SELECT cik, ticker, form, accession, filed, report_date, primary_doc, url FROM filings"
            " WHERE url = ? AND tenant IN ('public', ?)",
            [url, tenant],
        ).fetchone()
        return None if row is None else FilingRef(row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7])

    def find_concepts(self, ticker: str, query: str, limit: int = 8) -> list[tuple[str, str]]:
        """XBRL concepts of a company matching a tag or a phrase: exact tag first, then most query words in the label."""
        rows = self.con.execute(
            "SELECT DISTINCT concept, label FROM concepts WHERE ticker = ?", [ticker.upper()]
        ).fetchall()
        words = [w for w in query.lower().replace("_", " ").split() if w]

        def score(concept: str, label: str) -> tuple[int, int, int]:
            exact = int(concept.lower() == query.lower().replace(" ", ""))
            hay = (concept + " " + label).lower()
            return exact, sum(w in hay for w in words), -len(label)

        ranked = sorted(rows, key=lambda r: score(r[0], r[1]), reverse=True)
        return [(c, lbl) for c, lbl in ranked if score(c, lbl)[:2] != (0, 0)][:limit]

    def similar_concepts(self, ticker: str, query: str, limit: int = 6) -> list[str]:
        """The company's tags that share a word stem with a tag or phrase that matched nothing, best first: tags that
        begin with one of the words, then the most words in common, then the shortest."""
        rows = self.con.execute("SELECT DISTINCT concept FROM concepts WHERE ticker = ?", [ticker.upper()]).fetchall()
        generic = {"total", "net", "of", "and", "the", "for", "from", "before"}

        def stems(text: str) -> list[str]:
            words = re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+", text)
            return [w.lower().removesuffix("s") for w in words]

        wanted = set(stems(query)) - generic
        scored = []
        for (tag,) in rows:
            have = stems(tag)
            common = len(wanted & set(have))
            if common:
                scored.append((have[0] not in wanted, -common, len(tag), tag))
        return [tag for *_, tag in sorted(scored)[:limit]]

    def series(
        self,
        ticker: str,
        concept: str,
        annual: bool = True,
        as_of: date | None = None,
        limit: int = 6,
        first_reported: bool = True,
        instant: bool = False,
        reports_first: bool = True,
    ) -> list[Fact]:
        """The concept's value per period filed by `as_of`, newest period first.

        first_reported=True gives what was first filed for each period; False gives the latest filing's value
        (a later report's comparative, restated if it changed). instant=True gives balance-sheet values
        (a date, no start); otherwise annual or quarterly durations. A proxy statement counts only where no report has
        the figure: it repeats those of the annual report, and not always with their "in millions" (FedEx's of August
        2026 forgets it). reports_first=False goes by the date alone.
        """
        order = "filed, accession" if first_reported else "filed DESC, accession DESC"
        if reports_first:
            order = f"form LIKE '%14A', {order}"
        sql = (
            "SELECT ticker, concept, unit, value, period_start, period_end, fy, fp, form, filed, accession FROM ("
            f" SELECT *, row_number() OVER (PARTITION BY period_start, period_end, unit ORDER BY {order}) AS rn"
            " FROM facts WHERE ticker = ? AND concept = ?"
        )
        args: list[Any] = [ticker.upper(), concept]
        if as_of is not None:
            sql += " AND filed <= ?"
            args.append(as_of)
        if instant:
            sql += " AND period_start IS NULL"
        elif annual:
            sql += " AND period_start IS NOT NULL AND date_diff('day', period_start, period_end) BETWEEN 340 AND 380"
        else:
            sql += " AND period_start IS NOT NULL AND date_diff('day', period_start, period_end) < 120"
        sql += ") WHERE rn = 1 ORDER BY period_end DESC LIMIT ?"
        args.append(limit)
        rows = self.con.execute(sql, args).fetchall()
        return [Fact(r[0], r[1], r[2], float(r[3]), _date(r[4]), r[5], r[6], r[7], r[8], r[9], r[10]) for r in rows]

    def fact(
        self,
        ticker: str,
        concept: str,
        period_end: date,
        period_start: date | None = None,
        annual: bool | None = None,
        as_of: date | None = None,
        first_reported: bool = True,
        unit: str | None = None,
    ) -> Fact | None:
        sql = "SELECT ticker, concept, unit, value, period_start, period_end, fy, fp, form, filed, accession FROM facts WHERE ticker = ? AND concept = ? AND period_end = ?"
        args: list[Any] = [ticker.upper(), concept, period_end]
        if period_start is not None:
            sql += " AND period_start = ?"
            args.append(period_start)
        if annual is True:
            sql += " AND period_start IS NOT NULL AND date_diff('day', period_start, period_end) BETWEEN 340 AND 380"
        elif annual is False:
            sql += " AND (period_start IS NULL OR date_diff('day', period_start, period_end) < 120)"
        if as_of is not None:
            sql += " AND filed <= ?"
            args.append(as_of)
        if unit:
            sql += " AND unit = ?"
            args.append(unit)
        sql += " ORDER BY filed " + ("ASC" if first_reported else "DESC") + ", accession LIMIT 1"
        row = self.con.execute(sql, args).fetchone()
        if row is None:
            return None
        return Fact(
            row[0], row[1], row[2], float(row[3]), _date(row[4]), row[5], row[6], row[7], row[8], row[9], row[10]
        )
