"""A calculator for model-written expressions: arithmetic and a few math functions, nothing else.

The expression is parsed with `ast` and only whitelisted nodes are evaluated, so names, attributes,
imports, comprehensions and calls outside the whitelist are refused. Thousands separators in numbers
("1,233.5") are accepted, and exponents are bounded to keep results finite.
"""

from __future__ import annotations

import ast
import math
import operator
import re
from collections.abc import Callable
from typing import Any

BIN_OPS: dict[type[ast.operator], Callable[[Any, Any], Any]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
UNARY_OPS: dict[type[ast.unaryop], Callable[[Any], Any]] = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def _round(value: float, digits: float = 0) -> float:
    """round(x) and round(x, 2): every constant arrives as a float, and Python's round wants an int for the digits."""
    if digits != int(digits):
        raise CalcError("round needs a whole number of digits")
    return round(value, int(digits))


FUNCTIONS: dict[str, Callable[..., Any]] = {
    "abs": abs,
    "round": _round,
    "min": min,
    "max": max,
    "sum": sum,
    "sqrt": math.sqrt,
    "log": math.log,
    "exp": math.exp,
}
MAX_EXPONENT = 100
MAX_LENGTH = 500  # characters; a model has no need for longer arithmetic
MAX_NODES = 400
THOUSANDS = re.compile(r"(?<=\d),(?=\d{3}(?!\d))")


class CalcError(ValueError):
    pass


def _eval(node: ast.AST) -> Any:
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, int | float) and not isinstance(node.value, bool):
        return float(node.value)  # floats overflow with an error instead of growing million-digit integers
    if isinstance(node, ast.BinOp) and type(node.op) in BIN_OPS:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(left, list) or isinstance(right, list):
            raise CalcError("lists are allowed only as function arguments")
        if isinstance(node.op, ast.Pow) and abs(right) > MAX_EXPONENT:
            raise CalcError("exponent too large")
        return BIN_OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in UNARY_OPS:
        return UNARY_OPS[type(node.op)](_eval(node.operand))
    if isinstance(node, ast.List | ast.Tuple):
        return [_eval(e) for e in node.elts]
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id in FUNCTIONS
        and not node.keywords
    ):
        return FUNCTIONS[node.func.id](*[_eval(a) for a in node.args])
    raise CalcError(f"not allowed: {type(node).__name__}")


def _strip_thousands(text: str) -> str:
    """Drop thousands separators ("1,233.5"), except inside a list or a call's arguments, where a comma
    separates items: sum([1,234,567]) is three numbers."""
    out: list[str] = []
    stack: list[str] = []  # "group", "call" or "list" for each open bracket
    for i, ch in enumerate(text):
        if ch == "(":
            before = text[:i].rstrip()
            stack.append("call" if before and (before[-1].isalnum() or before[-1] == "_") else "group")
        elif ch == "[":
            stack.append("list")
        elif ch in ")]" and stack:
            stack.pop()
        elif ch == "," and (not stack or stack[-1] == "group") and THOUSANDS.match(text, i):
            continue
        out.append(ch)
    return "".join(out)


def safe_eval(expression: str) -> float:
    if len(expression) > MAX_LENGTH:
        raise CalcError(f"expression longer than {MAX_LENGTH} characters")
    text = _strip_thousands(expression.strip())
    try:
        tree = ast.parse(text, mode="eval")
    except (SyntaxError, RecursionError, MemoryError) as err:
        raise CalcError(f"cannot parse: {getattr(err, 'msg', type(err).__name__)}") from err
    if sum(1 for _ in ast.walk(tree)) > MAX_NODES:
        raise CalcError("expression too large")
    try:
        value = _eval(tree)
        if isinstance(value, list | complex) or not math.isfinite(float(value)):
            raise CalcError("the result must be a single finite number")
    except (ArithmeticError, TypeError, ValueError, RecursionError) as err:
        if isinstance(err, CalcError):
            raise
        raise CalcError(str(err) or type(err).__name__) from err
    return float(value)
