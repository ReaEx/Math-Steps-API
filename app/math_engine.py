"""SymPy-движок: линейные, квадратные, simplify, expand, график."""

from __future__ import annotations

import math
import re

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from .errors import MathError

X = sp.Symbol("x")
MODES = {"solve", "simplify", "expand"}
TRANSFORMS = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,
)
ALLOWED = set("0123456789xX+-*/^().= ")


def _clean(text: str) -> str:
    text = text.strip().replace("−", "-").replace("×", "*").replace("÷", "/")
    if not text:
        raise MathError("PARSE_ERROR", "Пустое выражение")
    if len(text) > 300:
        raise MathError("TOO_COMPLEX", "Выражение слишком длинное")
    if any(ch not in ALLOWED for ch in text):
        raise MathError("UNSUPPORTED", "Допустимы только числа, x и + - * / ^")
    text = text.replace(" ", "").replace("^", "**")
    text = re.sub(r"(?<=\d)(?=x|\()", "*", text)
    text = re.sub(r"(?<=x)(?=\()", "*", text)
    text = re.sub(r"(?<=\))(?=x|\()", "*", text)
    return text


def _parse_side(text: str):
    try:
        result = parse_expr(
            _clean(text),
            local_dict={"x": X},
            transformations=TRANSFORMS,
            evaluate=True,
        )
    except MathError:
        raise
    except Exception as exc:
        raise MathError("PARSE_ERROR", "Не удалось разобрать выражение") from exc
    if result.free_symbols - {X}:
        raise MathError("UNSUPPORTED", "Поддерживается только переменная x")
    # ТЗ, таблица 9: дробь с x в знаменателе не поддерживается.
    denominator = sp.together(result).as_numer_denom()[1]
    if denominator.has(X):
        raise MathError("UNSUPPORTED", "Дроби с x не поддерживаются")
    if sum(1 for _ in sp.preorder_traversal(result)) > 200:
        raise MathError("TOO_COMPLEX", "Выражение слишком сложное")
    return result


def _split(expression: str):
    if expression.count("=") > 1:
        raise MathError("UNSUPPORTED", "Поддерживается одно равенство")
    if "=" in expression:
        left, right = expression.split("=", 1)
        return _parse_side(left), _parse_side(right)
    return _parse_side(expression), None


def _plain(expr) -> str:
    return sp.sstr(expr).replace("**", "^").replace("*", "")


def _substitution_latex(expr, value) -> str:
    """Подстановка корня без вычисления: 2\\cdot 2 + 3 вместо 7."""
    text = sp.sstr(expr).replace("**", "^").replace("*", " \\cdot ")
    return text.replace("x", sp.sstr(value))


def _verify(remainder, what: str) -> None:
    """ТЗ §4.6: при провале проверки — INTERNAL, а не красивый неверный ответ."""
    if sp.simplify(remainder) != 0:
        raise MathError("INTERNAL", f"Не прошла проверка: {what}", 500)


def _polynomial(expr, max_degree: int = 4):
    try:
        poly = sp.Poly(expr, X)
    except sp.PolynomialError as exc:
        raise MathError("UNSUPPORTED", "Поддерживаются только полиномы") from exc
    if poly.degree() > max_degree:
        raise MathError("TOO_COMPLEX", "Степень выше 4 не поддерживается")
    return poly


def _graph(expr, kind: str) -> dict:
    if not expr.has(X):
        return {"can_plot": False, "kind": "none", "reason": "В выражении нет x."}
    try:
        js = sp.sstr(expr).replace("**", "^").replace(" ", "")
        samples = []
        for i in range(201):
            xv = -10 + i * 0.1
            yv = expr.subs(X, xv)
            if getattr(yv, "is_real", False):
                try:
                    samples.append({"x": round(xv, 2), "y": round(float(yv), 6)})
                except (TypeError, ValueError):
                    continue
        roots = []
        for root in sp.solve(expr, X):
            if getattr(root, "is_real", False):
                try:
                    roots.append(round(float(root), 6))
                except (TypeError, ValueError):
                    continue
        y0 = expr.subs(X, 0)
        y_intercept = round(float(y0), 6) if getattr(y0, "is_real", False) else None
        return {
            "can_plot": True,
            "kind": kind,
            "expressions": [{"latex": sp.latex(expr), "js": js}],
            "domain": {"xmin": -10, "xmax": 10},
            "samples": samples,
            "features": {"roots": roots, "y_intercept": y_intercept},
        }
    except Exception:
        return {
            "can_plot": False,
            "kind": "none",
            "reason": "Не удалось подготовить данные графика.",
        }


def _response(expression, lhs, rhs, result, result_latex, steps, graph) -> dict:
    normalized = (
        f"{_plain(lhs)} = {_plain(rhs)}" if rhs is not None else _plain(lhs)
    )
    return {
        "expression": expression,
        "normalized": normalized,
        "result": result,
        "result_latex": result_latex,
        "steps": steps,
        "graph_data": graph,
        "warnings": [],
    }


def _linear_steps(lhs, rhs, poly) -> tuple[list[dict], object]:
    a, b = poly.all_coeffs()
    root = sp.simplify(-b / a)
    standard = sp.expand(lhs - rhs)
    steps = [
        {
            "index": 1,
            "title": "Приводим к виду ax + b = 0",
            "latex": sp.latex(sp.Eq(standard, 0)),
            "explanation": "Переносим всё в левую часть.",
        },
        {
            "index": 2,
            "title": "Переносим число",
            "latex": sp.latex(sp.Eq(a * X, -b)),
            "explanation": "Свободный член переносим вправо.",
        },
        {
            "index": 3,
            "title": "Делим на коэффициент",
            "latex": sp.latex(sp.Eq(X, root)),
            "explanation": f"Делим обе части на {sp.sstr(a)}.",
        },
        {
            "index": 4,
            "title": "Проверяем корень",
            "latex": f"{_substitution_latex(lhs, root)} = {sp.latex(rhs.subs(X, root))}",
            "explanation": "Подставляем корень в исходное уравнение.",
        },
    ]
    return steps, root


def _quadratic_steps(lhs, rhs, poly) -> tuple[list[dict], str, str]:
    a, b, c = poly.all_coeffs()
    standard = sp.expand(lhs - rhs)
    discriminant = sp.simplify(b * b - 4 * a * c)
    steps = [
        {
            "index": 1,
            "title": "Приводим к стандартному виду",
            "latex": sp.latex(sp.Eq(standard, 0)),
            "explanation": "Переносим всё в левую часть.",
        },
        {
            "index": 2,
            "title": "Выписываем коэффициенты",
            "latex": f"a = {sp.latex(a)},\\ b = {sp.latex(b)},\\ c = {sp.latex(c)}",
            "explanation": "Сравниваем с ax^2 + bx + c = 0.",
        },
        {
            "index": 3,
            "title": "Вычисляем дискриминант",
            "latex": f"D = {sp.latex(b)}^2 - 4 \\cdot {sp.latex(a)} \\cdot {sp.latex(c)} = {sp.latex(discriminant)}",
            "explanation": "Считаем D = b^2 - 4ac.",
        },
    ]

    if discriminant.is_negative:
        steps.append(
            {
                "index": 4,
                "title": "Проверяем дискриминант",
                "latex": f"D = {sp.latex(discriminant)} < 0",
                "explanation": "Действительных корней нет.",
            }
        )
        return steps, "нет действительных корней", "\\varnothing"

    if discriminant == 0:
        root = sp.simplify(-b / (2 * a))
        steps.append(
            {
                "index": 4,
                "title": "Находим корень",
                "latex": sp.latex(sp.Eq(X, root)),
                "explanation": "При D = 0 корень один.",
            }
        )
        return steps, f"x = {_plain(root)}", sp.latex(sp.Eq(X, root))

    root1 = sp.simplify((-b - sp.sqrt(discriminant)) / (2 * a))
    root2 = sp.simplify((-b + sp.sqrt(discriminant)) / (2 * a))
    steps.append(
        {
            "index": 4,
            "title": "Находим корни",
            "latex": (
                f"x_{{1,2}} = \\frac{{-({sp.latex(b)}) \\pm \\sqrt{{{sp.latex(discriminant)}}}}}"
                f"{{2 \\cdot {sp.latex(a)}}}"
            ),
            "explanation": "Подставляем коэффициенты в формулу корней.",
        }
    )
    steps.append(
        {
            "index": 5,
            "title": "Ответ",
            "latex": f"x_1 = {sp.latex(root1)},\\ x_2 = {sp.latex(root2)}",
            "explanation": "Указываем оба корня.",
        }
    )
    result = f"x_1 = {_plain(root1)}, x_2 = {_plain(root2)}"
    result_latex = f"{sp.latex(sp.Eq(X, root1))},\\ {sp.latex(sp.Eq(X, root2))}"
    return steps, result, result_latex


def solve_expression(expression: str, mode: str) -> dict:
    if mode not in MODES:
        raise MathError("BAD_REQUEST", "Неизвестный mode", 400)

    lhs, rhs = _split(expression)

    if mode in {"simplify", "expand"}:
        source = lhs if rhs is None else lhs - rhs
        _polynomial(source)
        result = sp.simplify(source) if mode == "simplify" else sp.expand(source)
        _verify(source - result, "эквивалентность результата")
        graph = _graph(result, "function" if rhs is None else "equation")
        return _response(
            expression,
            lhs,
            rhs,
            _plain(result),
            sp.latex(result),
            [],
            graph,
        )

    if rhs is None:
        result = sp.simplify(lhs)
        _verify(lhs - result, "эквивалентность результата")
        return _response(
            expression,
            lhs,
            None,
            _plain(result),
            sp.latex(result),
            [],
            _graph(result, "function"),
        )

    expr = sp.expand(lhs - rhs)

    if sp.simplify(expr) == 0:
        return _response(
            expression,
            lhs,
            rhs,
            "x — любое число",
            "x \\in \\mathbb{R}",
            [],
            _graph(expr, "equation"),
        )

    poly = _polynomial(expr)

    degree = poly.degree()

    if degree == 0:
        # Сюда попадаем только когда выражение не тождественный ноль.
        # Страховка: если константа всё же ноль, ответ «нет решений» был бы неверным.
        if sp.simplify(poly.nth(0)) == 0:
            raise MathError("INTERNAL", "Не прошла проверка: отсутствие решений", 500)
        return _response(
            expression,
            lhs,
            rhs,
            "нет решений",
            "\\varnothing",
            [],
            _graph(expr, "equation"),
        )

    if degree == 1:
        steps, root = _linear_steps(lhs, rhs, poly)
        _verify(lhs.subs(X, root) - rhs.subs(X, root), "корень линейного уравнения")
        return _response(
            expression,
            lhs,
            rhs,
            f"x = {_plain(root)}",
            sp.latex(sp.Eq(X, root)),
            steps,
            _graph(expr, "equation"),
        )

    if degree == 2:
        steps, result, result_latex = _quadratic_steps(lhs, rhs, poly)
        for root in sp.solve(expr, X):
            _verify(lhs.subs(X, root) - rhs.subs(X, root), "корень квадратного уравнения")
        return _response(
            expression,
            lhs,
            rhs,
            result,
            result_latex,
            steps,
            _graph(expr, "equation"),
        )

    raise MathError("UNSUPPORTED", "Пока поддерживаются линейные и квадратные уравнения")
