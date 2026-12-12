from .errors import MathError

_STUB: dict[tuple[str, str], dict] = {
    (
        "2x+3=7",
        "solve",
    ): {
        "expression": "2x+3=7",
        "normalized": "2*x + 3 = 7",
        "result": "x = 2",
        "result_latex": "x = 2",
        "steps": [
            {
                "index": 1,
                "title": "Переносим число",
                "latex": "2x = 7 - 3",
                "explanation": "Вычитаем 3 из обеих частей.",
            },
            {
                "index": 2,
                "title": "Считаем",
                "latex": "2x = 4",
                "explanation": "Справа остаётся 4.",
            },
            {
                "index": 3,
                "title": "Делим",
                "latex": "x = 2",
                "explanation": "Делим обе части на 2.",
            },
        ],
        "graph_data": {
            "can_plot": False,
            "reason": "Уравнение не задаёт функцию y=f(x).",
        },
        "warnings": [],
    },
    (
        "2x+3x-4",
        "simplify",
    ): {
        "expression": "2x+3x-4",
        "normalized": "2*x + 3*x - 4",
        "result": "5x - 4",
        "result_latex": "5x - 4",
        "steps": [],
        "graph_data": {
            "can_plot": True,
            "expressions": [{"latex": "5x - 4", "js": "5*x - 4"}],
            "domain": {"xmin": -10, "xmax": 10},
            "samples": [],
            "features": {"roots": [0.8], "y_intercept": -4},
        },
        "warnings": [],
    },
    (
        "(x+2)^2",
        "expand",
    ): {
        "expression": "(x+2)^2",
        "normalized": "(x + 2)**2",
        "result": "x^2 + 4x + 4",
        "result_latex": "x^{2} + 4x + 4",
        "steps": [],
        "graph_data": {
            "can_plot": True,
            "expressions": [{"latex": "x^{2} + 4x + 4", "js": "x^2 + 4*x + 4"}],
            "domain": {"xmin": -10, "xmax": 10},
            "samples": [],
            "features": {"roots": [-2], "y_intercept": 4},
        },
        "warnings": [],
    },
}


def solve_expression(expression: str, mode: str) -> dict:
    key = (expression.strip().replace(" ", ""), mode)
    if key not in _STUB:
        raise MathError(
            "UNSUPPORTED",
            "Демо-заглушка поддерживает только примеры из контракта",
        )
    return _STUB[key]
