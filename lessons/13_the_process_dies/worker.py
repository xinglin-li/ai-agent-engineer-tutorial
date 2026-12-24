"""A job of eight paid steps that saves its progress in a file. Lesson 13 kills it in the middle and starts it again.

    python worker.py MODE FOLDER [die]

MODE is when to save: "sync" (before the next step starts), "async" (while the next step runs) or "exit" (when all is done).
With `die` the process is stopped inside step 6 without any warning, as when a machine disappears.
"""

import os
import sqlite3
import sys
from pathlib import Path
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph


class Progress(TypedDict):
    done: int


def main(mode: str, folder: Path, die: bool) -> None:
    def step(state: Progress) -> Progress:
        number = state["done"] + 1
        if number == 6 and die:
            os._exit(1)  # no error message, no tidying up: the process is simply gone
        with open(folder / "paid.txt", "a") as bill:
            bill.write(f"{number}\n")  # this step has cost money now, whatever happens next
        return {"done": number}

    graph = StateGraph(Progress)
    graph.add_node("step", step)
    graph.add_edge(START, "step")
    graph.add_conditional_edges("step", lambda state: END if state["done"] == 8 else "step")
    job = graph.compile(checkpointer=SqliteSaver(sqlite3.connect(folder / "progress.db", check_same_thread=False)))

    me = {"configurable": {"thread_id": "job-1"}}
    saved = job.get_state(me).values.get("done", 0)  # what the file says; 0 when there is none
    print(f"starting after step {saved}")
    job.invoke(None if saved else {"done": 0}, me, durability=mode)


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]), "die" in sys.argv[3:])
