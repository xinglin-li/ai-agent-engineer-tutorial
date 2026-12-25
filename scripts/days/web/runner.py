"""Runs the cells of a day in the browser the way a notebook does: what is printed, and the value of the last line.

worker.js loads this file into Pyodide and sets `emit(kind, text)`, which hands a piece of output to the page.
"""

import ast
import base64
import importlib.abc
import importlib.machinery
import os
import sys
import traceback
import types
import warnings
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path


class _Paper:
    """Takes the place of the terminal."""

    def write(self, text):
        emit("text", text)  # noqa: F821
        return len(text)

    def flush(self):
        pass

    def isatty(self):
        return False


def show(value):
    """What a notebook shows for a value: a table, a picture, or else its text."""
    if hasattr(value, "_repr_html_") and (page := value._repr_html_()):
        emit("html", page)  # noqa: F821
    else:
        emit("text", repr(value) + "\n")  # noqa: F821


class Image:
    """As much of IPython.display.Image as the days use."""

    def __init__(self, data=None, width=None, **_):
        self.data = Path(data).read_bytes() if isinstance(data, str) else data
        self.width = width

    def _repr_html_(self):
        kind = "png" if self.data[:4] == b"\x89PNG" else "jpeg"
        return f'<img alt="" src="data:image/{kind};base64,{base64.b64encode(self.data).decode()}">'


# ---- Packages that the product imports and that a day does not use ------------------------------------------------------


class _Unused:
    """Stands in for a class or a function that is imported here and never called."""

    def __init__(self, *_, **__):
        pass

    def __call__(self, *args, **__):
        return args[0] if len(args) == 1 and callable(args[0]) else self  # as a decorator it changes nothing

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return _Unused()

    def __mro_entries__(self, bases):
        return (Exception,) if len(bases) == 1 else ()

    def __getitem__(self, _):
        return self

    def __or__(self, _):
        return self

    __ror__ = __or__


class _UnusedModule(types.ModuleType):
    def __init__(self, name):
        super().__init__(name)
        self.__path__ = []  # it can have parts: import langchain_core.messages

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return type(name, (Exception,), {}) if name.endswith(("Error", "Exception")) else _Unused()


class _Finder(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def __init__(self, names):
        self.names = set(names)

    def find_spec(self, name, path=None, target=None):
        return importlib.machinery.ModuleSpec(name, self, is_package=True) if name.split(".")[0] in self.names else None

    def create_module(self, spec):
        return _UnusedModule(spec.name)

    def exec_module(self, module):
        pass


def _do_it_now(self, work, /, *args, **kwargs):
    """A browser page has no second thread. What would run beside the program runs at once, one after the other."""
    done = Future()
    try:
        done.set_result(work(*args, **kwargs))
    except BaseException as error:
        done.set_exception(error)
    return done


# ---- The cells ----------------------------------------------------------------------------------------------------------


def prepare(home, folder, unused):
    sys.path[:0] = [home + "src", home + "scripts/days/web"]  # there: two stand-ins for the days with LangGraph
    sys.meta_path.append(_Finder(unused))
    ThreadPoolExecutor.submit = _do_it_now
    warnings.filterwarnings("ignore", message="Core Pydantic V1")
    os.chdir(folder)
    sys.stdout = sys.stderr = _Paper()
    display = types.ModuleType("IPython.display")
    display.Image, display.display = Image, show
    sys.modules["IPython"], sys.modules["IPython.display"] = types.ModuleType("IPython"), display
    space = {"__name__": "__main__", "display": show}

    def cell(source):
        """True when it failed."""
        try:
            tree = ast.parse(source)
            last = tree.body.pop() if tree.body and isinstance(tree.body[-1], ast.Expr) else None
            exec(compile(tree, "your code", "exec"), space)
            if last is not None and not source.rstrip().endswith(";"):
                value = eval(compile(ast.Expression(last.value), "your code", "eval"), space)
                if value is not None:
                    show(value)
        except BaseException as error:  # also SystemExit and KeyboardInterrupt: the page must go on
            steps = [s for s in traceback.extract_tb(error.__traceback__) if s.filename == "your code"]
            where = f"line {steps[-1].lineno}: " if steps else f"line {error.lineno}: " if isinstance(error, SyntaxError) else ""
            emit("error", where + "".join(traceback.format_exception_only(error)).strip())  # noqa: F821
            return True
        return False

    return cell
