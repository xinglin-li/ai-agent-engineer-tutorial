"""From a production log to data one can learn from: what is thrown out, what is kept, and what an edit means."""

from __future__ import annotations

import json
from typing import Any

import pytest

from tradeassist.curate import (
    drafts,
    edit_kind,
    first_attempt,
    first_turn_row,
    golden_row,
    overlap,
    preference_pair,
    read_export,
    redact,
    repaired_row,
    shape,
    without_overlap,
)
from tradeassist.graph import SYSTEM_PROMPT

STATE = {"cash": 10_000.0, "positions": [["AAPL", 101, 150.0]], "prices": {"AAPL": 200.0, "KO": 62.0}}


def _draft(qty: int, side: str = "sell", symbol: str = "AAPL") -> dict[str, Any]:
    return {"name": "draft_order", "args": {"symbol": symbol, "side": side, "qty": qty}}


def _line(
    text: str,
    *drafts: int,
    says: str = "",
    events: tuple[str, ...] = ("confirmed",),
    looked_up: bool = True,
    trace: str = "tr-1",
) -> dict[str, Any]:
    """A visit in which the customer writes `text`, gets one draft after the other, and corrects with `says` in between."""
    messages: list[dict[str, Any]] = [{"role": "user", "content": text}]
    if looked_up:
        messages += [
            {"role": "assistant", "content": "", "tool_calls": [{"name": "get_positions", "args": {}}]},
            {
                "role": "tool",
                "name": "get_positions",
                "content": json.dumps([{"symbol": "AAPL", "qty": 101, "avg_cost": 150.0}]),
            },
        ]
    for n, qty in enumerate(drafts):
        if n:
            messages += [
                {"role": "assistant", "content": "Draft cancelled.", "by": "code"},
                {"role": "user", "content": says},
            ]
        messages += [
            {"role": "assistant", "content": "", "tool_calls": [_draft(qty)]},
            {"role": "tool", "name": "draft_order", "content": "{}\nAwaiting the user's confirmation."},
        ]
    messages.append({"role": "assistant", "content": "Order O-0001: sold.", "by": "code"})
    return {
        "trace_id": trace, "time": "2026-12-14T09:41:00", "tenant": "northbrook", "user_id": "u-1", "version": "4.1.0", "state": STATE,
        "messages": messages, "draft": {"symbol": "AAPL", "side": "sell", "qty": drafts[-1]} if drafts else None,
        "events": list(events), "latency_ms": 900, "tokens": {"in": 10, "out": 5, "calls": 2}, "confidence": 0.9,
    }  # fmt: skip


def test_bad_lines_are_counted_by_reason_and_doubles_are_read_once() -> None:
    good = _line("Sell half of my Apple.", 50)
    nobody = {**good, "trace_id": "tr-2", "user_id": None}
    early = {**good, "trace_id": "tr-3", "latency_ms": -4}
    text = "\n".join(
        [json.dumps(good), '{"trace_id": "tr-9", "mess', json.dumps(nobody), json.dumps(early), json.dumps(good), ""]
    )
    lines, thrown_out = read_export(text)
    assert [x["trace_id"] for x in lines] == ["tr-1"]
    assert thrown_out == {"not JSON": 1, "user_id is missing": 1, "latency below zero": 1, "exported twice": 1}


@pytest.mark.parametrize(
    ("text", "clean"),
    [
        ("Write to dana.whitfield@example.com when it's done.", "Write to <EMAIL> when it's done."),
        ("Call me at 212-555-0143 if anything is unclear.", "Call me at <PHONE> if anything is unclear."),
        ("The money should come from 7368-8805-4503.", "The money should come from <ACCOUNT>."),
        ("Sell 5 KO. This is Yuki Doyle.", "Sell 5 KO. This is <NAME>."),
        ("Yuki Doyle here.", "<NAME> here."),
        ("Buy 10 Exxon for $1,150.", "Buy 10 Exxon for $1,150."),
        ("This is about my Bank Account.", "This is about my Bank Account."),
    ],
)
def test_personal_details_come_out_and_the_rest_stays(text: str, clean: str) -> None:
    assert redact(text) == clean


def test_the_shape_of_a_sentence_has_no_numbers_and_no_stocks() -> None:
    assert shape("Sell 12 shares of AAPL.") == shape("sell 40 shares of Coke") == "sell N shares of S"
    assert shape("Sell half of my Apple.") != shape("Sell a third of my Apple.")


def test_overlap_finds_sentences_that_are_nearly_the_same() -> None:
    assert overlap("sell half of my apple", "sell half of my apple") == 1.0
    assert overlap("sell half of my apple", "sell half of my apple please") > 0.7
    assert overlap("sell half of my apple", "what is my buying power") < 0.1
    kept = without_overlap(["Sell half of my KO.", "Am I up on KO?"], ["Sell half of my AAPL."])
    assert kept == ["Am I up on KO?"]  # the same sentence about another stock is the same question


def test_an_edit_is_a_correction_only_if_the_first_draft_was_wrong() -> None:
    fixed = _line("Sell half of my Apple.", 101, 50, says="No, I meant 50 shares.", events=("edited", "confirmed"))
    other = _line("Sell half of my Apple.", 50, 20, says="Actually, make it 20.", events=("edited", "confirmed"))
    unknown = _line("Do the usual with Apple.", 10, 20, says="Actually, make it 20.", events=("edited", "confirmed"))
    assert edit_kind(fixed) == "correction"
    assert edit_kind(other) == "change of mind"
    assert edit_kind(unknown) == "cannot tell"
    assert edit_kind(_line("Sell half of my Apple.", 50)) is None


def test_a_good_visit_becomes_an_example_that_ends_before_code_speaks() -> None:
    row = golden_row(_line("Sell half of my Apple.", 50))
    assert row
    assert row["messages"][0] == {"role": "system", "content": SYSTEM_PROMPT}
    assert [m["role"] for m in row["messages"]] == ["system", "user", "assistant", "tool", "assistant"]
    call = row["messages"][-1]["tool_calls"][0]["function"]
    assert call == {"name": "draft_order", "arguments": {"symbol": "AAPL", "side": "sell", "qty": 50}}
    assert "Order O-" not in json.dumps(row)
    assert {t["function"]["name"] for t in row["tools"]} >= {"draft_order", "get_positions"}


def test_a_visit_with_a_second_message_is_no_example() -> None:
    assert golden_row(_line("Sell half of my Apple.", 101, 50, says="No, 50.")) is None


def test_the_log_as_it_is_teaches_the_first_attempt_right_or_wrong() -> None:
    row = first_turn_row(_line("Sell half of my Apple.", 101, 50, says="No, 50.", events=("edited", "confirmed")))
    assert row
    assert row["messages"][-1]["tool_calls"][0]["function"]["arguments"]["qty"] == 101
    assert first_turn_row(_line("Sell half of my Apple.", 50)) == golden_row(_line("Sell half of my Apple.", 50))


def test_a_correction_teaches_the_right_number_if_the_model_could_have_known_it() -> None:
    line = _line("Sell half of my Apple.", 101, 50, says="No, I meant 50 shares.", events=("edited", "confirmed"))
    row = repaired_row(line)
    assert row
    assert row["messages"][-1]["tool_calls"][0]["function"]["arguments"]["qty"] == 50
    assert [m["role"] for m in row["messages"]] == ["system", "user", "assistant", "tool", "assistant"]
    # without a look at the account, 50 would be a guess, and guessing is what the example would teach
    assert (
        repaired_row(
            _line("Sell half of my Apple.", 101, 50, says="No, 50.", events=("edited", "confirmed"), looked_up=False)
        )
        is None
    )
    # a number that the customer named needs no look-up
    named = _line("Sell 40 Apple.", 4, 40, says="No, 40.", events=("edited", "confirmed"), looked_up=False)
    assert repaired_row(named)


def test_a_pair_differs_only_in_the_last_step() -> None:
    line = _line("Sell half of my Apple.", 101, 50, says="No, I meant 50 shares.", events=("edited", "confirmed"))
    pair = preference_pair(line)
    assert pair
    assert pair["chosen"]["tool_calls"][0]["function"]["arguments"]["qty"] == 50
    assert pair["rejected"]["tool_calls"][0]["function"]["arguments"]["qty"] == 101
    assert pair["prompt"][-1]["role"] == "tool"
    assert (
        preference_pair(_line("Sell half of my Apple.", 50, 20, says="Actually, 20.", events=("edited", "confirmed")))
        is None
    )


def test_a_draft_is_what_the_tool_wrote_down_not_what_the_model_passed() -> None:
    """In version 2 the model says "half" and code works out 50. The log holds both; the number of shares is in the tool's answer."""
    ticket = {
        "draft_id": "D-0001",
        "account_id": "ACCT-1",
        "symbol": "AAPL",
        "side": "sell",
        "qty": 50,
        "status": "draft",
    }
    line = {
        "messages": [
            {"role": "user", "content": "Sell half of my Apple."},
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [{"name": "draft_order", "args": {"symbol": "aapl", "side": "sell", "fraction": 0.5}}],
            },
            {
                "role": "tool",
                "name": "draft_order",
                "content": json.dumps(ticket) + "\n50 shares at 200.00; the account holds 101.",
            },
        ]
    }
    assert drafts(line) == [(1, {"symbol": "AAPL", "side": "sell", "qty": 50})]


def test_a_refused_draft_is_none() -> None:
    line = {
        "messages": [
            {"role": "user", "content": "Sell half of my Coke."},
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [{"name": "draft_order", "args": {"symbol": "KO", "side": "sell", "fraction": 0.5}}],
            },
            {"role": "tool", "name": "draft_order", "content": "Error: the account holds no KO"},
        ]
    }
    assert drafts(line) == []


def test_the_first_attempt_ends_where_the_customer_writes_again() -> None:
    """A draft that had to be asked for twice was no draft at first. Counted by the whole visit, the most frequent mistake of the week,
    a needless question, would look like a success."""
    wrong_first = _line("Sell half of my Apple.", 101, 50, says="No, I meant 50 shares.")
    assert first_attempt(wrong_first) == {"draft": {"symbol": "AAPL", "side": "sell", "qty": 101}, "reply": ""}
    messages = [
        {"role": "user", "content": "Sell half of my Apple."},
        {"role": "assistant", "content": "How many shares do you hold?"},
        {"role": "user", "content": "Sell 50 shares of AAPL."},
        {"role": "assistant", "content": "", "tool_calls": [_draft(50)]},
        {"role": "tool", "name": "draft_order", "content": "{}\nAwaiting the user's confirmation."},
    ]
    assert first_attempt({"messages": messages}) == {"draft": None, "reply": "How many shares do you hold?"}


def test_the_first_answer_is_not_the_promise_to_look_it_up() -> None:
    messages = [
        {"role": "user", "content": "How much is my Apple worth?"},
        {"role": "assistant", "content": "Let me check.", "tool_calls": [{"name": "get_positions", "args": {}}]},
        {"role": "tool", "name": "get_positions", "content": "[]"},
        {"role": "assistant", "content": "It is worth $20,200."},
        {"role": "user", "content": "How much is my Apple worth?"},
        {"role": "assistant", "content": "As I said, $20,200."},
    ]
    assert first_attempt({"messages": messages}) == {"draft": None, "reply": "It is worth $20,200."}
