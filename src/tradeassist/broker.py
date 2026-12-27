"""A fake in-memory brokerage: tenants, accounts, quotes, draft orders and deterministic pre-trade checks.

The model never places orders. It can only create drafts; code executes a draft after the user
confirms it, and only if every pre-trade check passes. Execution is idempotent per key, so a
retried confirmation cannot fill the same order twice.

Each account belongs to one tenant (a firm using the product) and lists the users granted on it: the
owner, and for an advisory firm the advisor too. The serving code calls `authorize` before it builds a
session for an account.

State changes run under one lock, so two confirmations racing on the same draft cannot both pass the
checks before either fills. An in-process lock only covers one process; a real broker backed by a
database would use a conditional update instead.
"""

from __future__ import annotations

import threading
from dataclasses import asdict, dataclass, field
from typing import Any, Literal

Side = Literal["buy", "sell"]
DraftStatus = Literal["draft", "cancelled", "filled", "rejected"]

MAX_ORDER_NOTIONAL = 50_000.0

# Fixed demo prices. The simulated population trades all twelve; demo_broker uses the first five.
QUOTES: dict[str, float] = {
    "AAPL": 200.0,
    "MSFT": 420.0,
    "NVDA": 130.0,
    "SPY": 600.0,
    "TSLA": 250.0,
    "AMZN": 210.0,
    "GOOGL": 175.0,
    "META": 560.0,
    "KO": 62.0,
    "JPM": 230.0,
    "XOM": 115.0,
    "AMD": 150.0,
}


@dataclass
class Position:
    symbol: str
    qty: int
    avg_cost: float


@dataclass
class Account:
    account_id: str
    tenant_id: str
    users: tuple[str, ...]  # user ids granted on this account
    cash: float
    positions: dict[str, Position] = field(default_factory=dict)


@dataclass
class DraftOrder:
    draft_id: str
    account_id: str
    symbol: str
    side: Side
    qty: int
    status: DraftStatus = "draft"

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass
class OrderResult:
    ok: bool
    draft_id: str
    order_id: str | None
    fill_price: float | None
    reasons: list[str]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


class Broker:
    """Holds every account, quote and draft. All state changes go through its methods."""

    def __init__(self, accounts: dict[str, Account], quotes: dict[str, float]) -> None:
        self._accounts = accounts
        self._quotes = quotes
        self._drafts: dict[str, DraftOrder] = {}
        self._results: dict[str, OrderResult] = {}
        self._orders = 0
        self._lock = threading.RLock()

    def authorize(self, tenant_id: str, user_id: str, account_id: str) -> None:
        """Raise unless the user, inside this tenant, is granted on the account.

        A missing account gets the same answer as a forbidden one, so the error does not reveal which
        account ids exist.
        """
        account = self._accounts.get(account_id)
        if account is None or account.tenant_id != tenant_id or user_id not in account.users:
            raise PermissionError("no access to this account")

    def quote(self, symbol: str) -> float:
        symbol = symbol.upper()
        if symbol not in self._quotes:
            raise ValueError(f"unknown symbol {symbol}")
        return self._quotes[symbol]

    def set_quotes(self, quotes: dict[str, float]) -> None:
        """The prices of a new day."""
        with self._lock:
            self._quotes = dict(quotes)

    def symbols(self) -> list[str]:
        return list(self._quotes)

    def positions(self, account_id: str) -> list[Position]:
        return list(self._account(account_id).positions.values())

    def buying_power(self, account_id: str) -> float:
        return self._account(account_id).cash

    def snapshot(self, account_id: str) -> dict[str, Any]:
        """The account and all prices at this moment, in a form that a log can keep and that nothing changes afterwards."""
        return {
            "cash": self.buying_power(account_id),
            "positions": [[p.symbol, p.qty, p.avg_cost] for p in self.positions(account_id)],
            "prices": dict(self._quotes),
        }

    def create_draft(self, account_id: str, symbol: str, side: Side, qty: int) -> DraftOrder:
        self._account(account_id)
        symbol = symbol.upper()
        self.quote(symbol)
        if qty <= 0:
            raise ValueError("quantity must be positive")
        with self._lock:
            draft = DraftOrder(f"D-{len(self._drafts) + 1:04d}", account_id, symbol, side, qty)
            self._drafts[draft.draft_id] = draft
        return draft

    def get_draft(self, account_id: str, draft_id: str) -> DraftOrder:
        draft = self._drafts.get(draft_id)
        if draft is None or draft.account_id != account_id:
            raise ValueError(f"no draft {draft_id} on this account")
        return draft

    def cancel_draft(self, account_id: str, draft_id: str) -> DraftOrder:
        with self._lock:
            draft = self.get_draft(account_id, draft_id)
            if draft.status == "draft":
                draft.status = "cancelled"
            return draft

    def pre_trade_checks(self, account_id: str, draft: DraftOrder) -> list[str]:
        """Return the reasons the draft may not execute; an empty list means it may."""
        if draft.account_id != account_id:
            return ["draft belongs to another account"]
        if draft.status != "draft":
            return [f"draft is {draft.status}"]
        account = self._account(account_id)
        notional = self.quote(draft.symbol) * draft.qty
        reasons = []
        if draft.side == "sell":
            held = account.positions.get(draft.symbol)
            if held is None or held.qty < draft.qty:
                reasons.append("insufficient shares")
        elif notional > account.cash:
            reasons.append("insufficient buying power")
        if notional > MAX_ORDER_NOTIONAL:
            reasons.append("order exceeds the 50,000 USD per-order limit")
        return reasons

    def execute(self, account_id: str, draft_id: str, idempotency_key: str) -> OrderResult:
        """Run the pre-trade checks and fill at the current quote. Same key, same result."""
        with self._lock:
            if idempotency_key in self._results:
                return self._results[idempotency_key]
            draft = self._drafts.get(draft_id)
            if draft is None:
                result = OrderResult(False, draft_id, None, None, [f"no draft {draft_id}"])
            elif reasons := self.pre_trade_checks(account_id, draft):
                if draft.account_id == account_id and draft.status == "draft":
                    draft.status = "rejected"
                result = OrderResult(False, draft_id, None, None, reasons)
            else:
                result = self._fill(draft)
            self._results[idempotency_key] = result
            return result

    def _fill(self, draft: DraftOrder) -> OrderResult:
        account = self._account(draft.account_id)
        price = self.quote(draft.symbol)
        held = account.positions.get(draft.symbol)
        if draft.side == "buy":
            account.cash -= price * draft.qty
            if held is None:
                account.positions[draft.symbol] = Position(draft.symbol, draft.qty, price)
            else:
                total = held.qty + draft.qty
                held.avg_cost = (held.avg_cost * held.qty + price * draft.qty) / total
                held.qty = total
        else:
            assert held is not None  # pre-trade checks guarantee the shares
            account.cash += price * draft.qty
            held.qty -= draft.qty
            if held.qty == 0:
                del account.positions[draft.symbol]
        draft.status = "filled"
        self._orders += 1
        return OrderResult(True, draft.draft_id, f"O-{self._orders:04d}", price, [])

    def _account(self, account_id: str) -> Account:
        if account_id not in self._accounts:
            raise ValueError(f"unknown account {account_id}")
        return self._accounts[account_id]


def demo_broker() -> Broker:
    """Two tenants, four accounts and five quotes, the same every time.

    northbrook, a retail brokerage: alice owns ACCT-1001, bob owns ACCT-1002.
    harbor, an advisory firm: carol advises dan (ACCT-2001) and erin (ACCT-2002).
    """
    accounts = {
        "ACCT-1001": Account(
            "ACCT-1001",
            "northbrook",
            ("u-alice",),
            25_000.0,
            {"AAPL": Position("AAPL", 50, 180.0), "MSFT": Position("MSFT", 20, 400.0)},
        ),
        "ACCT-1002": Account("ACCT-1002", "northbrook", ("u-bob",), 5_000.0),
        "ACCT-2001": Account(
            "ACCT-2001", "harbor", ("u-dan", "u-carol"), 100_000.0, {"SPY": Position("SPY", 100, 500.0)}
        ),
        "ACCT-2002": Account(
            "ACCT-2002", "harbor", ("u-erin", "u-carol"), 40_000.0, {"TSLA": Position("TSLA", 30, 200.0)}
        ),
    }
    quotes = {s: QUOTES[s] for s in ("AAPL", "MSFT", "NVDA", "SPY", "TSLA")}
    return Broker(accounts, quotes)
