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
FUNCTIONS: dict[str, Callable[..., Any]] = {
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
    "sum": sum,
    "sqrt": math.sqrt,
    "log": math.log,
    "exp": math.exp,
}
MAX_EXPONENT = 100
THOUSANDS = re.compile(r"(?<=\d),(?=\d{3}(?!\d))")


class CalcError(ValueError):
    pass


def _eval(node: ast.AST) -> Any:
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, int | float) and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in BIN_OPS:
        left, right = _eval(node.left), _eval(node.right)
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


def safe_eval(expression: str) -> float:
    text = THOUSANDS.sub("", expression.strip())
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError as err:
        raise CalcError(f"cannot parse: {err.msg}") from err
    try:
        value = _eval(tree)
    except (ArithmeticError, TypeError, ValueError) as err:
        raise CalcError(str(err)) from err
    if isinstance(value, list) or not math.isfinite(float(value)):
        raise CalcError("the result must be a single finite number")
    return float(value)
