from __future__ import annotations

import re
import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    rationalize,
    standard_transformations,
)

from app.errors import MathError

X = sp.Symbol("x")
MODES = {"solve", "simplify", "expand"}
TRANSFORMS = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,
    rationalize,
)
ALLOWED = set("0123456789xX+-*/^().= ")
MAX_LENGTH, MAX_DEGREE, MAX_NODES = 300, 4, 200


def clean(text: str) -> str:
    text = text.strip().replace("−", "-").replace("×", "*").replace("÷", "/")
    if not text:
        raise MathError("PARSE_ERROR", "Пустое выражение")
    if len(text) > MAX_LENGTH:
        raise MathError("TOO_COMPLEX", "Выражение слишком длинное")
    if any(ch not in ALLOWED for ch in text):
        raise MathError("UNSUPPORTED", "Допустимы только числа, x и + - * / ^")
    text = text.replace(" ", "").replace("^", "**")
    text = re.sub(r"(?<=\d)(?=x|\()", "*", text)
    text = re.sub(r"(?<=x)(?=\()", "*", text)
    text = re.sub(r"(?<=\))(?=x|\()", "*", text)
    return text


def parse_side(text: str):
    try:
        result = parse_expr(
            clean(text),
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
    return result


def split_equation(expression: str):
    if expression.count("=") > 1:
        raise MathError("UNSUPPORTED", "Поддерживается одно равенство")
    if "=" in expression:
        left, right = expression.split("=", 1)
        return parse_side(left), parse_side(right)
    return parse_side(expression), None


def check_limits(expr) -> None:
    if sp.count_ops(expr) > MAX_NODES:
        raise MathError("TOO_COMPLEX", "Выражение слишком сложное")
    try:
        poly = sp.Poly(expr, X)
    except sp.PolynomialError:
        return
    if poly.degree() > MAX_DEGREE:
        raise MathError("TOO_COMPLEX", "Степень выше допустимой")