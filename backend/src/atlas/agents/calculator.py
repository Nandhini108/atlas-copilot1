import ast
import math
import operator
from collections.abc import Callable

MAX_EXPRESSION_LENGTH = 120
MAX_AST_NODES = 32
MAX_ABS_VALUE = 1e100

_BINARY_OPERATORS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}


def calculate(expression: str) -> str:
    if not expression.strip() or len(expression) > MAX_EXPRESSION_LENGTH:
        raise ValueError("Provide a short arithmetic expression.")

    try:
        parsed = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise ValueError("The expression is not valid arithmetic.") from exc

    nodes = list(ast.walk(parsed))
    if len(nodes) > MAX_AST_NODES:
        raise ValueError("The expression is too complex.")

    result = _evaluate(parsed.body)
    if isinstance(result, float) and result.is_integer():
        return str(int(result))
    return format(result, ".12g")


def _evaluate(node: ast.expr) -> float:
    if isinstance(node, ast.Constant):
        value = node.value
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("Only numeric values are allowed.")
        try:
            return _bounded(float(value))
        except OverflowError as exc:
            raise ValueError(
                "The result is outside the supported numeric range."
            ) from exc

    if isinstance(node, ast.UnaryOp) and isinstance(
        node.op,
        (ast.UAdd, ast.USub),
    ):
        value = _evaluate(node.operand)
        return _bounded(value if isinstance(node.op, ast.UAdd) else -value)

    if isinstance(node, ast.BinOp):
        operation = _BINARY_OPERATORS.get(type(node.op))
        if operation is None:
            raise ValueError("That arithmetic operator is not allowed.")

        left = _evaluate(node.left)
        right = _evaluate(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 10:
            raise ValueError("Exponents must be between -10 and 10.")

        try:
            return _bounded(operation(left, right))
        except (OverflowError, ZeroDivisionError) as exc:
            raise ValueError("The expression cannot be calculated.") from exc

    raise ValueError("Only basic arithmetic expressions are allowed.")


def _bounded(value: float) -> float:
    if not math.isfinite(value) or abs(value) > MAX_ABS_VALUE:
        raise ValueError("The result is outside the supported numeric range.")
    return value
