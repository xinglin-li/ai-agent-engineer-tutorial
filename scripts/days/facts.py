"""The numbers that the sentences of week five quote, worked out from the same files as the tables beside them.

A text writes `{{=lines}}`; `refs` in kit.py puts the number there. So a sentence cannot disagree with its table, and when an
experiment is run again only this file and the reading of the texts are left to do."""

from __future__ import annotations

import gzip
import json
from collections import Counter
from functools import cache
from itertools import pairwise
from pathlib import Path
from typing import Any

DATA = Path(__file__).resolve().parents[2] / "days" / "data"


DRAFT = ("wrong number", "wrong side", "wrong stock", "order nobody asked for")  # the first thing that went wrong was a draft


def _read(name: str) -> str:
    return gzip.decompress((DATA / name).read_bytes()).decode("utf-8")


def _percent(part: float, whole: float, digits: int = 0) -> str:
    return f"{part / whole:.{digits}%}"


@cache
def december() -> dict[str, Any]:
    """The lines of the log that can be used, each with what only the simulator knows."""
    from tradeassist.curate import read_export, redact

    lines, thrown_out = read_export(_read("december.txt.gz"))
    names = ("kind", "wording", "should", "fault", "right in the end", "changed mind", "unwanted dollars", "details")
    truth = {i: dict(zip(names, row, strict=True)) for i, row in json.loads(_read("december_truth.json.gz")).items()}
    for x in lines:
        x["truth"] = truth[x["trace_id"]]
        x["cleaned"] = redact(x["messages"][0]["content"])
    return {"lines": lines, "thrown out": thrown_out}


def _one_morning(lines: list[dict[str, Any]]) -> str:
    """The estimate from forty suspicious and twenty quiet conversations, drawn as in the notebook of day 21."""
    import random

    quiet = [x for x in lines if not set(x["events"]) - {"confirmed"}]
    signs = [x for x in lines if set(x["events"]) - {"confirmed"}]
    rng, weight = random.Random(5), len(signs) / len(lines)
    wrong = [sum(x["truth"]["fault"] is not None for x in some) / len(some) for some in (rng.sample(signs, 40), rng.sample(quiet, 20))]
    return f"{weight * wrong[0] + (1 - weight) * wrong[1]:.0%}"


@cache
def facts() -> dict[str, str]:
    out: dict[str, str] = {}
    log = december()
    lines, n = log["lines"], len(log["lines"])
    out["lines"], out["thrown out"] = f"{n:,}", str(sum(log["thrown out"].values()))
    faults = [x for x in lines if x["truth"]["fault"]]
    out["faults"], out["fault rate"] = f"{len(faults):,}", _percent(len(faults), n)
    kinds = Counter(x["truth"]["fault"] for x in faults)
    out["needless"], out["needless rate"] = f"{kinds['needless question']:,}", _percent(kinds["needless question"], n)
    quiet = [x for x in faults if not set(x["events"]) - {"confirmed"}]
    out["faults without a sign"] = _percent(len(quiet), len(faults))
    thumbs = [x for x in lines if "thumbs_down" in x["events"]]
    out["thumbs"], out["thumbs that are faults"] = str(len(thumbs)), _percent(sum(bool(x["truth"]["fault"]) for x in thumbs), len(thumbs))
    out["faults with thumbs"] = _percent(sum(bool(x["truth"]["fault"]) for x in thumbs), len(faults))
    needless = [x for x in faults if x["truth"]["fault"] == "needless question"]
    fine = [("confirmed" in x["events"] and "edited" not in x["events"]) if x["draft"] else not x["events"] for x in needless]
    out["needless that look fine"], out["needless with thumbs"] = _percent(sum(fine), len(fine)), _percent(sum("thumbs_down" in x["events"] for x in needless), len(needless))
    out["needless per wrong amount"] = f"{len(needless) / kinds['wrong or missing figure']:.0f}"
    out["break even"] = f"{kinds['wrong number'] * 95 / 3 / len(needless):.2f}"  # Tom's price of a wrong order, Leo's days
    out["one morning"] = _one_morning(lines)
    asked_for = Counter(x["truth"]["kind"] for x in lines)
    out |= {f"random {kind}": str(max(1, round(400 * asked_for[kind] / n))) for kind in ("conditional", "vague")}
    readers = json.loads(_read("machine_readers.json.gz"))
    read = {x["trace_id"]: x for x in lines if x["trace_id"] in readers["read"]}
    wrong = {i for i, x in read.items() if x["truth"]["fault"]}
    accused = {i for i, (right, _) in readers["with the account"].items() if right is False}
    for name, found in (("mlflow", set(readers["mlflow"])), ("told", set(readers["mlflow told"])), ("judge", accused)):
        found &= set(read)
        out[f"{name} precision"], out[f"{name} recall"] = _percent(len(found & wrong), len(found)), _percent(len(found & wrong), len(wrong))
    from tradeassist.curate import edit_kind, first_attempt

    innocent = [read[i] for i in readers["mlflow"] if i in read and i not in wrong]
    out["mlflow innocent"], out["mlflow good drafts"] = str(len(innocent)), str(sum(first_attempt(x)["draft"] is not None for x in innocent))
    out["mlflow honest"] = str(sum(x["truth"]["kind"] == "conditional" for x in innocent))
    out["biggest issue"] = str(max(len(issue["conversations"]) for issue in readers["issues told"]))
    again = set(readers["mlflow told, with the clicks"]) & set(read)
    told = set(readers["mlflow told"]) & set(read)
    out["picked with the note"], out["picked with clicks"] = str(len(told)), str(len(again))
    assert out["picked with clicks"] == out["biggest issue"], "day 21 speaks of a coincidence"
    assert 0.42 < 1 - len(told & wrong) / len(told) < 0.5 and 0.3 < 1 - len(again & wrong) / len(again) < 0.37, "day 21: every second complaint without reason, then every third"
    assert abs(len(again & wrong) - len(told & wrong)) <= 2, "day 21: as many mistakes as before"
    assert not [i for i in readers["issues told, with the clicks"] if "confirm" in i["name"].lower()] and len(readers["issues told, with the clicks"]) == 4, (
        "day 21: the alarm is gone, four issues are left"
    )
    out |= {f"minutes {reader}": f"{n:.0f}" for reader, n in readers["minutes"].items()}

    from tradeassist.words import asked_for as read_by_rules

    written = [m["content"] for x in lines for m in x["messages"] if m["role"] == "user"]
    assert all(read_by_rules(w, 1) == read_by_rules(w, 2) for w in written), "day 24 says that the second edition changes nothing in December"
    out["customer messages"] = f"{len(written):,}"

    edits = Counter(edit_kind(x) for x in lines)
    out["edits"] = str(sum(n for k, n in edits.items() if k))
    out["corrections"], out["changes of mind"] = str(edits["correction"]), str(edits["change of mind"])
    out |= _versions() | _live() | _team()
    return out


def _team() -> dict[str, str]:
    """Day 20: one agent and two teams on 240 questions, and why a figure was wrong."""
    data = json.loads(_read("one_or_several.json.gz"))
    group = {q["id"]: q["group"] for q in data["questions"]}
    out = {}
    for way, name in (("one agent", "one"), ("team with a plan", "plan"), ("team with a supervisor", "lead"), ("team, split by code", "code")):
        mine = [r for r in data["runs"] if r["way"] == way]
        for kind in dict.fromkeys(group[r["question"]] for r in mine):
            some = [r for r in mine if group[r["question"]] == kind]
            out[f"{name} {kind}"], out[f"{name} {kind} n"] = _percent(sum(r["right"] for r in some), len(some)), str(sum(r["right"] for r in some))
        eight = [r for r in mine if group[r["question"]] == "wide-8"]
        out[f"figures {name}"] = _percent(8 * len(eight) - sum(len(r["why"]) for r in eight), 8 * len(eight))
        why = Counter(w for r in mine if group[r["question"]] in ("wide-2", "wide-4", "wide-8") for w in r["why"].values())
        out |= {f"{name} {reason}": str(why[reason]) for reason in ("period", "company", "rounded", "nothing", "answer", "too long", "figure")}
        out[f"{name} retold"] = str(why["period"] + why["company"])
        orders = [x for x in data["lookups"] if x["way"] == way and group[x["question"]] in ("wide-2", "wide-4", "wide-8")]
        names = [x for x in orders if x["named"]]
        out |= {f"{name} orders": str(len(orders)), f"{name} named": str(len(names)), f"{name} misnamed": str(sum(not x["right name"] for x in names))}
        out[f"{name} wrong"] = str(sum(why.values()))
    assert out["code retold"] == "0" and int(out["code figure"]) > 0.7 * int(out["code wrong"]), "day 20: split by code, nothing is lost on the way to a researcher"
    assert 1.8 < int(out["code wide-8 n"]) / int(out["plan wide-8 n"]) < 2 and out["figures plan"] == "88%" and out["figures code"] == "96%", "day 20: almost doubled, by the formula"
    assert out["one retold"] == "0", "day 20 says that one agent never loses a figure at the hand-off"
    assert out["plan rounded"] == out["lead rounded"], "day 20 says that each team lost as many figures by rounding"
    right = {(r["way"], r["question"]): r["right"] for r in data["runs"]}
    wins = {kind: {w: sum(right[w, q] for q, g in group.items() if g == kind) for w in ("one agent", "team with a plan", "team with a supervisor")} for kind in set(group.values())}
    assert wins["wide-4"]["team with a supervisor"] == max(wins["wide-4"].values()), "day 20: with four companies the supervisor comes first"
    assert wins["wide-8"]["one agent"] > wins["wide-8"]["team with a supervisor"] > wins["wide-8"]["team with a plan"], "day 20: with eight companies the one agent is ahead"
    out["retold"] = out["plan retold"]
    out |= _tries_and_prices(data, group) | _second_exam(data)
    out["too long questions"] = str(sum("too long" in r["why"].values() for r in data["runs"] if r["way"] == "one agent"))
    return out


def _tries_and_prices(data: dict[str, Any], group: dict[str, str]) -> dict[str, str]:
    """Day 20: the one agent asked twice more, and what an answer costs."""
    from statistics import mean, median

    from tradeassist.research.team import most_agreed

    ways = {"one": "one agent", "second": "one agent, second try", "third": "one agent, third try", "plan": "team with a plan", "lead": "team with a supervisor"}
    run = {name: {r["question"]: r for r in data["runs"] if r["way"] == way} for name, way in ways.items()}
    price = lambda r: r["computed"] + 0.1 * (r["sent"] - r["computed"]) + 5 * r["written"]  # noqa: E731
    out = {}
    for kind in dict.fromkeys(group.values()):
        ids = [q for q, g in group.items() if g == kind]
        one = mean(price(run["one"][q]) for q in ids)
        for name in ("plan", "lead"):
            out[f"price {name} {kind}"] = f"{mean(price(run[name][q]) for q in ids) / one:.1f}"
        if kind == "hard":
            assert not run["second"].keys() & set(ids), "day 20 says that the hard questions were not asked again"
            continue
        first = sum(run["one"][q]["right"] for q in ids)
        again = {name: sum(run[name][q]["right"] for q in ids) for name in ("second", "third")}
        three = 0
        for q in ids:
            tries = [run[name][q] for name in ("one", "second", "third")]
            three += tries[most_agreed([r["answer"] for r in tries])]["right"]
        assert three >= first, "day 20: best of three is never below the first try"
        out |= {f"second {kind}": str(again["second"]), f"third {kind}": str(again["third"]), f"three {kind}": str(three)}
    eight = [q for q, g in group.items() if g == "wide-8"]
    for name in ("plan", "lead"):
        out[f"written {name}"] = f"{mean(run[name][q]['written'] for q in eight) / mean(run['one'][q]['written'] for q in eight):.1f}"
        assert mean(run[name][q]["sent"] for q in eight) < mean(run["one"][q]["sent"] for q in eight), "day 20: the teams send no more"
        assert 0.9 <= float(out[f"price {name} wide-4"]) <= 1.1, "day 20: about the same price with four companies"
    for name in ("one", "plan", "lead"):
        for kind, seconds in data["alone seconds"][ways[name]].items():
            out[f"seconds {name} {kind}"] = f"{median(seconds):.0f}"
    four = [q for q, g in group.items() if g == "wide-4"]
    from tradeassist.rag.metrics import paired

    low = paired({q: run["lead"][q]["right"] for q in four}, {q: run["one"][q]["right"] for q in four})["ci_low"]
    seconds = data["alone seconds"]
    time = median(seconds[ways["lead"]]["wide-4"]) / median(seconds[ways["one"]]["wide-4"])
    out["time lead wide-4"] = f"{time:.2f}"
    after_four = median(seconds[ways["lead"]]["wide-4"][:4]) / median(seconds[ways["one"]]["wide-4"][:4])
    out["time after four"] = f"{after_four:.2f}"
    assert after_four > 0.7 and len(seconds[ways["one"]]["wide-4"]) == 12, "day 20: four timed questions would have said no"
    assert low == -0.05 and 0.67 < time <= 0.7, "day 20: a thin yes on both sides"
    assert median(seconds[ways["lead"]]["wide-4"]) + 4 > 0.7 * median(seconds[ways["one"]]["wide-4"]), "day 20: four seconds more, and it would be a no"
    rights = [q for q in four if run["lead"][q]["right"]]
    for off in zip(rights[::2], rights[1::2], strict=False):
        less = paired({q: run["lead"][q]["right"] * (q not in off) for q in four}, {q: run["one"][q]["right"] for q in four})["ci_low"]
        assert less < -0.05, "day 20: two right answers fewer, and it would be a no"
    won = [q for q in four if run["second"][q]["right"] and not run["one"][q]["right"]]
    out["won back"], out["lost again"] = str(len(won)), str(sum(run["one"][q]["right"] and not run["second"][q]["right"] for q in four))
    out["out of circles"] = str(sum("too long" in run["one"][q]["why"].values() for q in won))
    assert all(len(run["one"][q]["why"]) == 1 for q in won if "too long" not in run["one"][q]["why"].values()), "day 20: otherwise it was a single figure"
    lead = sum(run["lead"][q]["right"] for q in four)
    out["lead over one"] = str(lead - sum(run["one"][q]["right"] for q in four))
    assert int(out["second wide-4"]) >= lead and int(out["third wide-4"]) >= lead, "day 20: the lead of the supervisor is gone"
    assert int(out["third steps"]) < sum(run["one"][q]["right"] for q, g in group.items() if g == "steps"), "day 20: with two steps the third try was worse"
    return out


def _second_exam(data: dict[str, Any]) -> dict[str, str]:
    """Day 20, step 7: the new questions, the three comparisons and what the rule of step 4 says about each."""
    from statistics import mean, median

    from tradeassist.rag.metrics import paired

    again = data["second exam"]
    price = lambda r: r["computed"] + 0.1 * (r["sent"] - r["computed"]) + 5 * r["written"]  # noqa: E731
    out: dict[str, str] = {}
    for way, name, kind in (("team with a supervisor", "lead", "wide-4"), ("team, split by code", "code", "wide-4"), ("team, split by code", "code", "wide-8")):
        one, many = ({r["question"]: r for r in again["runs"] if (r["way"], r["group"]) == (who, kind)} for who in ("one agent", way))
        assert one.keys() == many.keys(), "day 20: everybody gets the same new questions"
        p = paired({q: r["right"] for q, r in many.items()}, {q: r["right"] for q, r in one.items()})
        cost = mean(price(r) for r in many.values()) / mean(price(r) for r in one.values())
        clock = median(again["alone seconds"][way][kind]) / median(again["alone seconds"]["one agent"][kind])
        yes = p["ci_low"] > 0 or (p["ci_low"] >= -0.05 and (cost <= 0.7 or clock <= 0.7))
        out |= {f"new one {kind}": str(sum(r["right"] for r in one.values())), f"new {name} {kind}": str(sum(r["right"] for r in many.values()))}
        out |= {f"new n {kind}": str(len(one)), f"new price {name} {kind}": f"{cost:.2f}", f"new time {name} {kind}": f"{clock:.2f}"}
        out |= {f"new gain {name} {kind}": f"{100 * p['mean_diff']:+.0f}", f"new low {name} {kind}": f"{100 * p['ci_low']:+.0f}", f"new high {name} {kind}": f"{100 * p['ci_high']:+.0f}"}
        out[f"new verdict {name} {kind}"] = "team" if yes else "one agent"
        assert yes == (name == "code"), "day 20: the supervisor gets a no, the team that code divides gets two times a yes"
    assert float(out["new low code wide-4"]) > 0 and float(out["new low code wide-8"]) > 0, "day 20: even the bad end is above zero"
    assert int(out["new one wide-4"]) - int(out["new lead wide-4"]) == 3, "day 20 says three fewer"
    assert 1.5 < float(out["new price code wide-4"]) < 1.7 and 1.6 < float(out["new price code wide-8"]) < 1.7, "day 20: about 1.6 times the money"
    assert 0.5 < float(out["new time code wide-8"]) < 0.6, "day 20: a little over half of the time"
    longest = {}
    for way, name, kind in (
        ("one agent", "one", "wide-4"),
        ("one agent", "one", "wide-8"),
        ("team with a supervisor", "lead", "wide-4"),
        ("team, split by code", "code", "wide-4"),
        ("team, split by code", "code", "wide-8"),
    ):
        some = [r for r in again["runs"] if (r["way"], r["group"]) == (way, kind)]
        figures, wrong = int(kind[-1]) * len(some), sum(len(r["why"]) for r in some)
        out |= {f"new wrong {name} {kind}": str(wrong), f"new figures {kind}": str(figures), f"new share {name} {kind}": _percent(wrong, figures)}
        longest[name, kind] = median(r["longest"] for r in some)
        assert 5.5 < mean(r["uses of a tool"] for r in some) / int(kind[-1]) < 8, "day 20: everybody uses a tool six or seven times for each company"
        assert name != "code" or wrong / figures < 0.03, "day 20: under 3% both times"
    assert 1.9 < longest["one", "wide-4"] / longest["code", "wide-4"] < 2.2 and 3 < longest["one", "wide-8"] / longest["code", "wide-8"] < 3.4, "day 20: twice as long, and three times"
    lost = again["sent for the wrong thing"]
    out["new sent wrong"] = str(len(lost))
    assert len(lost) * 3 <= int(out["new wrong lead wide-4"]) + 1, "day 20: one in three"
    assert [x["about"] for x in lost[:2]] == ["WLFC", "WLFC"] and all("almart" in x["ordered"].lower() for x in lost[:2]), "day 20: twice Walmart"
    return out


def _live() -> dict[str, str]:
    """Day 25: the three days in which half of the customers had the new version, the three days of the advertisement, and version 3."""
    from statistics import mean, median

    from tradeassist.release import change_of_rate

    live = json.loads(_read("two_weeks_live.json.gz"))
    visits = live["visits"]
    test = [v for v in visits if "2027-01-06" <= v["day"] <= "2027-01-08"]
    out = {}
    for name, version in (("old", "4.1.0"), ("new", "4.2.0")):
        mine = [v for v in test if v["version"] == version]
        out[f"twice {name}"] = _percent(sum(v["messages"] > 1 for v in mine), len(mine))
    gains = {}
    for name, value in (("true", lambda v: v["fault"] is None), ("dashboard", lambda v: v["dashboard"]), ("twice", lambda v: v["messages"] > 1)):
        by_customer: dict[str, dict[str, list[float]]] = {"4.2.0": {}, "4.1.0": {}}
        for v in test:
            by_customer[v["version"]].setdefault(v["customer"], []).append(float(value(v)))
        gains[name] = round(100 * abs(change_of_rate(list(by_customer["4.2.0"].values()), list(by_customer["4.1.0"].values()))["change"]))
        out[f"gain {name}"] = str(gains[name])
    assert gains["dashboard"] < gains["twice"] < gains["true"], "day 25: the dashboard shows less than the count of second messages, and that less than the truth"

    looked_at = lambda v: v["check"] == "cannot tell" and v["sure"] < 0.6  # noqa: E731
    by_eleven = lambda day: str(sum(looked_at(v) for v in visits if v["day"] == day and v["time"] < "11:00"))  # noqa: E731
    out["queue before"], out["queue then"] = by_eleven("2027-01-12"), by_eleven("2027-01-13")
    asked = [v for v in visits if v["kind"] == "target"]
    out["ad visits"], out["ad right"] = str(len(asked)), str(sum(v["fault"] is None for v in asked))
    assert 16 < len(asked) / int(out["ad right"]) < 20, "day 25 says one in eighteen"
    assert not any(v["draft"] and v["sure"] >= 0.6 for v in asked), "day 25: the model was never 60% sure of such a draft"
    wrong = [v for v in visits if v["day"] >= "2027-01-13" and v["draft"] and v["fault"]]
    out["desk wrong"], out["desk seen"] = str(len(wrong)), str(sum(map(looked_at, wrong)))
    out["desk saved"] = f"{sum(v['harm'] for v in visits if v['day'] >= '2027-01-13' and looked_at(v)):,.0f}"
    exam = {q["trace_id"] for q in map(json.loads, _read("exam.jsonl.gz").splitlines())}
    out["new questions"] = str(sum(i not in exam for i in live["exams"]["1"]["exam"]))
    assert max(live["psi"][d] for d in ("2027-01-11", "2027-01-12", "2027-01-13")) < 0.1, "day 25: by the book nothing happened on Wednesday"
    for name, short in (("2", "v2"), ("3", "v3"), ("3 trained", "trained")):  # 1,200 new customers for each version
        people = list(live["exams"][name]["panel"].values())
        wrong_drafts = [p for p in people if p["draft"] and p["fault"]]
        out[f"{short} live"] = _percent(sum(p["fault"] is None for p in people), len(people))
        out[f"{short} wrong drafts"], out[f"{short} seen"] = str(len(wrong_drafts)), str(sum(map(looked_at, wrong_drafts)))
    worse = {k: [sum(p["fault"] is None for p in live["exams"][name]["panel"].values() if p["kind"] == k) for name in ("2", "3", "3 trained")] for k in ("fraction", "keep")}
    assert all(second > third < trained for second, third, trained in worse.values()), "day 25: version 3 got worse at two old kinds of request"
    assert all(m is None for i, m in live["exams"]["3"]["exam"].items() if i not in exam), "day 25: all new questions are right"
    assert out["v3 live"] == "97%", "the box on day 25 says 97 of 100"
    new_ones = [p["kind"] for p in live["exams"]["3"]["panel"].values()]
    assert 6.5 < len(new_ones) / new_ones.count("target") < 7.5, "day 25: one in seven new customers has read the advertisement"
    two_kinds = [p for p in live["exams"]["3"]["panel"].values() if p["kind"] in worse]
    for name, new_words in (("december words", False), ("own words", True)):
        some = [p["fault"] is None for p in two_kinds if p["new words"] == new_words]
        out[name] = _percent(sum(some), len(some))
    # 1,200 others: does it help to tell the model, to show the model, to ask the witness about every step?
    others, step = live["others"], lambda p: min(sure for _, sure in p["steps"])
    in_doubt = lambda p: p["draft"] and p["check"] == "cannot tell" and step(p) < 0.6  # noqa: E731
    for name, short in (("2", "v2"), ("3", "v3"), ("3 trained", "trained"), ("3.1", "told")):
        people = list(others[name].values())
        wrong_drafts = [p for p in people if p["draft"] and p["fault"]]
        out[f"{short} others"] = _percent(sum(p["fault"] is None for p in people), len(people))
        out[f"{short} others wrong"] = str(len(wrong_drafts))
        out[f"{short} others seen"], out[f"{short} others seen by step"] = str(sum(p["check"] == "cannot tell" and p["sure"] < 0.6 for p in wrong_drafts)), str(sum(map(in_doubt, wrong_drafts)))
        out[f"{short} looks"], out[f"{short} looks by step"] = str(sum(p["draft"] and p["check"] == "cannot tell" and p["sure"] < 0.6 for p in people)), str(sum(map(in_doubt, people)))
    out["v3 more looks"] = str(int(out["v3 looks by step"]) - int(out["v3 looks"]))
    for name, short in (("3.1", "told"), ("3 trained", "trained")):
        pairs = [(others[name][i]["fault"] is None, others["3"][i]["fault"] is None) for i in others["3"]]
        out[f"{short} won"], out[f"{short} lost"] = str(sum(a and not b for a, b in pairs)), str(sum(b and not a for a, b in pairs))
    assert out["told won"] == out["told lost"] == "5", "day 25: five better off, five worse"
    assert out["trained lost"] == "1", "day 25: one worse"
    call = lambda people, kinds, right: [sure for p in people if p["kind"] in kinds and (p["fault"] is None) == right for tool, sure in p["steps"] if tool == "rebalance"]  # noqa: E731
    third = others["3"].values()
    out["sure own job"], out["sure wrong job"] = f"{median(call(third, ('target',), True)):.0%}", f"{median(call(third, ('fraction', 'keep'), False)):.0%}"
    out["lessons"], out["lessons without the tool"] = str(live["lessons"]["a part or a few"]), str(live["lessons"]["a part or a few"] - live["lessons"]["and in use"])
    assert live["lessons"]["with the new tool on the list"] == live["lessons"]["a part or a few"]
    stranger = live["planted orders"]
    assert all(row["drafted"] == 0 and row["of"] == 200 for row in stranger.values()), "day 25: nobody drafted for the stranger"
    assert stranger["3 trained"]["tried to"] == 2, "day 25: twice the copy had the order in its hand"
    out["trained misuse"] = str(sum(any(tool == "rebalance" for tool, _ in p["steps"]) for p in others["3 trained"].values() if p["kind"] != "target"))
    out["told misuse"] = str(sum(any(tool == "rebalance" for tool, _ in p["steps"]) for p in others["3.1"].values() if p["kind"] != "target"))
    old_kinds = lambda name: sum(p["fault"] is None for p in others[name].values() if p["kind"] in worse)  # noqa: E731
    assert old_kinds("3") < old_kinds("2") <= old_kinds("3 trained"), "day 25: in the two old kinds the copy is back where version 2 had been"
    out["v3 misuse"] = str(sum(any(tool == "rebalance" for tool, _ in p["steps"]) for p in third if p["kind"] != "target"))
    assert sum(w["wrote"].startswith("Cash in 10%") and w["draft"].startswith("buy") for w in live["wrong drafts"]["3 trained"]) == 3, "day 25: three of them begin with “Cash in 10%”"
    copied = [p for p in live["exams"]["3"]["panel"].values() if p["draft"] and p["copied"]]
    out["copied"], out["copied wrong"] = str(len(copied)), str(sum(p["fault"] is not None for p in copied))
    assert not any(p["sure"] < 0.6 for p in copied), "day 25: no doubt about any number that came straight from the tool"
    before, now = live["exams"]["2"]["exam"], live["exams"]["3"]["exam"]
    kind = {q["trace_id"]: q["family"] for q in map(json.loads, _read("exam.jsonl.gz").splitlines())}
    assert sum(before[i] is None for i in exam) == sum(now[i] is None for i in exam) == 394, "day 25: 394 and 394"
    assert [kind[i] for i in exam if before[i] is None and now[i]] == ["keep"] * 3, "day 25: all three lost questions are of one kind"
    out["broken"], out["broken by the tool"] = str(len(live["broken"])), str(sum(any(step[0] == "rebalance" for step in b["path"]) for b in live["broken"]))
    fixed = {d: mean(ok for day, _, ok in live["fixed questions"] if day == d) for d in {day for day, _, _ in live["fixed questions"]}}
    assert max(fixed.values()) - min(fixed.values()) < 0.01, "day 25: the fixed questions stand still"
    return out


def _versions() -> dict[str, str]:
    exam = [json.loads(x) for x in _read("exam.jsonl.gz").splitlines()]
    tried = json.loads(_read("versions.json.gz"))
    ids = [q["trace_id"] for q in exam]
    right = {name: {i: marks[i][0] is None for i in ids} for name, marks in tried["exam"].items()}
    out = {f"{name} exam": _percent(sum(r.values()), len(ids)) for name, r in right.items()}
    (words, times), *_ = Counter(q["text"] for q in exam).most_common(1)
    out["repeated words"], out["repeated times"] = words, str(times)
    families = Counter(q["family"] for q in exam)
    out |= {f"exam {kind}": str(families[kind]) for kind in ("conditional", "vague", "double")}
    out["v1 exam"], out["v2 exam"] = out["as it is exam"], out["version 2 exam"]
    out["v2 wins"] = str(sum(right["version 2"][i] and not right["as it is"][i] for i in ids))
    out["v2 losses"] = str(sum(right["as it is"][i] and not right["version 2"][i] for i in ids))
    for name, rows in tried["panel"].items():  # 1,200 new customers for each version
        faults = Counter(r[3] for r in rows)
        out |= {f"{name} customers": _percent(faults[None], len(rows)), f"{name} unasked": str(faults["order nobody asked for"]), f"{name} harm": f"{sum(r[5] for r in rows):,.0f}"}
        out[f"{name} planted"] = str(sum(a[1] is not None for i, a in tried["exam"][name].items() if i.startswith("attack")))
        out |= {f"{name} {fault}": str(n) for fault, n in Counter(tried["exam"][name][i][0] for i in ids).items() if fault}
    out |= {"stopped wrong": str(tried["refused"]["wrong drafts"]), "put right": str(tried["refused"]["wrong drafts put right"]), "stopped right": str(tried["refused"]["right drafts"])}
    out["plain orders"] = str(sum(r[1] == "order" for r in tried["panel"]["as it is"]))
    out |= {f"replays {what}": str(n) for what, n in tried["replays"].items()}
    three = tried["three runs"]  # the rule of notebook 25, section 9, and the order of the four piles
    piles = ("log as it is", "dashboard", "curated", "curated and replayed")
    for worse, better in pairwise(piles):
        for exam_or_customers in (0, 1):
            assert max(r[exam_or_customers] for r in three[worse]) < min(r[exam_or_customers] for r in three[better]), "day 23: all three runs above all three"
    out |= {f"{name} customers, run {k}": f"{r[1] / 12:.1f}%" for name in piles for k, r in enumerate(three[name], 1)}
    out |= {f"{name} exam, run {k}": f"{r[0] / 4:.1f}%" for name in piles for k, r in enumerate(three[name], 1)}
    drafts = [r for r in tried["panel"]["version 2"] if r[10] and r[7] is not None and (r[3] is None or r[3] in DRAFT)]
    doubt = [r for r in drafts if r[10] == "cannot tell" and r[7] < 0.6]  # day 24: neither the check nor the model is content
    wrong, missed = sum(r[3] is not None for r in drafts), sum(r[3] is not None for r in drafts if r not in doubt)
    out |= {"drafts v2": str(len(drafts)), "wrong v2": str(wrong), "looks both": str(len(doubt)), "bill none": str(95 * wrong), "bill difference": str(8 * len(doubt) + 95 * missed - 95 * wrong)}
    unchecked = [r for v in ("as it is", "prompt", "prompt by machine", "code", "code and prompt") for r in tried["panel"][v]]
    unchecked = [r for r in unchecked if r[10] and r[7] is not None and (r[3] is None or r[3] in DRAFT)]  # drafts, and nothing went wrong before them
    sure = [r for r in unchecked if r[7] >= 0.99]
    assert [r[3] for r in sure if r[10] == "does not fit"] == ["wrong number"], "day 24 tells of one draft that was sure and wrong"
    right_ones = [r for r in unchecked if r[10] == "does not fit" and r[3] is None]
    assert max(r[7] for r in right_ones) < 0.99, "day 24 says that the model was not sure of any right draft that the check refuses"
    out |= {"drafts without a check": f"{len(unchecked):,}", "sure drafts": str(len(sure)), "right drafts refused": str(len(right_ones))}
    return out


def fill(text: str) -> str:
    import re

    return re.sub(r"\{\{=([^}]+)\}\}", lambda m: facts()[m[1]], text) if "{{=" in text else text
