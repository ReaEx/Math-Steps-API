import pytest

from app.errors import MathError
from math.solver import solve_expression


def test_linear_equation_and_steps():
    data = solve_expression("2x+3=7", "solve")
    assert data["result"] == "x = 2"
    assert len(data["steps"]) == 4
    assert data["graph_data"]["can_plot"] is True


def test_linear_special_cases():
    assert solve_expression("2x+1=2x+1", "solve")["result"] == "x — любое число"
    assert solve_expression("2x+1=2x+5", "solve")["result"] == "нет решений"


def test_quadratic_roots_and_discriminant():
    data = solve_expression("x^2-5x+6=0", "solve")
    assert "2" in data["result"] and "3" in data["result"]
    assert len(data["steps"]) == 5

    no_real = solve_expression("x^2+1=0", "solve")
    assert no_real["result"] == "нет действительных корней"


def test_decimal_is_rational():
    data = solve_expression("0.5x=1", "solve")
    assert data["result"] == "x = 2"


def test_simplify_and_expand_no_steps():
    simp = solve_expression("2x+3x-4", "simplify")
    assert simp["result"] == "5x - 4"
    assert simp["steps"] == []

    exp = solve_expression("(x+2)^2", "expand")
    assert exp["result"] == "x^2 + 4x + 4"
    assert exp["steps"] == []


@pytest.mark.parametrize(
    ("expr", "mode", "code"),
    [
        ("1/x=2", "solve", "UNSUPPORTED"),
        ("x+y=2", "solve", "UNSUPPORTED"),
        ("2x+3=7", "bad_mode", "BAD_REQUEST"),
        ("", "solve", "PARSE_ERROR"),
        ("2x+3=7", "simplify", "UNSUPPORTED"),
        ("x^5=1", "solve", "TOO_COMPLEX"),
    ],
)
def test_errors(expr, mode, code):
    with pytest.raises(MathError) as exc:
        solve_expression(expr, mode)
    assert exc.value.code == code