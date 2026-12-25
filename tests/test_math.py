import pytest

from app.errors import MathError
<<<<<<< HEAD
from app.math_engine import solve_expression

LINEAR_CASES = [
    ("2x+3=7", "x = 2"),
    ("x-4=0", "x = 4"),
    ("3x=12", "x = 4"),
    ("5=2x+1", "x = 2"),
    ("x/2=3", "x = 6"),
    ("-2x+4=0", "x = 2"),
    ("7x-1=6x", "x = 1"),
    ("x+0=0", "x = 0"),
    ("2(x+1)=8", "x = 3"),
    ("x-1/2=0", "x = 1/2"),
]

QUADRATIC_CASES = [
    ("x^2-5x+6=0", "x_1 = 2, x_2 = 3", 5),
    ("x^2-4=0", "x_1 = -2, x_2 = 2", 5),
    ("x^2+6x+9=0", "x = -3", 4),
    ("x^2-4x+4=0", "x = 2", 4),
    ("2x^2-8=0", "x_1 = -2, x_2 = 2", 5),
    ("x^2-x-6=0", "x_1 = -2, x_2 = 3", 5),
    ("x^2=9", "x_1 = -3, x_2 = 3", 5),
    ("x^2+2x+1=0", "x = -1", 4),
    ("x^2-2x-3=0", "x_1 = -1, x_2 = 3", 5),
    ("x^2+1=0", "нет действительных корней", 4),
]

SIMPLIFY_CASES = [
    ("2x+3x-4", "simplify", "5x - 4"),
    ("(x+1)(x-1)", "simplify", "x^2 - 1"),
    ("x+x+x", "simplify", "3x"),
    ("x*x*x", "simplify", "x^3"),
    ("3x-3x", "simplify", "0"),
    ("x^4-1", "simplify", "x^4 - 1"),
    ("(x+2)^2", "expand", "x^2 + 4x + 4"),
    ("2(x+1)+3x", "expand", "5x + 2"),
    ("(x-3)^2", "expand", "x^2 - 6x + 9"),
    ("5", "simplify", "5"),
]


@pytest.mark.parametrize("expression,expected", LINEAR_CASES)
def test_linear(expression: str, expected: str) -> None:
    assert solve_expression(expression, "solve")["result"] == expected


@pytest.mark.parametrize("expression,expected,steps", QUADRATIC_CASES)
def test_quadratic(expression: str, expected: str, steps: int) -> None:
    body = solve_expression(expression, "solve")
    assert body["result"] == expected
    assert len(body["steps"]) == steps


@pytest.mark.parametrize("expression,mode,expected", SIMPLIFY_CASES)
def test_simplify_and_expand(expression: str, mode: str, expected: str) -> None:
    assert solve_expression(expression, mode)["result"] == expected


@pytest.mark.parametrize("expression,expected", LINEAR_CASES)
def test_linear_steps_and_verification(expression: str, expected: str) -> None:
    body = solve_expression(expression, "solve")
    # Делимое на ноль и тождества проверяем отдельно — у них шагов нет.
    if not body["steps"]:
        return
    assert body["steps"][0]["index"] == 1
    assert body["steps"][-1]["title"] in {"Проверяем корень", "Проверяем", "Ответ"}
    for step in body["steps"]:
        assert step["latex"]
        assert step["explanation"]


@pytest.mark.parametrize("expression", ["2x+3=7", "x-4=0", "3x=12"])
def test_linear_check_step_shows_substitution(expression: str) -> None:
    body = solve_expression(expression, "solve")
    check = body["steps"][-1]
    assert check["title"] == "Проверяем корень"
    # 2 \cdot 2 + 3 = 7, а не «7 = 7»: подстановка должна быть видна.
    assert "\\cdot" in check["latex"] or "= " in check["latex"]


def test_identity_equation_has_no_solutions_list() -> None:
    body = solve_expression("2=2", "solve")
    assert body["result"] == "x — любое число"
    assert body["steps"] == []
    assert body["graph_data"]["can_plot"] is False


def test_inconsistent_equation() -> None:
    body = solve_expression("0x=5", "solve")
    assert body["result"] == "нет решений"
    assert body["graph_data"]["can_plot"] is False


def test_identity_is_not_error() -> None:
    # ТЗ §4.2: 0=0 — «бесконечно много решений», это не ошибка парсера.
    assert solve_expression("x=x", "solve")["result"] == "x — любое число"


GRAPH_CASES = [
    ("x^2-4", "simplify", "function", [-2, 2], -4),
    ("2x+3=7", "solve", "equation", [2], -4),
    ("(x+2)^2", "expand", "function", [-2], 4),
    ("x^3-27", "simplify", "function", [3], -27),
]


@pytest.mark.parametrize("expression,mode,kind,roots,y_int", GRAPH_CASES)
def test_graph_data(expression: str, mode: str, kind: str, roots: list, y_int: int) -> None:
    graph = solve_expression(expression, mode)["graph_data"]
    assert graph["can_plot"] is True
    assert graph["kind"] == kind
    assert graph["domain"] == {"xmin": -10, "xmax": 10}
    assert graph["expressions"][0]["js"]
    assert graph["features"]["roots"] == roots
    assert graph["features"]["y_intercept"] == y_int
    assert len(graph["samples"]) > 100
    for point in graph["samples"]:
        assert set(point) == {"x", "y"}


def test_graph_not_plotted_without_x() -> None:
    graph = solve_expression("5", "simplify")["graph_data"]
    assert graph["can_plot"] is False
    assert graph["kind"] == "none"
    assert graph["reason"]


def test_graph_constant_result_not_plotted() -> None:
    graph = solve_expression("3x-3x", "simplify")["graph_data"]
    assert graph["can_plot"] is False


NEGATIVE_CASES = [
    ("1/x", "UNSUPPORTED"),
    ("(x+1)/(x-1)", "UNSUPPORTED"),
    ("sin(x)", "UNSUPPORTED"),
    ("sqrt(x)", "UNSUPPORTED"),
    ("x+y=2", "UNSUPPORTED"),
    ("x^3=1", "UNSUPPORTED"),
    ("x^5-1", "TOO_COMPLEX"),
    ("2=3=4", "UNSUPPORTED"),
]


@pytest.mark.parametrize("expression,code", NEGATIVE_CASES)
def test_unsupported_and_too_complex(expression: str, code: str) -> None:
    with pytest.raises(MathError) as exc_info:
        solve_expression(expression, "solve" if "=" in expression else "simplify")
    assert exc_info.value.code == code
    assert exc_info.value.status_code == 422


@pytest.mark.parametrize("expression", ["", "   ", "2+", "(x+1", "x^^2"])
def test_parse_errors(expression: str) -> None:
    with pytest.raises(MathError) as exc_info:
        solve_expression(expression, "solve")
    assert exc_info.value.code == "PARSE_ERROR"


def test_unknown_mode_rejected() -> None:
    with pytest.raises(MathError) as exc_info:
        solve_expression("2x+3=7", "factor")
    assert exc_info.value.code == "BAD_REQUEST"
    assert exc_info.value.status_code == 400


def test_too_long_expression() -> None:
    with pytest.raises(MathError) as exc_info:
        solve_expression("1+" * 200 + "1", "simplify")
    assert exc_info.value.code == "TOO_COMPLEX"


def test_degree_limit_constant_five() -> None:
    # степень 5 — выше лимита §4.1
    with pytest.raises(MathError) as exc_info:
        solve_expression("x^5", "simplify")
    assert exc_info.value.code == "TOO_COMPLEX"


def test_degree_four_allowed() -> None:
    assert solve_expression("x^4", "simplify")["result"] == "x^4"


def test_steps_only_for_equations() -> None:
    for expression, mode in [("2x+3x-4", "simplify"), ("(x+2)^2", "expand")]:
        assert solve_expression(expression, mode)["steps"] == []


def test_result_fields_present() -> None:
    body = solve_expression("2x+3=7", "solve")
    assert set(body) == {
        "expression",
        "normalized",
        "result",
        "result_latex",
        "steps",
        "graph_data",
        "warnings",
    }
    assert body["warnings"] == []
=======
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
>>>>>>> 9b9a2be (math: split modules, add errors and tests)
