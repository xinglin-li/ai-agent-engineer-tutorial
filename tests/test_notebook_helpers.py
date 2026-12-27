"""The helpers the notebooks of the days use."""

import gzip
import json
import logging
import os
import sys
from pathlib import Path

import pytest

from tradeassist.notebook import conversation, excerpt, load, mlflow_for_an_hour, quiet, table


@pytest.fixture
def lesson_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    data = tmp_path / "days" / "data"
    data.mkdir(parents=True)
    (data / "one.json").write_text(json.dumps({"a": 1}), encoding="utf-8")
    (data / "rows.jsonl").write_text('{"a": 1}\n\n{"a": "é"}\n', encoding="utf-8")
    (data / "packed.jsonl.gz").write_bytes(gzip.compress(b'{"a": 1}\n{"a": 2}\n'))
    here = tmp_path / "days" / "03_some_lesson"
    here.mkdir()
    monkeypatch.chdir(here)
    return here


def test_load_finds_the_sample_data_from_a_lesson_folder(lesson_folder: Path) -> None:
    assert load("one.json") == {"a": 1}
    assert load("rows.jsonl") == [{"a": 1}, {"a": "é"}]
    assert load("packed.jsonl.gz") == [{"a": 1}, {"a": 2}]


def test_load_says_what_is_there_when_a_name_is_wrong(lesson_folder: Path) -> None:
    with pytest.raises(FileNotFoundError, match=r"one\.json"):
        load("two.json")


def test_load_outside_the_project_says_where_to_start(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    with pytest.raises(FileNotFoundError, match="days/data"):
        load("one.json")


def test_table_escapes_text_and_colors_rows() -> None:
    html = table(["name", "value"], [["<b>", 1], ["ok", 2.5]], ["bad", ""])._repr_html_()
    assert "&lt;b&gt;" in html and "<b>" not in html
    assert "background" not in html  # color is a small dot in front of the row, never a painted row
    assert html.count("🔴") == 1 and html.count("<td") == 6
    assert "2.5" in html


def test_excerpt_shows_the_part_of_a_file_between_two_markers() -> None:
    from tradeassist import graph

    text = excerpt(graph, "def confirm(", "def execute(")
    assert text.startswith("def confirm(state")
    assert "interrupt(" in text and "def execute(" not in text
    assert "\n    answer = " in text  # indented as if the function stood alone


def test_excerpt_also_reads_a_file_that_is_not_a_module(tmp_path: Path) -> None:
    script = tmp_path / "worker.py"
    script.write_text(
        "import os\n\ndef main():\n    def step():\n        return 1\n\n    run(step)\n", encoding="utf-8"
    )
    assert excerpt(script, "def step", "run(") == "def step():\n    return 1"


def test_excerpt_fails_loudly_when_the_code_has_moved() -> None:
    from tradeassist import graph

    with pytest.raises(ValueError, match="no_such_function"):
        excerpt(graph, "def no_such_function(", "def execute(")


def test_conversation_shows_who_wrote_every_message() -> None:
    from langchain_core.messages import AIMessage

    from tradeassist.broker import demo_broker
    from tradeassist.graph import build_graph
    from tradeassist.models import ScriptedChatModel
    from tradeassist.session import confirm, send
    from tradeassist.tools import Context

    draft = {"name": "draft_order", "args": {"symbol": "NVDA", "side": "buy", "qty": 10}, "id": "c1"}
    graph = build_graph(ScriptedChatModel(responses=[AIMessage("", tool_calls=[draft])]))
    alice = Context.open(demo_broker(), "northbrook", "u-alice", "ACCT-1001")
    send(graph, alice, "chat", "Buy 10 NVDA")
    confirm(graph, alice, "chat", approved=True)
    rows = conversation(graph, alice, "chat").rows
    assert [who for who, _ in rows] == ["customer", "model", "tool", "code"]
    assert rows[1][1] == "draft_order(symbol='NVDA', side='buy', qty=10)"
    assert rows[3][1].startswith("Order O-0001: bought 10 NVDA")
    zh = conversation(graph, alice, "chat", names=("客户", "模型", "工具", "代码"))
    assert [row[0] for row in zh.rows] == ["客户", "模型", "工具", "代码"]


def test_quiet_keeps_a_library_silent_but_not_its_mistakes(capsys: pytest.CaptureFixture[str]) -> None:
    with quiet():
        print("a progress bar")
        print("a notice", file=sys.stderr)
        logging.getLogger("mlflow").error("something in the log")
    said = capsys.readouterr()
    assert (said.out, said.err) == ("", "")
    print("after")
    assert capsys.readouterr().out == "after\n"
    with pytest.raises(ValueError, match="this one matters"), quiet():
        raise ValueError("this one matters")


def test_quiet_also_hides_the_progress_bars_that_a_notebook_draws() -> None:
    """In a notebook a bar is no text but a widget, which does not go through stdout."""
    from IPython.core.interactiveshell import InteractiveShell
    from IPython.display import display
    from IPython.utils.capture import capture_output

    InteractiveShell.instance()
    try:
        with capture_output() as seen:
            with quiet():
                display({"text/plain": "Evaluating:   0%"}, raw=True)
            display({"text/plain": "after"}, raw=True)
    finally:
        InteractiveShell.clear_instance()
    assert [o.data["text/plain"] for o in seen.outputs] == ["after"]


def test_mlflow_for_an_hour_keeps_every_question_and_leaves_no_folder_behind(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Left alone, MLflow starts more threads than a SQLite file has connections: 40 of 50 records were lost, with a warning only."""
    from mlflow.genai.scorers import scorer

    monkeypatch.chdir(tmp_path)

    @scorer  # type: ignore[untyped-decorator, unused-ignore]
    def right(outputs: dict[str, str]) -> bool:
        return outputs["said"] == "yes"

    with quiet():
        mlflow = mlflow_for_an_hour("a test")
        runs = []
        for k in (2, 3):
            data = [{"inputs": {"n": n}, "outputs": {"said": "yes" if n % k else "no"}} for n in range(60)]
            runs.append(mlflow.genai.evaluate(data=data, scorers=[right]).run_id)
        result = mlflow.genai.compare_evaluations(baseline_run_id=runs[0], candidate_run_id=runs[1])
        with mlflow.start_run():
            mlflow.log_text("a file", "kept.txt")
    assert int(result.summary()["n_paired"].iloc[0]) == 60
    connections = 15  # that SQLAlchemy opens to a SQLite file
    assert int(os.environ["MLFLOW_GENAI_EVAL_MAX_WORKERS"]) <= connections
    assert list(tmp_path.iterdir()) == []
