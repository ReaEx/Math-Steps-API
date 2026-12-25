from __future__ import annotations

import sympy as sp

from app.errors import MathError
from math.graph import build_graph
from math.parser import MODES, X, check_limits, split_equation
from math.steps import linear_steps, plain_expr, quadratic_steps


def _response(expression, lhs, rhs, result, result_latex, steps, graph):
    normalized = f"{plain_expr(lhs)} = {plain_expr(rhs)}" if rhs is not None else plain_expr(lhs)
    return {
        "expression": expression,
        "normalized": normalized,
        "result": result,
        "result_latex": result_latex,
        "steps": steps,
        "graph_data": graph,
        "warnings": [],
    }


def _check_root(expr, root) -> None:
    residual = sp.simplify(expr.subs(X, root))
    if residual == 0:
        return
    try:
        if abs(complex(residual.evalf())) < 1e-9:
            return
    except (TypeError, ValueError):
        pass
    raise MathError("INTERNAL", "Проверка корня не прошла", 500)


def _check_equivalent(source, result) -> None:
    diff = sp.simplify(source - result)
    if diff == 0:
        return
    try:
        if abs(complex(diff.subs(X, 1.37).evalf())) < 1e-9:
            return
    except (TypeError, ValueError):
        pass
    raise MathError("INTERNAL", "Проверка результата не прошла", 500)


def _handle_solve(expression, lhs, rhs):
    if rhs is None:
        expr, rhs_for_resp = sp.expand(lhs), sp.Integer(0)
    else:
        expr, rhs_for_resp = sp.expand(lhs - rhs), rhs
    check_limits(expr)

    if sp.simplify(expr) == 0:
        return _response(
            expression,
            lhs,
            rhs_for_resp,
            "x — любое число",
            "x \\in \\mathbb{R}",
            [],
            build_graph(expr, "equation"),
        )

    try:
        poly = sp.Poly(expr, X)
    except sp.PolynomialError as exc:
        raise MathError("UNSUPPORTED", "Поддерживаются только полиномы") from exc

    degree = poly.degree()
    if degree == 0:
        return _response(
            expression,
            lhs,
            rhs_for_resp,
            "нет решений",
            "\\varnothing",
            [],
            build_graph(expr, "equation"),
        )
    if degree == 1:
        steps, root = linear_steps(lhs, rhs_for_resp, poly)
        _check_root(expr, root)
        return _response(
            expression,
            lhs,
            rhs_for_resp,
            f"x = {plain_expr(root)}",
            sp.latex(sp.Eq(X, root)),
            steps,
            build_graph(expr, "equation"),
        )
    if degree == 2:
        steps, result, result_latex, roots = quadratic_steps(lhs, rhs_for_resp, poly)
        for root in roots:
            _check_root(expr, root)
        return _response(
            expression,
            lhs,
            rhs_for_resp,
            result,
            result_latex,
            steps,
            build_graph(expr, "equation"),
        )
    raise MathError("UNSUPPORTED", "Пока поддерживаются линейные и квадратные уравнения")


def _handle_simplify_expand(expression, lhs, rhs, mode):
    if rhs is not None:
        raise MathError("UNSUPPORTED", f"Режим {mode} не поддерживает знак равенства")
    check_limits(lhs)
    result = sp.simplify(lhs) if mode == "simplify" else sp.expand(lhs)
    _check_equivalent(lhs, result)
    return _response(
        expression,
        lhs,
        None,
        plain_expr(result),
        sp.latex(result),
        [],
        build_graph(result, "function"),
    )


def solve_expression(expression: str, mode: str) -> dict:
    if mode not in MODES:
        raise MathError("BAD_REQUEST", "Неизвестный mode", 400)
    lhs, rhs = split_equation(expression)
    if mode in {"simplify", "expand"}:
        return _handle_simplify_expand(expression, lhs, rhs, mode)
    return _handle_solve(expression, lhs, rhs)