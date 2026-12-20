"""The fake brokerage: demo data, draft validation, pre-trade checks and idempotent execution."""

import threading
import time

import pytest

from tradeassist.broker import DraftOrder, OrderResult, demo_broker


def test_demo_accounts_and_quotes() -> None:
    broker = demo_broker()
    held = {p.symbol: p.qty for p in broker.positions("ACCT-1001")}
    assert held == {"AAPL": 50, "MSFT": 20}
    assert broker.buying_power("ACCT-1002") == 5000
    assert broker.quote("nvda") == 130


def test_create_draft_validates() -> None:
    broker = demo_broker()
    with pytest.raises(ValueError, match="unknown symbol XYZ"):
        broker.create_draft("ACCT-1001", "XYZ", "buy", 1)
    with pytest.raises(ValueError, match="quantity must be positive"):
        broker.create_draft("ACCT-1001", "AAPL", "buy", 0)
    draft = broker.create_draft("ACCT-1001", "aapl", "buy", 1)
    assert (draft.draft_id, draft.symbol, draft.status) == ("D-0001", "AAPL", "draft")


def test_execute_buy_fills_and_moves_cash() -> None:
    broker = demo_broker()
    draft = broker.create_draft("ACCT-1001", "NVDA", "buy", 10)
    result = broker.execute("ACCT-1001", draft.draft_id, idempotency_key="k1")
    assert result.ok
    assert result.fill_price == 130
    assert result.order_id == "O-0001"
    assert broker.buying_power("ACCT-1001") == 23_700
    assert {p.symbol: p.qty for p in broker.positions("ACCT-1001")}["NVDA"] == 10
    assert broker.get_draft("ACCT-1001", draft.draft_id).status == "filled"


def test_execute_is_idempotent() -> None:
    broker = demo_broker()
    draft = broker.create_draft("ACCT-1001", "NVDA", "buy", 10)
    first = broker.execute("ACCT-1001", draft.draft_id, idempotency_key="k1")
    second = broker.execute("ACCT-1001", draft.draft_id, idempotency_key="k1")
    assert first == second
    assert {p.symbol: p.qty for p in broker.positions("ACCT-1001")}["NVDA"] == 10
    assert broker.buying_power("ACCT-1001") == 23_700


def test_pre_trade_rejections() -> None:
    broker = demo_broker()
    oversell = broker.create_draft("ACCT-1001", "AAPL", "sell", 60)
    result = broker.execute("ACCT-1001", oversell.draft_id, idempotency_key="k1")
    assert result.ok is False
    assert result.reasons == ["insufficient shares"]
    assert {p.symbol: p.qty for p in broker.positions("ACCT-1001")}["AAPL"] == 50
    assert broker.get_draft("ACCT-1001", oversell.draft_id).status == "rejected"

    too_big = broker.create_draft("ACCT-1002", "SPY", "buy", 100)
    result = broker.execute("ACCT-1002", too_big.draft_id, idempotency_key="k2")
    assert result.reasons == ["insufficient buying power", "order exceeds the 50,000 USD per-order limit"]


def test_cross_account_and_cancelled() -> None:
    broker = demo_broker()
    draft = broker.create_draft("ACCT-1001", "NVDA", "buy", 1)
    result = broker.execute("ACCT-1002", draft.draft_id, idempotency_key="k1")
    assert result.reasons == ["draft belongs to another account"]

    cancelled = broker.create_draft("ACCT-1001", "NVDA", "buy", 1)
    broker.cancel_draft("ACCT-1001", cancelled.draft_id)
    result = broker.execute("ACCT-1001", cancelled.draft_id, idempotency_key="k2")
    assert result.reasons == ["draft is cancelled"]


def test_authorize_users_and_tenants() -> None:
    broker = demo_broker()
    broker.authorize("northbrook", "u-alice", "ACCT-1001")
    broker.authorize("harbor", "u-carol", "ACCT-2001")  # an advisor with grants on two client accounts
    broker.authorize("harbor", "u-carol", "ACCT-2002")
    denied = [
        ("northbrook", "u-bob", "ACCT-1001"),  # another user's account
        ("harbor", "u-alice", "ACCT-1001"),  # the account lives in another tenant
        ("harbor", "u-dan", "ACCT-2002"),  # a client of the same advisor
        ("northbrook", "u-alice", "ACCT-9999"),  # no such account: same answer, so existence does not leak
    ]
    for tenant, user, account in denied:
        with pytest.raises(PermissionError, match="no access to this account"):
            broker.authorize(tenant, user, account)


def test_concurrent_confirms_fill_once() -> None:
    broker = demo_broker()
    draft = broker.create_draft("ACCT-1001", "NVDA", "buy", 10)
    real_fill = broker._fill

    def slow_fill(d: DraftOrder) -> OrderResult:
        time.sleep(0.05)  # widen the window between the checks and the fill
        return real_fill(d)

    broker._fill = slow_fill  # type: ignore[method-assign,assignment]
    threads = [
        threading.Thread(target=broker.execute, args=("ACCT-1001", draft.draft_id, "same-key")) for _ in range(8)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert {p.symbol: p.qty for p in broker.positions("ACCT-1001")}["NVDA"] == 10
    assert broker.buying_power("ACCT-1001") == 23_700
