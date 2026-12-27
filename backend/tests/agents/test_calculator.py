import pytest

from atlas.agents.calculator import calculate


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("2 + 3 * 4", "14"),
        ("(10 - 4) / 2", "3"),
        ("2 ** 3", "8"),
        ("-5 % 3", "1"),
    ],
)
def test_calculate_basic_arithmetic(expression: str, expected: str) -> None:
    assert calculate(expression) == expected


@pytest.mark.parametrize(
    "expression",
    [
        "__import__('os').system('whoami')",
        "2 ** 1000",
        "9" * 1000,
        "1 / 0",
        "True + 1",
        "1 + " * 100,
    ],
)
def test_calculate_rejects_unsafe_or_invalid_expressions(
    expression: str,
) -> None:
    with pytest.raises(ValueError):
        calculate(expression)
